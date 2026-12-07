"""Cuts in "red bust 60 b" that flash the outgoing person as a red fill on black, then cut (matt, 2026-12-03: "it's not
meant to cut the black. It's meant to cut to like the red fill of the person before, so then it's able to do like the
cut on it while it's inverted").

On every cut (the film burns, red_bust_cuts.py):
  - every shot layer (busts, strips, panels, clips, their grids) is trimmed to its shot's time on screen, so each cut
    lands on its burn (staggered strips and panels keep their later starts);
  - invfill_NN: an adjustment layer on top for the outgoing shot's last three frames. It takes the red channel into
    all three channels, inverts it and tints it black to red: the red background goes black and the dark person fills
    red, so the shot flips to its own red silhouette and the next shot cuts in on it;
  - burn_NN, the soft-light burn on top, back up from 40% to 75% at the cut;
  - backing_NN: solid black under the strip and panel shots, so nothing shows between the eye strips.
Layers this made before (invfill_, dip_, reveal_, revealmatte_, backing_) are removed first. Run it after
red_bust_shot_cameras.py.

    py -I tools/red_bust_cut_transitions.py
"""
import json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from red_bust_cuts import cuts, layer_window, shot_windows

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "kinahan-true-crime.ecproj"))
COMP = "red bust 60 b"
TICKS = 254016000000
FLASH = 3 / 30
RED = [0.86, 0.04, 0.04, 1]
BURN_OPACITY = 75
MADE = ("invfill_", "dip_", "reveal_", "revealmatte_", "backing_")
STAGGERED = re.compile(r"^s\d\d_(strip|panel)\d_")


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def run(steps, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_cut_{tag}.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-800:]} {r.stderr[-300:]}")
    return json.loads(r.stdout)


def info():
    return json.loads(cli("exec", "comp.info", json.dumps({"comp": COMP})).stdout)["layers"]


def main():
    old = [l["id"] for l in info() if l["name"].startswith(MADE)]
    if old:
        run([{"id": "comp.open", "params": {"comp": COMP}}, {"id": "layer.select", "params": {"layers": old}},
             {"id": "edit.clear", "params": {}}], "clear")
    p = json.load(open(PROJECT, encoding="utf-8"))
    comp = next(v for v in p["items"].values() if v["name"] == COMP)
    layers = comp["kind"]["layers"]
    wins = shot_windows(layers)
    cut = cuts(layers)
    steps = [{"id": "comp.open", "params": {"comp": COMP}}]
    for l in layers:
        w = layer_window(l, wins)
        if w and not l["name"].startswith(MADE):
            start = max(w[0], l["in_point"] / TICKS) if STAGGERED.match(l["name"]) else w[0]
            steps.append({"id": "layer.timing", "params": {"layers": [l["id"]], "in": start, "out": w[1]}})
        if re.match(r"^burn_\d\d$", l["name"]):
            steps.append({"id": "prop.setExpression", "params": {"layer": l["id"], "path": "transform/opacity", "expression":
                          f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));{BURN_OPACITY}*Math.pow(1-u,2)"}})
    run(steps, "trim")
    now = info()
    nums = sorted(cut)
    for i, n in enumerate(nums):
        if i + 1 >= len(nums):
            break
        c = cut[n]
        r = run([{"id": "comp.open", "params": {"comp": COMP}},
                 {"id": "layer.newAdjustment", "params": {"name": f"invfill_{n:02d}"}}], f"new_{n}")
        adj = r[1]["result"]["layer"]
        steps = [{"id": "comp.open", "params": {"comp": COMP}},
                 {"id": "layer.arrange", "params": {"layers": [adj], "to": "front"}},
                 {"id": "layer.timing", "params": {"layers": [adj], "in": c - FLASH, "out": c}}]
        steps += [{"id": "effect.apply", "params": {"effect": fx, "layers": [adj]}} for fx in
                  ("ec.channel.shiftchannels", "ec.channel.invert", "ec.color.levels", "ec.color.tint")]
        steps += [{"id": "prop.set", "params": {"layer": adj, "path": p, "value": v}} for p, v in
                  (("effects/#1/takeGreenFrom", 1), ("effects/#1/takeBlueFrom", 1), ("effects/#3/inBlack", 0.35),
                   ("effects/#3/inWhite", 0.8), ("effects/#4/white", RED))]
        run(steps, f"cut_{n}")
        print(f"cut {n:02d} at {c:.3f}s: red silhouette flash {c - FLASH:.3f}-{c:.3f}s", flush=True)
    for n, (a, b) in sorted(wins.items()):
        if any(STAGGERED.match(l["name"]) and l["name"].startswith(f"s{n:02d}_") for l in layers):
            r = run([{"id": "comp.open", "params": {"comp": COMP}},
                     {"id": "layer.newSolid", "params": {"name": f"backing_{n:02d}", "color": "#000000", "width": 1920, "height": 1080}}], f"back_{n}")
            bk = r[1]["result"]["layer"]
            run([{"id": "comp.open", "params": {"comp": COMP}},
                 {"id": "layer.timing", "params": {"layers": [bk], "in": a, "out": b}},
                 {"id": "layer.arrange", "params": {"layers": [bk], "to": "back"}}], f"backpos_{n}")
            print(f"s{n:02d}: black behind the strips/panels {a:.2f}-{b:.2f}s", flush=True)
    cli("exec", "file.save", "{}")
    print("done")


main()
