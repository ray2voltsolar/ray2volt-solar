"""Industrial roofs: factory, warehouse, cold store, spinning mill, rice mill. `./r3d.sh works.py factory`"""
from homes import far_houses, hills
from lib import *

GREY = lambda: plain('#A9AEB1', .5, .4)
PANEL = lambda: plain('#EDEEEC', .38)


# ── solar on a shed ───────────────────────────────────────────────────────────
class Roof:
    """Points and arrays on either slope of a shed() with its ridge along x."""

    def __init__(self, x, y, w, d, eave, slope):
        self.x, self.y, self.w, self.d, self.s = x, y, w, d, slope
        self.t = math.radians(slope)
        self.eave, self.ridge, self.L = eave + .06, eave + .06 + d / 2 * math.tan(self.t), d / 2 / math.cos(self.t)

    def at(self, u, v, up=0.0, back=False):
        """u along the ridge; v up the front slope from the eave, or down the back slope from the ridge."""
        c, s = math.cos(self.t), math.sin(self.t)
        if back:
            return (self.x + u, self.y + self.d / 2 + v * c + up * s, self.ridge - v * s + up * c)
        return (self.x + u, self.y + v * c - up * s, self.eave + v * s + up * c)

    def array(self, cols, rows, v=.9, back=False, gap=1.1, walk=True, u=None):
        """Blocks of modules: cols per block, rows per band, with walkways between. Returns block edges in u."""
        tilt = -self.s if back else self.s
        wide = sum(c * (PW + .02) for c in cols) + gap * (len(cols) - 1)
        u0 = (self.w - wide) / 2 if u is None else u
        edges, vv = [], v
        for r in rows:
            uu = u0
            for c in cols:
                W = c * (PW + .02)
                modules(self.at(uu, vv, .12, back), c, r, tilt, 0, .02)
                for k in range(r):
                    for q in (.22, .78):
                        a = vv + (k + q) * (PL + .02)
                        bar(self.at(uu - .05, a, .085, back), self.at(uu + W + .03, a, .085, back), .04, ALU())
                if r is rows[0]:
                    edges.append((uu, uu + W))
                uu += W + gap
            vv += r * (PL + .02) + .75
        top = vv - .75
        if walk:
            for (_, a), (b, _) in zip(edges, edges[1:]):
                bar(self.at((a + b) / 2, .3, .07, back), self.at((a + b) / 2, self.L - .5, .07, back), .5, GREY(), .04)
        self.v0, self.v1 = v, top
        return edges

    def water(self, n=5, u0=1.5, u1=None):
        """A washing line below the ridge with a tap at each bay."""
        m = plain('#8FA3AF', .45)
        u1 = u1 or self.w - 1.5
        v = self.L - .55
        tube([self.at(u0, v, .16), self.at(u1, v, .16)], .045, m)
        for i in range(n):
            u = u0 + (u1 - u0) * (i + .5) / n
            tube([self.at(u, v, .16), self.at(u, v, .5), self.at(u, v - .2, .5), self.at(u, v - .2, .38)], .035, m)
        tube([self.at(u1, v, .16), self.at(self.w - .35, v, .16), self.at(self.w - .35, .1, .16)], .045, m)
        return self.at(u0 + (u1 - u0) * .5, v, .4)


# ── site ──────────────────────────────────────────────────────────────────────
def field(a, b, c=.35):
    """Farmland in two tones."""
    def go():
        k = Nodes('field')
        k.link(k.ramp(k.noise(c, 9, .7), [(.32, a), (.66, b)]), k.p.inputs['Base Color'])
        k.set(Roughness=.95)
        k.bump(k.noise(6, 8, .8), .5, .05)
        return k.m
    return mat('field' + a + b, go)


def yard(x0, y0, x1, y1, step=6, m=None):
    """A concrete apron with slab joints and tyre-darkened lanes."""
    plane(x0, y0, x1, y1, .01, m or concrete('#A9A59B', '#8B877E'))
    j = plain('#7D7970', .95)
    for i in range(1, int((x1 - x0) / step) + 1):
        plane(x0 + i * step - .03, y0, x0 + i * step + .03, y1, .016, j)
    for i in range(1, int((y1 - y0) / step) + 1):
        plane(x0, y0 + i * step - .03, x1, y0 + i * step + .03, .017, j)


def hedgerow(a, b, n, spread=2.5, kinds=('neem', 'mango', 'neem', 'neem', 'palm'), s=(.8, 1.45)):
    """Trees strung along a line, as on bunds and roadsides."""
    for i in range(n):
        t = (i + random.uniform(.1, .9)) / n
        tree(a[0] + (b[0] - a[0]) * t + random.gauss(0, spread), a[1] + (b[1] - a[1]) * t + random.gauss(0, spread * .6), random.choice(kinds), random.uniform(*s))


