"""Word boxes on each news clipping (matt, 2026-12-02), so the red bust trailer can close in on a highlighted word.

    python tools/clipping_words.py

RapidOCR (ONNX, local, free) over every clippings/articles/<name>.png (not the _framed copies). Writes
clippings/articles/words.json: {name: [[text, x0, y0, x1, y1, score], ...]} in image pixels, one entry per OCR line.
"""
import json, glob, os
from rapidocr_onnxruntime import RapidOCR

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(HERE, "clippings", "articles")

ocr = RapidOCR()
out = {}
for p in sorted(glob.glob(os.path.join(ART, "*.png"))):
    n = os.path.basename(p)[:-4]
    if n.endswith("_framed"):
        continue
    res, _ = ocr(p)
    out[n] = [[t, round(min(q[0] for q in b)), round(min(q[1] for q in b)), round(max(q[0] for q in b)),
               round(max(q[1] for q in b)), round(float(s), 3)] for b, t, s in (res or [])]
    print(n, len(out[n]), flush=True)
json.dump(out, open(os.path.join(ART, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
