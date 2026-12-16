"""Client for the Lan2RF gateway, and decoding of what it reports.

The gateway lists its boilers by position (heater 0, 1, ...). Some gateways
report the placeholder serial number 000W00000 for a boiler that works fine,
so nothing here depends on the serial number.
"""

from __future__ import annotations

from dataclasses import dataclass
from http import HTTPStatus
import json
from typing import Any

import aiohttp

NULL_SERIAL = "000W00000"
TIMEOUT = aiohttp.ClientTimeout(total=20)
MIN_SETPOINT = 5.0
MAX_SETPOINT = 30.0

# 127 * 256 + 255: the value the gateway sends for something that is not there.
_NOT_PRESENT = 32767

_BURNER = 0x08
_FAULT = 0x01
_PUMP = 0x02
_TAP = 0x04

DISPLAY_CODES = {
    0: "opentherm",
    15: "boiler_ext",
    24: "frost",
    37: "central_heating_rf",
    51: "tapwater_int",
    85: "sensor_test",
    102: "central_heating",
    103: "central_heating_wait",
    104: "central_heating_low",
    106: "hp_error_recovery",
    126: "standby",
    127: "off",
    153: "postrun_boiler",
    170: "service",
    204: "tapwater",
    230: "starting_ch",
    231: "postrun_ch",
    240: "boiler_int",
    255: "buffer",
}


class IncomfortError(Exception):
    """Base class for gateway errors."""


class CannotConnectError(IncomfortError):
    """The gateway did not give a usable answer."""


class InvalidAuthError(IncomfortError):
    """The gateway refused the user name or password."""


def decode(data: dict[str, Any], key: str) -> float | None:
    """Return a value sent as msb and lsb, or None if it is not present."""
    raw = data[f"{key}_msb"] * 256 + data[f"{key}_lsb"]
    return None if raw == _NOT_PRESENT else raw / 100


@dataclass(frozen=True, slots=True)
class Room:
    """One room thermostat."""

    temperature: float
    setpoint: float | None
    override: float | None


@dataclass(frozen=True, slots=True)
class HeaterData:
    """What the gateway reports about one boiler."""

    ch_temp: float | None
    tap_temp: float | None
    pressure: float | None
    display_code: int
    is_burning: bool
    is_failed: bool
    is_pumping: bool
    is_tapping: bool
    rssi: int | None
    rooms: dict[int, Room]

    @property
    def status(self) -> str:
        """Return the display code as text; a fault is just 'fault'."""
        if self.is_failed:
            return "fault"
        return DISPLAY_CODES.get(self.display_code, f"unknown_{self.display_code}")

    @property
    def fault_code(self) -> int | None:
        """Return the fault code (the E number), while the boiler is locked out."""
        return self.display_code if self.is_failed else None


def parse_heater(data: dict[str, Any]) -> HeaterData:
    """Decode the answer of data.json."""
    rooms: dict[int, Room] = {}
    for number in (1, 2):
        temperature = decode(data, f"room_temp_{number}")
        if temperature is None:
            continue
        override = decode(data, f"room_set_ovr_{number}")
        rooms[number] = Room(
            temperature=temperature,
            setpoint=decode(data, f"room_temp_set_{number}"),
            # 0 means no override is set (a thermostat that is not there says 0).
            override=override or None,
        )
    io = data["IO"]
    return HeaterData(
        ch_temp=decode(data, "ch_temp"),
        tap_temp=decode(data, "tap_temp"),
        pressure=decode(data, "ch_pressure"),
        display_code=data["displ_code"],
        is_burning=bool(io & _BURNER),
        is_failed=bool(io & _FAULT),
        is_pumping=bool(io & _PUMP),
        is_tapping=bool(io & _TAP),
        rssi=data.get("rf_message_rssi"),
        rooms=rooms,
    )


class Gateway:
    """Talks to one Lan2RF gateway."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str,
        password: str,
    ) -> None:
        """Remember how to reach the gateway."""
        self._session = session
        self.host = host
        self._headers = {"Authorization": aiohttp.encode_basic_auth(username, password)}

    async def _get(self, path: str) -> dict[str, Any]:
        """Fetch a JSON document from the protected part of the gateway."""
        try:
            async with self._session.get(
                f"http://{self.host}/protect/{path}",
                headers=self._headers,
                timeout=TIMEOUT,
            ) as response:
                if response.status == HTTPStatus.UNAUTHORIZED:
                    raise InvalidAuthError
                if response.status != HTTPStatus.OK:
                    raise CannotConnectError(f"HTTP {response.status}")
                text = await response.text()
            # Some firmware puts a stray backslash in the serial number, which
            # is not valid JSON.
            result = json.loads(text.replace("\\", "0"))
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise CannotConnectError(str(err)) from err
        if not isinstance(result, dict):
            raise CannotConnectError("Unexpected answer")
        return result

    async def async_get_heaters(self) -> dict[int, str | None]:
        """Return the boilers by index, with the serial number if it is real.

        Every index that is not null counts, whatever its value is. If the list
        cannot be read, there is assumed to be one boiler, at index 0.
        """
        try:
            listed = (await self._get("heaterlist.json")).get("heaterlist")
        except CannotConnectError:
            listed = None
        heaters: dict[int, str | None] = {}
        if isinstance(listed, list):
            for index, serial in enumerate(listed):
                if serial is not None:
                    heaters[index] = None if serial == NULL_SERIAL else str(serial)
        return heaters or {0: None}

    async def async_get_data(self, heater: int) -> HeaterData:
        """Read one boiler."""
        try:
            return parse_heater(await self._get(f"data.json?heater={heater}"))
        except (KeyError, TypeError) as err:
            raise CannotConnectError(f"Unexpected answer: {err}") from err

    async def async_set_override(self, heater: int, room: int, temp: float) -> None:
        """Set the temperature a room thermostat is to reach."""
        if not MIN_SETPOINT <= temp <= MAX_SETPOINT:
            raise ValueError(f"{temp} is outside {MIN_SETPOINT}-{MAX_SETPOINT}")
        await self._get(
            f"data.json?heater={heater}&thermostat={room - 1}"
            f"&setpoint={round((temp - MIN_SETPOINT) * 10)}"
        )
