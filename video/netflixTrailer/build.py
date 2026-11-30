"""Build a 'Netflix trailer' launch video (the @_ganimate_ style) in EffectCraft from one JSON timeline.

    uv run --no-project --with pillow --with numpy python video/netflixTrailer/build.py projects/netflix-trailer/trailer.json

The JSON (see projects/netflix-trailer/trailer.json and video/netflixTrailer/README.md) holds:
  shots   - cut list: {t, media|card, label, push:[s0,s1], ease, frame, smear, bgMedia}; a shot ends where the next starts
  cards   - text: {layout: centre|fill|recentre|left|bigscroll, size, style, x, y, words:[{text, t, out, bloom, type, style}], out}
  flashes - 1-2 frame cream flash frames on cuts: {t, frames, bw}
  ramps   - exposure + bloom ramps: {a, b, stops, glow, shape: expo|step|slow|decay}
Everything is laid out headlessly with `effectcraft-cli run --commands` (the GUI is never needed). The style rules
(text sizes, bloom curve, flash colours, grade) were measured from the source; validate.py checks them.

Layer stack, bottom -> top:
  card_bw / card_film (generated PNG backgrounds) < shot_* media < grade_bw / grade_film < grain
  < w_* words, big_* scroll type < edgeblur_* < ramp_* (Exposure + Glow) < label_* < flash_*
"""
import hashlib, json, os, subprocess, sys, time

import numpy as np
from PIL import Image, ImageFilter, ImageFont

CLI = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
P = lambda p: p if os.path.isabs(p) else os.path.join(REPO, p).replace("\\", "/")
OUT = P(cfg["out"])
PDIR = os.path.dirname(OUT)
MEDIA = os.path.join(PDIR, "media").replace("\\", "/")
os.makedirs(MEDIA, exist_ok=True)
S = cfg["size"]
CW, CH = cfg.get("width", S), cfg.get("height", S)  # comp size (square by default; 9:16 = 1080x1920)
OPT = cfg.get("options", {})
FPS = cfg["fps"]
DUR = cfg["duration"]
ST = cfg["style"]
fr = lambda t: round(t * FPS) / FPS
t0 = time.time()
COMP = 1
say = lambda *a: print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)


def hexrgb(h, a=None):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return c + ([a] if a is not None else [])


BRIDGE = cfg.get("bridge")  # a port: build live in the open GUI (effectcraft --control PORT) instead of a headless file


def run(steps, project=True, timeout=900):
    f = os.path.join(PDIR, "_build_steps.json")
    json.dump(steps, open(f, "w"))
    if BRIDGE:
        args = [CLI, "run", "--commands", f, "--json", "--bridge", str(BRIDGE)]
    else:
        args = [CLI, "run", "--commands", f, "--json"] + (["--project", OUT, "--save"] if project else [])
    o = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    os.remove(f)
    if o.returncode:
        raise SystemExit("effectcraft-cli failed: " + (o.stderr or o.stdout)[-1500:])
    d = json.loads(o.stdout)
    d = d["result"] if isinstance(d, dict) else d
    return [r["result"] for r in d]


def cmd(c, **p):
    return {"command": c, "params": p}


def span(name, a, b):
    """in, out, in, out: a single out before in is silently clamped when it lands before the old in."""
    return [cmd("layer.timing", layers=[name], **{"in": a}), cmd("layer.timing", layers=[name], out=b),
            cmd("layer.timing", layers=[name], **{"in": a}), cmd("layer.timing", layers=[name], out=b)]


def font(style, size):
    return ImageFont.truetype(f"{ST['fontDir']}/{ST['font']}-{style}.otf", max(1, int(round(size))))


# ---- 0. shot ends, prepared media --------------------------------------------------------
shots = cfg["shots"]
for i, s in enumerate(shots):
    s["t"] = fr(s["t"])
    s["end"] = fr(shots[i + 1]["t"]) if i + 1 < len(shots) else DUR


DIMS = {}


def prep(path):
    """Downscale a still to 1350 px high (enough for a 1.25x push on a 1080 square) as JPEG: renders stay fast."""
    src = P(path)
    if src.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):  # footage goes in as is (already 9:16 from pullFootage reframe)
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout.strip().split(",")
        DIMS[src] = (int(o[0]), int(o[1]))
        return src
    out = f"{MEDIA}/{os.path.splitext(os.path.basename(path))[0]}_{hashlib.md5(src.encode()).hexdigest()[:6]}.jpg"
    if not os.path.exists(out):
        im = Image.open(src).convert("RGB")
        # crop baked-in letterbox/pillarbox bars (some stills are 2.39:1 inside 16:9): a black band under the
        # cover scale shows as dark strips at the frame edges
        g = np.asarray(im.convert("L"), np.float32)
        rows, cols = np.where(g.mean(1) > 8)[0], np.where(g.mean(0) > 8)[0]
        if len(rows) and len(cols):
            im = im.crop((int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1))
        h = 1350
        im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
        if im.width < h:  # portrait/square: make it at least square
            im = im.resize((h, round(im.height * h / im.width)), Image.LANCZOS)
        im.save(out, quality=92)
    DIMS[out] = Image.open(out).size
    return out


