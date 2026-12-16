"""Sensors of the boiler."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfPressure, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .client import HeaterData
from .coordinator import IncomfortConfigEntry, IncomfortCoordinator
from .entity import IncomfortEntity


@dataclass(frozen=True, kw_only=True)
class IncomfortSensorDescription(SensorEntityDescription):
    """A sensor and the reading it shows."""

    value_fn: Callable[[HeaterData], StateType]
    # Show "unknown" rather than "unavailable" when there is no value.
    optional: bool = False


SENSORS = (
    IncomfortSensorDescription(
        key="ch_temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda data: data.ch_temp,
    ),
    IncomfortSensorDescription(
        key="tap_temp",
        translation_key="tap_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda data: data.tap_temp,
    ),
    IncomfortSensorDescription(
        key="ch_pressure",
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPressure.BAR,
        suggested_display_precision=2,
        value_fn=lambda data: data.pressure,
    ),
    IncomfortSensorDescription(
        key="status",
        translation_key="status",
        optional=True,
        value_fn=lambda data: data.status,
    ),
    IncomfortSensorDescription(
        key="fault_code",
        translation_key="fault_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        optional=True,
        value_fn=lambda data: data.fault_code,
    ),
    IncomfortSensorDescription(
        key="rssi",
        translation_key="rssi",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.rssi,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IncomfortConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of every boiler."""
    coordinator = entry.runtime_data
    async_add_entities(
        IncomfortSensor(coordinator, heater, description)
        for heater in coordinator.heaters
        for description in SENSORS
    )


class IncomfortSensor(IncomfortEntity, SensorEntity):
    """A reading of the boiler."""

    entity_description: IncomfortSensorDescription

    def __init__(
        self,
        coordinator: IncomfortCoordinator,
        heater: int,
        description: IncomfortSensorDescription,
    ) -> None:
        """Set up the sensor."""
        super().__init__(coordinator, heater)
        self.entity_description = description
        self._attr_unique_id = f"{self._prefix}_{description.key}"

    @property
    def native_value(self) -> StateType:
        """Return the reading."""
        data = self.heater_data
        return None if data is None else self.entity_description.value_fn(data)

    @property
    def available(self) -> bool:
        """A reading the boiler does not send makes the sensor unavailable."""
        return super().available and (
            self.entity_description.optional or self.native_value is not None
        )
