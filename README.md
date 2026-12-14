# CTA Heat Pump (`hass_cta`)

Home Assistant custom integration for **CTA AG heat pumps** over local **Modbus TCP**, configured entirely through the Home Assistant GUI (no `configuration.yaml` editing required).

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=drcursor&repository=hass_cta&category=integration)
<!-- ha-marketplace:exclude-end -->

## Features

- **GUI setup & reconfiguration:** Configure host/IP, port (`502`), Modbus unit/slave ID (`1`), and polling options directly in **Settings → Devices & services**.
- **Read telemetry (`sensor`):**
  - Outdoor, heating flow/return, source entry/exit, DHW tank top, HC1/HC2 flow, and buffer temperatures (disconnected `-99.8 °C` sensors are reported as `unavailable` instead of bogus negative values).
  - Active DHW and HC1 flow target setpoints.
  - Compressor speed (`Hz`), electrical power (`kW`), and current (`A`).
  - Lifetime thermal and electrical energy counters (`kWh`, `total_increasing` for Energy Dashboard) plus calculated lifetime efficiency (COP).
  - Unit status, Heat pump FSM, and raw holding mode diagnostic registers (`1003`, `1013`, `1063`).
- **Write control (`switch`, `select`, `button` & actions):**
  - `switch`: Heating (`1003`, active on `Automatic`/`Comfort`/`Reduced`, turns off to `Off/Frost` `4` and on to `Comfort` `2`), Hot water / DHW (`1013`, active for both `On` and `Push`), Cooling (`1063`, `On` = `1`, `Off` = `0`).
  - `select`: **Heating mode** (`1003`: `Automatic` = `1`, `Comfort` = `2`, `Reduced` = `3`, `Off/Frost` = `4`) and **Hot water mode** (`1013`: `On` = `1`, `Off` = `2`, `Push` = `3`).
  - `button`: **Hot water push** (triggers one-time immediate DHW `Push` by writing `3` to `1013`).
  - Actions `hass_cta.read_register` and `hass_cta.write_register` for reading or writing additional holding/input registers from automations or Developer Tools.

<!-- ha-marketplace:exclude-start -->
## Installation

### Home Assistant Marketplace / HACS (Custom Repository)

1. Click the **Open repository in Marketplace** badge above, or open **Marketplace / HACS → ⋮ → Custom repositories**.
2. Add `https://github.com/drcursor/hass_cta` with category **Integration**.
3. Install **CTA Heat Pump** and restart Home Assistant.

### Manual

Copy `custom_components/hass_cta` into `<config>/custom_components/hass_cta` and restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration (GUI)

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=hass_cta)

1. Go to **Settings → Devices & services → Add integration → CTA Heat Pump**.
2. Enter your heat pump's **IP address / hostname**, **Modbus TCP port** (`502`), and **Slave / unit ID** (`1`).
3. Use **Configure** on the integration card to adjust poll interval, request timeout, or inter-request pause, or **Reconfigure** to change the IP/port later.

> **Note:** If you previously configured CTA registers manually under `modbus:` in `configuration.yaml`, remove or disable that YAML block before adding `hass_cta` so both do not poll the heat pump concurrently.
