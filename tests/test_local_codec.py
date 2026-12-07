import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('local_codec',Path(__file__).parents[1]/'custom_components/eternity_eave_lights/local_codec.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
class LocalCodecTests(unittest.TestCase):
    def test_scene_report(self):
        self.assertEqual(c.decode('3200000a03e8')['brightness'],1000)
        self.assertIsNone(c.decode('3200000a03e8')['rgb'])
    def test_scene_brightness_preserves_program(self):
        self.assertEqual(c.brightness('3200000a03e8',250),'3200000a00fa')
    def test_static_color(self):
        raw=c.solid((255,0,0),250)
        self.assertEqual(raw,'ff00000000fa0#00ff0000')
        self.assertEqual(c.decode(raw)['rgb'],(255,0,0))
    def test_mask_56_not_24(self):
        raw='1'*56
        self.assertEqual(c.mask(raw,56,False),'1'*55+'0')
        self.assertEqual(c.mask(c.mask(raw,1,False),1,True),raw)
    def test_envelope_and_range_rejection(self):
        for raw in ['',None,{},'3200000a03e9','not a program','ff00000003e80#00<script>']:
            with self.assertRaises(ValueError):c.decode(raw)
        for value in [-1,1001,True,1.5]:
            with self.assertRaises(ValueError):c.brightness('3200000a03e8',value)
    def test_mask_bounds(self):
        for index in [0,57]:
            with self.assertRaises(ValueError):c.mask('1'*56,index,True)
    def test_unknown_tail_lossless(self):
        raw='ff00000003e81#00ff0000#0000ff00'
        self.assertEqual(c.decode(raw)['raw'],raw)
        self.assertEqual(c.brightness(raw,500),raw[:8]+'01f4'+raw[12:])
