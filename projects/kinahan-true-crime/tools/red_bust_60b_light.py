"""Puts every close-up in "red bust 60 b" onto the part of the light arc where the key light is on the face
(matt, 2026-12-03: "we need to have the light on their face, it can't be that dark on them").

The relit face comps are a silhouette for most of their 4 s; the key light only sweeps across the front of the face
from about 1.35 s to 2.3 s of comp time (the 1.0 s and 2.6 s flashes are the glitch hits, not light). Each close-up
is slid so its whole span samples that window, at a different point of it per cut so the light still moves from
shot to shot, and gets an Exposure lift so the lit side reads.

    python tools/red_bust_60b_light.py
"""
import json, os, random, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
COMP = "red bust 60 b"
LIT0, LIT1 = 1.35, 2.3
EXPOSURE = 1.2


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def main():
    info = json.loads(cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)
    rng = random.Random(7)
    st = [{"id": "comp.open", "params": {"comp": COMP}}]
    n = 0
    for l in info["layers"]:
        if not any(f"_{k}_" in l["name"] for k in ("eyes", "mouth", "half")):
            continue
        a0, a1 = l["in"], l["out"]
        room = max(0.0, (LIT1 - LIT0) - (a1 - a0))
        start = round(a0 - (LIT0 + rng.random() * room), 4)
        name = l["name"]
        st += [{"id": "layer.timing", "params": {"layers": [name], "start": start}},
               {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
               {"id": "layer.timing", "params": {"layers": [name], "out": round(a1, 4)}},
               {"id": "effect.apply", "params": {"effect": "Exposure", "layers": [name]}},
               {"id": "prop.set", "params": {"layer": name, "path": "effects/#2/master/exposure", "value": EXPOSURE}}]
        n += 1
    st.append({"id": "file.save", "params": {}})
    path = os.path.join(tempfile.gettempdir(), "kin_rb60b_light.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"failed: {r.stdout[-700:]} {r.stderr[-400:]}")
    print(f"{n} close-ups slid onto the lit part of the arc ({LIT0}-{LIT1} s) with +{EXPOSURE} exposure")


if __name__ == "__main__":
    main()
