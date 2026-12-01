"""CrowdSec Radar."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CrowdSecClient
from .const import DOMAIN, VERSION
from .coordinator import RadarCoordinator

PLATFORMS = [Platform.SENSOR]
CARD_URL = f"/{DOMAIN}/crowdsec-radar-card.js"


async def async_setup_entry(hass, entry) -> bool:
    if not hass.data.get(DOMAIN):
        hass.data[DOMAIN] = True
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
