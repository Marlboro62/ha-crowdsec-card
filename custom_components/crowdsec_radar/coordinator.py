"""Lecture périodique."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import CrowdSecAuthError, CrowdSecError
from .classify import CATEGORIES, aggregate
from .const import (
    CONF_HOURS,
    DEFAULT_HOURS,
    DOMAIN,
    EVENT_NEW_IPS,
    MAX_IPS,
    SCAN_SECONDS,
)

_LOGGER = logging.getLogger(__name__)


class RadarCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_SECONDS),
        )
        self.client = client
        self.hours = int(entry.data.get(CONF_HOURS, DEFAULT_HOURS))
        self._known: dict[str, str] | None = None

    async def _async_update_data(self):
        try:
            alerts = await self.client.alerts(self.hours)
        except CrowdSecAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CrowdSecError as err:
            raise UpdateFailed(str(err)) from err
        data = aggregate(alerts, self.hours, None)
        self._announce(data["ips"])
        data["ips"] = data["ips"][:MAX_IPS]
        # Date du dernier changement de la liste : inchangée si la lecture est identique.
        same = self.data is not None and self.data["ips"] == data["ips"]
        data["maj"] = self.data["maj"] if same else dt_util.utcnow().isoformat()
        return data

    def _announce(self, rows: list) -> None:
        """Événement pour les adresses nouvelles, ou devenues plus graves.

        Les événements ne sont lisibles que par les administrateurs et les automatisations.
        Rien à la première lecture : après un redémarrage, tout semblerait nouveau.
        """
        known = self._known
        self._known = {row["ip"]: row["cat"] for row in rows}
        if known is None:
            return
        rank = CATEGORIES.index
        new = [
            row for row in rows
            if row["ip"] not in known or rank(row["cat"]) > rank(known[row["ip"]])
        ]
        if new:
            self.hass.bus.async_fire(EVENT_NEW_IPS, {"ips": new[:MAX_IPS]})
