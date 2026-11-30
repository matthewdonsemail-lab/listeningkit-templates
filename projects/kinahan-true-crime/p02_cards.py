"""P02's Google Maps location cards: the places Christy Kinahan Sr reviewed on Google Maps as "Christopher Vincent"
(Bellingcat / Sunday Times, via The Olive Press, 1 Apr 2024; notes in ~/.buzz/RESEARCH/KINAHAN_GOOGLE_REVIEWS.md).

    python projects/kinahan-true-crime/p02_cards.py

Builds one comp per card ("card_<key>", 900x720, all editable layers: rounded white card, the Google Maps crop
media/map_<key>.png, Roboto title / place line / stars / reviewer / quote / source), then puts each in "P02 google
search" as a 3D layer (collapsed, so the text stays sharp) at its own Z between the camera and the screen, framed for
the end of the KONG pull-out, popping in with an overshoot as the camera pulls back. Rerunning deletes and remakes the
cards and their layers. Also stretches P02 in the main comp to its new length. Run p02_google.py first.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
P02 = "P02 google search"
MAIN = 1
P02_IN = 9.2333          # where P02 starts in the main comp (after P01)
CW, CH = 900, 720
REVIEWER = "Christopher Vincent \u00b7 Local Guide \u00b7 Level 7"
SOURCE = "Bellingcat / The Sunday Times, via The Olive Press"
# key, title, place line, stars (None: the article gives no rating), quote / finding
CARDS = [
    ("hyatt", "Hyatt Regency Barcelona Tower", "Hotel \u00b7 Barcelona, Spain", None,
     "\u201cVery clean\u2026 rooms well thought out and comfortable.\u201d"),
    ("aurea", "Aurea Ana Palace", "Hotel \u00b7 Budapest, Hungary", None,
     "Photo on the account: a man in a beige jacket, suspected to be him."),
    ("dubai", "Tasha's", "Restaurant \u00b7 Dubai, UAE", None,
     "His face caught in the window reflection of his own review photo."),
    ("tehuelche", "Asador Tehuelche Grill Argentino", "Restaurant \u00b7 Costa del Sol, Spain", 5,
     "\u201cA resounding 5 star rating, without second thoughts or hesitation.\u201d"),
    ("lancet", "Lancet Laboratories", "Covid testing centre \u00b7 Johannesburg", 1,
     "\u201cI give this testing centre an abysmal 1 star rating.\u201d"),
    ("trickyricky", "Tricky Ricky's", "Caf\u00e9 \u00b7 Guadalmina, Spain", None,
     "\u201cOld English style cafe\u2026 friendly but businesslike.\u201d"),
    ("hongkong", "Hong Kong", "Reviews posted from Hong Kong", None,
     "One of the places in about 200 reviews since 2019."),
]
# placement for the END of the KONG pull-out: (screen x, screen y offsets from frame centre in px, depth from the
# camera along its view, card width on screen in px, pop-in time in P02). Farthest cards (nearest the screen) pop first.
# card widths on screen cut to ~60% (matt: "too large"), then pulled into a tight cluster (matt: "too spread out,
# should be closer together"): alternating left / right of centre, stacked down the frame, Hong Kong last in the middle
# matt: by 5:15 the cards cover the whole frame (they were gathering small in the middle): a two-column collage of
# big cards, zig-zagging down the frame, Hong Kong last across the bottom. (screen x, y from frame centre, depth from the
# camera, card width on screen px, pop time)
PLACE = {"hyatt": (-270, -720, 950, 580, 0), "aurea": (270, -540, 850, 580, 0), "dubai": (-270, -230, 750, 580, 0),
         "tehuelche": (270, -50, 650, 580, 0), "lancet": (-270, 260, 550, 580, 0),
         "trickyricky": (270, 440, 450, 580, 0), "hongkong": (0, 740, 350, 660, 0)}
# (depths 100 apart, matt: "a bit more Z depth so they're not hitting each other"; all nearer than the screen)
# matt: the cards move with the pull-out instead of sitting still: each slides in from IN_PX (screen px, outward from the
# frame centre) to its final place, easing out from its pop to the end of P02
IN_PX = 650
# matt (2026-11-30): every card in view by 0:00:05:15 and P02 over at 6:00; the close-ups and the highlighter are NOT
# in P02, they're their own precomp, P03 (p03_cards.py), built like P01 with the cards in place of the headlines
POP0, POP_STEP = 3.5, 0.25
for _i, _k in enumerate(["hyatt", "aurea", "dubai", "tehuelche", "lancet", "trickyricky", "hongkong"]):
    PLACE[_k] = PLACE[_k][:4] + (round(POP0 + POP_STEP * _i, 3),)
TITLE_W = {"hyatt": 594.1, "aurea": 332.0, "dubai": 139.0, "tehuelche": 618.3, "lancet": 374.5, "trickyricky": 252.9,
           "hongkong": 208.4}   # Roboto Medium 42 (PIL getlength)
HL_COLOR = "#ffe600"            # P01's highlight solid (1, 0.902, 0), Multiply
HL_Y, HL_H, HL_PAD = 447, 58, 12  # bar centre line, height, padding each side of the name (card comp px)
# each card's own slight tilt off square-to-camera: (x deg, y deg, z roll deg)
TILT = {"hyatt": (2, -5, -3), "aurea": (-2, 4, 2.5), "dubai": (3, -4, 2), "tehuelche": (-3, 5, -2.5),
        "lancet": (2, -3, 3), "trickyricky": (-2, 4, -2), "hongkong": (1, -2, -1.5)}
BG_TO = 30    # the Google screen fades down to this opacity as the cards come in (no fade to black)
# the KONG camera (p02_google.py): yaw -25, pitch 8, ends at distance 2000 aimed at (540, 930)
# The layout is framed for where the KONG camera is at FIT_T = 5.5 s (0:00:05:15, matt: "all of the cards in view" by
# then), not its end at 6.0. kong_pose() works that out from p02_google.py's pull-out curve (exponential speed-up,
# K=6), so it stays right if the curve changes. The slides finish at FIT_T; the camera then accelerates out into the cut.
FIT_T = 5.5
YAW_W, RECENTRE = 0.15, (5.0, 5.6)   # matt: the yaw was too much; lean toward the newest card, back to centre between


def kong_pose(t, k=6, start=3.25, end=6.0, d0=205, d1=2000, cx=52 + (270.4 + 345.1) / 2, to=(540, 930), pan=-22.4):
    u = (t - start) / (end - start)
    p = (2 ** (k * u) - 1) / (2 ** k - 1)
    return d0 + (d1 - d0) * p, (cx + (to[0] - cx) * p + pan * (p - 0.5), 684 + (to[1] - 684) * p, 0)


YAW, PIT = -25, 8
END_D, END_POI = kong_pose(FIT_T)


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def run(st):
    path = os.path.join(tempfile.gettempdir(), "kin_p02_cards.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if r.returncode:
        bad = r.stdout[r.stdout.find('"error'):][:600] if '"error' in r.stdout else r.stdout[-600:]
        sys.exit("failed: " + bad + r.stderr[-800:])
    return r.stdout


def vec(a, b, k=1):
    return [a[i] + k * b[i] for i in range(3)]


def norm(v):
    n = math.sqrt(sum(x * x for x in v)); return [x / n for x in v]


def ortho(v, f):
    d = sum(v[i] * f[i] for i in range(3)); return norm([v[i] - d * f[i] for i in range(3)])


def main():
    # end camera: position = poi + d * (sin y cos p, sin p, -cos y cos p), as off() in p02_google.py
    y, p = math.radians(YAW), math.radians(PIT)
    o = [math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)]
    C = vec(END_POI, o, END_D)
    f = norm([END_POI[i] - C[i] for i in range(3)])
    R, Dn = ortho([1, 0, 0], f), ortho([0, 1, 0], f)      # screen right, screen down
    # clear the old cards
    p02 = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P02})).stdout)
    old_layers = [l['id'] for l in p02['layers'] if l['name'].startswith(('card_', 'hl_')) or l['name'] == 'fade to black']
    st = [{"id": "comp.open", "params": {"comp": P02}}]
    if old_layers:
        st.append({"id": "edit.clear", "params": {"layers": old_layers}})
    st.append({"id": "project.delete", "params": {"items": [f"card_{c[0]}" for c in CARDS] + [f"map_{c[0]}.png" for c in CARDS]}})
    # project.delete errors on items that don't exist yet (first run), so it goes on its own and isn't checked
    dele = st.pop()
    run(st)
    for it in dele["params"]["items"]:
        cli('exec', 'project.delete', json.dumps({"items": [it]}))
    st = [{"id": "file.import", "params": {"paths": [f"{HERE}/media/map_{c[0]}.png" for c in CARDS]}}]
    for key, title, place, stars, quote in CARDS:
        st += [{"id": "comp.new", "params": {"name": f"card_{key}", "width": CW, "height": CH, "frameRate": 30, "duration": 12,
                                             "background": [1, 1, 1], "open": True}},
               {"id": "layer.newShape", "params": {"kind": "rounded", "name": "card", "size": [CW, CH], "fill": "#ffffff",
                                                   "position": [CW / 2, CH / 2]}},
               {"id": "layer.addItem", "params": {"item": f"map_{key}.png", "position": [CW / 2, 190]}},
               {"id": "prop.set", "params": {"layer": f"map_{key}.png", "path": "transform/scale", "value": [75, 75, 100]}},
               {"id": "layer.newText", "params": {"text": title, "name": "title", "position": [40, 462], "font": "Roboto",
                                                  "style": "Medium", "size": 42, "fill": "#202124", "justify": "left"}},
               {"id": "layer.newText", "params": {"text": place, "name": "place", "position": [40, 506], "font": "Roboto",
                                                  "style": "Regular", "size": 27, "fill": "#5f6368", "justify": "left"}}]
        rx = 40
        if stars:
            st.append({"id": "layer.newText", "params": {"text": "\u2605" * stars + "\u2606" * (5 - stars), "name": "stars",
                                                         "position": [40, 556], "font": "Roboto", "style": "Regular",
                                                         "size": 32, "fill": "#fbbc04", "justify": "left"}})
            rx = 232
        st += [{"id": "layer.newText", "params": {"text": REVIEWER, "name": "reviewer", "position": [rx, 554], "font": "Roboto",
                                                  "style": "Medium", "size": 24, "fill": "#1a73e8", "justify": "left"}},
               {"id": "layer.newText", "params": {"text": quote, "name": "quote", "box": [40, 574, 820, 90], "font": "Roboto",
                                                  "style": "Italic", "size": 28, "fill": "#3c4043", "justify": "left"}},
               {"id": "layer.newText", "params": {"text": SOURCE, "name": "source", "position": [40, 694], "font": "Roboto",
                                                  "style": "Regular", "size": 19, "fill": "#80868b", "justify": "left"}},
               ]
    # into P02: one 3D layer per card at its own depth, popping in with an overshoot
    st.append({"id": "comp.open", "params": {"comp": P02}})
    for key, *_ in CARDS:
        sx, sy, D, wpx, T = PLACE[key]
        pos = [C[i] + D * f[i] + sx * D / 1500 * R[i] + sy * D / 1500 * Dn[i] for i in range(3)]
        s = 100 * wpx * D / (1500 * CW)
        # outward offset: the direction from the frame centre to the card (straight up/down for a centred card)
        ln = math.hypot(sx, sy) or 1
        ox_, oy_ = (sx / ln, sy / ln) if (sx or sy) else (0, 1)
        off_ = [IN_PX * D / 1500 * (ox_ * R[i] + oy_ * Dn[i]) for i in range(3)]
        n = f"card_{key}"
        st += [{"id": "layer.addItem", "params": {"item": n, "index": 1}},
               {"id": "layer.setSwitch", "params": {"layers": [n], "switch": "threeD", "value": True}},
               {"id": "layer.timing", "params": {"layers": [n], "out": 11.5}},
               {"id": "layer.setSwitch", "params": {"layers": [n], "switch": "collapse", "value": True}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/position", "expression":
                   f"// Slides in from outside the frame to its place (cubic ease-out from its pop at {T} s to {FIT_T} s), with the pull-out.\n"
                   f"var u=Math.max(0,Math.min(1,(time-{T})/({FIT_T}-{T})));u=1-Math.pow(1-u,3);"
                   f"var a=[{pos[0]:.1f},{pos[1]:.1f},{pos[2]:.1f}],o=[{off_[0]:.1f},{off_[1]:.1f},{off_[2]:.1f}];"
                   f"[a[0]+o[0]*(1-u),a[1]+o[1]*(1-u),a[2]+o[2]*(1-u)]"}},
               # matt: cards face the camera (they were at the screen's angle and cut into each other), each only
               # slightly rotated: orientation turned square to the end camera (X 8, Y 25), plus a small tilt of its own
               {"id": "prop.set", "params": {"layer": n, "path": "transform/orientation", "value": [8 + TILT[key][0], 25 + TILT[key][1], 0]}},
               {"id": "prop.set", "params": {"layer": n, "path": "transform/rotation", "value": TILT[key][2]}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/scale", "expression":
                   f"// Pops in at {T} s with an overshoot (damped spring), to {s:.1f}% ({wpx} px wide on screen at the end).\n"
                   f"var k=time-{T},s=k<0?0:{s:.2f}*(1-Math.exp(-7*k)*Math.cos(16*k));[s,s,s]"}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/opacity", "expression":
                   f"time<{T}?0:100"}}]
    end = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P02})).stdout)['duration']
    # the screen comp has to run as long as P02, or the screen layer ends and leaves black behind the cards
    st += [{"id": "comp.settings", "params": {"comp": "02 google screen", "duration": round(end + 0.5, 4)}},
           {"id": "comp.open", "params": {"comp": "02 google screen"}},
           {"id": "layer.timing", "params": {"layers": ["OLED drive", "oled_mask_4800x2700.png", "mouse pointer", "typed",
                                                        "google_home_raw.png", "screen bg"], "out": round(end + 0.5, 4)}},
           {"id": "comp.open", "params": {"comp": P02}},
           {"id": "layer.timing", "params": {"layers": ["02 google screen"], "out": round(end, 4)}}]
    # KONG camera: focus racks onto each card as it pops in (0.35 s ease), from the screen before the first; a
    # narrower depth of field (aperture 25) so the cards behind the newest one still read
    plist = ",".join(f'["card_{k}",{PLACE[k][4]}]' for k, *_ in CARDS)
    focus = ("// Focus: the screen (camera to point of interest) until the first card pops, then racks onto each new card\n"
             "// as it pops in (0.2 s ease-out). Set by p02_cards.py.\n"
             "function dist(a,b){var x=a[0]-b[0],y=a[1]-b[1],z=a[2]-b[2];return Math.sqrt(x*x+y*y+z*z);}\n"
             f"var cards=[{plist}],cam=transform.position,f=dist(cam,transform.pointOfInterest);\n"
             "for(var i=0;i<cards.length;i++){var k=time-cards[i][1];if(k<0)break;"
             "var t=dist(cam,thisComp.layer(cards[i][0]).transform.position),u=Math.min(1,k/0.2);u=1-Math.pow(1-u,3);f=f+(t-f)*u;}f")
    # matt: no fade to black at the end; instead the background (the Google screen) fades down as the cards come in,
    # so the cards are what's in focus. Screen opacity 100 -> BG_TO over the card pop-ins.
    first, last = min(v[4] for v in PLACE.values()), max(v[4] for v in PLACE.values())
    st += [{"id": "prop.setExpression", "params": {"layer": "02 google screen", "path": "transform/opacity", "expression":
               f"// Background fades down from 100% to {BG_TO}% as the cards pop in ({first}-{last + 0.5} s), so the cards read.\n"
               f"var u=Math.max(0,Math.min(1,(time-{first})/({last + 0.5}-{first})));u=1-Math.pow(1-u,2);100-({100 - BG_TO})*u"}}]
    st += [{"id": "prop.setExpression", "params": {"layer": "cam5_kong", "path": "cameraOptions/focusDistance", "expression": focus}},
           # a shallow-but-mild depth of field: the newest card sharpest, the others still in focus enough to read
           {"id": "prop.set", "params": {"layer": "cam5_kong", "path": "cameraOptions/aperture", "value": 10}}]
    # matt: as it pulls out, the camera yaws slightly to each card as it pops (nearest first), on to the next, until
    # they're all in frame, then centres again before the cut. Only the point of interest moves (the position stays on
    # p02_google.py's path), so it reads as a yaw: the poi leans YAW_W of the way to the newest card (0.3 s ease
    # between cards), and that lean eases back to 0 over RECENTRE (the pull-out's own aim) before the cut at 6.0.
    poi_now = json.loads(cli('exec', 'prop.get', json.dumps({"comp": P02, "layer": "cam5_kong", "path": "transform/poi"})).stdout)
    base = poi_now["expression"]
    if "// + yaw to each card" in base:
        base = base[:base.index("// + yaw to each card")]
    base = base.rstrip()
    if base.endswith("[x,y,0]"):   # fresh from p02_google.py; on a rerun it's already stripped
        base = base[:-len("[x,y,0]")]
    yaw_expr = (base + "\n// + yaw to each card as it pops (p02_cards.py)\n"
                f"var cards=[{plist}],b=[x,y,0],t=b;"
                "for(var i=0;i<cards.length;i++){var k=time-cards[i][1];if(k<0)break;"
                "var p=thisComp.layer(cards[i][0]).transform.position,u=Math.min(1,k/0.3);u=1-Math.pow(1-u,3);"
                "t=[t[0]+(p[0]-t[0])*u,t[1]+(p[1]-t[1])*u,t[2]+(p[2]-t[2])*u];}"
                f"var r=Math.max(0,Math.min(1,(time-{RECENTRE[0]})/({RECENTRE[1]}-{RECENTRE[0]})));r=r*r*(3-2*r);var w={YAW_W}*(1-r);"
                "[b[0]+(t[0]-b[0])*w,b[1]+(t[1]-b[1])*w,b[2]+(t[2]-b[2])*w]")
    st += [{"id": "prop.setExpression", "params": {"layer": "cam5_kong", "path": "transform/poi", "expression": yaw_expr}}]
    st += [{"id": "comp.open", "params": {"comp": MAIN}},
           {"id": "layer.timing", "params": {"layers": [P02], "out": round(P02_IN + end, 4)}},
           {"id": "comp.settings", "params": {"comp": MAIN, "duration": round(P02_IN + end, 4)}},
           {"id": "file.save", "params": {}}]
    run(st)
    print(f"{len(CARDS)} cards; P02 {end:.2f} s; main comp {P02_IN + end:.2f} s")


if __name__ == '__main__':
    main()
