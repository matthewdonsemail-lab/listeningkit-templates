"""Eye-lit copies of every red bust face (matt, 2026-12-03: "change the light so their eyes are more visible").

The "<who> lit" comps arc the key light low under the chin (height 8-33), so the eyes sit in shadow. For each face
(straight and the treg turned angles) this makes "<who> eyelit": the key light up at eye level, height 45, sweeping
slowly across the eyes over the 4 s (so each cut still catches the light at a different angle), a stronger, higher
fill, and the glitch flicker taken off the key. "<who> eyerelit" is "<who> relit" pointed at it (same red, LCD,
glitch and depth blur). Comps that already exist are left alone.

    python tools/red_bust_eyelight.py
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]
KEY = "var t=ease(time/thisComp.duration,0,1,0,1);[688-260+520*t,250]"


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def have(item):
    return cli("exec", "project.usage", json.dumps({"items": [item]})).returncode == 0


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_eyelight_{tag}.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-600:]} {r.stderr[-300:]}")


def layers(comp):
    return json.loads(cli("exec", "comp.info", json.dumps({"comp": comp})).stdout)["layers"]


def main():
    made = 0
    for w in WHO:
        for s in ("", "_l", "_r"):
            x = w + s
            if have(f"{x} eyerelit"):
                continue
            ids = json.loads(cli("exec", "project.duplicate", json.dumps({"items": [f"{x} lit", f"{x} relit"]})).stdout)["items"]
            run([{"id": "project.rename", "params": {"item": ids[0], "name": f"{x} eyelit"}},
                 {"id": "project.rename", "params": {"item": ids[1], "name": f"{x} eyerelit"}}], f"{x}_name")
            geo = [l["id"] for l in layers(f"{x} eyelit") if "geo" in l["name"]][0]
            lit = [l["id"] for l in layers(f"{x} eyerelit") if l["type"] == "Composition"][0]
            fx = "effects/#1/"
            run([{"id": "comp.open", "params": {"comp": f"{x} eyelit"}},
                 {"id": "prop.setExpression", "params": {"layer": geo, "path": fx + "keyPosition", "expression": KEY}},
                 {"id": "prop.setExpression", "params": {"layer": geo, "path": fx + "keyHeight", "expression": "45"}},
                 {"id": "prop.setExpression", "params": {"layer": geo, "path": fx + "keyIntensity", "expression": "170"}},
                 {"id": "prop.set", "params": {"layer": geo, "path": fx + "fillIntensity", "value": 25}},
                 {"id": "prop.set", "params": {"layer": geo, "path": fx + "fillHeight", "value": 60}},
                 {"id": "layer.replaceSource", "params": {"comp": f"{x} eyerelit", "layer": lit, "item": f"{x} eyelit"}}],
                f"{x}_light")
            made += 1
            print(f"{x} eyerelit", flush=True)
    run([{"id": "file.save", "params": {}}], "save")
    print(f"{made} eye-lit faces made")


if __name__ == "__main__":
    main()
