"""Fixtures for the InComfort (local) tests."""

from __future__ import annotations

import json
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.incomfort_local.const import DOMAIN

HOST = "gateway.local"
CONNECTION = {"host": HOST, "username": "test_user", "password": "test_pass"}

# One answer of a real gateway.
DATA: dict[str, Any] = {
    "nodenr": 1, "ch_temp_lsb": 253, "ch_temp_msb": 7,
    "tap_temp_lsb": 104, "tap_temp_msb": 6,
    "ch_pressure_lsb": 134, "ch_pressure_msb": 0,
    "room_temp_1_lsb": 154, "room_temp_1_msb": 8,
    "room_temp_set_1_lsb": 182, "room_temp_set_1_msb": 3,
    "room_temp_2_lsb": 255, "room_temp_2_msb": 127,
    "room_temp_set_2_lsb": 255, "room_temp_set_2_msb": 127,
    "displ_code": 126, "IO": 0,
    "serial_year": 0, "serial_month": 0, "serial_line": 0,
    "serial_sn1": 0, "serial_sn2": 0, "serial_sn3": 0,
    "room_set_ovr_1_msb": 3, "room_set_ovr_1_lsb": 182,
    "room_set_ovr_2_msb": 0, "room_set_ovr_2_lsb": 0,
    "rf_message_rssi": 33, "rfstatus_cntr": 0,
}  # fmt: skip
HEATERLIST = {"heaterlist": ["000W00000", None, None, None, None, None, None, None]}

BASE = f"http://{HOST}/protect"


def body(**changes: Any) -> str:
    """Return DATA as the gateway sends it, with some keys changed."""
    return json.dumps({**DATA, **changes})


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant find the integration in this repository."""


@pytest.fixture
def entry() -> MockConfigEntry:
    """Return a config entry for the gateway."""
    return MockConfigEntry(domain=DOMAIN, data=CONNECTION, unique_id=HOST, title=HOST)
