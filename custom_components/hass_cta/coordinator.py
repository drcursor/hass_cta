"""DataUpdateCoordinator for CTA Heat Pump."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, RegisterDataType
from .modbus_client import CtaModbusClient, CtaModbusError

_LOGGER = logging.getLogger(__name__)


def build_device_info(entry: ConfigEntry) -> DeviceInfo:
    """Return shared DeviceInfo for all CTA Heat Pump entities."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="CTA AG",
        model="Modbus TCP Heat Pump",
    )


class CtaDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate polling and writing to a CTA Modbus TCP heat pump."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: CtaModbusClient,
        scan_interval_seconds: int,
        entry_title: str,
    ) -> None:
        """Initialize the CTA coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry_title}",
            update_interval=timedelta(seconds=scan_interval_seconds),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest register values from the heat pump."""
        try:
            return await self.client.read_all()
        except CtaModbusError as err:
            raise UpdateFailed(f"Error communicating with CTA heat pump: {err}") from err

    async def async_write_holding_int16(self, address: int, value: int) -> None:
        """Write an int16 holding register and trigger an immediate refresh."""
        try:
            await self.client.write_register(
                address=address,
                value=value,
                data_type=RegisterDataType.INT16,
            )
        except CtaModbusError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_request_refresh()
