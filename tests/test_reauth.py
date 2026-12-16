"""Tests of signing in again after the password changed."""

from __future__ import annotations

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import BASE, HEATERLIST, body
from custom_components.incomfort_local.const import DOMAIN

NEW = {"username": "test_user", "password": "new_pass"}


def _answer(aioclient_mock: AiohttpClientMocker, status: int = 200) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE}/heaterlist.json", json=HEATERLIST, status=status)
    aioclient_mock.get(f"{BASE}/data.json?heater=0", text=body(), status=status)


async def test_refused_while_polling_asks_to_sign_in(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """A 401 during a poll starts the flow, which stores the new password."""
    _answer(aioclient_mock)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    _answer(aioclient_mock, 401)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]

    refused = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], NEW)
    assert refused["errors"] == {"base": "invalid_auth"}

    _answer(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], NEW)
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data["password"] == "new_pass"
    assert entry.data["host"] == "gateway.local"
    assert entry.state is ConfigEntryState.LOADED


async def test_refused_at_setup_asks_to_sign_in(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """A 401 at start-up does the same."""
    _answer(aioclient_mock, 401)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert hass.config_entries.flow.async_progress_by_handler(DOMAIN)
