"""Busts in the dark: one key light and a red rim (matt, 2026-12-03: "it should be like they're in the dark ... just a
keylight that's overexposing some sections of their face ... we could give definition by a red outline highlight").

In every "<who> lit" and "<who> eyelit" comp the Relight Pass (effects/#1 on the geo layer) loses its fill and ambient,
the key comes down (the glitch-hit expression on the lit comps is kept, only its base level changes), and the rim
light turns red so the edges of the head read against the dark. The face Levels in "<who> relit" / "<who> eyerelit"
pull the mids down a little more.

    python tools/red_bust_dark_key.py [litKey] [eyeKey] [gamma]
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]
RED = [0.95, 0.06, 0.07, 1.0]


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def layers(comp):
    r = cli("exec", "comp.info", json.dumps({"comp": comp}))
    return json.loads(r.stdout)["layers"] if r.returncode == 0 else None


def expr(comp, layer, path):
    return json.loads(cli("get", comp, str(layer), path).stdout)["expression"]


def main():
    lit_key = float(sys.argv[1]) if len(sys.argv) > 1 else 110
    eye_key = float(sys.argv[2]) if len(sys.argv) > 2 else 80
    gamma = float(sys.argv[3]) if len(sys.argv) > 3 else 0.85
    steps, n = [], 0
    for w in WHO:
        for s in ("", "_l", "_r"):
            for kind in ("lit", "eyelit"):
                comp = f"{w}{s} {kind}"
                ls = layers(comp)
                if ls is None:
                    continue
                geo = [l["id"] for l in ls if "geo" in l["name"]][0]
                fx = "effects/#1/"
                key = expr(comp, geo, fx + "keyIntensity") or "170"
                if kind == "lit":
                    key = key.replace("170*(", f"{lit_key:g}*(") if "170*(" in key else f"{lit_key:g}"
                else:
                    key = f"{eye_key:g}"
                steps += [{"id": "comp.open", "params": {"comp": comp}},
                          {"id": "prop.setExpression", "params": {"layer": geo, "path": fx + "keyIntensity", "expression": key}},
                          {"id": "prop.set", "params": {"layer": geo, "path": fx + "fillOn", "value": False}},
                          {"id": "prop.set", "params": {"layer": geo, "path": fx + "ambient", "value": 0}},
                          {"id": "prop.set", "params": {"layer": geo, "path": fx + "rimColor", "value": RED}}]
                re = comp.replace(" lit", " relit").replace(" eyelit", " eyerelit")
                rl = layers(re)
                if rl:
                    face = [l["id"] for l in rl if l["type"] == "Composition"][0]
                    steps += [{"id": "comp.open", "params": {"comp": re}},
                              {"id": "prop.set", "params": {"layer": face, "path": "effects/#1/gamma", "value": gamma}}]
                n += 1
    path = os.path.join(tempfile.gettempdir(), "kin_dark_key.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(r.stdout[-600:] + r.stderr[-300:])
    cli("exec", "file.save", "{}")
    print(f"{n} light rigs: key {lit_key:g}/{eye_key:g}, no fill, no ambient, red rim, face gamma {gamma}")


main()
