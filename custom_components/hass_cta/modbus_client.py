"""Async Modbus TCP client and register codec for CTA Heat Pump."""

from __future__ import annotations

import asyncio
import inspect
import logging
import struct
from typing import Any

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import (
    ALL_POLL_REGISTERS,
    DEFAULT_MESSAGE_WAIT_MS,
    DEFAULT_PORT,
    DEFAULT_SLAVE,
    DEFAULT_TIMEOUT,
    RegisterDataType,
    RegisterInputType,
)

_LOGGER = logging.getLogger(__name__)


class CtaModbusError(Exception):
    """Base error for CTA Modbus communication."""


class CtaConnectionError(CtaModbusError):
    """Raised when the TCP/Modbus connection fails or times out."""


def decode_registers(
    registers: list[int],
    data_type: RegisterDataType,
    swap_word: bool = False,
    precision: int | None = None,
) -> float | int:
    """Decode 1 or 2 raw 16-bit Modbus registers into a Python number."""
    needed = data_type.register_count
    if len(registers) < needed:
        raise ValueError(
            f"Expected at least {needed} registers for {data_type}, got {len(registers)}"
        )

    if data_type == RegisterDataType.UINT16:
        return registers[0] & 0xFFFF

    if data_type == RegisterDataType.INT16:
        raw = struct.pack(">H", registers[0] & 0xFFFF)
        return struct.unpack(">h", raw)[0]

    w0, w1 = registers[0] & 0xFFFF, registers[1] & 0xFFFF
    if swap_word:
        w0, w1 = w1, w0
    raw = struct.pack(">HH", w0, w1)

    if data_type == RegisterDataType.UINT32:
        return struct.unpack(">I", raw)[0]
    if data_type == RegisterDataType.INT32:
        return struct.unpack(">i", raw)[0]
    if data_type == RegisterDataType.FLOAT32:
        val = struct.unpack(">f", raw)[0]
        return round(val, precision) if precision is not None else val

    raise ValueError(f"Unsupported data type: {data_type}")


def encode_value(
    value: float | int,
    data_type: RegisterDataType,
    swap_word: bool = False,
) -> list[int]:
    """Encode a Python numeric value into 1 or 2 16-bit Modbus registers."""
    if data_type == RegisterDataType.UINT16:
        return [int(value) & 0xFFFF]

    if data_type == RegisterDataType.INT16:
        raw = struct.pack(">h", int(value))
        return [struct.unpack(">H", raw)[0]]

    if data_type == RegisterDataType.UINT32:
        raw = struct.pack(">I", int(value))
    elif data_type == RegisterDataType.INT32:
        raw = struct.pack(">i", int(value))
    elif data_type == RegisterDataType.FLOAT32:
        raw = struct.pack(">f", float(value))
    else:
        raise ValueError(f"Unsupported data type: {data_type}")

    w0, w1 = struct.unpack(">HH", raw)
    return [w1, w0] if swap_word else [w0, w1]


def _unit_kwarg(method: Any, slave: int) -> dict[str, int]:
    """Return 'device_id' (pymodbus >=3.10) or 'slave' (older pymodbus 3.x)."""
    params = inspect.signature(method).parameters
    if "device_id" in params:
        return {"device_id": slave}
    if "slave" in params:
        return {"slave": slave}
    return {"unit": slave}


