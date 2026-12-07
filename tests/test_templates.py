"""Direct HA-stub contracts for separate template storage and replay."""
import asyncio
import unittest
from unittest.mock import AsyncMock, patch
import test_coordinator as base

class TemplateTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        c, d = base.CoordinatorTests.make(self)
        c.programs['Christmas mode'] = dict(d._cached_state)
        async def update(props): d._cached_state.update(props)
        d.async_set_properties.side_effect = update
        return c, d

    async def test_import_christmas_does_not_touch_original_or_device(self):
        c, d = self.make()
        original = dict(c.programs['Christmas mode'])
        d._cached_state['106'] = 'other'
        await c.save_template('Christmas mode', 'full', 'Christmas mode')
        self.assertEqual(c.templates['Christmas mode']['props'], original)
        self.assertEqual(c.programs['Christmas mode'], original)
        d.async_set_properties.assert_not_awaited()

    async def test_mask_replay_does_not_restore_colour_or_power(self):
        c, d = self.make()
        await c.save_template('Mask')
        d._cached_state.update({'104':'0'*56,'20':False,'106':'3205000a03e8'})
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            await c.apply_template('Mask')
        d.async_set_properties.assert_awaited_once_with({'104':'1'*56})
        self.assertFalse(d._cached_state['20'])
        self.assertEqual(d._cached_state['106'],'3205000a03e8')

    async def test_full_replay_exact(self):
        c, d = self.make()
        await c.save_template('Full','full')
        expected = dict(c.templates['Full']['props'])
        d._cached_state['104']='0'*56
        with patch.object(asyncio,'sleep',new=AsyncMock()):
            await c.apply_template('Full')
        d.async_set_properties.assert_awaited_once_with(expected)

    async def test_existing_template_cannot_be_overwritten(self):
        c,d=self.make()
        await c.save_template('Christmas mode','full','Christmas mode')
        before=dict(c.templates)
        with self.assertRaises(base.HAError):
            await c.save_template('Christmas mode','mask')
        self.assertEqual(c.templates,before)

    async def test_invalid_name_kind_source_and_mask(self):
        for name,kind,source in [('', 'mask',None),('x'*81,'mask',None),('x','bad',None),('x','full','missing')]:
            c,d=self.make()
            with self.assertRaises(base.HAError): await c.save_template(name,kind,source)
            self.assertFalse(c.templates)
        c,d=self.make();d._cached_state['104']='invalid'
        with self.assertRaises(base.HAError):await c.save_template('x')

    async def test_unknown_replay_does_not_write(self):
        c,d=self.make()
        with self.assertRaises(base.HAError): await c.apply_template('missing')
        d.async_set_properties.assert_not_awaited()

    async def test_save_failure_does_not_change_memory(self):
        c,d=self.make()
        c.template_store = type('FailStore',(),{'async_save':AsyncMock(side_effect=OSError('disk'))})()
        with self.assertRaises(OSError): await c.save_template('new')
        self.assertFalse(c.templates)