def card_png(kind):
    """Card background: radial centre light over a dark edge, plus soft smoke ribbons (strong in the B&W half)."""
    c = ST["cardBW" if kind == "bw" else "cardFilm"]
    out = f"{MEDIA}/card_{kind}.png"
    if os.path.exists(out):
        return out
    n = max(CW, CH) + 160
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(xx - n / 2, yy - n * 0.54) / (n * 0.62)
    k = np.clip(1 - r, 0, 1) ** 1.6
    cen, edg = np.array(hexrgb(c["centre"])), np.array(hexrgb(c["edge"]))
    img = edg[None, None] + (cen - edg)[None, None] * k[..., None]
    # smoke: giant blurred cursive glyphs (the source's B&W cards have a huge out-of-focus script swirl behind the type)
    from PIL import ImageDraw
    sm = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(sm)
    try:
        sf = ImageFont.truetype("C:/Windows/Fonts/segoesc.ttf", int(n * 0.95))
    except OSError:
        sf = ImageFont.load_default()
    d.text((-n * 0.12, -n * 0.38), "ee" if kind == "bw" else "e", font=sf, fill=255)
    sm = sm.filter(ImageFilter.GaussianBlur(26 if kind == "bw" else 60))
    sm = np.asarray(sm, np.float32) / 255 * c["smoke"]
    img = np.clip(img + sm[..., None] * (0.4 + 0.6 * k[..., None]), 0, 1)
    Image.fromarray(np.uint8(img * 255)).save(out)
    return out


media = {}
for s in shots:
    for m in [s.get("media"), (s.get("bgMedia") or {}).get("media")]:
        if m and m not in media:
            media[m] = prep(m)
    if s.get("clipping") and s["clipping"] not in media:
        media[s["clipping"]] = P(s["clipping"])
        DIMS[media[s["clipping"]]] = Image.open(media[s["clipping"]]).size
CARD_SOLID = ST.get("cardSolid", False)  # True: cards are EffectCraft solids + Gradient Ramp (nothing pre-rendered)
cards_png = {} if CARD_SOLID else {k: card_png(k) for k in ("bw", "film")}  # delete media/card_*.png to regenerate
say("media prepared:", len(media))

# ---- 1. project, comp, imports ------------------------------------------------------------
AUDIO_LAYERS = cfg.get("audioLayers", [])
files = list(dict.fromkeys(list(media.values()) + list(cards_png.values()) + [P(al["path"]) for al in AUDIO_LAYERS]))
audio = P(cfg["audio"]) if cfg.get("audio") else None
if BRIDGE:
    # live: build into the comp of the project already open in the GUI; clear what a previous build left there
    COMP = run([cmd("comp.open", comp=cfg.get("comp", 1))])[0]["comp"]
    try:
        run([cmd("comp.open", comp=COMP), cmd("edit.selectAll"), cmd("edit.clear")])
    except SystemExit:
        pass  # nothing to clear
    res = run([cmd("comp.settings", comp=COMP, width=CW, height=CH, frameRate=FPS, duration=DUR, background="#0E1011"),
               cmd("file.import", paths=files + ([audio] if audio else []))])
    items = res[1]["items"]
else:
    res = run([cmd("file.newProject"),
               cmd("comp.new", name=f"Trailer {CW}x{CH}", width=CW, height=CH, frameRate=FPS, duration=DUR, background="#0E1011"),
               cmd("file.import", paths=files + ([audio] if audio else [])),
               cmd("file.saveAs", path=OUT)], project=False)
    items = res[2]["items"]
item = dict(zip(files + ([audio] if audio else []), items))
say("project + imports:", len(items))

# ---- 2. media layers (ids come back, rename next) -----------------------------------------
add, names = [], []
for k, kind in enumerate(() if CARD_SOLID else ("bw", "film")):
    a, b = (0, ST["filmFrom"]) if kind == "bw" else (ST["filmFrom"], DUR)
    add.append(cmd("layer.addItem", comp=COMP, item=item[cards_png[kind]], time=a, duration=b - a))
    names.append((f"card_{kind}", a, b, None))
shot_layers = []
for i, s in enumerate(shots):
    if s.get("media") and s.get("video"):
        # footage: the layer starts srcIn seconds before the cut so the cut shows the clip from srcIn
        add.append(cmd("layer.addItem", comp=COMP, item=item[media[s["media"]]], time=s["t"] - s.get("srcIn", 0)))
        names.append((f"shot_{i:02d}", s["t"], s["end"], s))
    elif s.get("media"):
        add.append(cmd("layer.addItem", comp=COMP, item=item[media[s["media"]]], time=s["t"], duration=s["end"] - s["t"]))
        names.append((f"shot_{i:02d}", s["t"], s["end"], s))
    if s.get("clipping"):
        add.append(cmd("layer.addItem", comp=COMP, item=item[media[s["clipping"]]], time=s["t"], duration=s["end"] - s["t"]))
        names.append((f"clip_{i:02d}", s["t"], s["end"], s))
    if s.get("bgMedia"):
        add.append(cmd("layer.addItem", comp=COMP, item=item[media[s["bgMedia"]["media"]]], time=s["t"], duration=s["end"] - s["t"]))
        names.append((f"shot_{i:02d}_bg", s["t"], s["end"], s))
