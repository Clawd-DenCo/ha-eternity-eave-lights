"""Strict codec for the Eternity DP106 envelope; unknown tails stay lossless."""
import re

def decode(raw):
    if not isinstance(raw, str) or not re.fullmatch(r'[0-9a-fA-F]{12}(?:[0-9a-fA-F#]{1,243})?', raw):
        raise ValueError('Invalid Eternity mode envelope')
    brightness = int(raw[8:12], 16)
    if brightness > 1000:
        raise ValueError('Brightness exceeds 1000')
    result = {'raw': raw, 'mode': raw[:2].lower(), 'variant': raw[2:4].lower(),
              'speed': int(raw[4:8], 16), 'brightness': brightness, 'rgb': None}
    if re.fullmatch(r'ff000000[0-9a-fA-F]{4}0#00[0-9a-fA-F]{6}', raw, re.I):
        result['rgb'] = tuple(int(raw[i:i+2],16) for i in (16,18,20))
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