def estate(cx, back, spots=(), fields=True, w=150, seed=7):
    """Quiet country behind the plot: fields, bunds, a lane, a few plain neighbours. `back` is the plot's rear edge."""
    random.seed(seed)
    ground()
    fs = [field('#7F7A52', '#5E6B3B'), field('#94805C', '#B09A72'), field('#66733F', '#4C5E30'), field('#8A8158', '#A39668')]
    if fields:
        k = 0
        for r, (a, b) in enumerate(((16, 58), (60, 108), (111, 175), (178, 270), (274, 400))):
            u = cx - w - r * 30 + (r % 2) * 17
            while u < cx + w + r * 40:
                ww = random.uniform(38, 74)
                plane(u, back + a, u + ww - 1.6, back + b, -.02 + .002 * (k % 3), fs[(k * 3 + r + seed) % 4])
                u += ww
                k += 1
            if r:
                hedgerow((cx - w, back + a - 1.5), (cx + w, back + a - 1.5), 24 + 5 * r, 3)
        plane(cx - 2 * w, back + 7, cx + 2 * w, back + 11.5, -.005, field('#8E7C62', '#AE9C80', .6))
    hedgerow((cx - w * .8, back + 4.5), (cx + w * .8, back + 4.5), 30, 1.2)
    for s in spots:
        plain_shed(*s)
    hills()


def verge(x0, y0, x1, y1, trees=(), z=.03):
    """A kerbed strip of rough grass inside the plot, with a few trees."""
    plane(x0, y0, x1, y1, z, grass_ground())
    k = concrete('#C4C0B6', '#A09B90')
    for a, b, c, d in ((x0 - .15, y0 - .15, x1 - x0 + .3, .15), (x0 - .15, y1, x1 - x0 + .3, .15), (x0 - .15, y0, .15, y1 - y0), (x1, y0, .15, y1 - y0)):
        box(a, b, 0, c, d, .16, k, 0)
    for x, y, kind, q in trees:
        tree(x, y, kind, q, z=z)


def plain_shed(x, y, w, d, eave=6.5, tone='#C4C8C9'):
    """A neighbour: a shed with nothing on it."""
    shed(x, y, w, d, eave, 7, roof_m=metal_sheet(tone, .5, .25, 'x', .03, .35), vents=False, doors=((w * .4, 4.5, 4.4),))


def ht_line(pts, h=9.5, ang=0):
    """An 11 kV line on concrete poles; wires run pole to pole."""
    last = first = None
    for x, y in pts:
        e = power_pole(x, y, h, ang, lt=False)
        e = [e[0], e[2], e[3]]
        if last:
            for p, q in zip(last, e):
                sagline(p, q, .7, .02)
        last = e
        first = first or e
    return first


def fence(x0, y0, x1, y1, h=1.9):
    """A light chain-link pen round electrical gear."""
    m = GALV()
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = math.dist(a, b)
        n = max(1, round(L / 2))
        for i in range(n):
            p = [a[j] + (b[j] - a[j]) * i / n for j in (0, 1)]
            bar((*p, 0), (*p, h), .06, m)
        for z in (.15, h * .5, h):
            bar((*a, z), (*b, z), .035, m)
        k = int(L / .25)
        for i in range(k):
            p = [a[j] + (b[j] - a[j]) * i / k for j in (0, 1)]
            bar((*p, .15), (*p, h), .012, m)


def substation(x, y, to=None):
    """A pole-mounted transformer in a gravel pen, with jumpers to the wires at `to`."""
    plane(x - 1.5, y - 2, x + 4, y + 2, .022, field('#77736B', '#96928A', 3))
    transformer(x, y)
    fence(x - 1.5, y - 2, x + 4, y + 2)
    for q, e in zip((-.85, .3, .85), to or ()):
        sagline((x + 2.4 + q, y, 8.4), e, .25, .02)
        sagline((x + q, y, 8.4), (x + 2.4 + q, y, 8.4), .1, .02)
        sagline((x + 1.2 + q * .35, y, 4.45), (x + q, y, 8.4), .05, .02)
    anchor('transformer', x + 1.2, y - .4, 3.8)


def genset(x, y, w=4.4, d=1.7, h=2.1, rot=False):
    """A diesel generator in a grey acoustic canopy, on a plinth."""
    if rot:
        w, d = d, w
    c, k = plain('#9BA1A4', .45, .15), plain('#4B5053', .7)
    box(x - .3, y - .3, 0, w + .6, d + .6, .3, concrete('#B9B5AC', '#96928A'))
    box(x, y, .3, w, d, .22, plain('#53585B', .6))
    box(x, y, .52, w, d, h, c, .04)
    L = d if rot else w
    f = Face((x + w, y) if rot else (x, y), (0, 1) if rot else (1, 0), L, 3)
    for i in range(3):
        f.box(.18 + i * (L - .2) / 3, .68, (L - .5) / 3, h - .35, .0, .02, plain('#A8AEB1', .45, .15), .006)
        f.box(.24 + i * (L - .2) / 3 + (L - .5) / 3 - .22, 1.5, .05, .28, .02, .03, k, 0)
    for i in range(9):
        f.box(.3, .85 + i * .12, (L - .5) / 3 - .3, .05, .02, .02, k, 0)
    g = Face((x, y) if rot else (x + w, y), (1, 0) if rot else (0, 1), w if rot else d, 3)
    for i in range(11):
        g.box(.2, .8 + i * .14, (w if rot else d) - .4, .06, 0, .02, k, 0)
    e = (x + w * .5, y + d * .78) if rot else (x + w * .22, y + d * .5)
    box(e[0] - .3, e[1] - .3, h + .52, .6, .6, .12, k)
    tube([(e[0], e[1], h + .6), (e[0], e[1], h + 2.4), (e[0], e[1] + .25, h + 2.6)], .09, plain('#7C8184', .5, .5), 10)
    anchor('generator', x + w / 2, y + d / 2, h + .5)


