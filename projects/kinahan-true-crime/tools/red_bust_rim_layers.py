"""Put the depth rim light (red_bust_depth_rim.py) on every "<who> relit" and "<who> eyerelit" comp.

The rim goes above the face layer, after its red tint and levels (inside the lit comp the tint dimmed it to nothing),
parented to the face layer and 3D so it turns and pushes in with the face, framed like the photo inside the lit comp,
blended Add so it reads over both the dark face and the red background. Comps that already have it are left alone.
Optional opacity (default 100).

    python tools/red_bust_rim_layers.py [opacity] [who ...]
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
RIM = os.path.normpath(os.path.join(HERE, "..", "media", "redBust", "v2", "rim"))
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_rim_{tag}.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-600:]} {r.stderr[-300:]}")


def layers(comp):
    r = cli("exec", "comp.info", json.dumps({"comp": comp}))
    return json.loads(r.stdout)["layers"] if r.returncode == 0 else None


def value(comp, layer, path):
    return json.loads(cli("get", comp, str(layer), path).stdout)["value"]


def main():
    opacity = float(sys.argv[1]) if len(sys.argv) > 1 else 100
    who = sys.argv[2:] or WHO
    done = 0
    for w in who:
        for s in ("", "_l", "_r"):
            x = w + s
            name = f"{x}_rim.png"
            if not os.path.exists(os.path.join(RIM, name)):
                continue
            if cli("exec", "project.usage", json.dumps({"items": [name]})).returncode:
                run([{"id": "file.import", "params": {"paths": [os.path.join(RIM, name)]}}], f"{x}_import")
            for kind in ("relit", "eyerelit"):
                comp = f"{x} {kind}"
                ls = layers(comp)
                if ls is None or any(l["name"] == name for l in ls):
                    continue
                face = [l for l in ls if l["type"] == "Composition"][0]
                inner = f"{x} {kind[:-5]}lit"
                photo = [l["id"] for l in layers(inner) if l["type"] == "Footage" and l["blendMode"] == "Normal"][0]
                anchor = value(inner, photo, "transform/anchor")
                scale = value(inner, photo, "transform/scale")
                pos = value(inner, photo, "transform/position")
                run([{"id": "comp.open", "params": {"comp": comp}},
                     {"id": "layer.addItem", "params": {"item": name, "index": face["index"]}}], f"{x}_{kind}_add")
                rim = [l["id"] for l in layers(comp) if l["name"] == name][0]
                run([{"id": "comp.open", "params": {"comp": comp}},
                     {"id": "layer.setSwitch", "params": {"layers": [rim], "switch": "threeD", "value": True}},
                     {"id": "layer.setParent", "params": {"layers": [rim], "parent": face["id"], "compensate": False}},
                     {"id": "prop.set", "params": {"layer": rim, "path": "transform/anchor", "value": anchor}},
                     {"id": "prop.set", "params": {"layer": rim, "path": "transform/position", "value": pos}},
                     {"id": "prop.set", "params": {"layer": rim, "path": "transform/scale", "value": scale}},
                     {"id": "prop.set", "params": {"layer": rim, "path": "transform/opacity", "value": opacity}},
                     {"id": "layer.setBlendMode", "params": {"layers": [rim], "mode": "Add"}}], f"{x}_{kind}_set")
                done += 1
                print(f"{comp}: rim on", flush=True)
        cli("exec", "file.save", "{}")
    print(f"{done} comps lit by their depth rim")


main()
