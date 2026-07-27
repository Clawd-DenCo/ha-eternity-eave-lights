"""Constants for the Eternity Eave Lights integration."""

from dataclasses import dataclass
from typing import Any

DOMAIN = "eternity_eave_lights"
CONF_TUYA_ENTRY_ID = "tuya_entry_id"
CONF_DEVICE_ID = "device_id"

DP_POWER = "switch_led"
DP_CONTROL = "control_data"


@dataclass(slots=True)
class EternityRuntimeData:
    """Runtime data shared by the integration platforms."""

    manager: Any
    device: Any
