"""Regression for the inherited official-Tuya unique ID namespace."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

class CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator
class LightEntity: pass

class IdentityTests(unittest.TestCase):
    def test_original_tuya_namespace_is_preserved(self):
        source = (Path(__file__).parents[1] / 'custom_components/eternity_eave_lights/light.py').read_text()
        tree = ast.parse(source)
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
        init = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
        cls.body = [init]
        ns = {'CoordinatorEntity': CoordinatorEntity, 'LightEntity': LightEntity}
        exec(compile(ast.Module(body=[cls], type_ignores=[]), '<identity>', 'exec'), ns)
        c = SimpleNamespace(entry=SimpleNamespace(data={'device_id': 'test-controller'}))
        entity = ns['EternityLight'](c)
        self.assertEqual(entity._attr_unique_id, 'tuya.test-controllereternity_full_color')