if audio:
    add.append(cmd("layer.addItem", comp=COMP, item=item[audio], time=0))
    names.append(("ref_audio", 0, DUR, None))
for al in AUDIO_LAYERS:
    add.append(cmd("layer.addItem", comp=COMP, item=item[P(al["path"])], time=al["t"]))
    names.append((al["name"], al["t"], min(DUR, al.get("out", DUR)), al))
res = run([cmd("comp.open", comp=COMP)] + add)[1:]
ids = [r["layer"] for r in res]
steps = [cmd("comp.open", comp=COMP)]
for lid, (n, a, b, s) in zip(ids, names):
    steps += [cmd("layer.rename", layer=lid, name=n)] + span(n, a, b)
if CARD_SOLID:
    for kind in ("bw", "film"):
        a, b = (0, ST["filmFrom"]) if kind == "bw" else (ST["filmFrom"], DUR)
        if b - a <= 0:
            continue
        c = ST["cardBW" if kind == "bw" else "cardFilm"]
        n = f"card_{kind}"
        steps += [cmd("layer.newSolid", name=n, color=c["edge"]), *span(n, a, b),
                  cmd("effect.apply", effect="Gradient Ramp", layers=[n]),
                  cmd("prop.set", layer=n, path="effects/#1/shape", value=1),
                  cmd("prop.set", layer=n, path="effects/#1/start", value=[CW / 2, CH * 0.54]),
                  cmd("prop.set", layer=n, path="effects/#1/startColor", value=hexrgb(c["centre"], 1)),
                  cmd("prop.set", layer=n, path="effects/#1/end", value=[CW / 2, CH * 0.54 + 0.62 * max(CW, CH)]),
                  cmd("prop.set", layer=n, path="effects/#1/endColor", value=hexrgb(c["edge"], 1))]
        names.insert(0, (n, a, b, None))
run(steps)
say("media layers:", len(ids))

# ---- 3. shot transforms -------------------------------------------------------------------
H = 1350
steps = [cmd("comp.open", comp=COMP)]
cover = S / H * 100
PF = OPT.get("posterizeFps")


def cover_of(path):
    w, h = DIMS[path]
    return max(CW / w, CH / h) * 100


def duck_expr(al):
    g = al.get("gainDb", 0)
    d = al.get("duck")
    if not d:
        return f"// Gain {g} dB.\n[{g},{g}]"
    sp = ",".join(f"[{a:.3f},{b:.3f}]" for a, b in d["spans"])
    return (f"// Bed at {g} dB, ducked {d['db']} dB under every voice line / soundbite ({d['attack']}s in, {d['release']}s out).\n"
            f"var sp=[{sp}],at={d['attack']},rl={d['release']},e=0;"
            f"for(var i=0;i<sp.length;i++){{var a=sp[i][0],b=sp[i][1],k=0;"
            f"if(time>=a-at&&time<a)k=(time-(a-at))/at;else if(time>=a&&time<=b)k=1;else if(time>b&&time<b+rl)k=1-(time-b)/rl;e=Math.max(e,k);}}"
            f"var v={g}+({d['db']})*e;[v,v]")


