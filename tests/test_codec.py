"""Tests for CTA Modbus register encoding and decoding."""

from __future__ import annotations

import struct

import pytest

from hass_cta.const import (
    ALL_POLL_REGISTERS,
    COOLING_MODE_OFF,
    COOLING_MODE_ON,
    DHW_MODE_OFF,
    DHW_MODE_ON,
    DHW_MODE_OPTIONS,
    DHW_MODE_PUSH,
    DHW_VALUE_TO_OPTION,
    HEATING_MODE_AUTO,
    HEATING_MODE_COMFORT,
    HEATING_MODE_OFF,
    HEATING_MODE_OPTIONS,
    HEATING_MODE_REDUCED,
    RegisterDataType,
    SELECTS,
    SWITCHES,
)
from hass_cta.modbus_client import decode_registers, encode_value


def _float32_word_swapped(val: float) -> list[int]:
    w0, w1 = struct.unpack(">HH", struct.pack(">f", val))
    return [w1, w0]


def test_float32_word_swapped_decode_and_roundtrip() -> None:
    """Word-swapped float32 matches HA modbus float32 + swap: word."""
    regs = _float32_word_swapped(35.1)
    decoded = decode_registers(regs, RegisterDataType.FLOAT32, swap_word=True, precision=1)
    assert decoded == 35.1
    assert encode_value(35.1, RegisterDataType.FLOAT32, swap_word=True) == regs


def test_negative_float32_sentinel() -> None:
    """Negative temperatures like -99.8 decode accurately."""
    regs = _float32_word_swapped(-99.8)
    decoded = decode_registers(regs, RegisterDataType.FLOAT32, swap_word=True, precision=1)
    assert decoded == -99.8


def test_uint32_and_int32_word_swapped() -> None:
    """32-bit unsigned and signed integers roundtrip with word swap."""
    regs_u = encode_value(74200, RegisterDataType.UINT32, swap_word=True)
    assert decode_registers(regs_u, RegisterDataType.UINT32, swap_word=True) == 74200

    regs_s = encode_value(-123456, RegisterDataType.INT32, swap_word=True)
    assert decode_registers(regs_s, RegisterDataType.INT32, swap_word=True) == -123456


def test_int16_and_uint16() -> None:
    """16-bit signed and unsigned values decode properly."""
    regs = encode_value(-5, RegisterDataType.INT16)
    assert decode_registers(regs, RegisterDataType.INT16) == -5
    assert decode_registers([65530], RegisterDataType.UINT16) == 65530


def test_short_register_list_raises() -> None:
    """Decoding fewer registers than required raises ValueError."""
    with pytest.raises(ValueError):
        decode_registers([1], RegisterDataType.FLOAT32, swap_word=True)


def test_register_keys_unique() -> None:
    """All polled register, switch, and select keys must be unique."""
    reg_keys = [r.key for r in ALL_POLL_REGISTERS]
    assert len(reg_keys) == len(set(reg_keys))
    sw_keys = [s.key for s in SWITCHES]
    assert len(sw_keys) == len(set(sw_keys))
    sel_keys = [s.key for s in SELECTS]
    assert len(sel_keys) == len(set(sel_keys))


def test_mode_switches_and_select_mappings() -> None:
    """Heating, DHW, and Cooling switches and selectors reflect verified registers."""
    heating = next(s for s in SWITCHES if s.key == "heating_enable")
    dhw = next(s for s in SWITCHES if s.key == "dhw_enable")
    cooling = next(s for s in SWITCHES if s.key == "cooling_enable")

    assert heating.address == 1003
    assert heating.is_active(HEATING_MODE_AUTO) is True
    assert heating.is_active(HEATING_MODE_COMFORT) is True
    assert heating.is_active(HEATING_MODE_REDUCED) is True
    assert heating.is_active(HEATING_MODE_OFF) is False

    assert dhw.address == 1013
    assert dhw.is_active(DHW_MODE_ON) is True
    assert dhw.is_active(DHW_MODE_PUSH) is True
    assert dhw.is_active(DHW_MODE_OFF) is False

    assert cooling.address == 1063
    assert cooling.is_active(COOLING_MODE_ON) is True
    assert cooling.is_active(COOLING_MODE_OFF) is False

    assert HEATING_MODE_OPTIONS == {
        "Automatic": 1,
        "Comfort": 2,
        "Reduced": 3,
        "Off/Frost": 4,
    }
    assert DHW_MODE_OPTIONS == {"On": 1, "Off": 2, "Push": 3}
    assert DHW_VALUE_TO_OPTION == {1: "On", 2: "Off", 3: "Push"}

    heating_sel = next(s for s in SELECTS if s.key == "heating_mode")
    assert heating_sel.value_to_option == {
        1: "Automatic",
        2: "Comfort",
        3: "Reduced",
        4: "Off/Frost",
    }
