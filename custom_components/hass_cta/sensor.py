"""Sensor platform for CTA Heat Pump."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import CtaConfigEntry
from .const import (
    ALL_POLL_REGISTERS,
    CtaRegisterDef,
    DISCONNECTED_TEMP_SENTINEL,
    DOMAIN,
)
from .coordinator import CtaDataUpdateCoordinator

_DEVICE_CLASS_MAP: dict[str, SensorDeviceClass] = {
    "temperature": SensorDeviceClass.TEMPERATURE,
    "frequency": SensorDeviceClass.FREQUENCY,
    "power": SensorDeviceClass.POWER,
    "current": SensorDeviceClass.CURRENT,
    "energy": SensorDeviceClass.ENERGY,
}

_STATE_CLASS_MAP: dict[str, SensorStateClass] = {
    "measurement": SensorStateClass.MEASUREMENT,
    "total_increasing": SensorStateClass.TOTAL_INCREASING,
}

_ENTITY_CATEGORY_MAP: dict[str, EntityCategory] = {
    "diagnostic": EntityCategory.DIAGNOSTIC,
    "config": EntityCategory.CONFIG,
}


def _device_info(entry: CtaConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="CTA AG",
        model="Modbus TCP Heat Pump",
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CtaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up CTA Heat Pump sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        CtaRegisterSensor(coordinator, entry, reg) for reg in ALL_POLL_REGISTERS
    ]
    entities.append(CtaLifetimeEfficiencySensor(coordinator, entry))
    async_add_entities(entities)


class CtaRegisterSensor(CoordinatorEntity[CtaDataUpdateCoordinator], SensorEntity):
    """Sensor backed by a single polled CTA Modbus register."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CtaDataUpdateCoordinator,
        entry: CtaConfigEntry,
        reg: CtaRegisterDef,
    ) -> None:
        """Initialize the register sensor."""
        super().__init__(coordinator)
        self._reg = reg
        self._attr_unique_id = f"{entry.entry_id}_{reg.key}"
        self._attr_name = reg.name
        self._attr_device_info = _device_info(entry)
        self._attr_native_unit_of_measurement = reg.unit
        self._attr_entity_registry_enabled_default = reg.enabled_default
        if reg.precision is not None:
            self._attr_suggested_display_precision = reg.precision
        if reg.device_class:
            self._attr_device_class = _DEVICE_CLASS_MAP[reg.device_class]
        if reg.state_class:
            self._attr_state_class = _STATE_CLASS_MAP[reg.state_class]
        if reg.entity_category:
            self._attr_entity_category = _ENTITY_CATEGORY_MAP[reg.entity_category]
        if reg.icon:
            self._attr_icon = reg.icon

    @property
    def native_value(self) -> float | int | None:
        """Return the decoded register value."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.get(self._reg.key)
        if (
            val is not None
            and self._reg.device_class == "temperature"
            and isinstance(val, (int, float))
            and round(float(val), 1) == DISCONNECTED_TEMP_SENTINEL
        ):
            return None
        return val


class CtaLifetimeEfficiencySensor(
    CoordinatorEntity[CtaDataUpdateCoordinator], SensorEntity
):
    """Calculated lifetime COP / efficiency (thermal total / electrical total)."""

    _attr_has_entity_name = True
    _attr_name = "Lifetime efficiency"
    _attr_icon = "mdi:chart-line"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    def __init__(
        self,
        coordinator: CtaDataUpdateCoordinator,
        entry: CtaConfigEntry,
    ) -> None:
        """Initialize the lifetime efficiency sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_lifetime_efficiency"
        self._attr_device_info = _device_info(entry)

    @property
    def native_value(self) -> float | None:
        """Return thermal energy divided by electrical energy."""
        if not self.coordinator.data:
            return None
        thermal = self.coordinator.data.get("thermal_energy_total")
        electrical = self.coordinator.data.get("electrical_energy_total")
        if thermal is None or electrical is None or electrical <= 0:
            return None
        return round(float(thermal) / float(electrical), 2)
