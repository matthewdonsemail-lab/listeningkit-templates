"""P03 "card cuts": P01's treatment on P02's Google Maps cards (matt, 2026-11-30: "like the first precomp but instead it's
these here"). Starts where P02 ends (6:00). Run after p02_cards.py, which builds the card comps.

    python projects/kinahan-true-crime/p03_cards.py

- One card on screen at a time, all at the same spot (match cuts: every name lands in the same place, as P01's
  headlines with CHRISTY KINAHAN).
- P01's highlighter: a yellow (#ffe600) Multiply 3D solid on each card's name, sweeping on at the start of its name shot.
- Angled depth-of-field cameras per card: the map pin, the name (with the highlight), the whole card; each racks focus
  in from soft at the cut and drifts its own way. Fast -> slow -> fast, the last card pulls back.
- P01's look layer copied in, flashing on every cut; the Google screen far behind, dimmed, for continuity.
Rebuilds P03's layers each run and puts P03 in the main comp after P02.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
P03 = "P03 card cuts"
MAIN = 1
P02_LEN = 5.4667          # matt: P02 ends on its 0:00:05:13 (frame 163 is its last frame in the main comp)
P03_IN = 9.2333 + P02_LEN  # after P01 (9.2333) and P02
F = 1 / 30
TITLE_W = {"hyatt": 594.1, "aurea": 332.0, "dubai": 139.0, "tehuelche": 618.3, "lancet": 374.5, "trickyricky": 252.9,
           "hongkong": 208.4}
HL_COLOR, HL_Y, HL_H, HL_PAD = "#ffe600", 447, 58, 12
CARD_C = (450, 360)        # card comp centre
AT = (540, 960)            # every card's centre in P03 (the match-cut spot)
# map pin in card-comp px (crop px x 0.75: the 1200x506 map crop is scaled to 900 wide at the top of the card);
# Dubai, Lancet and Hong Kong have no single pin, so their map centre
PIN = {"hyatt": (266, 160), "aurea": (266, 160), "tehuelche": (268, 160), "trickyricky": (266, 160),
       "dubai": (450, 190), "lancet": (450, 190), "hongkong": (450, 190)}
# (card, [(shot, seconds)]): fast at the start, slower in the middle, fast again, the last card held and pulled back
PLAN = [("hyatt", [("wide", 0.2), ("pin", 0.13), ("name", 0.4)]),
        ("aurea", [("wide", 0.2), ("pin", 0.13), ("name", 0.4)]),
        ("dubai", [("wide", 0.3), ("pin", 0.2), ("name", 0.4)]),
        ("tehuelche", [("wide", 0.3), ("pin", 0.2), ("name", 0.4)]),
        ("lancet", [("wide", 0.27), ("pin", 0.17), ("name", 0.36)]),
        ("trickyricky", [("pin", 0.13), ("name", 0.47)]),
        ("hongkong", [("pin", 0.17)])]   # matt: end on s18 (the _19 name and _20 pull-back are gone)
# matt: every shot a little longer
DUR_SCALE = 1.25
PLAN = [(k, [(sh, round(sl * DUR_SCALE, 3)) for sh, sl in shots]) for k, shots in PLAN]
# per shot type: distance (None = sized to the name), aperture, drift px/s
SHOT = {"wide": (1437, 30, 60), "pin": (480, 90, 100), "name": (None, 60, 80), "pullback": (900, 30, 0)}
# camera angles (yaw, pitch, roll), cycled, as P01's; drift directions, cycled
A = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2), (-12, -8, -2), (6, 16, 1),
     (-18, 4, 3), (16, -14, -4)]
DIRS = [(1, 0), (-0.71, -0.71), (0, 1), (-1, 0), (0.71, -0.71), (-0.71, 0.71)]


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p03.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def off(yaw, pit, d):
    y, p = math.radians(yaw), math.radians(pit)
    return d * math.sin(y) * math.cos(p), d * math.sin(p), -d * math.cos(y) * math.cos(p)


def world(local):
    return AT[0] - CARD_C[0] + local[0], AT[1] - CARD_C[1] + local[1]


PHOTO_SIZE = {k: {"a": (640, 350), "b": (360, 290), "c": (300, 260), "d": (460, 190), "e": (420, 190),
                  "f": (300, 170)} for k in ("hyatt", "aurea", "dubai", "tehuelche", "trickyricky",
                                                                 "hongkong")}   # Lancet has no photo
BORDER, RADIUS = 14, 22
# photos round each card, filling the white space (world x, y, z, scale %, crop, roll deg): above the card (y < 600),
# below it (y > 1320) and peeking in at the sides, from just in front of the card (z -120) to near the lens (z -600)
PH_SCALE = 1.6   # photos bigger so they fill more of the white (matt: it should be way more)
SLOTS = [(250, 360, -200, 55, "a", -4), (760, 290, -380, 50, "d", 3), (960, 540, -120, 55, "f", 6),
         (110, 660, -480, 45, "c", -6), (290, 1490, -300, 55, "e", 4), (790, 1570, -160, 70, "b", -3),
         (540, 1780, -520, 40, "a", 2), (970, 1310, -420, 50, "c", -5), (80, 1250, -260, 55, "f", 5),
         (520, 150, -560, 40, "e", -2)]
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")


def build_photos():
    """One comp per place photo (media/photo_<card>_<a|b>.png from tools/crop_place_photos.py): a white rounded border
    with the photo inside, its corners rounded by a mask. Deleted and remade each run."""
    names = [f"photo_{k}_{ab}" for k in PHOTO_SIZE for ab in PHOTO_SIZE[k]]
    for n in names:   # clear old comps and footage, including " 2" duplicates left by failed runs
        for it in (n, n + " 2", n + ".png", n + ".png 2"):
            for _ in range(3):
                if cli('exec', 'project.delete', json.dumps({"items": [it]})).returncode:
                    break
    # imports go in a pass of their own and are checked: in the same batch as the comps, some weren't ready yet
    for n in names:
        cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/{n}.png"]}))
    missing = [n for n in names if cli('exec', 'project.usage', json.dumps({"items": [n + ".png"]})).returncode]
    for n in missing:
        cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/{n}.png"]}))
    missing = [n for n in names if cli('exec', 'project.usage', json.dumps({"items": [n + ".png"]})).returncode]
    if missing:
        sys.exit("photos not imported: " + ", ".join(missing))
    st = []
    for k, sizes in PHOTO_SIZE.items():
        for ab, (w, h) in sizes.items():
            n = f"photo_{k}_{ab}"
            W, H = w + 2 * BORDER, h + 2 * BORDER
            st += [{"id": "comp.new", "params": {"name": n, "width": W, "height": H, "frameRate": 30, "duration": 12,
                                                 "background": [1, 1, 1], "open": True}},
                   {"id": "layer.newShape", "params": {"kind": "rounded", "name": "border", "size": [W, H], "fill": "#ffffff",
                                                       "position": [W / 2, H / 2]}},
                   {"id": "layer.addItem", "params": {"item": n + ".png", "position": [W / 2, H / 2]}},
                   {"id": "layer.addMask", "params": {"layer": n + ".png", "shape": "rounded", "rect": [0, 0, w, h],
                                                      "roundness": RADIUS - 6}}]
    run(st)


# P02 (matt): the place photos also pop up round the cards there. Each is parented to its card (so it slides and yaws
# with it), placed in the card's own px (900x720), a little in front of it: (x, y, z, scale % of the card, crop, roll)
P02 = "P02 google search"
P02_SLOTS = [(-260, 80, -80, 100, "d", -6), (1180, 240, -140, 90, "f", 5), (240, 930, -60, 105, "e", 4),
             (820, -200, -110, 95, "c", -4)]   # outside the card's edges so the text stays clear


def place_p02_photos():
    import importlib.util
    spec = importlib.util.spec_from_file_location("p02_cards", os.path.join(HERE, "p02_cards.py"))
    p2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p2)
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P02})).stdout)
    st = [{"id": "comp.open", "params": {"comp": P02}}]
    old = [l['id'] for l in info['layers'] if l['name'].startswith('p2ph_')]
    if old:
        st.append({"id": "edit.clear", "params": {"layers": old}})
    for key in PHOTO_SIZE:
        T = p2.PLACE[key][4]
        for si, (x, y, z, sc, ab, rz) in enumerate(P02_SLOTS):
            item, ph, tp = f"photo_{key}_{ab}", f"p2ph_{key}_{si + 1}", T + 0.08 + 0.03 * si
            st += [{"id": "layer.addItem", "params": {"item": item, "index": 1}},
                   {"id": "layer.rename", "params": {"layer": item, "name": ph}},
                   {"id": "layer.setSwitch", "params": {"layers": [ph], "switch": "threeD", "value": True}},
                   {"id": "layer.setSwitch", "params": {"layers": [ph], "switch": "collapse", "value": True}},
                   {"id": "layer.setParent", "params": {"layers": [ph], "parent": f"card_{key}", "compensate": False}},
                   {"id": "prop.set", "params": {"layer": ph, "path": "transform/position", "value": [x, y, z]}},
                   {"id": "prop.set", "params": {"layer": ph, "path": "transform/rotation", "value": rz}},
                   {"id": "prop.setExpression", "params": {"layer": ph, "path": "transform/scale", "expression":
                       f"// Pops in just after its card ({tp:.2f} s), fast overshoot, {sc}% of the card.\n"
                       f"var k=time-{tp:.3f},s=k<0?0:{sc}*(1-Math.exp(-28*k)*Math.cos(34*k));[s,s,s]"}},
                   {"id": "layer.timing", "params": {"layers": [ph], "out": 11.5}}]
    st.append({"id": "file.save", "params": {}})
    run(st)


def main():
    dur = round(sum(sum(s for _, s in shots) for _, shots in PLAN), 4)
    build_photos()
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P03})).stdout or '{}')
    st = []
    if 'layers' in info:
        st += [{"id": "comp.open", "params": {"comp": P03}},
               {"id": "edit.clear", "params": {"layers": [l['id'] for l in info['layers']]}},
               {"id": "comp.settings", "params": {"comp": P03, "duration": dur}}]
    else:
        st += [{"id": "comp.new", "params": {"name": P03, "width": 1080, "height": 1920, "frameRate": 30, "duration": dur,
                                             "background": [0, 0, 0], "open": True}}]
    # background: white paper, as P01 (matt: "why is the background of that comp not white?!")
    st += [{"id": "layer.newSolid", "params": {"name": "paper", "color": "#ffffff", "width": 1080, "height": 1920}}]
    t, k, cuts = 0.0, 0, []
    for ci, (key, shots) in enumerate(PLAN):
        span = sum(s for _, s in shots)
        a, b = round(t, 4), round(t + span, 4)
        card, hl = f"card_{key}", f"hl_{key}"
        hw = TITLE_W[key] + 2 * HL_PAD
        # name-shot start (the highlight sweeps on there; on cards without a name shot first it's still in the span)
        names_ = [sh for sh, _ in shots]
        tn = t + sum(s for sh, s in shots[:names_.index("name")]) if "name" in names_ else t + span + 1  # no name shot: never sweeps
        hx, hy = world((40 - HL_PAD, HL_Y))
        st += [{"id": "layer.addItem", "params": {"item": card, "index": 1}},
               {"id": "layer.setSwitch", "params": {"layers": [card], "switch": "threeD", "value": True}},
               {"id": "layer.setSwitch", "params": {"layers": [card], "switch": "collapse", "value": True}},
               {"id": "prop.set", "params": {"layer": card, "path": "transform/position", "value": [AT[0], AT[1], 0]}},
               {"id": "layer.timing", "params": {"layers": [card], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [card], "out": b}},
               {"id": "layer.timing", "params": {"layers": [card], "in": a}},
               # P01's highlighter on the name: its own 3D Multiply solid, a hair in front of the card
               {"id": "layer.newSolid", "params": {"name": hl, "color": HL_COLOR, "width": round(hw), "height": HL_H}},
               {"id": "layer.arrange", "params": {"layers": [hl], "to": "front"}},
               {"id": "layer.setBlendMode", "params": {"layers": [hl], "mode": "Multiply"}},
               {"id": "layer.setSwitch", "params": {"layers": [hl], "switch": "threeD", "value": True}},
               {"id": "prop.set", "params": {"layer": hl, "path": "transform/anchor", "value": [0, HL_H / 2, 0]}},
               {"id": "prop.set", "params": {"layer": hl, "path": "transform/position", "value": [round(hx, 1), round(hy, 1), -1]}},
               {"id": "prop.setExpression", "params": {"layer": hl, "path": "transform/scale", "expression":
                   f"// P01's highlighter: sweeps on left to right over 0.2 s at the start of the name shot ({tn:.2f} s).\n"
                   f"var u=Math.max(0,Math.min(1,(time-{tn + 0.03:.3f})/0.2));u=1-Math.pow(1-u,3);[100*u,100,100]"}},
               {"id": "layer.timing", "params": {"layers": [hl], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [hl], "out": b}},
               {"id": "layer.timing", "params": {"layers": [hl], "in": a}}]
        # matt: the white space round the card filled with rounded, bordered photos of the actual place (way more than
        # two), at different Z in front of it, no shadow; each pops in fast at the cut (quick cuts), a frame or so apart.
        # SLOTS mirror left/right card to card.
        if key in PHOTO_SIZE:
            sg = 1 if ci % 2 == 0 else -1
            for si, (px, py, pz, sc, ab, rz) in enumerate(SLOTS):
                item, ph = f"photo_{key}_{ab}", f"ph_{key}_{si + 1}"
                x = 540 + sg * (px - 540)
                tp = a + 0.025 * si
                sc = round(sc * PH_SCALE)
                st += [{"id": "layer.addItem", "params": {"item": item, "index": 1}},
                       {"id": "layer.rename", "params": {"layer": item, "name": ph}},
                       {"id": "layer.setSwitch", "params": {"layers": [ph], "switch": "threeD", "value": True}},
                       {"id": "layer.setSwitch", "params": {"layers": [ph], "switch": "collapse", "value": True}},
                       {"id": "prop.set", "params": {"layer": ph, "path": "transform/position", "value": [x, py, pz]}},
                       {"id": "prop.set", "params": {"layer": ph, "path": "transform/orientation", "value": [0, sg * rz * 1.5, 0]}},
                       {"id": "prop.set", "params": {"layer": ph, "path": "transform/rotation", "value": sg * rz}},
                       {"id": "prop.setExpression", "params": {"layer": ph, "path": "transform/scale", "expression":
                           f"// Pops in fast at {tp:.3f} s: 0 -> {sc}% with a quick overshoot, settled in ~0.12 s (quick cuts).\n"
                           f"var k=time-{tp:.3f},s=k<0?0:{sc}*(1-Math.exp(-28*k)*Math.cos(34*k));[s,s,s]"}},
                       {"id": "layer.timing", "params": {"layers": [ph], "in": 0}},
                       {"id": "layer.timing", "params": {"layers": [ph], "out": b}},
                       {"id": "layer.timing", "params": {"layers": [ph], "in": a}}]
        for sh, sl in shots:
            s0, s1 = round(t, 4), round(t + sl, 4)
            yaw, pit, roll = A[k % len(A)]
            dx, dy = DIRS[k % len(DIRS)]
            d, ap, v = SHOT[sh]
            if sh == "name":
                cx, cy = world((40 - HL_PAD + hw / 2, HL_Y))
                d = max(1500 * HL_H / 120, 1500 * hw / (1.15 * 1080))
            elif sh == "pin":
                cx, cy = world(PIN[key])
                yaw, pit = yaw * 1.3, pit * 1.3
            else:
                cx, cy = AT
            ox, oy, oz = off(yaw, pit, 1)
            if sh == "pullback":
                e = (f"// {key} pull back: from the card ({d}) to {d * 1.8:.0f}, ease out, as the last shot.\n"
                     f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));u=1-Math.pow(1-u,3);"
                     f"var d={d}+{d * 0.8:.1f}*u,x={cx},y={cy};")
            else:
                e = (f"// {key} {sh}: own angle and distance, drifting ({dx},{dy}) at {v} px/s, centred mid-shot.\n"
                     f"var u=(time-inPoint)-0.5*(outPoint-inPoint),d={d:.1f},x={cx:.1f}+({dx})*{v}*u,y={cy:.1f}+({dy})*{v}*u;")
            n = f"s{k + 1:02d}_{key}_{sh}"
            st += [{"id": "layer.newCamera", "params": {"name": n, "type": "twoNode", "zoom": 1500, "dof": True,
                                                        "focusDistance": round(d), "aperture": ap,
                                                        "position": [540, 960, -1500], "poi": [540, 960, 0]}},
                   {"id": "layer.arrange", "params": {"layers": [n], "to": "front"}},
                   {"id": "layer.timing", "params": {"layers": [n], "in": 0}},
                   {"id": "layer.timing", "params": {"layers": [n], "out": s1}},
                   {"id": "layer.timing", "params": {"layers": [n], "in": s0}},
                   {"id": "prop.set", "params": {"layer": n, "path": "transform/rotation", "value": roll}},
                   {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/poi", "expression": e + "[x,y,0]"}},
                   {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/position", "expression":
                       e + f"[x+d*({ox:.4f}),y+d*({oy:.4f}),d*({oz:.4f})]"}},
                   # rack focus in from soft at the cut, as P01's close-ups
                   {"id": "prop.setExpression", "params": {"layer": n, "path": "cameraOptions/focusDistance", "expression":
                       e + "var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);d*(1.6-0.6*q)"}}]
            if k:
                cuts.append(s0)
            t += sl
            k += 1
    # P01's look, flashing on every cut (+0.35 over 2 frames), base -0.4 as P01 (the cards are white)
    cl = ",".join(f"{c:.4f}" for c in cuts)
    st += [{"id": "comp.open", "params": {"comp": 3589}}, {"id": "edit.copy", "params": {"layers": ["look"]}},
           {"id": "comp.open", "params": {"comp": P03}}, {"id": "edit.paste", "params": {}},
           {"id": "layer.arrange", "params": {"layers": ["look"], "to": "front"}},
           {"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression":
               "// Base -0.4 (P01's look), exposure flash on every camera cut (+0.35 over 2 frames).\n"
               f"var cuts=[{cl}],f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.067;if(u>=0&&u<1)f=0.35*(1-u)*(1-u)}}-0.4+f"}}]
    # into the main comp after P02
    main_info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': MAIN})).stdout)
    if not any(l['name'] == P03 for l in main_info['layers']):
        st += [{"id": "comp.open", "params": {"comp": MAIN}},
               {"id": "layer.addItem", "params": {"item": P03, "time": P03_IN, "in": P03_IN}}]
    st += [{"id": "comp.open", "params": {"comp": MAIN}},
           {"id": "layer.timing", "params": {"layers": ["P02 google search"], "out": round(P03_IN, 4)}},
           # the layer's start (its time offset) moves too, or P03 would play from the wrong point
           {"id": "layer.timing", "params": {"layers": [P03], "start": round(P03_IN, 4)}},
           {"id": "layer.timing", "params": {"layers": [P03], "in": round(P03_IN, 4)}},
           {"id": "layer.timing", "params": {"layers": [P03], "out": round(P03_IN + dur, 4)}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": round(P03_IN + dur, 4)}},
           {"id": "file.save", "params": {}}]
    run(st)
    place_p02_photos()
    print(f"P03 {dur} s, {k} shots, main comp {P03_IN + dur:.2f} s; photos round P02's cards")


if __name__ == '__main__':
    main()
