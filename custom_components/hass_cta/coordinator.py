"""DataUpdateCoordinator for CTA Heat Pump."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .modbus_client import CtaModbusClient, CtaModbusError

_LOGGER = logging.getLogger(__name__)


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
