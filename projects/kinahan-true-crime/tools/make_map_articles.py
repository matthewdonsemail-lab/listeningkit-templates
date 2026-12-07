"""P11 map article panels (matt): for each country, a precomp panel like the tree's cards: a grey gradient box with a
square white border; the country's articles slide up out of its bottom edge (clipped by the box) and fade in, splayed
at angles, with a grey fade over their tops. In P11 map each panel hovers in 3D over its country, and the scene cuts
between a map zoom on the country and an expo zoom onto its panel.

  py tools/make_map_articles.py [port]      # an EffectCraft opened with --control <port> (default 9877)
Run after tools/make_map_scene.py has made P11 map.
"""
import json
import sys

sys.path.insert(0, __import__('os').path.dirname(__file__))
import make_map_scene as M  # noqa: E402

HERE = M.HERE
PW, PH, B = 1080, 1080, 10                    # panel: square, clear; the box's white border
GAP = 30                                      # box padding round the documents' row
DOC_W = {4: 640, 3: 640, 2: 640}              # document width by how many there are
STEP = 14                                     # shuffled stack: each document this far right of the one before, px
OVERLAP = 0.7                                 # how much each document overlaps the next (share of its width): a shuffled stack
FAN = 4                                       # Z rotation step between documents, degrees, even about the middle one
STAND = 0                                     # documents finish facing straight on (X rotation 0); they rise from 90 (flat)
FRONT = 0.62                                  # the box's front fade covers its bottom (1 - FRONT) share
BOX = 700                                     # the box: square
SINK = 0.5                                    # the documents' bottoms sit this far down into the box (share of it)
FRAMED = '_framed'                            # the screenshots with a white outline (tools/frame_articles.py)
SRC_W, SRC_H = 2240, 3080                     # framed screenshot size
GREY_TOP, GREY_BOT = [0.46, 0.46, 0.47, 1], [0.17, 0.17, 0.175, 1]
PANEL_DUR = 2.0
PAPER = 0.75                                # page white after toning (the scene's glows start above it)
LIFT = -300                                   # how far the panel hovers above the map (toward the camera)
C = M.C
# group: articles, panel centre on the map (map px), panel scale in the world, article width in the panel, top y
GROUPS = [
    ('ireland uk', ['irishtimes_regency', 'irishtimes_feud_timeline', 'nca_kavanagh_21y', 'journal_kavanagh_byrne'],
     ((C['ireland'][0] + C['uk'][0]) / 2 + 60, (C['ireland'][1] + C['uk'][1]) / 2), 0.96, 300, 170),
    ('netherlands belgium', ['dutchnews_amsterdam_arrests', 'irishtimes_supercartel_life', 'irishtimes_kingpin_belgium'],
     ((C['belgium'][0] + C['netherlands'][0]) / 2, (C['belgium'][1] + C['netherlands'][1]) / 2), 0.66, 380, 160),
    ('italy', ['ansa_imperiale_dubai', 'occrp_imperiale'], (C['italy'][0] - 40, C['italy'][1] - 60), 0.84, 480, 330),
    ('dubai', ['irishtimes_arrest', 'national_arrest', 'bellingcat_visas', 'irishtimes_palm_jumeirah'],
     tuple(M.LAYOUT['dubai_px']), 0.72, 300, 170),
]
# matt: each panel stands at its country's north edge (behind it as the camera sees it), not on top of it:
# how far north of the centre its base goes, map px
NORTH = {'ireland uk': 470, 'netherlands belgium': 300, 'italy': 560, 'dubai': 200}
GROUPS = [(g, arts, (ctr[0], ctr[1] - NORTH[g]), sc, aw, top) for g, arts, ctr, sc, aw, top in GROUPS]
# the scene: (map camera, in, out), then (panel group, in, out), per country
TIMES = [(0.0, 1.6, 3.4), (3.4, 4.6, 6.2), (6.2, 7.4, 9.0), (9.0, 10.2, 12.0)]
DUR = TIMES[-1][2]
CUTS = sorted({t for a, b, _ in TIMES for t in (a, b)})
REVEAL = {'ireland': 0.3, 'uk': 0.5, 'belgium': 3.5, 'netherlands': 3.65, 'italy': 6.3, 'uae': 9.1}
MAP_CAMS = ['map_ireland_england', 'map_belgium', 'map_italy', 'map_dubai']


