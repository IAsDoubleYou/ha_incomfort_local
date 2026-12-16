"""Tests of the decoding and of the requests."""

from __future__ import annotations

import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .conftest import BASE, DATA, HEATERLIST, HOST, body
from custom_components.incomfort_local.client import (
    CannotConnectError,
    Gateway,
    InvalidAuthError,
    parse_heater,
)


def test_decode_sample() -> None:
    """The answer of a real gateway decodes to what the boiler shows."""
    data = parse_heater(DATA)
    assert data.ch_temp == 20.45
    assert data.tap_temp == 16.40
    assert data.pressure == 1.34
    assert data.status == "standby"
    assert data.fault_code is None
    assert not data.is_burning
    assert not data.is_pumping
    assert not data.is_tapping
    assert set(data.rooms) == {1}
    assert data.rooms[1].temperature == 22.02
    assert data.rooms[1].setpoint == 9.50
    assert data.rooms[1].override == 9.50


def test_io_bits() -> None:
    """Each bit of IO is its own flag."""
    assert parse_heater({**DATA, "IO": 0x0E}).is_burning
    assert parse_heater({**DATA, "IO": 0x02}).is_pumping
    assert parse_heater({**DATA, "IO": 0x04}).is_tapping


def test_fault_uses_display_code_as_fault_code() -> None:
    """With the fault bit set, the display code is the E number."""
    data = parse_heater({**DATA, "IO": 0x01, "displ_code": 4})
    assert data.status == "fault"
    assert data.fault_code == 4


def test_unknown_display_code() -> None:
    """A code that is not in the table does not break anything."""
    assert parse_heater({**DATA, "displ_code": 7}).status == "unknown_7"


def test_not_present_value() -> None:
    """0x7FFF means there is no such value."""
    data = parse_heater({**DATA, "tap_temp_msb": 127, "tap_temp_lsb": 255})
    assert data.tap_temp is None


async def test_heaters_ignore_placeholder_serial(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A boiler with serial 000W00000 is still a boiler."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", json=HEATERLIST)
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    assert await gateway.async_get_heaters() == {0: None}


async def test_heaters_real_serial_and_gaps(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Every index that is not null counts."""
    listed = {"heaterlist": ["123W45678", None, "000W00000"]}
    aioclient_mock.get(f"{BASE}/heaterlist.json", json=listed)
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    assert await gateway.async_get_heaters() == {0: "123W45678", 2: None}


async def test_heaters_fall_back_to_index_0(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """If the list cannot be read, there is one boiler."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", status=500)
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    assert await gateway.async_get_heaters() == {0: None}


async def test_stray_backslash_is_tolerated(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A backslash in the answer must not make it unreadable."""
    aioclient_mock.get(
        f"{BASE}/data.json?heater=0", text=body().replace('"nodenr"', '"no\\denr"')
    )
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    assert (await gateway.async_get_data(0)).ch_temp == 20.45


async def test_errors(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """401 is a bad login, anything else a bad connection."""
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    aioclient_mock.get(f"{BASE}/data.json?heater=0", status=401)
    with pytest.raises(InvalidAuthError):
        await gateway.async_get_data(0)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE}/data.json?heater=0", text="not json")
    with pytest.raises(CannotConnectError):
        await gateway.async_get_data(0)


@pytest.mark.parametrize(("temp", "raw"), [(15.5, 105), (5.0, 0), (30.0, 250)])
async def test_set_override_formula(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    temp: float,
    raw: int,
) -> None:
    """The setpoint sent is (temperature - 5) * 10, for thermostat 0 or 1."""
    aioclient_mock.get(
        f"{BASE}/data.json?heater=0&thermostat=1&setpoint={raw}", text=body()
    )
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    await gateway.async_set_override(0, 2, temp)
    assert aioclient_mock.call_count == 1


async def test_set_override_range(hass: HomeAssistant) -> None:
    """A temperature outside 5-30 is not sent."""
    gateway = Gateway(async_get_clientsession(hass), HOST, "u", "p")
    with pytest.raises(ValueError, match="outside"):
        await gateway.async_set_override(0, 1, 31)
