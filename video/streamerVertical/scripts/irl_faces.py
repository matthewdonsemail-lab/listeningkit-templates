"""IRL clips: track every person's head, measure who is talking, and plan the framing.

    uv run --no-project --python 3.11 --with ultralytics --with lap --with opencv-python --with numpy \
        --with transformers --with mediapipe==0.10.14 python irl_faces.py CLIP.mp4 assembly_CLIP.json [--start S --end S] [--out CLIP.faces.json]

Step 1, heads (YOLO11-pose + ByteTrack, every 2nd frame of 60 fps = 30 Hz): for each tracked person, the
head is the box around the face keypoints (nose, eyes, ears), padded to a square 2.2x the eye
spacing / ear spacing. Eyes = midpoint of the two eye keypoints.

Step 2, who is talking (OpenCV, no extra model): for each person at each frame, cut the head square
out of this frame and the previous one, both resized to 96x96, so walking and camera moves
cancel. Mouth energy = mean |difference| in the mouth band (x 25-75 %, y 62-92 % of the head)
minus the same in the eye band (y 25-45 %), which removes blur and lighting flicker. Talking moves
the mouth band far more than the eyes.

Step 3, speakers to people: AssemblyAI gives speaker labels (A, B, ...). For each utterance, each
visible person's mean mouth energy is z-scored against that person's own energy over the clip.
Votes are summed per (speaker, track), and each speaker takes the track with the most evidence
(greedy, one track per speaker). If that track isn't visible during an utterance, the utterance
falls back to the person with the highest energy z-score in it.

Step 4, the plan: one target per comp frame. Who to frame = the person speaking now (held until
the next utterance starts, so silences stay on the last speaker). Their eye point is smoothed
(centred moving average 0.4 s) and held where tracking drops. A speaker change marks a whip.
Writes CLIP.faces.json: tracks, per-utterance assignment, the speaker map, and frames
[{t, track, ex, ey}].
"""
import json, os, sys
import cv2
import numpy as np
from ultralytics import YOLO

clip, asm = sys.argv[1], sys.argv[2]
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
START, END = float(arg("--start", 0)), float(arg("--end", 1e9))
OUT = arg("--out", os.path.splitext(clip)[0] + ".faces.json")
MODELS = os.path.join(os.environ.get("LOCALAPPDATA", "."), "listeningkit", "models")
os.makedirs(MODELS, exist_ok=True)
model = YOLO(os.path.join(MODELS, "yolo11s-pose.pt"))

CACHE = os.path.splitext(OUT)[0] + ".tracks.json"  # tracking is the slow part (~3 min / 40 s): cached
cap = cv2.VideoCapture(clip)
fps = cap.get(cv2.CAP_PROP_FPS)
step = max(1, round(fps / 30))
W, H = int(cap.get(3)), int(cap.get(4))
prev_gray, prev_heads = None, {}
tracks = {}  # id -> list of {t, head:[x,y,s], eyes:[x,y], mouth, eyesE}
fi = -1
if os.path.exists(CACHE):
    c = json.load(open(CACHE))
    tracks, fi = {int(k): v for k, v in c["tracks"].items()}, c["fi"]
