"""App-captured white records, offline only; no physical replay qualification."""
import unittest
import test_native_controls as native

c = native.c


class WhiteCodecTests(unittest.TestCase):
    def test_exact_app_records(self):
        for kelvin, record in {2200: 'ff000000', 2700: '94004a20', 3000: '6b20652b', 4000: '42147036', 5000: '311e7d44', 6000: '21308048'}.items():
            raw = c.white_preset('ff00000a03e80#0000ff00', kelvin)
            self.assertEqual(raw, 'ff00000a03e80#' + record)
            self.assertEqual(c.decode(raw)['white_kelvin'], kelvin)
            self.assertIsNone(c.decode(raw)['rgb'])
            self.assertIsNone(c.decode(raw)['palette'])

    def test_preserves_effect_speed_and_brightness(self):
        raw = c.palette('3211020801f4', [(1, 2, 3), (4, 5, 6)])
        changed = c.white_preset(raw, 2700)
        self.assertEqual(changed[2:12], raw[2:12])
        self.assertEqual(changed[12:], '0#94004a20')
        self.assertEqual(c.decode(changed)['effect'], 'Vibe')

    def test_rejects_unobserved_values_without_interpolation(self):
        for value in (0, 2199, 2699, 3500, 6001, True, 2700.0, '2700', None):
            with self.assertRaises(ValueError):
                c.white_preset('ff00000a03e80#ff000000', value)

    def test_other_edits_preserve_white_record(self):
        raw = 'ff00000a03e80#21308048'
        for changed in (c.brightness(raw, 500), c.speed(raw, 520), c.effect(raw, 'Chase')):
            self.assertEqual(changed[12:], raw[12:])
            self.assertEqual(c.decode(changed)['white_kelvin'], 6000)

    def test_unknown_records_and_multirecord_whites_remain_lossless(self):
        for raw in ('ff00000a03e80#21308049', 'ff00000a03e81#21308048#ff000000',
                    '3200000a03e80#21308048', 'ff00000a03e80#00ffffff'):
            self.assertIsNone(c.decode(raw)['white_kelvin'])
            self.assertEqual(c.brightness(raw, 500)[12:], raw[12:])
        self.assertEqual(c.decode('FF00000A03E80#FF000000')['white_kelvin'], 2200)

    def test_unknown_effect_cannot_be_rewritten(self):
        with self.assertRaises(ValueError):
            c.white_preset('abff000a03e8', 2200)


class WhiteServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_service_preserves_power_and_mask(self):
        light, state = native.NativeLightTests.make(self)
        await light.async_set_white_preset(2700)
        self.assertEqual(state, {'106': 'ff11012301f40#94004a20', '20': False, '104': '101'})

    async def test_invalid_preset_does_not_mutate_state(self):
        light, state = native.NativeLightTests.make(self)
        before = state.copy()
        with self.assertRaises(ValueError):
            await light.async_set_white_preset(3500)
        self.assertEqual(state, before)

    async def test_white_metadata_tracks_the_reported_preset(self):
        light, state = native.NativeLightTests.make(self)
        await light.async_set_white_preset(5000)
        self.assertEqual(light.extra_state_attributes['white_kelvin'], 5000)
        self.assertFalse(state['20'])
        self.assertEqual(state['104'], '101')

    async def test_every_named_preset_service_uses_its_exact_record(self):
        light, state = native.NativeLightTests.make(self)
        self.assertEqual(set(c.WHITE_PRESETS), {2200, 2700, 3000, 4000, 5000, 6000})
        for kelvin, record in c.WHITE_PRESETS.items():
            await light.async_set_white_preset(kelvin)
            self.assertEqual(state['106'][12:], '0#' + record)
            self.assertEqual(light.extra_state_attributes['white_kelvin'], kelvin)
