"""Render the middle frame of every shotcam_* cut in "red bust 60 b" with the rule-of-thirds grid drawn over it, as a
contact sheet, so the eyeline can be checked on every shot (matt, 2026-12-03).

    py -I tools/red_bust_eyeline_sheet.py <out.jpg> [s01,s02,...]
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
COMP = "red bust 60 b"


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


out = sys.argv[1]
only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
info = json.loads(cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
cams = sorted((l for l in info["layers"] if l["name"].startswith("shotcam_")), key=lambda l: l["in"])
if only:
    cams = [c for c in cams if c["name"].split("_")[1] in only]
tmp = tempfile.mkdtemp()
tiles = []
for c in cams:
    t = (c["in"] + c["out"]) / 2
    f = os.path.join(tmp, c["name"] + ".png")
    cli("exec", "edit.purge", '{"what":"all"}')
    cli("render-frame", "--comp", COMP, "--time", f"{t:.4f}", "--max-side", "640", "--out", f)
    im = Image.open(f).convert("RGB")
    w, h = im.size
    d = ImageDraw.Draw(im)
    for k in (1, 2):
        d.line([(w * k / 3, 0), (w * k / 3, h)], fill=(0, 255, 120), width=1)
        d.line([(0, h * k / 3), (w, h * k / 3)], fill=(0, 255, 120), width=1)
    d.rectangle([0, h - 16, w, h], fill=(0, 0, 0))
    d.text((4, h - 14), f"{c['name'][8:]}  {t:.2f}s", fill=(255, 255, 0))
    tiles.append(im)
cols = 4
w, h = tiles[0].size
sheet = Image.new("RGB", (cols * w, ((len(tiles) + cols - 1) // cols) * h))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(out, quality=88)
print(len(tiles), "cuts ->", out)