while not os.path.exists(CACHE):
    ok, frame = cap.read()
    if not ok:
        break
    fi += 1
    t = fi / fps
    if t < START or fi % step:
        continue
    if t > END:
        break
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    res = model.track(frame, persist=True, classes=[0], conf=0.35, verbose=False, tracker="bytetrack.yaml")[0]
    heads = {}
    if res.boxes.id is not None and res.keypoints is not None:
        kp = res.keypoints.data.cpu().numpy()  # n x 17 x 3
        for tid, k in zip(res.boxes.id.int().tolist(), kp):
            pts = [k[i] for i in range(5) if k[i][2] > 0.5]  # nose, eyes, ears
            if len(pts) < 3 or k[1][2] < 0.5 or k[2][2] < 0.5:
                continue  # need both eyes: a face turned away can't be read
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            ex, ey = (k[1][0] + k[2][0]) / 2, (k[1][1] + k[2][1]) / 2
            span = max(max(xs) - min(xs), abs(k[1][0] - k[2][0]) * 2.0, 20)
            s = span * 2.2
            cx, cy = (min(xs) + max(xs)) / 2, ey + s * 0.12
            heads[tid] = (cx - s / 2, cy - s / 2, s, ex, ey)
    for tid, (x, y, s, ex, ey) in heads.items():
        rec = {"t": round(t, 4), "head": [int(round(x)), int(round(y)), int(round(s))], "eyes": [round(float(ex), 1), round(float(ey), 1)]}
        if prev_gray is not None and tid in prev_heads:
            def crop(g, b):
                bx, by, bs = b[:3]
                M = np.float32([[96 / bs, 0, -bx * 96 / bs], [0, 96 / bs, -by * 96 / bs]])
                return cv2.warpAffine(g, M, (96, 96), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            a, b = crop(gray, (x, y, s)), crop(prev_gray, prev_heads[tid])
            d = np.abs(a - b)
            rec["mouth"] = float(d[60:88, 24:72].mean() - d[24:43, 24:72].mean())
        tracks.setdefault(tid, []).append(rec)
    prev_gray, prev_heads = gray, heads
cap.release()
if not os.path.exists(CACHE):
    json.dump({"fi": fi, "tracks": {str(k): v for k, v in tracks.items()}}, open(CACHE, "w"))

# --- lip gap (MediaPipe FaceMesh, Python 3.11): for every head sample, the inner-lip gap (landmarks 13-14)
# over the face height (10-152). Talking makes it flicker, so "speaking" = its spread over a rolling 0.5 s.
# Much stronger than the pixel-difference energy above, which only breaks ties now. Cached with the tracks.
if not all("lip" in r for rs in tracks.values() for r in rs):
    import mediapipe as mp
    fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1)
    want = {}
    for tid, rs in tracks.items():
        for r in rs:
            want.setdefault(round(r["t"] * fps), []).append(r)
    cap = cv2.VideoCapture(clip)
    n = -1
    while want:
        ok, f = cap.read()
        if not ok:
            break
        n += 1
        for r in want.pop(n, []):
            x, y, s = r["head"]
            p = int(s * 0.15)
            c = f[max(0, y - p):y + s + p, max(0, x - p):x + s + p]
            r["lip"] = None
            if c.size:
                m = fm.process(cv2.cvtColor(c, cv2.COLOR_BGR2RGB))
                if m.multi_face_landmarks:
                    L = m.multi_face_landmarks[0].landmark
                    fh = abs(L[152].y - L[10].y) + 1e-6
                    r["lip"] = round(abs(L[14].y - L[13].y) / fh, 4)
    cap.release()
    json.dump({"fi": fi, "tracks": {str(k): v for k, v in tracks.items()}}, open(CACHE, "w"))
for rs in tracks.values():  # rolling 0.5 s spread of the lip gap = how much the mouth is moving
    for i, r in enumerate(rs):
        w = [q["lip"] for q in rs[max(0, i - 7): i + 8] if q.get("lip") is not None and abs(q["t"] - r["t"]) <= 0.26]
        r["talk"] = float(np.std(w)) if len(w) >= 5 else None

