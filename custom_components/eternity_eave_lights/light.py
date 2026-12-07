"""Reported local colour, scene brightness and exact program replay."""
import voluptuous as vol
from homeassistant.components.light import LightEntity, ColorMode, LightEntityFeature
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers import entity_platform
from .local_codec import decode, brightness, solid

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([EternityLight(entry.runtime_data)])
    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service('capture_program', {vol.Required('name'): str}, 'async_capture_program')
    platform.async_register_entity_service('apply_program', {vol.Required('program'): str}, 'async_apply_program')

class EternityLight(CoordinatorEntity, LightEntity):
    _attr_has_entity_name = True
    _attr_name = 'Full Color'
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_supported_features = LightEntityFeature.EFFECT
    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = 'tuya.' + coordinator.entry.data['device_id'] + 'eternity_full_color'
    @property
    def is_on(self): return self.coordinator.data.get('20')
    @property
    def effect_list(self): return list(self.coordinator.programs)
    @property
    def effect(self):
        raw=self.coordinator.data.get("106")
        return next((n for n,p in self.coordinator.programs.items() if p.get("106")==raw), "Device program" if self.rgb_color is None else None)
    @property
    def color_mode(self):
        return ColorMode.RGB if self.rgb_color is not None else ColorMode.BRIGHTNESS
    @property
    def rgb_color(self):
        try: return decode(self.coordinator.data.get('106'))['rgb']
        except ValueError: return None
    @property
    def brightness(self):
        try: return round(decode(self.coordinator.data.get('106'))['brightness'] * 255 / 1000)
        except ValueError: return None
    @property
    def extra_state_attributes(self):
        return {'program': self.coordinator.data.get('106'), 'lamp_mask': self.coordinator.data.get('104'), 'state_source':'device_reported'}
    async def async_capture_program(self, name):
        await self.coordinator.capture(name)
    async def async_apply_program(self, program):
        decode(program)
        await self.coordinator.command({'106': program})
    async def async_turn_on(self, **kwargs):
        if 'effect' in kwargs:
            program=self.coordinator.programs.get(kwargs['effect'])
            if program is None:
                from homeassistant.exceptions import HomeAssistantError
                raise HomeAssistantError('Unknown saved program')
            props={**program,'20': True}
        else:
            props = {'20': True}
        value = round(kwargs.get('brightness', self.brightness if self.brightness is not None else 255)*1000/255)
        if 'rgb_color' in kwargs:
            props['106'] = solid(tuple(kwargs['rgb_color']), value)
        elif 'brightness' in kwargs:
            props['106'] = brightness(props.get('106', self.coordinator.reported().get('106')), value)
        await self.coordinator.command(props)
    async def async_turn_off(self, **kwargs):
        await self.coordinator.command({'20': False})
