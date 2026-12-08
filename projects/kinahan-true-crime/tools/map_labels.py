"""Country name bars on the P11 map article panels (matt): a black bar in front of each panel's box, with the country
name in white, 3D, parented to the panel so it stands and turns with it.
    py tools/map_labels.py [port]
"""
import sys

sys.path.insert(0, __import__('os').path.dirname(__file__))
import make_map_scene as M  # noqa: E402
import make_map_articles as A  # noqa: E402

MAP = 283602
NAMES = {'ireland uk': 'IRELAND & UK', 'netherlands belgium': 'NETHERLANDS & BELGIUM', 'italy': 'ITALY', 'dubai': 'DUBAI'}
BAR_W, BAR_H, BAR_Y, BAR_Z = 780, 130, 905, -40      # in the panel's own px: centred low on the box, a little in front
TEXT = 76

if __name__ == '__main__':
    c = M.Live(int(sys.argv[1]) if len(sys.argv) > 1 else 9877)
    c('comp.open', {'comp': MAP})
    have = {l['name'] for l in c('comp.info', {'comp': MAP})['layers']}
    for g, *_ in A.GROUPS:
        panel = f'P11 articles {g}'
        info = next(l for l in c('comp.info', {'comp': MAP})['layers'] if l['name'] == panel)
        bar, txt = f'label bar {g}', f'label {g}'
        old = [n for n in (bar, txt) if n in have]
        if old:
            c('edit.clear', {'layers': old})
        # (no black bar: matt)
        c('layer.newText', {'text': NAMES[g], 'name': txt, 'font': 'Roboto', 'style': 'Bold', 'size': TEXT,
                            'fill': '#ffffff', 'justify': 'center', 'tracking': 40})
        for lay in (txt,):
            c('layer.arrange', {'layers': [lay], 'above': panel})
            c('layer.setSwitch', {'layers': [lay], 'switch': 'threeD', 'value': True})
            c('layer.setParent', {'layers': [lay], 'parent': panel, 'compensate': False})
            c('layer.timing', {'layers': [lay], 'out': info['out']})
            c('layer.timing', {'layers': [lay], 'in': info['in']})
            c('layer.timing', {'layers': [lay], 'out': info['out']})

        c('prop.set', {'layer': txt, 'path': 'transform/position', 'value': [A.PW / 2, BAR_Y + TEXT * 0.36, BAR_Z - 2]})
    print('ok')
