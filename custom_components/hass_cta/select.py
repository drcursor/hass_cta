"""Select platform for CTA Heat Pump DHW operation mode."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import CtaConfigEntry
from .const import DHW_MODE_OPTIONS, DHW_MODE_REGISTER, DHW_VALUE_TO_OPTION
from .coordinator import CtaDataUpdateCoordinator, build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CtaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up CTA Heat Pump select entities."""
    coordinator = entry.runtime_data
    async_add_entities([CtaDhwModeSelect(coordinator, entry)])


class CtaDhwModeSelect(CoordinatorEntity[CtaDataUpdateCoordinator], SelectEntity):
    """Select entity for DHW operation mode (On / Off / Push)."""

    _attr_has_entity_name = True
    _attr_name = "Hot water mode"
    _attr_icon = "mdi:water-boiler"
    _attr_options = list(DHW_MODE_OPTIONS.keys())

    def __init__(
        self,
        coordinator: CtaDataUpdateCoordinator,
        entry: CtaConfigEntry,
    ) -> None:
        """Initialize the DHW mode select entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_dhw_mode"
        self._attr_device_info = build_device_info(entry)

    @property
    def current_option(self) -> str | None:
        """Return the active DHW mode option."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.get("dhw_mode_raw")
        if val is None:
            return None
        return DHW_VALUE_TO_OPTION.get(int(val))

    async def async_select_option(self, option: str) -> None:
        """Write the selected DHW mode value to holding register 1013."""
        value = DHW_MODE_OPTIONS[option]
        await self.coordinator.async_write_holding_int16(DHW_MODE_REGISTER, value)
