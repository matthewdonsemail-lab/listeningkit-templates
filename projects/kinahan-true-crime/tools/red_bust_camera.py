"""Give every red bust shot the real camera the original bust shot had (matt, 2026-12-03: "they're meant to be 3D so
that the camera has the depth of field in each of these").

The original "P05 bust" comp is shot through "cam_push": a two-node camera aimed at a point of interest on the face,
pushing from 1900 to 1150 onto it at a 15 degree angle with an ease-out and a cant easing out, depth of field on, its
focus starting 300 behind and settling on the face by 60% of the shot, with the background a 3D layer behind the bust.
The "<who> relit" / "<who> eyerelit" comps had none of that, only expressions turning and scaling the face layer.

For each of those comps this:
  - adds the same camera ("cam_push"), scaled to the 1920x1080 comp (zoom 2000, the same distance-to-zoom ratios,
    aperture scaled with the zoom), angled from the side the bust faces (_l from the left, _r from the right, the
    straight busts alternating between relit and eyerelit), its timing following the comp's own duration;
  - takes the fake moves off the face layer (its turn and scale expressions), so all movement is the camera's;
  - switches off the rim layers' Camera Lens Blur, so the rim lines fall in and out of focus by the camera's depth
    of field instead;
  - puts the red background 400 behind the bust as a 3D layer, scaled to fill (as the original's bg), so it shifts
    behind the head and goes soft;
  - keeps the LCD overlay 2D, as in the original, so it stays a screen over the shot.
Comps that already have "cam_push" are left alone.

The point of interest is each bust's face: the middle of its head, from the top of the cutout to its neck, mapped
into the comp. The camera sits on the line from that point at the shot's angle, and its static position is the
first point of the move: EffectCraft aims a two-node camera from its static position, not the animated one, so the
move runs straight along that line and the aim stays right for the whole shot. It starts at 1.1x and ends at 1.4x,
so the cut-off bottom of the photo stays out of frame. --redo removes an existing cam_push first.

    py -I tools/red_bust_camera.py [--redo] [who ...]
"""
import json, os, subprocess, sys, tempfile

import numpy as np
from PIL import Image

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
WHO = ["daniel", "christy", "christy_jr", "fury", "taghi", "gacanin", "imperiale", "carbone"]
ZOOM = 2000.0
D0, D1 = ZOOM * 0.9, ZOOM * 0.7
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.normpath(os.path.join(HERE, "..", "media", "redBust", "v2", "cutout"))
APERTURE = 130.0 * ZOOM / 1500


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def run(st, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_cam_{tag}.json")
    json.dump(st, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-600:]} {r.stderr[-300:]}")


def layers(comp):
    r = cli("exec", "comp.info", json.dumps({"comp": comp}))
    return json.loads(r.stdout)["layers"] if r.returncode == 0 else None


def face_point(x):
    a = np.asarray(Image.open(os.path.join(CUT, f"{x}.png")).convert("RGBA"))[..., 3] > 128
    h = a.shape[0]
    top = int(np.where(a.any(1))[0][0])
    widths = a.sum(1)
    neck = min(range(top + int(0.25 * (h - top)), top + int(0.75 * (h - top))), key=lambda r: widths[r])
    band = a[top:neck]
    cx = float((band * np.arange(a.shape[1])).sum() / band.sum())
    cy = (top + neck) / 2
    return round(960 + (cx - 1376) * 0.6977, 1), round(540 + (cy - 768) * 0.6977, 1)


def head(side, px, py):
    move = (f"var u=Math.max(0,Math.min(1,time/thisComp.duration)),p=1-Math.pow(1-u,2.2),"
            f"d={D0:.1f}+({D1 - D0:.1f})*p;")
    pos = move + f"[{px}+({side})*0.2588*d,{py}-0.04*d,-0.9659*d]"
    rot = move + f"({-3 * side})+({3 * side})*p"
    focus = move + "var g=d+300,q=Math.min(1,u/0.6);q=q*q*(3-2*q);g+(d-g)*q"
    return pos, rot, focus


def main():
    args = sys.argv[1:]
    redo = "--redo" in args
    who = [a for a in args if a != "--redo"] or WHO
    done = 0
    for w in who:
        for s in ("", "_l", "_r"):
            x = w + s
            if not os.path.exists(os.path.join(CUT, f"{x}.png")):
                continue
            px, py = face_point(x)
            for kind in ("relit", "eyerelit"):
                comp = f"{x} {kind}"
                ls = layers(comp)
                if ls is None:
                    continue
                old = [l["id"] for l in ls if l["name"] == "cam_push"]
                if old and not redo:
                    continue
                if old:
                    run([{"id": "comp.open", "params": {"comp": comp}}, {"id": "layer.select", "params": {"layers": old}},
                         {"id": "edit.clear", "params": {}}], f"{x}_{kind}_clear")
                side = -1 if s == "_l" else 1 if s == "_r" else (1 if kind == "relit" else -1)
                face = [l for l in ls if l["type"] == "Composition"][0]
                rims = [l["id"] for l in ls if "_rim_" in l["name"]]
                red = [l["id"] for l in ls if l["name"] == "red"]
                lcd = [l["id"] for l in ls if l["name"] == "lcd"]
                pos, rot, focus = head(side, px, py)
                st = [{"id": "comp.open", "params": {"comp": comp}},
                      {"id": "prop.setExpression", "params": {"layer": face["id"], "path": "transform/rotationY", "expression": "0"}},
                      {"id": "prop.setExpression", "params": {"layer": face["id"], "path": "transform/scale", "expression": "[100,100,100]"}}]
                if rims:
                    st.append({"id": "layer.setSwitch", "params": {"layers": rims, "switch": "fx", "value": False}})
                if lcd:
                    st.append({"id": "layer.setSwitch", "params": {"layers": lcd, "switch": "threeD", "value": False}})
                if red:
                    st += [{"id": "layer.setSwitch", "params": {"layers": red, "switch": "threeD", "value": True}},
                           {"id": "prop.set", "params": {"layer": red[0], "path": "transform/position", "value": [960, 540, 400]}},
                           {"id": "prop.set", "params": {"layer": red[0], "path": "transform/scale", "value": [260, 260, 100]}}]
                st.append({"id": "layer.newCamera", "params": {"name": "cam_push", "type": "twoNode", "zoom": ZOOM, "dof": True,
                                                                "aperture": APERTURE, "poi": [px, py, 0],
                                                                "position": [px + side * 0.2588 * D0, py - 0.04 * D0, -0.9659 * D0]}})
                run(st, f"{x}_{kind}_cam")
                cam = [l["id"] for l in layers(comp) if l["name"] == "cam_push"][0]
                run([{"id": "comp.open", "params": {"comp": comp}},
                     {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/position", "expression": pos}},
                     {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/rotation", "expression": rot}},
                     {"id": "prop.setExpression", "params": {"layer": cam, "path": "cameraOptions/focusDistance", "expression": focus}}],
                    f"{x}_{kind}_move")
                done += 1
                print(f"{comp}: shot through cam_push at the face ({px:.0f}, {py:.0f}), from the {'left' if side < 0 else 'right'}", flush=True)
        cli("exec", "file.save", "{}")
    print(f"{done} comps given the camera")


main()
