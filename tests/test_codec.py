"""Tests for CTA Modbus register encoding and decoding."""

from __future__ import annotations

import struct

import pytest

from hass_cta.const import (
    ALL_POLL_REGISTERS,
    RegisterDataType,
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
    """All polled register keys and switch keys must be unique."""
    reg_keys = [r.key for r in ALL_POLL_REGISTERS]
    assert len(reg_keys) == len(set(reg_keys))
    sw_keys = [s.key for s in SWITCHES]
    assert len(sw_keys) == len(set(sw_keys))
