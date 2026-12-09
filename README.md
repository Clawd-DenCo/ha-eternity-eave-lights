# Eternity Eave Lights

Home Assistant local companion for Enbrighten Eternity controllers, using an
existing **tuya-local** connection. No second LAN socket, cloud login or copied
local key is required. Version 0.2 replaced the old cloud-only companion. Version 0.3 adds app-captured
effect selectors and explicit colour palettes; see qualification limits below.

## Current scope summary

The deployed development integration includes native effects, ordered RGB
palettes, six exact White presets, enable masks, HA-only mask/full templates,
and the responsive control card described below. Earlier qualification notes
are historical milestones, not a claim that later-added controls are missing.
Vendor-app template storage remains distinct and is not implemented. Physical
motion and colourimetry must not be inferred from reported-state checks.

## Controls

- RGB colour and brightness, retaining the current app-observed effect and speed.
- Twenty-one app-labelled native effects in the light effect dropdown.
- Ordered one-to-six-colour palettes via `eternity_eave_lights.set_palette`.
- A raw effect-speed slider and `eternity_eave_lights.set_speed` (10–1000).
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
values: writes are checked against a fresh full status reply using the same
transport lock. An old matching cache value is not success. Commands are refused
before the shared receive monitor starts; bounded verification failures raise an
error rather than retrying the write. This is protocol acknowledgement, not proof of physical
colour. Camera checks are still required for hardware qualification.

This is **not yet a claim of full vendor-app parity**. Native effects, speed
endpoints, RGB palettes and six exact white records have paired app observations.
HA-only templates and the dedicated dashboard are implemented and live-tested;
they do not create vendor-app template entries. Arbitrary per-lamp RGB painting
was not demonstrated by the app's numbered enable/disable controls and is not
claimed. Captured programs replay losslessly; enable masks are independent of
colour. Multicolour palettes do not pretend to have one RGB colour.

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

For additional protocol fields, collect paired vendor-app actions and reported
DP106 values, changing one control at a time; always capture and restore a fresh
starting mode, enable mask and power. The native effect/speed/palette captures
and white records described below already exist. Numbered lamp controls
established enable masks, not individual RGB painting. Different Enbrighten
product families use different formats; do not guess selectors or sweep unknown
values.


### Version 0.3 native controls — development qualification

Direct paired app changes identified all 21 effect selectors (list order is not
selector order), a 10–1000 raw speed field, and ordered explicit RGB records.
App minimum corresponds to raw 10 and maximum to raw 1000. Intermediate app
percentages were approximate, so the slider intentionally exposes raw values
rather than claiming an exact vendor percentage conversion.

The explicit-colour frame retains its effect selector: it is not necessarily a
static solid mode. Editing RGB must not silently clear the effect or speed.
`set_palette` accepts `colours`, a list of one to six RGB triplets; `set_speed`
accepts integer `value`. Both preserve power, enabled lamps, brightness and other
unmodified fields. Standard light turn-on still powers the light on. Selecting a
saved program preserves its earlier replay behavior and takes precedence over a
native effect with the same name.

Owner-assisted captures cover palette counts **1, 2, 3 and 6**. Subsequent
direct hardware checks generated four- and five-colour palettes and verified
fresh device-status replies; camera snapshots showed multicolour output. This
is not full temporal or colourimetric qualification of every effect/palette.
New tests use synthetic values and lightweight entity/coordinator contracts,
not a complete Home Assistant runtime. Source tests do not establish deployment,
service registration or successful physical replay of the newly generated frames.

Earlier manufacturer-schema blockers are historical: effect, speed, palette
and the six exact white presets now have app-paired evidence. Arbitrary white
interpolation and per-lamp RGB painting remain unsupported. Do not extrapolate
unobserved record types or brute-force unknown selectors.


### Live follow-up verification

Version 0.3 was deployed and its new services, 21 native effect choices and raw
speed entity were verified in a running Home Assistant instance. **39 offline
tests** pass. **28 live command/readback checks** passed after the acknowledgement
fix: two-, four- and five-colour palettes; speed service maximum and number-slider
minimum; all 21 named effect commands; standard RGB retaining the selected effect
and speed; and exact saved-state restoration. This is direct verification, not
an independent review or visual motion qualification of all 21 effects.

A first attempt exposed a real acknowledgement defect: an old cache value could
falsely look like a restored state while an earlier write was still settling.
That attempt is recorded as a failure, not included in the passing count.
Commands now refuse to run before the shared Tuya receive monitor starts and
check a **fresh full status reply** under the existing transport lock. No second
LAN connection, fabricated optimistic state or automatic write retry is used.

Separate longer-settle solid-red and solid-blue trials were visually confirmed
through the camera, followed by exact six-colour baseline restoration and a
separate delayed state check. Camera frames during slow animated effects do not
establish immediate colour settling; animation timing and complete UI parity
remain development work. White-temperature records, template editing and
per-lamp RGB painting remain unqualified; the observed app UI demonstrates
per-lamp enable masks, not necessarily arbitrary per-lamp RGB painting.

