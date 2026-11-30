"""16mm film burns on the exposure cuts, and real film grain in place of the effect grain (matt, 2026-11-30).

    python projects/kinahan-true-crime/tools/film_fx.py

Source: Ezra Cohen, "16mm Film Grain + Textures Pro 4K" (C:/Users/0/Downloads, zip). Only what's used is pulled out of the
zip and made into 1080x1920 H.264 copies in media/film/ (the 4K ProRes originals are deleted straight after, to save
disk): the four white burns from 04_Burns and 16mmGrain_Fine_Color_HardLight (first 10 s) from 01_Grain.

- Burns: on every exposure-flash cut in P01, P02 and P03 (the cut list is read from each comp's `look` exposure
  expression; P01's face cut too), one of the white-burn windows below, chosen at random (seeded, so a rerun gives the
  same picks), in Soft Light, time-remapped so the whole burn plays inside its shot: as long as the shot, at most 0.33 s
  (2-3 frames on the quick cuts).
- Grain: the `look` layers' Noise effect is removed; FilmMatch (Portra 400 -> 2383, 16 mm grain and MTF) goes over the
  whole film as one adjustment layer in the main comp, under the halation and OLED layers. It replaced the Ezra Cohen
  grain clip (matt, 2026-11-30); GRAIN below is no longer placed.
Run it last: p01_cameras.py / p02_google.py / p03_cards.py rebuild cuts and layers (p03_cards.py wipes P03).
"""
import json, os, random, re, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
FPS_SRC = 24000 / 1001
# the white-burn windows (clip, first frame, last frame at 23.976), from a per-frame brightness (YAVG) scan: each is a
# rise into near-white (Y 170-184) and its fall
BURNS = [("16mmBurn2_SoftLight", 41, 48), ("16mmBurn3_SoftLight", 61, 73), ("16mmBurn3_SoftLight", 78, 86),
         ("16mmTransition1_ColorDodge", 1, 19), ("16mmTransition2_ColorDodge", 2, 17)]
GRAIN, GRAIN_DUR, GRAIN_OPACITY = "16mmGrain_Fine_Color_HardLight", 10.0, 70
COMPS = [3589, "P02 google search", "P03 card cuts", "P04 real reviews", "P06 corroboration", "P07 fight"]
MAIN = 1
MAX_L, MIN_L = 0.33, 2 / 30
# matt: the cuts between the precomps get one of the pack's 16mm transition clips each. They're ProRes 422 with no alpha,
# built for Color Dodge (black drops out), so they go on in Color Dodge, placed so their whitest frames land on the cut.
# (main-comp cut time, clip, seconds into the clip of its white peak)
TR_HALF, TR_OPACITY = 0.25, 55
# matt: a transition on every precomp cut now (P01-P07, 6 cuts), alternating the two clips; the cut times are read from
# the main comp's precomp layers
TR_CLIPS = [("16mmTransition1_ColorDodge", 10.5 / FPS_SRC), ("16mmTransition2_ColorDodge", 9 / FPS_SRC)]
EXP_PEAK = 1.4      # matt: an exposure ramp under every burn (it wasn't doing enough): stops at the peak
TINT_OPACITY = 30   # matt: stronger on white: a Multiply copy of the burn tints white, which Soft Light can't


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_filmfx.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])


def ensure_items(names):
    for n in names:
        if cli('exec', 'project.usage', json.dumps({"items": [n + ".mp4"]})).returncode:
            cli('exec', 'file.import', json.dumps({"paths": [f"{HERE}/media/film/{n}.mp4"]}))
    missing = [n for n in names if cli('exec', 'project.usage', json.dumps({"items": [n + ".mp4"]})).returncode]
    if missing:
        sys.exit("not imported: " + ", ".join(missing))


