"""True-crime short in the Netflix-trailer style: narration lines in matt's cloned voice + footage + newspaper
clippings + soundbites -> a trailer timeline -> EffectCraft project (via build.py).

    uv run --no-project --with pillow --with numpy --with librosa python video/netflixTrailer/trueCrime.py projects/<name>/story.json [--voice-only] [--preview]

story.json (example: projects/kinahan-true-crime/story.json):
  width/height/fps/duration  comp (9:16 = 1080x1920)
  voice     {cmd, cwd}: the clone-speak command; the line text is appended as the last argument. Default is log's
            `bun bin/log.ts clone speak --format wav --json --text "<line>"` run in the log-cli checkout. It writes a
            WAV under ~/.logCli/voiceNotes and prints its path; nothing is played or sent. The clone must exist
            already: this never runs `clone voice`. If speak fails (e.g. no clone), the build stops with its message.
  music     {path, gainDb, duckDb, duckAttack, duckRelease}: a bed under everything, ducked under the voice and the
            soundbites (a stepped audio-levels expression from the laid-out speech spans)
  items     in order: {kind: "line", text, source, cards, shots, anchors} or
            {kind: "soundbite", clip, in, out, speaker, text, source, cards}: a short piece of the source video's own
            audio (and picture), laid in at its own length
  cards     per item, lists of words to put on screen; each word appears on the frame its spoken word starts
            (word times from AssemblyAI on each voice clip / the soundbite); `anchors` maps a card text to a different
            spoken word ("21 December" -> "twenty-first.")
  shots     per line: the line's span is split evenly across its shots and every cut is snapped to the nearest music
            beat (librosa beat track of the bed) inside the line; a shot is {clip, srcIn} (a 9:16 clip from
            pullFootage.py reframe), {still: file in stills/, push:[s0,s1]} (a photo full-bleed with a slow push),
            {clipping: png, move: push|slide} (a cut-out newspaper clipping on the dark card) or
            {card: "film"} (the dark trailer card)
  options   crt (scanlines, RGB split, curved vignette, flicker over the picture), posterizeFps (Posterize Time on
            footage + clippings only: the type and the voice stay smooth), clippings (render the clipping PNGs)
Each line starts with a cut and a cream flash frame, with a short exposure ramp into it (the trailer grammar).
Writes projects/<name>/trailer.json (the generated timeline) and runs build.py on it. --preview also renders a
10 s 540x960 preview to projects/renders/<name>-preview.mp4.
"""
import hashlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
P = lambda p: p if os.path.isabs(p) else os.path.join(REPO, p).replace("\\", "/")
story_path = sys.argv[1]
st = json.load(open(story_path, encoding="utf-8"))
PDIR = os.path.dirname(os.path.abspath(story_path)).replace("\\", "/")
VO = f"{PDIR}/voice"
os.makedirs(VO, exist_ok=True)
FPS = st["fps"]
fr = lambda t: round(t * FPS) / FPS
TRANSCRIBE = os.path.join(REPO, "video", "streamerVertical", "scripts", "transcribe.py")


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)


# ---- 1. voice: one clone-speak call per line, cached by text --------------------------------
man_p = f"{VO}/manifest.json"
man = json.load(open(man_p)) if os.path.exists(man_p) else {}
lines = [it for it in st["items"] if it["kind"] == "line"]
for i, it in enumerate(lines):
    key = hashlib.sha1(it["text"].encode()).hexdigest()[:12]
    wav = f"{VO}/line_{i:02d}_{key}.wav"
    if not os.path.exists(wav):
        v = st["voice"]
        o = subprocess.run(v["cmd"] + [it["text"]], cwd=v["cwd"], capture_output=True, text=True, shell=False)
        if o.returncode:
            raise SystemExit(f"clone speak failed for line {i}: {(o.stderr or o.stdout)[-600:]}")
        out = json.loads(o.stdout[o.stdout.index("{"):])
        shutil.copy(out["path"], wav)
        man[key] = {"text": it["text"], "clonePath": out["path"], "wav": wav, "provider": out.get("provider"), "model": out.get("model")}
        json.dump(man, open(man_p, "w"), indent=1)
        print(f"voice line {i}: {out['path']} ({dur(wav):.2f}s)", flush=True)
    words_p = wav[:-4] + ".words.json"
    if not os.path.exists(words_p):
        subprocess.run([sys.executable, TRANSCRIBE, wav, "--out", words_p], check=True, capture_output=True)
    it["_wav"], it["_words"], it["_dur"] = wav, json.load(open(words_p, encoding="utf-8"))["words"], dur(wav)
