"""Evens out the eye close-ups in "red bust 60 b" (matt, 2026-12-03: "it's too overexposed, them bottom ones").

Renders each close-up at the middle of its cut with its Exposure at 0 and measures the lit skin: a good close-up
(Daniel straight on) is deep red, green around 30 of 255; an overexposed one washes to orange, green 55-60. Each
layer's Exposure is set so its lit skin lands back at green 30; overexposed ones come down, none go up.

    python tools/red_bust_60b_level.py
"""
import json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import red_bust_60b as B

COMP = "red bust 60 b"
TARGET = 30.0
OUT = os.path.join(tempfile.gettempdir(), "kin_rb60b_level")


def brightness(path):
    a = np.asarray(Image.open(path).convert("RGB"), float)
    lit = a[a[:, :, 0] > 150]
    return float(np.median(lit[:, 1])) if len(lit) else 0.0


def main():
    T = B.T
    os.makedirs(OUT, exist_ok=True)
    info = json.loads(T.cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
    st = [{"id": "comp.open", "params": {"comp": COMP}}]
    for l in info["layers"]:
        if not any(f"_{k}_" in l["name"] for k in ("eyes", "mouth", "half")):
            continue
        T.cli("exec", "prop.set", json.dumps({"comp": COMP, "layer": l["name"], "path": "effects/#2/master/exposure", "value": 0}))
        t = round((l["in"] + l["out"]) / 2, 3)
        p = os.path.join(OUT, f"{l['name']}.png").replace("\\", "/")
        subprocess.run([B.T.E, "render-frame", "--comp", COMP, "--time", str(t), "--max-side", "240", "--out", p,
                        "--bridge", "9877"], capture_output=True)
        v = brightness(p)
        ev = round(max(-2.0, 2.2 * np.log2(TARGET / v)), 2) if v > TARGET + 3 else 0.0
        st.append({"id": "prop.set", "params": {"layer": l["name"], "path": "effects/#2/master/exposure", "value": ev}})
        print(f"{l['name']}: lit skin green {v:.0f} -> exposure {ev}", flush=True)
    st.append({"id": "file.save", "params": {}})
    T.run(st, "rb60blevel")


if __name__ == "__main__":
    main()
