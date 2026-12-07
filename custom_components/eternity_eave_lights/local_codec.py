"""Strict codec for the Eternity DP106 envelope; unknown tails stay lossless."""
import re

# App-labelled selectors captured on the Eternity controller, not list indices.
EFFECTS = {'Blocking': 12,
 'Chain': 11,
 'Chase': 5,
 'Collide': 16,
 'Drift': 19,
 'Fade Melt': 22,
 'Fade Shift': 7,
 'Flame': 9,
 'Lightning': 8,
 'Morph': 18,
 'Pulse': 3,
 'Shimmer': 21,
 'Shuffle': 13,
 'Solid': 0,
 'Stacking': 10,
 'Strobe': 2,
 'Thunderstorm': 20,
 'Twinkle': 1,
 'Wave': 6,
 'Wave Chase': 4,
 'Vibe': 17}

# Exact app-paired records, not a proven RGBW model or Kelvin interpolation.
WHITE_PRESETS = {
    2200: 'ff000000',
    2700: '94004a20',
    3000: '6b20652b',
    4000: '42147036',
    5000: '311e7d44',
    6000: '21308048',
}


def decode(raw):
    if not isinstance(raw, str) or not re.fullmatch(r'[0-9a-fA-F]{12}(?:[0-9a-fA-F#]{1,243})?', raw):
        raise ValueError('Invalid Eternity mode envelope')
    brightness = int(raw[8:12], 16)
    if brightness > 1000:
        raise ValueError('Brightness exceeds 1000')
    result = {'raw': raw, 'mode': raw[:2].lower(), 'variant': raw[2:4].lower(),
              'speed': int(raw[4:8], 16), 'brightness': brightness, 'rgb': None}
    result['effect'] = next((name for name, code in EFFECTS.items()
                             if result['mode'] in ('32', 'ff')
                             and int(result['variant'], 16) == code), None)
    result['palette'] = None
    tail = raw[12:]
    if result['mode'] == 'ff' and re.fullmatch(r'[0-5](?:#00[0-9a-fA-F]{6}){1,6}', tail):
        records = tail[1:].split('#')[1:]
        if len(records) == int(tail[0]) + 1:
            result['palette'] = [tuple(int(record[i:i+2], 16) for i in (2, 4, 6))
                                 for record in records]
            if len(records) == 1:
                result['rgb'] = result['palette'][0]
    result['white_kelvin'] = None
    if result['mode'] == 'ff':
        result['white_kelvin'] = next(
            (kelvin for kelvin, record in WHITE_PRESETS.items()
             if tail.lower() == '0#' + record), None)
    return result

def brightness(raw, value):
    decode(raw)
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1000:
        raise ValueError('Brightness must be an integer from 0 to 1000')
    return raw[:8] + f'{value:04x}' + raw[12:]

def solid(rgb, value):
    if len(rgb) != 3 or any(isinstance(c,bool) or not isinstance(c,int) or not 0<=c<=255 for c in rgb):
        raise ValueError('RGB requires three integer bytes')
    return brightness('ff00000003e80#00' + ''.join(f'{c:02x}' for c in rgb), value)

def mask(raw, index, enabled):
    if not isinstance(raw,str) or not re.fullmatch('[01]{1,255}',raw):
        raise ValueError('No valid reported lamp mask')
    if not 1 <= index <= len(raw):
        raise ValueError('Lamp index exceeds reported mask')
    return raw[:index-1] + ('1' if enabled else '0') + raw[index:]


def _editable(raw):
    state = decode(raw)
    if state['effect'] is None:
        raise ValueError('No captured effect selector for this program')
    return state


def effect(raw, name):
    """Change only the app-observed selector, retaining palette and speed."""
    _editable(raw)
    if name not in EFFECTS:
        raise ValueError('Unknown Eternity effect')
    return raw[:2] + f'{EFFECTS[name]:02x}' + raw[4:]


def speed(raw, value):
    """Raw device range; exact vendor-app intermediate percentages are unknown."""
    _editable(raw)
    if isinstance(value, bool) or not isinstance(value, int) or not 10 <= value <= 1000:
        raise ValueError('Effect speed must be an integer from 10 to 1000')
    return raw[:4] + f'{value:04x}' + raw[8:]


def white_preset(raw, kelvin):
    """Replace palette with an observed app white, retaining effect/speed/level.

    This does not imply arbitrary Kelvin support or select the Solid effect.
    """
    _editable(raw)
    if isinstance(kelvin, bool) or not isinstance(kelvin, int) or kelvin not in WHITE_PRESETS:
        raise ValueError('White preset has no paired app capture')
    return 'ff' + raw[2:12] + '0#' + WHITE_PRESETS[kelvin]


def palette(raw, colours):
    """Ordered explicit RGB palette. App captures cover counts 1, 2, 3 and 6."""
    _editable(raw)
    if not isinstance(colours, (list, tuple)) or not 1 <= len(colours) <= 6:
        raise ValueError('Palette requires 1 to 6 RGB colours')
    records = []
    for rgb in colours:
        if not isinstance(rgb, (list, tuple)) or len(rgb) != 3 or any(
            isinstance(c, bool) or not isinstance(c, int) or not 0 <= c <= 255 for c in rgb
        ):
            raise ValueError('Each palette colour requires three integer bytes')
        records.append('#00' + ''.join(f'{c:02x}' for c in rgb))
    return 'ff' + raw[2:12] + str(len(colours) - 1) + ''.join(records)
