"""The close-up cameras (matt): half yaw, half move, with the focus shifting through the shot.

The camera travels half of its point of interest's drift, so it both moves and turns toward it (all move was a flat
slide, all yaw was too much). Its focus distance, after the rack-in at the cut, breathes +-6% once over the shot, so
the plane of focus shifts across the photo. Built from the project file's expressions (the drifting ones; pushes and
the P02 pull-out don't match and are left) as live commands: tools/camera_yaw_live.json, sent over the control link
or run with File > Scripts > Run Script File.
Usage, from the project folder: py tools/camera_yaw.py kinahan-true-crime-16x9.ecproj
"""
import json
import re
import sys

DRIFT = re.compile(r'\b([xy])=(-?[\d.]+)\+\(-?[\d.]+\)\*[\d.]+\*([us])\b')
MOVE = 0.5      # share of the point of interest's drift the camera travels (0 = pure yaw, 1 = flat slide)
SHIFT = 0.06    # focus breathing, share of the focus distance

d = json.load(open(sys.argv[1], encoding='utf-8'))
steps = []
for cid, comp in d['items'].items():
    if comp['kind']['type'] != 'Comp':
        continue
    for layer in comp['kind']['layers']:
        if (layer.get('source') or {}).get('type') != 'Camera':
            continue
        groups = {g.get('match'): g for g in layer['props']['children']}
        tr = {p['match']: p for p in groups['transform']['children'] if p['node'] == 'Prop'}
        pos, poi = (tr.get('position') or {}).get('expr'), (tr.get('poi') or {}).get('expr')
        if not pos or not poi or 'yawing' in pos['text'] or not DRIFT.search(pos['text']) or not DRIFT.search(poi['text']):
            continue
        text = DRIFT.sub(lambda m: f'{m.group(0)}*{MOVE}', pos['text']).replace('drifting', f'moving {MOVE:g} of the way with (and yawing toward) its point of interest drifting', 1)
        steps.append({'id': 'prop.setExpression', 'params': {'comp': int(cid), 'layer': layer['id'], 'path': 'transform/position', 'expression': text}})
        fd = next((p for p in groups['cameraOptions']['children'] if p['match'] == 'focusDistance'), None)
        if fd and fd.get('expr'):
            body, last = fd['expr']['text'].rsplit(';', 1)
            text = (f'{body};var sh=Math.max(0,Math.min(1,(time-inPoint)/(outPoint-inPoint)));'
                    f'({last.strip()})*(1+{SHIFT}*Math.sin(6.2832*sh))')
            text = text.replace('\n', f'\n// + focus shifting +-{SHIFT:g} once over the shot (matt)\n', 1) if text.startswith('//') else text
            steps.append({'id': 'prop.setExpression', 'params': {'comp': int(cid), 'layer': layer['id'], 'path': 'cameraOptions/focusDistance', 'expression': text}})
json.dump(steps, open('tools/camera_yaw_live.json', 'w', encoding='utf-8'), indent=1)
print(len(steps), 'expressions')
