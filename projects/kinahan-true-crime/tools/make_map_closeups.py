"""P12 close-ups of the map articles (matt): after each country's panel rises on the map, the camera expo-zooms into
it and a flash transition cuts to a close-up precomp of that country's articles, as P09/P10: the screenshots as a 3D
wall on white paper, quick 17-frame close-ups on headline words (with P01's yellow highlight wiping on) and on faces
and photos, each with its own canted angle, drift and rack focus, P01's look flashing on each cut. Then the map picks
up the next country.

In the main comp P11 map is cut into four windows (one per country) with the close-ups between them, and a 16mm
Color Dodge transition (as the main comp's) on every cut into the close-ups.

  py tools/make_map_closeups.py [port]     # an EffectCraft opened with --control <port> (default 9877)
"""
import math
import sys

sys.path.insert(0, __import__('os').path.dirname(__file__))
import make_map_scene as M  # noqa: E402
import make_map_articles as A  # noqa: E402

HERE = M.HERE
MAIN, MAP = 1, 283602
CW, CH = 1920, 1080
SW, SH = 2160, 3000                 # screenshot size (unframed)
WALL_W = 1000                       # each article's width on the wall (world px)
CU = 17 / 30                        # each close-up, whole frames
YELLOW = '#ffe600'
PUSH = 0.45                         # the expo zoom into the panel before each cut, s
ANGLES = [(-16, 8, -3), (14, -10, 3), (-6, -18, 0), (18, 6, 4), (-20, -6, -3), (10, 12, 2)]
DIRS = [(1, 0), (-1, 0), (0.71, -0.71), (-0.71, 0.71), (0, 1), (0, -1)]
# per country: the wall (article, x, y, z) and the close-ups: (article, centre in its px, width in its px that fills
# the frame, highlight rect in its px [x0, y0, x1, y1] or None)
SETS = {
    'ireland uk': {
        'wall': [('irishtimes_regency', -560, 0, 0), ('irishtimes_feud_timeline', 560, 0, 60),
                 ('nca_kavanagh_21y', -560, 1420, -50), ('journal_kavanagh_byrne', 560, 1420, 40)],
        'close': [('irishtimes_regency', (1030, 470), 1400, (830, 380, 1300, 470)),        # assault rifle
                  ('irishtimes_feud_timeline', (966, 1080), 460, None),                    # Gary Hutch's face
                  ('nca_kavanagh_21y', (740, 780), 1250, (480, 735, 990, 825)),           # Kinahan crime group
                  ('journal_kavanagh_byrne', (390, 450), 520, None)]},                     # Kavanagh's face
    'netherlands belgium': {
        'wall': [('dutchnews_amsterdam_arrests', -560, 0, 0), ('irishtimes_supercartel_life', 560, 0, 60),
                 ('irishtimes_kingpin_belgium', 0, 1420, -40)],
        'close': [('irishtimes_supercartel_life', (900, 440), 1350, (290, 372, 880, 462)),  # Daniel Kinahan
                  ('irishtimes_supercartel_life', (675, 1110), 620, None),                 # Taghi's face
                  ('dutchnews_amsterdam_arrests', (900, 380), 1500, (555, 340, 880, 428)),  # Amsterdam
                  ('irishtimes_kingpin_belgium', (930, 400), 1500, (1255, 352, 1800, 447))]},  # EUR100m fortune
    'italy': {
        'wall': [('ansa_imperiale_dubai', -560, 0, 0), ('occrp_imperiale', 560, 0, 60)],
        'close': [('ansa_imperiale_dubai', (700, 545), 1150, (610, 545, 1240, 640)),       # arrested in Dubai
                  ('ansa_imperiale_dubai', (696, 1050), 800, None),                        # the cash and the cuffs
                  ('occrp_imperiale', (990, 375), 1100, (915, 330, 1281, 420)),            # Van Gogh
                  ('occrp_imperiale', (990, 1290), 900, None)]},                           # the stolen painting
    'dubai': {
        'wall': [('irishtimes_arrest', -560, 0, 0), ('national_arrest', 560, 0, 60),
                 ('bellingcat_visas', -560, 1420, -50), ('irishtimes_palm_jumeirah', 560, 1420, 40)],
        'close': [('irishtimes_arrest', (1056, 420), 1500, None),                          # arrested in Dubai
                  ('irishtimes_arrest', (720, 1060), 760, None),                           # his face
                  ('bellingcat_visas', (1332, 108), 1500, None),                           # Welcome to Dubai
                  ('national_arrest', (900, 450), 560, None)]},                            # his face, the cap
}


def off(yaw, pit):
    y, p = math.radians(yaw), math.radians(pit)
    return math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)


