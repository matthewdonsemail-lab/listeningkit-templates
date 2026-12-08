"""red bust 60 b (matt, 2026-12-03): "red bust 60" recut the way matt asked: close-ups of the faces instead of the same
bust framing over and over. Eyes, mouth and half-face shots, straight on and the treg turned angles, each cut
catching a different moment of the relight arc (so the light differs shot to shot), with a focus pull at every cut.
Under every big bulged name (rb60 words) the picture bulges with it, the named man's close-up behind the word, like
the globe behind "world-class" in references/textStyle/trenych.mp4. Clippings, strips, panels, burns and exposure
ramps as before, all on the beat of the song.

    python projects/kinahan-true-crime/red_bust_60b.py

Needs "rb60 words" (tools/red_bust_words.py) and the turned comps (tools/red_bust_turn_comps.py). Runs through the
open app (--bridge 9877). Built once: refuses if the comp exists.
"""
import json, os, random, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red_bust_trailer as T
import red_bust_60 as R

COMP = "red bust 60 b"
WORDS = "rb60 words"
MASK = "oled_mask_global_1920x1080.png"
CUT = f"{T.HERE}/media/redBust/v2/cutout"
W, H = T.W, T.H
BULGE = (1100, 560, 1.0)

SHOTS = [
    (0, "eyes", "daniel"), (2, "mouth", "christy"), (4, "half", ("christy_jr_l", -1)),
    (7, "eyes", "christy_l"), (9, "half", ("christy", 1)), (10, "mouth", "christy_r"),
    (12, "eyes", "christy"), (14, "clip", ("olive_2010", "Crime lynchpin", "'Christy' Kinahan")),
    (18, "half", ("christy_r", -1)), (20, "strip", ["christy", "daniel", "christy_jr"]),
    (22, "eyes", "daniel"), (24, "mouth", "daniel_l"), (26, "eyes", "christy_jr"), (28, "half", ("christy_jr_r", 1)),
    (30, "clip", ("bellingcat_visas", "led by Christy Kinahan (centre)", "his sons Christopher Jr")),
    (33, "clip", ("irishtimes_supercartel_life", "Key Daniel Kinahan ally", "European")),
    (35, "clip", ("irishtimes_supercartel_life", "cartel' jailed", "cartel'")),
    (37, "half", ("daniel_l", -1)), (39, "mouth", "daniel_r"),
    (42, "eyes", "taghi"), (44, "half", ("taghi_r", 1)), (45, "eyes", "gacanin"), (47, "mouth", "gacanin_l"),
    (48, "clip", ("occrp_imperiale", "Raffaele Imperiale, 46, who", "Raffaele Imperiale")),
    (50, "eyes", "imperiale"), (52, "half", ("imperiale_l", -1)), (55, "mouth", "gacanin_r"), (57, "half", ("gacanin", 1)),
    (59, "panels", ["daniel", "taghi", "imperiale", "gacanin"]),
    (62, "eyes", "daniel_r"), (64, "clip", ("ansa_imperiale_dubai", "Camorra boss Raffaele", "Camorra boss Raffaele")),
    (67, "mouth", "imperiale_r"), (70, "eyes", "imperiale_l"),
    (73, "clip", ("irishtimes_supercartel_life", "Ridouan Taghi had lived", "Ridouan Taghi")),
    (77, "eyes", "taghi_l"), (79, "mouth", "taghi"),
    (82, "half", ("carbone_r", 1)), (85, "eyes", "carbone"), (87, "mouth", "carbone_l"), (89, "half", ("carbone", -1)),
    (91, "panels", ["imperiale", "carbone"]),
    (93, "half", ("fury_l", -1)), (96, "mouth", "fury_r"), (98, "eyes", "fury"), (100, "half", ("fury", 1)),
    (103, "mouth", "daniel_l"), (106, "eyes", "daniel"), (108, "strip", ["daniel", "fury", "christy"]),
    (111, "clip", ("bellingcat_visas", "subject of a $5 million reward", "$5 million reward")),
    (113, "eyes", "christy_l"), (115, "eyes", "taghi_r"), (116, "mouth", "imperiale_l"), (117, "eyes", "gacanin_l"),
    (118, "mouth", "carbone_r"), (119, "eyes", "christy_jr_l"), (120, "eyes", "daniel"), (123, "eyes", "fury_r"),
    (124, "mouth", "daniel_r"), (125, "eyes", "christy_r"), (126, "mouth", "taghi_l"),
    (127, "strip", ["taghi", "imperiale", "carbone"]), (130, "eyes", "gacanin"), (131, "mouth", "christy_jr_r"),
    (132, "panels", ["imperiale", "gacanin", "carbone", "fury"]), (134, "mouth", "daniel"), (136, "eyes", "daniel_r"),
    (138, "black", None),
]


