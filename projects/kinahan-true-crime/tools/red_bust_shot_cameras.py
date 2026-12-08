"""Shoot every single-bust shot in "red bust 60 b" through its own cameras, framed on the thirds (matt, 2026-12-03).

Rules from matt:
  - the eyes sit on the top third line, the face on the left or right third, alternating shot to shot so the cuts
    match on the eyes;
  - the camera is angled 5 to 25 degrees off the face (wider angles look wrong on the flat busts), with a small cant;
  - a sliding depth of field that settles on the point of interest;
  - quick cuts that punch in on the eyes, like the original trailer's close-up cameras.

Each bust layer becomes a 3D layer at the comp's own coordinates (no 2D crop or scale), trimmed to the time it is on
screen: from the previous cut to its own, the cuts being the film burns (red_bust_cuts.py). Its time on screen is cut into a main camera and up to two punch-ins. Each camera is a two-node camera whose
point of interest is solved so the eyes land exactly on the chosen thirds point. The camera pushes in 7% and swings
2.5 degrees over its cut, and it keeps the eyes pinned there the whole time. Its focus slides from behind the face onto
the eyes, and its aperture closes as it gets nearer so the close-ups keep the eyes sharp. The eye points per bust are in red_bust_eyes.json (comp coordinates of the point between the eyes, and the
face width).

    py -I tools/red_bust_shot_cameras.py [--only s01,s02] [comp]
Cameras it made before (named shotcam_*) are removed first.
"""
import json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from red_bust_cuts import layer_window, shot_windows

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "kinahan-true-crime.ecproj"))
EYES = json.load(open(os.path.join(HERE, "red_bust_eyes.json"), encoding="utf-8"))
TICKS = 254016000000
FPS = 30
Z = 2000.0
APERTURE = 110.0
WIDTH = {"half": 820.0, "eyes": 1150.0, "mouth": 1150.0}
PUNCH = [1450.0, 1850.0]
PUNCH_LEN = 0.27
YAW = [12, 20, 8, 24, 16, 6, 22, 14, 18, 10, 23, 9]
PITCH = [4, -3, 6, -5, 2, -6, 5, -2, 3, -4]
CANT = [3, -5, 2, -6, 4, -3, 6, -4, 5, -2]
SHOT = re.compile(r"^s(\d\d)_(eyes|mouth|half)_")
CLIP = re.compile(r"^s\d\d_clip")


def cli(*a):
    return subprocess.run([E, *a, "--bridge", "9877", "--json"], capture_output=True, text=True, encoding="utf-8")


def run(steps, tag):
    path = os.path.join(tempfile.gettempdir(), f"kin_shotcam_{tag}.json")
    json.dump(steps, open(path, "w"))
    r = cli("run", "--commands", path)
    if r.returncode:
        sys.exit(f"{tag} failed: {r.stdout[-800:]} {r.stderr[-300:]}")
    return json.loads(r.stdout)


def bust_of(source_name):
    return source_name.rsplit(" ", 1)[0]


def windows(layers, names):
    shots = shot_windows(layers)
    out = {}
    for l in layers:
        if SHOT.match(l["name"]):
            w = layer_window(l, shots)
            if w:
                out[l["id"]] = (w[0], w[1], False)
    return out


def camera_expr(e, screen, yaw, pitch, cant, d0, d1, t0, dur):
    head = (f"var u=Math.max(0,Math.min(1,(time-({t0:.4f}))/{dur:.4f})),q=1-Math.pow(1-u,2),D={d0:.2f}+({d1 - d0:.2f})*q,"
            f"ya=({yaw[0]:.3f}+({yaw[1] - yaw[0]:.3f})*q)*Math.PI/180,pa={pitch:.3f}*Math.PI/180,c={cant:.3f}*Math.PI/180;"
            "var ux=Math.sin(ya)*Math.cos(pa),uy=-Math.sin(pa),uz=-Math.cos(ya)*Math.cos(pa),fx=-ux,fy=-uy,fz=-uz;"
            "var rl=Math.sqrt(fz*fz+fx*fx),rx=fz/rl,ry=0,rz=-fx/rl,dx=fy*rz-fz*ry,dy=fz*rx-fx*rz,dz=fx*ry-fy*rx;"
            "var cc=Math.cos(c),ss=Math.sin(c),Rx=cc*rx+ss*dx,Ry=cc*ry+ss*dy,Rz=cc*rz+ss*dz,"
            "Qx=-ss*rx+cc*dx,Qy=-ss*ry+cc*dy,Qz=-ss*rz+cc*dz;"
            f"var k=D/{Z:.1f},ox={screen[0] - 960:.1f},oy={screen[1] - 540:.1f},"
            f"px={e[0]:.2f}-k*(ox*Rx+oy*Qx),py={e[1]:.2f}-k*(ox*Ry+oy*Qy),pz=-k*(ox*Rz+oy*Qz);")
    poi = head + "[px,py,pz]"
    pos = head + "[px+D*ux,py+D*uy,pz+D*uz]"
    focus = head + "var r=Math.min(1,u/0.45);r=r*r*(3-2*r);(D+260)-260*r"
    return poi, pos, focus


