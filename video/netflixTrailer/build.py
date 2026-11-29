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
FPS = cfg["fps"]
DUR = cfg["duration"]
ST = cfg["style"]
fr = lambda t: round(t * FPS) / FPS
t0 = time.time()
say = lambda *a: print(f"[{time.time()-t0:6.1f}s]", *a, flush=True)


def hexrgb(h, a=None):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return c + ([a] if a is not None else [])


def run(steps, project=True, timeout=900):
    f = os.path.join(PDIR, "_build_steps.json")
    json.dump(steps, open(f, "w"))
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


def prep(path):
    """Downscale a still to 1350 px high (enough for a 1.25x push on a 1080 square) as JPEG: renders stay fast."""
    src = P(path)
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


DIMS = {}


def card_png(kind):
    """Card background: radial centre light over a dark edge, plus soft smoke ribbons (strong in the B&W half)."""
    c = ST["cardBW" if kind == "bw" else "cardFilm"]
    out = f"{MEDIA}/card_{kind}.png"
    if os.path.exists(out):
        return out
    n = S + 160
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
cards_png = {k: card_png(k) for k in ("bw", "film")}  # delete media/card_*.png to regenerate
say("media prepared:", len(media))

# ---- 1. project, comp, imports ------------------------------------------------------------
files = list(dict.fromkeys(list(media.values()) + list(cards_png.values())))
audio = P(cfg["audio"]) if cfg.get("audio") else None
res = run([cmd("file.newProject"),
           cmd("comp.new", name="Trailer 1x1", width=S, height=S, frameRate=FPS, duration=DUR, background="#0E1011"),
           cmd("file.import", paths=files + ([audio] if audio else [])),
           cmd("file.saveAs", path=OUT)], project=False)
items = res[2]["items"]
item = dict(zip(files + ([audio] if audio else []), items))
say("project + imports:", len(items))

# ---- 2. media layers (ids come back, rename next) -----------------------------------------
add, names = [], []
for k, kind in enumerate(("bw", "film")):
    a, b = (0, ST["filmFrom"]) if kind == "bw" else (ST["filmFrom"], DUR)
    add.append(cmd("layer.addItem", comp=1, item=item[cards_png[kind]], time=a, duration=b - a))
    names.append((f"card_{kind}", a, b, None))
shot_layers = []
for i, s in enumerate(shots):
    if s.get("media"):
        add.append(cmd("layer.addItem", comp=1, item=item[media[s["media"]]], time=s["t"], duration=s["end"] - s["t"]))
        names.append((f"shot_{i:02d}", s["t"], s["end"], s))
    if s.get("bgMedia"):
        add.append(cmd("layer.addItem", comp=1, item=item[media[s["bgMedia"]["media"]]], time=s["t"], duration=s["end"] - s["t"]))
        names.append((f"shot_{i:02d}_bg", s["t"], s["end"], s))
if audio:
    add.append(cmd("layer.addItem", comp=1, item=item[audio], time=0))
    names.append(("ref_audio", 0, DUR, None))
res = run([cmd("comp.open", comp=1)] + add)[1:]
ids = [r["layer"] for r in res]
steps = [cmd("comp.open", comp=1)]
for lid, (n, a, b, s) in zip(ids, names):
    steps += [cmd("layer.rename", layer=lid, name=n)] + span(n, a, b)
run(steps)
say("media layers:", len(ids))