if "--voice-only" in sys.argv:
    print("voice done:", len(lines), "lines")
    sys.exit(0)

# soundbites: nothing is cut outside EffectCraft. The source clip goes in as a layer trimmed to [in, out] with its
# own audio on; word times come from a transcript of the whole downloaded clip, shifted to the trim.
for i, it in enumerate([x for x in st["items"] if x["kind"] == "soundbite"]):
    src = f"{PDIR}/source/clips/{it['clip']}"
    words_p = src[:-4] + ".words.json"
    if not os.path.exists(words_p):
        subprocess.run([sys.executable, TRANSCRIBE, src, "--out", words_p], check=True, capture_output=True)
    ws = json.load(open(words_p, encoding="utf-8"))["words"]
    it["_words"] = [dict(w, start=w["start"] - it["in"] * 1000, end=w["end"] - it["in"] * 1000) for w in ws
                    if it["in"] * 1000 - 50 <= w["start"] < it["out"] * 1000]
    it["_dur"] = it["out"] - it["in"]

# ---- 2. music beats -------------------------------------------------------------------------
beats = []
if st.get("music"):
    import librosa
    y, sr = librosa.load(P(st["music"]["path"]), sr=22050, offset=st["music"].get("in", 0), duration=st["duration"] + 2)
    _, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
    beats = [float(b) for b in bt]

# ---- 3. lay out ------------------------------------------------------------------------------
CLIPS = {}
cj = f"{PDIR}/clippings/clippings.json"
if os.path.exists(cj):
    CLIPS = {c["name"]: c for c in json.load(open(cj, encoding="utf-8"))["clippings"]}


def focus(clip):
    """Subject centre in the source clip (pullFootage.py locate -> findPerson), else the frame centre."""
    pj = f"{PDIR}/source/clips/{clip[:-4]}.person.json"
    try:
        c = json.load(open(pj))["summary"]["centre"]
        if c:
            return c
    except Exception:
        pass
    return [960, 540]
W, H = st["width"], st["height"]
t = st["intro"]
shots, cards, flashes, ramps, audio, speech = [], [], [], [], [], []
o = st["open"]
shots.append({"t": 0.0, "card": "film"})
cards.append({"layout": "centre", "size": o["size"], "style": o.get("style", "Bold"),
              "words": [{"text": o["text"], "t": o["t"], "type": o.get("type", "cut"), "dur": o.get("dur", 0.4)}], "out": None})
clean = lambda w: "".join(ch for ch in w.lower() if ch.isalnum())


def word_time(it, target, t0):
    """Start of the spoken word matching `target` (first word of the card) in this item's transcript, in comp time."""
    tw = clean((it.get("anchors") or {}).get(target, target).split()[0])
    for w in it["_words"]:
        cw_ = clean(w["text"])
        if cw_ == tw or cw_.startswith(tw) or (len(tw) >= 5 and cw_[:5] == tw[:5]):  # organisation ~ organization
            return t0 + w["start"] / 1000
    return None


def word_times(it, words, t0):
    out = []
    for w in words:
        tt = word_time(it, w, t0)
        out.append(tt)
    return out


def snap_beat(x, lo, hi):
    c = [b for b in beats if lo + 0.25 <= b <= hi - 0.25]
    return fr(min(c, key=lambda b: abs(b - x))) if c else fr(x)


