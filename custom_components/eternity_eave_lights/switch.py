"""Per-lamp enable controls sized from the real reported mask, not an assumed 24."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .local_codec import mask

async def async_setup_entry(hass, entry, async_add_entities):
    c=entry.runtime_data
    raw=c.data.get('104','')
    if raw and set(raw)<=set('01'):
        async_add_entities([LampSwitch(c,i) for i in range(1,len(raw)+1)])

class LampSwitch(CoordinatorEntity, SwitchEntity):
    _attr_has_entity_name=True
    def __init__(self,c,index):
        super().__init__(c)
        self.index=index
        self._attr_unique_id=c.entry.data['device_id']+f'_lamp_{index}'
        self._attr_name=f'Eternity Lamp {index}'
    @property
    def is_on(self):
        raw=self.coordinator.data.get('104','')
        return len(raw)>=self.index and raw[self.index-1]=='1'
    async def set_enabled(self,enabled):
        # Serialize read-modify-write with all other commands to avoid lost bits.
        async with self.coordinator.lock:
            value=mask(self.coordinator.reported().get('104'),self.index,enabled)
            await self.coordinator.device().async_set_properties({'104':value})
            import asyncio
            from homeassistant.exceptions import HomeAssistantError
            for _ in range(40):
                await asyncio.sleep(.25)
                if self.coordinator.reported().get('104')==value:
                    await self.coordinator.async_request_refresh()
                    return
            raise HomeAssistantError('Lamp mask was not acknowledged by controller')
    async def async_turn_on(self,**kwargs): await self.set_enabled(True)
    async def async_turn_off(self,**kwargs): await self.set_enabled(False)
