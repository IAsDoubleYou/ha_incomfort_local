"""Base class of the entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import HeaterData
from .const import DOMAIN
from .coordinator import IncomfortCoordinator


def boiler_device_info(coordinator: IncomfortCoordinator, heater: int) -> DeviceInfo:
    """Describe the device of a boiler. Named like the built-in integration."""
    return DeviceInfo(
        identifiers={(DOMAIN, f"{coordinator.gateway.host}_heater{heater}")},
        manufacturer="Intergas",
        model="InComfort (Lan2RF)",
        name="Boiler" if heater == 0 else f"Boiler {heater + 1}",
        serial_number=coordinator.heaters.get(heater),
    )


class IncomfortEntity(CoordinatorEntity[IncomfortCoordinator]):
    """An entity of one boiler. Identified by gateway host and index only."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: IncomfortCoordinator, heater: int) -> None:
        """Link the entity to its boiler's device."""
        super().__init__(coordinator)
        self.heater = heater
        self._prefix = f"{coordinator.gateway.host}_heater{heater}"
        self._attr_device_info = boiler_device_info(coordinator, heater)

    @property
    def heater_data(self) -> HeaterData | None:
        """Return the latest reading of the boiler."""
        return self.coordinator.data.get(self.heater)
