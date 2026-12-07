"""Captions for "red bust 60" in the look matt picked (references/textStyle/trenych.mp4, x.com/trenych 2026-12-01):
lowercase heavy sans (Arial Black), off-white, wide gaps between words, each word appearing the moment it is said,
a few words at a time, to the left of the face, with a soft glow, a slight colour fringe and the OLED pixel grid
running through the letters. Replaces the typed open and end text.

    python tools/red_bust_captions.py

Word times come from media/redBust/vo2/short_vo.json (tools/red_bust_short_vo.py). Builds the comp "rb60 captions"
(one text layer per phrase, its words revealed by a Source Text expression) and lays it over "red bust 60" with the
OLED mask as its luma matte. Runs through the open EffectCraft app (--bridge 9877). Refuses if "rb60 captions" exists.
"""
import json, os, re, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
INFO = json.load(open(f"{HERE}/media/redBust/vo2/short_vo.json"))
MAIN = "red bust 60"
COMP = "rb60 captions"
W, H, FPS = 1920, 1080, 30
X, Y, SIZE = 150, 560, 46
INK = [0.93, 0.93, 0.95]
MAX_WORDS = 4
GAP = "  "
FIX = {"gassanen": "gacanin", "ghassanin": "gacanin", "rafael": "raffaele"}
MASK = "oled_mask_global_1920x1080.png"
END = "announcement soon"


def cli(*args):
    return subprocess.run([E, *args, "--bridge", BRIDGE, "--json"], capture_output=True, text=True, encoding="utf-8")


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_rb60cap_{tag}.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-700:]} {r.stderr[-500:]}")


def word(w):
    w = re.sub(r"[.,!?;:]+$", "", w.lower())
    return FIX.get(w, w)


def chunks():
    out = []
    for line in INFO["lines"]:
        cur = []
        for s, e, w in line["words"]:
            cur.append((s, e, word(w)))
            if len(cur) >= MAX_WORDS or re.search(r"[,.]$", w):
                out.append(cur)
                cur = []
        if cur:
            out.append(cur)
    return out


def layer(name, words, a0, a1, x=X, justify="left"):
    times = ",".join(f"{s:.3f}" for s, _, _ in words)
    text = json.dumps([w for _, _, w in words])
    expr = (f"// each word appears as it is said (red bust 60's voice, short_vo.json).\n"
            f"var w={text},t=[{times}],s=[];for(var i=0;i<w.length;i++)if(time>=t[i])s.push(w[i]);s.join({json.dumps(GAP)})")
    full = GAP.join(w for _, _, w in words)
    return [{"id": "layer.newText", "params": {"text": full, "name": name, "position": [x, Y], "font": "Arial",
                                               "style": "Black", "size": SIZE, "fill": INK, "justify": justify}},
            {"id": "layer.timing", "params": {"layers": [name], "in": round(a0, 4)}},
            {"id": "layer.timing", "params": {"layers": [name], "out": round(a1, 4)}},
            {"id": "prop.setExpression", "params": {"layer": name, "path": "text/sourceText", "expression": expr}}]


def main():
    if not cli("exec", "project.usage", json.dumps({"items": [COMP]})).returncode:
        sys.exit(f'"{COMP}" already exists')
    dur = INFO["duration"]
    cs = chunks()
    st = [{"id": "comp.new", "params": {"name": COMP, "width": W, "height": H, "frameRate": FPS, "duration": dur,
                                        "background": [0, 0, 0], "open": True}}]
    for i, c in enumerate(cs):
        a0 = c[0][0] - 0.02
        a1 = cs[i + 1][0][0] - 0.02 if i + 1 < len(cs) else c[-1][1] + 0.4
        a1 = min(a1, c[-1][1] + 0.6)
        st += layer(f"cap{i + 1:02d}", c, a0, a1)
    end0 = INFO["lines"][-1]["end"] + 0.15
    st += layer("cap_end", [(end0, 0, "announcement"), (end0 + 0.41265, 0, "soon")], end0, dur, W / 2, "center")
    run(st, "comp")
    info = json.loads(cli("exec", "comp.info", json.dumps({"comp": MAIN})).stdout)
    old = [l["name"] for l in info["layers"] if l["name"].endswith("_type")]
    st = [{"id": "comp.open", "params": {"comp": MAIN}}]
    if old:
        st.append({"id": "edit.clear", "params": {"layers": old}})
    st += [{"id": "layer.addItem", "params": {"item": COMP, "index": 1, "time": 0}},
           {"id": "layer.rename", "params": {"layer": COMP, "name": "captions"}},
           {"id": "effect.apply", "params": {"effect": "Glow", "layers": ["captions"]}},
           {"id": "effect.apply", "params": {"effect": "Craft Chromatic", "layers": ["captions"]}},
           {"id": "layer.addItem", "params": {"item": MASK, "index": 1, "time": 0}},
           {"id": "layer.rename", "params": {"layer": MASK, "name": "captions grid"}},
           {"id": "prop.set", "params": {"layer": "captions grid", "path": "transform/scale", "value": [112, 112]}},
           {"id": "layer.setTrackMatte", "params": {"layer": "captions", "matte": "captions grid", "kind": "luma"}},
           {"id": "file.save", "params": {}}]
    run(st, "main")
    print(f'"{COMP}": {len(cs)} phrases word by word + "{END}"; laid over "{MAIN}" with glow, fringe and the OLED grid'
          + (f"; removed {', '.join(old)}" if old else ""))


if __name__ == "__main__":
    main()
