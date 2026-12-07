"""red bust intro wide (matt, 2026-12-02): the red bust intro's edit (red_bust_intro.py, cut like
references/redBustIntro/reference.mp4 on its song) at 1920x1080, built from the relit comps "<who> relit"
(Relight Pass under-chin arc, depth of field, glitch hits, FilmMatch, slight turn anchored at the bottom).

    python projects/kinahan-true-crime/red_bust_intro_wide.py

Same sections and beats as the vertical one: busts per beat, side close-ups pushing in, a bust punching in per beat,
horizontal strips of eyes, vertical eye panels sliding in. The Dutch connection is gacanin; the Italians' section is
imperiale then carbone. Each shot shows the middle of its relit comp (its 4 s light arc centred on the shot).
Built once: if the comp already exists this refuses (edit it in place by layer, never clear and rebuild it).
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
COMP = "red bust intro wide"
W, H, FPS = 1920, 1080, 30
DUR = 24.333
SONG = "red_bust_song.wav"
RED = "#e3000f"
LIT = 4.0
EYES = {"daniel": (963.2, 446.2), "carbone": (958.6, 493.2), "christy": (959.3, 439.1), "christy_jr": (958.3, 507.9),
        "fury": (963.5, 463.7), "gacanin": (968.4, 430.6), "imperiale": (951.3, 476.2), "taghi": (954.1, 500.6)}

BUSTS = [("fury", 0.917, 1.333), ("christy", 1.333, 1.75), ("christy_jr", 1.75, 2.167), ("daniel", 2.167, 2.5)]
CLOSE = [("taghi", 2.5, 3.0, 1), ("daniel", 3.0, 3.417, -1), ("christy", 3.417, 3.833, 1), ("fury", 3.833, 4.208, -1),
         ("daniel", 9.583, 11.208, 1),
         ("christy", 13.708, 14.208, -1), ("christy_jr", 14.208, 14.625, 1), ("fury", 14.625, 15.042, -1)]
POPS = [("taghi", 4.208, 6.708, [4.625, 5.042, 5.458, 5.875, 6.25]),
        ("gacanin", 7.5, 9.583, [7.917, 8.333, 8.75, 9.125]),
        ("imperiale", 12.042, 12.917, [12.5]),
        ("carbone", 12.917, 13.708, [13.333]),
        ("fury", 15.042, 17.083, [15.458, 15.833, 16.25])]
STRIPS = [(6.708, 7.083, ["christy", "daniel", "christy_jr"]), (7.083, 7.5, ["christy_jr", "christy", "daniel"]),
          (11.208, 11.625, ["taghi", "christy_jr"]), (11.625, 12.042, ["daniel", "fury"])]
PANELS = (17.083, 18.708, [("christy", 17.083), ("daniel", 17.5), ("christy_jr", 17.917), ("taghi", 18.25)])
RED_END = 21.583


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_redbust_wide.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def place(name, who, a0, a1, scale, cx, cy, anchor, expr=None, mask=None):
    start = round(a0 - (LIT / 2 - (a1 - a0) / 2), 4)
    st = [{"id": "layer.addItem", "params": {"item": f"{who} relit", "index": 1, "time": start,
                                             "in": round(a0, 4), "out": round(a1, 4)}},
          {"id": "layer.rename", "params": {"layer": f"{who} relit", "name": name}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/anchor", "value": list(anchor)}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/position", "value": [round(cx, 1), round(cy, 1)]}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/scale", "value": [round(scale, 2)] * 2}}]
    if expr:
        st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": expr}})
    if mask:
        st.append({"id": "layer.addMask", "params": {"layer": name, "shape": "rect", "rect": mask}})
    return st


def band(anchor, scale, cx, cy, y0, y1, x0=0, x1=W):
    s = scale / 100
    ax, ay = anchor
    lx0, lx1 = ax + (x0 - cx) / s, ax + (x1 - cx) / s
    ly0, ly1 = ay + (y0 - cy) / s, ay + (y1 - cy) / s
    return [round(lx0, 1), round(ly0, 1), round(lx1 - lx0, 1), round(ly1 - ly0, 1)]


def main():
    if not cli('exec', 'project.usage', json.dumps({"items": [COMP]})).returncode:
        sys.exit(f'"{COMP}" already exists: edit it in place by layer, never clear and rebuild it')
    push = lambda s, k: (f"var u=(time-inPoint)/(outPoint-inPoint),s={s:.2f}*(1+{k}*u);[s,s]")
    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": FPS, "duration": DUR,
                                        "background": [0, 0, 0], "open": True}},
          {"id": "layer.addItem", "params": {"item": SONG, "index": 1}},
          {"id": "layer.rename", "params": {"layer": SONG, "name": "song"}},
          {"id": "layer.newSolid", "params": {"name": "red", "color": RED, "width": W, "height": H}},
          {"id": "layer.timing", "params": {"layers": ["red"], "in": 0}},
          {"id": "layer.timing", "params": {"layers": ["red"], "out": RED_END}},
          {"id": "layer.timing", "params": {"layers": ["red"], "in": 0.917}}]
    centre = (W / 2, H / 2)
    for i, (who, a0, a1) in enumerate(BUSTS):
        st += place(f"bust{i + 1}_{who}", who, a0, a1, 100, W / 2, H / 2, centre, push(100, 0.04))
    for i, (who, a0, a1, side) in enumerate(CLOSE):
        ex, ey = EYES[who]
        face = (ex, ey + 60)
        st += place(f"close{i + 1}_{who}", who, a0, a1, 320, W / 2 + side * 460, H * 0.5, face, push(320, 0.08))
    for i, (who, a0, a1, beats) in enumerate(POPS):
        e = (f"var b=[{','.join(str(b) for b in beats)}],n=0;for(var j=0;j<b.length;j++)if(time>=b[j])n++;"
             f"var s=105*(1+0.06*n);[s,s]")
        st += place(f"pop{i + 1}_{who}", who, a0, a1, 105, W / 2, H / 2, centre, e)
    for i, (a0, a1, people) in enumerate(STRIPS):
        h = H / len(people)
        for j, who in enumerate(people):
            cy = h * j + h / 2
            sc = 320
            eyes = EYES[who]
            st += place(f"strip{i + 1}_{j + 1}_{who}", who, a0, a1, sc, W / 2, cy, eyes, push(sc, 0.05),
                        band(eyes, sc, W / 2, cy, h * j, h * (j + 1)))
    p0, p1, panels = PANELS
    pw = W / len(panels)
    for j, (who, t) in enumerate(panels):
        cx = pw * j + pw / 2
        sc = 260
        eyes = EYES[who]
        name = f"panel{j + 1}_{who}"
        st += place(name, who, t, p1, sc, cx, H / 2, eyes, push(sc, 0.05), band(eyes, sc, cx, H / 2, 0, H, pw * j, pw * (j + 1)))
        st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/position",
                   "expression": f"var u=Math.min(1,(time-inPoint)/0.133);u=1-Math.pow(1-u,3);[{cx:.1f},{H / 2:.1f}+{H}*(1-u)]"}})
    st += [{"id": "layer.arrange", "params": {"layers": ["song"], "to": "back"}},
           {"id": "file.save", "params": {}}]
    run(st)
    print(f'"{COMP}" built: {DUR} s, {W}x{H} at {FPS} fps')


if __name__ == '__main__':
    main()
