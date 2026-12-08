"""Voiceover for the short red bust trailer (matt, 2026-12-03): about 60 s (matt asked for 60 with everyone in the story, lines back to back), built like the reference
(references/redBustIntro). One voice line after another runs over the cuts (J-cut), each line starting on a beat of
the clean song. Lines come from The Crime Agents' "Inside the Kinahan Crime Cartel" (reJju5xz8Vw, Nicola Tallant
and the host), the Bellingcat piece (Kj0GLUXWhWo, the narrator and John Mooney), and Daniel Kinahan's own line from
the clip played in reJju5xz8Vw; the super cartel named by its members from jte5lWiwBIk (a Crime World panel),
kdx5GjxG6uA (an Edin Gacanin documentary) and peT74nQmIT4 (The Mob Reporter on Bruno Carbone), so every face on
screen is said by name (matt).

    C:/Python312/python.exe tools/red_bust_short_vo.py

Word times come from the AssemblyAI transcripts in media/redBust/vo2/<id>.words.json. Each phrase is cut from its
first word to its last word (padded, ends snapped to the nearest quiet), loudness matched, and placed so its first
word lands on a song beat. Writes media/redBust/vo2/:
  short_vo.wav     the voice alone
  short_mix.wav    the voice over the song, the song ducked under the voice
  short_vo.json    each line's place, text, word times and the beat grid
"""
import json, re, subprocess
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
VO = HERE / "media" / "redBust" / "vo2"
SONG = HERE / "media" / "redBust" / "red_bust_song_clean.wav"
SR = 48000
BEAT0, BEAT = 0.29, 0.41265
TOTAL = 90.0
END_CARD = 2.6
FADE_OUT = 2.0

LINES = [
    ("open", "Kj0GLUXWhWo", 47.3, "The Kinahans lead a criminal organization unlike any other.", 0),
    ("christy", "reJju5xz8Vw", 279.5, "the man known as the Dapper Don,", 0),
    ("christy", "Kj0GLUXWhWo", 261.4, "And Christy was worth over $500 million.", 0),
    ("sons", "Kj0GLUXWhWo", 265.1, "He moved to Spain with his sons and put Daniel in charge of the drugs and Christopher Jr. in charge of the money laundering.", 0),
    ("cartel", "jte5lWiwBIk", 592.7, "And so the super cartel, what we have is Daniel Kinahan, we have Ridouan Taghi,", 0),
    ("cartel", "jte5lWiwBIk", 606.2, "Eden Gassanen, and of course, Rafael Imperiale.", 0),
    ("gacanin", "kdx5GjxG6uA", 254.2, "In 2017, Ghassanin attended the lavish Dubai wedding of fellow crime boss Daniel Kinahan,", 0),
    ("wedding", "kdx5GjxG6uA", 265.3, "Present were Italian Camorra boss Raffaele Imperiale, Dutch-Moroccan crime lord Ridouan Taghi,", 0),
    ("carbone", "peT74nQmIT4", 10.0, "Italy's Camorra Mafia drug trafficker Bruno Carbone, one of Europe's most wanted fugitives,", 0),
    ("fury", "reJju5xz8Vw", 1301.5, "he starts to become Tyson Fury's boxing promoter.", 0),
    ("fury", "reJju5xz8Vw", 1384.4, "He is to boxing what Pablo Escobar was to football in Colombia.", 0),
    ("hydra", "Kj0GLUXWhWo", 101.9, "I have come to regard them as something of a hydra.", 0),
    ("hydra", "Kj0GLUXWhWo", 106.1, "If you decapitate one of those heads, this creature grows a new one.", 0),
    ("ending", "reJju5xz8Vw", 2172.0, "I think I've already got life in prison,", 1),
]


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("-", " ")).split()


