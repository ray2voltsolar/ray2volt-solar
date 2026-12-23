"""The power-flow stage behind energy-flow.js: one dark wall that carries the equipment, panels above it, the grid
beside it and the load seen through an opening. `./r3d.sh stage.py stage-home-noon --w 700 --h 700`

The wall is dark and plain on purpose, so the lines of light the page draws over it are the brightest thing
in the picture. Every corner of a line is an anchor (solar.0, solar.1 ...); `stage.py assets` cuts the
pictures and prints the anchors for energy-flow.js.
"""
from gear import STEEL, area, conduit, inverter
from homes import hills
from lib import *

W, H, DP = 7.2, 3.62, 5.0
V = 2.62                         # the height of the main line of equipment
XI, XB, XM = 1.35, 3.62, 5.72    # inverter, main board, net meter
DARK = lambda: plain('#24292F', .55, .1)
SKIN = lambda: plain('#ECEEEE', .32, 0, coat=.4)
PIPE = lambda: plain('#4A5159', .5, .3)


def route(name, *pts):
    for i, p in enumerate(pts):
        anchor('%s.%d' % (name, i), *p)


def panels(x, y, z, cols, rows, tilt, s=1.0, legs=True):
    """An array of modules at any scale; s below 1 makes a big plant of it."""
    g, t = GALV(), math.radians(tilt)
    ux, uy = Vector((1, 0, 0)), Vector((0, math.cos(t), math.sin(t)))
    uz, me = ux.cross(uy), module_mesh()
    R = Matrix((ux, uy, uz)).transposed()
    pw, pl, o = (PW + .022) * s, (PL + .022) * s, Vector((x, y, z))
    for i in range(cols):
        for j in range(rows):
            m = D.objects.new('module', me)
            j_ = random.uniform(-.0015, .0015)
            m.matrix_world = Matrix.Translation(o + ux * (i + .5) * pw + uy * (j + .5) * pl) @ (R @ Matrix.Rotation(j_, 3, 'X')).to_4x4() @ Matrix.Scale(s, 4)
            link(m)
    X, L = cols * pw, rows * pl
    for j in range(rows):
        for q in (.22, .78):
            a = o + uy * (j + q) * pl - uz * .05
            bar(a, a + ux * X, .05, g, .06)
    if legs:
        for i in range(4):
            u = .3 + (X - .6) * i / 3
            for q in (.12, .88):
                a = o + ux * u + uy * L * q - uz * .1
                bar((a.x, a.y, T0), a, .07, g)
                box(a.x - .15, a.y - .15, T0, .3, .3, .16, concrete(), .01)
            bar(o + ux * u + uy * .1 - uz * .09, o + ux * u + uy * (L - .1) - uz * .09, .06, g, .08)
    return lambda u, v: tuple(o + ux * u + uy * v + uz * .05), X, L


T0 = .2 + H + .16


def cladding(color):
    """Dark vertical boards with a soft sheen: quiet, but clearly a real wall."""
    return metal_sheet(color, .5, .30, 'x', .012, .25)


def board(f, u, v, w=.72, h=.92):
    """The main distribution board, its door glazed over two rows of breakers."""
    f.box(u, v, w, h, .02, .17, SKIN(), .02)
    f.box(u + .015, v + .015, w - .03, h - .03, .192, .014, SKIN(), .008)
    a, b, c, e = u + w * .13, v + h * .22, w * .74, h * .56
    f.box(a, b, c, e, .206, .006, plain('#1B2025', .4), .01)
    for r in range(2):
        y = b + e * (.12 + r * .46)
        f.box(a + .03, y - .012, c - .06, e * .36, .212, .004, plain('#59616A', .5, .4), 0)
        for i in range(7):
            x = a + .04 + i * (c - .08) / 7
            f.box(x, y, (c - .08) / 7 - .008, e * .32, .216, .02, WHITE(), .003)
            f.box(x + .015, y + e * .13, (c - .08) / 7 - .038, e * .10, .236, .014, plain('#2B3036', .5) if i or r else plain('#A6372D', .45), .003)
    quad([f.at(a, b, .262), f.at(a + c, b, .262), f.at(a + c, b + e, .262), f.at(a, b + e, .262)], clear_glass())
    f.box(u + w - .06, v + h * .46, .022, .09, .206, .014, BLACK(), .004)


