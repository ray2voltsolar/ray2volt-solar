"""Shared command line for the scene files: from runner import run; run(globals())"""
import argparse
import json

from lib import *


def run(g):
    scenes = {k[3:].replace('_', '-'): v for k, v in g.items() if k.startswith('sc_')}
    ap = argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--w', type=int, default=640)
    ap.add_argument('--h', type=int, default=480)
    ap.add_argument('--s', type=int, default=16)
    ap.add_argument('--out', default=TMP)
    ap.add_argument('--tag', default='')
    ap.add_argument('--orbit', type=int, default=0, help='render this many frames all the way round')
    ap.add_argument('--every', type=int, default=1, help='with --orbit, render only every nth frame')
    o = ap.parse_args()
    if o.name == 'list':
        return print(*scenes)
    reset()
    size = bpy.context.scene.render             # labels are projected with the shape of the final picture
    size.resolution_x, size.resolution_y = o.w, o.h
    scenes[o.name]()
    size.resolution_x, size.resolution_y = o.w, o.h
    bpy.context.view_layer.update()
    x = EXPOSURE.get('v', -.3)
    p = os.path.join(o.out, o.name + o.tag)
    if o.orbit:
        os.makedirs(p, exist_ok=True)
        for i in range(0, o.orbit, o.every):
            q = os.path.join(p, '%02d.png' % i)
            if not os.path.exists(q):
                orbit_aim(o.w, o.h, 360 * i / o.orbit)
                render(q, o.w, o.h, o.s, x)
        return
    if FRAME:
        aim(o.w, o.h)
    json.dump(project(), open(p + '.json', 'w'))
    render(p + '.png', o.w, o.h, o.s, x)
