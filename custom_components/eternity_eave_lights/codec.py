"""Codec for Tuya's ``dj_v2_contr_alg`` raw control datapoint."""

from __future__ import annotations

import json
from typing import Any

CONTROL_DATA_LENGTH = 21


def _bounded_int(value: Any, minimum: int, maximum: int) -> int:
    number = int(round(float(value)))
    return max(minimum, min(maximum, number))


def decode_control_data(value: Any) -> dict[str, int | str]:
    """Decode either the SDK's JSON form or the Tuya raw hexadecimal form."""
    if isinstance(value, dict):
        source = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return {}
        if text.startswith("{"):
            source = json.loads(text)
        else:
            if len(text) != CONTROL_DATA_LENGTH:
                raise ValueError(
                    f"control_data must contain {CONTROL_DATA_LENGTH} hex characters"
                )
            try:
                return {
                    "change_mode": "gradient" if int(text[0], 16) == 1 else "direct",
                    "h": int(text[1:5], 16),
                    "s": int(text[5:9], 16),
                    "v": int(text[9:13], 16),
                    "bright": int(text[13:17], 16),
                    "temperature": int(text[17:21], 16),
                }
            except ValueError as exc:
                raise ValueError("control_data is not valid hexadecimal") from exc
    else:
        return {}

    return {
        "change_mode": (
            "gradient" if source.get("change_mode") == "gradient" else "direct"
        ),
        "h": _bounded_int(source.get("h", 0), 0, 360),
        "s": _bounded_int(source.get("s", 0), 0, 255),
        "v": _bounded_int(source.get("v", 0), 0, 255),
        "bright": _bounded_int(source.get("bright", 0), 0, 1000),
        "temperature": _bounded_int(source.get("temperature", 0), 0, 1000),
    }


def encode_control_data(value: dict[str, Any]) -> str:
    """Encode control values into Tuya's ``dj_v2_contr_alg`` raw form."""
    normalized = decode_control_data(value)
    mode = 1 if normalized.get("change_mode") == "gradient" else 0
    return (
        f"{mode:X}"
        f"{int(normalized.get('h', 0)):04X}"
        f"{int(normalized.get('s', 0)):04X}"
        f"{int(normalized.get('v', 0)):04X}"
        f"{int(normalized.get('bright', 0)):04X}"
        f"{int(normalized.get('temperature', 0)):04X}"
    )
