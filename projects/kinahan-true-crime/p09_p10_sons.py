"""P09 "daniel" and P10 "christy jr": B-roll on each of Christy Sr's sons, cut out of the real news articles about them in
Spain and in Dubai (matt, 2026-11-30), to cut between after the family tree (P08).

    py -3.12 projects/kinahan-true-crime/tools/shot_articles.py   # once: clippings/articles/*.png
    python projects/kinahan-true-crime/p09_p10_sons.py            # both (or: p09 / p10)
    python projects/kinahan-true-crime/tools/film_fx.py           # burns on the cuts, FilmMatch over the new end

Each precomp is P04's recipe on the articles: the screenshots as a wall of 3D layers on white paper at different
depths; one camera from far away, canted and rolling on Z, pushing in on the main headline; then quick cuts to
depth-of-field close-ups on the details: headline words, the lines naming them, and their faces in the articles' photos,
each with its own canted angle, drift and rack focus. P01's look, flashing on each cut (film_fx.py adds the burns).

Articles (clippings/articles/, screenshots at 2160x3000):
  olive_2010                 Olive Press, 25 May 2010, "'Godfather' arrested in huge Spain raid" (both sons arrested)
  olive_2026_marbella        Olive Press, 9 Aug 2026, "From Marbella mansions to a Dublin cell" (Daniel)
  inspain_spain_links        InSpain News, 17 Apr 2026, "Daniel Kinahan arrest puts Spain crime links back in focus"
  irishtimes_arrest          Irish Times, 17 Apr 2026, "Cartel leader Daniel Kinahan arrested in Dubai"
  national_arrest            The National, 18 Apr 2026, Daniel's arrest in Dubai
  bellingcat_visas           Bellingcat, 1 Aug 2026, "Welcome to Dubai: Kinahan Cartel's Visas Revealed" (Christopher Jr)
  irishtimes_dubai_crumble   Irish Times, 18 May 2024, "The Kinahans in Dubai: Is their empire beginning to crumble?"
  irishtimes_palm_jumeirah   Irish Times, 9 Mar 2024, "In pursuit of the Kinahans: from Oliver Bond flats to Palm Jumeirah"
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
MAIN = 1
SW, SH = 2160, 3000            # screenshot size
WALL_W = 1000                  # each article's width on the wall (world px)
PUSH_LEN, CU_LEN = 36 / 30, 17 / 30   # whole frames, so the precomps butt up with no gap
A = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2), (-12, -8, -4), (16, 4, 3),
     (-18, 10, 2), (12, -6, -3)]
DIRS = [(1, 0), (-0.71, -0.71), (0, 1), (-1, 0), (0.71, -0.71), (-0.71, 0.71), (0.71, 0.71), (0, -1)]
# each precomp: name, the comp it follows in the main comp, the wall (article, x, y, z; the first is the push target),
# the push (target point in that article's px, start / end distance, start / end roll), and the close-ups
# (article, point in its px, detail width in its px that fills the frame)
PRECOMPS = {
    "p09": {"name": "P09 daniel", "after": "P08 family tree",
            "wall": [("olive_2026_marbella", 540, 960, 0), ("olive_2010", -560, 700, 80),
                     ("irishtimes_arrest", 1640, 760, -60), ("inspain_spain_links", -500, 2100, -90),
                     ("national_arrest", 1600, 2050, 50)],
            "push": ((1080, 1200), 3400, 1500, -12, -5),
            "close": [("olive_2026_marbella", (1080, 1386), 1250),   # DANIEL KINAHAN
                      ("olive_2026_marbella", (540, 2220), 900),     # his face, halftone
                      ("olive_2026_marbella", (1080, 858), 1300),    # FROM MARBELLA MANSIONS
                      ("olive_2010", (1080, 990), 950),              # HUGE SPAIN RAID
                      ("olive_2010", (780, 1782), 820),              # "his two sons Christy Jr and Daniel"
                      ("inspain_spain_links", (750, 1440), 1100),    # Guardia Civil
                      ("irishtimes_arrest", (1056, 420), 1500),      # arrested in Dubai
                      ("irishtimes_arrest", (720, 1140), 520),       # his face
                      ("national_arrest", (900, 450), 560)]},        # his face, the MGM cap
    "p10": {"name": "P10 christy jr", "after": "P09 daniel",
            "wall": [("bellingcat_visas", 540, 960, 0), ("olive_2010", -560, 760, 70),
                     ("irishtimes_dubai_crumble", 1640, 700, -70), ("irishtimes_palm_jumeirah", -480, 2080, -50),
                     ("olive_2026_marbella", 1620, 2060, 90)],
            "push": ((1100, 600), 3400, 1500, 12, 5),
            "close": [("bellingcat_visas", (1332, 108), 1500),       # Welcome to Dubai
                      ("bellingcat_visas", (900, 840), 520),         # his face
                      ("bellingcat_visas", (1740, 1680), 760),       # "Christopher Kinahan Jr"
                      ("olive_2010", (780, 1782), 820),              # "his two sons Christy Jr and Daniel"
                      ("olive_2010", (1080, 990), 950),              # HUGE SPAIN RAID
                      ("irishtimes_dubai_crumble", (900, 420), 1600),  # The Kinahans in Dubai
                      ("irishtimes_dubai_crumble", (1140, 1200), 420),  # his face
                      ("irishtimes_palm_jumeirah", (1440, 1200), 700),  # Dubai on the map
                      ("irishtimes_palm_jumeirah", (1080, 300), 1500)]}}  # In pursuit of the Kinahans


def off(yaw, pit):
    y, p = math.radians(yaw), math.radians(pit)
    return math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_{tag}.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def build(key):
    P = PRECOMPS[key]
    name = P["name"]
    sc = WALL_W / SW
    for k, *_ in P["wall"]:   # import (one by one, checked)
        item = f"art_{k}.png"
        if cli('exec', 'project.usage', json.dumps({"items": [item]})).returncode:
            cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/clippings/articles/{k}.png"]}))
            cli('exec', 'project.rename', json.dumps({"item": f"{k}.png", "name": item}))
        if cli('exec', 'project.usage', json.dumps({"items": [item]})).returncode:
            sys.exit(f"not imported: {item}")
    dur = round(PUSH_LEN + CU_LEN * len(P["close"]), 4)
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': name})).stdout or '{}')
    if 'layers' in info:
        st = [{"id": "comp.open", "params": {"comp": name}},
              {"id": "comp.settings", "params": {"comp": name, "duration": dur}}]
        if info['layers']:
            st.append({"id": "edit.clear", "params": {"layers": [l['id'] for l in info['layers']]}})
    else:
        st = [{"id": "comp.new", "params": {"name": name, "width": 1080, "height": 1920, "frameRate": 30, "duration": dur,
                                            "background": [1, 1, 1], "open": True}}]
    st += [{"id": "layer.newSolid", "params": {"name": "paper", "color": "#ffffff", "width": 1080, "height": 1920}},
           {"id": "prop.set", "params": {"layer": "paper", "path": "transform/scale", "value": [600, 600]}}]
    wall = {}
    for k, x, y, z in P["wall"]:
        item = f"art_{k}.png"
        st += [{"id": "layer.addItem", "params": {"item": item, "index": 1}},
               {"id": "layer.arrange", "params": {"layers": [item], "to": "front"}},
               {"id": "layer.setSwitch", "params": {"layers": [item], "switch": "threeD", "value": True}},
               {"id": "layer.setSwitch", "params": {"layers": [item], "switch": "motionBlur", "value": False}},
               {"id": "layer.timing", "params": {"layers": [item], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [item], "out": dur}},
               {"id": "prop.set", "params": {"layer": item, "path": "transform/position", "value": [x, y, z]}},
               {"id": "prop.set", "params": {"layer": item, "path": "transform/scale", "value": [sc * 100] * 3}}]
        wall[k] = (x, y, z)

    def world(k, px, py):
        x, y, z = wall[k]
        return x + (px - SW / 2) * sc, y + (py - SH / 2) * sc, z
    cams = []
    (tpx, tpy), d0, d1, r0, r1 = P["push"]
    tx, ty, tz = world(P["wall"][0][0], tpx, tpy)
    e = (f"// From far away, canted and rolling {r0} -> {r1} on Z, pushing in on the main headline ({d0} -> {d1}), "
         f"exponential ease-out.\nvar u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),"
         f"p=(1-Math.pow(2,-6*u))/(1-Math.pow(2,-6)),d={d0}+({d1 - d0})*p,x={tx:.1f},y={ty:.1f},z={tz};")
    cams.append(("cam_push", 0.0, PUSH_LEN, e, off(12 if r0 < 0 else -12, -8), f"{r0}+({r1 - r0})*p", 40))
    t = PUSH_LEN
    for i, (k, (px, py), dw) in enumerate(P["close"]):
        wx, wy, z = world(k, px, py)
        d = 1500 * dw * sc / 1080
        yaw, pit, roll = A[i % len(A)]
        dx, dy = DIRS[i % len(DIRS)]
        v = 0.12 * d
        e = (f"// {k} close-up: own canted angle, depth of field, drifting ({dx},{dy}).\n"
             f"var u=(time-inPoint)-0.5*(outPoint-inPoint),d={d:.1f},x={wx:.1f}+({dx})*{v:.1f}*u,y={wy:.1f}+({dy})*{v:.1f}*u,z={z};")
        cams.append((f"cu{i + 1:02d}_{k}", t, t + CU_LEN, e, off(yaw, pit), f"{roll}", 70))
        t += CU_LEN
    for n, a0, a1, e, (ox, oy, oz), rot, ap in cams:
        st += [{"id": "layer.newCamera", "params": {"name": n, "type": "twoNode", "zoom": 1500, "dof": True,
                                                    "focusDistance": 1000, "aperture": ap,
                                                    "position": [540, 960, -1500], "poi": [540, 960, 0]}},
               {"id": "layer.arrange", "params": {"layers": [n], "to": "front"}},
               {"id": "layer.timing", "params": {"layers": [n], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [n], "out": round(min(a1, dur), 4)}},
               {"id": "layer.timing", "params": {"layers": [n], "in": round(a0, 4)}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/poi", "expression": e + "[x,y,z]"}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/position", "expression":
                   e + f"[x+d*({ox:.4f}),y+d*({oy:.4f}),z+d*({oz:.4f})]"}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/rotation", "expression": e + rot}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "cameraOptions/focusDistance", "expression":
                   e + "var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);"
                       "inPoint<0.01?d:d*(1.6-0.6*q)"}}]
    cuts = ",".join(f"{c[1]:.4f}" for c in cams[1:])
    st += [{"id": "comp.open", "params": {"comp": 3589}}, {"id": "edit.copy", "params": {"layers": ["look"]}},
           {"id": "comp.open", "params": {"comp": name}}, {"id": "edit.paste", "params": {}},
           {"id": "layer.arrange", "params": {"layers": ["look"], "to": "front"}},
           {"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression":
               "// Base -0.4 (P01's look), exposure flash on every camera cut (+0.35 over 2 frames).\n"
               f"var cuts=[{cuts}],f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.067;if(u>=0&&u<1)f=0.35*(1-u)*(1-u)}}-0.4+f"}},
           {"id": "file.save", "params": {}}]
    # into the main comp after the comp it follows, the finishing layers stretched to the new end
    main = json.loads(cli('exec', 'comp.info', json.dumps({'comp': MAIN})).stdout)
    prev = next(l for l in main['layers'] if l['name'] == P["after"])
    t0 = round(prev['out'], 4)
    end = round(t0 + dur, 4)
    st += [{"id": "comp.open", "params": {"comp": MAIN}}]
    if not any(l['name'] == name for l in main['layers']):
        st += [{"id": "layer.addItem", "params": {"item": name, "time": t0, "in": t0}},
               {"id": "layer.arrange", "params": {"layers": [name], "above": P["after"], "to": "forward"}}]
    st += [{"id": "layer.timing", "params": {"layers": [name], "start": t0}},
           {"id": "layer.timing", "params": {"layers": [name], "in": t0}},
           {"id": "layer.timing", "params": {"layers": [name], "out": end}}]
    total = max(end, max(l['out'] for l in main['layers'] if l['name'] not in ("FilmMatch", "halation", "OLED drive", "OLED subpixels")))
    st.append({"id": "comp.settings", "params": {"comp": MAIN, "duration": round(total, 4)}})
    for l in main['layers']:
        if l['name'] in ("FilmMatch", "halation", "OLED drive", "OLED subpixels"):
            st.append({"id": "layer.timing", "params": {"layers": [l['name']], "out": round(total, 4)}})
    st.append({"id": "file.save", "params": {}})
    run(st, key)
    print(f"{name} {dur} s at {t0}-{end} s in the main comp")


if __name__ == '__main__':
    for k in (sys.argv[1:] or ["p09", "p10"]):
        build(k)