def meter(f, u, v, w=.62, h=.86):
    """The two-way meter: a pale body, a deep glass front and a wide lit display."""
    f.box(u, v, w, h, .02, .12, SKIN(), .03)
    f.box(u + .05, v + h * .27, w - .1, h * .65, .14, .085, plain('#1B2026', .35), .03)
    f.box(u + .10, v + h * .56, w - .2, h * .26, .225, .004, plain('#0C1012', .2), .004)
    f.box(u + .115, v + h * .575, w - .23, h * .23, .2295, .001, glow('#A9C7B4', .55), 0)
    text('18.88', h * .15, plain('#1C2A22', .6), f.at(u + w * .5, v + h * .655, .2312), (math.pi / 2, 0, f.rot), .0004)
    for i in range(2):
        f.box(u + w * (.34 + .24 * i), v + h * .43, .05, .05, .225, .012, plain('#808890', .4), .012)
    f.box(u + .06, v + .04, w - .12, h * .18, .14, .05, plain('#C9CDD0', .45), .012)


def battery(f, u, w=1.02, h=1.22, d=.42):
    """A floor-standing lithium battery: one smooth white slab with a charge slot down its face."""
    f.box(u - .06, -.2, w + .12, .2, .0, d + .1, concrete('#6D6F70', '#55585A'), .01)
    f.box(u, .0, w, h, .03, d, SKIN(), .07)
    f.box(u + .02, .03, .012, h - .06, .06, d - .06, plain('#A7ADB1', .4), 0)
    s = (u + w / 2 - .055, .22, .11, h - .44)
    f.box(*s, .03 + d - .004, .008, plain('#0D1114', .2), .003)
    o = d + .035
    route('soc', f.at(s[0], s[1], o), f.at(s[0] + s[2], s[1], o), f.at(s[0] + s[2], s[1] + s[3], o), f.at(s[0], s[1] + s[3], o))


def genset(x, y, w=2.05, d=.95, h=1.12):
    """A canopied diesel set in a warm grey, with louvres, a control panel and an exhaust."""
    sk, dk = plain('#C9B487', .42, .05), plain('#22262A', .6)
    box(x - .14, y - .14, 0, w + .28, d + .28, .12, concrete('#8B8D8D', '#6E7172'), .015)
    box(x + .02, y + .02, .12, w - .04, d - .04, .14, dk, .01)
    z = .26
    box(x, y, z, w, d, h, sk, .05)
    f = Face((x, y, z), (1, 0), w, h)
    for u, e in ((.08, .62), (.74, .62), (1.40, .57)):
        f.box(u, .09, e, h - .2, .0, .014, sk, .008)
        f.box(u + e - .08, h * .46, .035, .12, .014, .014, dk, .004)
    for u in (.15, .81):
        for i in range(9):
            f.box(u, .2 + i * .065, .40, .032, .014, .014, dk, 0)
    f.box(1.47, .56, .36, .34, .014, .010, dk, .004)
    f.box(1.52, .70, .20, .14, .024, .003, glow('#A9C7B4', .5), 0)
    f.box(1.76, .77, .045, .045, .024, .02, plain('#A6372D', .4), .01)
    tube([(x + .45, y + d * .5, z + h), (x + .45, y + d * .5, z + h + .3), (x + .40, y + d * .5, z + h + .38), (x + .26, y + d * .5, z + h + .42)], .05, plain('#6B6660', .5, .7), 20)
    return z + h


def room(f, u, v, w, h, deep, wall_c, floor_c):
    """The box behind an opening."""
    a, b, c, e = f.at(u, v), f.at(u + w, v), f.at(u + w, v + h), f.at(u, v + h)
    n = Vector((0, deep, 0))
    k = [tuple(Vector(p) + n) for p in (a, b, c, e)]
    p, g = plain(wall_c, .8), plain(floor_c, .5)
    quad(k, p), quad([a, k[0], k[3], e], p), quad([b, c, k[2], k[1]], p), quad([e, k[3], k[2], c], p), quad([a, b, k[1], k[0]], g)
    return Face(k[0], (1, 0), w, h)


