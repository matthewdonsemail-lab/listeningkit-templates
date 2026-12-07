"""Capri eye-line styles (matt 2026-11-18): for each of the three eye-line matched frames
(projects/capri/eyeline/match_<n>_<dir>.png, her iris on Capri's iris), ten restyles of the SAME frame, one for each
of the five frames before and the five after the match in Capri cuts: the same composition, the same eye in the same
place looking the same way, the same chiaroscuro (her near-black, one white slice of light across the eye), each in
a different Y2K art style. References: 1 the matched frame (composition), 2 rotate2.png (who she is).
Nano Banana Pro through treg, about $0.03 each, 30 in all. Writes projects/capri/eyeline/styles/<n>_<k>_<style>.png.
    python make_capri_eyeline_styles.py
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess

REPO = "C:/Users/0/.buzz/REPOS/listeningkit-templates/"
EL = REPO + "projects/capri/eyeline/"
OUT = EL + "styles/"
MATCH = {4: "match_4_down-right.png", 5: "match_5_straight.png", 6: "match_6_up.png"}
GIRL = REPO + "images/rotating/rotate2.png"
# ten Y2K looks, the order they play in (frames -5 .. -1, then +1 .. +5)
STYLES = [
    ("ps2", "a PlayStation 2 era in-game 3D render: low-poly face, slightly blurry baked textures, hard specular "
            "highlights, 2002 console graphics, 480i look"),
    ("realistic", "a realistic early-2000s digital camera photo of a real young woman: 3 megapixel digicam, on-camera "
                  "flash falloff, slight JPEG blockiness, real skin and hair"),
    ("handdrawn", "a hand-drawn Y2K manga sketch: pencil and black brush pen on paper, rough construction lines, "
                  "screentone dots, scanned paper texture"),
    ("oil", "an oil painting on canvas: thick impasto brush strokes, visible canvas weave, painterly edges, the same "
            "hard chiaroscuro"),
    ("chrome", "Y2K chrome: her face and hair as polished liquid chrome and glossy plastic, bubble reflections, early "
               "2000s 3D poster render"),
    ("aero", "Frutiger Aero / early-2000s glossy UI art: aqua glass highlights, soft bloom, glossy gel shine on the "
             "hair, clean vector shapes"),
    ("minidv", "a frame from a MiniDV camcorder tape in 2003: interlacing lines, chroma bleed, crushed blacks, a tiny "
               "bit of tape dropout"),
    ("flash", "a Macromedia Flash vector cartoon from 2001: flat fills, smooth tweened vector outlines, tiny gradients, "
              "crisp edges"),
    ("dreamcast", "a Sega Dreamcast era cel-shaded 3D render: thick black outlines on 3D shapes, flat cel shading, "
                  "Jet Set Radio look"),
    ("magazine", "a Y2K magazine print: CMYK halftone rosettes, slight misregistration, glossy paper, printed ink"),
]
LOOK = ("Redraw the FIRST reference image exactly, as {style}. Keep the first image's composition pixel for pixel: the "
        "same crop, the same angle, her eye in exactly the same place and at exactly the same size, the iris and pupil "
        "exactly where they are in the first image so she looks in exactly the same direction, the same fringe and "
        "the same headband in the same places. Keep the same lighting: she is almost entirely black and one hard white "
        "slice of light runs across her eye, as in the first image. She is the girl in the SECOND reference image. "
        "16:9, no text, no watermark, no logos.")


def host(path):
    out = subprocess.run(["treg", "host", path], capture_output=True, text=True).stdout
    return re.findall(r"https://treg\.to/m/\S+", out)[-1]


def gen(job):
    n, k, (name, desc), urls = job
    dest = OUT + "%d_%02d_%s.png" % (n, k, name)
    if os.path.exists(dest):
        return dest, "exists"
    body = {"model": "gemini-3-pro-image-preview", "size": "16:9", "resolution": "2K", "image_urls": urls,
            "prompt": LOOK.format(style=desc)}
    json.dump(body, open(dest[:-4] + ".json", "w"), indent=1)
    r = subprocess.run(["treg", "call", "reapi.image-gen.gemini-3-pro-image", "--method", "POST", "--data",
                        json.dumps(body), "--await", "--timeout", "900"], capture_output=True, text=True)
    m = re.findall(r"https://file\.deepytb\.com/[^\"\s]+\.(?:png|jpg)", r.stdout + r.stderr)
    if not m:
        return dest, "FAIL " + (r.stdout + r.stderr)[:300].replace("\n", " ")
    subprocess.run(["curl.exe", "-sL", m[0], "-o", dest + ".dl"], check=True)
    import cv2
    cv2.imwrite(dest, cv2.imread(dest + ".dl"))
    os.remove(dest + ".dl")
    return dest, "ok"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    girl = host(GIRL)
    jobs = []
    for n, f in MATCH.items():
        base = host(EL + f)
        for k, st in enumerate(STYLES):
            jobs.append((n, k, st, [base, girl]))
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for dest, status in ex.map(gen, jobs):
            print(status, dest.replace(REPO, ""), flush=True)
