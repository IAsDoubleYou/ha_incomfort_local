"""The Intergas InComfort (local) integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import CannotConnectError, Gateway, InvalidAuthError
from .const import DOMAIN, PLATFORMS
from .coordinator import IncomfortConfigEntry, IncomfortCoordinator
from .entity import boiler_device_info


async def async_setup_entry(hass: HomeAssistant, entry: IncomfortConfigEntry) -> bool:
    """Connect to the gateway and set up the platforms."""
    gateway = Gateway(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    try:
        heaters = await gateway.async_get_heaters()
    except InvalidAuthError as err:
        raise ConfigEntryAuthFailed from err
    except CannotConnectError as err:
        raise ConfigEntryNotReady from err

    coordinator = IncomfortCoordinator(hass, entry, gateway, heaters)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # The gateway is a device of its own, like in the built-in integration. The
    # boilers hang under it, and the thermostats under their boiler, so these
    # must exist before the platforms are set up.
    registry = dr.async_get(hass)
    gateway_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, gateway.host)},
        manufacturer="Intergas",
        name="RFGateway",
    )
    for heater in heaters:
        registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            via_device_id=gateway_device.id,
            **boiler_device_info(coordinator, heater),
        )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: IncomfortConfigEntry) -> bool:
    """Unload the platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