for n, a, b, s in names:
    if s is not None and "path" in s and "t" in s and n in [al["name"] for al in AUDIO_LAYERS]:
        steps += [cmd("layer.setSwitch", layers=[n], switch="video", value=False),
                  cmd("prop.setExpression", layer=n, path="audio/levels", expression=duck_expr(s))]
        continue
    if n.startswith("clip_"):
        # newspaper clipping on the dark card, all live: the article screenshot is masked to the crop box with a
        # jagged (torn) or straight-ish (cut) mask path, tinted to newsprint, given a drop shadow, tilted, then pushed
        # or slid in. 86 % of the frame width.
        iw, ih = DIMS[media[s["clipping"]]]
        x0, y0, x1, y1 = s.get("crop", [0, 0, iw, ih])
        import random
        rnd = random.Random(hash(n) & 0xFFFF)
        torn = s.get("edge", "torn") == "torn"
        stp, amp = (14, 9) if torn else (120, 3)
        V = []
        for x in range(int(x0), int(x1), stp):
            V.append([x, y0 + rnd.uniform(0, amp)])
        for y in range(int(y0), int(y1), stp):
            V.append([x1 - rnd.uniform(0, amp), y])
        for x in range(int(x1), int(x0), -stp):
            V.append([x, y1 - rnd.uniform(0, amp)])
        for y in range(int(y1), int(y0), -stp):
            V.append([x0 + rnd.uniform(0, amp), y])
        Z = [[0, 0]] * len(V)
        steps += [cmd("layer.addMask", layer=n, shape="rect", rect=[x0, y0, x1 - x0, y1 - y0]),
                  cmd("prop.set", layer=n, path="masks/mask/path", value={"closed": True, "vertices": V, "in_tangents": Z, "out_tangents": Z}),
                  cmd("prop.set", layer=n, path="transform/anchor", value=[(x0 + x1) / 2, (y0 + y1) / 2, 0]),
                  cmd("prop.set", layer=n, path="transform/rotation", value=s.get("tilt", 0)),
                  cmd("effect.apply", effect="Tint", layers=[n]),
                  cmd("prop.set", layer=n, path="effects/#1/black", value=hexrgb("#1A1712", 1)),
                  cmd("prop.set", layer=n, path="effects/#1/white", value=hexrgb("#EEE6D0", 1)),
                  cmd("prop.set", layer=n, path="effects/#1/amount", value=70),
                  cmd("layer.style.dropShadow", layers=[n]),
                  cmd("prop.set", layer=n, path="layerStyles/dropShadow/opacity", value=55),
                  cmd("prop.set", layer=n, path="layerStyles/dropShadow/distance", value=16),
                  cmd("prop.set", layer=n, path="layerStyles/dropShadow/size", value=22)]
        iw = x1 - x0
        k0 = CW * 0.86 / iw * 100
        mv = s.get("move", "push")
        if mv == "slide":
            pos = (f"var u=Math.min(1,Math.max(0,(time-inPoint)/0.5));var e=1-Math.pow(2,-10*u);"
                   f"[{CW/2}+{CW*0.55}*(1-e)-30*(time-inPoint),{CH/2},0]")
        else:
            pos = f"[{CW/2},{CH/2},0]"
        steps += [cmd("prop.setExpression", layer=n, path="transform/scale",
                      expression=f"// Clipping {mv}: slow push 100% -> 112% across the shot.\nvar u=(time-inPoint)/Math.max(0.001,outPoint-inPoint);var k={k0:.3f}*(1+0.12*u);[k,k,100]"),
                  cmd("prop.setExpression", layer=n, path="transform/position", expression=f"// Clipping {mv}.\n{pos}")]
        if PF:
            steps += [cmd("effect.apply", effect="Posterize Time", layers=[n]), cmd("prop.set", layer=n, path="effects/#2/frameRate", value=PF)]
        continue
    if n.startswith("card_"):
        steps += [cmd("prop.setExpression", layer=n, path="transform/scale",
                      expression="// Card background breathes: 100% -> 106% over its span.\n"
                                 "var u=(time-inPoint)/Math.max(0.001,outPoint-inPoint);var k=100+6*u;[k,k,100]")]
        continue
    if n == "ref_audio":
        steps += [cmd("layer.setSwitch", layers=[n], switch="video", value=False)]
        continue
    if n.endswith("_bg"):
        bg = s["bgMedia"]
        fa, fb = bg["fadeIn"]
        cover = cover_of(media[bg["media"]])
        steps += [cmd("prop.set", layer=n, path="transform/scale", value=[cover * 1.02, cover * 1.02, 100]),
                  cmd("prop.setExpression", layer=n, path="transform/opacity",
                      expression=f"// Fades up behind the logo {fa}-{fb} s.\nvar u=Math.min(1,Math.max(0,(time-{fa})/{fb-fa}));{bg.get('opacity', 70)}*u*u")]
        continue
    if s.get("frame"):
        fm = s["frame"]
        x0, y0, x1, y1 = fm["box"]
        side = max(x1 - x0, y1 - y0)
        s_fit = side / H * 100
        W = DIMS[media[s["media"]]][0]
        steps += [cmd("layer.addMask", layer=n, shape="rect", rect=[(W - H) / 2, 0, H, H]),
                  cmd("prop.set", layer=n, path="masks/mask/feather", value=[90, 90]),
                  cmd("prop.setExpression", layer=n, path="transform/scale",
                      expression=f"// Frame-in-frame: full bleed shrinks into the {side}px box (expo-out), then a slow push.\n"
                                 f"var u=Math.min(1,Math.max(0,(time-{fm['from']})/{fm['to']-fm['from']}));var e=1-Math.pow(2,-10*u);"
                                 f"var k={cover}+({s_fit}-{cover})*e;k*=1+0.03*Math.max(0,time-{fm['to']});[k,k,100]"),
                  cmd("prop.setExpression", layer=n, path="transform/position",
                      expression=f"var u=Math.min(1,Math.max(0,(time-{fm['from']})/{fm['to']-fm['from']}));var e=1-Math.pow(2,-10*u);"
                                 f"[540+({(x0+x1)/2}-540)*e,540+({(y0+y1)/2}-540)*e,0]")]
        continue
    cover = cover_of(media[s["media"]])
    if s.get("video"):
        vw, vh = DIMS[media[s["media"]]]
        hw = CW / 2 / (cover / 100)  # half the visible width, in source pixels
        fx = min(max(s.get("focus", [vw / 2, vh / 2])[0], hw), vw - hw)
        # 9:16 framing inside EffectCraft: fill the height, anchor on the subject (findPerson centre), no pre-crop
        steps += [cmd("prop.set", layer=n, path="transform/anchor", value=[fx, vh / 2, 0]),
                  cmd("prop.set", layer=n, path="transform/position", value=[CW / 2, CH / 2, 0])]
        if not s.get("audio"):
            steps += [cmd("layer.setSwitch", layers=[n], switch="audio", value=False)]
    if PF:
        steps += [cmd("effect.apply", effect="Posterize Time", layers=[n]), cmd("prop.set", layer=n, path="effects/#1/frameRate", value=PF)]
    p0, p1 = s.get("push", [1.0, 1.0] if not s.get("video") else [1.0, 1.06])
    ease = s.get("ease", "linear")
    e = "u*u*u" if ease == "in" else "1-Math.pow(1-u,3)" if ease == "out" else "u"
    steps += [cmd("prop.setExpression", layer=n, path="transform/scale",
                  expression=f"// Push {p0}->{p1} of the cover scale across the shot ({ease}).\n"
                             f"var u=Math.min(1,Math.max(0,(time-inPoint)/Math.max(0.001,outPoint-inPoint)));var e={e};"
                             f"var k={cover}*({p0}+({p1}-{p0})*e);[k,k,100]")]
    if s.get("smear"):
        ei = 2 if PF else 1
        steps += [cmd("effect.apply", effect="Directional Blur", layers=[n]),
                  cmd("prop.set", layer=n, path=f"effects/#{ei}/direction", value=90),
                  cmd("prop.set", layer=n, path=f"effects/#{ei}/length", value=220)]