def head(n):
    a = np.array(Image.open(f"{CUT}/{n}.png").convert("RGBA"))[:, :, 3] > 128
    top = int(np.where(a.any(1))[0][0])
    xs = np.where(a[top + int(0.08 * a.shape[0]):top + int(0.18 * a.shape[0])].any(0))[0]
    return (xs[0] + xs[-1]) / 2, top, W / a.shape[1]


def eye(comp):
    for side in ("_l", "_r"):
        if comp.endswith(side):
            who = comp[:-2]
            ex, ey = T.EYES[who]
            (x0, y0, s), (x1, y1, _) = head(who), head(comp)
            return ex + (x1 - x0) * s, ey + (y1 - y0) * s
    return T.EYES[comp]


def lit(name, comp, a0, a1, scale, cx, cy, anchor, rng, k):
    u = rng.random()
    start = a0 - u * (T.LIT - (a1 - a0))
    st = T.place(name, f"{comp} relit", start, a0, a1, scale, cx, cy, anchor, T.push(scale, k))
    st += [{"id": "effect.apply", "params": {"effect": "Camera Lens Blur", "layers": [name]}},
           {"id": "prop.setExpression", "params": {"layer": name, "path": "effects/#1/blurRadius", "expression":
               "// focus pulls in at the cut, onto the nearest part of the face.\n"
               "var u=Math.min(1,(time-inPoint)/0.25);u=1-Math.pow(1-u,3);16*(1-u)"}}]
    return st


