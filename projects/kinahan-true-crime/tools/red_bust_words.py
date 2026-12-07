"""Animated words for "red bust 60", copied from references/textStyle/trenych.mp4 (matt, 2026-12-03), frame by frame:

  every word   pops in whole as it is said (never letter by letter): 3 frames from 118% and blurred to 100% and
               sharp, a frame of slice displacement on it, sitting in a row to the left of the face with wide gaps.
  hero words   (each name the first time it is said, "kinahans", "hydra", "escobar") slam in first: the word huge
               across the frame, bulged as over a sphere, with a colour fringe, held about half a second, then a
               2-frame white flash, then the small word drops into the row.
  all of it    off-white Arial Black, glow, colour fringe and the OLED pixel grid through the letters
               (the "captions grid" luma matte in "red bust 60").

    python tools/red_bust_words.py

Builds "rb60 words" (one text layer per word) and points the "captions" layer of "red bust 60" at it in place of
"rb60 captions". Word times from media/redBust/vo2/short_vo.json. Runs through the open app (--bridge 9877).
"""
import json, os, re, subprocess, sys, tempfile
from PIL import ImageFont

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
INFO = json.load(open(f"{HERE}/media/redBust/vo2/short_vo.json"))
MAIN, COMP = "red bust 60", "rb60 words"
W, H, FPS = 1920, 1080, 30
F = 1 / FPS
X0, Y, SIZE, BIG = 150, 560, 46, 300
INK = [0.93, 0.93, 0.95]
MAX_WORDS = 4
FIX = {"gassanen": "gacanin", "ghassanin": "gacanin", "rafael": "raffaele", "fury's": "fury"}
HEROES = {"kinahans", "christy", "daniel", "christopher", "taghi", "gacanin", "imperiale", "carbone", "fury",
          "escobar", "hydra"}
HOLD = 0.45
BULGE = (1100, 560, 1.3)
FONT = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", SIZE)
GAP = FONT.getlength("  ")


def cli(*args):
    return subprocess.run([E, *args, "--bridge", BRIDGE, "--json"], capture_output=True, text=True, encoding="utf-8")


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_rb60words_{tag}.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-700:]} {r.stderr[-500:]}")


def clean(w):
    w = re.sub(r"[.,!?;:]+$", "", w.lower())
    return FIX.get(w, w)


def chunks():
    out = []
    for line in INFO["lines"]:
        cur = []
        for s, e, w in line["words"]:
            cur.append([s, e, clean(w)])
            if len(cur) >= MAX_WORDS or re.search(r"[,.]$", w):
                out.append(cur)
                cur = []
        if cur:
            out.append(cur)
    return out


def text(name, word, pos, size, a0, a1):
    return [{"id": "layer.newText", "params": {"text": word, "name": name, "position": pos, "font": "Arial",
                                               "style": "Black", "size": size, "fill": INK, "justify": "center"}},
            {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
            {"id": "layer.timing", "params": {"layers": [name], "out": round(a1, 4)}}]


def fx(name, effect, path, expr, idx):
    return [{"id": "effect.apply", "params": {"effect": effect, "layers": [name]}},
            {"id": "prop.setExpression", "params": {"layer": name, "path": f"effects/#{idx}/{path}", "expression": expr}}]


def small(name, word, cx, a0, a1):
    st = text(name, word, [round(cx, 1), Y], SIZE, a0, a1)
    st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression":
               "// pops in whole: 118% to 100% over 3 frames.\n"
               f"var u=Math.min(1,(time-inPoint)/{3 * F:.4f});u=1-Math.pow(1-u,3);var s=118-18*u;[s,s]"}})
    st += fx(name, "Gaussian Blur", "blurriness", f"Math.max(0,14*(1-(time-inPoint)/{3 * F:.4f}))", 1)
    st += fx(name, "Craft Displacer", "amount_x", f"(time-inPoint)<{F:.4f}?40:0", 2)
    return st


