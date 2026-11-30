"""MTK Global logo for P07 (matt, 2026-11-30): clippings/mtk/mtk_global_src.jpg (gold on white, 443x280, the
largest clean copy that would download; the ringnews24 PNG is behind a Cloudflare check) -> media/mtk_global.png, RGBA.

White is taken out as colour-to-alpha (the white un-mixed from every pixel, as GIMP's Color to Alpha), so the pale gold
edges keep their colour instead of being keyed away, then the logo is upscaled x3 (Lanczos).

    py -3.12 projects/kinahan-true-crime/tools/mtk_logo.py
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = Image.open(os.path.join(HERE, "clippings", "mtk", "mtk_global_src.jpg")).convert("RGB")
src = src.resize((src.width * 3, src.height * 3), Image.LANCZOS)
c = np.asarray(src).astype(np.float32) / 255.0
bg = np.median(np.concatenate([c[:8].reshape(-1, 3), c[-8:].reshape(-1, 3)]), axis=0)   # the off-white paper
d = np.clip((bg - c) / np.maximum(bg, 1e-3), 0, 1)       # how far each channel is pulled down from the paper
a = d.max(axis=2, keepdims=True)
a = np.clip((a - 0.06) / 0.30, 0, 1)                      # matt: solid, not see-through: anything clearly logo is opaque (the pale gold only pulls ~0.3-0.6 off the paper), JPEG noise in the paper dropped
rgb = np.where(a > 1e-3, (c - bg * (1 - a)) / np.maximum(a, 1e-3), 0)
out = np.concatenate([np.clip(rgb, 0, 1), a], axis=2)
os.makedirs(os.path.join(HERE, "media"), exist_ok=True)
Image.fromarray((out * 255).round().astype(np.uint8), "RGBA").save(os.path.join(HERE, "media", "mtk_global.png"))
print("media/mtk_global.png", out.shape[1], "x", out.shape[0])
