"""P02 "google search": the Google home page on a 25-degree angled OLED screen, "Best hotel in Hong Kong" typed in,
then a close-up on the typed words. Rebuilds P02's cameras and look live in the open EffectCraft window (bridge 9877).

    python projects/kinahan-true-crime/p02_google.py

Needs the comps made once by hand (see PRECOMPS.md, P02): "02 google screen" (the 4800x2700 OLED screen: Google
screenshot, the typed text layer, the subpixel mask in Multiply, the OLED drive adjustment) and "P02 google search"
(1080x1920, the dark room and the screen as one 3D layer at the comp centre). This script deletes and remakes the
cameras, sets the look's flash on the cut, and saves.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
P02 = "P02 google search"
F = 1 / 30
CUT = 1.0          # home page -> first word close-up (typing starts on the cut)
T0, CPS = 1.0, 8   # typing start, characters a second (8 so each word gets its own shot)
TEXT = "Best hotel in Hong Kong"
# screen-comp px -> P02 world: world = (540, 960) + (px - (2400, 1350)); the screen layer sits at the comp centre
TEXT_X0, TEXT_Y = 52, 684                   # typed text start and centre line (world)
# each word: (first char index, last char index, left px, right px from the text start), Arial 32 (PIL getlength)
WORDS = [("best", 0, 3, 0.0, 64.0), ("hotel", 5, 9, 72.9, 142.3), ("in", 11, 12, 151.2, 176.1),
         ("hong", 14, 17, 185.0, 261.5), ("kong", 19, 22, 270.4, 345.1)]
HOLD = 2.125       # KONG runs on after it's typed, so P02 ends at 6.0 s: matt wants every card in view by 5:15 and
                   # the close-ups start at 6:00 in their own precomp, P03 (p03_cards.py)
END = T0 + len(TEXT) / CPS + HOLD
# per-word camera: (yaw, pitch, distance); alternating sides at 25 degrees so every cut reads
# distance sized so each word fills about 70% of the frame width (view width = 1080*d/1500), "in" kept at 110
WORD_CAM = [(-25, 6, 175), (25, -6, 190), (-25, -8, 150), (25, 6, 205), (-25, 8, 205)]
PULL_D, PULL_TO = 2000, (540, 930)
# matt: the KONG pull-out is an exponential speed-up (slow, then accelerating into the cut to P03: a ramp cut);
# p = (2^(K u) - 1) / (2^K - 1). p02_cards.py uses the same curve to find the camera at 5:15.
PULL_K = 6
EXPO_OUT = ("var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),"
            f"p=(Math.pow(2,{PULL_K}*u)-1)/(Math.pow(2,{PULL_K})-1);")   # where the KONG pull-out ends (camera distance, point of interest)
LOGO_BOX = (540, 600)                       # between the Google logo (540,480) and the search box (540,684)


def off(yaw, pit, d):
    y, p = math.radians(yaw), math.radians(pit)
    return round(d * math.sin(y) * math.cos(p), 1), round(d * math.sin(p), 1), round(-d * math.cos(y) * math.cos(p), 1)


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def main():
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': P02})).stdout)
    old = [l['id'] for l in info['layers'] if l['type'] == 'Camera']
    st = [{"id": "comp.open", "params": {"comp": P02}}]
    if old:
        st.append({"id": "edit.clear", "params": {"layers": old}})
    # matt: every shot pans slightly left or right, with an exponential in and out on the move (fast off the cut,
    # slow in the middle, fast into the next cut, so the cuts land on movement); the last shot pulls out.
    # RAMP gives p 0->1 over the shot with that speed curve: sinh(a(2u-1))/sinh(a), mapped to 0..1.
    RAMP = ("var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),a=3.5,"
            "p=((Math.exp(a*(2*u-1))-Math.exp(-a*(2*u-1)))/(Math.exp(a)-Math.exp(-a))+1)/2;")
    # Shot A: the home page, 25 degrees from the right, push in and pan right
    yaw, pit, d0, d1 = 25, -6, 1300, 1150
    ox, oy, oz = off(yaw, pit, 1)
    eA = (f"// Home page at 25 degrees: logo and search box, pushing in {d0}->{d1} and panning right, expo in/out.\n"
          + RAMP + f"var d={d0}+({d1 - d0})*p,x={LOGO_BOX[0]}+120*(p-0.5),y={LOGO_BOX[1]};")
    # Word shots: one camera per word, from the moment the previous word is finished to the moment this one is,
    # panning across it (alternating left / right); the last (KONG) pulls out to the whole search line
    shots = [("camA_home", 0, CUT, eA, (ox, oy, oz), None)]
    start = CUT
    for i, (w, c0, c1, x0, x1) in enumerate(WORDS):
        last = i == len(WORDS) - 1
        end = T0 + (c1 + 1) / CPS if not last else END
        yw, pt, dw = WORD_CAM[i]
        cx, ww = TEXT_X0 + (x0 + x1) / 2, x1 - x0
        sgn = -1 if i % 2 == 0 else 1          # alternate: pan left, pan right, ...
        pan = max(40, 0.6 * ww)
        if last:
            # the long pull-out: from the word back to the whole page (distance PULL_D, aimed at PULL_TO), on a gentler
            # expo in/out (a=2) so it keeps moving the whole 6.5 s while the cards pop in (p02_cards.py)
            ew = (f"// {w.upper()}: long pull-out from the word to the whole page (distance {dw}->{PULL_D}), gentle expo in/out.\n"
                  + EXPO_OUT + f"var d={dw}+({PULL_D - dw})*p,x={cx:.1f}+({PULL_TO[0] - cx:.1f})*p+({sgn * pan / 2:.1f})*(p-0.5),"
                  f"y={TEXT_Y}+({PULL_TO[1] - TEXT_Y})*p;")
        else:
            ew = (f"// {w.upper()} close-up at 25 degrees: pans {'left' if sgn < 0 else 'right'} across the word, expo in/out; cuts when it's typed.\n"
                  + RAMP + f"var d={dw},x={cx:.1f}+({sgn * pan:.1f})*(p-0.5),y={TEXT_Y};")
        shots.append((f"cam{i + 1}_{w}", start, end, ew, off(yw, pt, 1), dw))
        start = end
    for name, a, b, e, (o1, o2, o3), dfoc in shots:
        st += [{"id": "layer.newCamera", "params": {"name": name, "type": "twoNode", "zoom": 1500, "dof": True,
                                                    "focusDistance": dfoc or 1750, "aperture": 60 if dfoc else 300,
                                                    "position": [540, 960, -1500], "poi": [540, 960, 0]}},
               {"id": "layer.timing", "params": {"layers": [name], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [name], "out": round(b, 4)}},
               {"id": "layer.timing", "params": {"layers": [name], "in": round(a, 4)}},
               {"id": "prop.setExpression", "params": {"layer": name, "path": "transform/poi", "expression": e + "[x,y,0]"}},
               {"id": "prop.setExpression", "params": {"layer": name, "path": "transform/position", "expression":
                   e + f"[x+d*({o1}),y+d*({o2}),d*({o3})]"}},
               # focus on the subject; rack in from soft over 10 frames (as P01's close-ups)
               {"id": "prop.setExpression", "params": {"layer": name, "path": "cameraOptions/focusDistance", "expression":
                   e + "var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);d*(1.6-0.6*q)"}}]
    cuts = ','.join(f"{sh[1]:.4f}" for sh in shots[1:])
    flash = ("// Base -0.3: the page is white now (light mode), so no lift (it was +0.6 for the dark page and blew the whites out); exposure flash on every cut (+0.5 over 3 frames).\n"
             f"var cuts=[{cuts}],f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.1;if(u>=0&&u<1)f=0.5*(1-u)*(1-u)}}-0.3+f")
    st += [{"id": "comp.settings", "params": {"comp": P02, "duration": round(END, 4)}},
           {"id": "layer.timing", "params": {"layers": ["room"], "out": round(END, 4)}}]
    st += [{"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression": flash}},
           {"id": "file.save", "params": {}}]
    path = os.path.join(tempfile.gettempdir(), "kin_p02.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if '"error' in r.stdout or r.returncode:
        sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    for sh in shots:
        print("  %-12s %.3f-%.3f s" % (sh[0], sh[1], sh[2]))


if __name__ == '__main__':
    main()
