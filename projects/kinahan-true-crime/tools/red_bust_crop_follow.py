"""Keep the close-ups in "red bust 60 b" on their eyes and mouths now the bust comps are shot through a camera
(red_bust_camera.py).

Each eyes / mouth / half shot is a collapsed bust comp scaled up around a fixed point (its anchor: the eyes or the
mouth). The camera in the bust comp magnifies the face around its point of interest by zoom / distance, which changes
over the shot, so a fixed anchor drifts off the feature. This gives each such layer an anchor expression that follows
the feature: the point the camera shows it at, at the bust comp's own time (the layer's time minus its start),
(960, 540) + (anchor - poi) * zoom / distance. The camera's push, angle and focus stay; only the crop follows.
Run it after red_bust_camera.py, with the project saved. Layers that already follow are rewritten.

    py -I tools/red_bust_crop_follow.py [comp]
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "kinahan-true-crime.ecproj"))
TICKS = 254016000000


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def static(layer, group, name):
    for g in layer["props"]["children"]:
        if g.get("match") == group:
            for p in g["children"]:
                if p.get("match") == name:
                    return p
    return None


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "red bust 60 b"
    p = json.load(open(PROJECT, encoding="utf-8"))
    items = {str(k): v for k, v in p["items"].items()}
    main_comp = next(v for v in items.values() if v["name"] == target)
    cams = {}
    for v in items.values():
        k = v["kind"]
        if isinstance(k, dict) and "layers" in k:
            cam = next((l for l in k["layers"] if l["name"] == "cam_push"), None)
            if cam:
                tr = {c["match"]: c for c in cam["props"]["children"][0]["children"]}
                opts = {c["match"]: c for c in cam["props"]["children"][1]["children"]}
                pos = tr["position"]["expr"]["text"]
                d0 = float(pos.split("d=")[1].split("+")[0])
                d1 = d0 + float(pos.split("+(")[1].split(")")[0])
                dur = k["duration"] / TICKS if k["duration"] > 1000 else k["duration"]
                cams[v["name"]] = (tr["poi"]["value"]["v"][:2], d0, d1, opts["zoom"]["value"]["v"], dur)
    steps, n = [{"id": "comp.open", "params": {"comp": target}}], 0
    for l in main_comp["kind"]["layers"]:
        src = l.get("source", {})
        if src.get("type") != "Comp" or not l["switches"].get("collapse"):
            continue
        name = items[str(src["item"])]["name"]
        if name not in cams:
            continue
        (px, py), d0, d1, zoom, dur = cams[name]
        anchor = static(l, "transform", "anchor")["value"]["v"]
        start = l["start_time"] / TICKS
        expr = (f"var tc=time-({start:.6f}),u=Math.max(0,Math.min(1,tc/{dur:.6f})),p=1-Math.pow(1-u,2.2),"
                f"d={d0:.2f}+({d1 - d0:.2f})*p,k={zoom:.2f}/d;"
                f"[960+({anchor[0]:.2f}-{px:.2f})*k,540+({anchor[1]:.2f}-{py:.2f})*k]")
        steps.append({"id": "prop.setExpression", "params": {"layer": l["id"], "path": "transform/anchor", "expression": expr}})
        n += 1
    path = os.path.join(tempfile.gettempdir(), "kin_crop_follow.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"failed: {r.stdout[-600:]} {r.stderr[-300:]}")
    cli("exec", "file.save", "{}")
    print(f"{n} close-ups in {target} follow their feature through the camera")


main()
