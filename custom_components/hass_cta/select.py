"""Select platform for CTA Heat Pump operation modes."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import CtaConfigEntry
from .const import CtaSelectDef, SELECTS
from .coordinator import CtaDataUpdateCoordinator, build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CtaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up CTA Heat Pump select entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        CtaModeSelect(coordinator, entry, sel) for sel in SELECTS
    )


class CtaModeSelect(CoordinatorEntity[CtaDataUpdateCoordinator], SelectEntity):
    """Writable select entity backed by a CTA Modbus holding register."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CtaDataUpdateCoordinator,
        entry: CtaConfigEntry,
        sel: CtaSelectDef,
    ) -> None:
        """Initialize the CTA mode selector."""
        super().__init__(coordinator)
        self._sel = sel
        self._value_to_option = sel.value_to_option
        self._attr_unique_id = f"{entry.entry_id}_{sel.key}"
        self._attr_name = sel.name
        self._attr_options = list(sel.options.keys())
        if sel.icon:
            self._attr_icon = sel.icon
        self._attr_device_info = build_device_info(entry)

    @property
    def current_option(self) -> str | None:
        """Return the active mode option."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.get(self._sel.diag_key)
        if val is None:
            return None
        return self._value_to_option.get(int(val))

    async def async_select_option(self, option: str) -> None:
        """Write the selected mode value to the holding register."""
        value = self._sel.options[option]
        await self.coordinator.async_write_holding_int16(self._sel.address, value)
