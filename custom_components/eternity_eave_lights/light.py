"""Full-colour light entity for an Eternity controller."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.components.tuya.entity import TuyaEntity
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import EternityConfigEntry
from .codec import control_from_light_values, decode_control_data
from .const import DP_CONTROL, DP_POWER


async def async_setup_entry(
    hass, entry: EternityConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the full-colour entity."""
    data = entry.runtime_data
    async_add_entities([EternityEaveLight(data.device, data.manager)])


class EternityEaveLight(TuyaEntity, LightEntity, RestoreEntity):
    """Control the composite colour datapoint through official Tuya."""

    _attr_name = "Full Color"
    _attr_supported_color_modes = {ColorMode.HS}

    def __init__(self, device, manager) -> None:
        """Initialize the companion light entity."""
        super().__init__(
            device,
            manager,
            EntityDescription(
                key="eternity_full_color",
                name="Full Color",
            ),
        )
        self._control_cache: dict[str, int | str] = {}

    async def async_added_to_hass(self) -> None:
        """Restore the last commanded write-only control state."""
        await super().async_added_to_hass()
        if self._control():
            return
        previous = await self.async_get_last_state()
        if previous is None:
            return
        brightness = previous.attributes.get(ATTR_BRIGHTNESS)
        hs_color = previous.attributes.get(ATTR_HS_COLOR)
        if brightness is None or hs_color is None:
            return
        self._control_cache = control_from_light_values(brightness, hs_color)

    def _control(self) -> dict[str, int | str]:
        try:
            control = decode_control_data(self.device.status.get(DP_CONTROL))
        except (TypeError, ValueError):
            control = {}
        if control:
            self._control_cache = control
        return dict(self._control_cache)

    @property
    def is_on(self) -> bool:
        """Return whether the controller is powered on."""
        return bool(self.device.status.get(DP_POWER))

    @property
    def color_mode(self) -> ColorMode:
        """Return the active colour mode."""
        return ColorMode.HS

    @property
    def hs_color(self) -> tuple[float, float] | None:
        """Return hue and saturation in Home Assistant units."""
        control = self._control()
        if not control:
            return None
        return (
            float(control.get("h", 0)),
            float(control.get("s", 0)) * 100 / 255,
        )

    @property
    def brightness(self) -> int | None:
        """Return brightness in Home Assistant units."""
        control = self._control()
        if not control:
            return None
        raw_brightness = int(control.get("bright", 0))
        if raw_brightness:
            return round(raw_brightness * 255 / 1000)
        return int(control.get("v", 0))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on and optionally update colour/brightness."""
        control = self._control() or {
            "change_mode": "direct",
            "h": 0,
            "s": 0,
            "v": 255,
            "bright": 1000,
            "temperature": 0,
        }

        if ATTR_HS_COLOR in kwargs:
            hue, saturation = kwargs[ATTR_HS_COLOR]
            control["h"] = round(hue)
            control["s"] = round(saturation * 255 / 100)

        if ATTR_BRIGHTNESS in kwargs:
            brightness = int(kwargs[ATTR_BRIGHTNESS])
            control["v"] = brightness
            control["bright"] = round(brightness * 1000 / 255)

        commands = [{"code": DP_POWER, "value": True}]
        if ATTR_HS_COLOR in kwargs or ATTR_BRIGHTNESS in kwargs:
            commands.append(
                {"code": DP_CONTROL, "value": control}
            )
        await self._async_send_commands(commands)
        if ATTR_HS_COLOR in kwargs or ATTR_BRIGHTNESS in kwargs:
            self._control_cache = dict(control)
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the controller off."""
        await self._async_send_commands([{"code": DP_POWER, "value": False}])
