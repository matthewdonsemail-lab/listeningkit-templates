"""Make kinahan-true-crime-16x9.ecproj: the same film at 1920x1080, from kinahan-true-crime.ecproj (left untouched).
Run from the project folder: python tools/to_16x9.py. Re-run after changing the 9x16 project.

- Every 1080x1920 comp becomes 1920x1080.
- 3D cameras put their point of interest at the frame centre whatever the comp size, so 3D layers and cameras stay
  where they are: the view gets wider and shorter, the camera zoom (and so the size of things) is unchanged.
- 2D unparented layers move by the change of the frame centre (+420, -420), so they stay centred.
- A layer whose source comp went 1080x1920 -> 1920x1080 gets its anchor moved the same way (source centre).
- Full-frame 1080x1920 solids and footage (paper, bg, halation, FilmMatch, 16mm burns and transitions) are scaled
  up 1920/1080 so they still cover the frame (cropped top and bottom).
- The OLED subpixel mask is remade at 1920x1080 with the same 6 px pitch, so it is not stretched.
"""
import json

import numpy as np
from PIL import Image

SRC, DST = 'kinahan-true-crime.ecproj', 'kinahan-true-crime-16x9.ecproj'
OW, OH, NW, NH = 1080, 1920, 1920, 1080
DX, DY = (NW - OW) / 2, (NH - OH) / 2
COVER = NW / OW
OLED9, OLED16 = 'oled_mask_global_1080x1920.png', 'oled_mask_global_1920x1080.png'

# the OLED mask at 16:9, same pattern as tools/make_oled_mask_global.py
P = 6
x, y = np.arange(NW) % P, np.arange(NH) % P
m = np.full((NH, NW, 3), 90, np.uint8)
for c in range(3):
    m[:, (x // 2) == c, c] = 255
m[y == P - 1, :, :] = 150
Image.fromarray(m).save('media/' + OLED16)

d = json.load(open(SRC, encoding='utf-8'))
items = d['items']
tall = {k for k, v in items.items() if v['kind']['type'] == 'Comp' and (v['kind']['width'], v['kind']['height']) == (OW, OH)}

# sources that become 16:9 (their centre moves): the tall comps and the OLED mask
resized = set(tall)
for k, v in items.items():
    if v['name'] == OLED9:
        v['name'] = OLED16
        v['kind']['path'] = v['kind']['path'].replace(OLED9, OLED16)
        v['kind']['width'], v['kind']['height'] = NW, NH
        resized.add(k)


def shift(v, dx, dy):
    if v['t'] in ('Vec2', 'Vec3'):
        v['v'][0] += dx
        v['v'][1] += dy


def scale(v, f):
    if v['t'] in ('Vec2', 'Vec3'):
        v['v'][0] *= f
        v['v'][1] *= f


def each_value(p):
    yield p['value']
    for k in p.get('keys', []):
        yield k['value']


counts = {'comps': 0, 'moved': 0, 'anchors': 0, 'covered': 0}
for k in tall:
    c = items[k]
    c['kind']['width'], c['kind']['height'] = NW, NH
    counts['comps'] += 1
    for layer in c['kind']['layers']:
        src = layer.get('source') or {}
        sid = str(src.get('item')) if src.get('item') is not None else None
        tr = next((g for g in layer['props']['children'] if g.get('match') == 'transform'), None)
        if tr is None or src.get('type') in ('Camera', 'Light'):
            continue
        props = {p['match']: p for p in tr['children'] if p['node'] == 'Prop'}
        flat = not layer['switches'].get('three_d')
        if flat and layer.get('parent') is None:
            if 'positionX' in props:
                for name, dd in (('positionX', DX), ('positionY', DY)):
                    for v in each_value(props[name]):
                        v['v'] += dd
            else:
                for v in each_value(props['position']):
                    shift(v, DX, DY)
            counts['moved'] += 1
        if sid in resized:
            for v in each_value(props['anchor']):
                shift(v, DX, DY)
            counts['anchors'] += 1
        elif sid is not None and items[sid]['kind'].get('width') == OW and items[sid]['kind'].get('height') == OH:
            for v in each_value(props['scale']):
                scale(v, COVER)
            counts['covered'] += 1

items['1']['name'] = 'Kinahan 16x9'
json.dump(d, open(DST, 'w', encoding='utf-8'), indent=2)
print(DST, counts)
