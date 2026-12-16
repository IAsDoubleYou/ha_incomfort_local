# Intergas InComfort (local) for Home Assistant

A small Home Assistant integration for an Intergas boiler behind a **Lan2RF** gateway. It talks to the gateway on your network; nothing goes through a cloud.

## Why this integration?

The built-in `incomfort` integration refuses gateways that report the placeholder serial number `000W00000` ("No heaters found"), even though the boiler works and the gateway serves live data. This integration identifies a boiler by its position on the gateway (heater 0, 1, ...) and by the gateway host, never by serial number. It has its own domain, so it can run next to the built-in integration, and it names its devices and entities the same way, so dashboards and automations need little change.

## What you get

Per boiler:

| Entity | Notes |
|---|---|
| `climate.thermostat_1` (and `_2`) | One per room thermostat that reports a temperature. Current and target temperature, 5-30 °C in steps of 0.5, heat only. |
| `sensor.boiler_temperature` | Central heating water temperature. |
| `sensor.boiler_tap_temperature` | Tap water temperature. |
| `sensor.boiler_pressure` | Central heating pressure, in bar. |
| `sensor.boiler_status` | What the display shows: `standby`, `central_heating`, `tapwater`, and so on. `fault` while the boiler is locked out. |
| `sensor.boiler_fault_code` | The fault code (the E number), only while there is a fault. Diagnostic. |
| `sensor.boiler_rssi` | RF signal. Diagnostic, disabled by default. |
| `binary_sensor.boiler_burner`, `_pump`, `_hot_water_tap`, `_fault` | |

The entity IDs above are what you get in English; they follow the language Home Assistant was set to when the integration was added.

A value the boiler does not report becomes unavailable.

### Setting the temperature

The target temperature is set as an override on the room thermostat. The thermostat reports it as its own setpoint some time later (up to minutes), so the climate entity shows the override as soon as the gateway has it, and the thermostat's own setpoint is the attribute `thermostat_setpoint`.

## Requirements

- A Lan2RF gateway with its user name and password. The integration uses the protected part of the gateway (`/protect/...`) with HTTP basic authentication.
- Home Assistant 2026.9.0 or newer. This integration closely follows the latest Home Assistant releases, so keeping Home Assistant up to date is the best way to avoid problems.

## Installation

### Using the Marketplace (Home Assistant 2026.11 and newer)

Open **Settings > Marketplace**, choose **Add from link** and enter `https://github.com/IAsDoubleYou/homeassistant-incomfort_local`. Then install **Intergas InComfort (local)**.

### Using [HACS](https://hacs.xyz/) (Home Assistant 2026.10 and older)

Open HACS, add `https://github.com/IAsDoubleYou/homeassistant-incomfort_local` as a custom repository of type **Integration**, download it and restart Home Assistant.

### Manual

Copy `custom_components/incomfort_local` to the `custom_components` folder of your Home Assistant configuration and restart Home Assistant.

## Configuration

Go to **Settings > Devices & services > Add integration**, choose **Intergas InComfort (local)** and enter the host, user name and password of the gateway. The connection is tested by reading the data of the first boiler, not the heater list.

Device and entity identifiers are built from the host of the gateway and the heater index. The serial number is shown on the device only when the gateway reports a real one.

## Diagnostics

Download the diagnostics from the integration's page to see what the gateway reports. The address, the credentials and the serial numbers are masked.

## Troubleshooting

- **"Could not connect"**: check the address, and that the gateway is reachable from Home Assistant. Open `http://<host>/protect/heaterlist.json` in a browser: it should ask for the user name and password and then show the heater list.
- **"The user name or password was refused"**: use the credentials of the gateway's web page.
- **A thermostat is missing**: a room shows up only when the boiler reports a temperature for it.
- **An unknown status**: the status shows `unknown_<code>` for a display code that is not known. Please open an issue with the code.

## Credits

The decoding of the gateway data and the list of display codes follow the [`incomfort-client`](https://github.com/jbouwh/incomfort-client) library by Jan Bouwhuis (MIT), which the built-in Home Assistant integration uses.

## Support

Open an [issue](https://github.com/IAsDoubleYou/homeassistant-incomfort_local/issues) for bugs and questions. Include the diagnostics file.