def closeup_comp(c, gname):
    """Build (or rebuild) 'P12 <country> close-ups'. Returns its duration."""
    S = SETS[gname]
    name = f'P12 {gname} close-ups'
    dur = round(CU * len(S['close']), 4)
    sc = WALL_W / SW
    arts = sorted({k for k, *_ in S['wall']})
    info = c('comp.info', {'comp': name}, True)
    if info is None:
        c('comp.new', {'name': name, 'width': CW, 'height': CH, 'frameRate': 30, 'duration': dur,
                       'background': [1, 1, 1], 'open': True})
    else:
        c('comp.open', {'comp': name})
        old = [l['id'] for l in c('comp.info', {'comp': name})['layers']]
        if old:
            c('edit.clear', {'layers': old})
        c('comp.settings', {'comp': name, 'duration': dur})
    for k in arts:
        item = f'art_{k}.png'
        if not c('project.usage', {'items': [item]}, True):
            c('file.import', {'paths': [f'{HERE}/clippings/articles/{k}.png']})
            c('project.rename', {'item': f'{k}.png', 'name': item})
    c('comp.open', {'comp': name})
    c('layer.newSolid', {'name': 'paper', 'color': '#ffffff', 'width': CW, 'height': CH})
    c('prop.set', {'layer': 'paper', 'path': 'transform/scale', 'value': [800, 800]})
    wall = {}
    for k, x, y, z in S['wall']:
        item = f'art_{k}.png'
        c('layer.addItem', {'item': item})
        c('layer.arrange', {'layers': [item], 'to': 'front'})
        c('layer.setSwitch', {'layers': [item], 'switch': 'threeD', 'value': True})
        c('layer.timing', {'layers': [item], 'out': dur})
        c('prop.set', {'layer': item, 'path': 'transform/position', 'value': [x, y, z]})
        c('prop.set', {'layer': item, 'path': 'transform/scale', 'value': [sc * 100] * 3})
        wall[k] = (x, y, z)

    def world(k, px, py):
        x, y, z = wall[k]
        return x + (px - SW / 2) * sc, y + (py - SH / 2) * sc, z
    t = 0.0
    cuts = []
    for i, (k, (px, py), dw, hl) in enumerate(S['close']):
        wx, wy, z = world(k, px, py)
        d = 1500 * dw * sc / CW
        yaw, pit, roll = ANGLES[i % len(ANGLES)]
        dx, dy = DIRS[i % len(DIRS)]
        v = 0.12 * d
        ox, oy, oz = off(yaw, pit)
        cam = f'cu{i + 1:02d}_{k}'
        e = (f'// {k} close-up: own canted angle, depth of field, drifting ({dx},{dy}) (matt)\n'
             f'var u=(time-inPoint)-0.5*(outPoint-inPoint),d={d:.1f},x={wx:.1f}+({dx})*{v:.1f}*u,y={wy:.1f}+({dy})*{v:.1f}*u,z={z};')
        c('layer.newCamera', {'name': cam, 'type': 'twoNode', 'zoom': 1500, 'dof': True, 'focusDistance': 1000,
                              'aperture': 110, 'position': [0, 0, -1500], 'poi': [0, 0, 0]})
        c('layer.arrange', {'layers': [cam], 'to': 'front'})
        c('layer.timing', {'layers': [cam], 'in': 0})
        c('layer.timing', {'layers': [cam], 'out': round(min(t + CU, dur), 4)})
        c('layer.timing', {'layers': [cam], 'in': round(t, 4)})
        c('prop.setExpression', {'layer': cam, 'path': 'transform/poi', 'expression': e + '[x,y,z]'})
        c('prop.setExpression', {'layer': cam, 'path': 'transform/position', 'expression':
          e + f'[x+d*({ox:.4f}),y+d*({oy:.4f}),z+d*({oz:.4f})]'})
        c('prop.setExpression', {'layer': cam, 'path': 'transform/rotation', 'expression': e + f'{roll}'})
        c('prop.setExpression', {'layer': cam, 'path': 'cameraOptions/focusDistance', 'expression':
          e + 'var r=Math.min(0.333,0.75*(outPoint-inPoint)),q=Math.min(1,(time-inPoint)/r);q=1-Math.pow(1-q,3);d*(1.6-0.6*q)'})
        if hl:
            x0, y0, x1, y1 = hl
            hw, hh = round((x1 - x0) * sc), round((y1 - y0) * sc)
            lx, ly, _ = world(k, x0, (y0 + y1) / 2)
            hn = f'highlight {i + 1:02d}'
            c('layer.newSolid', {'name': hn, 'color': YELLOW, 'width': hw, 'height': hh})
            c('layer.arrange', {'layers': [hn], 'above': f'art_{k}.png'})
            c('layer.setSwitch', {'layers': [hn], 'switch': 'threeD', 'value': True})
            c('layer.setBlendMode', {'layers': [hn], 'mode': 'Multiply'})
            c('prop.set', {'layer': hn, 'path': 'transform/anchor', 'value': [0, hh / 2, 0]})
            c('prop.set', {'layer': hn, 'path': 'transform/position', 'value': [round(lx, 1), round(ly, 1), z - 1]})
            c('prop.setExpression', {'layer': hn, 'path': 'transform/scale', 'expression':
              f'// highlight wiping on over the words as its close-up starts (matt)\n'
              f'var u=Math.max(0,Math.min(1,(time-{t + 0.05:.3f})/0.3)),e=1-Math.pow(2,-8*u);[100*e,100,100]'})
        if i:
            cuts.append(round(t, 4))
        t += CU
    # P01's look, its exposure flashing on every cut
    c('comp.open', {'comp': 3589})
    c('edit.copy', {'layers': ['look']})
    c('comp.open', {'comp': name})
    c('edit.paste', {})
    c('layer.arrange', {'layers': ['look'], 'to': 'front'})
    c('layer.timing', {'layers': ['look'], 'out': dur})
    c('prop.setExpression', {'layer': 'look', 'path': 'effects/#1/master/exposure', 'expression':
      '// Base -0.4 (P01 look), exposure flash on every camera cut (+0.35 over 2 frames).\n'
      f'var cuts={cuts},f=0;for(var i=0;i<cuts.length;i++){{var u=(time-cuts[i])/0.067;if(u>=0&&u<1)f=0.35*(1-u)*(1-u)}}-0.4+f'})
    return dur


