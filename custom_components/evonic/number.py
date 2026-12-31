from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_TEMPERATURE_OFFSET, DOMAIN
from .coordinator import EvonicCoordinator
from .models import EvonicEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: EvonicCoordinator = hass.data[DOMAIN][entry.entry_id]

    if "temperature" in coordinator.data.info.modules:
        async_add_entities([EvonicTemperatureOffset(coordinator)])


class EvonicTemperatureOffset(EvonicEntity, NumberEntity):
    """Correction for a fire that reads the room temperature too high or low."""

    _attr_name = "Temperature offset"
    _attr_icon = "mdi:thermometer-plus"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = -10
    _attr_native_max_value = 10
    _attr_native_step = 1

    def __init__(self, coordinator: EvonicCoordinator) -> None:
        super().__init__(coordinator=coordinator)
        self._attr_unique_id = f"{coordinator.data.info.ssdp}_temperature_offset"

    @property
    def native_unit_of_measurement(self) -> str:
        """Return the device's unit. The temperature device class is not used,
        as it would convert this difference as if it were a temperature."""
        if self.coordinator.data.climate.fahrenheit:
            return UnitOfTemperature.FAHRENHEIT
        return UnitOfTemperature.CELSIUS

    @property
    def native_value(self) -> int:
        """Return the offset."""
        return self.coordinator.temperature_offset

    async def async_set_native_value(self, value: float) -> None:
        """Save the offset. The entry's update listener then applies it."""
        entry = self.coordinator.config_entry
        self.hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_TEMPERATURE_OFFSET: round(value)}
        )
