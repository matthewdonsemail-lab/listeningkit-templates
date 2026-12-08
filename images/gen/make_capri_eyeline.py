"""Capri eye-line frames (projects/capri/eyeline/EYELINE_FRAMES.md): the Hermes girl, close on her face, her eyes
looking exactly the way Capri's eyes look in the cut she follows, drawn in the 2D chiaroscuro of the Edgerunners 2
teaser's yellow shots (ref/yt_jjhRSNkquOc/yellow/c_11-c_16: the figure almost all solid black, one hard white streak
of light running across the hair and the face, the highlight only on the face), on the Hermes girl's flat blue.

References per frame: 1 the Hermes girl (projects/cyberpunk/eyes3.png, her ink face, and images/scene2.png, her blue),
2 the yellow shot (the look and the turn of the head), 3 the Capri cut (where the eyes look).
Matt asked for three to see first: 4 down-right, 5 straight, 6 up. Nano Banana Pro through treg, about $0.03 each.
Writes projects/capri/eyeline/gen_<n>_<direction>.png; skips any that exist.
    python make_capri_eyeline.py [n ...]
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

REPO = "C:/Users/0/.buzz/REPOS/listeningkit-templates/"
EL = REPO + "projects/capri/eyeline/"
GIRL = [REPO + "images/rotating/rotate%d.png" % i for i in (1, 2, 3)]  # matt: this is the girl (the 2D one on the blue)
VERSION = "v2"
# (matt) each shot as he describes it; all of them in the yellow shots' chiaroscuro: her almost all solid black against
# the blue, one white slice (the strike) across the eye so only that part of her face is lit
FRAMES = {
    4: ("down-right", "An extreme close-up on ONE of her eyes, the camera angled. She is squinting, the lids narrowed, "
                      "looking DOWN and to the RIGHT of frame at someone: the iris in the lower right corner of the eye, "
                      "exactly where the iris sits in the green and black eye of the FIFTH reference image"),
    5: ("straight", "A close-up of her face at an angle, only ONE eye in frame, looking STRAIGHT into the lens (the "
                    "iris in the centre of the eye, as in the FIFTH reference image). The white slice of light runs "
                    "only over that eye, so all we see lit is the eye, a part of her nose and the top left of her head; "
                    "the rest of her face is solid black"),
    7: ("closed", "An extreme close-up on ONE of her eyes, the camera angled, the eye CLOSED: the upper lid down, the "
                  "lashes lying along one curved lid line that bows downward like the black lid line in the FIFTH "
                  "reference image"),
    8: ("down-left", "An extreme close-up on ONE of her eyes, the camera angled, the eye just opened, looking hard to "
                     "the LEFT of frame and a little down: the iris pushed into the left corner of the eye, exactly "
                     "where the blue iris sits in the green and black eye of the FIFTH reference image"),
    6: ("up", "A close-up: she is bending over, leaning down towards the camera, looking UP from under her fringe, the "
              "black fringe of her hair hanging in front of her eye and partly covering it, the eye looking up through "
              "the gaps in the fringe (the iris pushed up under the upper lid, as in the FIFTH reference image)"),
}
LOOK = ("Draw her exactly as the girl in the FIRST, SECOND and THIRD reference images (the same girl: wavy black hair "
        "with blunt bangs, the white headband with the round clip, large anime eyes, the same ink line work and "
        "halftone texture) with the same bright blue sky, white clouds and blue hills behind her, but lit in the 2D "
        "chiaroscuro of the FOURTH reference image (the yellow anime shot): she is almost entirely solid flat black "
        "against the bright blue, and one hard-edged white slice of light strikes through across her eye, like the "
        "white streak across the boy's hair and face in that image, so only that strip of her face shows, in white "
        "with black line work. Bold flat 2D shapes, sharp edges. 16:9, no text, no watermark, no logos.")


def prompt(n):
    return FRAMES[n][1] + ". " + LOOK


def refs(n):
    d = FRAMES[n][0]
    return GIRL + [EL + "ref_%d_%s_yellow.png" % (n, d), EL + "ref_%d_%s_capri.png" % (n, d)]


def host(path):
    out = subprocess.run(["treg", "host", path], capture_output=True, text=True).stdout
    return re.findall(r"https://treg\.to/m/\S+", out)[-1]


def gen(n):
    d = FRAMES[n][0]
    dest = EL + "gen_%d_%s_%s.png" % (n, d, VERSION)
    if os.path.exists(dest):
        return dest, "exists"
    body = {"model": "gemini-3-pro-image-preview", "size": "16:9", "resolution": "2K",
            "image_urls": [host(p) for p in refs(n)], "prompt": prompt(n)}
    json.dump(body, open(EL + "gen_%d_%s_%s.json" % (n, d, VERSION), "w"), indent=1)
    r = subprocess.run(["treg", "call", "reapi.image-gen.gemini-3-pro-image", "--method", "POST", "--data",
                        json.dumps(body), "--await", "--timeout", "900"], capture_output=True, text=True)
    m = re.findall(r"https://file\.deepytb\.com/[^\"\s]+\.(?:png|jpg)", r.stdout + r.stderr)
    if not m:
        return dest, "FAIL " + (r.stdout + r.stderr)[:400].replace("\n", " ")
    subprocess.run(["curl.exe", "-sL", m[0], "-o", dest + ".dl"], check=True)
    import cv2
    cv2.imwrite(dest, cv2.imread(dest + ".dl"))
    os.remove(dest + ".dl")
    return dest, "ok"


if __name__ == "__main__":
    todo = [int(a) for a in sys.argv[1:]] or [4, 5, 6]
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        for dest, status in ex.map(gen, todo):
            print(status, dest.replace(REPO, ""), flush=True)
