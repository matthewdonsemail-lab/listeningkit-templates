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
        "[X[i]+(X[j]-X[i])*u, Y[i]+(Y[j]-Y[i])*u, 0]")

item = run([{"command": "file.import", "params": {"paths": [SRC]}}])[0]["items"][0]
r = run([cmd("layer.addItem", item=item, time=-T0)])[0]
lid = (r.get("layers") or [r.get("layer")])[0]
run(span(lid, 0, END) + [
    cmd("prop.set", layer=lid, path="transform/scale", value=[S * 100, S * 100, 100]),
    cmd("prop.setExpression", layer=lid, path="transform/position", expression=expr),
    cmd("layer.setSwitch", layers=[lid], switch="motionBlur", value=True),
    cmd("layer.rename", layer=lid, name="clip_follow_speaker"),
    cmd("comp.settings", duration=END)])


# intro: the template's opener, rebuilt as an adjustment layer over the clip (the template's intro precomp is
# built around a webcam). A Motion Tile wall at 15 % expo-zooms to 100 % in 0.5 s about (540, 680), which is
# where the framing path puts the first speaker's eyes; exposure +4 decays over the zoom; the flickering
# vignette and the intro whoosh and flash come with it. Same curves as the GTA intro.
INTRO = (by["Intro Facecam"]["out_point"] - by["Intro Facecam"]["in_point"]) / T
iz, vig = by["tilezoom_split_01"]["id"], by["intro_vignette"]["id"]
zoom = ("// Intro: Motion Tile wall zoomed out, expo zoom into the first face within 0.5 s.\n"
        "var a=0.5,s0=15,t=time-inPoint;var u=Math.min(1,Math.max(0,t/a));\n"
        "var e=u>=1?1:1-Math.pow(2,-10*u);s0*Math.exp(Math.log(100/s0)*e)")
run(span(iz, 0, INTRO) + span(vig, 0, INTRO) + [
    cmd("prop.set", layer=iz, path="effects/#1/outputWidth", value=700),
    cmd("prop.set", layer=iz, path="effects/#1/outputHeight", value=700),
    cmd("prop.setExpression", layer=iz, path="effects/#2/scaleWidth", expression=zoom),
    cmd("prop.setExpression", layer=iz, path="effects/#2/scaleHeight", expression=zoom),
    cmd("prop.setExpression", layer=iz, path="effects/#3/master/exposure",
        expression="// Exposure expo-out over the intro zoom: blown out at 0 s, normal by 0.5 s.\n"
                   "var a=0.5,t=time-inPoint;var u=Math.min(1,Math.max(0,t/a));u>=1?0:4*Math.pow(2,-10*u)*(1-u)"),
    cmd("layer.rename", layer=iz, name="intro_zoom")])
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
