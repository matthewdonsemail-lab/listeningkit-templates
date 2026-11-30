"""P04 "real reviews": the actual Google Maps reviews and photos posted by Christy Kinahan Sr as "Christopher Vincent",
as published by Bellingcat (not rebuilt): "Kinahan Cartel: Wanted Narco Boss Exposes Whereabouts by Posting Google
Reviews" (30 Mar 2024) and "Cartel King Kinahan's Google Reviews Expose Travel Partners" (6 Apr 2024). Screenshots in
clippings/bellingcat/. Goes at the very end of the film (matt, 2026-11-30).

    python projects/kinahan-true-crime/p04_reviews.py

- The six reviews as a wall of 3D layers on white paper, at slightly different depths, the steak review (the readable
  text one) in the middle.
- One camera: from very far away, canted (Dutch angle), rolling on Z as it pushes in on an exponential ease-out, until
  the steak review fills the frame; depth of field follows the distance.
- P01's look layer copied in. P04 goes in the main comp after P03 (and the main comp's finishing layers are stretched
  to the new end). Rerunning rebuilds P04.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
P04, MAIN = "P04 real reviews", 1
DUR = 4.5
# image, source width px, wall centre x / y, z, width on the wall (world px). Steak review in the middle (the end target)
WALL = [("steak_review", 1564, 540, 960, 0, 1000),
        ("tashas_reflection", 1242, -60, 360, 80, 980),
        ("aurea_photo", 1270, 1140, 380, -60, 1000),
        ("orange_tshirt", 1186, -40, 1560, -90, 940),
        ("yacht_review", 2526, 1120, 1580, 50, 1000),
        ("thetford_estate", 1346, 540, 2240, 30, 900)]
# matt: the first frame is where the old far-away push was at 0:00:03:27 (distance 1568.6, roll -7.25: its curve
# p = (1 - 2^(-6u)) / (1 - 2^(-6)) at u = 3.9 / 4.5); from there it pushes in slowly, then cuts to depth-of-field
# close-ups on the details inside the other screenshots.
PUSH = (1568.6, 1150, -7.25, -4.0, 2.0)   # start / end distance, start / end roll, seconds
YAW, PIT = 12, -8                          # a slight angle on the wall
# close-ups: image, detail point in its source px, detail width in source px (what fills the frame), seconds
CLOSE = [("tashas_reflection", (1083, 155), 330, 0.6),     # his face in the window at tashas
         ("aurea_photo", (1016, 279), 300, 0.6),           # the man in the beige jacket, Aurea Ana Palace
         ("orange_tshirt", (988, 265), 300, 0.6),          # the man in the orange T-shirt, Hyatt Barcelona
         ("yacht_review", (1305, 547), 700, 0.55),         # Motor Yacht A
         ("thetford_estate", (675, 298), 520, 0.55),       # Thetford Estate, Harare
         ("steak_review", (652, 258), 820, 0.8)]           # his review text and stars, the last shot
A = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2)]
DIRS = [(1, 0), (-0.71, -0.71), (0, 1), (-1, 0), (0.71, -0.71), (-0.71, 0.71)]
DUR = round(PUSH[4] + sum(c[3] for c in CLOSE), 4)
SRC_H = {"steak_review": 568, "tashas_reflection": 456, "aurea_photo": 514, "orange_tshirt": 448, "yacht_review": 1258,
         "thetford_estate": 992}


def off(yaw, pit):
    y, p = math.radians(yaw), math.radians(pit)
    return math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)

def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p04.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def main():
    for k, *_ in WALL:   # import the screenshots (one by one, checked)
        if cli('exec', 'project.usage', json.dumps({"items": [f"bc_{k}.png"]})).returncode:
            cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/clippings/bellingcat/{k}.png"]}))
            cli('exec', 'project.rename', json.dumps({"item": f"{k}.png", "name": f"bc_{k}.png"}))
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P04})).stdout or '{}')
    if 'layers' in info:
        st = [{"id": "comp.open", "params": {"comp": P04}},
              {"id": "edit.clear", "params": {"layers": [l['id'] for l in info['layers']]}}]
    else:
        st = [{"id": "comp.new", "params": {"name": P04, "width": 1080, "height": 1920, "frameRate": 30, "duration": DUR,
                                            "background": [1, 1, 1], "open": True}}]
    st += [{"id": "layer.newSolid", "params": {"name": "paper", "color": "#ffffff", "width": 1080, "height": 1920}}]
    for k, sw, x, y, z, w in WALL:
        n = f"bc_{k}.png"
        st += [{"id": "layer.addItem", "params": {"item": n, "index": 1}},
               {"id": "layer.setSwitch", "params": {"layers": [n], "switch": "threeD", "value": True}},
               {"id": "prop.set", "params": {"layer": n, "path": "transform/position", "value": [x, y, z]}},
               {"id": "prop.set", "params": {"layer": n, "path": "transform/scale", "value": [100 * w / sw] * 3}}]
    wall = {k: (sw, x, y, z, w) for k, sw, x, y, z, w in WALL}
    cams = []
    # 1. the slow push from the 0:00:03:27 framing
    d0, d1, r0, r1, pl = PUSH
    e = (f"// Slow push from where the far-away push was at 3:27 ({d0}) in to {d1}, canted, rolling {r0} -> {r1} on Z; ease-out.\n"
         f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),p=1-Math.pow(1-u,2),d={d0}+({d1 - d0})*p,x=540,y=960,z=0;")
    cams.append(("cam_push", 0.0, pl, e, off(YAW, PIT), f"{r0}+({r1 - r0})*p", 40))
    # 2. depth-of-field close-ups on the details inside the screenshots (P03 style: own angle, drift, rack focus)
    t = pl
    for i, (k, (px, py), dw, sl) in enumerate(CLOSE):
        sw, x, y, z, w = wall[k]
        sc = w / sw
        wx, wy = x + (px - sw / 2) * sc, y + (py - SRC_H[k] / 2) * sc
        d = 1500 * dw * sc / 1080
        yaw, pit, roll = A[i % len(A)]
        dx, dy = DIRS[i % len(DIRS)]
        v = 0.12 * d                                       # drift, scaled to the shot
        e = (f"// {k} close-up: own angle, depth of field, drifting ({dx},{dy}).\n"
             f"var u=(time-inPoint)-0.5*(outPoint-inPoint),d={d:.1f},x={wx:.1f}+({dx})*{v:.1f}*u,y={wy:.1f}+({dy})*{v:.1f}*u,z={z};")
        cams.append((f"cu{i + 1}_{k}", t, t + sl, e, off(yaw, pit), f"{roll}", 70))
        t += sl
    for n, a0, a1, e, (ox, oy, oz), rot, ap in cams:
        st += [{"id": "layer.newCamera", "params": {"name": n, "type": "twoNode", "zoom": 1500, "dof": True,
                                                    "focusDistance": 1000, "aperture": ap,
                                                    "position": [540, 960, -1500], "poi": [540, 960, 0]}},
               {"id": "layer.arrange", "params": {"layers": [n], "to": "front"}},
               {"id": "layer.timing", "params": {"layers": [n], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [n], "out": round(a1, 4)}},
               {"id": "layer.timing", "params": {"layers": [n], "in": round(a0, 4)}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/poi", "expression": e + "[x,y,z]"}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/position", "expression":
                   e + f"[x+d*({ox:.4f}),y+d*({oy:.4f}),z+d*({oz:.4f})]"}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/rotation", "expression": e + rot}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "cameraOptions/focusDistance", "expression":
                   e + "var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);"
                       "inPoint<0.01?d:d*(1.6-0.6*q)"}}]
    cuts = ",".join(f"{c[1]:.4f}" for c in cams[1:])
    # P01's look, flashing on every cut as P01 (film_fx.py adds the burns and ramps)
    st += [{"id": "comp.open", "params": {"comp": 3589}}, {"id": "edit.copy", "params": {"layers": ["look"]}},
           {"id": "comp.open", "params": {"comp": P04}}, {"id": "edit.paste", "params": {}},
           {"id": "layer.arrange", "params": {"layers": ["look"], "to": "front"}},
           {"id": "comp.settings", "params": {"comp": P04, "duration": DUR}},
           # the wall and paper run the whole of P04 (they ended at the old 4.5 s and the last close-ups went blank)
           {"id": "layer.timing", "params": {"layers": ["paper"] + [f"bc_{k}.png" for k, *_ in WALL], "out": DUR}},
           {"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression":
               "// Base -0.4 (P01's look), exposure flash on every camera cut (+0.35 over 2 frames).\n"
               f"var cuts=[{cuts}],f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.067;if(u>=0&&u<1)f=0.35*(1-u)*(1-u)}}-0.4+f"}}]
    # into the main comp after P03, and the finishing layers stretched to the new end
    main = json.loads(cli('exec', 'comp.info', json.dumps({'comp': MAIN})).stdout)
    p03 = next(l for l in main['layers'] if l['name'] == "P03 card cuts")
    t0 = round(p03['out'], 4)
    end = round(t0 + DUR, 4)
    st += [{"id": "comp.open", "params": {"comp": MAIN}}]
    if not any(l['name'] == P04 for l in main['layers']):
        st += [{"id": "layer.addItem", "params": {"item": P04, "time": t0, "in": t0}},
               {"id": "layer.arrange", "params": {"layers": [P04], "above": "P03 card cuts", "to": "forward"}}]
    st += [{"id": "layer.timing", "params": {"layers": [P04], "start": t0}},
           {"id": "layer.timing", "params": {"layers": [P04], "in": t0}},
           {"id": "layer.timing", "params": {"layers": [P04], "out": end}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": end}}]
    for l in main['layers']:
        if l['name'] in ("film grain", "halation", "OLED drive", "OLED subpixels"):
            st.append({"id": "layer.timing", "params": {"layers": [l['name']], "out": end}})
    st.append({"id": "file.save", "params": {}})
    run(st)
    print(f"P04 {DUR} s at {t0}-{end} s in the main comp")


if __name__ == '__main__':
    main()