def main(c, wire_only=False):
    durs = {g: (round(CU * len(SETS[g]['close']), 4) if wire_only else closeup_comp(c, g)) for g, *_ in A.GROUPS}
    # the main comp: P11 map in four windows, a close-up precomp after each, a flash on each cut into them
    c('comp.open', {'comp': MAIN})
    m = c('comp.info', {'comp': MAIN})
    mp = next(l for l in m['layers'] if l['name'] == 'P11 map')
    t0 = mp['start']
    old_end = m['duration']
    old = [l['id'] for l in m['layers'] if l['name'].startswith(('P11 map ', 'P12 ', 'map transition '))]
    if old:
        c('edit.clear', {'layers': old})
    t = t0
    tr_src = ['transition_9', 'transition_8']
    for k, ((g, *_), (a, _, b)) in enumerate(zip(A.GROUPS, A.TIMES)):
        lay = 'P11 map' if k == 0 else f'P11 map {k + 1}'
        if k:
            c('layer.addItem', {'item': 'P11 map', 'time': t - a})
            new = next(l for l in c('comp.info', {'comp': MAIN})['layers'] if l['name'].startswith('P11 map') and l['id'] != mp['id'] and abs(l['start'] - (t - a)) < 2e-3)
            if new['name'] != lay:
                c('layer.rename', {'layer': new['id'], 'name': lay})
            c('layer.arrange', {'layers': [lay], 'above': 'P11 map'})
        c('layer.timing', {'layers': [lay], 'start': round(t - a, 4)})
        c('layer.timing', {'layers': [lay], 'out': round(t + (b - a), 4)})
        c('layer.timing', {'layers': [lay], 'in': round(t, 4)})
        c('layer.timing', {'layers': [lay], 'out': round(t + (b - a), 4)})
        t += b - a
        cu = f'P12 {g} close-ups'
        c('layer.addItem', {'item': cu, 'time': round(t, 4)})
        c('layer.arrange', {'layers': [cu], 'above': 'P11 map'})
        c('layer.timing', {'layers': [cu], 'out': round(t + durs[g], 4)})
        # the flash into the close-ups: a copy of the main comp's 16mm transition, timed as theirs round a cut
        src = tr_src[k % 2]
        c('edit.duplicate', {'layers': [src]})
        dup = max((l for l in c('comp.info', {'comp': MAIN})['layers'] if l['name'].startswith(src) and l['name'] != src),
                  key=lambda l: l['id'])
        tn = f'map transition {k + 1}'
        c('layer.rename', {'layer': dup['id'], 'name': tn})
        c('layer.timing', {'layers': [tn], 'delta': round((t - 0.433) - dup['start'], 4)})
        c('layer.arrange', {'layers': [tn], 'to': 'front'})
        c('layer.arrange', {'layers': [tn], 'above': cu})
        t += durs[g]
    end = round(t, 4)
    longest = [l['name'] for l in m['layers'] if abs(l['out'] - old_end) < 1e-3 and not l['name'].startswith(('P11', 'P12', 'P10'))]
    c('comp.settings', {'comp': MAIN, 'duration': end})
    if longest:
        c('layer.timing', {'layers': longest, 'out': end})
    return end


def rebuild(c, groups):
    for g in groups:
        closeup_comp(c, g)


if __name__ == '__main__':
    if sys.argv[1:2] == ['comps']:
        rebuild(M.Live(9877), sys.argv[2:])
        raise SystemExit
    args = [a for a in sys.argv[1:] if a != 'wire']
    print(main(M.Live(int(args[0]) if args else 9877), wire_only='wire' in sys.argv))
