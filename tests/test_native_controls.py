"""Synthetic protocol and entity contracts; not a complete HA runtime test."""
import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

ROOT = Path(__file__).parents[1] / 'custom_components/eternity_eave_lights'
spec = importlib.util.spec_from_file_location('native_codec', ROOT / 'local_codec.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


class NativeCodecTests(unittest.TestCase):
    def test_all_observed_selectors_are_unique(self):
        self.assertEqual(len(c.EFFECTS), 21)
        self.assertEqual(len(set(c.EFFECTS.values())), 21)
        for name, code in c.EFFECTS.items():
            raw = c.effect('3205006401f4', name)
            self.assertEqual(raw, f'32{code:02x}006401f4')
            self.assertEqual(c.decode(raw)['effect'], name)

    def test_single_palette_preserves_nonzero_effect_and_speed(self):
        raw = c.palette('3211012301f4', [(17, 34, 51)])
        self.assertEqual(raw, 'ff11012301f40#00112233')
        state = c.decode(raw)
        self.assertEqual(state['rgb'], (17, 34, 51))
        self.assertEqual(state['effect'], 'Vibe')
        self.assertEqual(state['speed'], 291)

    def test_ordered_palettes_one_through_six_synthetic(self):
        colours = [(11, 22, 33), (44, 55, 66), (77, 88, 99),
                   (100, 110, 120), (130, 140, 150), (160, 170, 180)]
        for count in range(1, 7):
            raw = c.palette('3205012301f4', colours[:count])
            self.assertEqual(raw[12], str(count - 1))
            self.assertEqual(c.decode(raw)['palette'], colours[:count])
            self.assertEqual(c.decode(raw)['rgb'], colours[0] if count == 1 else None)

    def test_one_colour_edit_does_not_reset_effect_speed_brightness(self):
        raw = c.palette('321100fa01f4', [(10, 20, 30), (40, 50, 60)])
        changed = c.palette(raw, [(10, 20, 30), (70, 80, 90)])
        self.assertEqual(raw[:22], changed[:22])
        self.assertEqual(c.decode(changed)['palette'][1], (70, 80, 90))

    def test_effect_and_speed_changes_preserve_palette(self):
        raw = c.palette('3205012301f4', [(17, 34, 51), (68, 85, 102)])
        changed = c.effect(raw, 'Blocking')
        self.assertEqual(changed[:2] + changed[4:], raw[:2] + raw[4:])
        for value in (10, 520, 840, 1000):
            sped = c.speed(changed, value)
            self.assertEqual(sped[:4] + sped[8:], changed[:4] + changed[8:])
            self.assertEqual(c.decode(sped)['speed'], value)

    def test_palette_validation(self):
        for colours in ([], [(0, 0, 0)] * 7, 'red', [[True, 0, 0]],
                        [[0, 0]], [[0, -1, 256]], [[1.5, 0, 0]], [None]):
            with self.assertRaises(ValueError):
                c.palette('3205000a03e8', colours)

    def test_speed_and_effect_validation(self):
        for value in (0, 9, 1001, True, 10.5, '100'):
            with self.assertRaises(ValueError):
                c.speed('3205000a03e8', value)
        with self.assertRaises(ValueError):
            c.effect('3205000a03e8', 'Invented effect')
        for raw in ('ab05000a03e8', '32ff000a03e8'):
            for transform in (lambda x: c.speed(x, 10),
                              lambda x: c.effect(x, 'Chase'),
                              lambda x: c.palette(x, [(1, 2, 3)])):
                with self.assertRaises(ValueError):
                    transform(raw)

    def test_unknown_or_mismatched_tail_is_not_decoded_as_a_palette(self):
        for raw in ('ff11000a03e81#00112233', 'ff11000a03e80#01112233'):
            self.assertIsNone(c.decode(raw)['palette'])
            self.assertEqual(c.brightness(raw, 500)[12:], raw[12:])


def light_class():
    tree = ast.parse((ROOT / 'light.py').read_text())
    cls = next(x for x in tree.body if isinstance(x, ast.ClassDef))
    cls.bases = [ast.Name(id='object', ctx=ast.Load())]
    ns = {key: getattr(c, key) for key in ('decode', 'brightness', 'palette', 'effect', 'speed', 'white_preset', 'EFFECTS')}
    ns.update(ColorMode=SimpleNamespace(RGB='rgb', BRIGHTNESS='brightness'),
              LightEntityFeature=SimpleNamespace(EFFECT=4))
    exec(compile(ast.fix_missing_locations(ast.Module(body=[cls], type_ignores=[])),
                 '<light-contract>', 'exec'), ns)
    return ns['EternityLight']


class NativeLightTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        cls = light_class()
        light = object.__new__(cls)
        state = {'106': '3211012301f4', '20': False, '104': '101'}
        async def update(transform, power=None):
            state['106'] = transform(state['106'])
            if power is not None:
                state['20'] = power
        async def command(props):
            state.update(props)
        light.coordinator = SimpleNamespace(programs={}, data=state,
                                            update_program=AsyncMock(side_effect=update),
                                            command=AsyncMock(side_effect=command))
        return light, state

    async def test_standard_rgb_preserves_native_effect_and_speed(self):
        light, state = self.make()
        await light.async_turn_on(rgb_color=(17, 34, 51), brightness=128)
        self.assertEqual(state['106'], 'ff11012301f60#00112233')
        self.assertTrue(state['20'])
        self.assertEqual(state['104'], '101')

    async def test_services_do_not_change_power_or_mask(self):
        light, state = self.make()
        await light.async_set_palette([[17, 34, 51], [68, 85, 102]])
        await light.async_set_speed(1000)
        self.assertFalse(state['20'])
        self.assertEqual(state['104'], '101')
        self.assertEqual(c.decode(state['106'])['effect'], 'Vibe')
        self.assertEqual(c.decode(state['106'])['speed'], 1000)

    async def test_saved_program_keeps_precedence_and_restores_mask(self):
        light, state = self.make()
        light.coordinator.programs['Chase'] = {'106': '3205006403e8', '104': '111', '20': False}
        await light.async_turn_on(effect='Chase')
        self.assertEqual(state, {'106': '3205006403e8', '104': '111', '20': True})

    async def test_native_effect_and_list(self):
        light, state = self.make()
        self.assertEqual(len(light.effect_list), 21)
        await light.async_turn_on(effect='Chain')
        self.assertEqual(state['106'], '320b012301f4')
        self.assertEqual(light.effect, 'Chain')
