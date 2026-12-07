"""P11 map (matt): the dark P08 look, white borders, red cross-hatched countries, a black bar across the top, the map
canted in 3D. Four expo cuts, each an expo zoom: Ireland and England, Belgium, Italy, Dubai.

Built from a duplicate of P08 (its bg, grid, halation, LCD, look and light leak), with the tree taken out and the map
(tools/make_map.py) put in, then added to the end of the main comp, which grows by the scene's length.

  py tools/make_map_scene.py live [port]     # an EffectCraft opened with --control <port> (default 9877) on the project
"""
import json
import os
import socket
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/')
P08, MAIN, NAME = 244999, 1, 'P11 map'
LAYOUT = json.load(open(f'{HERE}/media/map/map_layout.json', encoding='utf-8'))
MW, MH = LAYOUT['size']
C = LAYOUT['centres_px']
ORIGIN = (540, 960)            # P08's world centre: the map's centre sits here
ZOOM = 1500
# shot: name, target (map px), target width / height to fit (map px), in, out, hatches revealed (key, at s)
SHOTS = [('map_ireland_england', ((C['ireland'][0] + C['uk'][0]) / 2 + 60, (C['ireland'][1] + C['uk'][1]) / 2), (1000, 820), 0.0, 2.2,
          [('ireland', 0.35), ('uk', 0.55)]),
         ('map_belgium', ((C['belgium'][0] + C['netherlands'][0]) / 2, (C['belgium'][1] + C['netherlands'][1]) / 2), (720, 560), 2.2, 3.6, [('belgium', 2.3), ('netherlands', 2.45)]),
         ('map_italy', (C['italy'][0] - 40, C['italy'][1] - 60), (900, 1050), 3.6, 5.0, [('italy', 3.7)]),
         ('map_dubai', tuple(LAYOUT['dubai_px']), (760, 560), 5.0, 6.6, [('uae', 5.1)])]
DUR = SHOTS[-1][4]
HATCHES = ['ireland', 'uk', 'netherlands', 'belgium', 'italy', 'uae']
TREE = ['MTK logo', 'P08 card christy_jr', 'border christy_jr', 'P08 card daniel', 'border daniel', 'P08 card christy',
        'border christy', 'line christy_jr', 'line daniel', 'line bar', 'line dad', 'cam_push', 'cu_christy', 'cu_daniel',
        'cu_christy_jr']


def world(p):
    return (ORIGIN[0] + p[0] - MW / 2, ORIGIN[1] + p[1] - MH / 2)


