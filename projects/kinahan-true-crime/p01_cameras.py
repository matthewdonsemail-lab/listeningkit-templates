"""P01 "article christy": the camera cuts over the headline match cuts, rebuilt live in the open EffectCraft window.

    python projects/kinahan-true-crime/p01_cameras.py slower     # 13 shots, 3 frames each (current)
    python projects/kinahan-true-crime/p01_cameras.py fast       # 19 shots, 2 frames each (the version matt approved)

Deletes every cam* layer in comp 3589 except cam_face and every s##_ camera, makes one two-node camera per shot
(own angle, tilt, distance, drifting right), and resets the exposure flash on the `look` layer so it fires on each
cut. Saves the project. Talks to EffectCraft over the bridge on port 9877. See PRECOMPS.md.
"""
import json, math, os, subprocess, sys, tempfile

E = "C:/Users/0/effectcraft/target/release/effectcraft-cli.exe"
BRIDGE = "9877"
COMP = 3589
F = 1 / 30

# framing per article and shot type: (poi x, poi y, camera distance, drift px/s)
FR = {'it': {'wide': (1040, 1500, 2700, 300), 'title': (1160, 1030, 2950, 300),
             'christy': (357, 960, 430, 900), 'kinahan': (699, 960, 430, 900)},
      'bc': {'wide': (965, 1830, 2300, 300), 'title': (960, 1158, 2400, 300),
             'christy': (357, 960, 430, 900), 'kinahan': (699, 960, 430, 900)}}
# close-ups on each headline's own title words (comp coords measured from a straight-on render; distance sized so
# the word fits the frame): (poi x, poi y, distance, drift px/s)
WORDS = {'visa': (296, 1064, 300, 80), 'cancelled': (616, 1064, 520, 80),             # Bellingcat 19 Sept
         'criminal': (385, 1070, 470, 80), 'charges': (738, 1070, 430, 80),          # Irish Times 22 Sept
         'living': (310, 1070, 330, 80), 'iran': (645, 1070, 300, 80),               # Irish Times 24 Sept
         # depth-of-field close-ups on his face in the article photo: steeper angle + wide aperture so the page falls
         # out of focus around the face. (24 Sept's photo is Jim O'Callaghan, so no face shot there.)
         'facebc': (540, 2060, 650, 30), 'face22': (700, 1580, 420, 30),
         # eyeline close-ups for the end montage: centred between his eyes, distances set so the eyes sit the same
         # width apart on screen (~495 px) in both photos, so each cut matches on the eyes
         'eyesbc': (554, 2004, 700, 40), 'eyes22': (722, 1600, 290, 40),
         # extra photos of Christy Sr (clippings/christy_raw, media/christy_*.jpg), each on its own 3D layer at
         # PH_X to the side so the highlight bar and the paper never overlap it. Eye centre in comp coords
         # (image px - image centre + (PH_X, 960)); distance for the same ~495 px eye spacing on screen.
         'eyesc03': (6722, 710, 288, 40), 'eyesc04': (6546, 844, 420, 40), 'eyesc16': (6492, 867, 455, 40)}
PH_X = 6540  # comp x of the extra photo layers (6000 to the right of the page)
PHOTOS = {'c03': 'christy_c03_conference.jpg', 'c04': 'christy_c04_tie.jpg', 'c16': 'christy_c16_looking.jpg'}
# photo layer scale about its centre (eye points and distances scale with it, so the framing doesn't change; it
# doesn't help with edges either: c04's camera was moved in to 420 instead, since his eyes sit near its top edge)
PH_S = 1.0
for _k in ('eyesc03', 'eyesc04', 'eyesc16'):
    _x, _y, _d, _v = WORDS[_k]
    WORDS[_k] = (round(PH_X + PH_S * (_x - PH_X)), round(960 + PH_S * (_y - 960)), round(PH_S * _d), _v)
