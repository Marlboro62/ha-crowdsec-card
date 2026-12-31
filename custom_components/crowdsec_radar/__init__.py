"""CrowdSec Radar."""
from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, Platform
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CrowdSecClient
from .const import DOMAIN, VERSION
from .coordinator import RadarCoordinator

PLATFORMS = [Platform.SENSOR]
CARD_URL = f"/{DOMAIN}/crowdsec-radar-card.js"


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/ips",
    vol.Required("entity_id"): cv.entity_id,
})
@websocket_api.require_admin
@callback
def ws_ips(hass, connection, msg) -> None:
    """Liste des adresses pour la carte, réservée aux administrateurs."""
    entity = er.async_get(hass).async_get(msg["entity_id"])
    entry = None
    if entity and entity.platform == DOMAIN and entity.config_entry_id:
        entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if entry is None or entry.state is not ConfigEntryState.LOADED:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "CrowdSec Radar n'est pas prêt")
        return
    connection.send_result(msg["id"], {"ips": entry.runtime_data.data["ips"]})


async def async_setup_entry(hass, entry) -> bool:
    if not hass.data.get(DOMAIN):
        hass.data[DOMAIN] = True
        websocket_api.async_register_command(hass, ws_ips)
        path = Path(__file__).parent / "frontend" / "crowdsec-radar-card.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(path), False)]
        )
        add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    client = CrowdSecClient(
        async_get_clientsession(hass), entry.data[CONF_URL],
        entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD],
    )
    coordinator = RadarCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