def layout(n):
    """The panel's layout for n documents, centred as one group: the documents stand on the box's top edge,
    overlapping, in front of it."""
    import math
    aw = DOC_W[n]
    ah = SRC_H * aw / SRC_W
    step = STEP
    row = aw + step * (n - 1)
    box_w, box_h = BOX, BOX
    sink = box_h - B                                           # the documents' bottoms sit on the box's bottom
    up = ah * math.cos(math.radians(STAND)) - sink             # the documents' height above the box, standing
    top = (PH - (up + box_h)) / 2
    box_top = top + up
    return dict(aw=aw, ah=ah, step=step, row=row, box_w=box_w, box_h=box_h, box_top=box_top, sink=sink,
                box_bottom=box_top + box_h, bx0=(PW - box_w) / 2)


def panel(name, arts, aw=None, top=None):
    """A clear square panel, everything centred: a grey box with a square white border; in front of it the
    documents, 3D, anchored at their bottom edge on the box's top edge, overlapping, rise on X from flat to standing
    (leaning back STAND degrees) as they fade up, staggered."""
    n = len(arts)
    L = layout(n)
    aw, s = L['aw'], L['aw'] / SRC_W
    box_top, bx0, box_w, box_h = L['box_top'], L['bx0'], L['box_w'], L['box_h']
    box_bottom = box_top + box_h
    st = [{'id': 'comp.new', 'params': {'name': name, 'width': PW, 'height': PH, 'frameRate': 30, 'duration': PANEL_DUR}}]
    # back to front: the box (grey gradient) and its top border (the opening, behind the documents)
    st += [{'id': 'layer.newSolid', 'params': {'name': 'box', 'color': '#777777', 'width': round(box_w), 'height': round(box_h)}},
           {'id': 'layer.arrange', 'params': {'layers': ['box'], 'to': 'front'}},
           {'id': 'prop.set', 'params': {'layer': 'box', 'path': 'transform/position', 'value': [PW / 2, box_top + box_h / 2]}},
           {'id': 'effect.apply', 'params': {'effect': 'Gradient Ramp', 'layers': ['box']}},
           {'id': 'prop.set', 'params': {'layer': 'box', 'path': 'effects/#1/startColor', 'value': GREY_TOP}},
           {'id': 'prop.set', 'params': {'layer': 'box', 'path': 'effects/#1/endColor', 'value': GREY_BOT}}]
    borders = (('border top', box_w, B, PW / 2, box_top + B / 2), ('border bottom', box_w, B, PW / 2, box_bottom - B / 2),
               ('border left', B, box_h, bx0 + B / 2, box_top + box_h / 2),
               ('border right', B, box_h, bx0 + box_w - B / 2, box_top + box_h / 2))

    def border(nm, w, h, x, y):
        return [{'id': 'layer.newSolid', 'params': {'name': nm, 'color': '#ffffff', 'width': round(w), 'height': round(h)}},
                {'id': 'layer.arrange', 'params': {'layers': [nm], 'to': 'front'}},
                {'id': 'prop.set', 'params': {'layer': nm, 'path': 'transform/position', 'value': [x, y]}}]
    for b in borders:                     # all the border behind the documents, so it never cuts across them
        st += border(*b)
    # the documents: a shuffled stack, evenly overlapping, each turned FAN degrees from the next about the middle one
    x0 = PW / 2 - L['row'] / 2 + aw / 2
    lays = []
    for i, a in enumerate(arts):
        x = x0 + L['step'] * i
        rz = (i - (n - 1) / 2) * FAN
        t0 = 0.12 + 0.16 * i
        lay = f'{a}{FRAMED}.png'
        lays.append(lay)
        st += [{'id': 'layer.addItem', 'params': {'item': lay}},
               {'id': 'layer.arrange', 'params': {'layers': [lay], 'to': 'front'}},
               {'id': 'layer.setSwitch', 'params': {'layers': [lay], 'switch': 'threeD', 'value': True}},
               {'id': 'prop.set', 'params': {'layer': lay, 'path': 'transform/anchor', 'value': [SRC_W / 2, SRC_H, 0]}},
               {'id': 'prop.set', 'params': {'layer': lay, 'path': 'transform/position', 'value': [round(x, 1), round(box_top + L['sink'], 1), -2 * i]}},
               {'id': 'prop.set', 'params': {'layer': lay, 'path': 'transform/scale', 'value': [s * 100, s * 100, 100]}},
               {'id': 'prop.set', 'params': {'layer': lay, 'path': 'transform/rotation', 'value': rz}},
               {'id': 'prop.setExpression', 'params': {'layer': lay, 'path': 'transform/position', 'expression':
                f'// {a}: slides straight up out of the box into place, expo ease-out, from {t0:.2f} s (matt)\n'
                f"var u=Math.max(0,Math.min(1,(time-{t0:.2f})/0.7)),e=1-Math.pow(2,-10*u);[value[0],value[1]+{round(L['ah'] + 40)}*(1-e)+4*Math.cos(time*{2.1 + 0.37 * i:.2f}+{1.3 * i + 0.4:.2f}),value[2]]"}},
               {'id': 'prop.setExpression', 'params': {'layer': lay, 'path': 'transform/rotation', 'expression':
                f'// {a}: a slight cosine wiggle about its own angle (matt)\nvalue+1.2*Math.cos(time*{(2.1 + 0.37 * i) * 1.15:.2f}+{(1.3 * i + 0.4) * 1.7:.2f})'}}]
        # the page toned down to a paper grey, under the scene's glow thresholds (on the page, so the border stays white)
        st += [{'id': 'effect.apply', 'params': {'effect': 'Levels', 'layers': [lay]}},
               {'id': 'prop.set', 'params': {'layer': lay, 'path': 'effects/#1/outWhite', 'value': PAPER}}]
        # a hard shadow (no softness), down-right (matt); distance in the page's own px, about 14 px in the panel
        st += [{'id': 'effect.apply', 'params': {'effect': 'Drop Shadow', 'layers': [lay]}}] + \
              [{'id': 'prop.set', 'params': {'layer': lay, 'path': f'effects/#2/{k}', 'value': v}}
               for k, v in (('opacity', 75), ('distance', 50), ('softness', 0), ('direction', 135))]
    # the box's front over the documents: its grey gradient, clear at the opening, solid from half way down
    bw, bh = round(box_w - 2 * B), round(box_h - B)          # inside the border, so the border shows round it
    st += [{'id': 'layer.newSolid', 'params': {'name': 'box front', 'color': '#777777', 'width': bw, 'height': bh}},
           {'id': 'layer.arrange', 'params': {'layers': ['box front'], 'to': 'front'}},
           {'id': 'prop.set', 'params': {'layer': 'box front', 'path': 'transform/position', 'value': [PW / 2, box_top + bh / 2]}},
           {'id': 'effect.apply', 'params': {'effect': 'Gradient Ramp', 'layers': ['box front']}},
           {'id': 'prop.set', 'params': {'layer': 'box front', 'path': 'effects/#1/startColor', 'value': GREY_TOP}},
           {'id': 'prop.set', 'params': {'layer': 'box front', 'path': 'effects/#1/endColor', 'value': GREY_BOT}},
           {'id': 'layer.addMask', 'params': {'layer': 'box front', 'shape': 'rect', 'rect': [-bw, round(bh * FRONT), 3 * bw, 2 * bh]}},
           {'id': 'prop.set', 'params': {'layer': 'box front', 'path': 'masks/mask/feather', 'value': [0, 50]}}]
    # the documents are clipped at the box's bottom edge (a matte over everything above it)
    st += [{'id': 'layer.newSolid', 'params': {'name': 'doc matte', 'color': '#ffffff', 'width': PW, 'height': round(box_bottom - B)}},
           {'id': 'prop.set', 'params': {'layer': 'doc matte', 'path': 'transform/position', 'value': [PW / 2, (box_bottom - B) / 2]}},
           {'id': 'layer.arrange', 'params': {'layers': ['doc matte'], 'to': 'front'}},
           {'id': 'layer.setTrackMatte', 'params': {'layers': lays, 'matte': 'doc matte', 'kind': 'alpha'}}]
    return st


