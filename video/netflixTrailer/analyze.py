"""Measure a reference edit: per-frame luma, frame-difference cuts, white/black flash frames,
audio onsets/beats. Writes analysis/measure.json next to the source.

uv run --no-project --with numpy --with librosa python video/netflixTrailer/analyze.py projects/netflix-trailer/source.mp4
"""
import json, subprocess, sys, os
import numpy as np

src = sys.argv[1]
out_dir = os.path.join(os.path.dirname(src), "analysis")
os.makedirs(out_dir, exist_ok=True)
W = H = 96
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H}", "-f", "rawvideo",
                      "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
n = len(fr)
fps = 30.0
gray = fr.mean(axis=3)
luma = gray.mean(axis=(1, 2))
sat = (fr.max(axis=3) - fr.min(axis=3)).mean(axis=(1, 2))
# center band luma (text band) and edge luma (vignette)
diff = np.r_[0, np.abs(np.diff(gray, axis=0)).mean(axis=(1, 2))]
# histogram correlation distance for robust cuts
hists = np.stack([np.histogram(g, bins=32, range=(0, 256))[0] for g in gray]).astype(np.float32)
hists /= hists.sum(1, keepdims=True)
hd = np.r_[0, 0.5 * np.abs(np.diff(hists, axis=0)).sum(1)]
dup = [i for i in range(1, n) if diff[i] < 0.6]
cuts = [i for i in range(1, n) if (diff[i] > 18 and hd[i] > 0.25) or hd[i] > 0.45]
flash = [i for i in range(n) if luma[i] > 170 and (luma[i] - np.median(luma[max(0, i-4):i+5])) > 60]
# vignette: edge vs centre luma on the brightest frames
cen = gray[:, 32:64, 32:64].mean(axis=(1, 2)); edge = np.r_[gray[:, :, :8].mean(axis=(1, 2))]
res = {"fps": fps, "frames": n, "luma": [round(float(x), 2) for x in luma],
       "sat": [round(float(x), 2) for x in sat], "diff": [round(float(x), 2) for x in diff],
       "histdist": [round(float(x), 3) for x in hd], "cuts_frames": cuts,
       "cuts_s": [round(i / fps, 3) for i in cuts], "flash_frames": flash,
       "flash_s": [round(i / fps, 3) for i in flash], "duplicate_frames": len(dup),
       "centre_luma": [round(float(x), 1) for x in cen], "edge_luma": [round(float(x), 1) for x in edge]}
try:
    import librosa
    y, sr = librosa.load(os.path.join(out_dir, "audio.wav"), sr=22050)
    on = librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=False, delta=0.25)
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beats = librosa.beat.beat_track(onset_envelope=env, sr=sr, units="time")
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=735)[0]  # 735 = 1/30 s @22050
    res.update({"onsets_s": [round(float(t), 3) for t in on], "tempo": float(np.atleast_1d(tempo)[0]),
                "beats_s": [round(float(t), 3) for t in beats],
                "rms_db_per_frame": [round(float(20*np.log10(max(r, 1e-6))), 1) for r in rms]})
except Exception as e:
    res["audio_error"] = str(e)
json.dump(res, open(os.path.join(out_dir, "measure.json"), "w"))
print("frames", n, "dups", len(dup), "cuts", len(cuts), "flashes", len(flash))
print("cuts_s", res["cuts_s"])
print("flash_s", res["flash_s"])
print("tempo", res.get("tempo"), "onsets", res.get("onsets_s"))
