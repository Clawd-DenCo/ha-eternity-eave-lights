"""Config flow for Eternity Eave Lights."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult

from .const import (
    CONF_DEVICE_ID,
    CONF_TUYA_ENTRY_ID,
    DOMAIN,
    DP_CONTROL,
    DP_POWER,
)


class EternityEaveLightsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a supported controller from the official Tuya integration."""

    VERSION = 1

    def _available_devices(self) -> dict[str, str]:
        choices: dict[str, str] = {}
        configured = {
            entry.data.get(CONF_DEVICE_ID)
            for entry in self._async_current_entries()
        }
        for tuya_entry in self.hass.config_entries.async_entries("tuya"):
            listener = tuya_entry.runtime_data
            if listener is None:
                continue
            for device in listener.manager.device_map.values():
                codes = set(device.status) | set(device.function)
                if (
                    device.id not in configured
                    and DP_POWER in codes
                    and DP_CONTROL in codes
                ):
                    key = f"{tuya_entry.entry_id}|{device.id}"
                    model = getattr(device, "model", None)
                    suffix = f" ({model})" if model else ""
                    choices[key] = f"{device.name}{suffix}"
        return choices

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Select the official Tuya device."""
        choices = self._available_devices()
        if not choices:
            return self.async_abort(reason="no_supported_devices")

        if user_input is not None:
            tuya_entry_id, device_id = user_input["device"].split("|", 1)
            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=choices[user_input["device"]],
                data={
                    CONF_TUYA_ENTRY_ID: tuya_entry_id,
                    CONF_DEVICE_ID: device_id,
                },
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("device"): vol.In(choices)}),
        )
