"""red bust trailer (matt, 2026-12-02): Nicola Tallant talking over the relit faces, cut with close-ups on red-highlighted
words in the news clippings, 1920x1080.

    python projects/kinahan-true-crime/red_bust_trailer.py

Audio: media/redBust/vo/red_bust_mix.wav (tools/red_bust_vo.py: her lines from Crime World over the clean song).
Shots cut on her words (red_bust_vo.json). Faces are the "<who> relit" comps (relight arc, S-curve, smudges, depth of
field, glitch hits, FilmMatch), framed like red_bust_intro_wide.py. Each clipping close-up is its own precomp
"rb clip NN": the article page drifting past the phrase, a red marker wiping across it in Multiply as she says it, the
smudges overlay and FilmMatch on top. On every cut: an exposure ramp and a white 16 mm burn with its Multiply tint,
the same pattern as tools/film_fx.py. Word boxes come from tools/clipping_words.py (clippings/articles/words.json).
Built once: if the comp already exists this refuses.
"""
import json, math, os, random, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
COMP = "red bust trailer"
W, H, FPS = 1920, 1080, 30
MIX = "red_bust_mix.wav"
LIT = 4.0
HANDLE = 0.3
MARKER = "#ff1a1a"
PAPER = "#f3f1ec"
EYES = {"daniel": (963.2, 446.2), "carbone": (958.6, 493.2), "christy": (959.3, 439.1), "christy_jr": (958.3, 507.9),
        "fury": (963.5, 463.7), "gacanin": (968.4, 430.6), "imperiale": (951.3, 476.2), "taghi": (954.1, 500.6)}
FPS_SRC = 24000 / 1001
BURNS = [("16mmBurn2_SoftLight", 41, 48), ("16mmBurn3_SoftLight", 61, 73), ("16mmBurn3_SoftLight", 78, 86),
         ("16mmTransition1_ColorDodge", 1, 19), ("16mmTransition2_ColorDodge", 2, 17)]
EXP_PEAK, TINT_OPACITY, MAX_L = 1.4, 30, 0.33
DUR = 61.59

# (start, end, kind, args); clip args: (article, words in its OCR line, phrase to highlight, time she says it)
SHOTS = [
    (0.0, 1.40, "clip", ("irishtimes_supercartel_life", "Key Daniel Kinahan ally", "European", 1.05)),
    (1.40, 3.20, "clip", ("irishtimes_supercartel_life", "cartel' jailed", "cartel'", 1.62)),
    (3.20, 4.80, "bust", "christy"),
    (4.80, 7.20, "close", ("christy", 1)),
    (7.20, 9.25, "clip", ("olive_2010", "Crime lynchpin", "'Christy' Kinahan", 7.45)),
    (9.25, 11.20, "pop", ("christy", [10.16])),
    (11.20, 12.50, "clip", ("bellingcat_visas", "founder Christy Kinahan", "Christy Kinahan", 11.26)),
    (12.50, 14.00, "bust", "christy"),
    (14.00, 15.69, "clip", ("bellingcat_visas", "Welcome to Dubai", "Kinahan Cartel's", 14.16)),
    (15.69, 17.15, "clip", ("olive_2010", "his two sons", "two sons", 16.8)),
    (17.15, 17.75, "bust", "daniel"),
    (17.75, 19.25, "bust", "christy_jr"),
    (19.25, 21.95, "strip", ["christy", "daniel", "christy_jr"]),
    (21.95, 23.30, "close", ("daniel", -1)),
    (23.30, 25.50, "clip", ("irishtimes_arrest", "Cartel leader Daniel", "arrested in Dubai", 23.6)),
    (25.50, 26.95, "pop", ("daniel", [25.55])),
    (26.95, 29.90, "clip", ("national_arrest", "faces extradition", "faces extradition to Ireland", 27.01)),
    (29.90, 31.60, "clip", ("irishtimes_supercartel_life", "Ridouan Taghi had lived", "Ridouan Taghi", 30.1)),
    (31.60, 32.60, "bust", "taghi"),
    (32.60, 34.40, "close", ("taghi", 1)),
    (34.40, 37.40, "pop", ("gacanin", [34.92, 36.32])),
    (37.40, 39.30, "clip", ("occrp_imperiale", "Raffaele Imperiale, 46", "Raffaele Imperiale", 37.76)),
    (39.30, 40.90, "bust", "imperiale"),
    (40.90, 42.00, "clip", ("ansa_imperiale_dubai", "trafficker arrested", "arrested in Dubai", 41.2)),
    (42.00, 43.90, "pop", ("carbone", [42.81])),
    (43.90, 45.60, "close", ("imperiale", -1)),
    (45.60, 47.10, "close", ("daniel", 1)),
    (47.10, 48.65, "bust", "fury"),
    (48.65, 50.70, "close", ("fury", -1)),
    (50.70, 53.90, "pop", ("fury", [51.3, 52.08])),
    (53.90, 55.20, "close", ("daniel", 1)),
    (55.20, 58.85, "panels", [("christy", 55.20), ("daniel", 55.82), ("christy_jr", 56.6), ("taghi", 57.06)]),
]


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_rbtrailer_{tag}.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit(f"{tag} failed: " + bad + r.stderr[-800:])


