"""P11 map, one camera per country (matt): no cut to the articles. The country's camera does its expo zoom onto the
map, then, as the articles rise, tilts up and pulls out a little onto the standing panel: its position and point of
interest blend from the map framing to the panel framing (smooth in-out), focus following the distance between them.
The separate article cameras are removed, and the cut lifts of the bulge and streak keep only the real cuts.
    py tools/map_continuous.py [port]
"""
import math
import sys

sys.path.insert(0, __import__('os').path.dirname(__file__))
import make_map_scene as M  # noqa: E402
import make_map_articles as A  # noqa: E402

MAP = 283602
MOVE = 1.0           # seconds the tilt-up onto the panel takes, from when the panel appears
PUSH = 0.45          # matt: an expo zoom into the panel over the last this-many seconds, into the flash cut
CW, CH = 1920, 1080


def vec(v):
    return '[' + ','.join(f'{c:.1f}' for c in v) + ']'


def main(c):
    c('comp.open', {'comp': MAP})
    names = {l['name']: l for l in c('comp.info', {'comp': MAP})['layers']}
    gone = [names[f'cam articles {g}']['id'] for g, *_ in A.GROUPS if f'cam articles {g}' in names]
    if gone:
        c('edit.clear', {'layers': gone})
    a = math.radians(A.STAND_X)
    for k, ((mname, tgt, (tw, th), _, _, _), (gname, garts, ctr, sc, _, _), (t0, t1, t2)) in \
            enumerate(zip(M.SHOTS, A.GROUPS, A.TIMES)):
        # the map framing (as tools/make_map_scene.py): expo zoom from 3x onto the country
        mx, my = M.world(tgt)
        near_a = max(M.ZOOM * tw * 1.35 / CW, M.ZOOM * th * 1.25 / CH)
        sa = 1 if k % 2 == 0 else -1
        da = (0.32 * sa, 0.46, -0.83)
        # the panel framing (as tools/make_map_articles.py stand_panels): aimed low on the standing panel
        L = A.layout(len(garts))
        px, py = M.world(ctr)
        h = (L['box_bottom'] - A.PH / 2) * sc * A.AIM
        poi_b = (px, py - h * math.cos(a), A.PANEL_Z - h * math.sin(a))
        near_b = M.ZOOM * A.PW * sc * A.FRAME_MARGIN / CW
        sb = 1 if k % 2 else -1
        db = (0.12 * sb, 0.86, -0.50)
        head = (f'// {gname}: expo zoom onto the map, then (no cut) tilts up and pulls out onto the standing articles (matt)\n'
                f'var a={t1 - t0:.3f},s=time-inPoint,uA=Math.max(0,Math.min(1,s/a)),eA=1-Math.pow(2,-9*uA),'
                f'dA={near_a:.1f}*(3-2*eA)*(1-0.05*uA),'
                f'uB=Math.max(0,Math.min(1,(s-a)/{t2 - t1:.3f})),'
                f'vZ=Math.max(0,Math.min(1,(s-{t2 - t0 - PUSH:.3f})/{PUSH})),zZ=(Math.pow(2,10*vZ)-1)/1023,'
                f'dB={near_b:.1f}*(1-0.04*uB)*(1-0.75*zZ),'
                f'w=Math.max(0,Math.min(1,(s-a)/{MOVE})),w2=w*w*w*(w*(w*6-15)+10);'
                f'var pA=[{mx:.1f},{my:.1f},0],pB={vec(poi_b)},'
                f'cA=[pA[0]+dA*({da[0]}),pA[1]+dA*({da[1]}),dA*({da[2]})],'
                f'cB=[pB[0]+dB*({db[0]}),pB[1]+dB*({db[1]}),pB[2]+dB*({db[2]})],'
                f'P=[pA[0]+(pB[0]-pA[0])*w2,pA[1]+(pB[1]-pA[1])*w2,pA[2]+(pB[2]-pA[2])*w2],'
                f'Q=[cA[0]+(cB[0]-cA[0])*w2,cA[1]+(cB[1]-cA[1])*w2,cA[2]+(cB[2]-cA[2])*w2];')
        for path, e in {'transform/poi': head + 'P',
                        'transform/position': head + 'Q',
                        'transform/rotation': head + f'({-6 * sa}+{3 * sa}*eA)*(1-w2)+(({3 * sb})-({2 * sb})*uB)*w2',
                        'cameraOptions/focusDistance': head + 'Math.sqrt(Math.pow(Q[0]-P[0],2)+Math.pow(Q[1]-P[1],2)+Math.pow(Q[2]-P[2],2))'}.items():
            c('prop.setExpression', {'layer': mname, 'path': path, 'expression': e})
        c('layer.timing', {'layers': [mname], 'out': t2})
        c('layer.timing', {'layers': [mname], 'in': t0})
        c('layer.timing', {'layers': [mname], 'out': t2})
    cuts = '[' + ','.join(str(t0) for t0, _, _ in A.TIMES) + ']'
    c('prop.setExpression', {'layer': 'lens bulge', 'path': 'effects/#1/fieldOfView', 'expression':
      '// barrel bulge: the map bows out as the camera moves over it, a touch more at each expo cut (matt)\n'
      f'var cuts={cuts},f=0;for(var i=0;i<cuts.length;i++){{var d=(time-cuts[i])/0.4;if(d>0)f=Math.max(f,Math.exp(-d*d));}}\n42+14*f'})
    c('prop.setExpression', {'layer': 'highlight flare', 'path': 'effects/#1/intensity', 'expression':
      '// streak strength: subtle, a lift at each expo cut (matt)\n'
      f'var cuts={cuts},f=0;for(var i=0;i<cuts.length;i++){{var d=(time-cuts[i])/0.3;if(d>0)f=Math.max(f,Math.exp(-d*d));}}\n0.55+0.5*f'})
    return c('expr.errors', {'comp': MAP})['count']


if __name__ == '__main__':
    print(main(M.Live(int(sys.argv[1]) if len(sys.argv) > 1 else 9877)))
