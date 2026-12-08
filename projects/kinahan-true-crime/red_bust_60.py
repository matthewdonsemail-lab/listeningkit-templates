"""red bust 60 (matt, 2026-12-03): the red bust trailer rebuilt to the new back-to-back voiceover
(media/redBust/vo2/short_mix.wav, tools/red_bust_short_vo.py), about 60 s, every face cut in on the beat where the voice names him, built like references/redBustIntro: typed red
text on black to open, then the relit faces (straight on and the treg turned angles, tools/red_bust_turn_comps.py),
eye close-ups, eye strips, split panels and clipping close-ups, every cut on a beat of the song, "Announcement soon."
typed on black to close. Same shot kinds, burns and exposure ramps as red_bust_trailer.py.

    python projects/kinahan-true-crime/red_bust_60.py

Runs through the open EffectCraft app (--bridge 9877). Built once: refuses if the comp exists.
"""
import json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red_bust_trailer as T

COMP = "red bust 60"
VO = f"{T.HERE}/media/redBust/vo2"
MIX = "short_mix.wav"
INFO = json.load(open(f"{VO}/short_vo.json"))
DUR = INFO["duration"]
BEAT0, BEAT = 0.29, INFO["beat"]
W, H = T.W, T.H
RED = [0.89, 0.0, 0.06]
OPEN_TEXT = "THE KINAHANS LEAD A CRIMINAL\nORGANIZATION UNLIKE ANY OTHER."
END_TEXT = "ANNOUNCEMENT SOON."


def b(k):
    return round(BEAT0 + k * BEAT, 4) if k else 0.0


# (first beat, kind, args); each shot runs to the next one's first beat
SHOTS = [
    (0, "type", OPEN_TEXT),
    (7, "bust", "christy_l"),
    (10, "pop", ("christy", [12])),
    (12, "close", ("christy", 1)),
    (14, "clip", ("olive_2010", "Crime lynchpin", "'Christy' Kinahan")),
    (18, "bust", "christy_r"),
    (20, "strip", ["christy", "daniel", "christy_jr"]),
    (22, "bust", "daniel"),
    (24, "close", ("daniel", -1)),
    (26, "bust", "christy_jr"),
    (28, "bust", "christy_jr_r"),
    (30, "clip", ("bellingcat_visas", "led by Christy Kinahan (centre)", "his sons Christopher Jr")),
    (33, "clip", ("irishtimes_supercartel_life", "Key Daniel Kinahan ally", "European")),
    (35, "clip", ("irishtimes_supercartel_life", "cartel' jailed", "cartel'")),
    (37, "bust", "daniel_l"),
    (40, "close", ("daniel", 1)),
    (42, "bust", "taghi"),
    (44, "bust", "taghi_r"),
    (45, "bust", "gacanin"),
    (47, "bust", "gacanin_l"),
    (48, "clip", ("occrp_imperiale", "Raffaele Imperiale, 46, who", "Raffaele Imperiale")),
    (50, "bust", "imperiale"),
    (52, "close", ("imperiale", -1)),
    (55, "bust", "gacanin_r"),
    (57, "close", ("gacanin", 1)),
    (59, "panels", ["daniel", "taghi", "imperiale", "gacanin"]),
    (62, "bust", "daniel_r"),
    (64, "clip", ("ansa_imperiale_dubai", "Camorra boss Raffaele", "Camorra boss Raffaele")),
    (67, "bust", "imperiale_r"),
    (70, "pop", ("imperiale", [72])),
    (73, "clip", ("irishtimes_supercartel_life", "Ridouan Taghi had lived", "Ridouan Taghi")),
    (77, "bust", "taghi_l"),
    (79, "close", ("taghi", 1)),
    (82, "bust", "carbone_r"),
    (85, "bust", "carbone"),
    (87, "close", ("carbone", -1)),
    (89, "bust", "carbone_l"),
    (91, "panels", ["imperiale", "carbone"]),
    (93, "bust", "fury_l"),
    (96, "close", ("fury", 1)),
    (98, "bust", "fury"),
    (100, "pop", ("fury_r", [102])),
    (103, "bust", "daniel_l"),
    (106, "close", ("daniel", -1)),
    (108, "strip", ["daniel", "fury", "christy"]),
    (111, "clip", ("bellingcat_visas", "subject of a $5 million reward", "$5 million reward")),
    (113, "bust", "christy_l"),
    (115, "bust", "taghi_r"),
    (116, "bust", "imperiale_l"),
    (117, "bust", "gacanin_l"),
    (118, "bust", "carbone_r"),
    (119, "bust", "christy_jr_l"),
    (120, "panels", ["christy", "daniel", "christy_jr", "taghi"]),
    (123, "bust", "fury_r"),
    (124, "bust", "daniel_r"),
    (125, "bust", "christy_r"),
    (126, "bust", "taghi_l"),
    (127, "strip", ["taghi", "imperiale", "carbone"]),
    (130, "bust", "gacanin"),
    (131, "bust", "christy_jr_r"),
    (132, "panels", ["imperiale", "gacanin", "carbone", "fury"]),
    (134, "close", ("daniel", 1)),
    (136, "bust", "daniel_r"),
    (138, "type", END_TEXT),
]