# --- identities: ByteTrack splits one person into many tracks whenever the camera turns away. Join them:
# CLIP image embeddings of up to 8 head crops per track, averaged. Two groups merge when their mean
# embeddings are cosine >= MERGE apart and they are never on screen at the same time (one person can't
# be two tracks at once). Greedy, most similar pair first.
MERGE = float(arg("--merge", 0.9))
import torch
from transformers import CLIPModel, CLIPProcessor
clipm = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").eval()
clipp = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
cap = cv2.VideoCapture(clip)
emb, alive = {}, {}
for tid, rs in tracks.items():
    if len(rs) < 5:
        continue
    crops = []
    for r in [rs[int(i)] for i in np.linspace(0, len(rs) - 1, min(8, len(rs)))]:
        cap.set(cv2.CAP_PROP_POS_MSEC, r["t"] * 1000)
        ok, f = cap.read()
        x, y, s = r["head"]
        c = f[max(0, y):y + s, max(0, x):x + s] if ok else None
        if c is not None and c.size:
            crops.append(cv2.cvtColor(c, cv2.COLOR_BGR2RGB))
    if crops:
        with torch.no_grad():
            e = clipm.get_image_features(**clipp(images=crops, return_tensors="pt"))
        if not torch.is_tensor(e):  # newer transformers return an output object
            e = e.pooler_output if getattr(e, "pooler_output", None) is not None else e[0]
        e = torch.nn.functional.normalize(e, dim=-1).mean(0)
        emb[tid] = torch.nn.functional.normalize(e, dim=0).numpy()
        alive[tid] = {round(r["t"] * 30) for r in rs}
cap.release()
groups = {tid: [tid] for tid in emb}
def gemb(g):
    v = np.mean([emb[t] * len(tracks[t]) for t in g], axis=0)
    return v / np.linalg.norm(v)
while True:
    best = None
    keys = list(groups)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if any(alive[x] & alive[y] for x in groups[a] for y in groups[b]):
                continue
            sim = float(gemb(groups[a]) @ gemb(groups[b]))
            if sim >= MERGE and (best is None or sim > best[0]):
                best = (sim, a, b)
    if not best:
        break
    _, a, b = best
    groups[a] += groups.pop(b)
person = {t: min(g, key=lambda x: -len(tracks[x])) for g in groups.values() for t in g}  # id = the group's longest track
for tid in tracks:
    person.setdefault(tid, tid)
people = {}
for t, pid in person.items():
    people.setdefault(pid, []).append(t)
print("people (tracks joined):", {k: sorted(v) for k, v in people.items() if len(v) > 1 or len(tracks[k]) >= 30})
# re-key tracks by person: one list per person, time-sorted
ptracks = {}
for t, rs in tracks.items():
    ptracks.setdefault(person[t], []).extend(rs)
for v in ptracks.values():
    v.sort(key=lambda r: r["t"])
tracks = ptracks

# --- speakers -> tracks
utt = [u for u in json.load(open(asm, encoding="utf-8"))["utterances"] if u["end"] / 1000 > START and u["start"] / 1000 < END]
stats = {}
for tid, rs in tracks.items():
    m = np.array([r["talk"] for r in rs if r.get("talk") is not None])
    if len(m) > 10:
        stats[tid] = (float(np.median(m)), float(np.std(m) + 1e-6))
votes, per_utt = {}, []
for u in utt:
    a, b = u["start"] / 1000, u["end"] / 1000
    zs = {}
    for tid, rs in tracks.items():
        if tid not in stats:
            continue
        m = [r["talk"] for r in rs if r.get("talk") is not None and a <= r["t"] <= b]
        if len(m) >= max(3, 0.3 * (b - a) * 30):  # visible for at least 30 % of the line
            zs[tid] = (np.mean(m) - stats[tid][0]) / stats[tid][1]
    per_utt.append({"speaker": u["speaker"], "start": a, "end": b, "text": u["text"], "z": {str(k): round(float(v), 2) for k, v in zs.items()}})
    for tid, z in zs.items():
        votes[(u["speaker"], tid)] = votes.get((u["speaker"], tid), 0) + z * (b - a)
smap, used = {}, set()
for (spk, tid), v in sorted(votes.items(), key=lambda kv: -kv[1]):
    if spk not in smap and tid not in used and v >= 1.0:
        smap[spk] = tid; used.add(tid)