# drift directions for the title-word close-ups, cycled: right, up-left, down, left, up-right, down-left
DIRS = [(1, 0), (-0.71, -0.71), (0, 1), (-1, 0), (0.71, -0.71), (-0.71, 0.71)]
# (yaw, pitch, roll) per camera, cycled
A = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2), (-12, -8, -2), (6, 16, 1),
     (-18, 4, 3), (16, -14, -4)]
# headlines: hl1 it0924 0-6f, hl2 bc0919 6-12f, hl3 it0922 12-18f, hl4 it0924 18-24f, hl5 bc0919 24-30f,
# hl6 it0922 30f to the face cut. Per-article shot lists; each article's 6 frames split evenly across its shots.
PACES = {
    'fast': {'plan': [('it', ['christy', 'title', 'wide']), ('bc', ['wide', 'kinahan', 'title']),
                      ('it', ['title', 'wide', 'christy']), ('it', ['kinahan', 'wide', 'title']),
                      ('bc', ['title', 'christy', 'wide'])],
             # last article: cut on the spoken words, CHRISTY 1.017 s, KINAHAN 1.263 s
             'last': [(1.0, 1.067, 'wide'), (1.067, 1.133, 'title'), (1.133, 1.267, 'christy'),
                      (1.267, 49 * F, 'kinahan_hold')]},
    'slower': {'plan': [('it', ['christy', 'title']), ('bc', ['wide', 'kinahan']), ('it', ['title', 'christy']),
                        ('it', ['kinahan', 'wide']), ('bc', ['title', 'christy'])],
               'last': [(1.0, 1.133, 'title'), (1.133, 1.267, 'christy'), (1.267, 49 * F, 'kinahan_hold')]},
    'slowest': {'plan': [('it', ['christy']), ('bc', ['title']), ('it', ['kinahan']), ('it', ['title']),
                         ('bc', ['christy'])],
                'last': [(1.0, 1.267, 'christy'), (1.267, 49 * F, 'kinahan_hold')]},
    # Fast -> slow -> fast. Wide and title shots are the long, slow ones; 2-frame word close-ups are the quick
    # transitions between them. Headlines are retimed to fit. (headline 1-6, framing, frames); the last runs to the face cut.
    # optional 4th value: drift px/s override (the slow middle drifts at 120 instead of 300)
    'curve': {'seq': [(1, 'christy', 2), (1, 'kinahan', 2),
                      (2, 'christy', 2), (2, 'wide', 9, 120),
                      (3, 'title', 11, 120),
                      (4, 'kinahan', 2),
                      (5, 'christy', 2),
                      (6, 'christy', 2), (6, 'title', 4), (6, 'christy', 2), (6, 'kinahan', 2), (6, 'wide', 2),
                      (6, 'kinahan_hold', None)]},
    # Off the audio (matt: "go off the audio, make it longer"): the wide and title shots hold about a second each
    # and barely drift (40 px/s); 2-frame word close-ups between them. Fast start, long slow middle, faster end.
    # The face cut moves to frame 'face' and the whole precomp gets longer.
    # End (matt: "eyeline cuts of the shifting depth of field close-up of the subject's face"): no headline shots,
    # just eye-matched close-ups on his face, alternating the two photos (duplicate headline layers hl7+), each
    # with the face depth of field, rack focus and its own drift, speeding up into the face cut.
    'long': {'face': 254,
             'seq': [(1, 'christy', 2), (1, 'kinahan', 2),
                     (2, 'christy', 2), (2, 'wide', 24, 40), (2, 'facebc', 16), (2, 'visa', 12), (2, 'cancelled', 14),
                     (3, 'kinahan', 2), (3, 'title', 24, 40), (3, 'face22', 16), (3, 'criminal', 12), (3, 'charges', 14),
                     (4, 'christy', 2), (4, 'wide', 20, 40), (4, 'living', 10), (4, 'iran', 14),
                     (5, 'kinahan', 2), (5, 'title', 14, 60),
                     # matt: "get some other shots of Christy" -> three more photos (c03, c04, c16) in the eyeline cuts
                     (6, 'eyes22', 8), ('c04', 'eyesc04', 7), (7, 'eyesbc', 6), ('c16', 'eyesc16', 6),
                     (8, 'eyes22', 5), ('c03', 'eyesc03', 4), (9, 'eyesbc', 4), ('c04', 'eyesc04', 3),
                     (10, 'eyes22', 3), ('c16', 'eyesc16', 2), (11, 'eyesbc', 2), ('c03', 'eyesc03', 2)]},
}
HL = ['hl1_it0924', 'hl2_bc0919', 'hl3_it0922', 'hl4_it0924', 'hl5_bc0919', 'hl6_it0922']
# extra headline layers for the end montage: duplicates of a base page, made fresh on every run
BASE = {'it0924': 'hl1_it0924', 'bc0919': 'hl2_bc0919', 'it0922': 'hl3_it0922'}
HL += ['hl7_bc0919', 'hl8_it0922', 'hl9_bc0919', 'hl10_it0922', 'hl11_bc0919', 'hl12_it0922', 'hl13_bc0919',
       'hl14_it0922', 'hl15_bc0919']
