"""Tests of the diagnostics."""

from __future__ import annotations

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from homeassistant.core import HomeAssistant

from .conftest import BASE, HEATERLIST, body
from custom_components.incomfort_local.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_diagnostics_hide_the_connection(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """The address and the credentials are masked; the readings are there."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", json=HEATERLIST)
    aioclient_mock.get(f"{BASE}/data.json?heater=0", text=body())
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await async_get_config_entry_diagnostics(hass, entry)

    assert result["entry"]["data"] == {
        "host": "**REDACTED**",
        "username": "**REDACTED**",
        "password": "**REDACTED**",
    }
    assert "gateway.local" not in str(result)
    assert "test_pass" not in str(result)
    heater = result["heaters"]["0"]
    assert heater["status"] == "standby"
    assert heater["has_real_serial_number"] is False
    assert heater["data"]["ch_temp"] == 20.45
