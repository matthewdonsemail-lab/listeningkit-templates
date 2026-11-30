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
# the three MTK photos: source width, centre x / y, rotation (each angled its own way, layered round the centre)
PHOTO_W = 560
MTK_PHOTOS = [(760, 400, 800, -8), (1100, 690, 940, 6), (740, 470, 1150, -3)]
DUO = ([0.02, 0.04, 0.12, 1], [0.36, 0.5, 0.82, 1])   # duotone: deep navy shadows, mid blue highlights (darker, so the white logo reads)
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
    # matt: the MTK Global logo over the fight, centred, above the footage (2D, so it holds still while the cameras move)
    # and under the halation and LCD so it sits in the same screen look. media/mtk_global.png from tools/mtk_logo.py.
    # matt: three MTK-related photos layered under it, each angled, duotoned, no shadow (clippings/mtk/mtk_photo1-3:
    # Fury and Daniel Kinahan selfie, the two of them in Dubai, Daniel Kinahan in the hoodie; cropped from press photos)
    for n in ["mtk_global.png"] + [f"mtk_photo{k}.jpg" for k in (1, 2, 3)]:
        if cli('exec', 'project.usage', json.dumps({"items": [n]})).returncode:
            src = f"{HERE}/media/{n}" if n.endswith(".png") else f"{HERE}/clippings/mtk/{n}"
            cli('exec', 'file.import', json.dumps({"paths": [src]}))
    for k, (sw, x, y, rot) in enumerate(MTK_PHOTOS, 1):
        n, ln = f"mtk_photo{k}.jpg", f"MTK photo {k}"
        st += [{"id": "layer.addItem", "params": {"item": n, "index": 1}},
               {"id": "layer.rename", "params": {"layer": n, "name": ln}},
               {"id": "layer.arrange", "params": {"layers": [ln], "to": "front"}},
               {"id": "layer.timing", "params": {"layers": [ln], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [ln], "out": DUR}},
               {"id": "prop.set", "params": {"layer": ln, "path": "transform/position", "value": [x, y]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "transform/scale", "value": [PHOTO_W / sw * 100] * 2}},
               {"id": "prop.set", "params": {"layer": ln, "path": "transform/rotation", "value": rot}},
               {"id": "effect.apply", "params": {"effect": "Tint", "layers": [ln]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "effects/#1/black", "value": DUO[0]}},
               {"id": "prop.set", "params": {"layer": ln, "path": "effects/#1/white", "value": DUO[1]}}]
    st += [{"id": "layer.addItem", "params": {"item": "mtk_global.png", "index": 1}},
           {"id": "layer.rename", "params": {"layer": "mtk_global.png", "name": "MTK logo"}},
           {"id": "layer.arrange", "params": {"layers": ["MTK logo"], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["MTK logo"], "out": DUR}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "transform/position", "value": [540, 960]}},
           {"id": "prop.set", "params": {"layer": "MTK logo", "path": "transform/scale", "value": [LOGO_W / 1329 * 100] * 2}},
           # matt: the logo in white (Tint maps the gold to white; the alpha is kept)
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
