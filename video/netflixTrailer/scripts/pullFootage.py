"""Pull footage for a true-crime / trailer edit from any video URL: scan it, list the usable shots, download only the
ranges you pick in HD, and find the subject in each so EffectCraft can frame it 9:16.

    # 1. scan: low-res copy (~144p) + subtitles + metadata, scene cuts -> shots.json + a numbered contact sheet
    python video/netflixTrailer/scripts/pullFootage.py scan URL --out projects/<name>/source
    # 2. pull: HD download of only the picked ranges (yt-dlp --download-sections), one file per range
    python video/netflixTrailer/scripts/pullFootage.py pull URL --out projects/<name>/source --ranges "75.2-79.0,120-124.5"
    #    or every shot in shots.json whose number is listed:  --shots 3,7,12
    # 3. locate: where the person is in each clip (video/findPerson), for the 9:16 framing done in EffectCraft
    python video/netflixTrailer/scripts/pullFootage.py locate projects/<name>/source/clips

How it works
- scan: `yt-dlp -f worstvideo` (video only, tiny) for the whole video plus `--write-auto-subs` (English) and
  `--write-info-json`. Scene cuts come from ffmpeg `scdet` (threshold 10) on that copy; shots shorter than 0.6 s are
  merged into their neighbour. Each shot gets its start/end, mean luma and a thumbnail; `shots.jpg` is a numbered
  contact sheet to pick from by eye, `shots.json` the list. `transcript.txt` is the de-duplicated subtitle text with a
  time stamp every 30 s, for fact-checking and picking soundbites.
- pull: one `yt-dlp --download-sections "*A-B" --force-keyframes-at-cuts -f "bv*[height<=H]+ba/b"` per range, so only
  those seconds are fetched. Files are `clips/<A>-<B>.mp4` (times in the source, seconds), so the source time of any
  frame stays known.
- locate: runs `video/findPerson/findPerson.py --pick largest` on each clip (YOLO11 + CLIP) and writes
  `<clip>.person.json`; the builder reads `summary.centre` and frames the shot in EffectCraft (fill the height,
  anchor on the subject, clamped so the frame stays covered). No ffmpeg crop: all framing, trims and cuts happen
  inside EffectCraft on the downloaded sections (house rule).

Needs yt-dlp and ffmpeg on PATH (fetching and scene detection only); locate uses uv for findPerson.
"""
import argparse, glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FINDPERSON = os.path.join(REPO, "video", "findPerson", "findPerson.py")


def sh(args, **kw):
    print("+", " ".join(str(a) for a in args)[:300], flush=True)
    return subprocess.run(args, check=True, **kw)


def vtt_to_text(vtt, out):
    lines, last, t = [], None, 0
    for l in open(vtt, encoding="utf-8").read().splitlines():
        m = re.match(r"(\d+):(\d+):(\d+)\.\d+ -->", l)
        if m:
            t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
            continue
        if not l.strip() or "<" in l or l.startswith(("WEBVTT", "Kind", "Language")):
            continue
        if l != last:
            lines.append((t, l.strip()))
            last = l
    blocks, cur, buf = [], None, []
    for t, l in lines:
        if t // 30 != cur:
            if buf:
                blocks.append(f"[{cur * 30 // 60:02d}:{cur * 30 % 60:02d}] " + " ".join(buf))
            cur, buf = t // 30, []
        buf.append(l)
    if buf:
        blocks.append(f"[{cur * 30 // 60:02d}:{cur * 30 % 60:02d}] " + " ".join(buf))
    open(out, "w", encoding="utf-8").write("\n".join(blocks).replace("&gt;", ">").replace("&nbsp;", " "))