def inverters(f, u, v, n=4, eave=None):
    """String inverters on a wall face with a rain hood, a cable tray and a combiner."""
    inv, dk = plain('#E8EAEA', .35, 0, coat=.4), plain('#262B2F', .3)
    f.box(u - .3, v + 1.15, n * 1.25 + .4, .06, 0, .85, GREY())
    for i in range(n):
        a = u + i * 1.25
        f.box(a, v, .98, .72, .12, .3, inv, .03)
        f.box(a + .34, v + .4, .3, .14, .42, .006, dk, 0)
        f.box(a + .06, v + .06, .86, .1, .42, .006, plain('#9AA0A3', .5), 0)
        f.box(a + .2, v - .5, .06, .5, .1, .05, dk, 0)
    f.box(u - .2, v - .62, n * 1.25 + .2, .14, .06, .14, GALV(), 0)
    f.box(u + n * 1.25 + .1, v - .7, .8, 1.6, .05, .35, plain('#C3C7C8', .45), .02)
    if eave:
        f.box(u + n * 1.25 + .35, v + .9, .22, eave - v - 1.1, .05, .12, GALV(), 0)
    c = f.at(u + n * .6, v + .4, .4)
    anchor('inverters', *c)
    anchor('panel-board', *f.at(u + n * 1.25 + .5, v + .1, .4))


def robot(roof, u, v0, v1):
    """A dry-brush cleaning robot parked across the rows."""
    bar(roof.at(u, v0 - .25, .33), roof.at(u, v1 + .25, .33), .34, plain('#E3E5E4', .4), .14)
    bar(roof.at(u + .2, v0 - .1, .24), roof.at(u + .2, v1 + .1, .24), .13, plain('#4A5258', .8), .13)
    for v in (v0 - .2, v1 + .2):
        bar(roof.at(u - .32, v, .3), roof.at(u + .32, v, .3), .16, plain('#3C4348', .5), .2)
    anchor('robot', *roof.at(u, (v0 + v1) / 2, .5))


def stack(x, y, nx, ny, nz, size, m, jit=.03, taper=True):
    """Sacks or bales built up in courses, slightly uneven."""
    a, b, c = size
    key = 'bale%s%s' % (size, m.name)
    if key not in MESHES:
        o = box(0, 0, 0, a * .97, b * .97, c * 1.02, m, 0)
        bevel(o, min(size) * .32, 3)
        dg = bpy.context.evaluated_depsgraph_get()
        MESHES[key] = D.meshes.new_from_object(o.evaluated_get(dg))
        MESHES[key].polygons.foreach_set('use_smooth', [True] * len(MESHES[key].polygons))
        D.objects.remove(o)
    r = random.Random(int(x * 13 + y * 7))
    for k in range(nz):
        t = k // 2 if taper else 0
        for i in range(t, nx - t):
            for j in range(t, ny - t):
                if k == nz - 1 and r.random() < .25:
                    continue
                obj(MESHES[key], (x + (i + .5) * a + r.gauss(0, jit), y + (j + .5) * b + r.gauss(0, jit), .16 + k * c), (0, 0, r.gauss(0, .04)))
    box(x - .1, y - .1, .02, nx * a + .2, ny * b + .2, .13, plain('#8D7658', .85))


def small_poles(x, ys, h=7):
    for y in ys:
        street_light(x, y, h, (-1, 0))


def dock(f, u, z=1.0, w=3.0, h=3.2, n=None):
    """A sectional dock door in a dark cushion shelter, with bumpers."""
    k = plain('#2D3134', .8)
    f.box(u, z, w, h, .02, .05, metal_sheet('#D9DCDC', .5, .5, 'z', .02, .1), 0)
    f.box(u - .35, z - .05, .35, h + .4, .02, .6, k, .02), f.box(u + w, z - .05, .35, h + .4, .02, .6, k, .02)
    f.box(u - .35, z + h, w + .7, .45, .02, .68, k, .02)
    f.box(u - .3, z - .28, w + .6, .2, .02, .4, GALV(), 0)
    for q in (.25, w - .55):
        f.box(u + q, z - .75, .3, .45, .02, .2, BLACK(), .01)
    if n:
        f.box(u + w / 2 - .35, z + h + .75, .7, .7, .02, .03, plain('#5D6B78', .5), 0)


