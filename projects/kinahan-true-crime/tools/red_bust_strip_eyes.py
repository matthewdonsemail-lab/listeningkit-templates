"""Frame the strip and panel shots in "red bust 60 b" on the eyes (matt, 2026-12-03: "at 08:00 it just cuts to some
black corner ... I want to have a close up shot of their eyes only in frame but still on the actual quadrants").

The strips (three horizontal bands) and panels (two or four vertical panels) are flat crops of the "<who> relit" comps.
Those comps carried an inner camera (cam_push, from red_bust_camera.py) that pushed and angled the face away from where
the crops were anchored, so the crops showed hair and the dark corner. The single-bust shots are collapsed 3D layers
shot through their own cameras (red_bust_shot_cameras.py), which ignore an inner camera. So this switches cam_push off in
every relit comp: the relit comps then render at their own coordinates again. Each crop is then anchored on the
bust's eye point from red_bust_eyes.json, and its source swapped to the "<who> eyerelit" comp (the relit comps light
the face as a near silhouette, so a crop on the eyes showed black; the eyerelit comps light the eyes):
  - strips: eyes only, at 320%, the eyes on the left or right third line, alternating strip to strip, centred in the band;
  - panels: the eyes on the top third line, centred in the panel, scaled so both eyes span the panel's width.
The panels keep their slide up from below, now ending on the eye target. Each keeps a 5% push over its time on screen, and its mask is rewritten so it fills its band or panel exactly at the
end of the push.

    py -I tools/red_bust_strip_eyes.py
"""
import json, os, re, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "kinahan-true-crime.ecproj"))
EYES = json.load(open(os.path.join(HERE, "red_bust_eyes.json"), encoding="utf-8"))
TICKS = 254016000000
PUSH = 0.05
STRIP_SCALE = 320.0
EYE_SPAN = 0.6
CROP = re.compile(r"^s\d\d_(strip|panel)(\d)_")


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def run(steps, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_strip_{tag}.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-800:]} {r.stderr[-300:]}")


def group(layer, name):
    return next(g for g in layer["props"]["children"] if g.get("match") == name)


def main():
    p = json.load(open(PROJECT, encoding="utf-8"))
    items = {str(k): v for k, v in p["items"].items()}
    for v in items.values():
        k = v["kind"]
        if v["name"].endswith((" relit", " eyerelit")) and isinstance(k, dict) and "layers" in k:
            cams = [l["id"] for l in k["layers"] if l["name"] == "cam_push"]
            if cams:
                run([{"id": "comp.open", "params": {"comp": v["name"]}},
                     {"id": "layer.setSwitch", "params": {"layers": cams, "switch": "video", "value": False}}], "cam_off")
    comp = next(v for v in items.values() if v["name"] == "red bust 60 b")
    steps = [{"id": "comp.open", "params": {"comp": "red bust 60 b"}}]
    n = 0
    for l in comp["kind"]["layers"]:
        m = CROP.match(l["name"])
        if not m:
            continue
        kind, idx = m.group(1), int(m.group(2))
        bust = items[str(l["source"]["item"])]["name"].rsplit(" ", 1)[0]
        ex, ey, fw = EYES[bust]
        tr = {c["match"]: c["value"]["v"] for c in group(l, "transform")["children"] if isinstance(c.get("value"), dict)}
        pos = tr["position"]
        mask = group(l, "masks")["children"][0]
        path = next(c for c in mask["children"] if c.get("match") == "path")["value"]["v"]
        if kind == "strip":
            x0, x1, y0, y1 = 0.0, 1920.0, pos[1] - 180, pos[1] + 180
            base = STRIP_SCALE
            target = (640.0 if idx % 2 == 1 else 1280.0, pos[1])
        else:
            shot = l["name"].split("_")[0]
            count = sum(1 for o in comp["kind"]["layers"] if o["name"].startswith(f"{shot}_panel"))
            half = 960.0 / count
            x0, x1, y0, y1 = pos[0] - half, pos[0] + half, 0.0, 1080.0
            base = 100.0 * (x1 - x0) / (EYE_SPAN * fw)
            target = (pos[0], 360.0)
        k_end = base * (1 + PUSH) / 100
        verts = [[ex + (cx - target[0]) / k_end, ey + (cy - target[1]) / k_end] for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        new_path = dict(path)
        new_path["vertices"] = verts
        eyelit = f"{bust} eyerelit"
        steps += [{"id": "layer.replaceSource", "params": {"layers": [l["id"]], "item": eyelit}},
                  {"id": "prop.set", "params": {"layer": l["id"], "path": "transform/anchor", "value": [ex, ey, 0]}},
                  {"id": "prop.set", "params": {"layer": l["id"], "path": "transform/position", "value": [target[0], target[1], 0]}}]
        slide = next((c.get("expr") or {}).get("text") for c in group(l, "transform")["children"] if c.get("match") == "position")
        if slide and "1080*(1-u)" in slide:
            steps.append({"id": "prop.setExpression", "params": {"layer": l["id"], "path": "transform/position", "expression":
                          f"var u=Math.min(1,(time-inPoint)/0.133);u=1-Math.pow(1-u,3);[{target[0]:.1f},{target[1]:.1f}+1080*(1-u)]"}})
        steps += [
                  {"id": "prop.setExpression", "params": {"layer": l["id"], "path": "transform/scale",
                                                           "expression": f"var u=(time-inPoint)/(outPoint-inPoint),s={base:.2f}*(1+{PUSH}*u);[s,s]"}},
                  {"id": "prop.set", "params": {"layer": l["id"], "path": "masks/mask/path", "value": new_path}}]
        n += 1
        print(f"{l['name']}: eyes at ({target[0]:.0f}, {target[1]:.0f}), {base:.0f}%", flush=True)
    run(steps, "crops")
    cli("exec", "file.save", "{}")
    print(f"{n} strip and panel crops framed on the eyes")


main()