def hero(name, word, a0, a1):
    st = text(name, word, [W / 2, H / 2 + BIG * 0.36], BIG, a0, a1)
    st.append({"id": "prop.setExpression", "params": {"layer": name, "path": "transform/scale", "expression":
               "// slams in huge, settling over the hold.\n"
               f"var u=Math.min(1,(time-inPoint)/{HOLD:.3f});var s=124-10*u;[s*1.08,s]"}})
    st += fx(name, "Craft Chromatic", "amount", "10", 1)
    b = name.replace("h", "b", 1) + " bulge"
    st += [{"id": "layer.newAdjustment", "params": {"name": b}},
           {"id": "layer.arrange", "params": {"layers": [b], "to": "front"}},
           {"id": "layer.timing", "params": {"layers": [b], "in": round(a0, 4)}},
           {"id": "layer.timing", "params": {"layers": [b], "out": round(a1, 4)}},
           {"id": "effect.apply", "params": {"effect": "Bulge", "layers": [b]}},
           {"id": "prop.set", "params": {"layer": b, "path": "effects/#1/hradius", "value": BULGE[0]}},
           {"id": "prop.set", "params": {"layer": b, "path": "effects/#1/vradius", "value": BULGE[1]}},
           {"id": "prop.set", "params": {"layer": b, "path": "effects/#1/height", "value": BULGE[2]}}]
    return st


def flash(name, a0):
    return [{"id": "layer.newSolid", "params": {"name": name, "color": [0.95, 0.95, 0.95], "width": W, "height": H}},
            {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
            {"id": "layer.timing", "params": {"layers": [name], "out": round(a0 + 2 * F, 4)}}]


def main():
    if not cli("exec", "project.usage", json.dumps({"items": [COMP]})).returncode:
        r = cli("exec", "project.rename", json.dumps({"item": COMP, "name": f"{COMP} old {os.getpid()}"}))
        if r.returncode:
            sys.exit(f'"{COMP}" already exists and could not be set aside')
    dur = INFO["duration"]
    cs = chunks()
    seen = set()
    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": FPS, "duration": dur,
                                        "background": [0, 0, 0], "open": True}}]
    n = heroes = 0
    block = 0.0
    for i, c in enumerate(cs):
        nxt = cs[i + 1][0][0] if i + 1 < len(cs) else c[-1][1] + 0.6
        x = X0
        for s, e, w in c:
            n += 1
            wid = FONT.getlength(w)
            a0 = max(s - 0.02, block)
            if w in HEROES and w not in seen:
                seen.add(w)
                heroes += 1
                st += hero(f"h{n:03d} {w}", w, a0, a0 + HOLD)
                st += flash(f"f{n:03d} flash", a0 + HOLD)
                block = a0 + HOLD + 2 * F
                a0 = block
            if a0 >= nxt - 0.1:
                x += wid + GAP
                continue
            end = nxt - 0.02
            st += small(f"w{n:03d} {w}", w, x + wid / 2, a0, end)
            x += wid + GAP
    end0 = INFO["lines"][-1]["end"] + 0.15
    for k, w in enumerate(["announcement", "soon"]):
        n += 1
        a0 = end0 + k * 0.41265
        st += small(f"w{n:03d} {w}", w, W / 2 + (k * 2 - 1) * (FONT.getlength(w) / 2 + GAP / 2), a0, dur)
    run(st, "comp")
    info = json.loads(cli("exec", "comp.info", json.dumps({"comp": MAIN})).stdout)
    cap = [l["id"] for l in info["layers"] if l["name"] == "captions"][0]
    run([{"id": "comp.open", "params": {"comp": MAIN}},
         {"id": "layer.replaceSource", "params": {"comp": MAIN, "layer": cap, "item": COMP}},
         {"id": "file.save", "params": {}}], "swap")
    print(f'"{COMP}": {n} words popping in as said, {heroes} hero slams with flashes; "captions" in "{MAIN}" now uses it')


if __name__ == "__main__":
    main()