FACE_F = 49  # default frame of the cut to his face (1.633 s); a pace can move it with 'face'
FACE_TAIL = 2.4 - 49 * F  # how long the precomp runs after the face cut
FACE_LEN = 3.1  # cam_face / article layer length


def face_f(pace):
    return PACES[pace].get('face', FACE_F)


def hl_timing(pace):
    """Headline layer (in, out) per pace, {index: (in, out)}: hl1-6 6 frames each by default, or fitted to the shot
    sequence. The last headline used runs to the face cut."""
    if 'seq' not in PACES[pace]:
        return {i + 1: (6 * i * F, (6 * i + 6) * F if i < 5 else face_f(pace) * F) for i in range(6)}
    f, span = 0, {}
    seq = PACES[pace]['seq']
    for h, _, n, *_ in seq:
        n = n or 0
        if isinstance(h, int):
            a = span.get(h, (f, f))[0]
            span[h] = (a, f + n)
        f += n
    last = seq[-1][0]  # runs to the face cut only if it's the final shot
    return {h: (a * F, (b if h != last else face_f(pace)) * F) for h, (a, b) in span.items()}


def off(yaw, pit, d):
    y, p = math.radians(yaw), math.radians(pit)
    return round(d * math.sin(y) * math.cos(p), 1), round(d * math.sin(p), 1), round(-d * math.cos(y) * math.cos(p), 1)


def shots_for(pace):
    cfg, shots = PACES[pace], []
    if 'seq' in cfg:
        f = 0
        for h, t, n, *dv in cfg['seq']:
            art = 'ph' if isinstance(h, str) else HL[h - 1].split('_')[1][:2]
            b = face_f(pace) * F if n is None else (f + n) * F
            shots.append((art, f * F, b, t + (f'@{dv[0]}' if dv else ''), h))
            f += n or 0
        return shots
    for i, (art, types) in enumerate(cfg['plan']):
        n = 6 // len(types)
        for j, t in enumerate(types):
            f0 = 6 * i + n * j
            shots.append((art, f0 * F, (f0 + n) * F, t, None))
    shots += [('it', a, b, t, None) for a, b, t in cfg['last']]
    return shots


def cli(*args):
    return subprocess.run([E, *args, '--bridge', BRIDGE, '--json'], capture_output=True, text=True, encoding='utf-8')