### Six exact White presets (live development build)

Paired vendor-app temperature-only changes establish six opaque records:
2200K, 2700K, 3000K, 4000K, 5000K and 6000K. The deployed
`eternity_eave_lights.set_white_preset` service accepts only these values.
It replaces the palette with one white record, retaining effect, speed,
brightness, power and lamp mask. It does not select Solid, infer RGBW channel
semantics, interpolate temperatures or claim calibrated Kelvin output.
Unknown records remain lossless, not misrepresented as RGB. The reported
`white_kelvin` attribute identifies an exact matched preset.

### HA Custom Templates and control card

The companion now has a **separate HA-only Custom Template store and selector**.
It does not create, rename or delete entries in the vendor app. Paired app
observations demonstrated mask-only template replay; no vendor template-storage
API is claimed. A full-state HA template retains the exact program, enable mask
and power. A mask template changes enabled lamps only, retaining current colour,
effect, speed, brightness and power. Names are limited to 80 characters and
existing HA templates cannot be overwritten by `save_template`.

Services on the companion light:
- `save_template`: `name`, `kind` (`mask` or `full`, default `mask`), optional
  `program_name` to copy a previously captured program without changing it.
- `apply_template`: `name`. Full-state replay includes the saved power state.

For example, copying a protected saved program into a same-named full-state
HA template leaves the original saved program untouched. This is explicitly
**not a vendor-app template entry**.

`dashboard/eternity-card.js` provides native effect selection, brightness,
raw speed, six exact White buttons, a one-to-six ordered RGB palette editor,
HA template save/replay and numbered lamp enable controls. Palette changes are
staged locally until Apply; status reports errors rather than claiming success.
The card needs no third-party frontend libraries. Copy it to HA `www/`, register
`/local/eternity-card.js?v=1` as a JavaScript module resource, then add a card:

```yaml
type: custom:eternity-card
entity: light.your_eternity_light
template_entity: select.your_custom_template_selector
lamp_entities:
  - switch.your_lamp_1
  # Continue in controller-index order for every lamp.
```

Explicit lamp entity IDs scope the UI to one controller. Numbered grid positions
are controller indices, not a verified physical arrangement. White and palette
services preserve power; standard light effect/brightness actions power on.

### Follow-up qualification

All six White preset service calls passed fresh full-status verification and
separate delayed HA state reads. Their effect, speed, brightness, mask and power
were retained, and the newly captured pre-test baseline was restored. Camera
frames were collected, but the daylight view did not expose the eave run clearly:
**no visual Kelvin accuracy or colourimetric qualification is claimed**.

HA mask and full-state template replay passed live checks. A saved program was
copied exactly into a full-state HA template without modifying its original;
separate template persistence and original-program preservation survived a
supported companion reload. The card resource was served byte-for-byte and its
dashboard configuration read back from HA. Browser tests on a synthetic HA state
covered White, ordered palette, template save/apply, visible command errors,
21 effect choices, 56 lamp buttons and a 390px layout without horizontal overflow.
Subsequent authenticated HA dashboard journeys also passed White selection,
ordered two-colour palette application, a scoped lamp toggle and saving/replaying
a full-state HA template. Each physical journey used a fresh saved baseline and
verified restoration in finally; frontend reported-state propagation was awaited.
The live dashboard rendered at 390px without document horizontal overflow.

The source suite now has **56 distinct offline tests** (lightweight HA stubs),
including template replay, no-overwrite, validation and storage-failure contracts.
Lamp switches now use the same fresh-status acknowledgement path as light writes,
not a matching stale mask cache. Full animation timing, arbitrary network-loss
recovery and complete vendor-app template parity remain unqualified.

A supported reload of the matching **tuya-local transport entry** also passed:
the shared connection reloaded, one White service call succeeded with fresh
full-status verification, and the fresh pre-test program/mask/power baseline
was restored. This qualifies that supported reconnect path, not arbitrary
network loss, controller reboot, or firmware behavior.

### Refined control interface

The card now groups everyday controls first: a single power button, a staged
0–100% brightness slider, named White presets with illustrative swatches, and
a separate ordered-colour editor. Only the chosen number of colour pickers is
shown. Current effect, brightness and raw speed load from reported HA state;
background updates retain unsent edits. The editor initially opens the reported
white/RGB mode.

Saved HA templates and individual lamps expand on demand. Template saving
defaults to full-state, explains lamp-only versus full-state replay, rejects empty
and duplicate names, and never replaces an existing template. Saving captures
the reported device state, not unapplied editor drafts.

Controls have explicit labels, keyboard focus outlines, touch-sized buttons,
theme-aware colours and visible pending/error feedback. Commands are disabled
while a request is pending or the light is unavailable; missing scoped lamp
entities cannot be operated. Speed remains the honest raw controller scale,
not an invented vendor percentage.

