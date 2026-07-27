"""Tests for the raw Tuya control-data codec."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

CODEC_PATH = (
    Path(__file__).parents[1]
    / "custom_components"
    / "eternity_eave_lights"
    / "codec.py"
)
SPEC = importlib.util.spec_from_file_location("eternity_codec", CODEC_PATH)
assert SPEC and SPEC.loader
codec = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(codec)


class CodecTests(unittest.TestCase):
    """Validate the Tuya raw payload conversions."""

    def test_direct_round_trip(self) -> None:
        source = {
            "change_mode": "direct",
            "h": 60,
            "s": 255,
            "v": 64,
            "bright": 250,
            "temperature": 0,
        }
        encoded = codec.encode_control_data(source)
        self.assertEqual(encoded, "0003C00FF004000FA0000")
        self.assertEqual(codec.decode_control_data(encoded), source)

    def test_gradient_round_trip(self) -> None:
        source = {
            "change_mode": "gradient",
            "h": 360,
            "s": 128,
            "v": 255,
            "bright": 1000,
            "temperature": 500,
        }
        self.assertEqual(
            codec.decode_control_data(codec.encode_control_data(source)), source
        )

    def test_sdk_json_input(self) -> None:
        raw = (
            '{"change_mode":"direct","h":0,"s":255,"v":255,'
            '"bright":1000,"temperature":0}'
        )
        self.assertEqual(codec.decode_control_data(raw)["s"], 255)

    def test_values_are_bounded(self) -> None:
        decoded = codec.decode_control_data(
            {
                "change_mode": "direct",
                "h": 900,
                "s": -1,
                "v": 999,
                "bright": 9999,
                "temperature": -20,
            }
        )
        self.assertEqual(
            decoded,
            {
                "change_mode": "direct",
                "h": 360,
                "s": 0,
                "v": 255,
                "bright": 1000,
                "temperature": 0,
            },
        )

    def test_invalid_raw_length_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "21 hex characters"):
            codec.decode_control_data("0123")

    def test_home_assistant_values_convert_to_control_data(self) -> None:
        self.assertEqual(
            codec.control_from_light_values(128, (60, 100)),
            {
                "change_mode": "direct",
                "h": 60,
                "s": 255,
                "v": 128,
                "bright": 502,
                "temperature": 0,
            },
        )

    def test_home_assistant_values_are_bounded(self) -> None:
        converted = codec.control_from_light_values(999, (500, -20))
        self.assertEqual(converted["h"], 360)
        self.assertEqual(converted["s"], 0)
        self.assertEqual(converted["v"], 255)
        self.assertEqual(converted["bright"], 1000)


if __name__ == "__main__":
    unittest.main()
