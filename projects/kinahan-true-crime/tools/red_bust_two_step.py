"""Red bust, two steps per person (matt, 2026-12-02): every scene made the same way, so each face can be checked.

  before: the person's real photo, re-shot in the reference video's exact framing (references/redBustIntro, the
          head-and-shoulders bust at 1.25 s: centred, head top about 11% down, chin about two-thirds down, shoulders
          cut by the bottom edge) in plain even light on grey, so his face is clearly made out.
  after:  that same before shot, relit with the reference's red chiaroscuro, nothing else changed, so the face is
          still made out.

    python tools/red_bust_two_step.py before [name ...]
    python tools/red_bust_two_step.py after [name ...]
    python tools/red_bust_two_step.py sheet
    python tools/red_bust_two_step.py turn [name ...]

  turn:   (matt, 2026-12-03) the before shot re-shot with the man turned about 35 degrees to each side, three-quarter
          view, same light, grey, clothes and centred framing, so the depth-map shots have other angles to cut
          between. Writes v2/<name>_l_before.png and v2/<name>_r_before.png, which then go through red_bust_geometry,
          red_bust_depth and the cutout like any other before shot.

Treg's Gemini 3 Pro Image, 2K, 16:9 (the reference's frame), about $0.15 a shot. Writes media/redBust/v2/<name>_before.png,
<name>_after.png (+ .json with the prompt and usage) and media/redBust/v2/check.png (photo | before | after per row).
"""
import base64, io, json, subprocess, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
REFS = HERE / "media" / "redBust" / "refs"
OUT = HERE / "media" / "redBust" / "v2"
FRAME = REFS / "style_bust.png"
ENDPOINT = "google-ai.image-gen.gemini-3-pro-image"
FIELDS = "candidates(content(parts(text,inlineData)),finishReason),usageMetadata,modelVersion,responseId,promptFeedback"

PEOPLE = {
    "fury": ("fury_photo.jpg", "Tyson Fury"),
    "christy": ("christy.jpg", "Christy Kinahan"),
    "christy_jr": ("christy_jr.jpg", "Christopher Kinahan Jr"),
    "daniel": ("daniel.jpg", "Daniel Kinahan"),
    "taghi": ("taghi.png", "Ridouan Taghi"),
    "gacanin": ("gacanin.jpg", "Edin Gacanin"),
    "imperiale": ("imperiale.jpg", "Raffaele Imperiale"),
    "carbone": ("carbone.png", "Bruno Carbone"),
}

BEFORE = (
    "Image 1 is the framing to copy. Image 2 is a real photo of {who}. Re-photograph the exact man in image 2 in the "
    "exact composition of image 1: centred head-and-shoulders, the same camera distance and lens, the top of his head "
    "about 11% down from the top edge, his chin about two-thirds of the way down, his shoulders cut off by the bottom "
    "edge, looking straight into the lens. Keep his face exactly as in image 2: same features, age, hairline, hair and "
    "facial hair, so he is clearly recognisable. No hat or cap: show his own hair. Plain dark shirt. Soft, even, "
    "neutral studio light so his whole face is clearly visible, plain mid-grey seamless background. Photoreal, sharp, "
    "16:9 frame. No text, no logos, no watermark."
)
AFTER = (
    "Image 1 is a photo of {who}. Image 2 is the lighting to copy. Relight image 1 only: keep the man, his face, "
    "expression, pose, hair, clothes and the framing exactly as they are, pixel for pixel in composition. Change the "
    "background to the flat, saturated pure red of image 2 (around #E3000F) and light him like image 2: hard low-key "
    "chiaroscuro, one narrow key light so most of his face falls into deep shadow, with only a thin edge of light on "
    "the brow, cheekbone and nose. His eyes, nose, mouth and jaw must still be made out in the shadow, so he stays "
    "recognisable. His clothes keep their own colour, darkened. Photoreal, 16:9 frame. No text, no logos, no watermark."
)

