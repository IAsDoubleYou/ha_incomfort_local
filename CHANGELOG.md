# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.1] - 2026-12-17

### Changed
- Releases now carry a zip file (`homeassistant-ha_incomfort_local.zip`), which the Marketplace and HACS install and which is counted by the download badges. The integration itself is unchanged.

## [0.1.0] - 2026-12-17

First release.

### Added
- Boilers behind a Lan2RF gateway, found by index instead of serial number, so a gateway that reports the placeholder serial number `000W00000` works.
- A climate entity per room thermostat, to read and set the temperature.
- Sensors for the central heating and tap water temperature, the pressure, the status, the fault code and the RF signal; binary sensors for the burner, the pump, tap water and a fault.
- Devices and entities named like the built-in `incomfort` integration.
- Asks to sign in again when the gateway refuses the credentials.
- Diagnostics, with the address, the credentials and the serial numbers masked.

[0.1.1]: https://github.com/IAsDoubleYou/ha_incomfort_local/releases/tag/v0.1.1
[0.1.0]: https://github.com/IAsDoubleYou/ha_incomfort_local/releases/tag/v0.1.0
