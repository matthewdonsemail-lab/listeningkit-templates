"""Plot per-frame luma of the source against the rebuild (flash frames + exposure ramps).

    uv run --no-project --with numpy --with matplotlib python video/netflixTrailer/plot_luma.py SOURCE.mp4 REBUILD.mp4 OUT.png
"""
import subprocess, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def luma(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=96:96,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 96, 96).astype(float).mean((1, 2))


a, b = luma(sys.argv[1]), luma(sys.argv[2])
fig, ax = plt.subplots(3, 1, figsize=(12, 8))
for k, (t0, t1, title) in enumerate([(0, 5.8, "B&W opening: flash frames + pre-flash ramps"), (9.6, 15.5, "every pocket -> ramp -> flash -> big type -> flash"), (38, 44.43, "logo: slow exposure ramp, cut, afterglow decay")]):
    f0, f1 = int(t0 * 30), int(t1 * 30)
    t = np.arange(f0, f1) / 30
    ax[k].plot(t, a[f0:f1], label="source", lw=1.4)
    ax[k].plot(t, b[f0:f1], label="rebuild", lw=1.1)
    ax[k].set_title(title, fontsize=10); ax[k].set_ylabel("mean luma")
ax[0].legend(); ax[2].set_xlabel("seconds")
fig.tight_layout(); fig.savefig(sys.argv[3], dpi=90)
