"""The CTA Heat Pump integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_MESSAGE_WAIT_MS,
    CONF_SCAN_INTERVAL,
    CONF_SLAVE,
    CONF_TIMEOUT,
    DEFAULT_MESSAGE_WAIT_MS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE,
    DEFAULT_TIMEOUT,
    DOMAIN,
    RegisterDataType,
    RegisterInputType,
)
from .coordinator import CtaDataUpdateCoordinator
from .modbus_client import CtaModbusClient, CtaModbusError

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BUTTON,
]

type CtaConfigEntry = ConfigEntry[CtaDataUpdateCoordinator]

ATTR_ENTRY_ID = "entry_id"
ATTR_ADDRESS = "address"
ATTR_VALUE = "value"
ATTR_INPUT_TYPE = "input_type"
ATTR_DATA_TYPE = "data_type"
ATTR_SWAP_WORD = "swap_word"

SERVICE_READ_REGISTER = "read_register"
SERVICE_WRITE_REGISTER = "write_register"

READ_REGISTER_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Required(ATTR_ADDRESS): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
        vol.Optional(ATTR_INPUT_TYPE, default=RegisterInputType.HOLDING.value): vol.In(
            [t.value for t in RegisterInputType]
        ),
        vol.Optional(ATTR_DATA_TYPE, default=RegisterDataType.INT16.value): vol.In(
            [t.value for t in RegisterDataType]
        ),
        vol.Optional(ATTR_SWAP_WORD, default=False): cv.boolean,
    }
)

WRITE_REGISTER_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
        vol.Required(ATTR_ADDRESS): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
        vol.Required(ATTR_VALUE): vol.Coerce(float),
        vol.Optional(ATTR_DATA_TYPE, default=RegisterDataType.INT16.value): vol.In(
            [t.value for t in RegisterDataType]
        ),
        vol.Optional(ATTR_SWAP_WORD, default=False): cv.boolean,
    }
)


def _resolve_coordinator(
    hass: HomeAssistant, entry_id: str | None
) -> CtaDataUpdateCoordinator:
    loaded: list[CtaConfigEntry] = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if getattr(entry, "runtime_data", None) is not None
    ]
    if not loaded:
        raise ServiceValidationError("No CTA Heat Pump integration is currently loaded")

    if entry_id:
        for entry in loaded:
            if entry.entry_id == entry_id:
                return entry.runtime_data
        raise ServiceValidationError(f"Unknown CTA config entry_id: {entry_id}")

    if len(loaded) > 1:
        raise ServiceValidationError(
            "Multiple CTA Heat Pump entries exist; specify entry_id"
        )
    return loaded[0].runtime_data


def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_READ_REGISTER):
        return

    async def handle_read_register(call: ServiceCall) -> dict[str, Any]:
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        address = int(call.data[ATTR_ADDRESS])
        input_type = RegisterInputType(call.data[ATTR_INPUT_TYPE])
        data_type = RegisterDataType(call.data[ATTR_DATA_TYPE])
        swap_word = bool(call.data[ATTR_SWAP_WORD])
        try:
            value = await coordinator.client.read_register(
                address=address,
                input_type=input_type,
                data_type=data_type,
                swap_word=swap_word,
            )
        except CtaModbusError as err:
            raise HomeAssistantError(str(err)) from err
        return {
            "address": address,
            "input_type": input_type.value,
            "data_type": data_type.value,
            "value": value,
        }

    async def handle_write_register(call: ServiceCall) -> None:
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        address = int(call.data[ATTR_ADDRESS])
        data_type = RegisterDataType(call.data[ATTR_DATA_TYPE])
        swap_word = bool(call.data[ATTR_SWAP_WORD])
        raw_val = call.data[ATTR_VALUE]
        value: float | int = (
            float(raw_val)
            if data_type == RegisterDataType.FLOAT32
            else int(raw_val)
        )
        try:
            await coordinator.client.write_register(
                address=address,
                value=value,
                data_type=data_type,
                swap_word=swap_word,
            )
        except CtaModbusError as err:
            raise HomeAssistantError(str(err)) from err
        await coordinator.async_request_refresh()

    hass.services.async_register(
        DOMAIN,
        SERVICE_READ_REGISTER,
        handle_read_register,
        schema=READ_REGISTER_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_WRITE_REGISTER,
        handle_write_register,
        schema=WRITE_REGISTER_SCHEMA,
    )


async def async_setup_entry(hass: HomeAssistant, entry: CtaConfigEntry) -> bool:
    """Set up CTA Heat Pump from a GUI config entry."""
    host = entry.data[CONF_HOST]
    port = int(entry.data.get(CONF_PORT, DEFAULT_PORT))
    slave = int(entry.data.get(CONF_SLAVE, DEFAULT_SLAVE))
    scan_interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
    timeout = int(entry.options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT))
    message_wait_ms = int(
        entry.options.get(CONF_MESSAGE_WAIT_MS, DEFAULT_MESSAGE_WAIT_MS)
    )

    client = CtaModbusClient(
        host=host,
        port=port,
        slave=slave,
        timeout=timeout,
        message_wait_ms=message_wait_ms,
    )
    coordinator = CtaDataUpdateCoordinator(
        hass=hass,
        client=client,
        scan_interval_seconds=scan_interval,
        entry_title=entry.title,
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    _async_register_services(hass)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: CtaConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: CtaConfigEntry) -> bool:
    """Unload a CTA Heat Pump config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok and entry.runtime_data is not None:
        await entry.runtime_data.client.close()

    remaining = [
        other
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ]
    if not remaining:
        hass.services.async_remove(DOMAIN, SERVICE_READ_REGISTER)
        hass.services.async_remove(DOMAIN, SERVICE_WRITE_REGISTER)

    return unload_ok
