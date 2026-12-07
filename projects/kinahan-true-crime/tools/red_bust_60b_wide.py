"""Establishing bust shots in "red bust 60 b" (matt, 2026-12-03: "the hits are too close up and don't have
establishing shots of the busts").

Each man's first shot, and every half-face shot, becomes the full eye-lit bust (100%, centred, slow push in), so the
cut opens wide on the bust before it goes in on the face. The remaining close-ups are pulled back: both eyes 260%,
one eye 330%.

    python tools/red_bust_60b_wide.py
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import red_bust_60b as B

COMP = "red bust 60 b"
SCALE = {"eyes": 260, "mouth": 330}


def main():
    T = B.T
    info = json.loads(T.cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
    shots = sorted((l for l in info["layers"] if any(f"_{k}_" in l["name"] for k in ("eyes", "mouth", "half"))),
                   key=lambda l: l["in"])
    seen = set()
    st = [{"id": "comp.open", "params": {"comp": COMP}}]
    wide = 0
    for l in shots:
        name = l["name"]
        kind = next(k for k in ("eyes", "mouth", "half") if f"_{k}_" in name)
        who = name.split(f"_{kind}_", 1)[1]
        base = who[:-2] if who.endswith(("_l", "_r")) else who
        if kind == "half" or base not in seen:
            st += [{"id": "prop.set", "params": {"layer": name, "path": "transform/anchor", "value": [W2, H2]}},
                   {"id": "prop.set", "params": {"layer": name, "path": "transform/position", "value": [W2, H2]}},
                   {"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": T.push(100, 0.06)}}]
            wide += 1
        else:
            st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": T.push(SCALE[kind], 0.08)}})
        seen.add(base)
    st.append({"id": "file.save", "params": {}})
    T.run(st, "rb60bwide")
    print(f"{wide} establishing busts, {len(shots) - wide} close-ups pulled back")


W2, H2 = B.W / 2, B.H / 2

if __name__ == "__main__":
    main()
