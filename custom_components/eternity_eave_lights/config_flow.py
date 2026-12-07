"""Select an existing local Eternity controller without duplicating its socket."""
import voluptuous as vol
from homeassistant import config_entries
from .const import DOMAIN

class EternityEaveLightsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        configured={e.data.get('device_id') for e in self._async_current_entries()}
        choices={e.data['device_id']:e.title for e in self.hass.config_entries.async_entries('tuya_local')
                 if e.data.get('type')=='enbrighten_eternity_eave_lights' and e.data.get('device_id') not in configured}
        if not choices: return self.async_abort(reason='no_supported_devices')
        if user_input:
            device=user_input['device']
            if device not in choices: return self.async_abort(reason='no_supported_devices')
            await self.async_set_unique_id(device)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=choices[device],data={'device_id':device})
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('device'):vol.In(choices)}))