# ── scenes ────────────────────────────────────────────────────────────────────
def sc_factory():
    estate(20, 66, ((-52, 34, 34, 22), (84, 40, 36, 26, 7), (30, 84, 40, 20, 6), (-34, 92, 38, 24, 7)))
    yard(-9, -13, 56, 66)
    road(-26, -17)
    plane(-90, -17, 110, -13.1, .0, field('#8C8069', '#A59A83', .6))
    W, Dp, E = 44, 32, 8
    shed(0, 0, W, Dp, E, 6, doors=((4, 4.5, 4.6), (31, 4.5, 4.6)))
    r = Roof(0, 0, W, Dp, E, 6)
    ed = r.array((11, 11, 11), (3, 3), .8)
    robot(r, ed[0][0] + .6, r.v0, r.v0 + 3 * 2.3)
    r.array((11, 11, 11), (6,), 1.0, back=True)
    anchor('water', *r.water(6))
    shed(4, 40, 36, 20, 7, 6, doors=((14, 4.5, 4.6),))
    q = Roof(4, 40, 36, 20, 7, 6)
    q.array((9, 9, 9), (4,), .5)
    anchor('panels-back', *q.at(18, 5, .15))
    f = Face((0, -.04), (1, 0), W, E)
    inverters(f, 37.2, 1.7, 3, E)
    truck(9, -7.5, math.pi, stripe='#5D6B78')
    compound_wall([(-9, 66), (-9, -13), (6, -13)], 1.8)
    compound_wall([(16, -13), (56, -13), (56, 66), (-9, 66)], 1.8)
    truck(24, -9.5, 0)
    substation(47.6, -2, ht_line([(53.8, -5.5), (53.8, 32), (59, 78)]))
    water_tank(47.5, 11, .3, .9, 1.7), water_tank(49.8, 11, .3, .9, 1.7)
    box(46.2, 9.8, 0, 5, 2.4, .3, concrete())
    hedgerow((-14, -8), (-14, 62), 9, .8), hedgerow((66, 14), (66, 70), 7, 1)
    for n, u, v in (('panels', 22, 8), ('panels-left', 8, 9), ('panels-right', 37, 9), ('module', 30, 4)):
        anchor(n, *r.at(u, v, .15))
    anchor('roof', *r.at(43.3, 12))
    anchor('machines', 33, 0, 2.6)
    anchor('yard', 22, -7, 0)
    anchor('grid', 53.8, -5.5, 8.8)
    world(elev=36, azim=236)
    frame((0, -5, 4), (51, 30, 10.5), az=26, pitch=31, lens=50, fill=1.03)


def ev_bay(x, y):
    """Two DC chargers at painted bays, an electric van and a car plugged in."""
    w = plain('#DAD9D2', .8)
    for i in range(4):
        plane(x + i * 3.2, y, x + i * 3.2 + .1, y + 5.4, .022, w)
    plane(x, y + 5.4, x + 9.7, y + 5.5, .022, w)
    for i in range(2):
        a, b = x + 3.2 * (i + 1) - .3 + .05, y + 6.0
        box(a - .25, b - .2, 0, 1.1, .9, .18, concrete())
        box(a, b, .18, .62, .5, 1.95, plain('#ECEDEB', .3, 0, coat=.5), .05)
        box(a + .1, b - .008, 1.35, .42, .02, .42, plain('#1B2328', .15), 0)
        box(a + .0, b - .006, .9, .62, .02, .07, plain('#4F7F6A', .4), 0)
        s = (-1, 1)[i]
        tube([(a + .3 + s * .33, b + .2, 1.3), (a + .3 + s * .6, b - .2, .5), (a + .3 + s * .8, b - .9, .25), (a + .3 + s * 1.05, b - 1.4, .85)], .03, BLACK(), 8, bez=True)
    anchor('ev-charger', x + 3.3, y + 6.2, 1.6)
    car(x + 1.65, y + 2.9, math.pi / 2, '#D5D8DA')
    truck(x + 8.1, y + 2.6, math.pi / 2, L=5.2)
    anchor('ev-van', x + 8.1, y + 2.6, 2.8)


