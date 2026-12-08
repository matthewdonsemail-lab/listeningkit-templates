"""The cut list of "red bust 60 b", read from its film burns.

Each cut carries a film burn ("burn_NN", the 16mm soft-light burn) that starts exactly on the cut out of shot NN (the
burn's own note: "on the cut at ... s"). Shot NN is on screen from the previous cut to its own: shot 01 from 0. The
shot layers' own in points ran earlier than that (each later shot sat above the earlier one), so the visible cuts
landed before the burns; this list puts every shot on its burn.
"""
import re

TICKS = 254016000000
BURN = re.compile(r"^burn_(\d\d)$")
SHOT = re.compile(r"^s(\d\d)_")


def cuts(layers):
    return {int(BURN.match(l["name"]).group(1)): l["in_point"] / TICKS for l in layers if BURN.match(l["name"])}


def shot_windows(layers):
    c = cuts(layers)
    nums = sorted(c)
    return {n: (0.0 if i == 0 else c[nums[i - 1]], c[n]) for i, n in enumerate(nums)}


def layer_window(layer, windows):
    m = SHOT.match(layer["name"])
    if not m or int(m.group(1)) not in windows:
        return None
    return windows[int(m.group(1))]
