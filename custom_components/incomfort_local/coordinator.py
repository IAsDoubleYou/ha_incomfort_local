"""Polls the gateway."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import CannotConnectError, Gateway, HeaterData, InvalidAuthError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type IncomfortConfigEntry = ConfigEntry[IncomfortCoordinator]


class IncomfortCoordinator(DataUpdateCoordinator[dict[int, HeaterData]]):
    """Reads every boiler behind the gateway, by index."""

    config_entry: IncomfortConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: IncomfortConfigEntry,
        gateway: Gateway,
        heaters: dict[int, str | None],
    ) -> None:
        """Set up polling."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.gateway = gateway
        self.heaters = heaters

    async def _async_update_data(self) -> dict[int, HeaterData]:
        """Fetch the boilers."""
        try:
            return {
                index: await self.gateway.async_get_data(index)
                for index in self.heaters
            }
        except InvalidAuthError as err:
            # Starts the re-authentication flow.
            raise ConfigEntryAuthFailed from err
        except CannotConnectError as err:
            raise UpdateFailed(str(err)) from err
