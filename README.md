# Eternity Eave Lights

Home Assistant local companion for Enbrighten Eternity controllers, using an
existing **tuya-local** connection. No second LAN socket, cloud login or copied
local key is required. Version 0.2 replaces the old cloud-only companion.

## Controls

- RGB colour and brightness for the verified Eternity solid-colour format.
- Brightness changes preserve an existing scene's entire mode/colour tail.
- Per-lamp enable switches sized from the device's reported mask (not fixed at 24).
- Persistent named program capture and exact replay of mode, lamp mask and power.
- Program selection through a select entity or light effects dropdown.

Choose a scene in the vendor app, then call `eternity_eave_lights.capture_program`
on the companion light with a `name`. The saved program appears in the selector.
`eternity_eave_lights.apply_program` accepts a previously captured DP106 `program`
string for automation. Keep household captures private.

## Installation and migration

Install `make-all/tuya-local` and configure the Eternity controller first (profile
`enbrighten_eternity_eave_lights`). Install this repository through HACS, restart
HA, then add **Eternity Eave Lights**. An existing v0.1 companion with the same
device ID automatically uses the local device instead of a stale cloud entry;
the light's unique ID is preserved. The official Tuya power entity is untouched.

## State and compatibility

The transport adapter depends on tuya-local's internal device cache and should
be requalified after its upgrades. It deliberately excludes pending command
values: writes must be echoed in the device cache within ten seconds or the
service raises an error. This is protocol acknowledgement, not proof of physical
colour. Camera checks are still required for hardware qualification.

This is **not yet a claim of full vendor-app parity**. Arbitrary per-lamp RGB
painting, undocumented effect identifiers/speed ranges and UI palette editing
are not fabricated. Captured programs can be replayed losslessly; enable masks
are independent of colour. Animated modes do not pretend to have one RGB colour.

## Tests

`python3 -m unittest discover -s tests -v`

Tests cover protocol codecs, bounded masks, lossless scene brightness, separation
of pending and reported state, acknowledgement failure and persistent capture.
Coordinator tests use a lightweight HA interface stub, not a complete HA runtime.

## Rollback

Keep a private copy of the previous custom component before deploying. Restore
that directory and restart HA to revert. Neither integration removes the other
Tuya control entities. Preserve the original reported program and lamp mask
before physical tests and replay them afterwards.

## Qualification status (development build)

Direct hardware checks on an Eternity controller verified full-brightness red
and blue, scene-preserving dimming, a single lamp-mask bit change, and exact
restoration of the original program, mask and power. Camera snapshots confirmed
red, blue and the restored multicolour program. The legacy light identity also
survived restart. Twenty-one offline tests pass.

This is a development build, not a full-parity release. An initial mid-brightness
solid command failed strict acknowledgement and is under investigation; do not
assume all brightness/colour combinations are qualified. A controller echo is
not a calibrated luminance measurement. Per-lamp physical index calibration,
arbitrary per-lamp RGB and effect editing remain unfinished.

A subsequent bounded run passed **20 alternating full/mid-brightness solid
commands** with reported-state verification and final original-program
restoration. The earlier acknowledgement timeout remains recorded rather than
being silently reclassified as success.


### Reload qualification and remaining protocol work

A supported config-entry reload retained the saved original program and exact
reported mode, enable mask and power state. This is an integration-reload check,
not a full-host reboot or disconnect/reconnect qualification.

The official Tuya diagnostics for the tested product advertise only power,
countdown and the generic write-only `control_data` function. They do not supply
the DP106 effect/palette schema. The existing static codec and captured-scene
replay must not be mistaken for that missing schema.

To qualify native effect editing, collect paired vendor-app actions and reported
DP106 values for one named effect at a time, two speed settings, a two-colour
palette and one individually painted lamp; always capture and restore the exact
starting mode and enable mask. Different Enbrighten product families use different
formats. Do not guess effect IDs from another controller or sweep unknown values.
