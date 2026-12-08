"""Red rim light from each bust's depth and normals (matt, 2026-12-03: "there is no definition in the darkness" ...
"we have a depth map, we can make it so that we have other ways to relight it").

For every face (straight and the turned _l/_r) this relights the photo from its own geometry instead of a second lamp:
the normals give a fresnel term (bright where the surface turns away from the camera: jaw, cheekbones, ears, the
skull line) and the depth gradient adds the creases where depth steps (nose ridge, brow, hair edge). The two are
combined, kept thin, and written as a red light map with alpha at the cutout's size, media/redBust/v2/rim/<x>_rim.png.
It is also split by side into <x>_rim_left/_centre/_right.png (the normals' x plus the position across the head), so
red_bust_rim_sweep.py can move the light across the face over each shot.
red_bust_rim_layers.py puts it in the lit comps.

    py tools/red_bust_depth_rim.py [who ...]
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

V2 = os.path.join(os.path.dirname(__file__), "..", "media", "redBust", "v2")
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]
RED = np.array([1.0, 0.08, 0.06])


def rim(x, power=2.5, gain=2.2):
    cut = Image.open(os.path.join(V2, "cutout", f"{x}.png")).convert("RGBA")
    w, h = cut.size
    alpha = np.asarray(cut, dtype=np.float32)[..., 3] / 255
    nrm = Image.open(os.path.join(V2, "geometry", f"{x}_normals.png")).convert("RGB").resize((w, h), Image.BICUBIC)
    n = np.asarray(nrm, dtype=np.float32) / 255 * 2 - 1
    nz = np.clip(n[..., 2], 0, 1)
    fres = (1 - nz) ** power
    d = np.asarray(Image.open(os.path.join(V2, "depth", f"{x}_depth.png")), dtype=np.float32)
    if d.shape != (h, w):
        d = np.asarray(Image.fromarray(d).resize((w, h), Image.BICUBIC))
    d = ndimage.gaussian_filter(d / max(d.max(), 1), 2)
    g = np.hypot(ndimage.sobel(d, 0), ndimage.sobel(d, 1))
    g = np.clip(g / (np.percentile(g[alpha > 0.5], 99) + 1e-6), 0, 1) ** 1.5
    inner = ndimage.gaussian_filter((alpha > 0.5).astype(np.float32), 6)
    edge = np.clip((1 - inner) * 2.5, 0, 1) * alpha
    light = np.clip(gain * (0.6 * fres + 0.5 * g) + 0.8 * edge, 0, 1) * alpha
    light = ndimage.gaussian_filter(light, 1.2)
    rgba = np.dstack([RED * 255 * np.ones((h, w, 3)), light * 255]).astype(np.uint8)
    out = os.path.join(V2, "rim")
    os.makedirs(out, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(os.path.join(out, f"{x}_rim.png"))
    cols = np.arange(w, dtype=np.float32)[None, :]
    mass = alpha.sum(1, keepdims=True) + 1e-6
    cx = (alpha * cols).sum(1, keepdims=True) / mass
    half = np.maximum(mass / 2, 40)
    side = np.clip(0.5 * n[..., 0] / (np.abs(n[..., 0]).max() + 1e-6) + 0.5 * (cols - cx) / half, -1, 1)
    side = ndimage.gaussian_filter(side, 8)
    for tag, wgt in (("left", np.clip(-side * 1.6, 0, 1)), ("centre", np.clip(1 - np.abs(side) * 1.6, 0, 1)),
                     ("right", np.clip(side * 1.6, 0, 1))):
        part = np.clip(light * (0.15 + 0.85 * wgt) * 1.25, 0, 1)
        rgba = np.dstack([RED * 255 * np.ones((h, w, 3)), part * 255]).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, f"{x}_rim_{tag}.png"))
    return float(light[alpha > 0.5].mean())


def main():
    who = sys.argv[1:] or WHO
    for w in who:
        for s in ("", "_l", "_r"):
            x = w + s
            if not os.path.exists(os.path.join(V2, "geometry", f"{x}_normals.png")):
                print(f"{x}: no normals, skipped")
                continue
            print(f"{x}_rim.png mean {rim(x):.3f}", flush=True)


main()