for k, it in enumerate(st["items"]):
    a = fr(t)
    b = fr(t + it["_dur"])
    nxt = fr(b + st["gap"])
    # flash on the first frame of the item + a ramp into it
    if k > 0:
        flashes.append({"t": a, "frames": 1})
        ramps.append({"a": fr(a - 0.2), "b": a, "stops": 1.3, "glow": 1.0})
    if it["kind"] == "line":
        audio.append({"path": it["_wav"], "t": a, "gainDb": st["voice"].get("gainDb", 0), "name": f"vo_{k:02d}"})
        sp = it["shots"]
        cuts = [a] + [snap_beat(a + (nxt - a) * j / len(sp), a, nxt) for j in range(1, len(sp))]
        for j, s in enumerate(sp):
            sh = {"t": cuts[j]}
            if "clip" in s:
                sh.update(media=f"{PDIR}/source/clips/{s['clip']}", video=True, srcIn=s.get("srcIn", 0), focus=focus(s["clip"]),
                          label=s.get("label", "Crime World podcast"))
            elif "still" in s:
                # a still photo full-bleed under the type: no footage, a slow push (Posterize Time steps it like the clippings)
                sh.update(media=f"{PDIR}/stills/{s['still']}", push=s.get("push", [1.0, 1.08]))
            elif "clipping" in s:
                c = CLIPS[s["clipping"]]
                raw = f"{PDIR}/clippings/{c['raw']}"
                from PIL import Image
                iw, ih = Image.open(raw).size
                x0, y0, x1, y1 = c["crop"]
                sh.update(card="film", clipping=raw, crop=[round(x0 * iw), round(y0 * ih), round(x1 * iw), round(y1 * ih)],
                          edge=c.get("edge", "torn"), tilt=c.get("tilt", 0), move=s.get("move", "push"))
            else:
                sh.update(card=s.get("card", "film"))
            shots.append(sh)
    else:
        src = f"{PDIR}/source/clips/{it['clip']}"
        shots.append({"t": a, "media": src, "video": True, "audio": True, "srcIn": it["in"], "focus": focus(it["clip"]), "label": it["speaker"]})
        shots.append({"t": b, "card": "film"})  # the clip (and its sound) stops exactly at `out`
        cards.append({"layout": "centre", "size": 30, "y": H - 330, "style": "Medium",
                      "words": [{"text": it["speaker"].upper(), "t": a}], "out": b})
    speech.append((a, b))
    for ci, words in enumerate(it["cards"]):
        ts = word_times(it, words, a)
        ts = [x for x in ts if x is not None]
        if not ts:
            print(f"WARN item {k}: card {words} has no matching spoken word; spread", flush=True)
            ts = [a + (b - a) * (ci + 0.3) / len(it["cards"])]
        while len(ts) < len(words):
            ts.append(ts[-1] + 0.15)
        nxt_card = None
        if ci + 1 < len(it["cards"]):
            n2 = word_times(it, it["cards"][ci + 1], a)
            nxt_card = next((x for x in n2 if x is not None), None)
        out = fr(nxt_card) if nxt_card else nxt
        ws = [{"text": w, "t": fr(max(a, x - 0.1)), "bloom": wi == 0} for wi, (w, x) in enumerate(zip(words, ts))]
        cards.append({"layout": "fill", "words": ws, "out": out})
    t = nxt

# outro: sources card
end = st["duration"]
oc = st["outro"]
shots.append({"t": fr(t), "card": "film"})
flashes.append({"t": fr(t), "frames": 2})
cards.append({"layout": "centre", "size": oc["size"], "style": "Medium", "words": [{"text": oc["text"], "t": fr(t + 0.1)}], "out": end})
cards[0]["out"] = fr(st["intro"])
ramps.append({"a": fr(end - 0.6), "b": end, "stops": 1.6, "glow": 0.0, "shape": "expo"})
if t + 1.0 > end:
    print(f"WARN: items run to {t:.2f}s, past the {end}s duration minus the outro", flush=True)
if st.get("music"):
    m = st["music"]
    audio.append({"path": P(m["path"]), "t": 0.0, "gainDb": m["gainDb"], "name": "music_bed", "duck": {"spans": speech, "db": m["duckDb"],
                  "attack": m["duckAttack"], "release": m["duckRelease"]}, "out": end})

spec = {"name": st["name"], "out": st["out"], "bridge": st.get("bridge"), "comp": st.get("comp", 1), "width": W, "height": H, "size": W, "fps": FPS, "duration": end,
        "placeholderLabels": False, "style": st["style"] | {"font": "Satoshi", "fontDir": "C:/Users/0/AppData/Local/Microsoft/Windows/Fonts"},
        "options": st.get("options", {}), "shots": shots, "cards": cards, "flashes": flashes, "ramps": ramps, "audioLayers": audio,
        "sources": [{"text": it["text"], "source": it["source"], "kind": it["kind"]} for it in st["items"]]}
json.dump(spec, open(f"{PDIR}/trailer.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"timeline: {len(shots)} shots, {len(cards)} cards, {len(flashes)} flashes, items end {t:.2f}s / {end}s")
subprocess.run([sys.executable, os.path.join(HERE, "build.py"), f"{PDIR}/trailer.json"], check=True)
if "--preview" in sys.argv:
    name = st["name"]
    prev = P(f"projects/renders/{name}-preview.mp4")
    os.makedirs(os.path.dirname(prev), exist_ok=True)
    subprocess.run(["C:/Users/0/effectcraft/target/release/effectcraft-cli.exe", "render", "--project", P(st["out"]), "--comp", "1", "--out", prev,
                    "--format", "h264", "--start", "0", "--end", "10", "--resolution", "half", "--quality", "best", "--audio", "on", "--bitrate", "6000"], check=True)
    print("preview ->", prev)
