"""Red bust intro stills (matt, 2026-12-02): one generated red bust shot per person, in the look of
references/redBustIntro/reference.mp4, through treg's Gemini 3 Pro Image (2K, 9:16, about $0.15 each).

Usage: python tools/red_bust_gen.py [name ...]   (no names = every shot that isn't made yet)
Writes media/redBust/red_bust_<name>.png and media/redBust/red_bust_<name>.json (prompt + cost).
"""
import base64, io, json, os, subprocess, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "media" / "redBust"
REFS = OUT / "refs"
ENDPOINT = "google-ai.image-gen.gemini-3-pro-image"
FIELDS = "candidates(content(parts(text,inlineData)),finishReason),usageMetadata,modelVersion,responseId,promptFeedback"

LOOK = (
    "Match the look of the first image exactly: a flat, saturated pure red seamless studio background (around #E3000F), "
    "a chest-up bust of one man centred low in the frame with generous red headroom, lit hard from one side so most of "
    "his face and body fall into near-black shadow and read almost as a silhouette, only a thin edge of light on the "
    "cheekbone, brow and nose, dark tailored suit jacket and shirt, photoreal, shot on a long lens, cinematic, grainless, "
    "no text, no logos, no watermark, no border. Vertical 9:16 frame."
)
GROUP = (
    "Match the look of the first image exactly: a flat, saturated pure red seamless studio background (around #E3000F), "
    "hard side light so the figures fall into near-black shadow and read almost as silhouettes, thin rim light on their "
    "faces, dark tailored suits and coats, photoreal, cinematic, no text, no logos, no watermark, no border. Vertical 9:16 frame."
)

SHOTS = {
    "fury": ("Tyson Fury, the British heavyweight boxer: big, bald or close-cropped, full beard. " + LOOK, None),
    "christy": ("The man in the second image (Christy Kinahan, older, grey hair, clean shaven), as that same man. " + LOOK, "christy.jpg"),
    "christy_jr": ("The young man in the second image (Christopher Kinahan Jr), as that same man, same face, short dark hair. " + LOOK, "christy_jr.jpg"),
    "daniel": ("The man in the second image (Daniel Kinahan), as that same man, same face and dark beard, short dark hair, no cap. Exactly one person and one head in the frame. " + LOOK, "daniel.jpg"),
    "taghi": ("The man in the second image (Ridouan Taghi), as that same man, same face and greying beard, bare-headed, no cap. " + LOOK, "taghi.png"),
    "dutch": ("The Dutch connections: three anonymous men standing shoulder to shoulder, chest-up, faces in shadow, "
              "one slightly forward. " + GROUP, None),
    "italians": ("The Italians of the super cartel: two anonymous Italian men in sharp dark suits, chest-up, side by side, "
                 "faces in shadow. " + GROUP, None),
}


def b64(path, size=1024):
    im = Image.open(path).convert("RGB")
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def gen(name):
    prompt, ref = SHOTS[name]
    parts = [{"text": prompt}, {"inlineData": {"mimeType": "image/jpeg", "data": b64(REFS / "style_bust.png")}}]
    if ref:
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": b64(REFS / ref)}})
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"imageSize": "2K", "aspectRatio": "9:16"}}}
    req = OUT / f".req_{name}.json"
    req.write_text(json.dumps(body))
    res = subprocess.run(["treg", "call", ENDPOINT, "--method", "POST", "--query", "model=gemini-3-pro-image",
                          "--query", f"fields={FIELDS}", "--data", f"@{req}"], capture_output=True, text=True, encoding="utf-8")
    req.unlink()
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        print(f"{name}: no JSON back: {res.stdout[:400]} {res.stderr[:400]}", flush=True)
        return False
    cand = (data.get("candidates") or [{}])[0]
    img = next((p["inlineData"]["data"] for p in (cand.get("content") or {}).get("parts", []) if "inlineData" in p), None)
    meta = {"prompt": prompt, "ref": ref, "finishReason": cand.get("finishReason"), "usage": data.get("usageMetadata"),
            "promptFeedback": data.get("promptFeedback")}
    (OUT / f"red_bust_{name}.json").write_text(json.dumps(meta, indent=1))
    if not img:
        print(f"{name}: no image, finishReason={cand.get('finishReason')} {data.get('promptFeedback')}", flush=True)
        return False
    Image.open(io.BytesIO(base64.b64decode(img))).save(OUT / f"red_bust_{name}.png")
    print(f"{name}: saved red_bust_{name}.png", flush=True)
    return True


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in SHOTS if not (OUT / f"red_bust_{n}.png").exists()]
    for n in names:
        gen(n)
