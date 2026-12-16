"""Room thermostats."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import (
    MAX_SETPOINT,
    MIN_SETPOINT,
    CannotConnectError,
    InvalidAuthError,
    Room,
)
from .const import DOMAIN
from .coordinator import IncomfortConfigEntry, IncomfortCoordinator
from .entity import IncomfortEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IncomfortConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a thermostat for every room that reports a temperature."""
    coordinator = entry.runtime_data
    async_add_entities(
        IncomfortClimate(coordinator, heater, number)
        for heater, data in coordinator.data.items()
        for number in data.rooms
    )


class IncomfortClimate(IncomfortEntity, ClimateEntity):
    """A room thermostat. The boiler is only ever told to heat."""

    _attr_name = None
    _attr_hvac_mode = HVACMode.HEAT
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = MIN_SETPOINT
    _attr_max_temp = MAX_SETPOINT
    _attr_target_temperature_step = 0.5

    def __init__(
        self, coordinator: IncomfortCoordinator, heater: int, number: int
    ) -> None:
        """Set up the thermostat of room number 1 or 2."""
        super().__init__(coordinator, heater)
        self.number = number
        self._attr_hvac_modes = [HVACMode.HEAT]
        self._attr_unique_id = f"{self._prefix}_room{number}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._attr_unique_id)},
            manufacturer="Intergas",
            name=f"Thermostat {number}",
        )
        # The boiler device is registered during setup, before the platforms.
        boiler_id = dr.async_get_device_id_by_identifier(
            coordinator.hass,
            (DOMAIN, self._prefix),
            config_entry_id=coordinator.config_entry.entry_id,
        )
        if boiler_id is not None:
            self._attr_device_info["via_device_id"] = boiler_id

    @property
    def room(self) -> Room | None:
        """Return the latest reading of the room."""
        data = self.heater_data
        return None if data is None else data.rooms.get(self.number)

    @property
    def available(self) -> bool:
        """The thermostat is gone when the boiler stops reporting it."""
        return super().available and self.room is not None

    @property
    def native_current_temperature(self) -> float | None:
        """Return the temperature in the room."""
        return None if self.room is None else self.room.temperature

    @property
    def native_target_temperature(self) -> float | None:
        """Return the temperature that was asked for.

        The override is what we set; the thermostat only reports it as its
        setpoint some time later.
        """
        room = self.room
        return None if room is None else room.override or room.setpoint

    @property
    def hvac_action(self) -> HVACAction | None:
        """Return whether the boiler is heating."""
        data = self.heater_data
        if data is None:
            return None
        if data.is_burning and data.is_pumping:
            return HVACAction.HEATING
        return HVACAction.IDLE

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return what the thermostat itself reports."""
        room = self.room
        return None if room is None else {"thermostat_setpoint": room.setpoint}

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the temperature to reach."""
        try:
            await self.coordinator.gateway.async_set_override(
                self.heater, self.number, kwargs[ATTR_TEMPERATURE]
            )
        except (CannotConnectError, InvalidAuthError) as err:
            raise HomeAssistantError(
                f"Could not set the temperature: {err or type(err).__name__}"
            ) from err
        await self.coordinator.async_refresh()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Do nothing: heating is the only mode."""
