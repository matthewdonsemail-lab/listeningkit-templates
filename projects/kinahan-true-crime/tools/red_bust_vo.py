"""Voiceover for the red bust trailer (matt, 2026-12-02): Nicola Tallant's own lines from her Crime World episodes
(media/redBust/crimeWorld, speaker checked against her "I'm Nicola Tallant" intro with Resemblyzer), over the clean
song (red_bust_song_clean.wav, drenchrome - Matryoshka II, no voice on it).

    python tools/red_bust_vo.py

Each line is cut at word boundaries (faster-whisper small.en word timings in crimeWorld/windows.words.json), its
ends snapped to the nearest quiet, long pauses inside it shortened, and loudness matched. Writes media/redBust/vo/:
  red_bust_vo.wav      the voice alone
  red_bust_mix.wav     voice over the song, the song ducked under her
  red_bust_vo.json     each line's section, text and place in the cut, with its word times
"""
import json, subprocess
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
CW = HERE / "media" / "redBust" / "crimeWorld"
OUT = HERE / "media" / "redBust" / "vo"
SONG = HERE / "media" / "redBust" / "red_bust_song_clean.wav"
SR = 48000
LEAD = 1.0
TAIL = 3.0

LINES = [
    ("cartel", "6d9gwL1NjdY", 167.64, 169.2, 0.7),
    ("christy", "p4eZX4LAwZg", 1.78, 10.5, 0.35),
    ("christy", "p4eZX4LAwZg", 15.9, 20.4, 0.7),
    ("sons", "p4eZX4LAwZg", 260.72, 266.5, 0.6),
    ("daniel", "p4eZX4LAwZg", 108.47, 109.2, 0.12),
    ("daniel", "p4eZX4LAwZg", 113.22, 120.0, 0.7),
    ("taghi", "Xmky36NG9XY", 1322.92, 1325.1, 0.3),
    ("taghi", "Xmky36NG9XY", 1333.27, 1336.1, 0.7),
    ("imperiale", "6d9gwL1NjdY", 129.5, 135.15, 0.35),
    ("imperiale", "6d9gwL1NjdY", 169.3, 173.55, 0.7),
    ("fury", "AvCR6LjeYEE", 61.7, 69.45, 0.7),
    ("ending", "6d9gwL1NjdY", 297.65, 300.7, 0.0),
]


def decode(vid, s, e):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", str(CW / f"{vid}.m4a"),
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def env(x, hop=480):
    n = len(x) // hop
    return np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def words_for(vid, s, e):
    allw = json.load(open(CW / "windows.words.json"))
    out = []
    for k, ws in allw.items():
        if k.split("@")[0] == vid:
            out += [w for w in ws if s - 0.05 <= w[0] < e - 0.05]
    return sorted(out)


def cut(vid, s, last):
    pre, post = 0.4, 1.2
    x = decode(vid, s - pre, last + post)
    ev = env(x)
    thr = max(np.percentile(ev, 20) * 2.5, 0.004)
    i0 = int(pre * 100)
    a = i0
    while a > i0 - 10 and ev[a - 1] > thr:
        a -= 1
    i1 = int((last - s + pre) * 100)
    b = i1
    while b < i1 + 10 and ev[b] > thr:
        b += 1
    a, b = max(0, a - 2), min(len(ev), b + 2)
    seg = x[a * 480:b * 480]
    keep, run = [], 0
    e2 = env(seg)
    for j, v in enumerate(e2):
        run = run + 1 if v < thr else 0
        keep.append(run <= 22)
    mask = np.repeat(np.array(keep), 480)
    seg = seg[:len(mask)][mask]
    shift = (s - pre) + a / 100
    return seg, shift, (b - a) / 100 - len(seg) / SR


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    voice, t, meta = [np.zeros(int(LEAD * SR), np.float32)], LEAD, []
    for sec, vid, s, last, gap in LINES:
        seg, shift, shrunk = cut(vid, s, last)
        rms = np.sqrt((seg[np.abs(seg) > 0.01] ** 2).mean())
        seg = seg * (0.1 / rms)
        f = int(0.012 * SR)
        seg[:f] *= np.linspace(0, 1, f)
        seg[-f:] *= np.linspace(1, 0, f)
        ws = words_for(vid, s, last)
        meta.append({"section": sec, "video": vid, "start": round(t, 3), "end": round(t + len(seg) / SR, 3),
                     "text": "".join(w[2] for w in ws).strip(),
                     "words": [[round(t + w[0] - shift, 3), w[2].strip()] for w in ws], "pausesCut": round(shrunk, 2)})
        voice.append(seg)
        voice.append(np.zeros(int(gap * SR), np.float32))
        t += len(seg) / SR + gap
    voice.append(np.zeros(int(TAIL * SR), np.float32))
    v = np.concatenate(voice)
    v = np.clip(v / max(1.0, np.abs(v).max() / 0.89), -1, 1)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(SONG), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout
    song = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    n = len(v)
    if len(song) < n:
        song = np.concatenate([song, np.zeros((n - len(song), 2), np.float32)])
    song = song[:n]
    ve = np.repeat(env(v), 480)
    ve = np.pad(ve, (0, max(0, n - len(ve))))[:n]
    on = (ve > 0.01).astype(np.float32)
    k = int(0.25 * SR)
    c = np.concatenate([[0], np.cumsum(np.pad(on, (k, k), mode="edge"))])
    sm = (c[2 * k:2 * k + n] - c[:n]) / (2 * k)
    duck = 0.55 - 0.33 * np.clip(sm * 1.6, 0, 1)
    fo = int(2.5 * SR)
    song[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = song * duck[:, None] + v[:, None]
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    for name, data in (("red_bust_vo.wav", np.repeat(v[:, None], 2, 1)), ("red_bust_mix.wav", mix)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                        "-c:a", "pcm_s16le", str(OUT / name)], input=data.astype(np.float32).tobytes())
    json.dump({"duration": round(n / SR, 3), "lead": LEAD, "lines": meta}, open(OUT / "red_bust_vo.json", "w"), indent=1)
    for m in meta:
        print(f'{m["start"]:6.2f}-{m["end"]:6.2f} {m["section"]:10s} {m["text"]}')
    print(f"total {n / SR:.2f} s")


if __name__ == "__main__":
    main()