def sc_warehouse():
    estate(30, 78, ((92, 52, 40, 26, 7), (-20, 98, 46, 22, 7), (44, 104, 44, 24, 7)), seed=44)
    verge(72, 14, 80.5, 76, ((76, 19, 'neem', 1.0), (76.5, 28, 'mango', .9), (76, 37, 'neem', 1.1), (76.5, 47, 'neem', 1.0), (76, 57, 'mango', 1.0), (76, 67, 'palm', 1.0)))
    X0, W, Dp, E = -26, 86, 52, 10
    yard(-70, -24, 82, 78, 8)
    road(-40, -29, -140, 160)
    shed(X0, 0, W, Dp, E, 6, win=False, base_h=1.0, vents=False)
    r = Roof(X0, 0, W, Dp, E, 6)
    r.array((14, 14, 14, 14, 14), (5, 5), 1.0)
    r.array((14, 14, 14, 14, 14), (5, 5), 1.0, back=True)
    anchor('water', *r.water(8))
    f = Face((X0, -.04), (1, 0), W, E)
    for i in range(16):
        dock(f, 2.0 + i * 5.05, n=True)
    band = plain('#7F8C96', .5)
    f.box(0, 7.2, W, .5, .03, .02, band, 0)
    B = -7.2 / 2 - .75
    for i, s in ((7, None), (10, '#5D6B78'), (12, None), (13, '#8A9298')):
        truck(X0 + 3.5 + i * 5.05, B, -math.pi / 2, stripe=s)
    truck(33, -16, 0, stripe='#5D6B78', L=8.6)
    ev_bay(61.5, -9.5)
    g = Face((X0 + W + .04, 0), (0, 1), Dp, E)           # high louvres and wall lights on the gable
    for i in range(6):
        g.box(4.2 + i * 8, 6.4, 3.4, 1.3, 0, .05, plain('#7D868B', .6), 0)
        for k in range(6):
            g.box(4.3 + i * 8, 6.5 + k * .2, 3.2, .1, .05, .05, plain('#B9BFC2', .5), 0)
    g.box(2.2, 0, 1.1, 2.3, 0, .06, plain('#6F7A81', .5))
    g.box(0, 7.95, Dp, .02, 0, .02, band, 0)
    genset(63.8, .6)
    substation(72, 1.5)
    compound_wall([(82, 78), (82, -24), (-70, -24)], 1.8)
    ht_line([(86.5, -30), (86.5, 20), (86.5, 70)])
    hedgerow((92, 14), (92, 74), 6, 1)
    for n, u, v in (('panels', 50, 14), ('panels-right', 72, 16), ('panels-front', 60, 5)):
        anchor(n, *r.at(u, v, .15))
    anchor('roof', *r.at(W - .9, 20))
    anchor('docks', X0 + 3.5 + 11 * 5.05, -.6, 3)
    anchor('truck', X0 + 3.5 + 10 * 5.05, B, 3.3)
    world(elev=36, azim=236)
    frame((15, -10, 4), (75, 40, 13), az=28, pitch=30, lens=50, fill=1.05)


def condenser(x, y, w=3.2, d=2.3, h=2.6):
    """An evaporative condenser: louvred casing, two fan stacks, pipework."""
    box(x - .2, y - .2, 0, w + .4, d + .4, .35, concrete())
    m, k = plain('#D3D7D7', .45, .2), plain('#5B6164', .7)
    box(x, y, .35, w, d, h, m, .03)
    for f, L in ((Face((x, y), (1, 0), w, 3), w), (Face((x + w, y), (0, 1), d, 3), d)):
        for i in range(7):
            f.box(.12, .55 + i * .15, L - .24, .07, 0, .03, k, 0)
        f.box(0, h * .68, L, .05, 0, .03, GALV(), 0)
    for i in (0, 1):
        c = (x + w * (.27 + .46 * i), y + d / 2)
        lathe([(.66, 0), (.6, .1), (.58, .5), (.62, .55), (.56, .55), (.54, .2)], m, 28, (*c, .35 + h))
        lathe([(.53, 0), (.53, .02)], plain('#202426', .8), 28, (*c, .35 + h + .3))
        for a in range(3):
            q = a * math.pi / 3
            bar((c[0] - .56 * math.cos(q), c[1] - .56 * math.sin(q), h + .92), (c[0] + .56 * math.cos(q), c[1] + .56 * math.sin(q), h + .92), .03, GALV())


def vessel(x, y, L=4.2, r=.5, z=1.2):
    """A horizontal refrigerant receiver on saddles."""
    m = plain('#DCDEDC', .35, .1)
    lathe([(.02, 0), (r * .6, .06), (r * .9, .2), (r, .4), (r, L - .4), (r * .9, L - .2), (r * .6, L - .06), (.02, L)], m, 28, (x, y, z), (0, math.pi / 2, 0))
    for q in (.8, L - .8):
        box(x + q - .12, y - .4, 0, .24, .8, z - r * .8, concrete())