def home_room(f, u, v, w, h, lit):
    k = room(f, u, v, w, h, 1.35, '#C9BBA6', '#7A6350')
    y = f.o.y + 1.35
    z = f.o.z + v
    k.box(w * .56, h * .74, .62, .19, 0, .16, WHITE(), .03)                               # AC
    k.box(w * .06, .44, .82, .47, 0, .04, plain('#0B0D0F', .2), .01)                       # TV
    k.box(w * .06 + .02, .46, .78, .43, .041, .002, glow('#6FA0C8', 1.6), 0)
    k.box(w * .04, .12, .92, .2, 0, .32, plain('#6E5238', .5), .01)
    s = plain('#5F7480', .85)
    box(u + w * .54, y - .85, z, .95, .62, .24, s, .06), box(u + w * .54, y - .32, z + .1, .95, .16, .48, s, .06)
    for q in (0, .81):
        box(u + w * .54 + q, y - .85, z + .05, .14, .62, .36, s, .05)
    x = u + w * .47
    cyl(x, y - .4, z, .012, .78, BLACK(), 10)
    lathe([(.13, 0), (.08, .16)], glow('#FFD79A', 9 if lit else 5), 24, (x, y - .4, z + .74))
    point(x, y - .7, z + h - .12, 60 if lit else 95, '#FFD9A8', .12)
    point(u + w * .8, y - 1.2, z + h - .12, 26 if lit else 45, '#FFD9A8', .12)


def factory_floor(f, u, v, w, h, lit):
    room(f, u, v, w, h, 2.2, '#A9AFB3', '#74797C')
    y, z = f.o.y, f.o.z + v
    m, dk, st = plain('#DDE1E3', .4, .1, coat=.3), plain('#2A3036', .4), STEEL()
    for x, yy, s in ((u + .12, y + 1.1, 1.0), (u + 1.30, y + 1.2, 1.0)):                    # two machining centres
        box(x, yy, z, 1.05 * s, .8, .98 * s, m, .04)
        k = Face((x, yy, z), (1, 0), 1, 1)
        k.box(.10, .34, .52, .46, 0, .012, dk, .02), k.box(.14, .38, .44, .38, .013, .002, glow('#BFD3DE', 1.3), 0)
        k.box(.70, .42, .24, .34, 0, .05, dk, .01), k.box(.73, .55, .18, .16, .052, .002, glow('#7FB3CF', 1.6), 0)
        cyl(x + .92, yy + .3, z + .98, .03, .12, glow('#59C27C', 4), 12)
    box(u + .9, y + .35, z + .36, 1.3, .32, .05, dk, .01)                                   # a roller table with cartons
    for q in (.95, 2.1):
        box(u + q, y + .4, z, .05, .22, .36, st, 0)
    for i in range(3):
        box(u + 1.0 + i * .42, y + .39, z + .41, .28, .24, .20 + .04 * (i % 2), plain('#A98458', .85), .008)
    for q in (.5, 1.5):
        area((u + w * q / 2, y + 1.3, z + h - .06), (0, 0, -1), 1.1, 70 if lit else 110, '#FFF4E2', .16)
        box(u + w * q / 2 - .55, y + 1.22, z + h - .05, 1.1, .16, .03, glow('#FFF4E2', 5), .004)


