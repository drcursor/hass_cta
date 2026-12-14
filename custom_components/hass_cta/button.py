"""Button platform for CTA Heat Pump one-time DHW push."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import CtaConfigEntry
from .const import DHW_MODE_PUSH, DHW_MODE_REGISTER
from .coordinator import CtaDataUpdateCoordinator, build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CtaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up CTA Heat Pump button entities."""
    coordinator = entry.runtime_data
    async_add_entities([CtaDhwPushButton(coordinator, entry)])


class CtaDhwPushButton(CoordinatorEntity[CtaDataUpdateCoordinator], ButtonEntity):
    """Button that triggers an immediate one-time DHW Push charge."""

    _attr_has_entity_name = True
    _attr_name = "Hot water push"
    _attr_icon = "mdi:water-plus"

    def __init__(
        self,
        coordinator: CtaDataUpdateCoordinator,
        entry: CtaConfigEntry,
    ) -> None:
        """Initialize the DHW push button."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_dhw_push"
        self._attr_device_info = build_device_info(entry)

    async def async_press(self) -> None:
        """Trigger DHW Push mode (value 3 on holding register 1013)."""
        await self.coordinator.async_write_holding_int16(
            DHW_MODE_REGISTER, DHW_MODE_PUSH
        )
