"""Track where the on-screen type is, frame by frame, in a reference edit.

Text in this style is near-white/cream, low-saturation and thin. For every frame we threshold
bright low-chroma pixels, keep rows/cols where they cluster, and report the text block bbox
(x0,x1,y0,y1), its pixel count, and the mean luminance of the text pixels (to see bloom decay).
Writes analysis/text_track.json. Unreliable on bright footage (sky, flash frames): those frames
are flagged with bg_luma.

uv run --no-project --with numpy python video/netflixTrailer/text_track.py projects/netflix-trailer/source.mp4
"""
import json, os, subprocess, sys
import numpy as np

src = sys.argv[1]
W = H = 540
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
out = []
for i, f in enumerate(fr):
    f = f.astype(np.int16)
    y = f.mean(2)
    chroma = f.max(2) - f.min(2)
    m = (y > 175) & (chroma < 45)
    bg = float(np.median(y))
    rows = m.sum(1); cols = m.sum(0)
    rr = np.where(rows > 2)[0]; cc = np.where(cols > 1)[0]
    if bg > 120 or len(rr) == 0 or len(cc) == 0 or m.sum() < 30:
        out.append(dict(f=i, t=round(i / 30, 3), n=int(m.sum()), bg=round(bg, 1)))
        continue
    out.append(dict(f=i, t=round(i / 30, 3), n=int(m.sum()), bg=round(bg, 1), x0=int(cc[0]) * 2, x1=int(cc[-1]) * 2,
                    y0=int(rr[0]) * 2, y1=int(rr[-1]) * 2, ty=round(float(y[m].mean()), 1)))
json.dump(out, open(os.path.join(os.path.dirname(src), "analysis", "text_track.json"), "w"))
