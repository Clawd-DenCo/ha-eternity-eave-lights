"""Reported local colour, scene brightness and exact program replay."""
import voluptuous as vol
from homeassistant.components.light import LightEntity, ColorMode, LightEntityFeature
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers import entity_platform
from .local_codec import decode, brightness, palette, effect, speed, white_preset, EFFECTS, WHITE_PRESETS

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([EternityLight(entry.runtime_data)])
    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service('capture_program', {vol.Required('name'): str}, 'async_capture_program')
    platform.async_register_entity_service('apply_program', {vol.Required('program'): str}, 'async_apply_program')
    platform.async_register_entity_service('set_palette', {vol.Required('colours'): [[vol.All(int, vol.Range(min=0, max=255))]]}, 'async_set_palette')
    platform.async_register_entity_service('set_speed', {vol.Required('value'): vol.All(int, vol.Range(min=10, max=1000))}, 'async_set_speed')

    platform.async_register_entity_service('set_white_preset', {vol.Required('kelvin'): vol.Any(vol.All(int, vol.In(list(WHITE_PRESETS))), vol.All(str, vol.In([str(k) for k in WHITE_PRESETS]), vol.Coerce(int)))}, 'async_set_white_preset')

    platform.async_register_entity_service('save_template', {vol.Required('name'): str, vol.Optional('kind', default='mask'): vol.In(['mask', 'full']), vol.Optional('program_name'): str}, 'async_save_template')
    platform.async_register_entity_service('apply_template', {vol.Required('name'): str}, 'async_apply_template')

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
    def effect_list(self): return list(dict.fromkeys([*self.coordinator.programs, *EFFECTS]))
    @property
    def effect(self):
        raw=self.coordinator.data.get("106")
        return next((n for n,p in self.coordinator.programs.items() if p.get("106")==raw), decode(raw).get("effect") or "Device program")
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
        return {'program': self.coordinator.data.get('106'), 'lamp_mask': self.coordinator.data.get('104'), 'state_source':'device_reported', 'palette':decode(self.coordinator.data.get('106'))['palette'], 'effect_speed_raw':decode(self.coordinator.data.get('106'))['speed'], 'native_effect':decode(self.coordinator.data.get('106'))['effect'], 'white_kelvin':decode(self.coordinator.data.get('106'))['white_kelvin']}
    async def async_save_template(self, name, kind='mask', program_name=None):
        await self.coordinator.save_template(name, kind, program_name)
    async def async_apply_template(self, name):
        await self.coordinator.apply_template(name)
    async def async_capture_program(self, name):
        await self.coordinator.capture(name)
    async def async_apply_program(self, program):
        decode(program)
        await self.coordinator.command({'106': program})
    async def async_set_palette(self, colours):
        await self.coordinator.update_program(lambda raw: palette(raw, colours))
    async def async_set_white_preset(self, kelvin):
        await self.coordinator.update_program(lambda raw: white_preset(raw, kelvin))
    async def async_set_speed(self, value):
        await self.coordinator.update_program(lambda raw: speed(raw, value))
    async def async_turn_on(self, **kwargs):
        selected = kwargs.get('effect')
        if selected in self.coordinator.programs:
            props = {**self.coordinator.programs[selected], '20': True}
            if 'brightness' in kwargs:
                props['106'] = brightness(props['106'], round(kwargs['brightness'] * 1000 / 255))
            if 'rgb_color' in kwargs:
                props['106'] = palette(props['106'], [kwargs['rgb_color']])
            await self.coordinator.command(props)
            return
        def transform(raw):
            if selected is not None:
                raw = effect(raw, selected)
            if 'rgb_color' in kwargs:
                raw = palette(raw, [kwargs['rgb_color']])
            if 'brightness' in kwargs:
                raw = brightness(raw, round(kwargs['brightness'] * 1000 / 255))
            return raw
        await self.coordinator.update_program(transform, power=True)
    async def async_turn_off(self, **kwargs):
        await self.coordinator.command({'20': False})
