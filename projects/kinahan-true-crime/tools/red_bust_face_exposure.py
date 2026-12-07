"""Lower the exposure on the faces (matt, 2026-12-03: "lower the exposure on that so it's not so blinding").

The face layer's Levels (effects/#1) in every "<who> relit" and "<who> eyerelit" comp had input white at 0.75, which
pushed the lit skin to clip. This sets input white back to 1.0 and caps output white, so the highlights stop burning.

    python tools/red_bust_face_exposure.py [inWhite] [outWhite]
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def main():
    in_white = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    out_white = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85
    steps = []
    for w in WHO:
        for s in ("", "_l", "_r"):
            for kind in ("relit", "eyerelit"):
                comp = f"{w}{s} {kind}"
                r = cli("exec", "comp.info", json.dumps({"comp": comp}))
                if r.returncode:
                    continue
                face = [l["id"] for l in json.loads(r.stdout)["layers"] if l["type"] == "Composition"][0]
                steps.append({"id": "comp.open", "params": {"comp": comp}})
                steps.append({"id": "prop.set", "params": {"layer": face, "path": "effects/#1/inWhite", "value": in_white}})
                steps.append({"id": "prop.set", "params": {"layer": face, "path": "effects/#1/outWhite", "value": out_white}})
    path = os.path.join(tempfile.gettempdir(), "kin_face_exposure.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(r.stdout[-600:] + r.stderr[-300:])
    cli("exec", "file.save", "{}")
    print(f"{len(steps)//3} faces: input white {in_white}, output white {out_white}")


main()
