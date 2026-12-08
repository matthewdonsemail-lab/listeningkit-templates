"""Faint glass dirt for the red bust shots (matt, 2026-12-02): fingerprints, smudges and fine lines, mostly in the upper
and lower parts of the frame, as if on a screen in front of the bust. Screen it over the shot at low opacity.

    python tools/red_bust_smudges.py

Writes media/redBust/overlay/smudges_1920x1080.png (white on black, procedural, seeded so it is the same every run),
and smudges_only_1920x1080.png: the same smudges with no fingerprints or lines (matt: "get rid of the fingerprints and
the lines"), the one the red bust trailer uses.
"""
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "media" / "redBust" / "overlay" / "smudges_1920x1080.png"
W, H = 1920, 1080
rng = np.random.default_rng(7)


def where():
    x = rng.uniform(0.05, 0.95) * W
    y = (rng.uniform(0.02, 0.28) if rng.random() < 0.5 else rng.uniform(0.70, 0.98)) * H
    return x, y


def fingerprint(img):
    cx, cy = where()
    r = rng.uniform(55, 95)
    ang = rng.uniform(0, np.pi)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    u = dx * np.cos(ang) + dy * np.sin(ang)
    v = -dx * np.sin(ang) + dy * np.cos(ang)
    d = np.sqrt((u / 1.0) ** 2 + (v / 1.35) ** 2)
    warp = 4 * np.sin(u / 23 + rng.uniform(0, 6)) + 3 * np.sin(v / 17)
    ridges = 0.5 + 0.5 * np.cos((d + warp) / 2.6 * np.pi)
    mask = np.clip(1 - d / r, 0, 1) ** 0.7
    breakup = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 3)
    img += ridges * mask * (breakup > 0.48) * rng.uniform(0.25, 0.45)


def smudge(img):
    cx, cy = where()
    blob = np.zeros((H, W), np.float32)
    cv2.ellipse(blob, (int(cx), int(cy)), (int(rng.uniform(80, 220)), int(rng.uniform(30, 90))), rng.uniform(0, 180), 0, 360, 1, -1)
    streak = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 6)
    img += cv2.GaussianBlur(blob, (0, 0), 25) * streak * rng.uniform(0.15, 0.3)


def line(img):
    x0, y0 = where()
    a = rng.uniform(-0.6, 0.6) + (0 if rng.random() < 0.7 else np.pi / 2)
    n = rng.uniform(60, 260)
    x1, y1 = x0 + n * np.cos(a), y0 + n * np.sin(a)
    layer = np.zeros((H, W), np.float32)
    cv2.line(layer, (int(x0), int(y0)), (int(x1), int(y1)), 1, 1, cv2.LINE_AA)
    img += layer * rng.uniform(0.2, 0.5)


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img = np.zeros((H, W), np.float32)
    only = np.zeros((H, W), np.float32)
    for _ in range(7):
        fingerprint(img)
    for _ in range(9):
        before = img.copy()
        smudge(img)
        only += img - before
    for _ in range(26):
        line(img)
    for out, im in ((OUT, img), (OUT.with_name("smudges_only_1920x1080.png"), only)):
        cv2.imwrite(str(out), (np.clip(im, 0, 1) * 255).astype(np.uint8))
        print(f"saved {out.relative_to(HERE)}")