def have(item):
    return not cli('exec', 'project.usage', json.dumps({"items": [item]})).returncode


def ensure(paths):
    for p in paths:
        if not have(os.path.basename(p)):
            cli('exec', 'file.import', json.dumps({"paths": [p]}))
        if not have(os.path.basename(p)):
            sys.exit("not imported: " + p)


WORDS = json.load(open(f"{HERE}/clippings/articles/words.json", encoding="utf-8"))


def phrase_box(article, line, phrase, ink=True):
    for t, x0, y0, x1, y1, _ in WORDS[article]:
        if line.lower() in t.lower():
            i = t.lower().find(phrase.lower())
            if i < 0:
                sys.exit(f"{article}: '{phrase}' not in '{t}'")
            cw = (x1 - x0) / len(t)
            guess = (x0 + cw * i, y0, x0 + cw * (i + len(phrase)), y1)
            if not ink:
                return guess
            words = ink_words(article, x0, y0, x1, y1)
            toks = t.split()
            if len(words) != len(toks):
                a = min(words, key=lambda w: abs(w[0] - guess[0]))[0]
                b = min(words, key=lambda w: abs(w[1] - guess[2]))[1]
                return a, y0, b, y1
            w0 = len(t[:i].split())
            n = len(phrase.split())
            return words[w0][0], y0, words[w0 + n - 1][1], y1
    sys.exit(f"{article}: no line with '{line}'")


def ink_words(article, x0, y0, x1, y1):
    from PIL import Image
    import numpy as np
    im = np.asarray(Image.open(f"{HERE}/clippings/articles/{article}.png").convert("L"), dtype=np.float32)
    pad = 6
    crop = im[y0:y1, max(0, x0 - pad):x1 + pad]
    bg = np.percentile(crop, 90)
    col = ((bg - crop) > 60).sum(0) > 0
    gap = max(4, int((y1 - y0) * 0.22))
    words, start, run = [], None, 0
    for j, c in enumerate(col):
        if c:
            if start is None:
                start = j
            run = 0
            last = j
        elif start is not None:
            run += 1
            if run >= gap:
                words.append((start, last + 1))
                start, run = None, 0
    if start is not None:
        words.append((start, last + 1))
    ox = max(0, x0 - pad)
    return [(a + ox, b + ox) for a, b in words]


def geo(k, t0, t1, article, line, phrase, said, rng, ink=True):
    dur = round(t1 - t0 + 2 * HANDLE, 4)
    px0, py0, px1, py1 = phrase_box(article, line, phrase, ink)
    pw, ph = px1 - px0, py1 - py0
    s = max(1.1, min(2.4, 1920 / (pw * 2.4)))
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    tilt = rng.uniform(-3, 3)
    v = rng.choice([-1, 1]) * 40
    pos = f"[960+{v}*(time-{dur / 2:.3f}),{H / 2}]"
    a = math.radians(tilt)
    ox, oy = (px0 - 10 - cx) * s * math.cos(a), (px0 - 10 - cx) * s * math.sin(a)
    hw, hh = round((pw + 20) * s), round(ph * s * 1.05)
    w0 = max(0.08, said - t0 + HANDLE - 0.1)
    return dict(dur=dur, s=s, cx=cx, cy=cy, tilt=tilt, v=v, pos=pos, ox=ox, oy=oy, hw=hw, hh=hh, w0=w0)


