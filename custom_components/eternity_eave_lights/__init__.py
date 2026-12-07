"""Local Eternity companion, sharing the existing tuya-local connection."""
from datetime import timedelta
import asyncio
from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.storage import Store
from .local_codec import decode

PLATFORMS = [Platform.LIGHT, Platform.SWITCH, Platform.SELECT, Platform.NUMBER]

class EternityCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        import logging
        super().__init__(hass, logging.getLogger(__name__), name='Eternity', update_interval=timedelta(seconds=2))
        self.entry = entry
        self.lock = asyncio.Lock()
        self.store = Store(hass, 1, "eternity_programs_" + entry.entry_id)
        self.programs = {}
        self.template_store = Store(hass, 1, "eternity_templates_" + entry.entry_id)
        self.templates = {}

    def device(self):
        data = self.hass.data.get('tuya_local', {}).get(self.entry.data['device_id'], {})
        device = data.get('device')
        if device is None:
            raise ConfigEntryNotReady('Matching tuya-local controller is not loaded')
        return device

    def reported(self):
        # get_property overlays pending writes. Never mistake that for read-back.
        return {k: v for k, v in self.device()._cached_state.items() if k in ('20','26','104','106')}

    async def _async_update_data(self):
        return self.reported()

    async def capture(self, name):
        name = name.strip()
        if not name or len(name) > 80:
            raise HomeAssistantError("Program name must contain 1 to 80 characters")
        async with self.lock:
            if name in self.programs:
                raise HomeAssistantError("Program already exists; overwriting is not allowed")
            state = self.reported()
            decode(state.get("106"))
            mask = state.get("104")
            if not isinstance(state.get("20"), bool) or not isinstance(mask, str) or not mask or set(mask) - set("01"):
                raise HomeAssistantError("No valid reported power state and lamp mask")
            updated = {**self.programs, name: {k: state[k] for k in ("20", "104", "106")}}
            # Publish only after persistence succeeds; never replace a capture.
            await self.store.async_save(updated)
            self.programs = updated
            await self.async_request_refresh()

    async def save_template(self, name, kind='mask', program_name=None):
        """HA-only templates; never write vendor-app template storage."""
        name = name.strip()
        if not name or len(name) > 80 or kind not in ('mask', 'full'):
            raise HomeAssistantError('Template requires a name and mask/full kind')
        async with self.lock:
            if name in self.templates:
                raise HomeAssistantError('Template already exists; overwriting is not allowed')
            state = dict(self.programs[program_name]) if program_name in self.programs else self.reported()
            if program_name is not None and program_name not in self.programs:
                raise HomeAssistantError('Saved source program does not exist')
            lamp_mask = state.get('104')
            if not isinstance(lamp_mask, str) or not lamp_mask or set(lamp_mask) - set('01'):
                raise HomeAssistantError('No valid reported lamp mask')
            props = {'104': lamp_mask}
            if kind == 'full':
                decode(state.get('106'))
                if not isinstance(state.get('20'), bool):
                    raise HomeAssistantError('No valid power state')
                props.update({'106': state['106'], '20': state['20']})
            updated = {**self.templates, name: {'kind': kind, 'props': props}}
            await self.template_store.async_save(updated)
            self.templates = updated
            await self.async_request_refresh()

    async def apply_template(self, name):
        async with self.lock:
            if name not in self.templates:
                raise HomeAssistantError('Unknown HA template')
            await self._command_locked(dict(self.templates[name]['props']))

    async def _command_locked(self, props):
        device = self.device()
        if not device._running:
            raise HomeAssistantError('Tuya receive monitor is not running; wait for Home Assistant startup')
        await device.async_set_properties(props)
        # A matching old cache value is not a write acknowledgement. Read full
        # device status through the SAME shared transport lock, never a second
        # socket, and compare this fresh reply rather than a pending overlay.
        deadline = asyncio.get_running_loop().time() + 60
        for _ in range(40):
            await asyncio.sleep(.25)
            async with device._api_lock:
                reply = await device._retry_on_failed_connection(
                    device._refresh_cached_state, 'Failed to verify Eternity device state'
                )
            reported = reply.get('dps', {}) if isinstance(reply, dict) else {}
            if all(k in reported and reported[k] == v for k, v in props.items()):
                await self.async_request_refresh()
                return
            if asyncio.get_running_loop().time() >= deadline:
                break
        await self.async_request_refresh()
        raise HomeAssistantError('Controller did not freshly report the requested values; inspect lights before retrying')

    async def command(self, props):
        async with self.lock:
            await self._command_locked(props)

    async def update_program(self, transform, power=None):
        # Read-modify-write under the same lock as power, masks and replay.
        async with self.lock:
            try:
                raw = transform(self.reported().get('106'))
                decode(raw)
            except ValueError as err:
                raise HomeAssistantError(str(err)) from err
            props = {'106': raw}
            if power is not None:
                props['20'] = power
            await self._command_locked(props)

async def async_setup_entry(hass, entry):
    coordinator = EternityCoordinator(hass, entry)
    try:
        decode(coordinator.reported().get('106'))
    except ValueError as err:
        raise ConfigEntryNotReady('No valid local mode reported') from err
    coordinator.programs = await coordinator.store.async_load() or {}
    coordinator.templates = await coordinator.template_store.async_load() or {}
    if not coordinator.programs:
        await coordinator.capture("Original device program")
    entry.runtime_data = coordinator
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