def scene(cw, ch, comp):
    """Steps that fill the duplicated P08 (`comp`, open) with the map."""
    st = [{'id': 'edit.clear', 'params': {'layers': [n]}, 'optional': True} for n in TREE]
    st += [{'id': 'comp.settings', 'params': {'comp': comp, 'duration': DUR}},
           {'id': 'file.import', 'params': {'paths': [f'{HERE}/media/map/map_outlines.png'] + [f'{HERE}/media/map/hatch_{k}.png' for k in HATCHES]}}]
    # the bg and grid (further back) grown to cover the wide, canted views
    st += [{'id': 'prop.set', 'params': {'layer': 'bg', 'path': 'transform/scale', 'value': [1400, 1400, 100]}},
           {'id': 'prop.set', 'params': {'layer': 'bg', 'path': 'transform/position', 'value': [ORIGIN[0], ORIGIN[1], 1200]}},
           {'id': 'prop.set', 'params': {'layer': 'grid', 'path': 'transform/scale', 'value': [700, 700, 100]}},
           {'id': 'prop.set', 'params': {'layer': 'grid', 'path': 'transform/position', 'value': [ORIGIN[0], ORIGIN[1], 600]}}]
    # map layers, 3D, flat on z = 0 (hatches a hair in front), above the grid
    for i, item in enumerate(['map_outlines.png'] + [f'hatch_{k}.png' for k in HATCHES]):
        z = -2 if i else 0
        st += [{'id': 'layer.addItem', 'params': {'item': item}},
               {'id': 'layer.arrange', 'params': {'layers': [item], 'above': 'grid'}},
               {'id': 'layer.setSwitch', 'params': {'layers': [item], 'switch': 'threeD', 'value': True}},
               {'id': 'prop.set', 'params': {'layer': item, 'path': 'transform/position', 'value': [ORIGIN[0], ORIGIN[1], z]}},
               {'id': 'layer.timing', 'params': {'layers': [item], 'out': DUR}}]
    for name, _, _, _, _, reveal in SHOTS:
        for key, at in reveal:
            st.append({'id': 'prop.setExpression', 'params': {'layer': f'hatch_{key}.png', 'path': 'transform/opacity', 'expression':
                       f'// {key} cross-hatch: in over 0.25 s at {at} s, then stays (matt)\n'
                       f'var u=Math.max(0,Math.min(1,(time-{at})/0.25));100*(1-Math.pow(1-u,3))'}})
    # one camera per shot, canted (looking up the map from the south, rolled), each an expo zoom in from 3x out
    for k, (name, tgt, (tw, th), tin, tout, _) in enumerate(SHOTS):
        x, y = world(tgt)
        near = max(ZOOM * tw * 1.35 / cw, ZOOM * th * 1.25 / ch)
        sx = 1 if k % 2 == 0 else -1
        vx, vy, vz = 0.32 * sx, 0.46, -0.83          # from the target toward the camera: south, to one side, up
        head = (f'// {name}: expo cut, expo zoom in from 3x to {near:.0f} (fits {tw}x{th} map px), canted 3D view (matt)\n'
                f'var u=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint))),e=1-Math.pow(2,-9*u),'
                f'd={near:.1f}*(3-2*e)*(1-0.05*u);')
        st += [{'id': 'layer.newCamera', 'params': {'name': name, 'type': 'twoNode', 'zoom': ZOOM, 'dof': True,
                                                    'focusDistance': near, 'aperture': 70, 'blurLevel': 100}},
               {'id': 'layer.arrange', 'params': {'layers': [name], 'to': 'front'}},
               {'id': 'layer.timing', 'params': {'layers': [name], 'in': tin}},
               {'id': 'layer.timing', 'params': {'layers': [name], 'out': tout}},
               {'id': 'prop.set', 'params': {'layer': name, 'path': 'transform/poi', 'value': [x, y, 0]}},
               {'id': 'prop.setExpression', 'params': {'layer': name, 'path': 'transform/position', 'expression':
                head + f'[{x:.1f}+d*({vx}),{y:.1f}+d*({vy}),d*({vz})]'}},
               {'id': 'prop.setExpression', 'params': {'layer': name, 'path': 'transform/rotation', 'expression':
                head + f'{-6 * sx}+{3 * sx}*e'}},
               {'id': 'prop.setExpression', 'params': {'layer': name, 'path': 'cameraOptions/focusDistance', 'expression': head + 'd'}}]
    # (no black bar across the top: matt)
    return st


class Live:
    def __init__(self, port=9877):
        s = socket.create_connection(('127.0.0.1', port), timeout=600)
        self.f = s.makefile('rw', encoding='utf-8')

    def __call__(self, cid, params, optional=False):
        self.f.write(json.dumps({'id': 1, 'method': 'engine.execute', 'params': {'id': cid, 'params': params}}) + '\n')
        self.f.flush()
        r = json.loads(self.f.readline())
        if 'error' in r and not optional:
            raise SystemExit(f'{cid} {json.dumps(params)[:200]}: {r["error"]}')
        return r.get('result')


def build(call):
    dup = call('project.duplicate', {'items': [P08]})['items'][0]
    call('project.rename', {'item': dup, 'name': NAME})
    call('comp.open', {'comp': dup})
    info = call('comp.info', {'comp': dup})
    cw, ch = info['width'], info['height']
    for st in scene(cw, ch, dup):
        call(st['id'], st['params'], st.get('optional', False))
    keep = [l['name'] for l in call('comp.info', {'comp': dup})['layers'] if l['out'] < DUR - 1e-3 and not l['name'].startswith('map_')]
    if keep:
        call('layer.timing', {'layers': keep, 'out': DUR})
    # the main comp: the map after the last beat, the comp and its full-length layers grown to fit
    call('comp.open', {'comp': MAIN})
    m = call('comp.info', {'comp': MAIN})
    end = m['duration']
    longest = [l['name'] for l in m['layers'] if abs(l['out'] - end) < 1e-3]
    call('comp.settings', {'comp': MAIN, 'duration': end + DUR})
    if longest:
        call('layer.timing', {'layers': longest, 'out': end + DUR})
    call('layer.addItem', {'item': NAME, 'time': end})
    last = [l for l in call('comp.info', {'comp': MAIN})['layers'] if l['name'] == NAME][0]
    call('layer.arrange', {'layers': [last['id']], 'above': 'P10 christy jr'})
    return dup, cw, ch, end


if __name__ == '__main__':
    print(build(Live(int(sys.argv[2]) if len(sys.argv) > 2 else 9877)))