run(steps)
say("shot transforms")

# corner marks for frame-in-frame shots
steps = [cmd("comp.open", comp=COMP)]
corner_names = []
for n, a, b, s in names:
    if s and s.get("frame") and not n.endswith("_bg"):
        fm = s["frame"]
        x0, y0, x1, y1 = fm["box"]
        for j, (cx, cy) in enumerate([(x0, y0), (x1, y0), (x0, y1), (x1, y1)]):
            cn = f"corner_{n}_{j}"
            steps += [cmd("layer.newShape", kind="rect", name=cn, size=[ST.get("cornerSize", 36)] * 2, fill=ST["flashColorBW"], position=[cx, cy])] + span(cn, fm["corners"], b)
            corner_names.append(cn)
if corner_names:
    run(steps)

# ---- 4. grade + grain --------------------------------------------------------------------
F0 = ST["filmFrom"]
BW = [] if F0 <= 0 else [
     cmd("layer.newAdjustment", name="grade_bw"), *span("grade_bw", 0, F0),
     cmd("effect.apply", effect="Black & White", layers=["grade_bw"]),
     cmd("effect.apply", effect="Tritone", layers=["grade_bw"]),
     cmd("prop.set", layer="grade_bw", path="effects/#2/highlights", value=hexrgb("#F4F0E2", 1)),
     cmd("prop.set", layer="grade_bw", path="effects/#2/midtones", value=hexrgb("#77746B", 1)),
     cmd("prop.set", layer="grade_bw", path="effects/#2/shadows", value=hexrgb("#030303", 1)),
     cmd("effect.apply", effect="Brightness & Contrast", layers=["grade_bw"]),
     cmd("prop.set", layer="grade_bw", path="effects/#3/contrast", value=28)]
run([cmd("comp.open", comp=COMP)] + BW + [
     cmd("layer.newAdjustment", name="grade_film"), *span("grade_film", F0, DUR),
     cmd("effect.apply", effect="Tritone", layers=["grade_film"]),
     cmd("prop.set", layer="grade_film", path="effects/#1/highlights", value=hexrgb("#ECDFBB", 1)),
     cmd("prop.set", layer="grade_film", path="effects/#1/midtones", value=hexrgb("#6A6E66", 1)),
     cmd("prop.set", layer="grade_film", path="effects/#1/shadows", value=hexrgb("#0C1517", 1)),
     cmd("prop.set", layer="grade_film", path="effects/#1/blend", value=ST.get("filmBlend", 38)),
     cmd("effect.apply", effect="Levels", layers=["grade_film"]),
     cmd("layer.newAdjustment", name="grain"), *span("grain", 0, DUR),
     cmd("effect.apply", effect="Noise", layers=["grain"]),
     cmd("prop.set", layer="grain", path="effects/#1/color", value=False),
     cmd("prop.setExpression", layer="grain", path="effects/#1/amount",
         expression=f"// Film grain: heavier in the B&W half.\ntime<{F0}?{ST['grain']['bw']}:{ST['grain']['film']}")])
say("grade + grain")

