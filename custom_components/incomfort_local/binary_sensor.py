"""Binary sensors of the boiler."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import HeaterData
from .coordinator import IncomfortConfigEntry, IncomfortCoordinator
from .entity import IncomfortEntity


@dataclass(frozen=True, kw_only=True)
class IncomfortBinarySensorDescription(BinarySensorEntityDescription):
    """A binary sensor and the flag it shows."""

    value_fn: Callable[[HeaterData], bool]


BINARY_SENSORS = (
    IncomfortBinarySensorDescription(
        key="burner",
        translation_key="burner",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda data: data.is_burning,
    ),
    IncomfortBinarySensorDescription(
        key="pump",
        translation_key="pump",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda data: data.is_pumping,
    ),
    IncomfortBinarySensorDescription(
        key="tapwater",
        translation_key="tapwater",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda data: data.is_tapping,
    ),
    IncomfortBinarySensorDescription(
        key="fault",
        translation_key="fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda data: data.is_failed,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IncomfortConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors of every boiler."""
    coordinator = entry.runtime_data
    async_add_entities(
        IncomfortBinarySensor(coordinator, heater, description)
        for heater in coordinator.heaters
        for description in BINARY_SENSORS
    )


class IncomfortBinarySensor(IncomfortEntity, BinarySensorEntity):
    """A state of the boiler."""

    entity_description: IncomfortBinarySensorDescription

    def __init__(
        self,
        coordinator: IncomfortCoordinator,
        heater: int,
        description: IncomfortBinarySensorDescription,
    ) -> None:
        """Set up the binary sensor."""
        super().__init__(coordinator, heater)
        self.entity_description = description
        self._attr_unique_id = f"{self._prefix}_{description.key}"

    @property
    def is_on(self) -> bool | None:
        """Return the state."""
        data = self.heater_data
        return None if data is None else self.entity_description.value_fn(data)
