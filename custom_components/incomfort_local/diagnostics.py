"""Diagnostics of the Intergas InComfort (local) integration."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .coordinator import IncomfortConfigEntry

# Where the gateway is and how to log in. The title and the unique ID of the
# entry are the host, so they are masked as well.
TO_REDACT = {CONF_HOST, CONF_USERNAME, CONF_PASSWORD}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: IncomfortConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry.

    The address and the credentials are masked, and so are the serial numbers
    of the boilers. What the boilers report is included: it is what is needed
    to see why a value looks wrong.
    """
    coordinator = entry.runtime_data
    return {
        "entry": {
            "version": entry.version,
            "title": "**REDACTED**",
            "unique_id": "**REDACTED**",
            "data": async_redact_data(dict(entry.data), TO_REDACT),
        },
        "heaters": {
            str(index): {
                "has_real_serial_number": coordinator.heaters.get(index) is not None,
                "data": asdict(data),
                "status": data.status,
            }
            for index, data in coordinator.data.items()
        },
    }
