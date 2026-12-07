"""The P11 map's screen look on the red bust trailer (matt, 2026-12-02): "the LCD sat atop each one, respective to the
camera angle", "the light leaks in the corners like the map", and the map's lens bulge on the clipping close-ups.
Settings copied from P11 map (kinahan-true-crime-16x9.ecproj).

    python tools/red_bust_look.py

- LCD: the subpixel mask (media/oled_mask_global_1920x1080.png, Multiply) with `lcd drive` (Glow 60 / 5 / 0.6) above it,
  inside every shot so it takes the shot's angle. In each "<who> relit" comp it is a 3D layer parented to the lit
  precomp, so it turns with the face (rotation Y anchored at the bottom) and pushes in with it. In each "rb clip NN" it
  is tilted with the page.
- Lens bulge, in each clipping comp over the page and marker, under the LCD: Optics Compensation barrel (reverse lens
  distortion, FOV 42, up to 56 on the cut, easing back), and a Transform zoom 100 + 0.55 * FOV past the bowed edges.
- Light leaks, in the trailer comp over every shot and under the burns: the map's leak (orange radial Gradient Ramp,
  Hard Light, hot spot drifting just off the corner, reach breathing, opacity breathing and flickering), one in the
  bottom-left corner and one mirrored in the top-right.
Adds only what is missing; run again and it skips layers already there.
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
TRAILER = "red bust trailer"
MASK = "oled_mask_global_1920x1080.png"
PEOPLE = ["daniel", "carbone", "christy", "christy_jr", "fury", "gacanin", "imperiale", "taghi"]
HANDLE = 0.3
LEAK_ORANGE = [1.0, 0.4157, 0.0627, 1.0]
LEAK_GREY = [0.502, 0.502, 0.502, 1.0]


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_rblook_{tag}.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit(f"{tag} failed: " + bad + r.stderr[-800:])


def info(comp):
    return json.loads(cli('exec', 'comp.info', json.dumps({"comp": comp})).stdout)


def lcd_drive(above):
    return [{"id": "layer.newAdjustment", "params": {"name": "lcd drive"}},
            {"id": "layer.arrange", "params": {"layers": ["lcd drive"], "above": above}},
            {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["lcd drive"]}},
            {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/threshold", "value": 60}},
            {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/radius", "value": 5}},
            {"id": "prop.set", "params": {"layer": "lcd drive", "path": "effects/#1/intensity", "value": 0.6}}]


def relit(who):
    comp = f"{who} relit"
    ls = info(comp)['layers']
    if any(l['name'] == 'lcd' for l in ls):
        return print(f"{comp}: LCD already there")
    lit = next(l['name'] for l in ls if l['type'] == 'Composition')
    st = [{"id": "comp.open", "params": {"comp": comp}},
          {"id": "layer.addItem", "params": {"item": MASK, "index": 1}},
          {"id": "layer.rename", "params": {"layer": MASK, "name": "lcd"}},
          {"id": "layer.arrange", "params": {"layers": ["lcd"], "above": lit}},
          {"id": "layer.setBlendMode", "params": {"layers": ["lcd"], "mode": "Multiply"}},
          {"id": "layer.setSwitch", "params": {"layers": ["lcd"], "switch": "threeD", "value": True}},
          {"id": "layer.setParent", "params": {"layers": ["lcd"], "parent": lit, "compensate": False}},
          {"id": "prop.set", "params": {"layer": "lcd", "path": "transform/anchor", "value": [960, 540, 0]}},
          {"id": "prop.set", "params": {"layer": "lcd", "path": "transform/position", "value": [960, 540, 0]}},
          {"id": "prop.set", "params": {"layer": "lcd", "path": "transform/scale", "value": [112, 112, 100]}}]
    st += lcd_drive("lcd") + [{"id": "file.save", "params": {}}]
    run(st, who)
    print(f"{comp}: LCD parented to {lit}, turning with the face")


def clip(name):
    i = info(name)
    ls = i['layers']
    if any(l['name'] == 'lcd' for l in ls):
        return print(f"{name}: LCD and bulge already there")
    tilt = json.loads(cli('exec', 'prop.get', json.dumps({"comp": name, "layer": "page", "path": "transform/rotation"})).stdout)['value']
    cut = (f"var cuts=[{HANDLE}],f=0;for(var i=0;i<cuts.length;i++){{var d=(time-cuts[i])/0.4;if(d>0)f=Math.max(f,Math.exp(-d*d));}}\n")
    st = [{"id": "comp.open", "params": {"comp": name}},
          {"id": "layer.newAdjustment", "params": {"name": "lens bulge"}},
          {"id": "layer.arrange", "params": {"layers": ["lens bulge"], "above": "marker"}},
          {"id": "effect.apply", "params": {"effect": "Optics Compensation", "layers": ["lens bulge"]}},
          {"id": "prop.set", "params": {"layer": "lens bulge", "path": "effects/#1/reverseLensDistortion", "value": True}},
          {"id": "prop.set", "params": {"layer": "lens bulge", "path": "effects/#1/fovOrientation", "value": 2}},
          {"id": "prop.setExpression", "params": {"layer": "lens bulge", "path": "effects/#1/fieldOfView", "expression":
              "// barrel bulge, as on P11 map: the page bows out, a touch more on the cut (matt)\n" + cut + "42+14*f"}},
          {"id": "effect.apply", "params": {"effect": "Transform", "layers": ["lens bulge"]}},
          {"id": "prop.setExpression", "params": {"layer": "lens bulge", "path": "effects/#2/scaleHeight", "expression":
              "// zoom the bulged frame in past its edges, following the bulge's field of view (matt)\n"
              "var fov=effect(\"Optics Compensation\")(\"Field Of View (FOV)\");100+0.55*fov"}},
          {"id": "layer.addItem", "params": {"item": MASK, "index": 1}},
          {"id": "layer.rename", "params": {"layer": MASK, "name": "lcd"}},
          {"id": "layer.arrange", "params": {"layers": ["lcd"], "above": "lens bulge"}},
          {"id": "layer.setBlendMode", "params": {"layers": ["lcd"], "mode": "Multiply"}},
          {"id": "prop.set", "params": {"layer": "lcd", "path": "transform/rotation", "value": tilt}},
          {"id": "prop.set", "params": {"layer": "lcd", "path": "transform/scale", "value": [112, 112]}}]
    st += lcd_drive("lcd") + [{"id": "file.save", "params": {}}]
    run(st, name.replace(" ", "_"))
    print(f"{name}: lens bulge, LCD tilted {tilt:.2f} deg with the page")


def leak(name, x0, dx, y0, dy, ph, above):
    hot = (f"// light leak, as on P11 map: the hot spot just off the corner, drifting along the edge (matt); points in px\n"
           f"[1920*({x0}+{dx}*(0.04+0.06*Math.sin(time*0.37+{ph}))),1080*({y0}+{dy}*(0.06+0.08*Math.cos(time*0.29+{ph})))]")
    reach = (f"// light leak reach: how far into the frame it spreads, breathing (matt); points in px\n"
             f"var r=0.55+0.12*Math.sin(time*0.21+{ph * 1.7:.1f});[1920*({x0}+{dx}*(0.04+r*0.75)),1080*({y0}+{dy}*(0.06+r))]")
    op = (f"// light leak breathing and flickering (matt)\n"
          f"var b=75+20*Math.sin(time*0.7+{ph})*Math.sin(time*0.23+{ph * 2}),fl=5*Math.sin(time*13.0+{ph})*Math.sin(time*7.3);"
          f"Math.max(0,Math.min(100,b+fl))")
    return [{"id": "layer.newSolid", "params": {"name": name, "color": "#808080", "width": 1920, "height": 1080}},
            {"id": "layer.arrange", "params": {"layers": [name], "above": above}},
            {"id": "layer.setBlendMode", "params": {"layers": [name], "mode": "Hard Light"}},
            {"id": "effect.apply", "params": {"effect": "Gradient Ramp", "layers": [name]}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/startColor", "value": LEAK_ORANGE}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/endColor", "value": LEAK_GREY}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/shape", "value": 1}},
            {"id": "prop.set", "params": {"layer": name, "path": "effects/#1/scatter", "value": 20}},
            {"id": "prop.setExpression", "params": {"layer": name, "path": "effects/#1/start", "expression": hot}},
            {"id": "prop.setExpression", "params": {"layer": name, "path": "effects/#1/end", "expression": reach}},
            {"id": "prop.setExpression", "params": {"layer": name, "path": "transform/opacity", "expression": op}}]


def main():
    if cli('exec', 'project.usage', json.dumps({"items": [MASK]})).returncode:
        cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/{MASK}"]}))
    for who in PEOPLE:
        relit(who)
    t = info(TRAILER)
    for name in sorted({l['name'] for l in t['layers'] if l['type'] == 'Composition' and False}):
        pass
    clips = sorted({json.loads(cli('exec', 'comp.info', json.dumps({"comp": f"rb clip {k:02d}"})).stdout).get('name')
                    for k in range(1, 40)} - {None})
    for c in clips:
        clip(c)
    names = [l['name'] for l in t['layers']]
    if "light leak bottom left" in names:
        return print("trailer: light leaks already there")
    shots = [l for l in t['layers'] if l['name'][:1] == 's' and l['name'][1:3].isdigit()]
    top = shots[0]['name']
    st = [{"id": "comp.open", "params": {"comp": TRAILER}}]
    st += leak("light leak bottom left", 0, 1, 1, -1, 7, top)
    st += leak("light leak top right", 1, -1, 0, 1, 3, "light leak bottom left")
    st.append({"id": "file.save", "params": {}})
    run(st, "leaks")
    print(f"trailer: light leaks in the bottom-left and top-right corners, over every shot ({top} is the top one)")


if __name__ == '__main__':
    main()