def camera_expressions(k, gname, x, y, sc, cw):
    """The panel camera's position, roll and focus: an expo zoom from 2.2x onto the hovering panel."""
    near = M.ZOOM * PW * sc * 1.25 / cw          # margin for the bulge layer's zoom
    sx = 1 if k % 2 else -1
    vx, vy, vz = 0.14 * sx, 0.22, -0.965
    head = (f'// {gname} articles: expo cut, expo zoom in from 2.2x to {near:.0f} onto the hovering panel (matt)\n'
            f'var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),e=1-Math.pow(2,-9*u),'
            f'd={near:.1f}*(2.2-1.2*e)*(1-0.04*u);')
    return near, {'transform/position': head + f'[{x:.1f}+d*({vx}),{y:.1f}+d*({vy}),{LIFT}+d*({vz})]',
                  'transform/rotation': head + f'({3 * sx})-({2 * sx})*e',
                  'cameraOptions/focusDistance': head + 'd'}


def rebuild_panels(call, cw, map_comp):
    """Empty each panel precomp, size it, fill it again; re-centre its layer and camera in P11 map."""
    have = {i.get('name') for i in (call('project.items', {}) or {}).get('items', [])} if False else set()
    arts = sorted({a for g in GROUPS for a in g[1]})
    call('file.import', {'paths': [f'{HERE}/clippings/articles/{a}{FRAMED}.png' for a in arts if f'{a}{FRAMED}.png' not in have]})
    for gname, garts, _, _, aw, _ in GROUPS:
        name = f'P11 articles {gname}'
        info = call('comp.info', {'comp': name})
        call('comp.open', {'comp': name})
        call('edit.clear', {'layers': [l['id'] for l in info['layers']]})
        call('comp.settings', {'comp': name, 'width': PW, 'height': PH})
        for st in panel(name, garts)[1:]:
            call(st['id'], st['params'])
    call('comp.open', {'comp': map_comp})
    for k, (gname, _, ctr, sc, _, _) in enumerate(GROUPS):
        x, y = M.world(ctr)
        call('prop.set', {'layer': f'P11 articles {gname}', 'path': 'transform/anchor', 'value': [PW / 2, PH / 2, 0]})
        _, ex = camera_expressions(k, gname, x, y, sc, cw)
        for path, e in ex.items():
            call('prop.setExpression', {'layer': f'cam articles {gname}', 'path': path, 'expression': e})