def find(vid, near, text):
    words = json.load(open(VO / f"{vid}.words.json"))
    want = norm(text)
    best = None
    for i, w in enumerate(words):
        if abs(w[0] - near) > 20:
            continue
        got, j = [], i
        while j < len(words) and len(got) < len(want):
            got += norm(words[j][2])
            j += 1
        if got[:len(want)] == want:
            d = abs(words[i][0] - near)
            if best is None or d < best[0]:
                best = (d, i, j)
    if best is None:
        raise SystemExit(f"{vid}: '{text}' not found near {near}")
    _, i, j = best
    return words[i:j]


def decode(vid, s, e):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", str(VO / f"{vid}.m4a"),
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def env(x, hop=480):
    n = len(x) // hop
    return np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def cut(vid, ws):
    s, e = ws[0][0], ws[-1][1]
    pre, post = 0.12, 0.18
    x = decode(vid, s - pre, e + post)
    ev = env(x)
    thr = max(np.percentile(ev, 15) * 2.0, 0.003)
    a = int(pre * 100)
    while a > 0 and ev[a - 1] > thr:
        a -= 1
    b = int((e - s + pre) * 100)
    while b < len(ev) - 1 and ev[b] > thr:
        b += 1
    seg = x[a * 480:(b + 1) * 480]
    f = int(0.015 * SR)
    seg[:f] *= np.linspace(0, 1, f)
    seg[-f:] *= np.linspace(1, 0, f)
    rms = np.sqrt((seg[np.abs(seg) > 0.01] ** 2).mean())
    return seg * (0.1 / rms), (s - pre) + a / 100


def main():
    n = int(TOTAL * SR)
    v = np.zeros(n, np.float32)
    t, meta = BEAT0, []
    for sec, vid, near, text, gap_beats in LINES:
        ws = find(vid, near, text)
        seg, origin = cut(vid, ws)
        first = ws[0][0] - origin
        k = int(np.ceil((t + first - BEAT0) / BEAT - 1e-6))
        at = BEAT0 + k * BEAT - first
        i0 = int(at * SR)
        v[i0:i0 + len(seg)] += seg[:max(0, n - i0)]
        end = at + len(seg) / SR
        meta.append({"section": sec, "video": vid, "text": text, "start": round(at, 3), "end": round(end, 3),
                     "onBeat": round(at + first, 3),
                     "words": [[round(at + w[0] - origin, 3), round(at + w[1] - origin, 3), w[2]] for w in ws]})
        t = end + gap_beats * BEAT * 0.5
    total = float(np.ceil((end + END_CARD) * 10) / 10)
    n = int(total * SR)
    v = v[:n]
    v = np.clip(v / max(1.0, np.abs(v).max() / 0.89), -1, 1)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(SONG), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True).stdout
    song = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)[:n].copy()
    ve = np.repeat(env(v), 480)
    ve = np.pad(ve, (0, max(0, n - len(ve))))[:n]
    on = (ve > 0.01).astype(np.float32)
    k = int(0.2 * SR)
    c = np.concatenate([[0], np.cumsum(np.pad(on, (k, k), mode="edge"))])
    sm = (c[2 * k:2 * k + n] - c[:n]) / (2 * k)
    duck = 0.6 - 0.36 * np.clip(sm * 1.6, 0, 1)
    fo = int(FADE_OUT * SR)
    song[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = song * duck[:, None] + v[:, None]
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    for name, data in (("short_vo.wav", np.repeat(v[:, None], 2, 1)), ("short_mix.wav", mix)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                        "-c:a", "pcm_s16le", str(VO / name)], input=data.astype(np.float32).tobytes())
    beats = [round(BEAT0 + i * BEAT, 3) for i in range(int((total - BEAT0) / BEAT) + 1)]
    json.dump({"duration": total, "beat": BEAT, "beats": beats, "lines": meta}, open(VO / "short_vo.json", "w"), indent=1)
    for m in meta:
        print(f'{m["start"]:6.2f}-{m["end"]:6.2f} {m["section"]:8s} {m["text"]}')


if __name__ == "__main__":
    main()
