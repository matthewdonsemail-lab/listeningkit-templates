"""Depth map per red bust "before" shot (matt, 2026-12-02), for the 2.5D relight in EffectCraft: Displacement Map turns
the head a few degrees, Plastic Shading lights it from the depth. No 3D model, nothing paid.

    python tools/red_bust_depth.py [name ...]      (no names = every v2/<name>_before.png)

Depth Anything V2 Small (depth-anything/Depth-Anything-V2-Small-hf, about 100 MB, downloaded once into the Hugging
Face cache, runs on the CPU). Writes media/redBust/v2/depth/<name>_depth.png: 16-bit grey, white = near, black = far,
the background (from the rembg cutout's alpha when there is one) set to black.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from transformers import pipeline

HERE = Path(__file__).resolve().parent.parent
V2 = HERE / "media" / "redBust" / "v2"
OUT = V2 / "depth"
MODEL = "depth-anything/Depth-Anything-V2-Small-hf"


def one(pipe, name):
    src = V2 / f"{name}_before.png"
    im = Image.open(src).convert("RGB")
    d = pipe(im)["predicted_depth"]
    d = np.asarray(d.squeeze().float().cpu().numpy() if hasattr(d, "cpu") else d, dtype=np.float32)
    d = np.asarray(Image.fromarray(d).resize(im.size, Image.BICUBIC), dtype=np.float32)
    cut = V2 / "cutout" / f"{name}.png"
    fg = None
    if cut.exists():
        a = Image.open(cut)
        if a.mode == "RGBA" and a.size == im.size:
            fg = np.asarray(a.split()[-1], dtype=np.float32) / 255.0
    lo, hi = np.percentile(d[fg > 0.5] if fg is not None else d, [1, 99.5])
    n = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1)
    if fg is not None:
        n = n * fg
    Image.fromarray((n * 65535).astype(np.uint16)).save(OUT / f"{name}_depth.png")
    print(f"{name}: saved v2/depth/{name}_depth.png{' (background from cutout)' if fg is not None else ''}", flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or sorted(p.name[:-11] for p in V2.glob("*_before.png"))
    pipe = pipeline("depth-estimation", model=MODEL, device="cpu")
    for n in names:
        one(pipe, n)
