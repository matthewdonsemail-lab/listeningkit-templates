"""The fake-screen look over the whole film, rebuilt from "Create a fake screen effect - After Effects Tutorial!"
(the Craters / ProductionCrate, https://youtu.be/prDU1YkayPY), all native effects, with its expressions.

    python projects/kinahan-true-crime/tools/fake_screen.py

In the main comp (above P01-P03, under `halation` and `film grain`), replacing the mask-based `OLED subpixels` /
`OLED drive`:
- `center` null: what the tutorial animates; everything below follows it by expression.
- `fake screen` adjustment layer, the tutorial's effect stack in order:
  1-3. Grid x3 (Width & Height Sliders, 3 x 3, border 2) in red, green and blue, blending Soft Light, each anchor offset
       one pixel further so the three colours interleave into RGB subpixels.
  4.   Grid black, 4 x 4, border 2, blending Darken: the dark gaps between pixels; down to 28% (the tutorial's fix for the
       moire rings); here 60% so the OLED dominates (matt).
  5.   Gaussian Blur 2: softens the grid.
  6.   Bulge the size of the comp (radii 540 x 960), height 1.5, centre = the `center` null (expression): fakes the
       curve of a screen filmed close up.
  7.   Chromatic aberration (the tutorial uses ProductionCrate's free plugin; here Craft Chromatic, Radial), amount 15,
       centre = the `center` null (expression).
- The tutorial's fake depth of field (radial Gradient Ramp as a blur map for Camera Lens Blur, start/end linked to
  the null) is left out on purpose: our 3D cameras already do real depth of field (matt: "we are using a camera").
Rerunning deletes and remakes `center` and `fake screen`.
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
MAIN = 1
W, H = 1080, 1920
GRIDS = [("#ff0000", 0, 6, 100), ("#00ff00", 1, 6, 100), ("#0000ff", 2, 6, 100), ("#000000", 0, 10, 60)]  # colour, anchor x, blend, opacity
BULGE_H, ABERRATION = 1.5, 15
CENTER_EXPR = 'var p=thisComp.layer("center").transform.position;[p[0]/thisComp.width,p[1]/thisComp.height]'


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def main():
    info = json.loads(cli('exec', 'comp.info', json.dumps({"comp": MAIN})).stdout)
    dur = info['duration']
    old = [l['id'] for l in info['layers'] if l['name'] in ('center', 'fake screen', 'OLED subpixels', 'OLED drive')]
    st = [{"id": "comp.open", "params": {"comp": MAIN}}]
    if old:
        st.append({"id": "edit.clear", "params": {"layers": old}})
    st += [{"id": "layer.newAdjustment", "params": {"name": "fake screen"}},
           {"id": "layer.arrange", "params": {"layers": ["fake screen"], "above": "P03 card cuts", "to": "forward"}},
           {"id": "layer.timing", "params": {"layers": ["fake screen"], "out": round(dur, 4)}}]
    for i, (col, ax, blend, op) in enumerate(GRIDS, 1):
        st += [{"id": "effect.apply", "params": {"effect": "Grid", "layers": ["fake screen"]}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/sizeFrom", "value": 2}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/width", "value": 3 if i < 4 else 4}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/height", "value": 3 if i < 4 else 4}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/border", "value": 2}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/anchor", "value": [ax, 0]}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/color", "value": col}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/blendingMode", "value": blend}},
               {"id": "prop.set", "params": {"layer": "fake screen", "path": f"effects/#{i}/opacity", "value": op}}]
    st += [{"id": "effect.apply", "params": {"effect": "Gaussian Blur", "layers": ["fake screen"]}},
           {"id": "prop.set", "params": {"layer": "fake screen", "path": "effects/#5/blurriness", "value": 2}},
           {"id": "effect.apply", "params": {"effect": "Bulge", "layers": ["fake screen"]}},
           {"id": "prop.set", "params": {"layer": "fake screen", "path": "effects/#6/hradius", "value": W / 2}},
           {"id": "prop.set", "params": {"layer": "fake screen", "path": "effects/#6/vradius", "value": H / 2}},
           {"id": "prop.set", "params": {"layer": "fake screen", "path": "effects/#6/height", "value": BULGE_H}},
           {"id": "prop.setExpression", "params": {"layer": "fake screen", "path": "effects/#6/center", "expression":
               "// Bulge centre follows the `center` null (the tutorial's pick whip), as a fraction of the frame.\n" + CENTER_EXPR}},
           {"id": "effect.apply", "params": {"effect": "Craft Chromatic", "layers": ["fake screen"]}},
           {"id": "prop.set", "params": {"layer": "fake screen", "path": "effects/#7/amount", "value": ABERRATION}},
           {"id": "prop.setExpression", "params": {"layer": "fake screen", "path": "effects/#7/center", "expression":
               "// Chromatic aberration radiates from the `center` null, as the tutorial's.\n" + CENTER_EXPR}},
           {"id": "layer.newNull", "params": {"name": "center"}},
           {"id": "prop.set", "params": {"layer": "center", "path": "transform/position", "value": [W / 2, H / 2, 0]}},
           {"id": "layer.timing", "params": {"layers": ["center"], "out": round(dur, 4)}},
           {"id": "file.save", "params": {}}]
    path = os.path.join(tempfile.gettempdir(), "kin_fakescreen.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])
    print("fake screen built: 4 grids, blur 2, bulge 1.5, aberration 15, centred on the `center` null")


if __name__ == '__main__':
    main()
