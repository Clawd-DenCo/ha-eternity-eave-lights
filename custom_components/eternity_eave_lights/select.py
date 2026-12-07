"""Named lossless program replay from the HA UI."""
from homeassistant.components.select import SelectEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ProgramSelect(entry.runtime_data), TemplateSelect(entry.runtime_data)])
class ProgramSelect(CoordinatorEntity, SelectEntity):
    _attr_has_entity_name=True
    _attr_name='Eternity Program'
    def __init__(self,c):
        super().__init__(c)
        self._attr_unique_id=c.entry.data['device_id']+'_program'
    @property
    def options(self): return list(self.coordinator.programs)
    @property
    def current_option(self):
        state=self.coordinator.data
        return next((n for n,p in self.coordinator.programs.items() if all(state.get(k)==v for k,v in p.items())),None)
    async def async_select_option(self,option):
        await self.coordinator.command(self.coordinator.programs[option])


class TemplateSelect(CoordinatorEntity, SelectEntity):
    _attr_has_entity_name = True
    _attr_name = 'Eternity Custom Template'
    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = coordinator.entry.data['device_id'] + '_custom_template'
    @property
    def options(self): return list(self.coordinator.templates)
    @property
    def current_option(self):
        return next((name for name, item in self.coordinator.templates.items()
                     if all(self.coordinator.data.get(k) == v for k, v in item['props'].items())), None)
    @property
    def extra_state_attributes(self):
        return {'storage_scope': 'Home Assistant only; not vendor-app templates',
                'template_kinds': {name: item['kind'] for name, item in self.coordinator.templates.items()}}
    async def async_select_option(self, option):
        await self.coordinator.apply_template(option)