def clip_comp(k, t0, t1, article, line, phrase, said, rng):
    name = f"rb clip {k:02d}"
    g = geo(k, t0, t1, article, line, phrase, said, rng)
    dur, s, cx, cy, tilt, v, pos, ox, oy, hw, hh, w0 = (g[x] for x in "dur s cx cy tilt v pos ox oy hw hh w0".split())
    st = [{"id": "comp.new", "params": {"name": name, "width": W, "height": H, "frameRate": FPS, "duration": dur,
                                        "background": [0.93, 0.92, 0.9], "open": True}},
          {"id": "layer.newSolid", "params": {"name": "paper", "color": PAPER, "width": W, "height": H}},
          {"id": "layer.addItem", "params": {"item": f"{article}.png", "index": 1}},
          {"id": "layer.rename", "params": {"layer": f"{article}.png", "name": "page"}},
          {"id": "prop.set", "params": {"layer": "page", "path": "transform/anchor", "value": [round(cx, 1), round(cy, 1)]}},
          {"id": "prop.set", "params": {"layer": "page", "path": "transform/scale", "value": [round(s * 100, 2)] * 2}},
          {"id": "prop.set", "params": {"layer": "page", "path": "transform/rotation", "value": round(tilt, 2)}},
          {"id": "prop.setExpression", "params": {"layer": "page", "path": "transform/position", "expression":
              f"// {article}: drifting {v} px/s past '{phrase}', centred on it mid-shot.\n{pos}"}},
          {"id": "layer.newSolid", "params": {"name": "marker", "color": MARKER, "width": hw, "height": hh}},
          {"id": "layer.setBlendMode", "params": {"layers": ["marker"], "mode": "Multiply"}},
          {"id": "prop.set", "params": {"layer": "marker", "path": "transform/anchor", "value": [0, hh / 2]}},
          {"id": "prop.set", "params": {"layer": "marker", "path": "transform/rotation", "value": round(tilt, 2)}},
          {"id": "prop.set", "params": {"layer": "marker", "path": "transform/opacity", "value": 85}},
          {"id": "prop.setExpression", "params": {"layer": "marker", "path": "transform/position", "expression":
              f"var p={pos};[p[0]+{ox:.1f},p[1]+{oy:.1f}]"}},
          {"id": "prop.setExpression", "params": {"layer": "marker", "path": "transform/scale", "expression":
              f"// red marker wiping across '{phrase}' as she says it ({said:.2f} s in the trailer).\n"
              f"var u=Math.max(0,Math.min(1,(time-{w0:.3f})/0.3));u=1-Math.pow(1-u,3);[100*u,100]"}},
          {"id": "layer.addItem", "params": {"item": "smudges_1920x1080.png", "index": 1}},
          {"id": "layer.rename", "params": {"layer": "smudges_1920x1080.png", "name": "smudges"}},
          {"id": "layer.setBlendMode", "params": {"layers": ["smudges"], "mode": "Screen"}},
          {"id": "prop.set", "params": {"layer": "smudges", "path": "transform/opacity", "value": 35}},
          {"id": "layer.newAdjustment", "params": {"name": "filmmatch"}},
          {"id": "layer.arrange", "params": {"layers": ["filmmatch"], "to": "front"}},
          {"id": "effect.apply", "params": {"effect": "FilmMatch", "layers": ["filmmatch"]}}]
    return name, st


def place(name, item, start, a0, a1, scale, cx, cy, anchor, expr=None, mask=None):
    st = [{"id": "layer.addItem", "params": {"item": item, "index": 1, "time": round(start, 4),
                                             "in": round(a0, 4), "out": round(a1, 4)}},
          {"id": "layer.rename", "params": {"layer": item, "name": name}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/anchor", "value": list(anchor)}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/position", "value": [round(cx, 1), round(cy, 1)]}},
          {"id": "prop.set", "params": {"layer": name, "path": "transform/scale", "value": [round(scale, 2)] * 2}}]
    if expr:
        st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression": expr}})
    if mask:
        st.append({"id": "layer.addMask", "params": {"layer": name, "shape": "rect", "rect": mask}})
    return st


def face(name, who, a0, a1, *rest, **kw):
    start = a0 - (LIT / 2 - (a1 - a0) / 2)
    return place(name, f"{who} relit", start, a0, a1, *rest, **kw)


def band(anchor, scale, cx, cy, y0, y1, x0=0, x1=W):
    s = scale / 100
    ax, ay = anchor
    lx0, lx1 = ax + (x0 - cx) / s, ax + (x1 - cx) / s
    ly0, ly1 = ay + (y0 - cy) / s, ay + (y1 - cy) / s
    return [round(lx0, 1), round(ly0, 1), round(lx1 - lx0, 1), round(ly1 - ly0, 1)]


