"""P05 "bust": Christy Kinahan Sr, head and shoulders, in black and white on a dark grey background, with a slow
push-in (matt, 2026-11-30). Goes after P04 at the end of the film.

    python projects/kinahan-true-crime/tools/cutout_bust.py     # once: media/bust_christy.png
    python projects/kinahan-true-crime/p05_bust.py

- `bg`: dark grey solid (#2a2a2c), with a soft lighter radial behind the head (Gradient Ramp) so the bust separates.
- `bust`: the cutout as a 3D layer; Black & White + Levels (crushed blacks, bright whites) on the layer, so it stays
  editable; a little in front of the background.
- `cam_push`: one camera, slow push from a mid shot to a close shot on his face (ease-out over the whole shot), with a
  gentle depth of field on the face; a slight cant easing out.
- P01's look layer copied in (steady, no cuts). P05 goes in the main comp after P04; the finishing layers are
  stretched to the new end. Rerunning rebuilds P05.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
P05, MAIN = "P05 bust", 1
DUR = 4.0
BUST_W, BUST_H = 2164, 2336
BUST_SCALE = 62            # % : about 1340 px wide in the 1080 frame at rest, shoulders off the edges
FACE = (1030, 760)         # his face centre in the cutout's px
D0, D1 = 1900, 1150        # push: mid shot -> close on the face
ROLL0, ROLL1 = -3, 0
ANGLE = 15         # matt: a 15 degree angled push
GRID_Z = 300       # grid depth: behind the bust, in front of the bg solid at z 400 (parallax)


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p05.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def main():
    if cli('exec', 'project.usage', json.dumps({"items": ["bust_christy.png"]})).returncode:
        cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/bust_christy.png"]}))
    else:
        cli('exec', 'file.reloadFootage', json.dumps({"item": "bust_christy.png"}))
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P05})).stdout or '{}')
    if 'layers' in info:
        st = [{"id": "comp.open", "params": {"comp": P05}},
              {"id": "edit.clear", "params": {"layers": [l['id'] for l in info['layers']]}},
              {"id": "comp.settings", "params": {"comp": P05, "duration": DUR}}]
    else:
        st = [{"id": "comp.new", "params": {"name": P05, "width": 1080, "height": 1920, "frameRate": 30, "duration": DUR,
                                            "background": [0.165, 0.165, 0.172], "open": True}}]
    # (Gradient Ramp start / end are 0-1 fractions of the layer, not px)
    # bust placed so its face sits at the frame centre's x, a little above centre
    bx = 540 + (BUST_W / 2 - FACE[0]) * BUST_SCALE / 100
    by = 960 + 260 + (BUST_H / 2 - FACE[1]) * BUST_SCALE / 100
    fx, fy = 540, 960 + 260
    st += [{"id": "layer.newSolid", "params": {"name": "bg", "color": "#2a2a2c", "width": 1080, "height": 1920}},
           {"id": "effect.apply", "params": {"effect": "Gradient Ramp", "layers": ["bg"]}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "effects/#1/shape", "value": 1}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "effects/#1/start", "value": [0.5, 0.5]}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "effects/#1/startColor", "value": [0.17, 0.17, 0.18, 1]}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "effects/#1/end", "value": [1.05, 1.0]}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "effects/#1/endColor", "value": [0.06, 0.06, 0.065, 1]}},
           {"id": "layer.setSwitch", "params": {"layers": ["bg"], "switch": "threeD", "value": True}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "transform/position", "value": [540, 960, 400]}},
           {"id": "prop.set", "params": {"layer": "bg", "path": "transform/scale", "value": [260, 260, 100]}},
           # matt: a grid behind him that scales with parallax as the camera pushes (it sits far behind the bust, so it
           # grows slower than he does). A solid with the Grid effect, 3D at z GRID_Z, light lines.
           {"id": "layer.newSolid", "params": {"name": "grid", "color": "#2a2a2c", "width": 1080, "height": 1920}},
           {"id": "effect.apply", "params": {"effect": "Grid", "layers": ["grid"]}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "effects/#1/sizeFrom", "value": 2}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "effects/#1/width", "value": 220}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "effects/#1/height", "value": 220}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "effects/#1/border", "value": 2.5}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "effects/#1/color", "value": [0.62, 0.62, 0.64, 1]}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "effects/#1/opacity", "value": 70}},
           {"id": "layer.setSwitch", "params": {"layers": ["grid"], "switch": "threeD", "value": True}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "transform/position", "value": [540, 960, GRID_Z]}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "transform/scale", "value": [230, 230, 100]}},
           # matt: the grid itself fades out at the top and at the bottom (not a gradient over him): a band mask with a
           # vertical-only feather (layer px; the layer is at 230%, so the camera sees about y 350-1570 of it). Squares big (220 px cells) so only a few show.
           {"id": "layer.addMask", "params": {"layer": "grid", "shape": "rect", "rect": [0, 880, 1080, 400]}},
           {"id": "prop.set", "params": {"layer": "grid", "path": "masks/mask/feather", "value": [0, 520]}},
           {"id": "layer.addItem", "params": {"item": "bust_christy.png", "index": 1}},
           {"id": "layer.rename", "params": {"layer": "bust_christy.png", "name": "bust"}},
           {"id": "layer.setSwitch", "params": {"layers": ["bust"], "switch": "threeD", "value": True}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "transform/position", "value": [round(bx, 1), round(by, 1), 0]}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "transform/scale", "value": [BUST_SCALE] * 3}},
           {"id": "effect.apply", "params": {"effect": "Black & White", "layers": ["bust"]}},
           {"id": "effect.apply", "params": {"effect": "Levels", "layers": ["bust"]}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#2/inBlack", "value": 0.08}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#2/inWhite", "value": 0.88}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#2/gamma", "value": 0.9}},
           # the photo stops mid-chest: a feathered Linear Wipe from the bottom fades it into the grey (no hard edge)
           {"id": "effect.apply", "params": {"effect": "Linear Wipe", "layers": ["bust"]}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#3/completion", "value": 22}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#3/angle", "value": 0}},
           {"id": "prop.set", "params": {"layer": "bust", "path": "effects/#3/feather", "value": 500}}]
    e = (f"// Push from {D0} to {D1} onto his face at a 15 degree angle, ease-out over the whole shot, cant easing out.\n"
         f"var u=Math.max(0,Math.min(1,time/{DUR})),p=1-Math.pow(1-u,2.2),d={D0}+({D1 - D0})*p;")
    sy, cy = math.sin(math.radians(ANGLE)), math.cos(math.radians(ANGLE))
    st += [{"id": "layer.newCamera", "params": {"name": "cam_push", "type": "twoNode", "zoom": 1500, "dof": True,
                                                "focusDistance": D0, "aperture": 25,
                                                "position": [fx, fy, -D0], "poi": [fx, fy, 0]}},
           {"id": "prop.set", "params": {"layer": "cam_push", "path": "transform/poi", "value": [fx, fy - 40, 0]}},
           {"id": "prop.setExpression", "params": {"layer": "cam_push", "path": "transform/position", "expression":
               e + f"[{fx}+{sy:.4f}*d,{fy - 40}-0.04*d,-{cy:.4f}*d]"}},
           {"id": "prop.setExpression", "params": {"layer": "cam_push", "path": "transform/rotation", "expression":
               e + f"{ROLL0}+({ROLL1 - ROLL0})*p"}},
           # matt: shifting depth of field: focus starts on the grid behind him and racks onto his face over the first
           # 60% of the push (smoothstep), then stays on him
           {"id": "prop.setExpression", "params": {"layer": "cam_push", "path": "cameraOptions/focusDistance", "expression":
               e + f"var g=d+{GRID_Z},q=Math.min(1,u/0.6);q=q*q*(3-2*q);g+(d-g)*q"}},
           # matt: shifting depth of field round his face: a wide aperture, so only the face holds focus
           {"id": "prop.set", "params": {"layer": "cam_push", "path": "cameraOptions/aperture", "value": 130}},
           # matt: halation bleeding in the lower quadrants: a warm Glow (Screen, A & B orange) on an adjustment layer
           # masked to the bottom half of frame with a soft vertical feather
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
           # matt: the LCD display look on P05 too, so it stands out: the subpixel mask at full in Multiply, with a
           # small glow above it so the lit subpixels read
           {"id": "layer.addItem", "params": {"item": "oled_mask_global_1080x1920.png", "index": 1, "position": [540, 960]}},
           {"id": "layer.rename", "params": {"layer": "oled_mask_global_1080x1920.png", "name": "lcd"}},
           {"id": "layer.setBlendMode", "params": {"layers": ["lcd"], "mode": "Multiply"}},
           {"id": "layer.newAdjustment", "params": {"name": "lcd drive"}},
           {"id": "layer.arrange", "params": {"layers": ["lcd drive"], "to": "front"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["lcd drive"]}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/threshold", "value": 60}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/radius", "value": 5}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/intensity", "value": 0.6}},
           {"id": "comp.open", "params": {"comp": 3589}}, {"id": "edit.copy", "params": {"layers": ["look"]}},
           {"id": "comp.open", "params": {"comp": P05}}, {"id": "edit.paste", "params": {}},
           {"id": "layer.arrange", "params": {"layers": ["look"], "to": "front"}},
           # matt: darker
           {"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression":
               "// Steady (no cuts), darker (matt): -0.45.\n-0.45"}}]
    main = json.loads(cli('exec', 'comp.info', json.dumps({'comp': MAIN})).stdout)
    p04 = next(l for l in main['layers'] if l['name'] == "P04 real reviews")
    t0 = round(p04['out'], 4)
    end = round(t0 + DUR, 4)
    st += [{"id": "comp.open", "params": {"comp": MAIN}}]
    if not any(l['name'] == P05 for l in main['layers']):
        st += [{"id": "layer.addItem", "params": {"item": P05, "time": t0, "in": t0}},
               {"id": "layer.arrange", "params": {"layers": [P05], "above": "P04 real reviews", "to": "forward"}}]
    st += [{"id": "layer.timing", "params": {"layers": [P05], "start": t0}},
           {"id": "layer.timing", "params": {"layers": [P05], "in": t0}},
           {"id": "layer.timing", "params": {"layers": [P05], "out": end}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": end}}]
    for l in main['layers']:
        if l['name'] in ("film grain", "halation", "OLED drive", "OLED subpixels"):
            st.append({"id": "layer.timing", "params": {"layers": [l['name']], "out": end}})
    st.append({"id": "file.save", "params": {}})
    run(st)
    print(f"P05 {DUR} s at {t0}-{end} s in the main comp")


if __name__ == '__main__':
    main()
