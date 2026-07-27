# Eternity Eave Lights

A Home Assistant companion integration for Eternity Eave Lights connected
through Home Assistant's official Tuya integration.

The affected controller exposes power as the standard `switch_led` datapoint,
but publishes colour and brightness through a product-specific composite
`control_data` datapoint. Home Assistant therefore creates an on/off-only
entity. This integration reuses the authenticated official Tuya connection and
adds a second light entity with HS colour and brightness controls.

The controller does not report its composite colour datapoint after writes.
The companion therefore retains the last colour and brightness commanded
through Home Assistant and restores that state after Home Assistant restarts.
Set the desired normal state once through the companion entity before relying
on automations that must restore the previous colour.

## Requirements

- Home Assistant 2026.7.4 or newer
- The official Tuya integration configured and working
- An Eternity Eave Lights device exposing `switch_led` and `control_data`

This is not a LocalTuya integration and does not require a device local key.

## Installation

Install the repository as a HACS custom integration, restart Home Assistant,
then add **Eternity Eave Lights** from **Settings > Devices & services**.
Select the Tuya device when prompted.

## Safety

The existing official Tuya entity is not replaced. Removing this integration
returns Home Assistant to the original power-only entity.
