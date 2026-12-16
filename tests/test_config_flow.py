"""Tests of the config flow."""

from __future__ import annotations

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import BASE, CONNECTION, HEATERLIST, body
from custom_components.incomfort_local.const import DOMAIN


async def _submit(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    return await hass.config_entries.flow.async_configure(result["flow_id"], CONNECTION)


async def test_create_entry_with_placeholder_serial(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The placeholder serial in the list does not stop the setup."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", json=HEATERLIST)
    aioclient_mock.get(f"{BASE}/data.json?heater=0", text=body())
    result = await _submit(hass)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == CONNECTION


async def test_invalid_auth(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A refused login is reported as such."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", status=401)
    result = await _submit(hass)
    assert result["errors"] == {"base": "invalid_auth"}


async def test_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A gateway that does not answer is reported as such."""
    aioclient_mock.get(f"{BASE}/heaterlist.json", status=500)
    aioclient_mock.get(f"{BASE}/data.json?heater=0", status=500)
    result = await _submit(hass)
    assert result["errors"] == {"base": "cannot_connect"}


async def test_already_configured(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The same gateway cannot be added twice."""
    entry.add_to_hass(hass)
    result = await _submit(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
