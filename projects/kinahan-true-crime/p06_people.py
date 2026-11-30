"""P06 "corroboration": the people Bellingcat say corroborate the travel-partner story, from their own published evidence
images ("Cartel King Kinahan's Google Reviews Expose Travel Partners", 6 Apr 2024; clippings/bellingcat/). Built like
P04 (matt, 2026-11-30): a wall of the screenshots, a canted Z-rolling push, then angled depth-of-field close-ups.

    python projects/kinahan-true-crime/p06_people.py

- thetford_compare: Kinahan Sr's Thetford Estate review photo next to a YouTube video of the house (the geolocation).
- lilac_zoom: the man in the lilac shirt in Kinahan Sr's photo, whom Bellingcat identify as Quentin Richard Reynolds.
- reynolds_sidebyside: Bellingcat's facial comparison of public photos of Reynolds.
- mtk_lawsuit: the US court document naming "Quentin Richard Reynolds, MTK Global's Head of Global Operations".
The FaceCheck results screenshot is left out (it shows search results for other, unrelated people).
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
P04, MAIN = "P06 corroboration", 1
DUR = 4.5
# image, source width px, wall centre x / y, z, width on the wall (world px). Steak review in the middle (the end target)
WALL = [("mtk_lawsuit", 1074, 540, 980, 0, 1000),
        ("thetford_compare", 1568, 520, 380, 70, 1040),
        ("lilac_zoom", 1226, 560, 1580, -80, 1000),
        ("reynolds_sidebyside", 1232, 540, 2150, 40, 1020)]
# The push starts far back and canted on the wall of screenshots, rolling on Z as it comes in (P04's move; P04 started
# p = (1 - 2^(-6u)) / (1 - 2^(-6)) at u = 3.9 / 4.5); from there it pushes in slowly, then cuts to depth-of-field
# close-ups on the details inside the other screenshots.
PUSH = (3200, 1250, -16, -6, 2.0)   # start / end distance, start / end roll, seconds
YAW, PIT = 12, -8                          # a slight angle on the wall
# close-ups: image, detail point in its source px, detail width in source px (what fills the frame), seconds
CLOSE = [("thetford_compare", (568, 372), 560, 0.6),      # Kinahan Sr's photo of Thetford Estate
         ("thetford_compare", (1215, 333), 560, 0.55),    # the same house in the YouTube video (the geolocation)
         ("lilac_zoom", (544, 219), 360, 0.7),             # the man in the lilac shirt, in his photo
         ("reynolds_sidebyside", (169, 154), 380, 0.5),    # Bellingcat's comparison, photo 1
         ("reynolds_sidebyside", (616, 170), 380, 0.5),    # photo 2
         ("reynolds_sidebyside", (1032, 170), 380, 0.5),   # photo 3
         ("mtk_lawsuit", (530, 288), 560, 0.9)]            # "Quentin Richard Reynolds, MTK Global's Head of Global Operations"
A = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2), (-12, -8, -2)]
DIRS = [(1, 0), (-0.71, -0.71), (0, 1), (-1, 0), (0.71, -0.71), (-0.71, 0.71)]
DUR = round(PUSH[4] + sum(c[3] for c in CLOSE), 4)
SRC_H = {"mtk_lawsuit": 404, "thetford_compare": 662, "lilac_zoom": 838, "reynolds_sidebyside": 390}


def off(yaw, pit):
    y, p = math.radians(yaw), math.radians(pit)
    return math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)

def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p06.json")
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
    # 1. the canted, Z-rolling push onto the wall
    d0, d1, r0, r1, pl = PUSH
    e = (f"// Canted push from {d0} in to {d1}, canted, rolling {r0} -> {r1} on Z; ease-out.\n"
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
    p03 = next(l for l in main['layers'] if l['name'] == "P05 bust")
    t0 = round(p03['out'], 4)
    end = round(t0 + DUR, 4)
    st += [{"id": "comp.open", "params": {"comp": MAIN}}]
    if not any(l['name'] == P04 for l in main['layers']):
        st += [{"id": "layer.addItem", "params": {"item": P04, "time": t0, "in": t0}},
               {"id": "layer.arrange", "params": {"layers": [P04], "above": "P05 bust", "to": "forward"}}]
    st += [{"id": "layer.timing", "params": {"layers": [P04], "start": t0}},
           {"id": "layer.timing", "params": {"layers": [P04], "in": t0}},
           {"id": "layer.timing", "params": {"layers": [P04], "out": end}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": end}}]
    for l in main['layers']:
        if l['name'] in ("film grain", "halation", "OLED drive", "OLED subpixels"):
            st.append({"id": "layer.timing", "params": {"layers": [l['name']], "out": end}})
    st.append({"id": "file.save", "params": {}})
    run(st)
    print(f"P06 {DUR} s at {t0}-{end} s in the main comp")


if __name__ == '__main__':
    main()