# ---- 5. type ------------------------------------------------------------------------------
TXT = ST["textColor"]
BL = ST["bloom"]
words_out = []  # for validate / build.json
steps = [cmd("comp.open", comp=COMP)]
for ci, c in enumerate(cfg["cards"]):
    size = c.get("size", ST["baseSize"])
    lay = c["layout"]
    if lay == "bigscroll":
        f = font(c.get("style", "Medium"), 100)
        Wd = (f.getlength(c["text"]) + c.get("tracking", 0) / 1000 * 100 * (len(c["text"]) - 1)) * c["size"] / 100
        xs, xe = c["xStart"], c["xEndRight"] - Wd
        a, sd = fr(c["t"]), c["scrollDur"]
        X = f"function X(t){{var u=Math.min(1,Math.max(0,(t-{a})/{sd}));var e=Math.pow(u,1.6);return {xs:.1f}+({xe:.1f}-({xs:.1f}))*e-18*Math.max(0,t-{a});}}"
        n = f"big_{ci:02d}"
        steps += [cmd("layer.newText", text=c["text"], name=n, position=[xs, c["y"]], font=ST["font"], style=c.get("style", "Medium"),
                      size=c["size"], fill=TXT, justify="left", tracking=c.get("tracking", 0)),
                  *span(n, a, fr(c["out"])),
                  cmd("prop.setExpression", layer=n, path="transform/position",
                      expression=f"// Big type scrolls left, accelerating (u^1.6 over {sd}s, measured), stops dead, then drifts.\n{X}[X(time),{c['y']},0]"),
                  cmd("effect.apply", effect="Directional Blur", layers=[n]),
                  cmd("prop.set", layer=n, path="effects/#1/direction", value=90),
                  cmd("prop.setExpression", layer=n, path="effects/#1/length",
                      expression=f"// Motion blur from the scroll speed (90-degree shutter, capped at 60 px: the source stays legible mid-move).\n{X}Math.min(60,Math.abs(X(time+0.005)-X(time-0.005))/0.01/{FPS}*0.25)")]
        for side, rect in (("L", [-620, -200, 700, S + 400]), ("R", [S - 80, -200, 700, S + 400])):
            en = f"edgeblur_{ci:02d}_{side}"
            steps += [cmd("layer.newAdjustment", name=en), *span(en, a, fr(c["out"])),
                      cmd("effect.apply", effect="Gaussian Blur", layers=[en]),
                      cmd("prop.set", layer=en, path="effects/#1/blurriness", value=30),
                      cmd("prop.set", layer=en, path="effects/#1/repeatEdge", value=True),
                      cmd("layer.addMask", layer=en, shape="rect", rect=rect),
                      cmd("prop.set", layer=en, path="masks/mask/feather", value=[300, 0])]
        words_out.append(dict(card=ci, name=n, text=c["text"], a=a, b=fr(c["out"]), size=c["size"], layout=lay))
        continue
    ws = c["words"]
    for w in ws:
        w["_style"] = w.get("style", c.get("style", ST.get("textStyle", "Regular")))
        w["_w"] = font(w["_style"], 100).getlength(w["text"]) * size / 100
    sp = font(c.get("style", ST.get("textStyle", "Regular")), 100).getlength(" ") * size / 100
    y = c.get("y", CH / 2 + 0.375 * size)
    total = sum(w["_w"] for w in ws) + sp * (len(ws) - 1)
    if lay == "left":
        x0 = c["x"]
    else:
        x0 = CW / 2 - total / 2
    xs, x = [], x0
    for w in ws:
        xs.append(x)
        x += w["_w"] + sp
    for wi, w in enumerate(ws):
        n = f"w_{ci:02d}_{wi}_{''.join(ch for ch in w['text'] if ch.isalnum())}"
        a = fr(w["t"])
        b = fr(w.get("out", c.get("out")))
        steps += [cmd("layer.newText", text=w["text"], name=n, position=[xs[wi], y], font=ST["font"], style=w["_style"],
                      size=size, fill=TXT, justify="left"), *span(n, a, b)]
        if lay == "recentre":
            # each arrival re-centres the visible words; word wi moves at every arrival from its own on
            arr = [fr(v["t"]) for v in ws]
            pos = []
            for k in range(wi, len(ws)):
                tot = sum(v["_w"] for v in ws[:k + 1]) + sp * k
                pos.append((arr[k], CW / 2 - tot / 2 + sum(v["_w"] + sp for v in ws[:wi])))
            ts = ",".join(f"{t:.4f}" for t, _ in pos)
            xv = ",".join(f"{p:.1f}" for _, p in pos)
            steps += [cmd("prop.setExpression", layer=n, path="transform/position",
                          expression=f"// Re-centre the line on every new word (hard jump, no slide).\nvar ts=[{ts}],xs=[{xv}];var x=xs[0];"
                                     f"for(var i=0;i<ts.length;i++){{if(time>=ts[i]-0.0001)x=xs[i];}}[x,{y:.1f},0]")]
        if w.get("type") == "typewriter":
            d = w.get("dur", 0.2)
            steps += [cmd("layer.addTextAnimator", layer=n, properties=["opacity"]),
                      cmd("prop.set", layer=n, path="text/animators/animator/properties/opacity", value=0),
                      cmd("prop.set", layer=n, path="text/animators/animator/selectors/rangeSelector/advanced/shape", value=0),
                      cmd("prop.setExpression", layer=n, path="text/animators/animator/selectors/rangeSelector/start",
                          expression=f"// Typewriter: {len(w['text'])} characters in {d}s, the newest one still fading in.\n"
                                     f"var u=Math.min(1,Math.max(0,(time-inPoint+{1/FPS:.4f})/{d}));u*100")]
        if w.get("bloom"):
            D = BL["dur"]
            steps += [cmd("effect.apply", effect="Gaussian Blur", layers=[n]),
                      cmd("prop.setExpression", layer=n, path="effects/#1/blurriness",
                          expression=f"// Bloom-in: the word lands soft and decays sharp in {D}s.\nvar u=Math.min(1,Math.max(0,(time-inPoint)/{D}));{BL['blurPeak']}*Math.pow(1-u,2)"),
                      cmd("effect.apply", effect="Glow", layers=[n]),
                      # Glow Based On = Alpha, threshold 0: the whole word glows in its own cream (Color Channels at
                      # threshold 20 barely shows on thin type)
                      cmd("prop.set", layer=n, path="effects/#2/based", value=0),
                      cmd("prop.set", layer=n, path="effects/#2/threshold", value=0),
                      cmd("prop.set", layer=n, path="effects/#2/radius", value=BL["glowRadius"]),
                      cmd("prop.setExpression", layer=n, path="effects/#2/intensity",
                          expression=f"// Bloom-in glow: {BL['glowPeak']} -> 0 over {D}s ((1-u)^1.5, measured halo decay).\nvar u=Math.min(1,Math.max(0,(time-inPoint)/{D}));{BL['glowPeak']}*Math.pow(1-u,1.5)")]
        words_out.append(dict(card=ci, name=n, text=w["text"], a=a, b=b, size=size, layout=lay, x=round(xs[wi], 1), y=round(y, 1),
                              bloom=bool(w.get("bloom")), type=w.get("type", "cut"), style=w["_style"]))
