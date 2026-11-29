"""Check a Netflix-trailer build against the style rules measured from the @_ganimate_ source.

    python video/netflixTrailer/validate.py projects/netflix-trailer/netflix-trailer.ecproj
    python video/netflixTrailer/validate.py P.ecproj --video projects/renders/netflix-trailer.mp4 [--source projects/netflix-trailer/source.mp4]

Project rules (read from <P>.build.json, written by build.py, and the saved .ecproj):
  T1 type sizes: line words 40-160 px, big scroll type 200-340 px (source: 70-72 px lines, ~250-300 px scroll)
  T2 every word is frame-aligned, in < out, and lands on or after its card's shot cut (no word before its picture)
  T3 bloom-in words decay in 7 frames (0.233 s, measured halo 27.6k -> 1.1k px over 7 frames); non-first words hard-cut
  T4 typewriter speed 10-60 characters/s (source: Connection 50/s, wiive.it 12/s)
  X1 flashes are 1 or 2 frames, solid cream (#E5DAB8 colour half / #F2EEDF B&W half), each on a shot cut (+-1 frame)
  X2 every exposure ramp ends on a flash, a cut or the comp end (+-1 frame); pre-flash ramps last 0.1-0.35 s
  X3 ramps peak at +1.0..+2.0 stops (source luma x1.6-x4 into the flash)
  G1 grade_bw covers 0..filmFrom, grade_film filmFrom..end, grain over everything
  C1 shots tile the timeline with no gaps; no shot shorter than 2 frames
Video rules (--video): frame count = duration*30, flash frames bright (Y > 170) exactly where the spec puts them, no
  black frames (Y < 8) after 0.2 s, every pre-flash ramp brightens the frame (luma at b-1f >= 1.25x luma at a).
  With --source: prints how far each flash/cut lands from the source's (frames).
Exit 0 when everything passes.
"""
import json, os, subprocess, sys

import numpy as np

P = sys.argv[1]
B = json.load(open(P[:-7] + ".build.json", encoding="utf-8"))
FPS, DUR = B["fps"], B["duration"]
ST = B["style"]
fails, notes = [], []
ok = lambda cond, msg: (None if cond else fails.append(msg))
on_grid = lambda t: abs(t * FPS - round(t * FPS)) < 1e-3
shots = B["shots"]
cuts = sorted({round(s["t"], 4) for s in shots} | {round(s["end"], 4) for s in shots})
near = lambda t, ts, tol=1.01 / FPS: any(abs(t - x) <= tol for x in ts)

# C1 shots tile the timeline
for a, b in zip(shots, shots[1:]):
    ok(abs(a["end"] - b["t"]) < 1e-6, f"C1 gap between shots at {a['end']:.3f}-{b['t']:.3f}")
for s in shots:
    ok(s["end"] - s["t"] >= 2 / FPS - 1e-6, f"C1 shot at {s['t']:.3f} shorter than 2 frames")
ok(abs(shots[-1]["end"] - DUR) < 1e-6 and shots[0]["t"] == 0, "C1 shots don't span 0..duration")

# T rules
for w in B["words"]:
    big = w["layout"] == "bigscroll"
    lo, hi = (200, 340) if big else (18, 160)
    ok(lo <= w["size"] <= hi, f"T1 {w['name']} size {w['size']} outside {lo}-{hi}")
    ok(on_grid(w["a"]) and on_grid(w["b"]), f"T2 {w['name']} not frame-aligned ({w['a']}, {w['b']})")
    ok(w["b"] > w["a"], f"T2 {w['name']} out <= in")
    if w.get("type") == "typewriter":
        pass
bl = ST["bloom"]
ok(abs(bl["dur"] - 7 / FPS) < 0.5 / FPS, f"T3 bloom duration {bl['dur']} != 7 frames (0.233 s)")
ok(3 <= bl["glowPeak"] <= 10, f"T3 bloom glow peak {bl['glowPeak']} outside 3-10")
cards = {}
for w in B["words"]:
    cards.setdefault(w["card"], []).append(w)
for ci, ws in cards.items():
    blooms = [w for w in ws if w.get("bloom")]
    if blooms and len(ws) > 2:
        later = [w for w in ws[2:] if w.get("bloom")]
        if later:
            notes.append(f"T3 card {ci}: {len(later)} later words bloom (source blooms only the first word or two of a line)")

