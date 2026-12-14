"""Switch platform for CTA Heat Pump writable holding registers."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import CtaConfigEntry
from .const import CtaSwitchDef, DOMAIN, RegisterDataType, SWITCHES
from .coordinator import CtaDataUpdateCoordinator
from .modbus_client import CtaModbusError

_SWITCH_TO_DIAG_KEY: dict[str, str] = {
    "heating_enable": "heating_mode_raw",
    "dhw_enable": "dhw_mode_raw",
    "cooling_enable": "cooling_mode_raw",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CtaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up CTA Heat Pump switch entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        CtaModbusSwitch(coordinator, entry, sw) for sw in SWITCHES
    )


class CtaModbusSwitch(CoordinatorEntity[CtaDataUpdateCoordinator], SwitchEntity):
    """Writable switch backed by a CTA Modbus holding register."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CtaDataUpdateCoordinator,
        entry: CtaConfigEntry,
        sw: CtaSwitchDef,
    ) -> None:
        """Initialize the CTA switch."""
        super().__init__(coordinator)
        self._sw = sw
        self._diag_key = _SWITCH_TO_DIAG_KEY[sw.key]
        self._attr_unique_id = f"{entry.entry_id}_{sw.key}"
        self._attr_name = sw.name
        if sw.icon:
            self._attr_icon = sw.icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="CTA AG",
            model="Modbus TCP Heat Pump",
        )

    @property
    def is_on(self) -> bool | None:
        """Return True if the holding register equals command_on."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.get(self._diag_key)
        if val is None:
            return None
        return int(val) == self._sw.command_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Write command_on to the holding register."""
        try:
            await self.coordinator.client.write_register(
                address=self._sw.address,
                value=self._sw.command_on,
                data_type=RegisterDataType.INT16,
            )
        except CtaModbusError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Write command_off to the holding register."""
        try:
            await self.coordinator.client.write_register(
                address=self._sw.address,
                value=self._sw.command_off,
                data_type=RegisterDataType.INT16,
            )
        except CtaModbusError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
