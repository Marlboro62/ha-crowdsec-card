"""Configuration par l'interface."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import CrowdSecAuthError, CrowdSecClient, CrowdSecError
from .const import CONF_HOURS, DEFAULT_HOURS, DOMAIN, EXAMPLE_URL

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class RadarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Saisie de l'adresse et des identifiants."""

    VERSION = 1

    async def _check(self, data) -> dict:
        client = CrowdSecClient(
            async_get_clientsession(self.hass),
            data[CONF_URL], data[CONF_USERNAME], data[CONF_PASSWORD],
        )
        try:
            await client.alerts(1)
        except CrowdSecAuthError:
            return {"base": "invalid_auth"}
        except CrowdSecError:
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            user_input[CONF_URL] = url if "://" in url else f"http://{url}"
            await self.async_set_unique_id(user_input[CONF_URL])
            self._abort_if_unique_id_configured()
            errors = await self._check(user_input)
            if not errors:
                return self.async_create_entry(title="CrowdSec Radar", data=user_input)
        known = user_input or {}
        return self.async_show_form(
            step_id="user",
            errors=errors,
            description_placeholders={"example": EXAMPLE_URL},
            data_schema=vol.Schema({
                vol.Required(
                    CONF_URL, description={"suggested_value": known.get(CONF_URL, "")}
                ): str,
                vol.Required(
                    CONF_USERNAME, default=known.get(CONF_USERNAME, "homeassistant")
                ): str,
                vol.Required(CONF_PASSWORD): PASSWORD,
                vol.Required(
                    CONF_HOURS, default=known.get(CONF_HOURS, DEFAULT_HOURS)
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=168)),
            }),
        )

    async def async_step_reconfigure(self, user_input=None):
        """Adresse, compte et période ; un mot de passe laissé vide est conservé."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            updates = {
                **user_input,
                CONF_URL: url if "://" in url else f"http://{url}",
                CONF_PASSWORD: user_input.get(CONF_PASSWORD) or entry.data[CONF_PASSWORD],
            }
            other = self.hass.config_entries.async_entry_for_domain_unique_id(
                DOMAIN, updates[CONF_URL]
            )
            if other and other.entry_id != entry.entry_id:
                return self.async_abort(reason="already_configured")
            errors = await self._check(updates)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, unique_id=updates[CONF_URL], data_updates=updates
                )
        known = user_input or entry.data
        return self.async_show_form(
            step_id="reconfigure",
            errors=errors,
            data_schema=vol.Schema({
                vol.Required(CONF_URL, default=known[CONF_URL]): str,
                vol.Required(CONF_USERNAME, default=known[CONF_USERNAME]): str,
                vol.Optional(CONF_PASSWORD): PASSWORD,
                vol.Required(
                    CONF_HOURS, default=known.get(CONF_HOURS, DEFAULT_HOURS)
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=168)),
            }),
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            errors = await self._check({**entry.data, **user_input})
            if not errors:
                return self.async_update_reload_and_abort(entry, data_updates=user_input)
        return self.async_show_form(
            step_id="reauth_confirm",
            errors=errors,
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}),
        )
