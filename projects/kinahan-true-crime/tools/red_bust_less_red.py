"""Less red on the faces (matt, 2026-12-03: "the red is too much on their faces ... so we can see their natural colour").

The face layer in every "<who> relit" and "<who> eyerelit" comp carries a Tint (effects/#2) mapping white to red at
100%. This drops the amount so the natural skin colour shows through; the red background solid is left alone.

    python tools/red_bust_less_red.py [amount]
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def main():
    amount = float(sys.argv[1]) if len(sys.argv) > 1 else 40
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
                steps.append({"id": "prop.set", "params": {"layer": face, "path": "effects/#2/amount", "value": amount}})
    path = os.path.join(tempfile.gettempdir(), "kin_less_red.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(r.stdout[-600:] + r.stderr[-300:])
    cli("exec", "file.save", "{}")
    print(f"{len(steps)//2} faces tinted at {amount}%")


main()
