"""Move the red depth rim light across each face, with a shifting depth of field on it (matt, 2026-12-03: "have the
shifting depth of field on the red lines as well so that we're moving the light across").

In every "<who> relit" / "<who> eyerelit" comp the "<x>_rim.png" layer (red_bust_rim_layers.py) becomes three layers,
fed by the side maps from red_bust_depth_rim.py: left, centre and right. Their opacities crossfade over the shot
(left at the start, centre half way, right at the end), so the rim travels across the head the same way the key light
sweeps. Each carries a Camera Lens Blur reading the comp's own depth map, its focal distance racking through the
head's depth and back, so the lines drift in and out of focus as the light moves. Comps already swept are left alone.

    python tools/red_bust_rim_sweep.py [blurRadius] [who ...]
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
RIM = os.path.normpath(os.path.join(HERE, "..", "media", "redBust", "v2", "rim"))
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]
SIDES = (("left", 0.0), ("centre", 0.5), ("right", 1.0))
FOCUS = "var t=time/thisComp.duration; 255*(0.15+0.7*(0.5-0.5*Math.cos(t*Math.PI*2)))"


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_sweep_{tag}.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-600:]} {r.stderr[-300:]}")


def layers(comp):
    r = cli("exec", "comp.info", json.dumps({"comp": comp}))
    return json.loads(r.stdout)["layers"] if r.returncode == 0 else None


def fade(c):
    return f"var t=time/thisComp.duration; 100*Math.max(0,1-Math.abs(t-{c})/0.5)"


def main():
    radius = float(sys.argv[1]) if len(sys.argv) > 1 else 10
    who = sys.argv[2:] or WHO
    done = 0
    for w in who:
        for s in ("", "_l", "_r"):
            x = w + s
            for tag, _ in SIDES:
                name = f"{x}_rim_{tag}.png"
                if cli("exec", "project.usage", json.dumps({"items": [name]})).returncode:
                    run([{"id": "file.import", "params": {"paths": [os.path.join(RIM, name)]}}], f"{x}_{tag}_import")
            for kind in ("relit", "eyerelit"):
                comp = f"{x} {kind}"
                ls = layers(comp)
                if ls is None or any(l["name"].startswith(f"{x}_rim_") for l in ls):
                    continue
                base = [l for l in ls if l["name"] == f"{x}_rim.png"]
                if not base:
                    continue
                depth = [l["id"] for l in ls if l["name"].endswith("_depth.png")][0]
                before = {l["id"] for l in ls}
                run([{"id": "comp.open", "params": {"comp": comp}},
                     {"id": "edit.duplicate", "params": {"layers": [base[0]["id"]]}},
                     {"id": "edit.duplicate", "params": {"layers": [base[0]["id"]]}}], f"{x}_{kind}_dup")
                ids = [base[0]["id"]] + [l["id"] for l in layers(comp) if l["id"] not in before]
                st = [{"id": "comp.open", "params": {"comp": comp}}]
                for lid, (tag, c) in zip(ids, SIDES):
                    st += [{"id": "layer.replaceSource", "params": {"comp": comp, "layer": lid, "item": f"{x}_rim_{tag}.png"}},
                           {"id": "layer.rename", "params": {"layer": lid, "name": f"{x}_rim_{tag}.png"}},
                           {"id": "prop.setExpression", "params": {"layer": lid, "path": "transform/opacity", "expression": fade(c)}},
                           {"id": "effect.apply", "params": {"effect": "Camera Lens Blur", "layers": [lid]}},
                           {"id": "prop.set", "params": {"layer": lid, "path": "effects/#1/blurRadius", "value": radius}},
                           {"id": "prop.set", "params": {"layer": lid, "path": "effects/#1/blurMap/blurMapLayer", "value": depth}},
                           {"id": "prop.set", "params": {"layer": lid, "path": "effects/#1/blurMap/placement", "value": 1}},
                           {"id": "prop.setExpression", "params": {"layer": lid, "path": "effects/#1/blurMap/blurFocalDistance", "expression": FOCUS}}]
                run(st, f"{x}_{kind}_set")
                done += 1
                print(f"{comp}: rim sweeps left to right, focus racking", flush=True)
        cli("exec", "file.save", "{}")
    print(f"{done} comps swept")


main()