def look_info(comp):
    tree = json.loads(cli('exec', 'layer.tree', json.dumps({"comp": comp, "layer": "look"})).stdout)
    fx = next(g for g in tree['properties']['children'] if g.get('match') == 'effects')['children']
    names = [e.get('name') for e in fx]
    expr = json.loads(cli('exec', 'prop.get', json.dumps({"comp": comp, "layer": "look",
                                                            "path": "effects/#1/master/exposure"})).stdout)['expression']
    cuts = [float(x) for x in re.search(r'cuts=\[([^\]]*)\]', expr).group(1).split(',') if x.strip()]
    m = re.search(r'var cut=([0-9.]+)', expr)
    if m:
        cuts.append(float(m.group(1)))
    return names, sorted(set(cuts))


def main():
    ensure_items(sorted({b[0] for b in BURNS}))
    rng = random.Random(16)
    total = 0
    for comp in COMPS:
        info = json.loads(cli('exec', 'comp.info', json.dumps({"comp": comp})).stdout)
        dur = info['duration']
        names, cuts = look_info(comp)
        st = [{"id": "comp.open", "params": {"comp": comp}}]
        old = [l['id'] for l in info['layers'] if l['name'].startswith(('burn_', 'burntint_', 'exp_'))]
        if old:
            st.append({"id": "edit.clear", "params": {"layers": old}})
        if "Noise" in names:   # matt: remove the effect grain (the film grain replaces it)
            st.append({"id": "effect.remove", "params": {"layer": "look", "effect": "Noise"}})
        for i, c in enumerate(cuts):
            nxt = cuts[i + 1] if i + 1 < len(cuts) else dur
            L = max(MIN_L, min(MAX_L, nxt - c))
            clip, f0, f1 = rng.choice(BURNS)
            w0, w1 = f0 / FPS_SRC, (f1 + 1) / FPS_SRC
            n, tn, en = f"burn_{i + 1:02d}", f"burntint_{i + 1:02d}", f"exp_{i + 1:02d}"
            remap = (f"// White burn {clip} frames {f0}-{f1}, sped up to fit this shot ({L:.3f} s) on the cut at {c:.3f} s.\n"
                     f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));{w0:.4f}+u*({w1 - w0:.4f})")
            # exposure ramp under the burn: up fast over the first 20% of the burn, then falling away
            st += [{"id": "layer.newAdjustment", "params": {"name": en}},
                   {"id": "layer.arrange", "params": {"layers": [en], "to": "front"}},
                   {"id": "layer.timing", "params": {"layers": [en], "in": 0}},
                   {"id": "layer.timing", "params": {"layers": [en], "out": round(c + L, 4)}},
                   {"id": "layer.timing", "params": {"layers": [en], "in": round(c, 4)}},
                   {"id": "effect.apply", "params": {"effect": "Exposure", "layers": [en]}},
                   {"id": "prop.setExpression", "params": {"layer": en, "path": "effects/#1/master/exposure", "expression":
                       f"// Exposure ramp on the cut at {c:.3f} s, under its burn: +{EXP_PEAK} on the cut frame, easing down over the burn (it used to rise over the first 20%, so the Multiply tint darkened the cut frame).\n"
                       f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));"
                       f"{EXP_PEAK}*Math.pow(1-u,2)"}},
                   # the burn tinting the whites (Multiply), under the Soft Light copy
                   {"id": "layer.addItem", "params": {"item": clip + ".mp4", "index": 1, "time": round(c, 4),
                                                       "in": round(c, 4), "out": round(c + L, 4)}},
                   {"id": "layer.rename", "params": {"layer": clip + ".mp4", "name": tn}},
                   {"id": "layer.setBlendMode", "params": {"layers": [tn], "mode": "Multiply"}},
                   # the tint fades out with the exposure ramp: it was at full strength the whole burn, and Multiply only
                   # darkens, so every cut dipped darker (P03: 222 -> 202 on the cut frame)
                   {"id": "prop.setExpression", "params": {"layer": tn, "path": "transform/opacity", "expression":
                       f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));{TINT_OPACITY}*Math.pow(1-u,2)"}},
                   {"id": "layer.enableTimeRemap", "params": {"layers": [tn], "value": True}},
                   {"id": "prop.setExpression", "params": {"layer": tn, "path": "timeRemap", "expression": remap}}]
            st += [{"id": "layer.addItem", "params": {"item": clip + ".mp4", "index": 1, "time": round(c, 4),
                                                       "in": round(c, 4), "out": round(c + L, 4)}},
                   {"id": "layer.rename", "params": {"layer": clip + ".mp4", "name": n}},
                   {"id": "layer.setBlendMode", "params": {"layers": [n], "mode": "Soft Light"}},
                   {"id": "layer.enableTimeRemap", "params": {"layers": [n], "value": True}},
                   {"id": "prop.setExpression", "params": {"layer": n, "path": "timeRemap", "expression":
                       f"// White burn {clip} frames {f0}-{f1}, sped up to fit this shot ({L:.3f} s) on the cut at {c:.3f} s.\n"
                       f"var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));{w0:.4f}+u*({w1 - w0:.4f})"}}]
        st.append({"id": "file.save", "params": {}})
        run(st)
        total += len(cuts)
        print(f"{comp}: {len(cuts)} burns, Noise removed" if "Noise" in names else f"{comp}: {len(cuts)} burns")
    # matt: FilmMatch over the whole film in place of the grain clip: one adjustment layer in the main comp over every
    # scene (under the halation and the OLED screen, which show the film), so every precomp gets the same film look and
    # FilmMatch's own 16 mm grain replaces the Ezra Cohen grain layer
    info = json.loads(cli('exec', 'comp.info', json.dumps({"comp": MAIN})).stdout)
    st = [{"id": "comp.open", "params": {"comp": MAIN}}]
    old = [l['id'] for l in info['layers'] if l['name'] in ('film grain', 'FilmMatch') or l['name'].startswith('transition_')]
    if old:
        st.append({"id": "edit.clear", "params": {"layers": old}})
    st += [{"id": "layer.newAdjustment", "params": {"name": "FilmMatch"}},
           {"id": "layer.timing", "params": {"layers": ["FilmMatch"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["FilmMatch"], "out": round(info['duration'], 4)}},
           {"id": "effect.apply", "params": {"effect": "FilmMatch", "layers": ["FilmMatch"]}},
           {"id": "prop.set", "params": {"layer": "FilmMatch", "path": "effects/#1/grainFormat", "value": 1}},
           {"id": "prop.set", "params": {"layer": "FilmMatch", "path": "effects/#1/mtfFormat", "value": 1}},
           {"id": "layer.arrange", "params": {"layers": ["FilmMatch"], "above": "P07 fight", "to": "forward"}},
           ]
    scenes = sorted((l for l in info['layers'] if re.match(r'P0\d ', l['name'])), key=lambda l: l['in'])
    cuts_main = [round(l['in'], 4) for l in scenes[1:]]
    for i, cut in enumerate(cuts_main, 1):
        clip, peak = TR_CLIPS[(i - 1) % len(TR_CLIPS)]
        n = f"transition_{i}"
        a = round(cut - peak, 4)
        # trimmed to its peak, TR_HALF either side of the cut, at TR_OPACITY: the whole clip in Color Dodge whited out
        # about half a second either side of each cut
        st += [{"id": "layer.addItem", "params": {"item": clip + ".mp4", "index": 2, "time": a, "in": a}},
               {"id": "layer.rename", "params": {"layer": clip + ".mp4", "name": n}},
               {"id": "layer.timing", "params": {"layers": [n], "in": round(cut - TR_HALF, 4)}},
               {"id": "layer.timing", "params": {"layers": [n], "out": round(cut + TR_HALF, 4)}},
               {"id": "layer.setBlendMode", "params": {"layers": [n], "mode": "Color Dodge"}},
               {"id": "prop.set", "params": {"layer": n, "path": "transform/opacity", "value": TR_OPACITY}},
               {"id": "layer.arrange", "params": {"layers": [n], "above": "P07 fight", "to": "forward"}}]
    st.append({"id": "file.save", "params": {}})
    run(st)
    print(f"{total} burns in all; FilmMatch over the whole main comp; transitions at {cuts_main}")


if __name__ == '__main__':
    main()
