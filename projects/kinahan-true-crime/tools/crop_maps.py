"""Crops each Google Maps screenshot (clippings/maps/<key>.png, 2800x1800 at 2x) to a 1200x506 card map centred on the
red pin (largest blob of Maps-pin red right of the side panel), or the map area's centre when there's no single pin.
Writes media/map_<key>.png."""
import sys
import numpy as np
from PIL import Image
CENTRE = {'lancet', 'hongkong', 'dubai'}   # no single pin: centre of the map area
W, H = 1200, 506   # 900x380 card map at 1.33x
# fixed centres where pin detection can't work: several pins, no pin, or red hospital icons pulling the median
FIXED = {'hyatt': (1400, 860), 'dubai': (1550, 700)}
for key in ['hyatt', 'aurea', 'tehuelche', 'trickyricky', 'dubai', 'lancet', 'hongkong']:
    im = np.asarray(Image.open(f'clippings/maps/{key}.png').convert('RGB')).astype(int)
    x0 = 1045  # right of the side panel and its "<" collapse tab
    if key in FIXED:
        cx, cy = FIXED[key]
    elif key in CENTRE:
        cx, cy = (x0 + im.shape[1]) // 2, im.shape[0] // 2
    else:
        r, g, b = im[..., 0], im[..., 1], im[..., 2]
        m = (abs(r - 234) < 30) & (abs(g - 67) < 35) & (abs(b - 53) < 35)
        m[:, :x0] = False
        ys, xs = np.nonzero(m)
        cx, cy = int(np.median(xs)), int(np.median(ys))
    l = max(x0, min(im.shape[1] - W, cx - W // 2)); t = max(0, min(im.shape[0] - H, cy - H // 2 + 40))
    Image.fromarray(im[t:t + H, l:l + W].astype(np.uint8)).save(f'media/map_{key}.png')
    print(key, cx, cy, l, t)
