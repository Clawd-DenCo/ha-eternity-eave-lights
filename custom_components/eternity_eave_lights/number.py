"""Raw effect-speed slider; calibrated vendor-app endpoints are 10 and 1000."""
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .local_codec import decode, speed

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([EffectSpeed(entry.runtime_data)])

class EffectSpeed(CoordinatorEntity, NumberEntity):
    _attr_has_entity_name = True
    _attr_name = 'Effect speed (raw)'
    _attr_native_min_value = 10
    _attr_native_max_value = 1000
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = 'mdi:speedometer'
    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = coordinator.entry.data['device_id'] + '_effect_speed'
    @property
    def available(self):
        if not super().available:
            return False
        try:
            state = decode(self.coordinator.data.get('106'))
            return state['effect'] is not None and 10 <= state['speed'] <= 1000
        except ValueError:
            return False
    @property
    def native_value(self):
        try:
            return decode(self.coordinator.data.get('106'))['speed']
        except ValueError:
            return None
    async def async_set_native_value(self, value):
        if isinstance(value, bool) or not float(value).is_integer():
            from homeassistant.exceptions import HomeAssistantError
            raise HomeAssistantError('Raw speed must be an integer')
        await self.coordinator.update_program(lambda raw: speed(raw, int(value)))
