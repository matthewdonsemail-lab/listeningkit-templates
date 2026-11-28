"""Build an IRL 9:16 edit in the house style: one layer of the clip, framed on whoever is talking, whip-panning
between faces when the speaker changes. Captions, unsharp, loop ending and SFX are cloned from the template.

    uv run --no-project --with pillow python irl_build.py irl.json

irl.json: {"template": ".../nickeh30-gta6-v2.ecproj", "out": ".../x.ecproj", "source": ".../clip.mp4",
           "faces": ".../clip.faces.json", "scale": 2.2, "whip": 0.2, "end": 43.0, "captionY": 1380}

How it works
- The clip sits on one layer, scaled `scale`x (2.2 = a close-up on one face; 1920x1080 needs >= 1.78 to fill
  1080x1920). Its position comes from ONE expression holding two arrays, X and Y, one value per comp frame.
  The expression interpolates between frames, so the layer's motion blur sees a smooth path.
- X/Y per frame: put the speaker's smoothed eye point (irl_faces.py) on (540, 680), the eyeline, then clamp
  so the frame never leaves the picture (no black edges, ever).
- Whip pan: where the target changes, the path holds the old framing, then moves to the new face in `whip`
  seconds (expo in-out), so the pan is fast in the middle. Layer motion blur (360 deg shutter) smears it like a
  real whip. A whoosh sits on each whip with its peak at the middle.
- Captions: resync_captions.py makes one word layer per spoken word from the cut's own audio.
- Intro: the template's opener (tile wall zooming 15 % -> 100 % into the first face, exposure flash, flickering
  vignette, intro whoosh) as adjustment layers over the clip.
- Stack, top to bottom: captions, unsharp, exposure ramp-out (loop), vignette, intro zoom, clip. The comp ends at `end`, and the
  exposure ramps to +4 on the last frame.
"""
import json, os, shutil, subprocess, sys

CLI = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
T, FPS = 254016000000, 30
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
OUT, SRC = cfg["out"], cfg["source"]
S, WHIP = cfg.get("scale", 2.2), cfg.get("whip", 0.2)
fx = json.load(open(cfg["faces"]))
W, H = fx["size"]
T0 = fx["start"]
END = min(cfg.get("end", 1e9) - T0, len(fx["frames"]) / FPS)
NF = int(round(END * FPS))


def run(steps):
    f = os.path.join(os.path.dirname(OUT), "_irl_steps.json")
    json.dump([{"command": "comp.open", "params": {"comp": 1}}] + steps, open(f, "w"))
    o = subprocess.run([CLI, "run", "--commands", f, "--project", OUT, "--save", "--json"], capture_output=True, text=True)
    os.remove(f)
    if o.returncode:
        raise SystemExit(o.stderr[-800:])
    return [r["result"] for r in json.loads(o.stdout)["result"]][1:]


def cmd(c, **p):
    p.setdefault("comp", 1)
    return {"command": c, "params": p}


def span(lid, a, b):
    return [cmd("layer.timing", layers=[lid], **{"in": a}), cmd("layer.timing", layers=[lid], out=b)] * 2


shutil.copy(cfg["template"], OUT)
L = json.load(open(OUT, encoding="utf-8"))["items"]["1"]["kind"]["layers"]
by = {l["name"]: l for l in L}
keep = {by[n]["id"] for n in ("wd_005", "unsharp_110_r5", "exposure_out_loop", "sfx_loop_riser",
                               "tilezoom_split_01", "intro_vignette", "sfx_intro_whoosh", "sfx_intro_flash")}
whoosh_t = min((l for l in L if l["name"].startswith("sfx_whoosh")), key=lambda l: l["in_point"])
sw = min((l for l in L if l["name"].startswith("swish")), key=lambda l: l["in_point"])
whoosh_off = (whoosh_t["start_time"] - (sw["in_point"] + sw["out_point"]) / 2) / T
whoosh_len = (whoosh_t["out_point"] - whoosh_t["in_point"]) / T
keep.add(whoosh_t["id"])

