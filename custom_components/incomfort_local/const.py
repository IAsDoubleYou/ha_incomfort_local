"""Constants for the Intergas InComfort (local) integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "incomfort_local"
PLATFORMS = [Platform.BINARY_SENSOR, Platform.CLIMATE, Platform.SENSOR]
SCAN_INTERVAL = timedelta(seconds=30)