def stage(kind, state, kit):
    """kind: home or business; kit adds the battery."""
    biz, lit = kind == 'business', state in ('evening', 'night')
    ground()
    plane(-30, -14, 40, DP + 6, .012, tiles_floor('#6F7376' if biz else '#7A7873', .6 if not biz else 1.2))
    f = Face((0, 0, .2), (1, 0), W, H)
    box(-.1, -.1, 0, W + .2, DP + .2, .2, concrete('#8D8F8F', '#6F7273'), .01)
    skin = cladding('#3A4148') if biz else plaster('#48443F', .15)
    op = (2.38, .14, 2.42, 1.42) if biz else (2.5, .3, 2.25, 1.28)
    wall(f, [op], skin)
    for a, b, l in (((W, 0, .2), (0, 1), DP), ((W, DP, .2), (-1, 0), W), ((0, DP, .2), (0, -1), DP)):
        wall(Face(a, b, l, H), [], skin)
    (factory_floor if biz else home_room)(f, *op, lit)
    u, v, w, h = op
    fr = plain('#16191C', .4, .4)
    for q in ((u - .06, v - .06, w + .12, .06), (u - .06, v + h, w + .12, .06), (u - .06, v, .06, h), (u + w, v, .06, h)):
        f.box(*q, -.12, .16, fr, .004)
    if biz:
        f.box(u - .02, v + h - .16, w + .04, .22, -.02, .2, plain('#5B6268', .45, .5), .02)      # the rolled-up shutter
    else:
        f.box(u + w * .5 - .02, v, .04, h, -.06, .05, fr, .003)
        quad([f.at(u, v, -.04), f.at(u + w, v, -.04), f.at(u + w, v + h, -.04), f.at(u, v + h, -.04)], clear_glass())
    route('window', f.at(u, v), f.at(u + w, v), f.at(u + w, v + h), f.at(u, v + h))
    # roof edge
    c = plain('#5C6268', .5, .2) if biz else concrete('#A9A7A2', '#8F8D88')
    box(-.22, -.22, T0 - .16, W + .44, DP + .44, .16, c, .012)
    # panels
    if biz:
        at, X, L = panels(.28, -.02, T0 + .16, 9, 3, 24, .64)
    else:
        at, X, L = panels(.22, -.02, T0 + .22, 6, 2, 24)
    route('array', at(0, 0), at(X, 0), at(X, L), at(0, L))
    # equipment
    inverter(f, XI - .63, V - .5, 1.26, 1.02, hybrid=False)
    board(f, XB - .46, V - .55, .92, 1.12)
    meter(f, XM - .4, V - .52, .8, 1.06)
    # slim black channels along the wall, exactly under the lines of light
    p, r = PIPE(), .021
    conduit(f, [(XI, V + .48), (XI, H - .02)], r, p, False)
    conduit(f, [(XI + .6, V), (XB - .44, V)], r, p, False)
    conduit(f, [(XB + .44, V), (XM - .39, V)], r, p, False)
    conduit(f, [(XB, V - .54), (XB, op[1] + op[3] + .04)], r, p, False)
    xe = W - .30
    conduit(f, [(XM + .38, V), (xe, V), (xe, H - .02)], r, p, False)
    e = .05
    low = [at(X - .5, .06), at(XI - .25, .06)]
    route('solar', *low, (XI, -.24, T0 - .02), f.at(XI, H - .1, .25), f.at(XI, V + .52, e + .1))
    tube([at(XI - .25, .0), (XI, -.24, T0 + .02), (XI, -.235, T0 - .2), f.at(XI, H - .1, r)], r, p, 12)
    route('feed', f.at(XI + .63, V, e), f.at(XB - .46, V, e))
    route('load', f.at(XB, V - .55, e), f.at(XB, op[1] + op[3] + .02, e))
    route('meter', f.at(XB + .46, V, e), f.at(XM - .4, V, e))
    # the service: up the wall, over to the pole and away
    px, py, ph = W + .72, .9, 6.7
    ends = power_pole(px, py, ph, .25, lt=not biz)
    for q in ends:
        sagline(q, (q[0] + 30, q[1] + 26, q[2] + 1.5), 1.3, .016)
    mast = (xe, -.03, T0 + .62)
    tube([f.at(xe, H - .1, r), (xe, -.24, T0 - .2), (xe, -.24, T0 + .5), mast], .028, GALV(), 12)
    pt = (px - .09, py - .12, ph - .75)
    sagline(mast, pt, .16, .022)
    mid = [tuple(Vector(mast).lerp(Vector(pt), i / 4) - Vector((0, 0, .16 * 4 * (i / 4) * (1 - i / 4)))) for i in range(1, 4)]
    route('grid', f.at(XM + .4, V, e), f.at(xe, V, e), f.at(xe, H - .1, e), (xe, -.27, T0 - .1), (xe, -.27, T0 + .5), mast, *mid, pt)
    if kit:
        battery(f, XI - .56, 1.12, 1.34, .44)
        conduit(f, [(XI, V - .5), (XI, 1.3)], r, p, False)
        route('battery', f.at(XI, V - .55, e), f.at(XI, 1.37, e))
    if biz:
        gx, gy = 5.12, -1.2
        top = genset(gx, gy)
        ux = 5.3
        conduit(f, [(ux, .0), (ux, V - .8), (XB + .26, V - .8), (XB + .26, V - .53)], r, p, False)
        tube([(ux, -.02, .16), (ux, -.3, .16)], .03, p, 8)
        route('diesel', f.at(ux, .95, e), f.at(ux, V - .8, e), f.at(XB + .26, V - .8, e), f.at(XB + .26, V - .56, e))
        anchor('t-diesel', gx + 1.02, gy - .15, 0)
    anchor('t-solar', *at(X / 2, L)), anchor('t-grid', px, py, ph)
    anchor('t-battery', *f.at(XI, -.2, .5)), anchor('t-load', *f.at(op[0] + op[2] / 2, op[1] - .06, .05))
    anchor('t-inverter', *f.at(XI, V - .5, .05)), anchor('t-board', *f.at(XB, V - .55, .05)), anchor('t-meter', *f.at(XM, V - .52, .05))
    if lit:                                                                 # a soft wash from lamps under the eave
        for x in (XI, XB, XM):
            area((x, -.36, T0 - .24), (0, .42, -1), .5, 13, '#FFE3BE', .12)
    # behind: soft trees and hills
    for i in range(30):
        x = -26 + i * 2.6
        obj(tree_mesh(('neem', 'mango', 'neem')[i % 3], i % 4), (x, 24 + 5 * math.sin(i * 2.3), 0), (0, 0, i), .62 + .14 * math.sin(i * 3.1))
    for i in range(12):
        obj(tree_mesh('bush', i % 3), (W + 1.2 + i * 1.5, DP + 3.5 + .4 * math.sin(i * 2.1), 0), (0, 0, i), 1.3)
    hills()
    from flowlight import light
    light(state)
    frame((-.02, -.5, .0), (W + 1.0, .9, T0 + 2.75), az=9, pitch=15, lens=85, fill=1.0, up=0, fstop=.16)


