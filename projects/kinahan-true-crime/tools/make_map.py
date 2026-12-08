"""The Kinahan map (matt): Ireland to Dubai from Natural Earth's 1:50m country borders (public domain,
media/map/ne_50m_admin_0_countries.geojson, see media/map/SOURCE.txt), in Web Mercator.
Writes media/map/map_outlines.png (every country's border, white, on transparent) and media/map/hatch_<key>.png
(a red cross-hatch inside that country, with a red border), all the same size and registration, so they stack.
Run from the project folder: py tools/make_map.py
"""
import json
import math

import numpy as np
from PIL import Image, ImageDraw

SRC = 'media/map/ne_50m_admin_0_countries.geojson'
LON0, LON1, LAT0, LAT1 = -32.0, 72.0, 8.0, 70.0      # Ireland (west) to Dubai (east), with margin for the canted camera
W = 8000                                             # px wide; high so the camera can push in
LINE = 4                                             # white border width, px
HATCH_STEP, HATCH_W, RED = 22, 4, (230, 30, 36, 255)
TARGETS = {'ireland': 'IRL', 'uk': 'GBR', 'netherlands': 'NLD', 'belgium': 'BEL', 'italy': 'ITA', 'uae': 'ARE'}


def merc(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


Y0, Y1 = merc(LAT1), merc(LAT0)
H = int(round(W * (Y0 - Y1) / math.radians(LON1 - LON0)))


def px(lon, lat):
    return ((lon - LON0) / (LON1 - LON0) * W, (Y0 - merc(max(-85, min(85, lat)))) / (Y0 - Y1) * H)


def rings(geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        for ring in poly:
            yield [px(lon, lat) for lon, lat in ring]


feats = json.load(open(SRC, encoding='utf-8'))['features']
outline = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(outline)
for f in feats:
    for r in rings(f['geometry']):
        if any(-W < x < 2 * W and -H < y < 2 * H for x, y in r):
            d.line(r + [r[0]], fill=(255, 255, 255, 255), width=LINE, joint='curve')
outline.save('media/map/map_outlines.png')

# one cross-hatch sheet, masked to each country
hatch = Image.new('L', (W, H), 0)
hd = ImageDraw.Draw(hatch)
for k in range(-H, W + H, HATCH_STEP):
    hd.line([(k, 0), (k + H, H)], fill=255, width=HATCH_W)
    hd.line([(k, H), (k + H, 0)], fill=255, width=HATCH_W)
hatch = np.asarray(hatch)
centres = {}
for key, iso in TARGETS.items():
    f = next(f for f in feats if f['properties'].get('ADM0_A3') == iso or f['properties'].get('ISO_A3') == iso)
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    for r in rings(f['geometry']):
        md.polygon(r, fill=255)
    m = np.asarray(mask) > 0
    a = np.where(m, hatch, 0).astype(np.uint8)
    img = np.zeros((H, W, 4), np.uint8)
    img[..., :3] = RED[:3]
    img[..., 3] = a
    out = Image.fromarray(img, 'RGBA')
    od = ImageDraw.Draw(out)
    for r in rings(f['geometry']):
        od.line(r + [r[0]], fill=RED, width=LINE + 2, joint='curve')
    out.save(f'media/map/hatch_{key}.png')
    ys, xs = np.nonzero(m)
    centres[key] = [round(float(xs.mean()), 1), round(float(ys.mean()), 1)]
dubai = px(55.27, 25.20)
json.dump({'size': [W, H], 'centres_px': centres, 'dubai_px': [round(dubai[0], 1), round(dubai[1], 1)], 'px_per_deg_lon': W / (LON1 - LON0)}, open('media/map/map_layout.json', 'w'), indent=1)
print(W, H, centres)