run(steps)
say("type layers:", len(words_out))

# ---- 6. exposure ramps --------------------------------------------------------------------
steps = [cmd("comp.open", comp=COMP)]
SHAPES = {"expo": "Math.pow(2,10*(u-1))*(u>0?1:0)", "step": "(u>0?0.75+0.25*u:0)", "slow": "Math.pow(u,1.8)", "decay": "(u<1?Math.pow(1-u,2):0)"}
for ri, r in enumerate(cfg["ramps"]):
    n = f"ramp_{ri:02d}"
    a, b = fr(r["a"]), fr(r["b"])
    sh = SHAPES[r.get("shape", "expo")]
    k = f"var u=Math.min(1,Math.max(0,(time-{a})/{max(1 / FPS, b - a - 1 / FPS):.4f}));var k={sh};"  # u reaches 1 on the last frame before b (the flash)
    steps += [cmd("layer.newAdjustment", name=n), *span(n, a, b),
              cmd("effect.apply", effect="Exposure", layers=[n]),
              cmd("prop.setExpression", layer=n, path="effects/#1/master/exposure",
                  expression=f"// Exposure ramp ({r.get('shape', 'expo')}) to +{r['stops']} stops into the cut.\n{k}{r['stops']}*k"),
              cmd("prop.setExpression", layer=n, path="effects/#1/master/gamma",
                  expression=f"// Mids lift with the ramp so the dark card/smoke comes up too, not only the highlights.\n{k}1+0.35*{r['stops']}*k"),
              cmd("effect.apply", effect="Glow", layers=[n]),
              cmd("prop.set", layer=n, path="effects/#2/threshold", value=70),
              cmd("prop.set", layer=n, path="effects/#2/radius", value=70),
              cmd("prop.setExpression", layer=n, path="effects/#2/intensity", expression=f"// Bloom rides the ramp.\n{k}{r['glow']}*k")]
run(steps)
say("ramps:", len(cfg["ramps"]))