def main():
    if T.have(COMP):
        sys.exit(f'"{COMP}" already exists')
    if not T.have(WORDS):
        sys.exit(f'missing "{WORDS}": run tools/red_bust_words.py first')
    spans = [(R.b(k), R.b(SHOTS[i + 1][0]) if i + 1 < len(SHOTS) else R.DUR, kind, args)
             for i, (k, kind, args) in enumerate(SHOTS)]
    rng = random.Random(606)
    clips = {}
    for n, (a0, a1, kind, args) in enumerate(spans, 1):
        if kind == "clip":
            name = f"rb60b clip {n:02d}"
            if not T.have(name):
                _, st = T.clip_comp(n, a0, a1, *args, a0 + 0.2, rng)
                st[0]["params"]["name"] = name
                T.run(st + [{"id": "file.save", "params": {}}], f"rb60bclip{n}")
            clips[n] = name
    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": T.FPS, "duration": R.DUR,
                                        "background": [0, 0, 0], "open": True}},
          {"id": "layer.addItem", "params": {"item": R.MIX, "index": 1}},
          {"id": "layer.rename", "params": {"layer": R.MIX, "name": "voice and song"}}]
    centre = (W / 2, H / 2)
    for k, (a0, a1, kind, args) in enumerate(spans, 1):
        if kind == "eyes":
            ex, ey = eye(args)
            st += lit(f"s{k:02d}_eyes_{args}", args, a0, a1, 330, W / 2, H / 2, (ex, ey + 20), rng, 0.07)
        elif kind == "mouth":
            ex, ey = eye(args)
            st += lit(f"s{k:02d}_mouth_{args}", args, a0, a1, 270, W / 2, H / 2 - 40, (ex, ey + 190), rng, 0.06)
        elif kind == "half":
            who, side = args
            ex, ey = eye(who)
            st += lit(f"s{k:02d}_half_{who}", who, a0, a1, 250, W / 2 + side * 430, H / 2, (ex, ey + 60), rng, 0.07)
        elif kind == "clip":
            st += T.place(f"s{k:02d}_clip", clips[k], a0 - T.HANDLE, a0, a1, 100, W / 2, H / 2, centre)
        elif kind == "strip":
            h = H / len(args)
            for j, who in enumerate(args):
                cy = h * j + h / 2
                st += T.face(f"s{k:02d}_strip{j + 1}_{who}", who, a0, a1, 320, W / 2, cy, T.EYES[who], T.push(320, 0.05),
                             mask=T.band(T.EYES[who], 320, W / 2, cy, h * j, h * (j + 1)))
        elif kind == "panels":
            pw = W / len(args)
            for j, who in enumerate(args):
                t = round(a0 + j * R.BEAT * 0.5, 4)
                cx = pw * j + pw / 2
                name = f"s{k:02d}_panel{j + 1}_{who}"
                st += T.place(name, f"{who} relit", t - 0.3, t, a1, 260, cx, H / 2, T.EYES[who], T.push(260, 0.05),
                              T.band(T.EYES[who], 260, cx, H / 2, 0, H, pw * j, pw * (j + 1)))
                st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/position",
                           "expression": f"var u=Math.min(1,(time-inPoint)/0.133);u=1-Math.pow(1-u,3);[{cx:.1f},{H / 2:.1f}+{H}*(1-u)]"}})
    cuts = [s[0] for s in spans[1:]]
    brng = random.Random(62)
    for i, c in enumerate(cuts, 1):
        nxt = cuts[i] if i < len(cuts) else R.DUR
        st += T.burn_on_cut(i, c, max(2 / 30, min(T.MAX_L, nxt - c)), brng)
    heroes = [l for l in json.loads(T.cli("exec", "comp.info", json.dumps({"comp": WORDS})).stdout)["layers"]
              if l["name"].startswith("h")]
    for l in heroes:
        b = f"bulge {l['name'][5:]}"
        st += [{"id": "layer.newAdjustment", "params": {"name": b}},
               {"id": "layer.arrange", "params": {"layers": [b], "to": "front"}},
               {"id": "layer.timing", "params": {"layers": [b], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [b], "out": round(l["out"], 4)}},
               {"id": "layer.timing", "params": {"layers": [b], "in": round(l["in"], 4)}},
               {"id": "effect.apply", "params": {"effect": "Bulge", "layers": [b]}},
               {"id": "prop.set", "params": {"layer": b, "path": "effects/#1/hradius", "value": BULGE[0]}},
               {"id": "prop.set", "params": {"layer": b, "path": "effects/#1/vradius", "value": BULGE[1]}},
               {"id": "prop.set", "params": {"layer": b, "path": "effects/#1/height", "value": BULGE[2]}}]
    st += [{"id": "layer.addItem", "params": {"item": WORDS, "index": 1, "time": 0}},
           {"id": "layer.rename", "params": {"layer": WORDS, "name": "captions"}},
           {"id": "layer.arrange", "params": {"layers": ["captions"], "to": "front"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["captions"]}},
           {"id": "effect.apply", "params": {"effect": "Craft Chromatic", "layers": ["captions"]}},
           {"id": "prop.set", "params": {"layer": "captions", "path": "effects/#2/amount", "value": 6}},
           {"id": "layer.addItem", "params": {"item": MASK, "index": 1, "time": 0}},
           {"id": "layer.rename", "params": {"layer": MASK, "name": "captions grid"}},
           {"id": "layer.arrange", "params": {"layers": ["captions grid"], "to": "front"}},
           {"id": "prop.set", "params": {"layer": "captions grid", "path": "transform/scale", "value": [112, 112]}},
           {"id": "layer.setTrackMatte", "params": {"layer": "captions", "matte": "captions grid", "kind": "luma"}},
           {"id": "layer.arrange", "params": {"layers": ["voice and song"], "to": "back"}},
           {"id": "file.save", "params": {}}]
    T.run(st, "rb60bmain")
    print(f'"{COMP}" built: {R.DUR} s, {len(spans)} shots ({sum(s[2] in ("eyes", "mouth", "half") for s in spans)} '
          f'close-ups), {len(cuts)} cuts on the beat, {len(heroes)} bulges under the big names')


if __name__ == "__main__":
    main()
