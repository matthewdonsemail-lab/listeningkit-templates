"""Red bust trailer fixes (matt, 2026-12-02): "get rid of the fingerprints and the lines", and "inside of the news clippings
do the shifting depth of field around it".

    python tools/red_bust_dof.py

- Every smudges layer (the 8 "<who> relit" comps and the "rb clip NN" comps) is pointed at
  media/redBust/overlay/smudges_only_1920x1080.png (tools/red_bust_smudges.py): the same smudges, no fingerprints or lines.
- Each clipping comp gets a shifting depth of field, under its lens bulge and LCD:
  `dof map` (hidden) is a radial Gradient Ramp, black on the highlighted phrase (which sits at the page's drifting
  position), white 760 px out; its centre wanders along the line. `dof` is an adjustment layer with Camera Lens Blur
  (radius 22, circle iris) reading that map. Its focal distance racks: out of focus on the phrase as the shot opens, the
  focus pulling onto the phrase as the red marker wipes across it, then drifting a little off and back.
Skips comps that already have `dof`.
"""
import json, os, re, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
ONLY = "smudges_only_1920x1080.png"
PEOPLE = ["daniel", "carbone", "christy", "christy_jr", "fury", "gacanin", "imperiale", "taghi"]


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def call(cmd, params):
    r = cli('exec', cmd, json.dumps(params))
    if r.returncode:
        sys.exit(f"{cmd} failed: {r.stdout[-400:]} {r.stderr[-400:]}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_rbdof_{tag}.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit(f"{tag} failed: " + bad + r.stderr[-800:])


def smudges(comp):
    ls = call('comp.info', {"comp": comp})['layers']
    st = [{"id": "layer.replaceSource", "params": {"comp": comp, "layer": l['id'], "item": ONLY}}
          for l in ls if l['type'] == 'Footage' and 'smudge' in l['name']]
    if st:
        run(st, "sm_" + comp.replace(" ", "_"))
    return len(st)


def dof(name):
    ls = call('comp.info', {"comp": name})['layers']
    if any(l['name'] == 'dof' for l in ls):
        return print(f"{name}: depth of field already there")
    pos = call('prop.get', {"comp": name, "layer": "page", "path": "transform/position"})['expression'].split('\n')[-1]
    wipe = call('prop.get', {"comp": name, "layer": "marker", "path": "transform/scale"})['expression']
    w0 = float(re.search(r'\(time-([0-9.]+)\)/0\.3', wipe).group(1))
    run([{"id": "comp.open", "params": {"comp": name}},
         {"id": "layer.newSolid", "params": {"name": "dof map", "color": "#ffffff", "width": 1920, "height": 1080}},
         {"id": "layer.arrange", "params": {"layers": ["dof map"], "above": "marker"}},
         {"id": "layer.setSwitch", "params": {"layers": ["dof map"], "switch": "video", "value": False}},
         {"id": "effect.apply", "params": {"effect": "Gradient Ramp", "layers": ["dof map"]}},
         {"id": "prop.set", "params": {"layer": "dof map", "path": "effects/#1/startColor", "value": [0, 0, 0, 1]}},
         {"id": "prop.set", "params": {"layer": "dof map", "path": "effects/#1/endColor", "value": [1, 1, 1, 1]}},
         {"id": "prop.set", "params": {"layer": "dof map", "path": "effects/#1/shape", "value": 1}},
         {"id": "prop.setExpression", "params": {"layer": "dof map", "path": "effects/#1/start", "expression":
             "// depth map: nearest (black) on the highlighted phrase, which sits at the page's drifting position, "
             "wandering along the line (matt: shifting depth of field)\n"
             f"var p={pos};[(p[0]+140*Math.sin(time*1.1))/1920,(p[1]+18*Math.sin(time*0.7))/1080]"}},
         {"id": "prop.setExpression", "params": {"layer": "dof map", "path": "effects/#1/end", "expression":
             "var s=effect(\"Gradient Ramp\")(\"Start of Ramp\");[s[0]+760/1920,s[1]]"}},
         {"id": "layer.newAdjustment", "params": {"name": "dof"}},
         {"id": "layer.arrange", "params": {"layers": ["dof"], "above": "dof map"}},
         {"id": "effect.apply", "params": {"effect": "Camera Lens Blur", "layers": ["dof"]}}], name.replace(" ", "_") + "_a")
    mid = next(l['id'] for l in call('comp.info', {"comp": name})['layers'] if l['name'] == 'dof map')
    run([{"id": "comp.open", "params": {"comp": name}},
         {"id": "prop.set", "params": {"layer": "dof", "path": "effects/#1/blurRadius", "value": 22}},
         {"id": "prop.set", "params": {"layer": "dof", "path": "effects/#1/irisProperties/irisShape", "value": 8}},
         {"id": "prop.set", "params": {"layer": "dof", "path": "effects/#1/blurMap/blurMapLayer", "value": mid}},
         {"id": "prop.set", "params": {"layer": "dof", "path": "effects/#1/blurMap/placement", "value": 1}},
         {"id": "prop.setExpression", "params": {"layer": "dof", "path": "effects/#1/blurMap/blurFocalDistance", "expression":
             f"// shifting depth of field: out of focus on the phrase as the shot opens, pulling onto it as the red marker "
             f"wipes across ({w0:.2f} s), then drifting a little off and back (matt)\n"
             f"var u=Math.max(0,Math.min(1,(time-{max(0.0, w0 - 0.35):.3f})/0.6));u=u*u*(3-2*u);"
             f"150*(1-u)+u*(22+22*Math.sin(time*2.3))"}},
         {"id": "file.save", "params": {}}], name.replace(" ", "_") + "_b")
    print(f"{name}: shifting depth of field, focus lands on the phrase at {w0:.2f} s")


def main():
    if cli('exec', 'project.usage', json.dumps({"items": [ONLY]})).returncode:
        call('file.import', {"paths": [f"{HERE}/media/redBust/overlay/{ONLY}"]})
    clips = [f"rb clip {k:02d}" for k in range(1, 40)
             if not cli('exec', 'project.usage', json.dumps({"items": [f"rb clip {k:02d}"]})).returncode]
    n = sum(smudges(f"{w} relit") for w in PEOPLE) + sum(smudges(c) for c in clips)
    print(f"{n} smudges layers now smudges only (no fingerprints or lines)")
    for c in clips:
        dof(c)
    call('file.save', {})


if __name__ == '__main__':
    main()
