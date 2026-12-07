"""red bust intro (matt, 2026-12-02): a new comp cut like references/redBustIntro/reference.mp4 (the red bust video,
x.com/asukagrypr/status/2127552942899392632), on its song, with one generated red bust per person
(tools/red_bust_gen.py, media/redBust/): Tyson Fury, Christy, Christy Jr, Daniel, Ridouan Taghi, the Dutch connections
and the Italians of the super cartel.

    python projects/kinahan-true-crime/red_bust_intro.py

Cuts are the reference's own (ffmpeg scdet, references/redBustIntro/cuts15.txt): the song is 144 BPM, one beat every
0.4167 s, and the reference cuts or pops on the beat. Its sections, and what goes in each here:
  0.000  black (reference: typed line)                     -> black
  0.917  a different bust on each beat                      -> fury, christy, christy_jr, daniel
  2.500  extreme side close-ups, pushing in, one per beat   -> taghi, daniel, christy, fury
  4.208  one bust, something pops in beside him per beat    -> taghi, punching in on each beat
  6.708  horizontal strips of eyes                          -> christy / daniel / christy_jr strips, reshuffled at 7.083
  7.500  full figure, pops per beat                         -> the Dutch connections
  9.583  side close-up pushing in                           -> daniel
  11.208 split strips                                       -> taghi / christy_jr, then daniel / fury at 11.625
  12.042 bust, pops per beat                                -> the Italians
  13.708 side close-ups, one per beat                       -> christy, christy_jr, fury
  15.042 bust, pops per beat                                -> fury
  17.083 vertical panels sliding in per beat                -> christy, daniel, christy_jr, taghi
  18.708 red, typed lines (reference: its own copy)         -> red, empty until matt gives the words
  21.583 black to the end                                   -> black
Built once: if the comp already exists this refuses (edit it in place by layer, never clear and rebuild it).
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
COMP = "red bust intro"
W, H, FPS = 1080, 1920, 30
DUR = 24.333
SONG = "red_bust_song.wav"
IW, IH = 1536, 2752
FIT = 100 * W / IW
RED = "#e3000f"
FACE = {"fury": (0.50, 0.47), "christy": (0.50, 0.50), "christy_jr": (0.48, 0.50), "daniel": (0.42, 0.46),
        "taghi": (0.50, 0.53), "dutch": (0.50, 0.40), "italians": (0.50, 0.38)}
BEAT = 0.4167

BUSTS = [("fury", 0.917, 1.333), ("christy", 1.333, 1.75), ("christy_jr", 1.75, 2.167), ("daniel", 2.167, 2.5)]
CLOSE = [("taghi", 2.5, 3.0, 1), ("daniel", 3.0, 3.417, -1), ("christy", 3.417, 3.833, 1), ("fury", 3.833, 4.208, -1),
         ("daniel", 9.583, 11.208, 1),
         ("christy", 13.708, 14.208, -1), ("christy_jr", 14.208, 14.625, 1), ("fury", 14.625, 15.042, -1)]
POPS = [("taghi", 4.208, 6.708, [4.625, 5.042, 5.458, 5.875, 6.25]),
        ("dutch", 7.5, 9.583, [7.917, 8.333, 8.75, 9.125]),
        ("italians", 12.042, 13.708, [12.5, 12.917, 13.333]),
        ("fury", 15.042, 17.083, [15.458, 15.833, 16.25])]
STRIPS = [(6.708, 7.083, ["christy", "daniel", "christy_jr"]), (7.083, 7.5, ["christy_jr", "christy", "daniel"]),
          (11.208, 11.625, ["taghi", "christy_jr"]), (11.625, 12.042, ["daniel", "fury"])]
PANELS = (17.083, 18.708, [("christy", 17.083), ("daniel", 17.5), ("christy_jr", 17.917), ("taghi", 18.25)])
RED_END = 21.583


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_redbust.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def place(name, who, a0, a1, scale, cx, cy, expr=None, mask=None):
    fx, fy = FACE[who]
    st = [{"id": "layer.addItem", "params": {"item": f"red_bust_{who}.png", "index": 1}},
          {"id": "layer.rename", "params": {"layer": f"red_bust_{who}.png", "name": name}},
          {"id": "layer.timing", "params": {"layers": [name], "in": 0}},
          {"id": "layer.timing", "params": {"layers": [name], "out": round(a1, 4)}},
          {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/anchor", "value": [round(fx * IW, 1), round(fy * IH, 1)]}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/position", "value": [cx, cy]}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/scale", "value": [round(scale, 2)] * 2}}]
    if expr:
        st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": expr}})
    if mask:
        st.append({"id": "layer.addMask", "params": {"layer": name, "shape": "rect", "rect": mask}})
    return st


def top(who, scale):
    return round(FACE[who][1] * IH * scale / 100, 1)


def band(who, scale, cx, cy, y0, y1, x0=0, x1=W):
    fx, fy = FACE[who]
    s = scale / 100
    ax, ay = fx * IW, fy * IH
    lx0, lx1 = ax + (x0 - cx) / s, ax + (x1 - cx) / s
    ly0, ly1 = ay + (y0 - cy) / s, ay + (y1 - cy) / s
    return [round(lx0, 1), round(ly0, 1), round(lx1 - lx0, 1), round(ly1 - ly0, 1)]


def main():
    if not cli('exec', 'project.usage', json.dumps({"items": [COMP]})).returncode:
        sys.exit(f'"{COMP}" already exists: edit it in place by layer, never clear and rebuild it')
    for who in FACE:
        n = f"red_bust_{who}.png"
        if cli('exec', 'project.usage', json.dumps({"items": [n]})).returncode:
            cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/redBust/{n}"]}))
    if cli('exec', 'project.usage', json.dumps({"items": [SONG]})).returncode:
        cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/redBust/{SONG}"]}))

    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": FPS, "duration": DUR,
                                        "background": [0, 0, 0], "open": True}},
          {"id": "layer.addItem", "params": {"item": SONG, "index": 1}},
          {"id": "layer.rename", "params": {"layer": SONG, "name": "song"}},
          {"id": "layer.newSolid", "params": {"name": "red", "color": RED, "width": W, "height": H}},
          {"id": "layer.timing", "params": {"layers": ["red"], "in": 0}},
          {"id": "layer.timing", "params": {"layers": ["red"], "out": RED_END}},
          {"id": "layer.timing", "params": {"layers": ["red"], "in": 0.917}}]
    push = lambda s, k: (f"// Slow push in, {k * 100:.0f}% over the shot.\n"
                         f"var u=(time-inPoint)/(outPoint-inPoint),s={s:.2f}*(1+{k}*u);[s,s]")
    for i, (who, a0, a1) in enumerate(BUSTS):
        st += place(f"bust{i + 1}_{who}", who, a0, a1, FIT * 1.0, W / 2, top(who, FIT), push(FIT, 0.04))
    for i, (who, a0, a1, side) in enumerate(CLOSE):
        st += place(f"close{i + 1}_{who}", who, a0, a1, FIT * 3.4, W / 2 + side * 260, H * 0.50, push(FIT * 3.4, 0.08))
    for i, (who, a0, a1, beats) in enumerate(POPS):
        e = (f"// Punches in 6% on each beat of the reference ({', '.join(str(b) for b in beats)}).\n"
             f"var b=[{','.join(str(b) for b in beats)}],n=0;for(var j=0;j<b.length;j++)if(time>=b[j])n++;"
             f"var s={FIT * 1.05:.2f}*(1+0.06*n);[s,s]")
        st += place(f"pop{i + 1}_{who}", who, a0, a1, FIT * 1.05, W / 2, top(who, FIT * 1.05), e)
    for i, (a0, a1, people) in enumerate(STRIPS):
        h = H / len(people)
        for j, who in enumerate(people):
            cy = h * j + h / 2
            sc = FIT * 3.0
            st += place(f"strip{i + 1}_{j + 1}_{who}", who, a0, a1, sc, W / 2, cy, push(sc, 0.05),
                        band(who, sc, W / 2, cy, h * j, h * (j + 1)))
    p0, p1, panels = PANELS
    pw = W / 3
    for j, (who, t) in enumerate(panels):
        col = j % 3
        cx = pw * col + pw / 2
        sc = FIT * 2.4
        st += place(f"panel{j + 1}_{who}", who, t, p1, sc, cx, H / 2, push(sc, 0.05),
                    band(who, sc, cx, H / 2, 0, H, pw * col, pw * (col + 1)))
        st.append({"id": "prop.setExpression", "params": {"layer": f"panel{j + 1}_{who}", "path": "transform/position",
                   "expression": f"// Slides up into its panel over 4 frames.\nvar u=Math.min(1,(time-inPoint)/0.133);u=1-Math.pow(1-u,3);[{cx:.1f},{H / 2:.1f}+{H}*(1-u)]"}})
    st += [{"id": "layer.arrange", "params": {"layers": ["song"], "to": "back"}},
           {"id": "file.save", "params": {}}]
    run(st)
    print(f'"{COMP}" built: {DUR} s, {W}x{H} at {FPS} fps')


if __name__ == '__main__':
    main()