for _k, _s in (('home', ('noon', 'cloudy', 'evening', 'night')), ('business', ('noon', 'cloudy', 'evening'))):
    for _q in _s:
        for _b in (0, 1):
            globals()['sc_stage_%s_%s%s' % (_k, _q, '_kit' if _b else '')] = lambda k=_k, s=_q, b=_b: stage(k, s, b)


def assets(src, out='../../images/r3d/flow'):
    """Cut the finished renders into webp files and print the anchors that energy-flow.js uses."""
    import glob
    import json
    from PIL import Image, ImageFilter
    os.makedirs(out, exist_ok=True)
    for p in sorted(glob.glob(src + '/stage-*.png')):
        n = os.path.basename(p)[6:-4]
        im = Image.open(p).convert('RGB')
        im.save('%s/%s.webp' % (out, n), quality=80, method=6)
        im.resize((640, 640), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.6, 45, 2)).save('%s/%s-640.webp' % (out, n), quality=76, method=6)
    for k in ('home', 'business'):
        flows, tags = {}, {}
        for a, v in json.load(open('%s/stage-%s-noon-kit.json' % (src, k))).items():
            if a[:2] == 't-':
                tags[a[2:]] = v
            else:
                flows.setdefault(a.split('.')[0], []).append(v)
        print(k, json.dumps({'lines': flows, 'tags': tags}))

if __name__ == '__main__':
    import sys
    from runner import run
    if sys.argv[1] == 'assets':
        sys.exit(assets(*sys.argv[2:]))
    names, extra = sys.argv[1].split(','), sys.argv[2:]
    for n in names:
        sys.argv = ['stage.py', n, *extra]
        run(globals())