# ---- 3. shot transforms -------------------------------------------------------------------
H = 1350
steps = [cmd("comp.open", comp=1)]
cover = S / H * 100
for n, a, b, s in names:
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
    p0, p1 = s.get("push", [1.0, 1.0])
    ease = s.get("ease", "linear")
    e = "u*u*u" if ease == "in" else "1-Math.pow(1-u,3)" if ease == "out" else "u"
    steps += [cmd("prop.setExpression", layer=n, path="transform/scale",
                  expression=f"// Push {p0}->{p1} of the cover scale across the shot ({ease}).\n"
                             f"var u=Math.min(1,Math.max(0,(time-inPoint)/Math.max(0.001,outPoint-inPoint)));var e={e};"
                             f"var k={cover}*({p0}+({p1}-{p0})*e);[k,k,100]")]
    if s.get("smear"):
        steps += [cmd("effect.apply", effect="Directional Blur", layers=[n]),
                  cmd("prop.set", layer=n, path="effects/#1/direction", value=90),
                  cmd("prop.set", layer=n, path="effects/#1/length", value=220)]
run(steps)
say("shot transforms")

# corner marks for frame-in-frame shots
steps = [cmd("comp.open", comp=1)]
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
run([cmd("comp.open", comp=1),
     cmd("layer.newAdjustment", name="grade_bw"), *span("grade_bw", 0, F0),
     cmd("effect.apply", effect="Black & White", layers=["grade_bw"]),
     cmd("effect.apply", effect="Tritone", layers=["grade_bw"]),
     cmd("prop.set", layer="grade_bw", path="effects/#2/highlights", value=hexrgb("#F4F0E2", 1)),
     cmd("prop.set", layer="grade_bw", path="effects/#2/midtones", value=hexrgb("#77746B", 1)),
     cmd("prop.set", layer="grade_bw", path="effects/#2/shadows", value=hexrgb("#030303", 1)),
     cmd("effect.apply", effect="Brightness & Contrast", layers=["grade_bw"]),
     cmd("prop.set", layer="grade_bw", path="effects/#3/contrast", value=28),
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
steps = [cmd("comp.open", comp=1)]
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
    y = c.get("y", 540 + 0.375 * size)
    total = sum(w["_w"] for w in ws) + sp * (len(ws) - 1)
    if lay == "left":
        x0 = c["x"]
    else:
        x0 = S / 2 - total / 2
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
                pos.append((arr[k], S / 2 - tot / 2 + sum(v["_w"] + sp for v in ws[:wi])))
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
steps = [cmd("comp.open", comp=1)]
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

# ---- 7. placeholder labels, flashes -------------------------------------------------------
steps = [cmd("comp.open", comp=1)]
labels = []
if cfg.get("placeholderLabels"):
    for n, a, b, s in names:
        if s and (s.get("label")) and n.startswith("shot_") and not n.endswith("_bg"):
            ln = f"label_{n[5:]}"
            steps += [cmd("layer.newText", text=f"PLACEHOLDER  {s['label']}", name=ln, position=[22, S - 22], font=ST["font"], style="Medium",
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
media_names = [n for n, *_ in names if n.startswith("shot_")]
order_front = (["grade_bw", "grade_film", "grain"] + [w["name"] for w in words_out]
               + [f"edgeblur_{w['card']:02d}_{s}" for w in words_out if w["layout"] == "bigscroll" for s in "LR"]
               + [f"ramp_{i:02d}" for i in range(len(cfg["ramps"]))] + labels + flashes)
steps = [cmd("comp.open", comp=1)]
steps += [cmd("layer.arrange", layers=[n], to="back") for n in reversed(media_names)]
steps += [cmd("layer.arrange", layers=["card_film"], to="back"), cmd("layer.arrange", layers=["card_bw"], to="back")]
steps += [cmd("layer.arrange", layers=corner_names, to="front")] if corner_names else []
steps += [cmd("layer.arrange", layers=[n], to="front") for n in order_front]
run(steps)
json.dump(dict(duration=DUR, fps=FPS, shots=[{k: v for k, v in s.items()} for s in shots], words=words_out,
               flashes=cfg["flashes"], ramps=cfg["ramps"], style=ST), open(OUT[:-7] + ".build.json", "w"), indent=1)
say("done ->", OUT, f"{len(media_names)} shots, {len(words_out)} type layers, {len(flashes)} flashes, {len(cfg['ramps'])} ramps")
