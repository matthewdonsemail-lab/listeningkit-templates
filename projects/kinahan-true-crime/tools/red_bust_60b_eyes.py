"""Re-cuts the close-ups in "red bust 60 b" onto the eye-lit faces (tools/red_bust_eyelight.py), tighter on the eyes
(matt, 2026-12-03: "quick shots that are closer to their eyes", "change the light so their eyes are more visible").

  eyes   both eyes filling the frame (480%)
  mouth  now one eye, very tight (620%), alternating left and right eye
  half   the eyes off to one side of the frame (400%)

Each one samples its eye-lit face where the light is on the eyes and away from the two glitch hits (0.9 s and 2.5 s
of the face comp), at a different point each cut so the light still moves shot to shot. The Exposure lift from
tools/red_bust_60b_light.py is set back to 0 (the eye light does that job). Needs the eye positions red_bust_60b.py
uses.

    python tools/red_bust_60b_eyes.py
"""
import json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import red_bust_60b as B

COMP = "red bust 60 b"
CLEAR = [(0.0, 0.85), (1.4, 2.45), (3.0, 4.0)]
EYE_SPREAD = 70


def window(dur, rng):
    fits = [(a, b) for a, b in CLEAR if b - a >= dur]
    if not fits:
        return 1.4
    a, b = rng.choice(fits)
    return a + rng.random() * (b - a - dur)


def main():
    T = B.T
    info = json.loads(T.cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
    rng = random.Random(11)
    st = [{"id": "comp.open", "params": {"comp": COMP}}]
    n = side = 0
    for l in info["layers"]:
        kind = next((k for k in ("eyes", "mouth", "half") if f"_{k}_" in l["name"]), None)
        if not kind:
            continue
        name, a0, a1 = l["name"], l["in"], l["out"]
        who = name.split(f"_{kind}_", 1)[1]
        ex, ey = B.eye(who)
        if kind == "eyes":
            scale, anchor = 480, (ex, ey + 10)
        elif kind == "mouth":
            side = -side or 1
            scale, anchor = 620, (ex + side * EYE_SPREAD, ey)
        else:
            scale, anchor = 400, (ex, ey + 20)
        start = round(a0 - window(a1 - a0, rng), 4)
        st += [{"id": "layer.replaceSource", "params": {"comp": COMP, "layer": l["id"], "item": f"{who} eyerelit"}},
               {"id": "layer.timing", "params": {"layers": [name], "start": start}},
               {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
               {"id": "layer.timing", "params": {"layers": [name], "out": round(a1, 4)}},
               {"id": "prop.set", "params": {"layer": name, "path": "transform/anchor", "value": [round(anchor[0], 1), round(anchor[1], 1)]}},
               {"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": T.push(scale, 0.08)}},
               {"id": "prop.set", "params": {"layer": name, "path": "effects/#2/master/exposure", "value": 0}}]
        n += 1
    st.append({"id": "file.save", "params": {}})
    T.run(st, "rb60beyes")
    print(f"{n} close-ups re-cut onto the eye-lit faces, tighter on the eyes")


if __name__ == "__main__":
    main()
