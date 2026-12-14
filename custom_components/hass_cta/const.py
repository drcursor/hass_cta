"""Constants and Modbus register definitions for CTA Heat Pump."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

DOMAIN = "hass_cta"

CONF_SLAVE = "slave"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_TIMEOUT = "timeout"
CONF_MESSAGE_WAIT_MS = "message_wait_ms"

DEFAULT_NAME = "CTA Heat Pump"
DEFAULT_PORT = 502
DEFAULT_SLAVE = 1
DEFAULT_SCAN_INTERVAL = 30
DEFAULT_TIMEOUT = 3
DEFAULT_MESSAGE_WAIT_MS = 150

DISCONNECTED_TEMP_SENTINEL = -99.8

HEATING_MODE_REGISTER = 1003
HEATING_MODE_AUTO = 1
HEATING_MODE_COMFORT = 2
HEATING_MODE_REDUCED = 3
HEATING_MODE_OFF = 4
HEATING_MODE_OPTIONS: dict[str, int] = {
    "Automatic": HEATING_MODE_AUTO,
    "Comfort": HEATING_MODE_COMFORT,
    "Reduced": HEATING_MODE_REDUCED,
    "Off/Frost": HEATING_MODE_OFF,
}

DHW_MODE_REGISTER = 1013
DHW_MODE_ON = 1
DHW_MODE_OFF = 2
DHW_MODE_PUSH = 3
DHW_MODE_OPTIONS: dict[str, int] = {
    "On": DHW_MODE_ON,
    "Off": DHW_MODE_OFF,
    "Push": DHW_MODE_PUSH,
}
DHW_VALUE_TO_OPTION: dict[int, str] = {v: k for k, v in DHW_MODE_OPTIONS.items()}

COOLING_MODE_REGISTER = 1063
COOLING_MODE_OFF = 0
COOLING_MODE_ON = 1


class RegisterInputType(StrEnum):
    """Modbus register bank."""

    INPUT = "input"
    HOLDING = "holding"


class RegisterDataType(StrEnum):
    """Supported Modbus register encodings."""

    FLOAT32 = "float32"
    UINT32 = "uint32"
    INT32 = "int32"
    INT16 = "int16"
    UINT16 = "uint16"

    @property
    def register_count(self) -> int:
        """Return the number of 16-bit Modbus registers consumed."""
        if self in (
            RegisterDataType.FLOAT32,
            RegisterDataType.UINT32,
            RegisterDataType.INT32,
        ):
            return 2
        return 1


@dataclass(frozen=True, slots=True)
class CtaRegisterDef:
    """Definition of a single readable CTA Modbus register."""

    key: str
    name: str
    address: int
    input_type: RegisterInputType
    data_type: RegisterDataType
    swap_word: bool = False
    precision: int | None = None
    unit: str | None = None
    device_class: str | None = None
    state_class: str | None = None
    entity_category: str | None = None
    enabled_default: bool = True
    icon: str | None = None


@dataclass(frozen=True, slots=True)
class CtaSwitchDef:
    """Definition of a writable CTA Modbus holding switch."""

    key: str
    name: str
    address: int
    command_on: int
    command_off: int
    on_values: tuple[int, ...] | None = None
    icon: str | None = "mdi:toggle-switch"

    def is_active(self, value: int) -> bool:
        """Return True when the raw register value represents an active state."""
        allowed = self.on_values if self.on_values is not None else (self.command_on,)
        return value in allowed


@dataclass(frozen=True, slots=True)
class CtaSelectDef:
    """Definition of a writable CTA Modbus mode selector."""

    key: str
    name: str
    address: int
    diag_key: str
    options: dict[str, int]
    icon: str | None = None

    @property
    def value_to_option(self) -> dict[int, str]:
        """Return reverse mapping from register integer to option label."""
        return {v: k for k, v in self.options.items()}


INPUT_REGISTERS: tuple[CtaRegisterDef, ...] = (
    CtaRegisterDef(
        key="outdoor_temperature",
        name="Outdoor temperature",
        address=2000,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="heating_flow_temperature",
        name="Heating flow temperature",
        address=2002,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="heating_return_temperature",
        name="Heating return temperature",
        address=2004,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="source_entry_temperature",
        name="Source entry temperature",
        address=2006,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="source_exit_temperature",
        name="Source exit temperature",
        address=2008,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="dhw_tank_temperature",
        name="DHW tank temperature",
        address=2010,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="heating_buffer_temperature",
        name="Heating buffer temperature",
        address=2014,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
        enabled_default=False,
    ),
    CtaRegisterDef(
        key="hc1_flow_temperature",
        name="HC1 flow temperature",
        address=2018,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="hc2_flow_temperature",
        name="HC2 flow temperature",
        address=2020,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
        enabled_default=False,
    ),
    CtaRegisterDef(
        key="compressor_speed",
        name="Compressor speed",
        address=2030,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=0,
        unit="Hz",
        device_class="frequency",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="compressor_power",
        name="Compressor power",
        address=2032,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=3,
        unit="kW",
        device_class="power",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="compressor_current",
        name="Compressor current",
        address=2034,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="A",
        device_class="current",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="thermal_energy_total",
        name="Thermal energy total",
        address=2060,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.UINT32,
        swap_word=True,
        precision=0,
        unit="kWh",
        device_class="energy",
        state_class="total_increasing",
    ),
    CtaRegisterDef(
        key="thermal_energy_heating",
        name="Thermal energy heating",
        address=2068,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.UINT32,
        swap_word=True,
        precision=0,
        unit="kWh",
        device_class="energy",
        state_class="total_increasing",
    ),
    CtaRegisterDef(
        key="thermal_energy_dhw",
        name="Thermal energy DHW",
        address=2070,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.UINT32,
        swap_word=True,
        precision=0,
        unit="kWh",
        device_class="energy",
        state_class="total_increasing",
    ),
    CtaRegisterDef(
        key="electrical_energy_total",
        name="Electrical energy total",
        address=2074,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.UINT32,
        swap_word=True,
        precision=0,
        unit="kWh",
        device_class="energy",
        state_class="total_increasing",
    ),
    CtaRegisterDef(
        key="dhw_target_active",
        name="DHW setpoint active",
        address=2156,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="hc1_flow_target",
        name="HC1 flow target",
        address=2158,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.FLOAT32,
        swap_word=True,
        precision=1,
        unit="°C",
        device_class="temperature",
        state_class="measurement",
    ),
    CtaRegisterDef(
        key="unit_status",
        name="Unit status",
        address=2202,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.INT32,
        swap_word=True,
        entity_category="diagnostic",
        icon="mdi:state-machine",
    ),
    CtaRegisterDef(
        key="heatpump_fsm",
        name="Heat pump FSM",
        address=2204,
        input_type=RegisterInputType.INPUT,
        data_type=RegisterDataType.INT16,
        swap_word=False,
        entity_category="diagnostic",
        icon="mdi:state-machine",
    ),
)

HOLDING_DIAGNOSTIC_REGISTERS: tuple[CtaRegisterDef, ...] = (
    CtaRegisterDef(
        key="heating_mode_raw",
        name="Heating mode raw (reg 1003)",
        address=HEATING_MODE_REGISTER,
        input_type=RegisterInputType.HOLDING,
        data_type=RegisterDataType.INT16,
        entity_category="diagnostic",
        icon="mdi:numeric",
    ),
    CtaRegisterDef(
        key="dhw_mode_raw",
        name="DHW mode raw (reg 1013)",
        address=DHW_MODE_REGISTER,
        input_type=RegisterInputType.HOLDING,
        data_type=RegisterDataType.INT16,
        entity_category="diagnostic",
        icon="mdi:numeric",
    ),
    CtaRegisterDef(
        key="cooling_mode_raw",
        name="Cooling mode raw (reg 1063)",
        address=COOLING_MODE_REGISTER,
        input_type=RegisterInputType.HOLDING,
        data_type=RegisterDataType.INT16,
        entity_category="diagnostic",
        icon="mdi:numeric",
    ),
)

ALL_POLL_REGISTERS: tuple[CtaRegisterDef, ...] = (
    *INPUT_REGISTERS,
    *HOLDING_DIAGNOSTIC_REGISTERS,
)

SWITCHES: tuple[CtaSwitchDef, ...] = (
    CtaSwitchDef(
        key="heating_enable",
        name="Heating",
        address=HEATING_MODE_REGISTER,
        command_on=HEATING_MODE_COMFORT,
        command_off=HEATING_MODE_OFF,
        on_values=(HEATING_MODE_AUTO, HEATING_MODE_COMFORT, HEATING_MODE_REDUCED),
        icon="mdi:radiator",
    ),
    CtaSwitchDef(
        key="dhw_enable",
        name="Hot water (DHW)",
        address=DHW_MODE_REGISTER,
        command_on=DHW_MODE_ON,
        command_off=DHW_MODE_OFF,
        on_values=(DHW_MODE_ON, DHW_MODE_PUSH),
        icon="mdi:water-boiler",
    ),
    CtaSwitchDef(
        key="cooling_enable",
        name="Cooling",
        address=COOLING_MODE_REGISTER,
        command_on=COOLING_MODE_ON,
        command_off=COOLING_MODE_OFF,
        icon="mdi:snowflake",
    ),
)

SELECTS: tuple[CtaSelectDef, ...] = (
    CtaSelectDef(
        key="heating_mode",
        name="Heating mode",
        address=HEATING_MODE_REGISTER,
        diag_key="heating_mode_raw",
        options=HEATING_MODE_OPTIONS,
        icon="mdi:radiator",
    ),
    CtaSelectDef(
        key="dhw_mode",
        name="Hot water mode",
        address=DHW_MODE_REGISTER,
        diag_key="dhw_mode_raw",
        options=DHW_MODE_OPTIONS,
        icon="mdi:water-boiler",
    ),
)