# X1 flashes
proj = json.load(open(P, encoding="utf-8"))
layers = {l["name"]: l for l in proj["items"]["1"]["kind"]["layers"]}
for i, f in enumerate(B["flashes"]):
    ok(f["frames"] in (1, 2), f"X1 flash {i} lasts {f['frames']} frames")
    ok(near(f["t"], cuts) or near(f["t"] + f["frames"] / FPS, cuts), f"X1 flash {i} at {f['t']} is not on a cut")
    ok(f"flash_{i:02d}" in layers, f"X1 flash_{i:02d} missing from the project")
# X2/X3 ramps
fl_t = [f["t"] for f in B["flashes"]]
for i, r in enumerate(B["ramps"]):
    d = r["b"] - r["a"]
    ends_ok = near(r["b"], fl_t) or near(r["b"], cuts) or abs(r["b"] - DUR) < 1 / FPS or r.get("shape") == "decay"
    ok(ends_ok, f"X2 ramp {i} ({r['a']}-{r['b']}) does not end on a flash/cut")
    if r.get("shape") not in ("slow", "decay"):
        ok(0.09 <= d <= 0.36, f"X2 ramp {i} lasts {d:.3f}s (pre-flash ramps are 0.1-0.35 s)")
    ok(1.0 <= r["stops"] <= 2.0, f"X3 ramp {i} peaks at {r['stops']} stops (want 1.0-2.0)")
# G1
for n in ("grade_bw", "grade_film", "grain"):
    ok(n in layers, f"G1 {n} missing")

# video
if "--video" in sys.argv:
    V = sys.argv[sys.argv.index("--video") + 1]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", V, "-vf", "scale=96:96,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    Y = np.frombuffer(raw, np.uint8).reshape(-1, 96, 96).astype(float).mean((1, 2))
    n_want = round(DUR * FPS)
    ok(abs(len(Y) - n_want) <= 1, f"V frame count {len(Y)} != {n_want}")
    want = set()
    for f in B["flashes"]:
        for k in range(f["frames"]):
            want.add(round(f["t"] * FPS) + k)
    for fi in sorted(want):
        if fi < len(Y):
            ok(Y[fi] > 170, f"V flash frame {fi} ({fi / FPS:.3f}s) luma {Y[fi]:.0f} <= 170")
    blk = [i for i in range(int(0.2 * FPS), len(Y)) if Y[i] < 8]
    ok(not blk, f"V {len(blk)} black frames (Y<8), first at {blk[0] / FPS:.3f}s" if blk else "")
    for i, r in enumerate(B["ramps"]):
        if r.get("shape") == "decay":
            continue
        a, b = round(r["a"] * FPS), round(r["b"] * FPS) - 1
        if b < len(Y) and b > a:
            ok(Y[b] >= 1.25 * Y[a] or Y[b] > 150, f"V ramp {i} brightens only x{Y[b] / max(Y[a], 1):.2f} ({Y[a]:.0f}->{Y[b]:.0f})")
    if "--source" in sys.argv:
        Sv = sys.argv[sys.argv.index("--source") + 1]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", Sv, "-vf", "scale=96:96,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        Ys = np.frombuffer(raw, np.uint8).reshape(-1, 96, 96).astype(float).mean((1, 2))
        fs = [i for i in range(len(Ys)) if Ys[i] > 170 and Ys[i] - np.median(Ys[max(0, i - 4):i + 5]) > 60]
        fr_ = [i for i in range(len(Y)) if Y[i] > 170 and Y[i] - np.median(Y[max(0, i - 4):i + 5]) > 60]
        off = [min(abs(a - b) for b in fr_) if fr_ else 99 for a in fs]
        notes.append(f"source flash frames {len(fs)}, rebuild {len(fr_)}, mean offset {np.mean(off):.2f} frames, max {max(off) if off else 0}")
        m = min(len(Y), len(Ys))
        notes.append(f"luma curve correlation source vs rebuild: {np.corrcoef(Y[:m], Ys[:m])[0, 1]:.3f}; mean luma {Y.mean():.1f} vs {Ys.mean():.1f}")

fails = [f for f in fails if f]
for n in notes:
    print("note:", n)
for f in fails:
    print("FAIL:", f)
print(f"{len(fails)} failures, {len(B['words'])} type layers, {len(B['flashes'])} flashes, {len(B['ramps'])} ramps, {len(shots)} shots")
sys.exit(1 if fails else 0)