def sc_coldstore():
    estate(24, 60, ((-56, 40, 34, 22), (30, 78, 44, 22, 6)), seed=12)
    far_houses([(92, 82, 11, 9, 2), (108, 70, 10, 9, 1), (-34, 96, 11, 9, 2), (88, 112, 12, 9, 2)])
    verge(54, 30, 72.5, 58, ((57.5, 35, 'mango', 1.0), (64, 33.5, 'neem', 1.1), (70, 37, 'palm', 1.0), (59, 46, 'neem', 1.2), (67, 50, 'mango', 1.1)))
    yard(-12, -17, 74, 60)
    road(-32, -21)
    W, Dp, E = 48, 36, 9.5
    white = PANEL()
    shed(0, 0, W, Dp, E, 5, wall_m=white, roof_m=metal_sheet('#DDE0E0', .4, .33, 'x', .03, .2), base_h=.5, win=False, vents=False)
    r = Roof(0, 0, W, Dp, E, 5)
    r.array((9, 9, 9, 9), (3, 4), .55, gap=1.5)
    r.array((9, 9, 9, 9), (3, 4), .9, back=True, gap=1.5)
    anchor('water', *r.water(8))
    # panel joints, with a heavier line where the chambers part
    f, s = Face((0, -.04), (1, 0), W, E), Face((W + .04, 0), (0, 1), Dp, E)
    j, k = plain('#B4B9BA', .5), plain('#8E979C', .5)
    for i in range(1, 40):
        f.box(i * 1.2 - .012, .5, .024, E - .7, 0, .008, j, 0)
    for i in range(1, 30):
        s.box(i * 1.2 - .012, .5, .024, E - .7, 0, .008, j, 0)
    for i in range(5):
        f.box(min(W - .3, i * 12), .5, .3, E - .75, 0, .1, k, 0)
    f.box(0, .5, W, .3, 0, .06, k, 0)
    for i in range(4):
        dock(f, i * 12 + 2.3, w=2.6, h=2.9)
        dock(f, i * 12 + 7.3, w=2.6, h=2.9)
        f.box(i * 12 + 1.6, 5.4, 9, .14, 0, 1.5, plain('#C9CDCE', .45, .2))
    for i, st in ((1, None), (4, '#5D6B78')):
        truck((i // 2) * 12 + (8.6 if i % 2 else 3.6), -4.35, -math.pi / 2, stripe=st)
    # machine room, condensers and pipe rack on the right
    ox = W + 3.5
    box(ox, 14, 0, 13, 11, .2, concrete())
    T = block(ox + .5, 14.5, 12, 10, 1, 4.4, win=(2.2, 1.3), sill_h=1.8, bay=4, chajja=False, skip=(('f', 0, 1),))
    g = Face((ox + .5, 14.5, .3), (1, 0), 12, 4)
    g.box(4.4, 0, 3.2, 3.2, .02, .06, metal_sheet('#8F969B', .5, .12, 'z', .02, .4), 0)
    for i in range(3):
        condenser(ox + .4 + i * 4.3, 7)
    vessel(ox + 1.2, 12.2)
    pm = plain('#CBD0D1', .3, .5)
    for i in range(3):
        y = 9.9 + i * .35
        tube([(W + .1, y, 5.4), (ox + 12.4, y, 5.4)], .11, pm, 10)
        tube([(ox + 2 + i * 4.3, y, 5.4), (ox + 2 + i * 4.3, y, 1.5)], .09, pm, 10)
        tube([(ox + 1 + i * 4.3, y, 5.4), (ox + 1 + i * 4.3, 14.45, 5.1), (ox + 1 + i * 4.3, 14.45, 3.0)], .08, pm, 10)
    for x in (W + 1.5, ox + 4.1, ox + 8.4, ox + 12.6):
        for y in (9.6, 10.9):
            bar((x, y, 0), (x, y, 5.3), .12, GALV())
        bar((x, 9.5, 5.24), (x, 11, 5.24), .1, GALV())
    anchor('compressors', ox + 6, 8, 3.2)
    anchor('plant-room', ox + 6.5, 14.5, 3)
    genset(ox + 1.5, 0)
    substation(ox + 9.2, -4.5)
    inverters(Face((W + .04, 0), (0, 1), Dp, E), 1.2, 1.7, 3, E)
    compound_wall([(-12, 60), (-12, -17), (74, -17), (74, 60), (-12, 60)], 1.8)
    ht_line([(78, -18), (78, 28), (78, 74)])
    hedgerow((-16.5, -12), (-16.5, 56), 8, .8), hedgerow((84, 14), (84, 60), 6, 1)
    anchor('panels', *r.at(24, 8, .15)), anchor('panels-right', *r.at(42, 9, .15))
    anchor('roof', *r.at(12, 8, .15))
    anchor('chambers', 18, -.1, 7.2)
    anchor('docks', 28, -.5, 3)
    world(elev=36, azim=236)
    frame((0, -5, 4), (63, 33, 11.2), az=27, pitch=31, lens=50, fill=1.06)


def sc_textile():
    N, W, Dp, E, G = 4, 62, 17, 7.5, 1.2
    B = N * (Dp + G)
    estate(28, B + 14, ((-66, 56, 38, 24), (-30, B + 34, 44, 20, 6), (62, B + 40, 40, 22, 7)), seed=31)
    yard(-14, -17, 92, B + 14)
    road(-32, -21)
    for i in range(N):
        y = i * (Dp + G)
        shed(0, y, W, Dp, E, 8, doors=((9, 4.5, 4.4), (48, 4.5, 4.4)) if i == 0 else (), win=i == 0, vents=False)
        r = Roof(0, y, W, Dp, E, 8)
        c = (12, 12, 12, 12)
        r.array(c, (3,), .7)
        r.array(c, (3,), .9, back=True)
        w = r.water(6)
        if i == 0:
            anchor('water', *w), anchor('panels', *r.at(31, 4, .15)), anchor('panels-right', *r.at(56, 4, .15)), anchor('roof', *r.at(1.2, 5))
        if i == 1:
            anchor('panels-back', *r.at(22, 4, .15))
        if i:                                       # valley gutter and the link wall between bays
            box(-.4, y - G + .05, 6.9, W + .8, G - .1, .25, GREY(), 0)
            box(W - .3, y - G - .05, 0, .3, G + .1, 6.9, plaster('#D9D4CA', .4), 0)
    # humidification plant and bale yard on the right
    lv = plain('#8B9296', .7)
    for i in range(2):
        y = 24 + i * 22
        box(W + .1, y, 0, 7, 9, 7.2, plaster('#E4E0D6', .3), .03)
        parapet(W + .1, y, 7, 9, 7.2, .5, plaster('#E4E0D6', .3))
        f = Face((W + 7.1, y), (0, 1), 9, 7)
        for k in range(13):
            f.box(.8, 1.2 + k * .38, 7.4, .2, 0, .08, lv, 0)
        f = Face((W + .1, y), (1, 0), 7, 7)
        for k in range(13):
            f.box(1.2, 1.2 + k * .38, 4.8, .2, 0, .08, lv, 0)
    anchor('machines', W + 3.5, 24, 5)
    anchor('mill', 30, 0, 4)
    bale = plain('#DCD7C9', .9)
    stack(64.5, 9, 5, 3, 4, (1.5, 1.05, .75), bale, taper=False)
    stack(64.5, 14, 5, 3, 3, (1.5, 1.05, .75), bale, taper=False)
    anchor('bales', 68, 10, 3)
    truck(66.6, 3.2, -math.pi / 2, stripe='#5D6B78')
    truck(13, -8, math.pi)
    truck(27, -11, 0, L=8.6)
    inverters(Face((0, -.04), (1, 0), W, E), 54.8, 1.7, 4, E)
    substation(82, 12)
    genset(81, 20, rot=True)
    compound_wall([(-14, B + 14), (-14, -17), (92, -17), (92, B + 14), (-14, B + 14)], 1.8)
    ht_line([(96, -18), (96, 30), (96, 80)])
    anchor('grid', 96, -18, 9)
    hedgerow((-19, -12), (-19, B + 10), 10, .8), hedgerow((102, 14), (102, B), 7, 1)
    world(elev=36, azim=236)
    frame((-2, -2, 4), (W + 6, B - 8, 9), az=26, pitch=32, lens=50, fill=1.05)


def silo(x, y, r=3.4, h=9.5):
    """A corrugated galvanised grain silo with stiffeners, a cone roof and a ladder."""
    sh, rf = metal_sheet('#D3D6D6', .42, .3, 'z', .035, .45), plain('#CDD1D2', .42, .4)
    cyl(x, y, 0, r + .35, .5, concrete(), 40)
    lathe([(r, .5), (r, h)], sh, 64, (x, y, 0))
    lathe([(r + .15, h - .05), (r + .15, h + .06), (.55, h + r * .5), (.5, h + r * .5 + .35), (.1, h + r * .5 + .4)], rf, 48, (x, y, 0))
    for i in range(24):
        a = 2 * math.pi * i / 24
        c, s = math.cos(a), math.sin(a)
        bar((x + c * (r + .05), y + s * (r + .05), .5), (x + c * (r + .05), y + s * (r + .05), h), .09, GALV())
        bar((x + c * (r + .1), y + s * (r + .1), h + .1), (x + c * .55, y + s * .55, h + r * .5 + .04), .06, GALV())
    for q in (-.25, .25):
        bar((x + q, y - r - .3, .5), (x + q, y - r - .3, h + .9), .05, GALV())
    for i in range(int(h / .35)):
        bar((x - .25, y - r - .3, .6 + i * .35), (x + .25, y - r - .3, .6 + i * .35), .03, GALV())


def elevator(x, y, h, tops):
    """A bucket elevator tower with spouts to the silo tops."""
    m, g = plain('#BFC5C7', .45, .3), GALV()
    for a in (-.45, .15):
        box(x + a, y - .15, .3, .3, .3, h, m)
    box(x - .55, y - .3, h, 1.1, .6, .9, m, .08)
    box(x - .6, y - .4, 0, 1.2, .8, .9, m, .04)
    for a, b in ((-1, -.9), (1, -.9), (1, .9), (-1, .9)):
        bar((x + a, y + b, 0), (x + a, y + b, h - .3), .09, g)
    for k in range(int(h / 2)):
        z = 1 + k * 2
        for p, q in (((-1, -.9), (1, -.9)), ((1, -.9), (1, .9)), ((1, .9), (-1, .9)), ((-1, .9), (-1, -.9))):
            bar((x + p[0], y + p[1], z), (x + q[0], y + q[1], z), .05, g)
            if z + 2 < h:
                bar((x + p[0], y + p[1], z), (x + q[0], y + q[1], z + 2), .035, g)
    box(x - 1.1, y - 1, h - .35, 2.2, 2, .06, g, 0)
    railing([(x - 1.1, y - 1, h - .3), (x + 1.1, y - 1, h - .3), (x + 1.1, y + 1, h - .3), (x - 1.1, y + 1, h - .3), (x - 1.1, y - 1, h - .3)], 1.0, g)
    for t in tops:
        tube([(x, y, h + .6), t], .16, m, 12)


def sc_ricemill():
    estate(24, 62, ((-64, 52, 36, 22), (84, 96, 40, 22, 7)), seed=23)
    far_houses([(-30, 88, 11, 9, 1), (-12, 92, 10, 9, 2), (4, 86, 11, 8, 1), (22, 94, 10, 9, 2), (44, 90, 11, 9, 1), (-44, 116, 11, 9, 2), (58, 118, 11, 9, 1)])
    verge(49, 34, 76.5, 60, ((52.5, 38, 'neem', 1.1), (60, 37, 'mango', 1.0), (68, 40, 'neem', 1.2), (74, 37, 'palm', 1.0), (55, 50, 'mango', 1.2), (65, 53, 'palm', 1.1)))
    yard(-12, -17, 78, 62)
    road(-33, -22)
    W, Dp, E = 46, 28, 8
    shed(0, 0, W, Dp, E, 7, doors=((5, 4.5, 4.6), (22, 4.5, 4.6)))
    r = Roof(0, 0, W, Dp, E, 7)
    r.array((12, 12, 12), (2, 3), .8)
    r.array((12, 12, 12), (5,), 1.0, back=True)
    anchor('water', *r.water(6))
    shed(2, 33, 40, 20, 7, 7, doors=((14, 4.5, 4.6),), vents=False)
    q = Roof(2, 33, 40, 20, 7, 7)
    q.array((10, 10, 10), (4,), .4)
    for i, (x, y) in enumerate(((52, 22), (60, 22), (68, 25))):
        silo(x, y)
    elevator(56, 16.4, 14, [(52, 22, 11.4), (60, 22, 11.4)])
    anchor('silos', 59, 19, 7)
    anchor('elevator', 56, 16.4, 13)
    # paddy drying floor, heaps and jute sacks
    plane(48, -14, 74, 3, .024, concrete('#C1BCB0', '#A09A8D'))
    heap = field('#A8926A', '#BBA680', 4)
    plane(56, -12.5, 71, -5.5, .035, heap)
    for i in range(24):                              # raked lines in the drying paddy
        bar((56.3 + i * .62, -12.3, .035), (56.3 + i * .62, -5.7, .035), .2, heap, .035)
    for x, y, q in ((57.6, -1.6, 1.0), (62.4, -1.2, .85), (66.6, -1.4, .95)):
        lathe([(2.5 * q, 0), (2.1 * q, .3 * q), (1.3 * q, .85 * q), (.6 * q, 1.27 * q), (.05, 1.45 * q)], heap, 40, (x, y, .03))
    jute = plaster('#A99676', .5)
    for x, y, n in ((48.6, 4.4, 8), (48.6, -1.2, 8), (48.6, -6.8, 6), (35.5, -9.2, 7)):
        stack(x, y, 6, 6, n, (1.0, .62, .3), jute, taper=False)
    anchor('sacks', 51.5, .8, 2.6)
    anchor('paddy', 62.4, -1.2, 1)
    truck(28.5, -8.4, math.pi, body='#E4E2DA')
    genset(55.6, 7.8)
    substation(62, 8.5)
    inverters(Face((0, -.04), (1, 0), W, E), 38, 1.7, 4, E)
    compound_wall([(-12, 62), (-12, -17), (78, -17), (78, 62), (-12, 62)], 1.8)
    ht_line([(82, -21), (82, 24), (82, 70)])
    hedgerow((-16.5, -14), (-16.5, 58), 8, .8), hedgerow((88, 14), (88, 60), 6, 1)
    anchor('panels', *r.at(23, 7, .15)), anchor('panels-left', *r.at(8, 7, .15)), anchor('panels-right', *r.at(40, 7, .15))
    anchor('roof', *r.at(W - 1, 12))
    anchor('mill', 14, 0, 4)
    world(elev=36, azim=236)
    frame((0, -4, 3.5), (64, 28, 11), az=26, pitch=31, lens=50, fill=1.08)


if __name__ == '__main__':
    from runner import run
    run(globals())
