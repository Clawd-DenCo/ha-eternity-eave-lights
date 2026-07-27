"""Eternity Eave Lights companion for the official Tuya integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import (
    CONF_DEVICE_ID,
    CONF_TUYA_ENTRY_ID,
    EternityRuntimeData,
)

PLATFORMS = [Platform.LIGHT]

type EternityConfigEntry = ConfigEntry[EternityRuntimeData]


async def async_setup_entry(
    hass: HomeAssistant, entry: EternityConfigEntry
) -> bool:
    """Set up a configured Eternity controller."""
    tuya_entry = hass.config_entries.async_get_entry(entry.data[CONF_TUYA_ENTRY_ID])
    if tuya_entry is None or tuya_entry.runtime_data is None:
        raise ConfigEntryNotReady("The selected official Tuya entry is not loaded")

    manager = tuya_entry.runtime_data.manager
    device = manager.device_map.get(entry.data[CONF_DEVICE_ID])
    if device is None:
        raise ConfigEntryNotReady("The selected Tuya device is unavailable")

    entry.runtime_data = EternityRuntimeData(manager=manager, device=device)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: EternityConfigEntry
) -> bool:
    """Unload an Eternity controller."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