def main():
    pace = sys.argv[1] if len(sys.argv) > 1 else 'slower'
    shots = shots_for(pace)
    info = json.loads(cli('exec', 'comp.info', json.dumps({'comp': COMP})).stdout)
    old = [l['name'] for l in info['layers'] if l['type'] == 'Camera' and l['name'] != 'cam_face']
    old += [l['name'] for l in info['layers'] if (l['name'].startswith('hl') and l['name'] not in HL[:6])
            or l['name'].startswith('ph')]
    hi = next(l['index'] for l in info['layers'] if l['name'] == 'highlight')
    hi -= sum(1 for l in info['layers'] if l['name'] in old and l['index'] < hi)
    st = [{"id": "comp.open", "params": {"comp": COMP}}, {"id": "edit.clear", "params": {"layers": old}}]
    spans = hl_timing(pace)
    for h in sorted(spans):
        if h > 6:  # end-montage page: a fresh duplicate of its base headline
            name, base = HL[h - 1], BASE[HL[h - 1].split('_')[1]]
            st += [{"id": "edit.duplicate", "params": {"layers": [base]}},
                   {"id": "layer.rename", "params": {"layer": base + " 2", "name": name}}]
    for h, (a, b) in sorted(spans.items()):
        name = HL[h - 1]
        st += [{"id": "layer.timing", "params": {"layers": [name], "in": 0}},
               {"id": "layer.timing", "params": {"layers": [name], "out": round(b, 4)}},
               {"id": "layer.timing", "params": {"layers": [name], "in": round(a, 4)}}]
    cut = face_f(pace) * F
    st += [{"id": "comp.settings", "params": {"comp": COMP, "duration": round(cut + FACE_TAIL, 4)}},
           {"id": "layer.timing", "params": {"layers": ["paper", "highlight"], "out": round(cut, 4)}},
           # paper (static white backing) has no motion blur: its sub-frame samples caught the previous camera at
           # each cut onto a photo and painted white over it
           {"id": "layer.setSwitch", "params": {"layers": ["paper"], "switch": "motionBlur", "value": False}},
           {"id": "layer.timing", "params": {"layers": ["look"], "out": round(cut + FACE_TAIL + 0.6, 4)}},
           {"id": "layer.timing", "params": {"layers": ["cam_face", "article"], "in": 0}},
           {"id": "layer.timing", "params": {"layers": ["cam_face", "article"], "out": round(cut + FACE_LEN, 4)}},
           {"id": "layer.timing", "params": {"layers": ["cam_face", "article"], "in": round(cut, 4)}}]
    wi = 0
    for k, (art, a, b, t, h) in enumerate(shots):
        if isinstance(h, str):  # an extra photo: a fresh 3D layer of it for just this shot
            item, ln = PHOTOS[h], f"ph{k + 1:02d}_{h}"
            st += [{"id": "layer.addItem", "params": {"item": item, "index": hi + 1, "position": [PH_X, 960],
                                                       "in": round(max(0, a - F), 4), "out": round(b + F, 4)}},
                   # one frame of handle each side: the cut frame's motion-blur samples reach past the shot, and
                   # without the photo there they came out white. Nothing else sits at PH_X, so it never shows.
                   {"id": "layer.rename", "params": {"layer": item, "name": ln}},
                   {"id": "layer.setSwitch", "params": {"layers": [ln], "switch": "threeD", "value": True}},
                   # motion blur off on the photos: its sub-frame samples reach across the cut into the other camera and
                   # came out as white frames on the photo shots (the slow eye drift doesn't need it)
                   {"id": "layer.setSwitch", "params": {"layers": [ln], "switch": "motionBlur", "value": False}},
                   {"id": "prop.set", "params": {"layer": ln, "path": "transform/scale",
                                                 "value": [PH_S * 100, PH_S * 100, 100]}}]
        yaw, pit, roll = A[k % len(A)]
        t, _, dv = t.partition('@')
        hold = t.endswith('_hold'); t = t.replace('_hold', '')
        cx, cy, d, v = FR[art][t] if t in FR.get(art, {}) else WORDS[t]
        v = int(dv) if dv else v
        # faces and title-word close-ups share the depth-of-field look matt approved on the faces: steeper angle,
        # wide aperture, focus on the subject so the page falls out of focus around it
        # (the CHRISTY / KINAHAN highlighted-name close-ups get the same look, matt 2026-11-30)
        text = (t in WORDS and not t.startswith('face')) or t in ('christy', 'kinahan')
        face = t in WORDS or text
        if face:
            yaw, pit = max(-24, min(24, yaw * 1.5)) or 20, pit * 0.5
        ox, oy, oz = off(yaw, pit, d)
        if hold:
            e = (f"// {t.upper()} close-up held to the face cut: slides in at the close-up speed, eases out and stops on the word.\n"
                 f"var k={v}/120,x={cx}-110+120*(1-Math.exp(-k*(time-inPoint)));")
        elif text:
            # word close-ups (title words and the highlighted name): each drifts its own way
            # (right, up-left, down, left, up-right, down-left)
            dx, dy = DIRS[wi % len(DIRS)]; wi += 1
            e = (f"// {art} {t}: own angle and distance, drifting ({dx},{dy}) at {v} px/s, centred on the word mid-shot.\n"
                 f"var u=(time-inPoint)-0.5*(outPoint-inPoint),x={cx}+({dx})*{v}*u,y={cy}+({dy})*{v}*u;")
        else:
            e = (f"// {art} {t}: own angle and distance, drifting right at {v} px/s, centred on its subject mid-shot.\n"
                 f"var x={cx}-0.5*{v}*(outPoint-inPoint)+{v}*(time-inPoint);")
        if 'y=' not in e:
            e += f"var y={cy};"
        n = f"s{k + 1:02d}_{art}_{t}"
        st += [{"id": "layer.newCamera", "params": {"name": n, "type": "twoNode", "zoom": 1500, "dof": True,
                                                     "focusDistance": d, "aperture": 300 if face else 70,
                                                     "position": [cx, cy, -d], "poi": [cx, cy, 0]}},
               {"id": "layer.timing", "params": {"layers": [n], "in": round(a, 4)}},
               {"id": "layer.timing", "params": {"layers": [n], "out": round(b, 4)}},
               {"id": "layer.timing", "params": {"layers": [n], "in": round(a, 4)}},
               {"id": "prop.set", "params": {"layer": n, "path": "transform/rotation", "value": roll}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/poi", "expression": e + f"[x,y,0]"}},
               {"id": "prop.setExpression", "params": {"layer": n, "path": "transform/position", "expression":
                   e + f"// yaw {yaw:.0f}, pitch {pit:.0f}, distance {d}\n[x+({ox}),y+({oy}),{oz}]"}}]
        if text:
            # rack focus: starts soft (focus 60% past the word) and pulls into focus on it over 10 frames, or over
            # 3/4 of the shot when the shot is shorter (the 2-frame name cuts)
            st.append({"id": "prop.setExpression", "params": {"layer": n, "path": "cameraOptions/focusDistance", "expression":
                f"// Rack focus onto the word: soft at the cut, sharp by 10 frames in (or 3/4 of a short shot).\n"
                f"var r=Math.min(0.333,0.75*(outPoint-inPoint)),p=Math.min(1,(time-inPoint)/r);p=1-Math.pow(1-p,3);{d}*(1.6-0.6*p)"}})
    cuts = ','.join(f"{s[1]:.4f}" for s in shots[1:])
    flash = ("// Base -0.4, exposure flash on every camera cut (+0.35 over 2 frames) and on the face cut (+1.0 in 0.2 s).\n"
             f"var cuts=[{cuts}],f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.067;if(u>=0&&u<1)f=0.35*(1-u)*(1-u)}}\n"
             f"var cut={cut:.4f};if(time>=cut&&time<cut+0.2){{var u=(time-cut)/0.2;f=1.0*(1-u)*(1-u)}}-0.4+f")
    st += [{"id": "prop.setExpression", "params": {"layer": "look", "path": "effects/#1/master/exposure", "expression": flash}},
           {"id": "file.save", "params": {}}]
    path = os.path.join(tempfile.gettempdir(), f"kin_p01_{pace}.json")
    json.dump(st, open(path, 'w'))
    r = cli('run', '--commands', path)
    if '"error' in r.stdout or r.returncode:
        sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    print(f"{pace}: {len(shots)} shots, deleted {len(old)} old cameras")
    for art, a, b, t, _ in shots:
        print(f"  {a:.3f}-{b:.3f}  {round((b - a) * 30)}f  {art} {t}")


if __name__ == '__main__':
    main()
