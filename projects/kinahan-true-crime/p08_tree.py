"""P08 "family tree": Christy Kinahan Sr at the top, his sons Daniel and Christopher Jr under him, as a diagram tree
(matt, 2026-11-30). Goes after P07 at the end of the film.

    uv run --python 3.12 --with "rembg[cpu]" --with pillow python projects/kinahan-true-crime/tools/cutout_sons.py   # once
    python projects/kinahan-true-crime/p08_tree.py
    python projects/kinahan-true-crime/tools/film_fx.py      # FilmMatch / transitions stretched over the new end

- Each person is a card precomp (P05's bust look): a grey -> darker grey gradient, P05's grid fading out at its top and
  bottom, the bust in black and white (Black & White + Levels) fading out at the chest (Linear Wipe). The card comp's
  own bounds mask it square.
- In P08 the cards are 3D, each with a square white border (a white solid just bigger, behind it), joined by white lines
  (dad down to a bar, the bar down to each son). Behind them, the same grey gradient and grid as the cards, further back.
- Opening: the white MTK logo carries over from P07 and fades out; then the tree dissolves in (Block Dissolve, fine
  feathered blocks, not an opacity fade): the dad, the lines, then the sons.
- One camera at a canted 15 degree angle pushing in on the centre of the tree (P05's push), depth of field on the tree.
- P05's halation low, LCD and look; the main comp's FilmMatch, halation and OLED cover it as the rest.
The busts: media/bust_christy.png (P05), media/bust_daniel.png, media/bust_christy_jr.png (tools/cutout_sons.py).
Sources: Daniel, the MTK press photo (clippings/mtk/mtk_photo3.jpg); Christopher Jr, the US State Department reward page.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
P08, MAIN, AFTER = "P08 family tree", 1, "P07 fight"
DUR = 5.0
CW, CH, BORDER = 440, 520, 6           # card size (world px) and its square white border
LINE_W = 6
# people: key, bust file, its size, face centre x in the bust's px, bust width on the card (x card width), card centre
PEOPLE = [("christy", "bust_christy.png", (2164, 2336), 1030, 1.35, (540, 620)),
          ("daniel", "bust_daniel.png", (740, 762), 305, 1.5, (290, 1300)),
          ("christy_jr", "bust_christy_jr.png", (354, 447), 212, 1.05, (790, 1300))]
BAR_Y = 960                            # the horizontal bar of the tree, half way between dad and sons
CENTRE = (540, 960)                    # the tree's centre: the camera's target
LOGO_W, LOGO_OUT = 760, (0.0, 0.5)     # the MTK logo from P07, fading out over these seconds
# dissolve-ins (start, length): dad, lines, sons
IN_DAD, IN_LINES, IN_SONS, IN_LEN = 0.45, 0.85, 1.15, 0.6
D0, D1, ROLL0, ROLL1 = 2500, 1600, -4, 0   # the push: distance and cant, ease-out over the whole shot
ANGLE = 15                                  # matt: canted 15 degrees
GREY_TOP, GREY_BOT = [0.46, 0.46, 0.47, 1], [0.17, 0.17, 0.175, 1]   # matt: grey to darker grey


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p08.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def open_or_new(name, w, h, dur):
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': name})).stdout or '{}')
    if 'layers' in info:
        st = [{"id": "comp.open", "params": {"comp": name}},
              {"id": "comp.settings", "params": {"comp": name, "duration": dur}}]
        if info['layers']:
            st.append({"id": "edit.clear", "params": {"layers": [l['id'] for l in info['layers']]}})
        return st
    return [{"id": "comp.new", "params": {"name": name, "width": w, "height": h, "frameRate": 30, "duration": dur,
                                          "background": [0.1, 0.1, 0.1], "open": True}}]


def gradient(name, w, h):
    """the grey -> darker grey background (linear, top to bottom)"""
    return [{"id": "layer.newSolid", "params": {"name": name, "color": "#333335", "width": w, "height": h}},
            {"id": "effect.apply", "params": {"effect": "Gradient Ramp", "layers": [name]}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/shape", "value": 0}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/start", "value": [0.5, 0.0]}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/startColor", "value": GREY_TOP}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/end", "value": [0.5, 1.0]}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/endColor", "value": GREY_BOT}}]


def grid(name, w, h, cell, feather):
    """P05's grid: light lines, fading out at its own top and bottom (a band mask with a vertical-only feather)"""
    return [{"id": "layer.newSolid", "params": {"name": name, "color": "#2a2a2c", "width": w, "height": h}},
            {"id": "effect.apply", "params": {"effect": "Grid", "layers": [name]}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/sizeFrom", "value": 2}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/width", "value": cell}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/height", "value": cell}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/border", "value": 2.5}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/color", "value": [0.62, 0.62, 0.64, 1]}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/opacity", "value": 60}},
            {"id": "layer.addMask", "params": {"layer": name, "shape": "rect", "rect": [0, h * 0.4, w, h * 0.2]}},
            {"id": "prop.set", "params": {"layer": name, "path": "masks/mask/feather", "value": [0, feather]}}]