def build(call, cw, ch, map_comp, main=M.MAIN):
    arts = sorted({a for g in GROUPS for a in g[1]})
    call('file.import', {'paths': [f'{HERE}/clippings/articles/{a}.png' for a in arts]})
    for gname, garts, _, _, aw, top in GROUPS:
        for st in panel(f'P11 articles {gname}', garts, aw, top):
            call(st['id'], st['params'])
    call('comp.open', {'comp': map_comp})
    old = call('comp.info', {'comp': map_comp})['duration']
    call('comp.settings', {'comp': map_comp, 'duration': DUR})
    full = [l['name'] for l in call('comp.info', {'comp': map_comp})['layers'] if abs(l['out'] - old) < 1e-3]
    call('layer.timing', {'layers': full, 'out': DUR})
    # map cameras retimed
    for cam, (a, b, _) in zip(MAP_CAMS, TIMES):
        call('layer.timing', {'layers': [cam], 'out': DUR})
        call('layer.timing', {'layers': [cam], 'in': a})
        call('layer.timing', {'layers': [cam], 'out': b})
    for key, at in REVEAL.items():
        call('prop.setExpression', {'layer': f'hatch_{key}.png', 'path': 'transform/opacity', 'expression':
             f'// {key} cross-hatch: in over 0.25 s at {at} s, then stays (matt)\n'
             f'var u=Math.max(0,Math.min(1,(time-{at})/0.25));100*(1-Math.pow(1-u,3))'})
    cuts = json.dumps(CUTS)
    call('prop.setExpression', {'layer': 'lens bulge', 'path': 'effects/#1/fieldOfView', 'expression':
         '// barrel bulge: the map bows out as the camera moves over it, a touch more at each expo cut (matt)\n'
         f'var cuts={cuts},f=0;for(var i=0;i<cuts.length;i++){{var d=(time-cuts[i])/0.4;if(d>0)f=Math.max(f,Math.exp(-d*d));}}\n42+14*f'})
    call('prop.setExpression', {'layer': 'highlight flare', 'path': 'effects/#1/intensity', 'expression':
         '// streak strength: subtle, a lift at each expo cut (matt)\n'
         f'var cuts={cuts},f=0;for(var i=0;i<cuts.length;i++){{var d=(time-cuts[i])/0.3;if(d>0)f=Math.max(f,Math.exp(-d*d));}}\n0.55+0.5*f'})
    # panels hovering over their countries, and a camera onto each
    for k, ((gname, _, ctr, sc, _, _), (_, pin, pout)) in enumerate(zip(GROUPS, TIMES)):
        name = f'P11 articles {gname}'
        x, y = M.world(ctr)
        call('layer.addItem', {'item': name, 'time': pin})
        call('layer.arrange', {'layers': [name], 'above': 'hatch_uae.png'})
        call('layer.setSwitch', {'layers': [name], 'switch': 'threeD', 'value': True})
        call('prop.set', {'layer': name, 'path': 'transform/position', 'value': [x, y, LIFT]})
        call('prop.set', {'layer': name, 'path': 'transform/scale', 'value': [sc * 100, sc * 100, 100]})
        call('layer.timing', {'layers': [name], 'out': pout})
        cam = f'cam articles {gname}'
        near, ex = camera_expressions(k, gname, x, y, sc, cw)
        for st in [{'id': 'layer.newCamera', 'params': {'name': cam, 'type': 'twoNode', 'zoom': M.ZOOM, 'dof': True,
                                                         'focusDistance': near, 'aperture': 90, 'blurLevel': 100}},
                   {'id': 'layer.arrange', 'params': {'layers': [cam], 'to': 'front'}},
                   {'id': 'layer.timing', 'params': {'layers': [cam], 'in': pin}},
                   {'id': 'layer.timing', 'params': {'layers': [cam], 'out': pout}},
                   {'id': 'prop.set', 'params': {'layer': cam, 'path': 'transform/poi', 'value': [x, y, LIFT]}}] + \
                  [{'id': 'prop.setExpression', 'params': {'layer': cam, 'path': p, 'expression': e}} for p, e in ex.items()]:
            call(st['id'], st['params'])
    # the main comp grows by what the scene grew by
    call('comp.open', {'comp': main})
    m = call('comp.info', {'comp': main})
    end = m['duration']
    grow = DUR - old
    longest = [l['name'] for l in m['layers'] if abs(l['out'] - end) < 1e-3]
    call('comp.settings', {'comp': main, 'duration': end + grow})
    call('layer.timing', {'layers': longest, 'out': end + grow})
    return end + grow





