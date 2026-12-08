"""Geometry image per red bust (matt, 2026-12-02), for the Relight Pass plug-in in EffectCraft
(effectcraft/examples/plugins/relight-pass): the same idea as RapidOne's Relight (MoGe-2 surface normals and
distances from one photo, lit by placed lights with real shadows), our own implementation.

    python tools/red_bust_geometry.py [name ...]      (no names = every v2/<name>_before.png)

MoGe-2 ViT-S with normals (Microsoft, MIT; ONNX export Ruicheng/moge-2-vits-normal-onnx, 134 MB) at
C:/Users/0/.cache/moge2/moge-2-vits-normal.onnx, run on the CPU. Writes media/redBust/v2/geometry/<name>_geo.png,
16-bit RGBA at half the before shot's size:
  R, G  the surface normal's x (right) and y (down), 0.5 = facing the camera
  B     nearness inside the bust, 1 = nearest, 0 = farthest
  A     the rembg cutout (v2/cutout/<name>.png)
and <name>_normals.png, a plain picture of the normals to check by eye.
"""
import sys
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
V2 = HERE / "media" / "redBust" / "v2"
OUT = V2 / "geometry"
MODEL = Path("C:/Users/0/.cache/moge2/moge-2-vits-normal.onnx")
TOKENS = 2500
SMOOTH = 2.5


def smooth(x, a, sigma):
    w = cv2.GaussianBlur(a, (0, 0), sigma)[..., None]
    out = np.stack([cv2.GaussianBlur(x[..., c] * a, (0, 0), sigma) for c in range(x.shape[-1])], -1)
    return out / np.maximum(w, 1e-4)


def one(sess, name):
    src = Image.open(V2 / f"{name}_before.png").convert("RGB")
    w, h = src.size[0] // 2, src.size[1] // 2
    im = np.asarray(src.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0
    points, normal, mask, _ = sess.run(None, {"image": im.transpose(2, 0, 1)[None], "num_tokens": np.array(TOKENS, dtype=np.int64)})
    n = normal[0]
    if n.shape[:2] != (h, w):
        n = np.stack([np.asarray(Image.fromarray(n[..., c]).resize((w, h), Image.BILINEAR)) for c in range(3)], -1)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    z = points[0][..., 2]
    if z.shape != (h, w):
        z = np.asarray(Image.fromarray(z).resize((w, h), Image.BILINEAR))
    cut = Image.open(V2 / "cutout" / f"{name}.png").convert("RGBA").resize((w, h), Image.LANCZOS)
    a = np.asarray(cut, dtype=np.float32)[..., 3] / 255.0
    inside = a > 0.5
    lo, hi = np.percentile(z[inside], [0.5, 99.5])
    near = np.clip((hi - z) / max(hi - lo, 1e-6), 0, 1)
    n = smooth(n, a, SMOOTH)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    near = smooth(near[..., None], a, SMOOTH)[..., 0]
    geo =np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, near, a], -1)
    cv2.imwrite(str(OUT / f"{name}_geo.png"), (np.clip(geo[..., [2, 1, 0, 3]], 0, 1) * 65535).astype(np.uint16))
    view = np.stack([n[..., 0] * 0.5 + 0.5, -n[..., 1] * 0.5 + 0.5, -n[..., 2] * 0.5 + 0.5], -1) * a[..., None]
    Image.fromarray((np.clip(view, 0, 1) * 255).astype(np.uint8)).save(OUT / f"{name}_normals.png")
    print(f"{name}: saved v2/geometry/{name}_geo.png ({w}x{h}), depth {hi - lo:.3f} m across the bust", flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or sorted(p.name[:-11] for p in V2.glob("*_before.png"))
    sess = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    for n in names:
        one(sess, n)