def dissolve_in(layer, t0):
    """Block Dissolve in (fine soft blocks), not an opacity fade"""
    return [{"id": "effect.apply", "params": {"effect": "Block Dissolve", "layers": [layer]}},
            {"id": "prop.set", "params": {"layer": layer, "path": "effects/#1/blockWidth", "value": 6}},
            {"id": "prop.set", "params": {"layer": layer, "path": "effects/#1/blockHeight", "value": 6}},
            {"id": "prop.set", "params": {"layer": layer, "path": "effects/#1/feather", "value": 8}},
            {"id": "prop.setExpression", "params": {"layer": layer, "path": "effects/#1/completion", "expression":
                f"// Dissolves in from {t0} s over {IN_LEN} s.\n"
                f"var u=Math.max(0,Math.min(1,(time-{t0})/{IN_LEN}));100*(1-u*u*(3-2*u))"}}]


def main():
    for _, f, *_ in PEOPLE:
        if cli('exec', 'project.usage', json.dumps({"items": [f]})).returncode:
            cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/{f}"]}))
    missing = [f for _, f, *_ in PEOPLE if cli('exec', 'project.usage', json.dumps({"items": [f]})).returncode]
    if missing:
        sys.exit("not imported: " + ", ".join(missing))
    st = []
    # the cards
    for key, f, (bw, bh), fx, wf, _ in PEOPLE:
        card = f"P08 card {key}"
        s = CW * wf / bw * 100
        bx = CW / 2 + (bw / 2 - fx) * s / 100
        by = CH - bh * s / 100 / 2 + 30          # the bust stands on the card's bottom edge
        st += open_or_new(card, CW, CH, DUR)
        st += gradient("bg", CW, CH)
        st += grid("grid", CW, CH, 110, 200)
        st += [{"id": "layer.addItem", "params": {"item": f, "index": 1}},
               {"id": "layer.rename", "params": {"layer": f, "name": "bust"}},
               {"id": "layer.arrange", "params": {"layers": ["bust"], "to": "front"}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "transform/position", "value": [round(bx, 1), round(by, 1)]}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "transform/scale", "value": [round(s, 3)] * 2}},
               {"id": "effect.apply", "params": {"effect": "Black & White", "layers": ["bust"]}},
               {"id": "effect.apply", "params": {"effect": "Levels", "layers": ["bust"]}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#2/inBlack", "value": 0.08}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#2/inWhite", "value": 0.88}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#2/gamma", "value": 0.9}},
               {"id": "effect.apply", "params": {"effect": "Linear Wipe", "layers": ["bust"]}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#3/completion", "value": 12}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#3/angle", "value": 0}},
               {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#3/feather", "value": 140}},
               {"id": "file.save", "params": {}}]
    # P08 itself
    st += open_or_new(P08, 1080, 1920, DUR)
    st += gradient("bg", 1080, 1920)
    st += [{"id": "layer.setSwitch", "params": {"layers": ["bg"], "switch": "threeD", "value": True}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "transform/position", "value": [540, 960, 400]}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "transform/scale", "value": [300, 300, 100]}}]
    st += grid("grid", 1080, 1920, 220, 520)
    st += [{"id": "layer.arrange", "params": {"layers": ["grid"], "to": "front"}},
           {"id": "layer.setSwitch", "params": {"layers": ["grid"], "switch": "threeD", "value": True}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "transform/position", "value": [540, 960, 300]}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "transform/scale", "value": [260, 260, 100]}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "masks/mask/feather", "value": [0, 700]}}]
    # the white lines: dad down to the bar, the bar, the bar down to each son
    (_, _, _, _, _, (dx, dy)) = PEOPLE[0]
    sons = [p[5] for p in PEOPLE[1:]]
    xs = [x for x, _ in sons]
    segs = [("line dad", dx, (dy + CH / 2 + BAR_Y) / 2, LINE_W, BAR_Y - dy - CH / 2),
            ("line bar", (min(xs) + max(xs)) / 2, BAR_Y, max(xs) - min(xs) + LINE_W, LINE_W)]
    segs += [(f"line {PEOPLE[i + 1][0]}", x, (BAR_Y + y - CH / 2) / 2, LINE_W, y - CH / 2 - BAR_Y) for i, (x, y) in enumerate(sons)]
    for n, x, y, w, h in segs:
        st += [{"id": "layer.newSolid", "params": {"name": n, "color": "#ffffff", "width": max(2, round(w)), "height": max(2, round(h))}},
               {"id": "layer.arrange", "params": {"layers": [n], "to": "front"}},
               {"id": "layer.setSwitch", "params": {"layers": [n], "switch": "threeD", "value": True}},
               {"id": "prop.set", "params": {"layer": n, "path": "transform/position", "value": [round(x, 1), round(y, 1), 1]}}]
        st += dissolve_in(n, IN_LINES)
    # the cards, each with its square white border behind it
    for i, (key, *_r, (x, y)) in enumerate(PEOPLE):
        card, bd = f"P08 card {key}", f"border {key}"
        t0 = IN_DAD if i == 0 else IN_SONS + 0.12 * (i - 1)
        st += [{"id": "layer.newSolid", "params": {"name": bd, "color": "#ffffff", "width": CW + 2 * BORDER, "height": CH + 2 * BORDER}},
               {"id": "layer.arrange", "params": {"layers": [bd], "to": "front"}},
               {"id": "layer.setSwitch", "params": {"layers": [bd], "switch": "threeD", "value": True}},
               {"id": "prop.set", "params": {"layer": bd, "path": "transform/position", "value": [x, y, 1]}}]
        st += dissolve_in(bd, t0)
        st += [{"id": "layer.addItem", "params": {"item": card, "index": 1}},
               {"id": "layer.arrange", "params": {"layers": [card], "to": "front"}},
               {"id": "layer.setSwitch", "params": {"layers": [card], "switch": "threeD", "value": True}},
               {"id": "layer.timing", "params": {"layers": [card], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [card], "out": DUR}},
               {"id": "prop.set", "params": {"layer": card, "path": "transform/position", "value": [x, y, 0]}}]
        st += dissolve_in(card, t0)
    # the MTK logo carrying over from P07, fading out
    a, b = LOGO_OUT
    st += [{"id": "layer.addItem", "params": {"item": "mtk_global.png", "index": 1}},
           {"id": "layer.rename", "params": {"layer": "mtk_global.png", "name": "MTK logo"}},
           {"id": "layer.arrange", "params": {"layers": ["MTK logo"], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo"], "out": round(b + 0.05, 4)}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "transform/position", "value": [540, 960]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "transform/scale", "value": [LOGO_W / 1329 * 100] * 2}},
           {"id": "effect.apply", "params": {"effect": "Tint", "layers": ["MTK logo"]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "effects/#1/black", "value": [1, 1, 1, 1]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "effects/#1/white", "value": [1, 1, 1, 1]}},
           {"id": "prop.setExpression", "params": {"layer": "MTK logo", "path": "transform/opacity", "expression":
               f"// The MTK logo from P07 fading out ({a}-{b} s).\nvar u=Math.max(0,Math.min(1,(time-{a})/{b - a}));100*(1-u)"}}]
    # the camera: canted 15 degrees, pushing in on the tree's centre
    cx, cy = CENTRE
    sy, cyy = math.sin(math.radians(ANGLE)), math.cos(math.radians(ANGLE))
    e = (f"// Push from {D0} to {D1} on the tree's centre at a 15 degree angle, ease-out over the whole shot, cant easing out.\n"
         f"var u=Math.max(0,Math.min(1,time/{DUR})),p=1-Math.pow(1-u,2.2),d={D0}+({D1 - D0})*p;")
    st += [{"id": "layer.newCamera", "params": {"name": "cam_push", "type": "twoNode", "zoom": 1500, "dof": True,
                                                "focusDistance": D0, "aperture": 40,
                                                "position": [cx, cy, -D0], "poi": [cx, cy, 0]}},
           {"id": "layer.arrange", "params": {"layers": ["cam_push"], "to": "front"}},
           {"id": "prop.set", "params": {"layer": "cam_push", "path": "transform/poi", "value": [cx, cy, 0]}},
           {"id": "prop.setExpression", "params": {"layer": "cam_push", "path": "transform/position", "expression":
               e + f"[{cx}+{sy:.4f}*d,{cy}-0.04*d,-{cyy:.4f}*d]"}},
           {"id": "prop.setExpression", "params": {"layer": "cam_push", "path": "transform/rotation", "expression":
               e + f"{ROLL0}+({ROLL1 - ROLL0})*p"}},
           {"id": "prop.setExpression", "params": {"layer": "cam_push", "path": "cameraOptions/focusDistance", "expression": e + "d"}},
           # P05's halation low, LCD and look
           {"id": "layer.newAdjustment", "params": {"name": "halation low"}},
           {"id": "layer.arrange", "params": {"layers": ["halation low"], "to": "front"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["halation low"]}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/threshold", "value": 22}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/radius", "value": 140}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/intensity", "value": 2.2}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/glowOperation", "value": 3}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/colors", "value": 1}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/colorA", "value": [1.0, 0.55, 0.28, 1]}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/colorB", "value": [0.9, 0.22, 0.1, 1]}},
           {"id": "layer.addMask", "params": {"layer": "halation low", "shape": "rect", "rect": [0, 1150, 1080, 900]}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "masks/mask/feather", "value": [0, 600]}},
           {"id": "layer.addItem", "params": {"item": "oled_mask_global_1080x1920.png", "index": 1, "position": [540, 960]}},
           {"id": "layer.rename", "params": {"layer": "oled_mask_global_1080x1920.png", "name": "lcd"}},
           {"id": "layer.arrange", "params": {"layers": ["lcd"], "to": "front"}},
           {"id": "layer.setBlendMode", "params": {"layers": ["lcd"], "mode": "Multiply"}},
           {"id": "layer.newAdjustment", "params": {"name": "lcd drive"}},
           {"id": "layer.arrange", "params": {"layers": ["lcd drive"], "to": "front"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["lcd drive"]}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/threshold", "value": 60}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/radius", "value": 5}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/intensity", "value": 0.6}},
           {"id": "comp.open", "params": {"comp": 3589}}, {"id": "edit.copy", "params": {"layers": ["look"]}},
           {"id": "comp.open", "params": {"comp": P08}}, {"id": "edit.paste", "params": {}},
           {"id": "layer.arrange", "params": {"layers": ["look"], "to": "front"}},
           {"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression":
               "// Steady (no cuts), a little lighter than P05 so the greys read.\n-0.15"}}]
    # into the main comp after P07, the finishing layers stretched to the new end
    main = json.loads(cli('exec', 'comp.info', json.dumps({'comp': MAIN})).stdout)
    prev = next(l for l in main['layers'] if l['name'] == AFTER)
    t0 = round(prev['out'], 4)
    end = round(t0 + DUR, 4)
    st += [{"id": "comp.open", "params": {"comp": MAIN}}]
    if not any(l['name'] == P08 for l in main['layers']):
        st += [{"id": "layer.addItem", "params": {"item": P08, "time": t0, "in": t0}},
               {"id": "layer.arrange", "params": {"layers": [P08], "above": AFTER, "to": "forward"}}]
    st += [{"id": "layer.timing", "params": {"layers": [P08], "start": t0}},
           {"id": "layer.timing", "params": {"layers": [P08], "in": t0}},
           {"id": "layer.timing", "params": {"layers": [P08], "out": end}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": end}}]
    for l in main['layers']:
        if l['name'] in ("FilmMatch", "halation", "OLED drive", "OLED subpixels"):
            st.append({"id": "layer.timing", "params": {"layers": [l['name']], "out": end}})
    st.append({"id": "file.save", "params": {}})
    run(st)
    print(f"P08 {DUR} s at {t0}-{end} s in the main comp")


if __name__ == '__main__':
    main()