# Standing panels (matt): anchored at their bottom edge on the country, rotated up off the map (X), turned a little (Y)
STAND_X, STAND_Y = 65, 10
PANEL_Z = -50           # matt: the panels' base a little off the map, toward the camera
AIM = 0.75              # how far up the panel the camera aims, from the box's bottom (1 = the panel's centre)
FRAME_MARGIN = 2.6      # camera distance: the panel's width times this fits the frame


def stand_panels(call, cw, map_comp):
    import math
    call('comp.open', {'comp': map_comp})
    a = math.radians(STAND_X)
    have = {l['name'] for l in call('comp.info', {'comp': map_comp})['layers']}
    for k, (gname, garts, ctr, sc, _, _) in enumerate(GROUPS):
        name, cam = f'P11 articles {gname}', f'cam articles {gname}'
        x, y = M.world(ctr)
        sy = -STAND_Y if k % 2 else STAND_Y
        L = layout(len(garts))
        call('prop.set', {'layer': name, 'path': 'transform/anchor', 'value': [PW / 2, L['box_bottom'], 0]})
        call('prop.set', {'layer': name, 'path': 'transform/position', 'value': [x, y, PANEL_Z]})
        call('prop.set', {'layer': name, 'path': 'transform/rotationX', 'value': STAND_X})
        call('prop.set', {'layer': name, 'path': 'transform/rotationY', 'value': sy})
        # aim a little below the panel's centre, so the name bar in front of the box stays in frame
        h = (L['box_bottom'] - PH / 2) * sc * AIM
        cx, cy, cz = x, y - h * math.cos(a), PANEL_Z - h * math.sin(a)
        near = M.ZOOM * PW * sc * FRAME_MARGIN / cw
        sx = 1 if k % 2 else -1
        vx, vy, vz = 0.12 * sx, 0.86, -0.50       # toward the camera: along the panel's face normal, a touch to the side
        head = (f'// {gname} articles: expo cut, expo zoom in from 2.2x to {near:.0f} onto the standing panel (matt)\n'
                f'var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),e=1-Math.pow(2,-9*u),'
                f'd={near:.1f}*(2.2-1.2*e)*(1-0.04*u);')
        if cam not in have:          # the panel cameras are gone once tools/map_continuous.py has run
            continue
        call('prop.set', {'layer': cam, 'path': 'transform/poi', 'value': [cx, cy, cz]})
        for path, e in {'transform/position': head + f'[{cx:.1f}+d*({vx}),{cy:.1f}+d*({vy}),{cz:.1f}+d*({vz})]',
                        'transform/rotation': head + f'({3 * sx})-({2 * sx})*e',
                        'cameraOptions/focusDistance': head + 'd'}.items():
            call('prop.setExpression', {'layer': cam, 'path': path, 'expression': e})


if __name__ == '__main__':
    # py tools/make_map_articles.py build|panels|stand [port]
    c = M.Live(int(sys.argv[2]) if len(sys.argv) > 2 else 9877)
    {'build': lambda: print(build(c, 1920, 1080, 283602)), 'panels': lambda: rebuild_panels(c, 1920, 283602),
     'stand': lambda: stand_panels(c, 1920, 283602)}[sys.argv[1]]()
