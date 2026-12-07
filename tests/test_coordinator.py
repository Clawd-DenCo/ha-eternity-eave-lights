"""Direct coordinator contract tests without importing a Home Assistant runtime."""
import ast
import asyncio
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

class HAError(Exception): pass
class Base:
    def __init__(self,hass,*args,**kwargs): self.hass=hass
    async def async_request_refresh(self): self.data=await self._async_update_data()
class Store:
    def __init__(self,*args): pass
    async_save=AsyncMock()
source=(Path(__file__).parents[1]/'custom_components/eternity_eave_lights/__init__.py').read_text()
tree=ast.parse(source)
namespace={'DataUpdateCoordinator':Base,'Store':Store,'timedelta':timedelta,'asyncio':asyncio,
           'ConfigEntryNotReady':HAError,'HomeAssistantError':HAError,'decode':lambda x: {} if x else (_ for _ in ()).throw(ValueError())}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef)],type_ignores=[]),'<coordinator>', 'exec'),namespace)
Coordinator=namespace['EternityCoordinator']
class CoordinatorTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        device=SimpleNamespace(_running=True,_api_lock=asyncio.Lock(),_cached_state={'20':True,'106':'3200000a03e8','104':'1'*56},async_set_properties=AsyncMock())
        device._refresh_cached_state=lambda: {'dps': dict(device._cached_state)}
        async def read_status(func, message): return func()
        device._retry_on_failed_connection=AsyncMock(side_effect=read_status)
        entry=SimpleNamespace(data={'device_id':'test'},entry_id='test')
        hass=SimpleNamespace(data={'tuya_local':{'test':{'device':device}}})
        return Coordinator(hass,entry),device
    async def test_reported_excludes_pending_overlay(self):
        c,d=self.make();d.get_property=lambda k:'pending';self.assertEqual(c.reported()['106'],'3200000a03e8')
    async def test_waits_for_ack(self):
        c,d=self.make()
        async def update(props): d._cached_state.update(props)
        d.async_set_properties.side_effect=update
        with patch.object(asyncio,'sleep',new=AsyncMock()): await c.command({'106':'3200000a00fa'})
        self.assertEqual(c.data['106'],'3200000a00fa')
    async def test_no_ack_is_error_not_success(self):
        c,d=self.make()
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            with self.assertRaisesRegex(HAError,'did not freshly report'): await c.command({'106':'3200000a00fa'})
        d.async_set_properties.assert_awaited_once()
    async def test_capture_rejects_empty_name(self):
        c,d=self.make()
        with self.assertRaises(HAError): await c.capture(' ')
    async def test_missing_dependency_is_retryable(self):
        c,d=self.make();c.hass.data={}
        with self.assertRaises(HAError): c.reported()
    async def test_capture_no_identifiers_or_timestamps(self):
        c,d=self.make();d._cached_state['updated_at']=123;await c.capture('test')
        self.assertEqual(set(c.programs['test']),{'20','104','106'})
    async def test_program_transform_reads_latest_report_under_lock(self):
        c,d=self.make()
        async def update(props): d._cached_state.update(props)
        d.async_set_properties.side_effect=update
        def dim(raw): return raw[:8]+'01f4'+raw[12:]
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            await c.update_program(dim)
        self.assertEqual(d._cached_state['106'],'3200000a01f4')
        self.assertTrue(d._cached_state['20'])
        self.assertEqual(d._cached_state['104'],'1'*56)
        d.async_set_properties.assert_awaited_once_with({'106':'3200000a01f4'})
    async def test_concurrent_transforms_do_not_lose_fields(self):
        c,d=self.make()
        async def update(props): d._cached_state.update(props)
        d.async_set_properties.side_effect=update
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            await asyncio.gather(
                c.update_program(lambda raw:raw[:2]+'05'+raw[4:]),
                c.update_program(lambda raw:raw[:4]+'0208'+raw[8:]))
        self.assertEqual(d._cached_state['106'],'3205020803e8')
    async def test_invalid_transform_does_not_write(self):
        c,d=self.make()
        def invalid(raw): raise ValueError('Invalid edit')
        with self.assertRaisesRegex(HAError,'Invalid edit'):
            await c.update_program(invalid)
        d.async_set_properties.assert_not_awaited()

    async def test_old_matching_cache_is_not_an_ack(self):
        c,d=self.make()
        d._retry_on_failed_connection=AsyncMock(return_value={'dps':{'106':'3205000a03e8'}})
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            with self.assertRaisesRegex(HAError,'did not freshly report'):
                await c.command({'106':'3200000a03e8'})
        d.async_set_properties.assert_awaited_once()
    async def test_inactive_receive_monitor_refuses_before_write(self):
        c,d=self.make();d._running=False
        with self.assertRaisesRegex(HAError,'monitor is not running'):
            await c.command({'106':'3200000a03e8'})
        d.async_set_properties.assert_not_awaited()
    async def test_unrelated_fresh_dp_does_not_ack_missing_program(self):
        c,d=self.make()
        d._retry_on_failed_connection=AsyncMock(return_value={'dps':{'20':True}})
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            with self.assertRaises(HAError):await c.command({'106':'3200000a03e8'})
    async def test_capture_never_overwrites_protected_program(self):
        c,d=self.make();c.programs={'Protected scene':{'106':'protected'}};c.store.async_save=AsyncMock()
        with self.assertRaisesRegex(HAError,'already exists'): await c.capture(' Protected scene ')
        self.assertEqual(c.programs,{'Protected scene':{'106':'protected'}})
        c.store.async_save.assert_not_awaited();d.async_set_properties.assert_not_awaited()
    async def test_capture_disk_failure_keeps_memory_unchanged(self):
        c,d=self.make();c.programs={'Protected scene':{'106':'protected'}}
        c.store.async_save=AsyncMock(side_effect=OSError('disk failure'))
        with self.assertRaises(OSError): await c.capture('new baseline')
        self.assertNotIn('new baseline',c.programs)
        self.assertEqual(c.programs['Protected scene'],{'106':'protected'})
    async def test_concurrent_capture_same_name_has_one_winner(self):
        c,d=self.make();c.store.async_save=AsyncMock()
        results=await asyncio.gather(c.capture('same'),c.capture('same'),return_exceptions=True)
        self.assertEqual(sum(isinstance(x,HAError) for x in results),1)
        c.store.async_save.assert_awaited_once()
        d.async_set_properties.assert_not_awaited()
    async def test_capture_refuses_incomplete_restore_state(self):
        for key,value in [('20',None),('104',''),('104','10x')]:
            c,d=self.make();c.store.async_save=AsyncMock();d._cached_state[key]=value
            with self.assertRaisesRegex(HAError,'valid reported'): await c.capture('invalid')
            c.store.async_save.assert_not_awaited()
