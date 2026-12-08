"""Turned-angle red bust comps (matt, 2026-12-03): for every v2/<who>_l_before.png and <who>_r_before.png (made by
red_bust_two_step.py turn, then cut out, red_bust_geometry.py and red_bust_depth.py), a "<who>_l lit" and
"<who>_l relit" comp, copies of the person's straight-on "<who> lit" / "<who> relit" with the sources swapped, so the
turned shots get the same Relight Pass light, depth, LCD, glitch, smudges and FilmMatch.

    python tools/red_bust_turn_comps.py [who ...]

Runs through the open EffectCraft app (--bridge 9877). Skips a comp that already exists.
"""
import json, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
V2 = f"{HERE}/media/redBust/v2"
PEOPLE = ["fury", "christy", "christy_jr", "daniel", "taghi", "gacanin", "imperiale", "carbone"]


def cli(*args):
    return subprocess.run([E, *args, "--bridge", BRIDGE, "--json"], capture_output=True, text=True, encoding="utf-8")


def exe(cmd, params):
    r = cli("exec", cmd, json.dumps(params))
    if r.returncode:
        sys.exit(f"{cmd} {params} failed: {r.stdout[-400:]} {r.stderr[-400:]}")
    return json.loads(r.stdout) if r.stdout.strip().startswith(("{", "[")) else r.stdout


def have(item):
    return not cli("exec", "project.usage", json.dumps({"items": [item]})).returncode


def ensure(path):
    name = os.path.basename(path)
    if not have(name):
        exe("file.import", {"paths": [path]})


def layers(comp):
    return {l["name"]: l["id"] for l in exe("comp.info", {"comp": comp})["layers"]}


def copy(src, name):
    out = exe("project.duplicate", {"items": [src]})
    new = out["items"][0]
    exe("project.rename", {"item": new, "name": name})
    return new


def one(who, side):
    x = f"{who}_{side}"
    if have(f"{x} relit"):
        print(f"{x}: already built")
        return
    for p in (f"{V2}/cutout/{x}.png", f"{V2}/geometry/{x}_geo.png", f"{V2}/depth/{x}_depth.png"):
        ensure(p)
    copy(f"{who} lit", f"{x} lit")
    ls = layers(f"{x} lit")
    exe("comp.open", {"comp": f"{x} lit"})
    exe("layer.replaceSource", {"comp": f"{x} lit", "layer": ls["daniel.png"], "item": f"{x}.png"})
    exe("layer.replaceSource", {"comp": f"{x} lit", "layer": ls["daniel_geo.png"], "item": f"{x}_geo.png"})
    copy(f"{who} relit", f"{x} relit")
    ls = layers(f"{x} relit")
    exe("comp.open", {"comp": f"{x} relit"})
    exe("layer.replaceSource", {"comp": f"{x} relit", "layer": ls["daniel lit"], "item": f"{x} lit"})
    exe("layer.replaceSource", {"comp": f"{x} relit", "layer": ls["daniel_depth.png"], "item": f"{x}_depth.png"})
    print(f"{x}: built '{x} lit' and '{x} relit'", flush=True)


if __name__ == "__main__":
    for who in sys.argv[1:] or PEOPLE:
        for side in ("l", "r"):
            one(who, side)
    exe("file.save", {})