def scan(a):
    os.makedirs(a.out, exist_ok=True)
    low = os.path.join(a.out, "scan.mp4")
    if not os.path.exists(low):
        sh(["yt-dlp", "--no-update", "-f", "worstvideo[ext=mp4]/worstvideo/worst", "-o", low, "--write-info-json", a.url])
    if not glob.glob(os.path.join(a.out, "scan*.vtt")):
        # subtitles separately and non-fatal: YouTube answers 429 to subtitle requests now and then
        subprocess.run(["yt-dlp", "--no-update", "--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", "en-orig,en",
                        "--sub-format", "vtt", "--sleep-subtitles", "5", "-o", os.path.join(a.out, "scan.%(ext)s"), a.url])
    vtts = sorted(glob.glob(os.path.join(a.out, "scan*.vtt")), key=lambda p: ("orig" not in p, p))
    if vtts:
        vtt_to_text(vtts[0], os.path.join(a.out, "transcript.txt"))
    o = subprocess.run(["ffmpeg", "-v", "error", "-i", low, "-vf", f"scdet=threshold={a.threshold},metadata=print:file=-", "-an", "-f", "null", "-"],
                       capture_output=True, text=True).stdout
    cuts = [float(m) for m in re.findall(r"lavfi\.scd\.time=([\d.]+)", o)]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", low], capture_output=True, text=True).stdout)
    edges = [0.0] + cuts + [dur]
    shots = []
    for s, e in zip(edges, edges[1:]):
        if shots and (e - s < a.min_shot):
            shots[-1]["end"] = round(e, 3)
            continue
        shots.append({"n": len(shots), "start": round(s, 3), "end": round(e, 3)})
    thumbs = os.path.join(a.out, "thumbs")
    os.makedirs(thumbs, exist_ok=True)
    for s in shots:
        s["dur"] = round(s["end"] - s["start"], 3)
        mid = s["start"] + s["dur"] / 2
        p = os.path.join(thumbs, f"{s['n']:04d}.jpg")
        if not os.path.exists(p):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{mid:.2f}", "-i", low, "-frames:v", "1", "-vf",
                            f"scale=192:108,drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='{s['n']} {s['start']:.0f}s':x=2:y=2:fontsize=12:fontcolor=yellow:box=1:boxcolor=black",
                            p], check=False)
    json.dump({"url": a.url, "duration": dur, "shots": shots}, open(os.path.join(a.out, "shots.json"), "w"), indent=1)
    per = 100
    for k in range(0, len(shots), per):
        sh(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-start_number", str(k), "-i", os.path.join(thumbs, "%04d.jpg"),
            "-frames:v", "1", "-vf", "tile=10x10", os.path.join(a.out, f"shots_{k // per:02d}.jpg")])
    print(f"{len(shots)} shots over {dur:.0f}s -> {a.out}/shots.json, shots_*.jpg, transcript.txt")


def pull(a):
    clips = os.path.join(a.out, "clips")
    os.makedirs(clips, exist_ok=True)
    ranges = []
    if a.ranges:
        for r in a.ranges.split(","):
            s, e = r.split("-")
            ranges.append((float(s), float(e)))
    if a.shots:
        sj = json.load(open(os.path.join(a.out, "shots.json")))["shots"]
        for n in a.shots.split(","):
            s = sj[int(n)]
            ranges.append((s["start"], s["end"]))
    for s, e in ranges:
        out = os.path.join(clips, f"{s:.2f}-{e:.2f}.mp4")
        if os.path.exists(out):
            continue
        sh(["yt-dlp", "--no-update", "-f", f"bv*[height<={a.height}][ext=mp4]+ba[ext=m4a]/bv*[height<={a.height}]+ba/b", "--merge-output-format", "mp4",
            "--download-sections", f"*{s:.2f}-{e:.2f}", "--force-keyframes-at-cuts", "-o", out, a.url])
    print(f"{len(ranges)} ranges -> {clips}")


def locate(a):
    """findPerson on each source clip -> <clip>.person.json (summary.centre = the subject, source px). Nothing is
    cropped or re-encoded: the builder frames 9:16 inside EffectCraft with the layer's anchor/position/scale."""
    files = sorted(glob.glob(os.path.join(a.src, "*.mp4"))) if os.path.isdir(a.src) else [a.src]
    for f in files:
        pj = os.path.splitext(f)[0] + ".person.json"
        if os.path.exists(pj):
            continue
        subprocess.run(["uv", "run", "--no-project", "--with", "ultralytics", "--with", "lap", "--with", "transformers", "python", FINDPERSON, f,
                        "--pick", a.pick, "--aspect", "9:16", "--every", "0.5", "--out", pj], capture_output=True)
        try:
            c = json.load(open(pj))["summary"].get("centre")
        except Exception:
            c = None
        print(f"{os.path.basename(f)}: subject centre {c}")


ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
sp = ap.add_subparsers(dest="cmd", required=True)
p = sp.add_parser("scan"); p.add_argument("url"); p.add_argument("--out", required=True)
p.add_argument("--threshold", type=float, default=10); p.add_argument("--min-shot", type=float, default=0.6)
p = sp.add_parser("pull"); p.add_argument("url"); p.add_argument("--out", required=True)
p.add_argument("--ranges"); p.add_argument("--shots"); p.add_argument("--height", type=int, default=1080)
p = sp.add_parser("locate"); p.add_argument("src"); p.add_argument("--pick", default="largest")
a = ap.parse_args()
{"scan": scan, "pull": pull, "locate": locate}[a.cmd](a)
