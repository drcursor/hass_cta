"""Tests for CtaModbusClient read/write and pymodbus version compatibility."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from hass_cta.const import ALL_POLL_REGISTERS, RegisterDataType, RegisterInputType
from hass_cta.modbus_client import (
    CtaConnectionError,
    CtaModbusClient,
    CtaModbusError,
    encode_value,
)


@dataclass
class _FakeResponse:
    registers: list[int]
    error: bool = False

    def isError(self) -> bool:
        return self.error


class _FakeAsyncClientDeviceId:
    """Simulates pymodbus >=3.10 using device_id=."""

    def __init__(self) -> None:
        self.connected = False
        self.writes: list[tuple[int, int, int]] = []
        self.fail_addresses: set[int] = set()

    async def connect(self) -> bool:
        self.connected = True
        return True

    def close(self) -> None:
        self.connected = False

    async def read_input_registers(self, *, address: int, count: int, device_id: int):
        if address in self.fail_addresses:
            return _FakeResponse([], error=True)
        reg_def = next(
            (r for r in ALL_POLL_REGISTERS if r.address == address and r.input_type == RegisterInputType.INPUT),
            None,
        )
        if reg_def and reg_def.data_type == RegisterDataType.FLOAT32:
            return _FakeResponse(encode_value(21.5, RegisterDataType.FLOAT32, swap_word=True))
        if reg_def and reg_def.data_type in (RegisterDataType.UINT32, RegisterDataType.INT32):
            return _FakeResponse(encode_value(100, reg_def.data_type, swap_word=True))
        return _FakeResponse([4] * count)

    async def read_holding_registers(self, *, address: int, count: int, device_id: int):
        return _FakeResponse([1] * count)

    async def write_register(self, *, address: int, value: int, device_id: int):
        self.writes.append((address, value, device_id))
        return _FakeResponse([])


class _FakeAsyncClientSlave:
    """Simulates pymodbus <3.10 using slave=."""

    def __init__(self) -> None:
        self.connected = True
        self.writes: list[tuple[int, int, int]] = []

    async def connect(self) -> bool:
        return True

    def close(self) -> None:
        self.connected = False

    async def read_holding_registers(self, *, address: int, count: int, slave: int):
        return _FakeResponse([2])

    async def write_register(self, *, address: int, value: int, slave: int):
        self.writes.append((address, value, slave))
        return _FakeResponse([])


async def test_read_all_and_partial_modbus_exception() -> None:
    """read_all decodes all registers and yields None if one register errors."""
    client = CtaModbusClient("127.0.0.1", message_wait_ms=0)
    fake = _FakeAsyncClientDeviceId()
    fake.fail_addresses.add(2014)
    client._client = fake  # noqa: SLF001

    data = await client.read_all()
    assert data["outdoor_temperature"] == 21.5
    assert data["heating_buffer_temperature"] is None
    assert data["dhw_mode_raw"] == 1
    assert data["thermal_energy_total"] == 100


async def test_write_register_device_id_and_slave() -> None:
    """write_register adapts to both device_id= and slave= pymodbus APIs."""
    c1 = CtaModbusClient("127.0.0.1", slave=3, message_wait_ms=0)
    f1 = _FakeAsyncClientDeviceId()
    c1._client = f1  # noqa: SLF001
    await c1.write_register(1013, 1)
    assert f1.writes == [(1013, 1, 3)]

    c2 = CtaModbusClient("127.0.0.1", slave=4, message_wait_ms=0)
    f2 = _FakeAsyncClientSlave()
    c2._client = f2  # noqa: SLF001
    assert await c2.read_register(1013) == 2
    await c2.write_register(1013, 2)
    assert f2.writes == [(1013, 2, 4)]


async def test_connection_failure_raises_cta_connection_error() -> None:
    """Unreachable TCP target raises CtaConnectionError."""
    client = CtaModbusClient("127.0.0.1", message_wait_ms=0)

    class _FailConnect:
        connected = False

        async def connect(self) -> bool:
            return False

        def close(self) -> None:
            pass

    client._client = _FailConnect()  # noqa: SLF001
    with pytest.raises(CtaConnectionError):
        await client.read_all()


async def test_write_modbus_error_raises() -> None:
    """Modbus exception on write raises CtaModbusError."""
    client = CtaModbusClient("127.0.0.1", message_wait_ms=0)
    fake = _FakeAsyncClientDeviceId()

    async def bad_write(*, address: int, value: int, device_id: int):
        return _FakeResponse([], error=True)

    fake.write_register = bad_write  # type: ignore[method-assign]
    client._client = fake  # noqa: SLF001
    with pytest.raises(CtaModbusError):
        await client.write_register(1013, 99)