def push(s, k):
    return f"var u=(time-inPoint)/(outPoint-inPoint),s={s:.2f}*(1+{k}*u);[s,s]"


def burn_on_cut(i, c, L, rng):
    clip, f0, f1 = rng.choice(BURNS)
    w0, w1 = f0 / FPS_SRC, (f1 + 1) / FPS_SRC
    n, tn, en = f"burn_{i:02d}", f"burntint_{i:02d}", f"exp_{i:02d}"
    u = "var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));"
    remap = f"// White burn {clip} frames {f0}-{f1} on the cut at {c:.3f} s.\n{u}{w0:.4f}+u*({w1 - w0:.4f})"
    st = [{"id": "layer.newAdjustment", "params": {"name": en}},
          {"id": "layer.arrange", "params": {"layers": [en], "to": "front"}},
          {"id": "layer.timing", "params": {"layers": [en], "in": 0}},
          {"id": "layer.timing", "params": {"layers": [en], "out": round(c + L, 4)}},
          {"id": "layer.timing", "params": {"layers": [en], "in": round(c, 4)}},
          {"id": "effect.apply", "params": {"effect": "Exposure", "layers": [en]}},
          {"id": "prop.setExpression", "params": {"layer": en, "path": "effects/#1/master/exposure", "expression":
              f"// Exposure ramp on the cut at {c:.3f} s: +{EXP_PEAK} on the cut frame, easing down over the burn.\n"
              f"{u}{EXP_PEAK}*Math.pow(1-u,2)"}}]
    for name, mode in ((tn, "Multiply"), (n, "Soft Light")):
        st += [{"id": "layer.addItem", "params": {"item": clip + ".mp4", "index": 1, "time": round(c, 4),
                                                   "in": round(c, 4), "out": round(c + L, 4)}},
               {"id": "layer.rename", "params": {"layer": clip + ".mp4", "name": name}},
               {"id": "layer.setBlendMode", "params": {"layers": [name], "mode": mode}},
               {"id": "prop.set", "params": {"layer": name, "path": "transform/position", "value": [W / 2, H / 2]}},
               {"id": "prop.set", "params": {"layer": name, "path": "transform/scale", "value": [178, 178]}},
               {"id": "layer.enableTimeRemap", "params": {"layers": [name], "value": True}},
               {"id": "prop.setExpression", "params": {"layer": name, "path": "timeRemap", "expression": remap}}]
        if mode == "Multiply":
            st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/opacity",
                       "expression": f"{u}{TINT_OPACITY}*Math.pow(1-u,2)"}})
    return st


def fix_markers():
    rng = random.Random(12)
    for k, (t0, t1, kind, args) in enumerate(SHOTS, 1):
        if kind != "clip":
            continue
        state = rng.getstate()
        old = geo(k, t0, t1, *args, rng, ink=False)
        rng.setstate(state)
        g = geo(k, t0, t1, *args, rng)
        name = f"rb clip {k:02d}"
        info = json.loads(cli('exec', 'comp.info', json.dumps({"comp": name})).stdout)
        st = [{"id": "comp.open", "params": {"comp": name}}]
        if not any(l['name'] == 'paper' for l in info['layers']):
            st += [{"id": "layer.newSolid", "params": {"name": "paper", "color": PAPER, "width": W, "height": H}},
                   {"id": "layer.arrange", "params": {"layers": ["paper"], "to": "back"}}]
        kx, ky = g["hw"] / old["hw"], g["hh"] / old["hh"]
        st += [{"id": "prop.set", "params": {"layer": "page", "path": "transform/anchor", "value": [round(g["cx"], 1), round(g["cy"], 1)]}},
               {"id": "prop.set", "params": {"layer": "page", "path": "transform/scale", "value": [round(g["s"] * 100, 2)] * 2}},
               {"id": "prop.setExpression", "params": {"layer": "marker", "path": "transform/position", "expression":
                   f"var p={g['pos']};[p[0]+{g['ox']:.1f},p[1]+{g['oy']:.1f}]"}},
               {"id": "prop.setExpression", "params": {"layer": "marker", "path": "transform/scale", "expression":
                   f"// red marker wiping across '{args[2]}' as she says it ({args[3]:.2f} s in the trailer), sized to the inked words.\n"
                   f"var u=Math.max(0,Math.min(1,(time-{g['w0']:.3f})/0.3));u=1-Math.pow(1-u,3);[{100 * kx:.2f}*u,{100 * ky:.2f}]"}},
               {"id": "file.save", "params": {}}]
        run(st, f"fix{k}")
        print(f"{name}: marker on '{args[2]}' ({old['hw']} -> {g['hw']} px wide)")


