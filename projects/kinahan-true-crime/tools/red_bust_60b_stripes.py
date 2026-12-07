"""Fine LCD stripes on the eye close-ups in "red bust 60 b" (matt, 2026-12-03: "yes, fine stripes").

Inside each "<who> eyerelit" the OLED grid ("lcd", Multiply, 112%) rides on the face, so a 340-520% close-up blew
the stripes up into thick bars. This switches that grid off in the 24 eye-lit faces and lays the same grid over each
close-up in the main comp instead, at screen size (112%, Multiply, same in and out), so the stripes stay as fine as
on the full busts.

    python tools/red_bust_60b_stripes.py
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import red_bust_60b as B

COMP = "red bust 60 b"
GRID = "oled_mask_global_1920x1080.png"
BATCH = 8


def main():
    T = B.T
    st = []
    for w in ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]:
        for s in ("", "_l", "_r"):
            st += [{"id": "comp.open", "params": {"comp": f"{w}{s} eyerelit"}},
                   {"id": "layer.setSwitch", "params": {"layers": ["lcd"], "switch": "video", "value": False}}]
    info = json.loads(T.cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
    st.append({"id": "file.save", "params": {}})
    T.run(st, "rb60bstripes_faces")
    done = {l["name"] for l in info["layers"] if l["name"].endswith("_grid")}
    shots = sorted((l for l in info["layers"] if any(f"_{k}_" in l["name"] for k in ("eyes", "mouth", "half"))
                    and f"{l['name'].split('_')[0]}_grid" not in done), key=lambda l: -l["index"])
    for i in range(0, len(shots), BATCH):
        st = [{"id": "comp.open", "params": {"comp": COMP}}]
        for l in shots[i:i + BATCH]:
            g = f"{l['name'].split('_')[0]}_grid"
            st += [{"id": "layer.addItem", "params": {"item": GRID, "index": l["index"], "time": 0,
                                                      "in": round(l["in"], 4), "out": round(l["out"], 4)}},
                   {"id": "layer.rename", "params": {"layer": GRID, "name": g}},
                   {"id": "prop.set", "params": {"layer": g, "path": "transform/scale", "value": [112, 112]}},
                   {"id": "layer.setBlendMode", "params": {"layers": [g], "mode": "Multiply"}}]
        st.append({"id": "file.save", "params": {}})
        T.run(st, f"rb60bstripes_{i}")
        print(f"grids {i + 1}-{min(i + BATCH, len(shots))} of {len(shots)}", flush=True)
    print(f"grid off in 24 eye-lit faces; screen-size grid over {len(shots)} close-ups")


if __name__ == "__main__":
    main()