# ---- 6b. CRT look (option): scanlines, RGB split, curved vignette + bulge, flicker ------------
crt_names = []
if OPT.get("crt"):
    # everything native (skills/crt-vhs-look's order: under the flash, over the picture and the type)
    steps = [cmd("comp.open", comp=COMP),
             # scanlines: a black solid cut into 4 px horizontal blinds (Venetian Blinds, direction 0 = horizontal)
             cmd("layer.newSolid", name="crt_lines", color="#000000"), *span("crt_lines", 0, DUR),
             cmd("effect.apply", effect="Venetian Blinds", layers=["crt_lines"]),
             cmd("prop.set", layer="crt_lines", path="effects/#1/direction", value=0),
             cmd("prop.set", layer="crt_lines", path="effects/#1/width", value=4),
             cmd("prop.set", layer="crt_lines", path="effects/#1/completion", value=62),
             cmd("prop.set", layer="crt_lines", path="effects/#1/feather", value=1),
             cmd("prop.set", layer="crt_lines", path="transform/opacity", value=OPT.get("crtLines", 38)),
             # curved tube edge: black solid with an inverted, rounded, feathered mask
             cmd("layer.newSolid", name="crt_vignette", color="#000000"), *span("crt_vignette", 0, DUR),
             cmd("layer.addMask", layer="crt_vignette", shape="rounded", rect=[CW * 0.035, CH * 0.025, CW * 0.93, CH * 0.95], roundness=CW * 0.09),
             cmd("layer.setMask", layer="crt_vignette", mask=1, inverted=True),
             cmd("prop.set", layer="crt_vignette", path="masks/mask/feather", value=[CW * 0.08, CW * 0.08]),
             cmd("layer.newAdjustment", name="crt_tube"), *span("crt_tube", 0, DUR),
             # RGB split: red and blue pushed apart, stronger towards the edges
             cmd("effect.apply", effect="VR Chromatic Aberrations", layers=["crt_tube"]),
             cmd("prop.set", layer="crt_tube", path="effects/#1/aberrationRed", value=OPT.get("crtSplit", 6)),
             cmd("prop.set", layer="crt_tube", path="effects/#1/aberrationBlue", value=-OPT.get("crtSplit", 6)),
             # the tube's curve
             cmd("effect.apply", effect="Optics Compensation", layers=["crt_tube"]),
             cmd("prop.set", layer="crt_tube", path="effects/#2/fieldOfView", value=OPT.get("crtCurve", 14)),
             # darker corners
             cmd("effect.apply", effect="Vignette", layers=["crt_tube"]),
             cmd("prop.set", layer="crt_tube", path="effects/#3/amount", value=OPT.get("crtVignette", 35)),
             # flicker: two beating sines + a per-frame jitter, about +-0.06 stops
             cmd("effect.apply", effect="Exposure", layers=["crt_tube"]),
             cmd("prop.setExpression", layer="crt_tube", path="effects/#4/master/exposure",
                 expression="// CRT flicker: ~+-0.06 stops.\nvar f=Math.floor(time*30);0.035*Math.sin(time*2*Math.PI*7.3)+0.025*Math.sin(time*2*Math.PI*23.1)+0.03*(((f*9301+49297)%233280)/233280-0.5)")]
    run(steps)
    crt_names = ["crt_tube", "crt_lines", "crt_vignette"]
    say("CRT look")

# ---- 7. placeholder labels, flashes -------------------------------------------------------
steps = [cmd("comp.open", comp=COMP)]
labels = []
if cfg.get("placeholderLabels"):
    for n, a, b, s in names:
        if s and (s.get("label")) and n.startswith("shot_") and not n.endswith("_bg"):
            ln = f"label_{n[5:]}"
            steps += [cmd("layer.newText", text=f"PLACEHOLDER  {s['label']}", name=ln, position=[22, CH - 22], font=ST["font"], style="Medium",
                          size=15, fill="#F1ECDD", justify="left"), *span(ln, a, b),
                      cmd("prop.set", layer=ln, path="transform/opacity", value=55)]
            labels.append(ln)
flashes = []
for fi, f in enumerate(cfg["flashes"]):
    n = f"flash_{fi:02d}"
    a = fr(f["t"])
    steps += [cmd("layer.newSolid", name=n, color=ST["flashColorBW"] if f.get("bw") else ST["flashColor"]), *span(n, a, a + f["frames"] / FPS)]
    flashes.append(n)
run(steps)
say("labels", len(labels), "flashes", len(flashes))

# ---- 8. stack order -----------------------------------------------------------------------
media_names = [n for n, *_ in names if n.startswith(("shot_", "clip_"))]
order_front = ((["grade_bw"] if F0 > 0 else []) + ["grade_film", "grain"] + [w["name"] for w in words_out]
               + [f"edgeblur_{w['card']:02d}_{s}" for w in words_out if w["layout"] == "bigscroll" for s in "LR"]
               + [f"ramp_{i:02d}" for i in range(len(cfg["ramps"]))] + crt_names + labels + flashes)
steps = [cmd("comp.open", comp=COMP)]
steps += [cmd("layer.arrange", layers=[n], to="back") for n in reversed(media_names)]
steps += [cmd("layer.arrange", layers=[c], to="back") for c in ("card_film", "card_bw") if any(nm == c for nm, *_ in names) or not CARD_SOLID]
steps += [cmd("layer.arrange", layers=corner_names, to="front")] if corner_names else []
steps += [cmd("layer.arrange", layers=[n], to="front") for n in order_front]
run(steps)
json.dump(dict(duration=DUR, fps=FPS, shots=[{k: v for k, v in s.items()} for s in shots], words=words_out,
               flashes=cfg["flashes"], ramps=cfg["ramps"], style=ST), open(OUT[:-7] + ".build.json", "w"), indent=1)
if BRIDGE:
    run([cmd("file.save")])
say("done ->", OUT, f"{len(media_names)} shots, {len(words_out)} type layers, {len(flashes)} flashes, {len(cfg['ramps'])} ramps")