class CtaModbusClient:
    """Thread/task-safe async Modbus TCP client for a CTA heat pump."""

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        slave: int = DEFAULT_SLAVE,
        timeout: int = DEFAULT_TIMEOUT,
        message_wait_ms: int = DEFAULT_MESSAGE_WAIT_MS,
    ) -> None:
        """Initialize the Modbus client."""
        self.host = host
        self.port = port
        self.slave = slave
        self.timeout = timeout
        self.message_wait_s = max(0.0, message_wait_ms / 1000.0)
        self._client = AsyncModbusTcpClient(
            host=host,
            port=port,
            timeout=timeout,
        )
        self._lock = asyncio.Lock()

    async def _ensure_connected(self) -> None:
        if self._client.connected:
            return
        ok = await self._client.connect()
        if not ok or not self._client.connected:
            raise CtaConnectionError(
                f"Failed to connect to CTA Modbus TCP at {self.host}:{self.port}"
            )

    async def close(self) -> None:
        """Close the underlying TCP connection."""
        async with self._lock:
            self._client.close()

    async def _pause(self) -> None:
        if self.message_wait_s > 0:
            await asyncio.sleep(self.message_wait_s)

    async def _read_raw_locked(
        self,
        address: int,
        count: int,
        input_type: RegisterInputType,
    ) -> list[int]:
        await self._ensure_connected()
        method = (
            self._client.read_input_registers
            if input_type == RegisterInputType.INPUT
            else self._client.read_holding_registers
        )
        kwargs = _unit_kwarg(method, self.slave)
        try:
            resp = await method(address=address, count=count, **kwargs)
        except (TimeoutError, OSError, ModbusException) as err:
            self._client.close()
            raise CtaConnectionError(
                f"Modbus read error at {input_type} {address}: {err}"
            ) from err

        if resp.isError():
            raise CtaModbusError(
                f"Modbus exception reading {input_type} {address}: {resp}"
            )

        return list(resp.registers)

    async def read_register(
        self,
        address: int,
        input_type: RegisterInputType = RegisterInputType.HOLDING,
        data_type: RegisterDataType = RegisterDataType.INT16,
        swap_word: bool = False,
        precision: int | None = None,
    ) -> float | int:
        """Read and decode a single register or register pair."""
        async with self._lock:
            regs = await self._read_raw_locked(
                address=address,
                count=data_type.register_count,
                input_type=input_type,
            )
            await self._pause()
        return decode_registers(regs, data_type, swap_word=swap_word, precision=precision)

    async def write_register(
        self,
        address: int,
        value: float | int,
        data_type: RegisterDataType = RegisterDataType.INT16,
        swap_word: bool = False,
    ) -> None:
        """Write a single or 32-bit value to holding register(s)."""
        regs = encode_value(value, data_type, swap_word=swap_word)
        async with self._lock:
            await self._ensure_connected()
            try:
                if len(regs) == 1:
                    method = self._client.write_register
                    kwargs = _unit_kwarg(method, self.slave)
                    resp = await method(address=address, value=regs[0], **kwargs)
                else:
                    method = self._client.write_registers
                    kwargs = _unit_kwarg(method, self.slave)
                    resp = await method(address=address, values=regs, **kwargs)
            except (TimeoutError, OSError, ModbusException) as err:
                self._client.close()
                raise CtaConnectionError(
                    f"Modbus write error at holding {address}: {err}"
                ) from err

            if resp.isError():
                raise CtaModbusError(
                    f"Modbus exception writing holding {address}={value}: {resp}"
                )
            await self._pause()

    async def test_connection(self) -> float | int:
        """Verify connectivity by reading outdoor temperature (input 2000)."""
        return await self.read_register(
            address=2000,
            input_type=RegisterInputType.INPUT,
            data_type=RegisterDataType.FLOAT32,
            swap_word=True,
            precision=1,
        )

    async def read_all(self) -> dict[str, float | int | None]:
        """Poll all configured input and holding registers sequentially."""
        results: dict[str, float | int | None] = {}
        async with self._lock:
            for reg in ALL_POLL_REGISTERS:
                try:
                    raw = await self._read_raw_locked(
                        address=reg.address,
                        count=reg.data_type.register_count,
                        input_type=reg.input_type,
                    )
                    results[reg.key] = decode_registers(
                        raw,
                        reg.data_type,
                        swap_word=reg.swap_word,
                        precision=reg.precision,
                    )
                except CtaConnectionError:
                    raise
                except CtaModbusError as err:
                    _LOGGER.debug(
                        "Skipping register %s (%s %s): %s",
                        reg.key,
                        reg.input_type,
                        reg.address,
                        err,
                    )
                    results[reg.key] = None
                await self._pause()
        return results