def typed(name, text, a0, a1):
    chars = len(text)
    rate = chars / min(1.6, (a1 - a0) * 0.6)
    expr = (f"// typed on like the reference's opening, {chars} letters at {rate:.0f} a second.\n"
            f"var s={json.dumps(text)};s.substr(0,Math.floor(Math.max(0,time-inPoint)*{rate:.2f}))")
    return [{"id": "layer.newText", "params": {"text": text, "name": name, "position": [W / 2, H / 2 - 30],
                                               "font": "Courier New", "style": "Bold", "size": 64, "fill": RED,
                                               "justify": "center", "tracking": 40, "leading": 80}},
            {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
            {"id": "layer.timing", "params": {"layers": [name], "out": round(a1, 4)}},
            {"id": "prop.setExpression", "params": {"layer": name, "path": "text/sourceText", "expression": expr}}]


def main():
    if T.have(COMP):
        sys.exit(f'"{COMP}" already exists: edit it in place by layer, never clear and rebuild it')
    for s in SHOTS:
        for who in ([s[2]] if s[1] == "bust" else [s[2][0]] if s[1] in ("pop", "close") else s[2] if s[1] in ("strip", "panels") else []):
            if not T.have(f"{who} relit"):
                sys.exit(f'missing "{who} relit": run tools/red_bust_turn_comps.py first')
    arts = sorted({s[2][0] for s in SHOTS if s[1] == "clip"})
    T.ensure([f"{T.HERE}/clippings/articles/{a}.png" for a in arts] + [f"{VO}/{MIX}"]
             + [f"{T.HERE}/media/film/{x}.mp4" for x in sorted({x[0] for x in T.BURNS})])
    spans = [(b(k), b(SHOTS[i + 1][0]) if i + 1 < len(SHOTS) else DUR, kind, args) for i, (k, kind, args) in enumerate(SHOTS)]
    rng = random.Random(60)
    clips = {}
    for n, (a0, a1, kind, args) in enumerate(spans, 1):
        if kind == "clip":
            name = f"rb60 clip {n:02d}"
            if not T.have(name):
                _, st = T.clip_comp(n, a0, a1, *args, a0 + 0.2, rng)
                st[0]["params"]["name"] = name
                T.run(st + [{"id": "file.save", "params": {}}], f"rb60clip{n}")
            clips[n] = name
            print(f"{name}: {args[0]} '{args[2]}'", flush=True)
    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": T.FPS, "duration": DUR,
                                        "background": [0, 0, 0], "open": True}},
          {"id": "layer.addItem", "params": {"item": MIX, "index": 1}},
          {"id": "layer.rename", "params": {"layer": MIX, "name": "voice and song"}}]
    centre = (W / 2, H / 2)
    for k, (a0, a1, kind, args) in enumerate(spans, 1):
        if kind == "type":
            st += typed(f"s{k:02d}_type", args, a0, a1)
        elif kind == "clip":
            st += T.place(f"s{k:02d}_clip", clips[k], a0 - T.HANDLE, a0, a1, 100, W / 2, H / 2, centre)
        elif kind == "bust":
            st += T.face(f"s{k:02d}_bust_{args}", args, a0, a1, 100, W / 2, H / 2, centre, T.push(100, 0.05))
        elif kind == "close":
            who, side = args
            ex, ey = T.EYES[who]
            st += T.face(f"s{k:02d}_close_{who}", who, a0, a1, 320, W / 2 + side * 460, H / 2, (ex, ey + 60), T.push(320, 0.08))
        elif kind == "pop":
            who, beats = args
            e = (f"var b=[{','.join(str(b(x)) for x in beats)}],n=0;for(var j=0;j<b.length;j++)if(time>=b[j])n++;"
                 f"var s=105*(1+0.06*n);[s,s]")
            st += T.face(f"s{k:02d}_pop_{who}", who, a0, a1, 105, W / 2, H / 2, centre, e)
        elif kind == "strip":
            h = H / len(args)
            for j, who in enumerate(args):
                cy = h * j + h / 2
                st += T.face(f"s{k:02d}_strip{j + 1}_{who}", who, a0, a1, 320, W / 2, cy, T.EYES[who], T.push(320, 0.05),
                             mask=T.band(T.EYES[who], 320, W / 2, cy, h * j, h * (j + 1)))
        elif kind == "panels":
            pw = W / len(args)
            for j, who in enumerate(args):
                t = round(a0 + j * BEAT * 0.5, 4)
                cx = pw * j + pw / 2
                name = f"s{k:02d}_panel{j + 1}_{who}"
                st += T.place(name, f"{who} relit", t - 0.3, t, a1, 260, cx, H / 2, T.EYES[who], T.push(260, 0.05),
                              T.band(T.EYES[who], 260, cx, H / 2, 0, H, pw * j, pw * (j + 1)))
                st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/position",
                           "expression": f"var u=Math.min(1,(time-inPoint)/0.133);u=1-Math.pow(1-u,3);[{cx:.1f},{H / 2:.1f}+{H}*(1-u)]"}})
    cuts = [s[0] for s in spans[1:]]
    brng = random.Random(61)
    for i, c in enumerate(cuts, 1):
        nxt = cuts[i] if i < len(cuts) else DUR
        st += T.burn_on_cut(i, c, max(2 / 30, min(T.MAX_L, nxt - c)), brng)
    st += [{"id": "layer.arrange", "params": {"layers": ["voice and song"], "to": "back"}},
           {"id": "file.save", "params": {}}]
    T.run(st, "rb60main")
    print(f'"{COMP}" built: {DUR} s, {len(spans)} shots, {len(cuts)} cuts on the beat')


if __name__ == "__main__":
    main()