def static_point(e, screen, yaw, pitch, cant, d):
    import math
    ya, pa, c = math.radians(yaw), math.radians(pitch), math.radians(cant)
    u = (math.sin(ya) * math.cos(pa), -math.sin(pa), -math.cos(ya) * math.cos(pa))
    f = tuple(-x for x in u)
    rl = math.hypot(f[2], f[0])
    r = (f[2] / rl, 0.0, -f[0] / rl)
    dd = (f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0])
    R = tuple(math.cos(c) * a + math.sin(c) * b for a, b in zip(r, dd))
    Q = tuple(-math.sin(c) * a + math.cos(c) * b for a, b in zip(r, dd))
    k, ox, oy = d / Z, screen[0] - 960, screen[1] - 540
    poi = [e[0] - k * (ox * R[0] + oy * Q[0]), e[1] - k * (ox * R[1] + oy * Q[1]), -k * (ox * R[2] + oy * Q[2])]
    return poi, [poi[i] + d * u[i] for i in range(3)]


def main():
    args = sys.argv[1:]
    only = None
    if "--only" in args:
        i = args.index("--only")
        only = set(args[i + 1].split(","))
        del args[i:i + 2]
    target = args[0] if args else "red bust 60 b"
    p = json.load(open(PROJECT, encoding="utf-8"))
    items = {str(k): v for k, v in p["items"].items()}
    comp = next(v for v in items.values() if v["name"] == target)
    layers = comp["kind"]["layers"]
    win = windows(layers, items)
    old = [l["id"] for l in layers if l["name"].startswith("shotcam_")]
    if old:
        run([{"id": "comp.open", "params": {"comp": target}}, {"id": "layer.select", "params": {"layers": old}},
             {"id": "edit.clear", "params": {}}], "clear")
    shots = sorted((l for l in layers if SHOT.match(l["name"]) and l["id"] in win), key=lambda l: win[l["id"]][0])
    n = 0
    for order, l in enumerate(shots):
        num, kind = SHOT.match(l["name"]).groups()
        if only and f"s{num}" not in only:
            continue
        bust = bust_of(items[str(l["source"]["item"])]["name"])
        ex, ey, fw = EYES[bust]
        a, b, gap = win[l["id"]]
        T = b - a
        side = 1 if order % 2 == 0 else -1
        screen = (960 + 320 * side, 360)
        punches = 0 if T < 0.6 else 1 if T < 1.2 else 2
        cuts = [(a, b - punches * PUNCH_LEN, WIDTH[kind])]
        for j in range(punches):
            s0 = b - (punches - j) * PUNCH_LEN
            cuts.append((s0, s0 + PUNCH_LEN, PUNCH[j]))
        steps = [{"id": "comp.open", "params": {"comp": target}}]
        for path in ("anchor", "position", "scale", "rotation", "orientation"):
            steps.append({"id": "prop.setExpression", "params": {"layer": l["id"], "path": f"transform/{path}", "enabled": False}})
        steps += [{"id": "layer.setSwitch", "params": {"layers": [l["id"]], "switch": "threeD", "value": True}},
                  {"id": "layer.setSwitch", "params": {"layers": [l["id"]], "switch": "fx", "value": False}},
                  {"id": "prop.set", "params": {"layer": l["id"], "path": "transform/anchor", "value": [960, 540, 0]}},
                  {"id": "prop.set", "params": {"layer": l["id"], "path": "transform/position", "value": [960, 540, 0]}},
                  {"id": "prop.set", "params": {"layer": l["id"], "path": "transform/scale", "value": [100, 100, 100]}},
                  {"id": "layer.timing", "params": {"layers": [l["id"]], "in": a, "out": b}}]
        run(steps, f"s{num}_layer")
        for j, (t0, t1, width) in enumerate(cuts):
            pick = order * 3 + j
            yaw = YAW[pick % len(YAW)] * side * (1 if j % 2 == 0 else -1)
            pitch, cant = PITCH[pick % len(PITCH)], CANT[pick % len(CANT)]
            d0 = Z * fw / width
            d1 = d0 * 0.93
            swing = (yaw, yaw - 2.5 * (1 if yaw > 0 else -1))
            poi, pos = static_point((ex, ey), screen, swing[0], pitch, cant, d0)
            name = f"shotcam_s{num}_{j}"
            r = run([{"id": "comp.open", "params": {"comp": target}},
                     {"id": "layer.newCamera", "params": {"name": name, "type": "twoNode", "zoom": Z, "dof": True,
                                                          "aperture": APERTURE * min(1.0, d0 / 1300.0), "focusDistance": d0, "poi": poi, "position": pos}}],
                    f"{name}_new")
            cam = r[1]["result"]["layer"]
            epoi, epos, efocus = camera_expr((ex, ey), screen, swing, pitch, cant, d0, d1, t0, t1 - t0)
            run([{"id": "comp.open", "params": {"comp": target}},
                 {"id": "layer.timing", "params": {"layers": [cam], "in": t0, "out": t1}},
                 {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/poi", "expression": epoi}},
                 {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/position", "expression": epos}},
                 {"id": "prop.setExpression", "params": {"layer": cam, "path": "transform/rotation", "expression": f"{cant}"}},
                 {"id": "prop.setExpression", "params": {"layer": cam, "path": "cameraOptions/focusDistance", "expression": efocus}}],
                f"{name}_move")
        n += 1
        print(f"s{num} {kind} {bust}: {a:.2f}-{b:.2f}s on the {'right' if side > 0 else 'left'} third, "
              f"{len(cuts)} camera{'s' if len(cuts) > 1 else ''}{' (window not contiguous)' if gap else ''}", flush=True)
    cli("exec", "file.save", "{}")
    print(f"{n} shots given thirds cameras")


main()