TURN = (
    "Image 1 is a studio photo of {who}. Image 2 is a real photo of the same man, for his likeness. Re-photograph the "
    "exact man of image 1 with his head and shoulders turned about 35 degrees to his {side}, a three-quarter view, so the "
    "camera sees more of the {seen} side of his face, his eyes following his face, not the lens. Keep everything else "
    "exactly as image 1: the same face, features, age, hair and facial hair so he is clearly recognisable, the same "
    "plain dark shirt, the same soft even neutral studio light and plain mid-grey seamless background, the same camera "
    "distance and lens, and the same centred framing: his head in the middle of the frame, the top of his head about "
    "11% down from the top edge, his chin about two-thirds of the way down, his shoulders cut off by the bottom edge. "
    "Photoreal, sharp, 16:9 frame. No text, no logos, no watermark."
)
SIDES = {"l": ("left", "right"), "r": ("right", "left")}


def b64(path, size=1280):
    im = Image.open(path).convert("RGB")
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    return {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}


def call(name, step, prompt, images):
    body = {"contents": [{"parts": [{"text": prompt}] + [b64(p) for p in images]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"imageSize": "2K", "aspectRatio": "16:9"}}}
    req = OUT / f".req_{name}_{step}.json"
    req.write_text(json.dumps(body))
    res = subprocess.run(["treg", "call", ENDPOINT, "--method", "POST", "--query", "model=gemini-3-pro-image",
                          "--query", f"fields={FIELDS}", "--data", f"@{req}"], capture_output=True, text=True, encoding="utf-8")
    req.unlink()
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        print(f"{name} {step}: no JSON back: {res.stdout[:300]} {res.stderr[:300]}", flush=True)
        return
    cand = (data.get("candidates") or [{}])[0]
    img = next((p["inlineData"]["data"] for p in (cand.get("content") or {}).get("parts", []) if "inlineData" in p), None)
    (OUT / f"{name}_{step}.json").write_text(json.dumps({"prompt": prompt, "images": [str(p) for p in images],
                                                          "finishReason": cand.get("finishReason"),
                                                          "usage": data.get("usageMetadata")}, indent=1))
    if not img:
        print(f"{name} {step}: no image, finishReason={cand.get('finishReason')} {data.get('promptFeedback')}", flush=True)
        return
    Image.open(io.BytesIO(base64.b64decode(img))).save(OUT / f"{name}_{step}.png")
    print(f"{name} {step}: saved v2/{name}_{step}.png", flush=True)


def sheet():
    rows = []
    for name, (photo, _) in PEOPLE.items():
        cells = [REFS / photo, OUT / f"{name}_before.png", OUT / f"{name}_after.png"]
        ims = []
        for c in cells:
            im = Image.open(c).convert("RGB") if c.exists() else Image.new("RGB", (16, 9), (40, 40, 40))
            im.thumbnail((10000, 360))
            ims.append(im)
        row = Image.new("RGB", (sum(i.width for i in ims) + 20 * (len(ims) - 1), 360), (0, 0, 0))
        x = 0
        for i in ims:
            row.paste(i, (x, 0))
            x += i.width + 20
        rows.append(row)
    w = max(r.width for r in rows)
    out = Image.new("RGB", (w, 380 * len(rows) - 20), (0, 0, 0))
    for k, r in enumerate(rows):
        out.paste(r, (0, 380 * k))
    out.save(OUT / "check.png")
    print("saved v2/check.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    step, names = sys.argv[1], sys.argv[2:] or list(PEOPLE)
    if step == "sheet":
        sheet()
    for n in names if step != "sheet" else []:
        photo, who = PEOPLE[n]
        if step == "before":
            call(n, "before", BEFORE.format(who=who), [FRAME, REFS / photo])
        elif step == "turn":
            for k, (side, seen) in SIDES.items():
                if not (OUT / f"{n}_{k}_before.png").exists():
                    call(f"{n}_{k}", "before", TURN.format(who=who, side=side, seen=seen), [OUT / f"{n}_before.png", REFS / photo])
        elif step == "after":
            call(n, "after", AFTER.format(who=who), [OUT / f"{n}_before.png", FRAME])