When updating the JavaScript, change the resource URL query version and refresh
the dashboard to avoid stale browser caches. No HA restart is needed for this
frontend-only update. An optional card `title` overrides “Eternity lights”.

Browser regression contracts are in `tests/card-browser.js`: load the card and
that script in a local synthetic HTML page, then call
`await runEternityCardTests()`. The function uses mock HA states/services only
and must not be wired to a live HA service connection. Direct verification:
28 browser assertions and the existing 56 Python tests passed. Layout was
checked at 320px/390px phone and 1280px desktop viewport sizes; the authenticated
HA dashboard rendered the updated resource at 390px with no document overflow.
These checks do not requalify physical lighting output.

#### Text-encoding compatibility

Typography in the card source uses ASCII-safe JavaScript Unicode escapes, so
clients that decode a classic script as Windows-1252 cannot corrupt separators,
apostrophes or range dashes. A source-byte regression test prevents reintroducing
raw non-ASCII bytes. The synthetic browser suite also checks the rendered
punctuation: **31 assertions passed under a deliberately Windows-1252 page and
script response**, alongside **57 Python tests**. Use a new resource version
when deploying this correction so clients fetch the corrected script.

### Capture persistence safety

Named program capture, like HA template saving, refuses an existing name;
use a new name rather than overwriting a preserved baseline. Capture is serialized
with companion writes. A complete reported power/program/mask is required, and
in-memory captures change only after storage succeeds. This prevents a failed
save from advertising an unpersisted program. It does not make cached reported
state a fresh hardware acknowledgement or prevent changes from an external app.

Direct regression coverage is now **61 offline tests**, including duplicate
capture refusal, same-name concurrency, incomplete state and storage failure.

The capture-safety change was deployed and verified after one normal Core
restart. A duplicate preserved-program capture was explicitly refused by the
running integration. Program and template store bytes and reported
power/program/mask remained unchanged. No physical light commands were issued
for this check. This is direct verification, not independent review.

### Evening physical observation follow-up

After-dark observation made part of the eave run and its reflected light usable
without changing camera settings. Separate 2200K and 6000K preset trials showed
a visibly warmer versus cooler appearance on the visible illuminated surfaces.
This supports distinct physical white output, not calibrated Kelvin accuracy,
channel semantics or the visual accuracy of every intermediate preset.

A known two-colour Vibe program was then observed in four spaced snapshots at
each raw speed endpoint. Only the speed field changed between the two sets;
program, mask and power were checked throughout. Visible green/blue regions
changed position within each set, supporting actual animated two-colour output.
Sparse snapshots do **not** establish relative speed, cycle duration, direction,
or physical motion qualification of all 21 effects.

Each white trial and the motion trial captured a new named baseline and restored
its exact reported program/mask/power with three delayed checks. The restored
white output was also viewed. The preserved Christmas capture was not replaced.
No camera configuration, controller reset or HA restart was needed. Household
images and raw state captures remain private. All 61 offline tests still pass;
verification was direct, not independent review. Vendor-app-native template
creation remains unresolved; the existing Christmas template is explicitly
HA-only.

### Solid one- versus two-colour physical check

A later controlled check used the already app-observed palette format with
Solid selected. A one-record green palette visibly produced green eave output;
adding a second blue record produced distinct green and blue lamps along the
visible eave section. Effect, raw speed, brightness, lamp mask and power were
held constant between the palette targets. This is physical palette evidence,
not merely an accepted-command echo. It does not establish complete lamp order,
photometric accuracy or animation speed. Other illumination changed during the
observation, so reflected-light brightness comparisons are not qualified.

Each trial saved its own fresh baseline and restored the exact reported
program, mask and power over three delayed reads. A final separate check matched
the restored baseline and confirmed both protected Christmas records unchanged.
No camera setting or HA restart was needed. All 61 offline tests pass; direct
verification only. Vendor-app-native template storage remains unresolved.

### Repeated raw-speed endpoint observation

Two controlled Vibe comparisons retained the same green/blue palette, brightness,
mask and power while changing only raw speed from 10 to 1000. Each endpoint was
observed in 24 distinct camera images, about 1.1 seconds apart, spanning roughly
26–28 seconds. Directly inspected frames and a fixed-strip normalized-RGB
comparison showed substantially larger adjacent colour changes at 1000 in both
runs. This supports a real change in sampled temporal output, beyond a reported
speed echo; it is not a measured cycle frequency, linear speed ratio, percentage
calibration or qualification of the other effects. Snapshot aliasing, automatic
camera exposure and changing external illumination remain observation limits.

Each comparison captured a separate fresh baseline and restored its exact
program/mask/power over three delayed reads. A separate final check confirmed
that baseline and both protected Christmas records were unchanged; restored
multicolour output was viewed. No camera configuration or HA restart was needed.
All 61 offline tests still pass. Verification was direct/main-only. Vendor-app
native named-template storage remains unqualified; Pocket work stays queued
under the integration-first requirement.