# A speaker with no on-screen evidence (e.g. the cameraman) is off camera: hold the shot. If the mapped
# person isn't in shot, hold too, unless someone's mouth is clearly moving (z >= 1).
prev = None
for p in per_utt:
    best = max(p["z"], key=p["z"].get) if p["z"] else None
    want = smap.get(p["speaker"])
    if want is not None and str(want) in p["z"]:
        p["track"], p["how"] = want, "speaker map"
    elif best is not None and p["z"][best] >= 1.0:
        p["track"], p["how"] = int(best), "mouth clearly moving"
    else:
        p["track"], p["how"] = prev, "hold (speaker off camera)" if want is None else "hold (speaker out of shot)"
    prev = p["track"] if p["track"] is not None else prev

# --- per comp frame target
t0 = max(START, utt[0]["start"] / 1000 - 0.5) if utt else START
t1 = min(END, fi / fps)
def eyes_at(tid, t):
    rs = tracks.get(tid, [])
    near = [r for r in rs if abs(r["t"] - t) <= 0.2]
    if near:
        return np.mean([r["eyes"] for r in near], axis=0)
    return None
# If the speaker has been out of shot for 0.3 s, frame the most prominent visible face (biggest head); if
# nobody is in shot, the centre of the camera's view (the operator points it at the action). Each of those is
# its own target, so changing to it is a whip too.
def visible(t):
    out = []
    for tid, rs in tracks.items():
        near = [r for r in rs if abs(r["t"] - t) <= 0.1]
        if near:
            out.append((max(r["head"][2] for r in near), tid))
    return sorted(out, reverse=True)
frames, last_seen = [], {}
cur = per_utt[0]["track"] if per_utt else None
for i in range(int((t1 - t0) * 30)):
    t = t0 + i / 30
    for p in per_utt:
        if p["start"] <= t and p["track"] is not None:
            cur = p["track"]
    e = eyes_at(cur, t)
    who = cur
    if e is not None:
        last_seen[cur] = (t, e)
    elif cur in last_seen and t - last_seen[cur][0] <= 0.3:
        e = last_seen[cur][1]
    else:
        vis = visible(t)
        who = vis[0][1] if vis else -1
        e = eyes_at(who, t) if vis else None
        if e is None:
            e, who = np.array([W / 2, H * 0.3]), -1
    frames.append({"t": round(t, 4), "track": int(who) if who is not None else -1, "speaker_track": cur, "ex": float(e[0]), "ey": float(e[1])})
# short flickers between targets (< 0.7 s) are absorbed into the surrounding target, so there are no double whips
i = 0
while i < len(frames):
    j = i
    while j < len(frames) and frames[j]["track"] == frames[i]["track"]:
        j += 1
    if 0 < i and j < len(frames) and j - i < 21:
        for k in range(i, j):
            frames[k]["track"] = frames[i - 1]["track"]
            e = eyes_at(frames[k]["track"], frames[k]["t"])
            frames[k]["ex"], frames[k]["ey"] = (float(e[0]), float(e[1])) if e is not None else (frames[i - 1]["ex"], frames[i - 1]["ey"])
    i = j
# smooth within each run of one target (0.4 s centred average); whips happen between runs
k = 6
for i, f in enumerate(frames):
    run = [g for g in frames[max(0, i - k): i + k + 1] if g["track"] == f["track"]]
    f["sx"], f["sy"] = round(float(np.mean([g["ex"] for g in run])), 1), round(float(np.mean([g["ey"] for g in run])), 1)
smap = {k: int(v) for k, v in smap.items()}
for p in per_utt:
    p["track"] = None if p["track"] is None else int(p["track"])
for f in frames:
    f["track"] = None if f["track"] is None else int(f["track"])
json.dump({"video": clip, "size": [W, H], "fps": fps, "start": t0, "speakers": {k: v for k, v in smap.items()},
           "tracks": {str(k): v for k, v in tracks.items()}, "utterances": per_utt, "frames": frames}, open(OUT, "w"))
print("speaker -> track:", smap)
for p in per_utt:
    print(f'{p["speaker"]} {p["start"]:6.2f}-{p["end"]:6.2f} track {p["track"]} ({p["how"]}) z={p["z"]}  {p["text"][:50]}')
