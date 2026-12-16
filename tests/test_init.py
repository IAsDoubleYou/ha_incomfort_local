"""Tests of the entities, through a loaded entry."""

from __future__ import annotations

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import BASE, HEATERLIST, HOST, body


async def _load(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    text: str,
) -> None:
    aioclient_mock.get(f"{BASE}/heaterlist.json", json=HEATERLIST)
    aioclient_mock.get(f"{BASE}/data.json?heater=0", text=text)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_entities(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """The sample answer gives the expected states and unique ids."""
    await _load(hass, entry, aioclient_mock, body())
    assert entry.state is ConfigEntryState.LOADED

    registry = er.async_get(hass)
    unique_ids = {e.unique_id for e in registry.entities.values()}
    assert f"{HOST}_heater0_room1" in unique_ids
    assert f"{HOST}_heater0_ch_pressure" in unique_ids
    assert not any("room2" in unique_id for unique_id in unique_ids)

    climate = hass.states.get("climate.thermostat_1")
    assert climate is not None
    assert climate.state == "heat"
    assert climate.attributes["current_temperature"] == 22.0
    assert climate.attributes["temperature"] == 9.5
    assert climate.attributes["hvac_action"] == "idle"
    assert hass.states.get("sensor.boiler_temperature").state == "20.45"
    assert hass.states.get("sensor.boiler_tap_temperature").state == "16.4"
    assert hass.states.get("sensor.boiler_pressure").state == "1.34"
    assert hass.states.get("sensor.boiler_status").state == "standby"
    assert hass.states.get("binary_sensor.boiler_burner").state == "off"


async def test_set_temperature(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """Setting the temperature sends the override and refreshes."""
    await _load(hass, entry, aioclient_mock, body())
    aioclient_mock.get(
        f"{BASE}/data.json?heater=0&thermostat=0&setpoint=105", text=body()
    )
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.thermostat_1", "temperature": 15.5},
        blocking=True,
    )
    assert any("setpoint=105" in str(call[1]) for call in aioclient_mock.mock_calls)


async def test_gateway_down(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """A gateway that cannot be reached makes the entry retry."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", status=500)
    aioclient_mock.get(f"{BASE}/data.json?heater=0", status=500)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_devices(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """The gateway, the boiler and the thermostat are devices of their own."""
    await _load(hass, entry, aioclient_mock, body())
    registry = dr.async_get(hass)
    gateway = registry.async_get_device_by_identifier(
        ("incomfort_local", HOST), entry.entry_id
    )
    boiler = registry.async_get_device_by_identifier(
        ("incomfort_local", f"{HOST}_heater0"), entry.entry_id
    )
    thermostat = registry.async_get_device_by_identifier(
        ("incomfort_local", f"{HOST}_heater0_room1"), entry.entry_id
    )
    assert gateway is not None
    assert gateway.name == "RFGateway"
    assert boiler is not None
    assert boiler.via_device_id == gateway.id
    assert thermostat is not None
    assert thermostat.name == "Thermostat 1"
    assert thermostat.via_device_id == boiler.id
