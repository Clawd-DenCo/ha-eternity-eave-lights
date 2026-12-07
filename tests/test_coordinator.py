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
        device=SimpleNamespace(_cached_state={'20':True,'106':'3200000a03e8','104':'1'*56},async_set_properties=AsyncMock())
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
            with self.assertRaisesRegex(HAError,'did not report'): await c.command({'106':'3200000a00fa'})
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
