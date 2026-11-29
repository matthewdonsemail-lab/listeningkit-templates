"""Side-by-side frame sheet: source frame | rebuild frame at the same times, so the style can be judged by eye.

    uv run --no-project --with pillow python video/netflixTrailer/sheet.py PROJECT.ecproj SOURCE.mp4 OUT.jpg 0.4 7.7 10.5 ...

Each row is one time: left the reference, right `effectcraft-cli render-frame` of the project (360 px each).
"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw

CLI = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
proj, src, out = sys.argv[1:4]
times = [float(t) for t in sys.argv[4:]]
tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
T = 360
cols = 2 if len(times) <= 6 else 4  # pairs per row: 1 or 2
per_row = cols // 2
rows = (len(times) + per_row - 1) // per_row
sheet = Image.new("RGB", (T * cols, T * rows), "black")
for i, t in enumerate(times):
    a, b = f"{tmp}/s{i}.png", f"{tmp}/r{i}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf", f"scale={T}:{T}", a], check=True)
    subprocess.run([CLI, "render-frame", "--project", proj, "--comp", "1", "--time", f"{t:.4f}", "--max-side", str(T), "--out", b],
                   capture_output=True, check=True)
    r, c = divmod(i, per_row)
    for k, p in enumerate((a, b)):
        im = Image.open(p).convert("RGB").resize((T, T))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 92, 18], fill="black")
        d.text((3, 3), f"{'SRC' if k == 0 else 'EC '} {t:.2f}", fill="yellow")
        sheet.paste(im, ((c * 2 + k) * T, r * T))
sheet.save(out, quality=88)
print(out)
