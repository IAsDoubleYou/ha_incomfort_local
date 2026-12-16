"""Config flow for the Intergas InComfort (local) integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import CannotConnectError, Gateway, InvalidAuthError
from .const import DOMAIN

CREDENTIALS = {
    probatio.Required(CONF_USERNAME): TextSelector(),
    probatio.Required(CONF_PASSWORD): TextSelector(
        TextSelectorConfig(type=TextSelectorType.PASSWORD)
    ),
}
SCHEMA = probatio.Schema({probatio.Required(CONF_HOST): TextSelector(), **CREDENTIALS})
REAUTH_SCHEMA = probatio.Schema(CREDENTIALS)


class IncomfortConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the gateway and test it."""

    VERSION = 1

    async def _async_test(self, data: Mapping[str, Any]) -> str | None:
        """Try to read the gateway; return the key of the error, if any."""
        gateway = Gateway(
            async_get_clientsession(self.hass),
            data[CONF_HOST],
            data[CONF_USERNAME],
            data[CONF_PASSWORD],
        )
        try:
            # The data of the first boiler decides, not the heater list: the
            # list can hold a placeholder serial number for a working boiler.
            heaters = await gateway.async_get_heaters()
            await gateway.async_get_data(min(heaters))
        except InvalidAuthError:
            return "invalid_auth"
        except CannotConnectError:
            return "cannot_connect"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the form."""
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_HOST])
            self._abort_if_unique_id_configured()
            if (error := await self._async_test(user_input)) is None:
                return self.async_create_entry(
                    title=user_input[CONF_HOST], data=user_input
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start over when the gateway refuses the credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new credentials; the host stays as it is."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await self._async_test({**entry.data, **user_input})
            if error is None:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self.add_suggested_values_to_schema(
                REAUTH_SCHEMA,
                {CONF_USERNAME: (user_input or entry.data)[CONF_USERNAME]},
            ),
            errors=errors,
        )
