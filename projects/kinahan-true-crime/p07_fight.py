"""P07 "fight": Tyson Fury v Deontay Wilder, cut up into short shots, each its own canted 3D camera, with the OLED LCD look
and halation (matt, 2026-11-30). Footage: TNT Fight Sports, "The FULL Tyson Fury v Deontay Wilder Trilogy In 23
Minutes" (youtube 8mCRT-T3oDg), only these seconds pulled with pullFootage.py into source/clips/ (kept local).

    python projects/kinahan-true-crime/p07_fight.py

- Each shot is its own layer of a clip (1920x1080, 3D, scaled 1.6x at the comp centre, framed ~480 px wide so the 9:16 view stays on the 16:9 footage), time-offset so the
  chosen moment plays in the shot; one camera per shot frames the action from its own angle (yaw / pitch / roll),
  pushing in a little with its own drift and a rack focus from the cut.
- LCD look as P05: the subpixel mask in Multiply + a small glow; halation bleeding from the lower half; P01's look
  flashing on every cut (film_fx.py adds the burns and exposure ramps).
- Goes after P06 in the main comp; the finishing layers are stretched to the new end. Rerunning rebuilds P07.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
P07, MAIN = "P07 fight", 1
P07_MTK = "P07 MTK"
CLIPS = ["200.00-208.00", "236.00-245.00", "528.00-536.00", "1340.00-1350.00"]
# shot: clip, seconds into the clip, length, action point in the clip's px, width of source that fills the frame
# shot: clip, seconds into the clip, length, action point in the clip's px, width of source that fills the frame.
# The footage is 16:9 in a 9:16 frame: a 9:16 window on it is at most ~600 source px wide, so shots frame ~480 px
# and action points are clamped to the band the camera can see without running off the footage (FS, PY_BAND).
FS = 1.6                    # footage layer scale
PY_BAND = (430, 650)        # action y range in source px that keeps the frame on the footage
SHOTS = [("200.00-208.00", 0.2, 0.9, (720, 600), 500),      # Fury flat on the canvas (fight 1, round 12)
         ("200.00-208.00", 3.4, 1.0, (930, 560), 520),      # the count over him
         ("200.00-208.00", 6.4, 1.1, (1300, 520), 460),     # Fury rising
         ("236.00-245.00", 0.6, 0.9, (420, 520), 460),      # back up, squaring up to Wilder
         ("528.00-536.00", 1.0, 0.9, (980, 620), 520),      # Wilder down, Fury standing over him
         ("528.00-536.00", 3.0, 0.8, (1060, 480), 440),     # Fury's arms up
         ("1340.00-1350.00", 1.5, 0.9, (1120, 470), 480),   # fight 3: the clinch on the ropes
         ("1340.00-1350.00", 8.7, 1.3, (1250, 640), 520)]   # Wilder down, the finish
# matt: it needs the depth-of-field look, not just a canted camera. On a flat footage plane that takes a steep yaw (the
# plane runs away from the lens across the frame) and a wide aperture. Yaw is safe to ~25 deg: the footage is 3072 px
# wide at 1.6x against a ~770 px wide view; pitch stays small (that's where the 16:9 footage runs out).
A = [(-24, 3, -6), (23, -3, 5), (-22, -2, -3), (24, 2, 7), (-25, -2, -5), (22, 3, 4), (-23, -3, -7), (21, 3, 6)]
APERTURE = 260
LOGO_W = 760   # MTK logo width on the 1080 frame
# the MTK shots: source width, centre x / y, rotation (each angled its own way, scattered round the logo)
PHOTO_W = 430
MTK_PHOTOS = [(760, 330, 640, -8), (1100, 770, 1250, 6), (740, 760, 600, 7), (600, 300, 1290, -6),
              (600, 560, 380, -3), (590, 820, 900, 9), (600, 260, 980, -10), (1000, 560, 1560, 4)]
POP_T0, POP_GAP = 0.3, 0.75          # first shot in, then one every POP_GAP s (the last at 5.55 s)
PHOTO_Z = [0, -140, 90, -60, 150, -30, 70, -120]   # their depths, for the depth of field
# the MTK camera's close-ups (P04 style): canted angle per shot, how much of the frame width the shot fills, aperture
A_CU = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2), (-12, -8, -4), (16, 4, 3)]
CU_FILL, CU_AP = 0.8, 90
# matt: the prism meld between the MTK shots and the fight: warp px, warp scale, smoothness, RGB split on the warp, radial
# prism amount; and the precomp's blend mode over the fight (so the footage comes through the shots)
PRISM = {"warp": 120, "scale": 5, "smooth": 3, "split": 70, "prism": 50}
MELD_MODE = "Hard Light"
DUO = ([0.06, 0.0, 0.01, 1], [0.95, 0.16, 0.12, 1])   # matt: red duotone: near-black shadows, red highlights
HOLE = (1.0, 7.0, 1250)               # burning hole: opens from the logo at 1.0 s, out past the corners (1250 px) by 7.0 s
LENS_H = 0.8                          # Bulge height of the lens distortion round the hole
DIRS = [(1, 0), (-0.71, -0.71), (0, 1), (-1, 0), (0.71, -0.71), (-0.71, 0.71), (0.71, 0.71), (0, -1)]
DUR = round(sum(s[2] for s in SHOTS), 4)


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p07.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def off(yaw, pit):
    y, p = math.radians(yaw), math.radians(pit)
    return math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)


def main():
    for c in CLIPS:   # import each clip once (one by one, checked)
        if cli('exec', 'project.usage', json.dumps({"items": [f"{c}.mp4"]})).returncode:
            cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/source/clips/{c}.mp4"]}))
    missing = [c for c in CLIPS if cli('exec', 'project.usage', json.dumps({"items": [f"{c}.mp4"]})).returncode]
    if missing:
        sys.exit("clips not imported: " + ", ".join(missing))
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P07})).stdout or '{}')
    if 'layers' in info:
        st = [{"id": "comp.open", "params": {"comp": P07}},
              {"id": "edit.clear", "params": {"layers": [l['id'] for l in info['layers']]}},
              {"id": "comp.settings", "params": {"comp": P07, "duration": DUR}}]
    else:
        st = [{"id": "comp.new", "params": {"name": P07, "width": 1080, "height": 1920, "frameRate": 30, "duration": DUR,
                                            "background": [0, 0, 0], "open": True}}]
    t, cuts = 0.0, []
    for i, (clip, t0, sl, (px, py), w) in enumerate(SHOTS):
        a, b = round(t, 4), round(t + sl, 4)
        fl, cam = f"f{i + 1:02d}_{clip}", f"s{i + 1:02d}_cam"
        py = max(PY_BAND[0], min(PY_BAND[1], py))
        wx, wy = 540 + (px - 960) * FS, 960 + (py - 540) * FS
        d = 1500 * w * FS / 1080
        yaw, pit, roll = A[i % len(A)]
        dx, dy = DIRS[i % len(DIRS)]
        v = 0.06 * d
        ox, oy, oz = off(yaw, pit)
        e = (f"// Shot {i + 1}: {clip} from {t0} s, own canted angle, pushing in 10% with its own drift ({dx},{dy}).\n"
             f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),s=u-0.5,"
             f"d={d:.1f}*(1.05-0.1*(1-Math.pow(1-u,2))),x={wx}+({dx})*{v:.1f}*s,y={wy}+({dy})*{v:.1f}*s;")
        st += [  # the footage for this shot, time-offset so clip time t0 plays at the cut
               {"id": "layer.addItem", "params": {"item": f"{clip}.mp4", "index": 1, "position": [540, 960]}},
               {"id": "layer.rename", "params": {"layer": f"{clip}.mp4", "name": fl}},
               {"id": "layer.setSwitch", "params": {"layers": [fl], "switch": "threeD", "value": True}},
               {"id": "prop.set", "params": {"layer": fl, "path": "transform/scale", "value": [FS * 100] * 3}},
               # FilmMatch is on the whole film now (film_fx.py, main comp), not on the footage here
               {"id": "layer.timing", "params": {"layers": [fl], "start": round(a - t0, 4)}},
               {"id": "layer.timing", "params": {"layers": [fl], "in": a}},
               {"id": "layer.timing", "params": {"layers": [fl], "out": b}},
               # its camera
               {"id": "layer.newCamera", "params": {"name": cam, "type": "twoNode", "zoom": 1500, "dof": True,
                                                    "focusDistance": round(d), "aperture": APERTURE,
                                                    "position": [540, 960, -1500], "poi": [540, 960, 0]}},
               {"id": "layer.arrange", "params": {"layers": [cam], "to": "front"}},
               {"id": "layer.timing", "params": {"layers": [cam], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [cam], "out": b}},
               {"id": "layer.timing", "params": {"layers": [cam], "in": a}},
               {"id": "prop.set", "params": {"layer": cam, "path": "transform/rotation", "value": roll}},
               {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/poi", "expression": e + "[x,y,0]"}},
               {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/position", "expression":
                   e + f"[x+d*({ox:.4f}),y+d*({oy:.4f}),d*({oz:.4f})]"}},
               {"id": "prop.setExpression", "params": {"layer": cam, "path": "cameraOptions/focusDistance", "expression":
                   e + "var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);"
                       "inPoint<0.01?d:d*(1.6-0.6*q)"}}]
        if i:
            cuts.append(a)
        t += sl
    cl = ",".join(f"{c:.4f}" for c in cuts)
    # matt: the MTK overlay. Its own precomp, "P07 MTK", with its own camera above the fight's cameras: the MTK shots
    # (clippings/mtk/mtk_photo1-8, red duotone, angled, no shadow) are 3D at different depths and appear one after
    # another (straight in, no overshoot), and the camera cuts round them, a depth-of-field close-up on each as it
    # appears (P04 style: own canted angle, drift, rack focus). The burning hole (black, burning orange rim, the MTK logo
    # big in red inside it) and the solid white MTK logo are 2D in it, so they stay put through the cuts. The lens
    # distortion round the hole stays here in P07 (an adjustment over the fight footage, under the precomp).
    for n in ["mtk_global.png"] + [f"mtk_photo{k}.jpg" for k in range(1, len(MTK_PHOTOS) + 1)]:
        if cli('exec', 'project.usage', json.dumps({"items": [n]})).returncode:
            src = f"{HERE}/media/{n}" if n.endswith(".png") else f"{HERE}/clippings/mtk/{n}"
            cli('exec', 'file.import', json.dumps({"paths": [src]}))
    cli('exec', 'file.reloadFootage', json.dumps({"items": ["mtk_global.png"]}))   # the logo PNG is regenerated (solid)
    h0, h1, hr = HOLE
    R = f"var u=Math.max(0,Math.min(1,(time-{h0})/({h1 - h0}))),R={hr}*Math.pow(u,1.5);"
    st += [{"id": "layer.newAdjustment", "params": {"name": "burn lens"}},    # the lens distortion, pushing outwards
           {"id": "layer.arrange", "params": {"layers": ["burn lens"], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": ["burn lens"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["burn lens"], "out": DUR}},
           {"id": "effect.apply", "params": {"effect": "Bulge", "layers": ["burn lens"]}},
           {"id": "prop.set", "params": {"layer": "burn lens", "path": "effects/#1/center", "value": [0.5, 0.5]}},
           {"id": "prop.set", "params": {"layer": "burn lens", "path": "effects/#1/height", "value": LENS_H}},
           {"id": "prop.setExpression", "params": {"layer": "burn lens", "path": "effects/#1/hradius", "expression": R + "R*1.35+60"}},
           {"id": "prop.setExpression", "params": {"layer": "burn lens", "path": "effects/#1/vradius", "expression": R + "R*1.35+60"}}]
    minfo = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P07_MTK})).stdout or '{}')
    if 'layers' in minfo:
        st += [{"id": "comp.open", "params": {"comp": P07_MTK}},
               {"id": "comp.settings", "params": {"comp": P07_MTK, "duration": DUR}}]
        if minfo['layers']:
            st.append({"id": "edit.clear", "params": {"layers": [l['id'] for l in minfo['layers']]}})
    else:
        st.append({"id": "comp.new", "params": {"name": P07_MTK, "width": 1080, "height": 1920, "frameRate": 30,
                                                "duration": DUR, "background": [0, 0, 0], "open": True}})

    def burn_layer(name, color, grow, feather):
        return [{"id": "layer.newSolid", "params": {"name": name, "color": color, "width": 1080, "height": 1920}},
                {"id": "layer.arrange", "params": {"layers": [name], "to": "front"}},
                {"id": "layer.timing", "params": {"layers": [name], "in": 0}},
                {"id": "layer.timing", "params": {"layers": [name], "out": DUR}},
                {"id": "layer.addMask", "params": {"layer": name, "shape": "ellipse", "rect": [539, 959, 2, 2]}},
                {"id": "prop.set", "params": {"layer": name, "path": "masks/mask/feather", "value": [feather, feather]}},
                {"id": "prop.setExpression", "params": {"layer": name, "path": "masks/mask/expansion", "expression":
                    f"// The burning hole opening out from the MTK logo ({h0}-{h1} s, to {hr} px), eased in.\n" + R + f"R{grow}"}},
                # ragged, flickering edge
                {"id": "effect.apply", "params": {"effect": "Turbulent Displace", "layers": [name]}},
                {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/amount", "value": 45}},
                {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/size", "value": 70}},
                {"id": "prop.setExpression", "params": {"layer": name, "path": "effects/#1/evolution", "expression": "time*360"}}]
    st += burn_layer("burn rim", "#ff5a14", "+70", 110)          # the burning orange rim, just outside the hole
    st += burn_layer("burn hole", "#000000", "", 24)             # the black hole
    ls = LOGO_W * 1.6 / 1329 * 100                               # the MTK logo big in red, only inside the hole
    st += [{"id": "layer.addItem", "params": {"item": "mtk_global.png", "index": 1}},
           {"id": "layer.rename", "params": {"layer": "mtk_global.png", "name": "MTK logo bg"}},
           {"id": "layer.arrange", "params": {"layers": ["MTK logo bg"], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo bg"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo bg"], "out": DUR}},
           {"id": "prop.set", "params": {"layer": "MTK logo bg", "path": "transform/position", "value": [540, 960]}},
           {"id": "prop.set", "params": {"layer": "MTK logo bg", "path": "transform/scale", "value": [ls, ls]}},
           {"id": "prop.set", "params": {"layer": "MTK logo bg", "path": "transform/opacity", "value": 45}},
           {"id": "effect.apply", "params": {"effect": "Tint", "layers": ["MTK logo bg"]}},
           {"id": "prop.set", "params": {"layer": "MTK logo bg", "path": "effects/#1/black", "value": DUO[1]}},
           {"id": "prop.set", "params": {"layer": "MTK logo bg", "path": "effects/#1/white", "value": DUO[1]}},
           {"id": "layer.addMask", "params": {"layer": "MTK logo bg", "shape": "ellipse", "rect": [663, 419, 2, 2]}},
           {"id": "prop.set", "params": {"layer": "MTK logo bg", "path": "masks/mask/feather", "value": [30, 30]}},
           {"id": "prop.setExpression", "params": {"layer": "MTK logo bg", "path": "masks/mask/expansion", "expression":
               "// Inside the hole only (the mask is in the logo's own pixels, so the hole radius / its scale).\n" + R + f"R/{ls / 100:.4f}"}}]
    # the shots, 3D at their depths, each straight in at its time (no pop, no overshoot)
    t_in = [round(POP_T0 + k * POP_GAP, 4) for k in range(len(MTK_PHOTOS))]
    for k, (sw, x, y, rot) in enumerate(MTK_PHOTOS, 1):
        n, ln = f"mtk_photo{k}.jpg", f"MTK photo {k}"
        sc = PHOTO_W / sw * 100
        st += [{"id": "layer.addItem", "params": {"item": n, "index": 1}},
               {"id": "layer.rename", "params": {"layer": n, "name": ln}},
               {"id": "layer.arrange", "params": {"layers": [ln], "to": "front"}},
               {"id": "layer.setSwitch", "params": {"layers": [ln], "switch": "threeD", "value": True}},
               {"id": "layer.timing", "params": {"layers": [ln], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [ln], "out": DUR}},
               {"id": "layer.timing", "params": {"layers": [ln], "in": t_in[k - 1]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "transform/position", "value": [x, y, PHOTO_Z[k - 1]]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "transform/scale", "value": [sc, sc, sc]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "transform/rotation", "value": rot}},
               {"id": "effect.apply", "params": {"effect": "Tint", "layers": [ln]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "effects/#1/black", "value": DUO[0]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "effects/#1/white", "value": DUO[1]}}]
    # the camera above them: a cut to a close-up on each shot as it appears (the first from 0 s, the last to the end)
    for k, (sw, x, y, rot) in enumerate(MTK_PHOTOS, 1):
        a0 = 0.0 if k == 1 else t_in[k - 1]
        a1 = DUR if k == len(MTK_PHOTOS) else t_in[k]
        cam = f"mtk_cu{k}"
        d = 1500 * PHOTO_W * CU_FILL / 1080
        yaw, pit, roll = A_CU[(k - 1) % len(A_CU)]
        dx, dy = DIRS[(k - 1) % len(DIRS)]
        v = 0.12 * d
        ox, oy, oz = off(yaw, pit)
        z = PHOTO_Z[k - 1]
        e = (f"// MTK shot {k} close-up: own canted angle, depth of field, drifting ({dx},{dy}).\n"
             f"var u=(time-inPoint)-0.5*(outPoint-inPoint),d={d:.1f},x={x}+({dx})*{v:.1f}*u,y={y}+({dy})*{v:.1f}*u,z={z};")
        st += [{"id": "layer.newCamera", "params": {"name": cam, "type": "twoNode", "zoom": 1500, "dof": True,
                                                    "focusDistance": round(d), "aperture": CU_AP,
                                                    "position": [540, 960, -1500], "poi": [540, 960, 0]}},
               {"id": "layer.arrange", "params": {"layers": [cam], "to": "front"}},
               {"id": "layer.timing", "params": {"layers": [cam], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [cam], "out": round(a1, 4)}},
               {"id": "layer.timing", "params": {"layers": [cam], "in": round(a0, 4)}},
               {"id": "prop.set", "params": {"layer": cam, "path": "transform/rotation", "value": roll}},
               {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/poi", "expression": e + "[x,y,z]"}},
               {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/position", "expression":
                   e + f"[x+d*({ox:.4f}),y+d*({oy:.4f}),z+d*({oz:.4f})]"}},
               {"id": "prop.setExpression", "params": {"layer": cam, "path": "cameraOptions/focusDistance", "expression":
                   e + "var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);"
                       "inPoint<0.01?d:d*(1.6-0.6*q)"}}]
    st += [
           # back to P07: the precomp over the fight (and the burn lens), under the halation and LCD
           {"id": "comp.open", "params": {"comp": P07}},
           {"id": "layer.addItem", "params": {"item": P07_MTK, "index": 1}},
           {"id": "layer.arrange", "params": {"layers": [P07_MTK], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": [P07_MTK], "start": 0}},
           {"id": "layer.timing", "params": {"layers": [P07_MTK], "in": 0}},
           {"id": "layer.timing", "params": {"layers": [P07_MTK], "out": DUR}},
           {"id": "layer.setBlendMode", "params": {"layers": [P07_MTK], "mode": MELD_MODE}},
           # matt: a prism distortion melding the MTK shots and the fight into each other. One adjustment over both, so the
           # same flowing warp crosses the edges between them (each pulls into the other) with an RGB split on it (Craft
           # Displacer), and a radial prism split growing toward the edges of frame (Craft Chromatic).
           {"id": "layer.newAdjustment", "params": {"name": "prism meld"}},
           {"id": "layer.arrange", "params": {"layers": ["prism meld"], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": ["prism meld"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["prism meld"], "out": DUR}},
           {"id": "effect.apply", "params": {"effect": "Craft Displacer", "layers": ["prism meld"]}},
           {"id": "prop.set", "params": {"layer": "prism meld", "path": "effects/#1/amount_x", "value": PRISM["warp"]}},
           {"id": "prop.set", "params": {"layer": "prism meld", "path": "effects/#1/amount_y", "value": PRISM["warp"]}},
           {"id": "prop.set", "params": {"layer": "prism meld", "path": "effects/#1/scale", "value": PRISM["scale"]}},
           {"id": "prop.set", "params": {"layer": "prism meld", "path": "effects/#1/smoothness", "value": PRISM["smooth"]}},
           {"id": "prop.set", "params": {"layer": "prism meld", "path": "effects/#1/chromatic_split", "value": PRISM["split"]}},
           {"id": "prop.setExpression", "params": {"layer": "prism meld", "path": "effects/#1/evolution", "expression":
               "// the warp keeps flowing\ntime*0.8"}},
           {"id": "effect.apply", "params": {"effect": "Craft Chromatic", "layers": ["prism meld"]}},
           {"id": "prop.set", "params": {"layer": "prism meld", "path": "effects/#2/amount", "value": PRISM["prism"]}}]
    # matt: the solid white MTK logo kept sharp: it sits in P07 above the prism meld (out of the precomp), so the warp and
    # the RGB split don't touch it; still under the halation and LCD
    st += [{"id": "layer.addItem", "params": {"item": "mtk_global.png", "index": 1}},
           {"id": "layer.rename", "params": {"layer": "mtk_global.png", "name": "MTK logo"}},
           {"id": "layer.arrange", "params": {"layers": ["MTK logo"], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo"], "out": DUR}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "transform/position", "value": [540, 960]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "transform/scale", "value": [LOGO_W / 1329 * 100] * 2}},
           {"id": "effect.apply", "params": {"effect": "Tint", "layers": ["MTK logo"]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "effects/#1/black", "value": [1, 1, 1, 1]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "effects/#1/white", "value": [1, 1, 1, 1]}}]
    st += [  # halation bleeding from the lower half (as P05)
           {"id": "layer.newAdjustment", "params": {"name": "halation low"}},
           {"id": "layer.arrange", "params": {"layers": ["halation low"], "to": "front"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["halation low"]}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/threshold", "value": 30}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/radius", "value": 130}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/intensity", "value": 1.6}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/glowOperation", "value": 3}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/colors", "value": 1}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/colorA", "value": [1.0, 0.55, 0.28, 1]}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "effects/#1/colorB", "value": [0.9, 0.22, 0.1, 1]}},
           {"id": "layer.addMask", "params": {"layer": "halation low", "shape": "rect", "rect": [0, 1150, 1080, 900]}},
           {"id": "prop.set", "params": {"layer": "halation low", "path": "masks/mask/feather", "value": [0, 600]}},
           # the LCD look (as P05)
           {"id": "layer.addItem", "params": {"item": "oled_mask_global_1080x1920.png", "index": 1, "position": [540, 960]}},
           {"id": "layer.rename", "params": {"layer": "oled_mask_global_1080x1920.png", "name": "lcd"}},
           {"id": "layer.setBlendMode", "params": {"layers": ["lcd"], "mode": "Multiply"}},
           {"id": "layer.timing", "params": {"layers": ["lcd"], "out": DUR}},
           {"id": "layer.newAdjustment", "params": {"name": "lcd drive"}},
           {"id": "layer.arrange", "params": {"layers": ["lcd drive"], "to": "front"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["lcd drive"]}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/threshold", "value": 60}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/radius", "value": 5}},
           {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/intensity", "value": 0.6}},
           # P01's look, flashing on every cut
           {"id": "comp.open", "params": {"comp": 3589}}, {"id": "edit.copy", "params": {"layers": ["look"]}},
           {"id": "comp.open", "params": {"comp": P07}}, {"id": "edit.paste", "params": {}},
           {"id": "layer.arrange", "params": {"layers": ["look"], "to": "front"}},
           {"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression":
               "// Base 0 (the footage is darker than the paper comps), exposure flash on every cut (+0.35 over 2 frames).\n"
               f"var cuts=[{cl}],f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.067;if(u>=0&&u<1)f=0.35*(1-u)*(1-u)}}0+f"}}]
    main = json.loads(cli('exec', 'comp.info', json.dumps({'comp': MAIN})).stdout)
    prev = next(l for l in main['layers'] if l['name'] == "P06 corroboration")
    t0 = round(prev['out'], 4)
    end = round(t0 + DUR, 4)
    st += [{"id": "comp.open", "params": {"comp": MAIN}}]
    if not any(l['name'] == P07 for l in main['layers']):
        st += [{"id": "layer.addItem", "params": {"item": P07, "time": t0, "in": t0}},
               {"id": "layer.arrange", "params": {"layers": [P07], "above": "P06 corroboration", "to": "forward"}}]
    st += [{"id": "layer.timing", "params": {"layers": [P07], "start": t0}},
           {"id": "layer.timing", "params": {"layers": [P07], "in": t0}},
           {"id": "layer.timing", "params": {"layers": [P07], "out": end}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": end}}]
    for l in main['layers']:
        if l['name'] in ("film grain", "halation", "OLED drive", "OLED subpixels"):
            st.append({"id": "layer.timing", "params": {"layers": [l['name']], "out": end}})
    st.append({"id": "file.save", "params": {}})
    run(st)
    print(f"P07 {DUR} s, {len(SHOTS)} shots, at {t0}-{end} s in the main comp")


if __name__ == '__main__':
    main()