# --- framing path
xmax, ymax = (W * S - 1080) / 2, (H * S - 1920) / 2
clamp = lambda v, m, c: max(c - m, min(c + m, v))
fr = fx["frames"][:NF]
tgt = [(clamp(540 - (f["sx"] - W / 2) * S, xmax, 540), clamp(680 - (f["sy"] - H / 2) * S, ymax, 960)) for f in fr]
# position = layer anchor (source centre) in comp px; eyes land on (540,680) unless clamped
changes = [i for i in range(1, len(fr)) if fr[i]["track"] != fr[i - 1]["track"]]
X, Y = [p[0] for p in tgt], [p[1] for p in tgt]
n = max(2, int(round(WHIP * FPS)))
whips = []
for c in changes:
    a, b = max(0, c - n // 2), min(len(fr) - 1, c + n - n // 2)
    x0, y0, x1, y1 = X[a], Y[a], X[b], Y[b]
    for i in range(a, b + 1):
        u = (i - a) / (b - a)
        e = (2 ** (20 * u - 10)) / 2 if u < 0.5 else (2 - 2 ** (-20 * u + 10)) / 2  # expo in-out
        e = 0 if u == 0 else 1 if u == 1 else e
        X[i], Y[i] = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
    whips.append(((a + b) / 2 / FPS, abs(x1 - x0) + abs(y1 - y0)))
whips = [w for w in whips if w[1] > 60]  # a target change that barely moves the frame isn't a whip
expr = ("// Framing on whoever is talking (irl_faces.py), whip pans between faces. One value per comp frame,\n"
        "// interpolated so motion blur sees the path.\n"
        f"var X={json.dumps([round(v, 1) for v in X])};\nvar Y={json.dumps([round(v, 1) for v in Y])};\n"
        "var f=Math.max(0,Math.min(X.length-1.001,time*30));var i=Math.floor(f),u=f-i;var j=Math.min(i+1,X.length-1);"
        "var p=[X[i]+(X[j]-X[i])*u, Y[i]+(Y[j]-Y[i])*u];\n"
        "// Intro: her moving eyes held on (540,680) while the scale pushes in from full height.\n"
        "// The path is built for scale SCALE; at the intro's smaller scale the same eye point sits at 540 + (p - 540) * s / SCALE.\n"
        "var sc=transform.scale[0]/100,r=sc/SCALE;var x=540+(p[0]-540)*r,y=680+(p[1]-680)*r;\n"
        "// never past the picture's edges (no black): the frame covers 1080x1920 at every scale\n"
        "var mx=(SRCW*sc-1080)/2,my=(SRCH*sc-1920)/2;[Math.max(540-mx,Math.min(540+mx,x)),Math.max(960-my,Math.min(960+my,y)),0]")

INTRO_D = (by["Intro Facecam"]["out_point"] - by["Intro Facecam"]["in_point"]) / T
expr = expr.replace("SCALE", "%.4f" % S).replace("SRCW", str(W)).replace("SRCH", str(H))
item = run([{"command": "file.import", "params": {"paths": [SRC]}}])[0]["items"][0]
r = run([cmd("layer.addItem", item=item, time=-T0)])[0]
lid = (r.get("layers") or [r.get("layer")])[0]
run(span(lid, 0, END) + [
    cmd("prop.setExpression", layer=lid, path="transform/position", expression=expr),
    cmd("layer.setSwitch", layers=[lid], switch="motionBlur", value=True),
    cmd("layer.rename", layer=lid, name="clip_follow_speaker"),
    cmd("comp.settings", duration=END)])


# intro: the template's opener, logically right for IRL. The Motion Tile goes on the CLIP layer itself, so it
# tiles the full uncropped 1920x1080 frame (in layer space, before the crop). Tile size 15 % -> 100 % expo in 0.5 s,
# centred on the first speaker's eyes, while the layer scale pushes from full height (1920/1080 = 177.8 %) into
# the close-up (`scale`) over the intro: a wall of whole frames -> one whole frame -> her face. The adjustment
# layer keeps only the exposure flash (+4 -> 0); the flickering vignette and the intro whoosh/flash come along.
# Tile size, not a 700 % canvas: same look, and no 1.6 GB frame buffer at full res.
INTRO = (by["Intro Facecam"]["out_point"] - by["Intro Facecam"]["in_point"]) / T
iz, vig = by["tilezoom_split_01"]["id"], by["intro_vignette"]["id"]
EX0, EY0 = fr[0]["sx"], fr[0]["sy"]
FILL = 1920 / H * 100
zoom = ("// Intro: wall of whole frames, expo zoom into one within 0.5 s (tile size; canvas stays 100 percent).\n"
        "var a=0.5,s0=15,t=time;var u=Math.min(1,Math.max(0,t/a));\n"
        "var e=u>=1?1:1-Math.pow(2,-10*u);t>=" + "%.4f" % INTRO + "?100:s0*Math.exp(Math.log(100/s0)*e)")
scale_expr = ("// Intro: full-height frame (%.1f %%) pushing into the close-up (%.0f %%) by the end of the intro; then fixed.\n"
              "var D=%.4f,u=Math.min(1,Math.max(0,time/D));var e=u*u*(3-2*u);var s=%.3f*Math.exp(Math.log(%.3f/%.3f)*e);[s,s,100]"
              % (FILL, S * 100, INTRO, FILL, S * 100, FILL))
run([cmd("effect.copy", layer=iz, effects=[1]), cmd("effect.paste", layers=[lid])])
run(span(iz, 0, INTRO) + span(vig, 0, INTRO) + [
    cmd("prop.set", layer=lid, path="effects/#1/outputWidth", value=100),
    cmd("prop.set", layer=lid, path="effects/#1/outputHeight", value=100),
    # Zoom ABOUT her eyes: the tile holding the whole frame at size z sits at P + (C - P) * z, so the eye point P
    # stays put; at z = 100 % it is the frame centre C and the effect is an exact identity for the rest of the clip.
    cmd("prop.setExpression", layer=lid, path="effects/#1/tileCenter",
        expression="var z=effect(1)(\"tileWidth\")/100;[%.1f+(%.1f-%.1f)*z,%.1f+(%.1f-%.1f)*z]" % (EX0, W / 2, EX0, EY0, H / 2, EY0)),
    cmd("prop.setExpression", layer=lid, path="effects/#1/tileWidth", expression=zoom),
    cmd("prop.setExpression", layer=lid, path="effects/#1/tileHeight", expression=zoom),
    cmd("prop.setExpression", layer=lid, path="transform/scale", expression=scale_expr),
    # the adjustment layer's own tile + transform become identity; it keeps only the exposure flash
    cmd("prop.set", layer=iz, path="effects/#1/outputWidth", value=100),
    cmd("prop.set", layer=iz, path="effects/#1/tileWidth", value=100), cmd("prop.set", layer=iz, path="effects/#1/tileHeight", value=100),
    cmd("prop.setExpression", layer=iz, path="effects/#2/scaleWidth", expression="100"),
    cmd("prop.setExpression", layer=iz, path="effects/#2/scaleHeight", expression="100"),
    cmd("prop.setExpression", layer=iz, path="effects/#3/master/exposure",
        expression="// Exposure expo-out over the intro zoom: blown out at 0 s, normal by 0.5 s.\n"
                   "var a=0.5,t=time-inPoint;var u=Math.min(1,Math.max(0,t/a));u>=1?0:4*Math.pow(2,-10*u)*(1-u)"),
    cmd("layer.rename", layer=iz, name="intro_flash")])
for n in ("sfx_intro_whoosh", "sfx_intro_flash"):  # keep their template timing relative to 0
    l = by[n]
    run([cmd("layer.timing", layers=[l["id"]], start=l["start_time"] / T)] + span(l["id"], 0, (l["out_point"] - l["in_point"]) / T))

# whooshes on the whips
dups = [x[0] for x in run([cmd("edit.duplicate", layers=[whoosh_t["id"]]) for _ in whips])]
steps = []
for k, (d, (t, _)) in enumerate(zip(dups, whips)):
    st = t + whoosh_off
    steps += [cmd("layer.timing", layers=[d], start=st)] + span(d, max(0, st), min(END, st + whoosh_len)) + [cmd("layer.rename", layer=d, name=f"sfx_whoosh_{k:02d}")]
run(steps)

# loop ending + riser, captions seed, cleanup, stack
exp, riser, cap = by["exposure_out_loop"]["id"], by["sfx_loop_riser"]["id"], by["wd_005"]["id"]
rl = by["sfx_loop_riser"]; rdur = (rl["out_point"] - rl["in_point"]) / T
run([cmd("prop.setExpression", layer=exp, path="effects/#1/master/exposure",
         expression=f"// Exposure ramps out to +4 on the last frame so the clip loops.\nvar a={END-0.6:.4f},b={END-1/FPS:.4f};var u=Math.min(1,Math.max(0,(time-a)/(b-a)));u<=0?0:4*Math.pow(2,10*(u-1))")]
    + span(exp, END - 0.7, END) + [cmd("layer.timing", layers=[riser], start=END - rdur)] + span(riser, END - rdur, END)
    + [cmd("layer.rename", layer=cap, name="cap_000"), cmd("layer.setSwitch", layers=[cap], switch="audio", value=False),
       # IRL: handheld street faces sit high in frame, so captions go in the lower third, under the chin
       cmd("prop.set", layer=cap, path="transform/position", value=[540, cfg.get("captionY", 1380), 0])])
run([cmd("edit.clear", layers=[l["id"] for l in L if l["id"] not in keep and l["id"] != whoosh_t["id"]]),
     cmd("edit.clear", layers=[whoosh_t["id"]])])
run([cmd("layer.arrange", layers=[lid], to="back"), cmd("layer.arrange", layers=[iz], to="front"),
     cmd("layer.arrange", layers=[vig], to="front"), cmd("layer.arrange", layers=[exp], to="front"),
     cmd("layer.arrange", layers=[by["unsharp_110_r5"]["id"]], to="front"), cmd("layer.arrange", layers=[cap], to="front")])
print(f"{OUT}: {END:.2f} s, {len(whips)} whip pans, scale {S}")
r = subprocess.run(["uv", "run", "--no-project", "--with", "pillow", "python", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resync_captions.py"), OUT],
                   capture_output=True, text=True)
print(r.stdout.strip()[:400] or r.stderr[-600:])
json.dump({"whips": [round(w[0], 3) for w in whips], "end": END}, open(OUT[:-7] + ".build.json", "w"))