def main():
    if sys.argv[1:] == ["markers"]:
        return fix_markers()
    if have(COMP):
        sys.exit(f'"{COMP}" already exists: edit it in place by layer, never clear and rebuild it')
    arts = sorted({s[3][0] for s in SHOTS if s[2] == "clip"})
    ensure([f"{HERE}/clippings/articles/{a}.png" for a in arts] + [f"{HERE}/media/redBust/vo/{MIX}"]
           + [f"{HERE}/media/film/{b}.mp4" for b in sorted({b[0] for b in BURNS})])
    rng = random.Random(12)
    clips = {}
    for k, (t0, t1, kind, args) in enumerate(SHOTS, 1):
        if kind == "clip":
            name, st = clip_comp(k, t0, t1, *args, rng)
            run(st + [{"id": "file.save", "params": {}}], f"clip{k}")
            clips[k] = name
            print(f"{name}: {args[0]} '{args[2]}'", flush=True)
    dur = DUR
    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": FPS, "duration": dur,
                                        "background": [0, 0, 0], "open": True}},
          {"id": "layer.addItem", "params": {"item": MIX, "index": 1}},
          {"id": "layer.rename", "params": {"layer": MIX, "name": "voice and song"}}]
    centre = (W / 2, H / 2)
    for k, (a0, a1, kind, args) in enumerate(SHOTS, 1):
        if kind == "clip":
            st += place(f"s{k:02d}_clip", clips[k], a0 - HANDLE, a0, a1, 100, W / 2, H / 2, centre)
        elif kind == "bust":
            st += face(f"s{k:02d}_bust_{args}", args, a0, a1, 100, W / 2, H / 2, centre, push(100, 0.04))
        elif kind == "close":
            who, side = args
            ex, ey = EYES[who]
            st += face(f"s{k:02d}_close_{who}", who, a0, a1, 320, W / 2 + side * 460, H / 2, (ex, ey + 60), push(320, 0.08))
        elif kind == "pop":
            who, beats = args
            e = (f"var b=[{','.join(str(b) for b in beats)}],n=0;for(var j=0;j<b.length;j++)if(time>=b[j])n++;"
                 f"var s=105*(1+0.06*n);[s,s]")
            st += face(f"s{k:02d}_pop_{who}", who, a0, a1, 105, W / 2, H / 2, centre, e)
        elif kind == "strip":
            h = H / len(args)
            for j, who in enumerate(args):
                cy = h * j + h / 2
                st += face(f"s{k:02d}_strip{j + 1}_{who}", who, a0, a1, 320, W / 2, cy, EYES[who], push(320, 0.05),
                           mask=band(EYES[who], 320, W / 2, cy, h * j, h * (j + 1)))
        elif kind == "panels":
            pw = W / len(args)
            for j, (who, t) in enumerate(args):
                cx = pw * j + pw / 2
                name = f"s{k:02d}_panel{j + 1}_{who}"
                end = a1
                st += place(name, f"{who} relit", t - 0.3, t, end, 260, cx, H / 2, EYES[who], push(260, 0.05),
                            band(EYES[who], 260, cx, H / 2, 0, H, pw * j, pw * (j + 1)))
                st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/position",
                           "expression": f"var u=Math.min(1,(time-inPoint)/0.133);u=1-Math.pow(1-u,3);[{cx:.1f},{H / 2:.1f}+{H}*(1-u)]"}})
    cuts = [s[0] for s in SHOTS[1:]] + [SHOTS[-1][1]]
    brng = random.Random(16)
    for i, c in enumerate(cuts, 1):
        nxt = cuts[i] if i < len(cuts) else dur
        st += burn_on_cut(i, c, max(2 / 30, min(MAX_L, nxt - c)), brng)
    st += [{"id": "layer.arrange", "params": {"layers": ["voice and song"], "to": "back"}},
           {"id": "file.save", "params": {}}]
    run(st, "main")
    print(f'"{COMP}" built: {dur} s, {len(SHOTS)} shots, {len(cuts)} cuts with exposure ramps and burns')


if __name__ == '__main__':
    main()
