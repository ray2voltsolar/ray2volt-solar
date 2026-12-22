"""Public and commercial buildings: hospital, hotel, school, office, retail, petrol. `./r3d.sh public.py hospital`"""
from homes import far_houses, hills, treeline
from lib import *

PALE = lambda: plaster('#E6E2D9', .28)
GREY = lambda: plaster('#BDB8AE', .3)
CAPM = lambda: concrete('#D3CFC6', '#B3AEA3')
CHAR = lambda: plain('#3A3F44', .4, .4)
ROOF = lambda: concrete('#C2BDB3', '#9A948A')
LINE = lambda: plain('#DEDCD4', .8)
CARS = ('#D8DADB', '#8E9499', '#EDEDEA', '#54595E', '#C9CDD0', '#7A7168')


# ── shared parts ──────────────────────────────────────────────────────────────
def lamp(strength=5):
    """A light fitting that glows but is not sampled as a light: that would thin out the sky light at low samples."""
    m = glow('#FFF6E6', strength)
    m.cycles.emission_sampling = 'NONE'
    return m


def surroundings(houses, y0, x0=-90, x1=130, n=100, back=110):
    """Neighbours in walled plots, trees, scrub and hills behind the site."""
    ground()
    far_houses(houses)
    for i, (x, y, w, d, _) in enumerate(houses):
        q = (x - 3, y - 2.6, x + w + 3, y + d + 3)
        plane(*q, .003 + i * .0004, soil() if i % 2 else tiles_floor('#ACA598', .5))
        compound_wall([(q[2], q[1]), (q[2], q[3]), (q[0], q[3]), (q[0], q[1]), (x + w - 2, q[1])], 1.3, plaster('#D2CABB', .5), posts=4)
        tree(x - 1.6, y + d + 1.2, ('mango', 'palm', 'neem')[i % 3], .8)
    for _ in range(260):
        x, y = random.uniform(x0 * .6, x1 * .7), random.uniform(y0, back * .8)
        if not any(a - 4 < x < a + w + 4 and b - 4 < y < b + d + 4 for a, b, w, d, _ in houses):
            obj(tree_mesh('bush', random.randint(0, 2)), (x, y, 0), (0, 0, x), random.uniform(.6, 1.7))
    k = 0
    while k < n:
        x, y = random.uniform(x0, x1), random.uniform(y0, back)
        if any(a - 5 < x < a + w + 5 and b - 5 < y < b + d + 5 for a, b, w, d, _ in houses):
            continue
        tree(x, y, random.choice(('neem', 'mango', 'neem', 'palm')), random.uniform(.9, 1.45))
        k += 1
    hills()


def headroom(x, y, z, w=3.2, d=3.6, h=2.6, tank=True, m=None):
    """A stair headroom with its door, window and water tank."""
    m = m or PALE()
    for f, hs in ((Face((x, y, z), (1, 0), w, h), [(.5, .1, 1.0, 2.05)]), (Face((x + w, y, z), (0, 1), d, h), [(d / 2 - .5, 1.1, 1.0, .8)]),
                  (Face((x, y + d, z), (0, -1), d, h), []), (Face((x + w, y + d, z), (-1, 0), w, h), [])):
        wall(f, hs, m)
        for q in hs:
            f.box(*q, -.12, .05, plain('#6A6158', .6)) if q[3] > 2 else window(f, *q)
    box(x - .2, y - .25, z + h, w + .4, d + .45, .15, CAPM())
    if tank:
        water_tank(x + w / 2, y + d / 2, z + h + .15, .7, 1.45)


def chiller(x, y, z, w=3.6, d=1.7, h=1.7, fans=3):
    """An air-cooled chiller: louvred coils, a pale case and fans on top."""
    m, k = plain('#CFD1CD', .5), plain('#4C5053', .7)
    for a in (.1, w - .3):
        box(x + a, y, z, .2, d, .2, concrete())
    box(x, y, z + .2, w, d, h, m, .02)
    for i in range(fans):
        u = x + w * (i + .5) / fans
        lathe([(.42, 0), (.42, .16), (.38, .16), (.38, .05)], k, 28, (u, y + d / 2, z + h + .2))
        box(u - w / fans * .42, y - .014, z + .45, w / fans * .84, .02, h - .5, k, 0)
        for j in range(8):
            box(u - w / fans * .42, y - .03, z + .5 + j * (h - .55) / 8, w / fans * .84, .02, .05, m, 0)
    for i in range(2):
        box(x + w - .006, y + d * (.08 + .46 * i), z + .45, .02, d * .38, h - .5, k, 0)
        for j in range(8):
            box(x + w + .012, y + d * (.08 + .46 * i), z + .5 + j * (h - .55) / 8, .02, d * .38, .05, m, 0)


def pipes(pts, n=2, gap=.22, r=.07):
    """Lagged chilled-water pipes side by side."""
    for i in range(n):
        tube([(a, b + i * gap, c) for a, b, c in pts], r, plain('#D9DADA', .4, .3), 10)


def bays(x0, y0, y1, n, w=2.6, z=.02, axis=1):
    """White parking bay lines."""
    for i in range(n + 1):
        plane(x0 + i * w - .05, y0, x0 + i * w + .05, y1, z, LINE())


def shrubs(x0, x1, y, n, s=1.0, z=.0):
    """A clipped row of shrubs along x."""
    for i in range(n):
        obj(tree_mesh('bush', i % 3), (x0 + (x1 - x0) * (i + .5) / n, y, z), (0, 0, i * 1.7), s * random.uniform(.85, 1.12))


def slab_roof(x, y, w, d, z, m, up=.8):
    """A flat roof: slab edge, screed and parapet. Returns the level to stand things on."""
    box(x - .18, y - .18, z - .02, w + .36, d + .36, .18, CAPM(), .015)
    plane(x, y, x + w, y + d, z + .165, ROOF())
    parapet(x, y, w, d, z + .16, up, m, CAPM(), .16)
    return z + .165


def extrude(side, w, m, bev=.07):
    """A side profile (x, z) pulled w metres wide, centred on y = 0."""
    n = len(side)
    v = [(a, -w / 2, b) for a, b in side] + [(a, w / 2, b) for a, b in side]
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return bevel(obj(mesh('ex', v, fs, m)), bev, 4)


def ambulance(x, y, rot=0):
    """A plain white van ambulance, nose towards +x before rotation."""
    root = link(D.objects.new('amb', None))
    w, L = 1.95, 5.4
    pt, g, red = plain('#EEEEEB', .3, .05, coat=1), glass_window('#0E1418'), plain('#A23A36', .4)
    ps = [extrude([(0, .36), (5.3, .36), (5.4, .62), (5.3, .98), (4.62, 1.2), (3.86, 2.16), (3.6, 2.3), (.12, 2.34), (0, 2.2)], w, pt)]
    ps.append(obj(mesh('ws', [(4.6, -.82, 1.262), (4.6, .82, 1.262), (3.93, .76, 2.108), (3.93, -.76, 2.108)], [(0, 1, 2, 3)], g)))
    for s in (-1, 1):
        y1 = s * (w / 2 + .006)
        ps.append(obj(mesh('sw', [(3.05, y1, 1.3), (4.28, y1, 1.3), (3.78, y1, 2.02), (3.05, y1, 2.02)], [(0, 1, 2, 3)], g)))
        ps.append(obj(mesh('sg', [(.9, y1, 1.42), (2.8, y1, 1.42), (2.8, y1, 2.02), (.9, y1, 2.02)], [(0, 1, 2, 3)], plain('#C9D1D3', .25))))
        ps.append(box(.08, y1 - .004, .92, 4.7, .008, .13, red, 0))
        ps.append(box(5.24, s * .68 - .17, .72, .14, .34, .18, plain('#E9EEF2', .1, coat=1), .03))
        ps.append(box(4.1, s * 1.1 - .07, 1.35, .1, .14, .24, BLACK(), .03))
    ps += [box(3.0, -.62, 2.31, .3, 1.24, .13, plain('#4F6C93', .2, coat=1), .04), box(5.3, -.95, .38, .16, 1.9, .24, BLACK(), .04), box(-.08, -.95, .38, .14, 1.9, .2, BLACK(), .04)]
    tw, hub = wheel(.36, .22)
    for wx in (.95, 4.35):
        for s in (-1, 1):
            ps += [obj(q, (wx, s * (w / 2 - .1), .36), (math.pi / 2 * s, 0, 0)) for q in (tw, hub)]
            ps.append(lathe([(.43, 0), (.43, .02)], BLACK(), 28, (wx, s * (w / 2) + .008, .4), (math.pi / 2, 0, 0)))
    for q in ps:
        q.parent = root
        q.location.x -= L / 2
    root.location, root.rotation_euler = (x, y, .03), (0, 0, rot)


# ── hospital ──────────────────────────────────────────────────────────────────
def sc_hospital():
    surroundings([(-26, 26, 12, 9, 2), (-6, 34, 12, 9, 3), (14, 30, 10, 9, 2), (34, 34, 12, 10, 3), (56, 24, 11, 10, 2), (-46, 40, 11, 10, 2), (4, 58, 12, 9, 2), (46, 60, 12, 9, 2)], 24)
    plane(-14, -17, 48, 21, .01, tiles_floor('#B9B4AA', .5))
    road(-28, -19)
    a, b = PALE(), plaster('#D8D4CB', .28)
    # clinical block and diagnostics annex
    za = block(0, 0, 21.5, 13.4, 3, 3.3, a, bay=3.07, win=(1.9, 1.5), skip=[('f', 0, i) for i in range(1, 5)])
    zb = block(23.4, 1.2, 15.0, 12.2, 2, 3.3, b, bay=3.0, win=(1.9, 1.5))
    box(21.7, 6, .3, 1.5, 3, 6.4, b, 0)
    ca = raised_array(1.0, .75, za, 15, 5, 9, 2.6, 2.9)
    cb = raised_array(24.3, 1.85, zb, 9, 4, 9, 2.6, 2.6)
    anchor('clinical', *ca), anchor('annex', *cb)
    anchor('clinical-pin', 5, 9, ca[2]), anchor('annex-pin', 34, 9, cb[2] + .4)
    chiller(18.55, 2.2, za, 1.9, 3.0, 1.7, 1), chiller(18.55, 6.2, za, 1.9, 3.0, 1.7, 1)
    pipes([(2.5, .55, za + .3), (18.6, .55, za + .3)], 1)
    chiller(35.3, 3.0, zb, 2.0, 3.0, 1.7, 1)
    ac_cube(35.6, 7.4, zb), ac_cube(35.6, 9.0, zb)
    # a plain H plate on the parapet
    v = za - .12
    box(10.05, -.08, v, 1.3, .08, 1.05, plain('#3F6288', .45), .01)
    for q in ((10.4, v + .2, .15, .65), (10.85, v + .2, .15, .65), (10.55, v + .45, .3, .15)):
        box(q[0], -.105, q[1], q[2], .03, q[3], WHITE(), 0)
    # ambulance bay
    f = Face((0, 0, .3), (1, 0), 21.5, 3.3)
    f.box(3.6, 0, 11.2, 2.75, .01, .05, glass_window(), 0)
    for i in range(9):
        f.box(3.6 + i * 1.387, 0, .06, 2.75, .05, .05, CHAR(), 0)
    f.box(3.6, 2.2, 11.2, .06, .05, .05, CHAR(), 0)
    box(2.6, -6.0, 3.45, 13.4, 5.85, .42, plaster('#EAE8E2', .2), .02)
    for x in (3.0, 9.1, 15.2):
        box(x, -5.7, 0, .42, .42, 3.45, GREY())
    ambulance(11.0, -7.4, math.radians(200))
    anchor('ambulance', 11.0, -7.4, 2.3), anchor('critical', 5.5, -.2, 8.2)
    # battery cabinet by the annex wall
    k = plain('#EDEEEC', .35, coat=.4)
    box(26.2, -.9, 0, 3.6, 1.6, .16, concrete())
    for i in range(3):
        box(26.45 + i * 1.06, -.6, .16, 1.02, 1.0, 2.15, k, .025)
        for j in range(6):
            box(26.6 + i * 1.06, -.615, .4 + j * .09, .7, .02, .035, plain('#7E878C', .5), 0)
        box(27.32 + i * 1.06, -.63, 1.2, .04, .04, .35, BLACK(), .005)
    anchor('battery', 28.0, -.6, 1.7)
    car(33.5, -4.6, math.pi / 2, CARS[1]), car(36.4, -4.7, math.pi / 2, CARS[2], 'saloon')
    bays(32.1, -7.4, -2.2, 3, 2.8)
    shrubs(-.0, 2.4, -1.2, 3, 1.1), shrubs(16.4, 25, -1.0, 9, 1.1)
    tree(-7, -2, 'mango', 1.0, 0), tree(-8, 9, 'neem', 1.2, 1), tree(43, 4, 'neem', 1.2, 2), tree(44.5, 14, 'palm', 1.2, 1)
    tree(-6, 17, 'palm', 1.1, 0)
    world(elev=36, azim=236)
    frame((.5, .5, 4.4), (38, 12, 14), az=25, pitch=31, lens=50, fill=.98, up=-.02)


# ── hotel ─────────────────────────────────────────────────────────────────────
def water():
    def go():
        k = Nodes('pool')
        k.link(k.ramp(k.noise(.5, 3), [(.3, '#5E9AA3'), (.7, '#7DB3B8')]), k.p.inputs['Base Color'])
        k.set(Roughness=.04)
        k.bump(k.noise(3.2, 3), .1, .05)
        return k.m
    return mat('pool', go)


def table_set(x, y, z, rot=0, n=4):
    """A round table and its chairs."""
    w, s = plain('#E4E1DA', .4), plain('#7C6A58', .6)
    lathe([(.24, 0), (.24, .03), (.03, .04), (.03, .72), (.42, .72), (.42, .75)], w, 28, (x, y, z), smooth=False)
    for i in range(n):
        t = rot + i * 2 * math.pi / n
        c, q = x + .78 * math.cos(t), y + .78 * math.sin(t)
        for a in (-.18, .18):
            for b in (-.18, .18):
                cyl(c + a, q + b, z, .014, .44, CHAR(), 6)
        o = box(c - .22, q - .22, z + .42, .44, .44, .05, s, .015)
        o.rotation_euler.z = t
        o = box(c - .02 + .2 * math.cos(t), q - .22 + .2 * math.sin(t), z + .47, .04, .44, .4, s, .01)
        o.rotation_euler.z = t


def sunbed(x, y, z):
    """A sun bed with its head towards +y."""
    w, c = plain('#8A7460', .6), plain('#EFEDE7', .7)
    box(x, y, z + .22, .68, 1.9, .07, w), box(x + .04, y + .03, z + .29, .6, 1.22, .08, c, .03)
    for a in (.03, .59):
        for b in (.1, 1.7):
            box(x + a, y + b, z, .06, .06, .22, w, 0)
    o = box(x + .04, y + 1.2, z + .3, .6, .72, .08, c, .03)
    o.rotation_euler.x, o.location.z = math.radians(32), z + .47


def parasol(x, y, z, r=1.35):
    cyl(x, y, z, .025, 2.35, plain('#8A7460', .6), 10)
    lathe([(r, 1.95), (r * .55, 2.2), (.03, 2.42), (.02, 2.4), (r * .55, 2.17), (r - .02, 1.93)], plain('#E9E3D6', .8), 8, (x, y, z), smooth=False)


def sc_hotel():
    surroundings([(-28, 24, 12, 9, 2), (-8, 34, 12, 9, 2), (13, 36, 11, 9, 3), (33, 26, 11, 10, 2), (50, 40, 12, 10, 2), (4, 58, 12, 9, 2)], 22)
    W, Dp, fh, n = 24.0, 14.0, 3.3, 6
    a, wd = PALE(), plain('#8A7460', .6)
    T = block(0, 0, W, Dp, 3, fh, a, bay=4, win=(2.5, 2.35), sill_h=.08, chajja=False, panes=3, cap=False, faces='flb')
    r = Face((W, 0, .3), (0, 1), Dp, 9.9)
    for i in range(3):
        for u in (1.6, 5.4, 9.2):
            r.box(u - .1, i * fh + .75, 2.1, 1.75, 0, .06, CAPM()), r.box(u, i * fh + .85, 1.9, 1.55, .061, .01, glass_window(), 0)
            r.box(u + .92, i * fh + .85, .06, 1.55, .07, .03, CHAR(), 0), r.box(u - .1, i * fh + 2.6, 2.1, .08, .06, .45, CAPM())
    # balconies
    b = W / n
    for k in (1, 2):
        z = .3 + k * fh
        for i in range(n):
            x = i * b + .3
            box(x, -1.45, z - .16, b - .6, 1.45, .16, CAPM())
            railing([(x + .05, -.02, z), (x + .05, -1.38, z), (x + b - .65, -1.38, z), (x + b - .65, -.02, z)], 1.0, plain('#5A5F63', .3, .8), glass=True, post=1.6)
    for i in range(1, n):
        box(i * b - .12, -.32, .3, .24, .32, 9.88, GREY(), .01)
    # roof terrace
    parapet(0, 0, W, Dp, T - .005, .55, a, CAPM(), .16)
    railing([(.3, .08, T + .6), (W - .08, .08, T + .6), (W - .08, Dp - .1, T + .6)], .55, plain('#5A5F63', .3, .8), post=2.0)
    plane(.17, .17, W - .17, Dp - .17, T + .012, tiles_floor('#B5A793', .6))
    c = raised_array(.9, 3.4, T + .012, 17, 4, 9, 2.9, 3.2)
    anchor('panels', *c), anchor('panels-pin', 5, 10.5, c[2] + .4)
    for i, x in enumerate((2.2, 5.6, 9.0, 12.4, 15.8, 19.2)):
        table_set(x, 2.1 + (i % 2) * .35, T + .012, i * .4)
    anchor('terrace', 9.0, 2.1, T + .8)
    for x in (.75, 3.95, 7.3, 10.7, 14.1, 17.5):
        box(x - .35, .4, T + .012, .9, .4, .4, plain('#8F8779', .8))
        obj(tree_mesh('bush', int(x) % 3), (x + .1, .6, T + .38), (0, 0, x), .42)
    headroom(20.75, 9.6, T + .012, 2.9, 3.9, 2.7)
    chiller(21.3, 4.4, T + .012, 1.8, 3.4, 1.6, 1)
    anchor('cooling', 22.2, 6, T + 1.9)
    # pool, deck and garden
    dk, px, py, pw, pd = tiles_floor('#C3B8A6', .5), 5.0, -11.8, 15.5, 6.4
    for q in ((-4, -20, px, 0), (px + pw, -20, 30, 0), (px, -20, px + pw, py), (px, py + pd, px + pw, 0)):
        plane(*q, .02, dk)
    for q in ((px - .35, py - .35, pw + .7, .35), (px - .35, py + pd, pw + .7, .35), (px - .35, py, .35, pd), (px + pw, py, .35, pd)):
        box(q[0], q[1], -.02, q[2], q[3], .1, plain('#DDD8CC', .7), .01)
    plane(px, py, px + pw, py + pd, .005, water())
    anchor('pool', 13.5, -8.5, 0), anchor('laundry', 23.9, 1.8, 2.0)
    for i in range(7):
        sunbed(5.6 + i * 2.25, -4.6, .02)
    for x in (7.05, 11.55, 16.05):
        parasol(x, -3.7, .02, 1.2)
    for i in range(3):
        sunbed(22.6 + 1.3 * i, -9.4, .02)
    shrubs(-.2, 24, -.95, 18, .95, .02)
    tree(-7, -3, 'palm', 1.1, 0), tree(2.6, -8, 'palm', .8, 1), tree(29, -5, 'palm', .95, 2), tree(-7.5, 8, 'mango', 1.2, 0), tree(30, 6, 'neem', 1.2, 1), tree(31, 15, 'palm', 1.1, 0), tree(-5, 17, 'neem', 1.2, 2)
    world(elev=36, azim=236)
    frame((.6, -8.6, 1.5), (23.6, 13, 14.4), az=27, pitch=32, lens=50, fill=.99, up=-.015)


# ── school ────────────────────────────────────────────────────────────────────
def wing(x, y, w, d, floors, side, fh=3.5, c=2.3, bay=3.4, m=None):
    """Classrooms behind an open corridor with columns, on the front ('f') or right ('r')."""
    m = m or PALE()
    T = block(x, y, w, d, floors, fh, m, bay=bay, win=(2.0, 1.5), cap=False) - .165
    L = w if side == 'f' else d
    F = Face((x, y - c, .3), (1, 0), w, fh) if side == 'f' else Face((x + w + c, y, .3), (0, 1), d, fh)
    F.box(0, -.3, L, .3, -c + .11, c - .11, CAPM(), 0)
    n = round(L / bay)
    H = fh * floors
    for i in range(n + 1):
        F.box((L - .38) * i / n, 0, .38, H, -.42, .38, GREY(), .01)
    for k in range(floors):
        if k:
            F.box(0, k * fh - .35, L, .35, -c + .02, c - .06, CAPM(), 0)
            F.box(0, k * fh, L, .85, -.3, .13, m, 0), F.box(0, k * fh + .85, L, .06, -.34, .2, CAPM(), 0)
    F.box(-.18, H - .02, L + .36, .178, -c + .19, c - .01, CAPM(), 0)
    X, Y, W, Q = (x, y - c, w, d + c) if side == 'f' else (x, y, w + c, d)
    plane(X, Y, X + W, Y + Q, T + .168, ROOF())
    parapet(X, Y, W, Q, T + .165, .75, m, CAPM(), .16)
    return T + .17


def sc_school():
    surroundings([(-30, 30, 12, 9, 2), (-10, 38, 12, 9, 2), (14, 34, 11, 9, 2), (36, 40, 11, 10, 2), (54, 28, 12, 10, 2), (0, 62, 12, 9, 2)], 24)
    plane(-7, -60, 60, 17, .008, soil())
    for q in ((9.6, -22, 11.6, -1.0), (9.6, -4.6, 34, -2.4)):
        plane(*q, .02, tiles_floor('#B9B4AA', .5))
    za = wing(0, 2, 32.3, 8.6, 2, 'f')
    zb = wing(0, -21.5, 8.2, 18.6, 2, 'r', bay=3.1)
    ca = raised_array(1.0, .35, za, 24, 4, 9, 2.2, 3.0)
    cb = raised_array(.45, -21.0, zb, 8, 7, 7, 2.0, 3.0)
    anchor('array-back', *ca), anchor('array-front', *cb)
    anchor('back-left', 5, 4, ca[2] - .3), anchor('back-right', 25, 6, ca[2] + .2), anchor('front-low', 5, -19, cb[2] - .6)
    headroom(29.1, 6.2, za, 2.8, 3.8)
    anchor('corridor', 20, -.3, 5.2)
    # basketball court
    cx, cy, cw, cd = 14.5, -20.5, 19, 11.5
    plane(cx - 1.5, cy - 1.5, cx + cw + 1.5, cy + cd + 1.5, .016, concrete('#A9A297', '#8C867C'))
    plane(cx, cy, cx + cw, cy + cd, .024, concrete('#8F8478', '#7B7267'))
    l = LINE()

    def ln(a, b, c, d):
        plane(a, b, c, d, .032, l)
    t = .08
    ln(cx, cy, cx + cw, cy + t), ln(cx, cy + cd - t, cx + cw, cy + cd), ln(cx, cy + t, cx + t, cy + cd - t), ln(cx + cw - t, cy + t, cx + cw, cy + cd - t)
    ln(cx + cw / 2 - t / 2, cy + t, cx + cw / 2 + t / 2, cy + cd - t)
    m = cy + cd / 2
    tube([(cx + cw / 2 + 1.7 * math.cos(q * .1963), m + 1.7 * math.sin(q * .1963), .026) for q in range(32)], .035, l, 4, cyclic=True)
    for s, e in ((1, cx), (-1, cx + cw)):
        tube([(e + s * 1.2 + 5.2 * math.cos(q * math.pi / 24 - math.pi / 2) * s, m + 5.2 * math.sin(q * math.pi / 24 - math.pi / 2), .026) for q in range(25)], .035, l, 4)
        p = plain('#7C8286', .4, .6)
        bar((e - s * .7, m, 0), (e - s * .7, m, 3.2), .14, p), bar((e - s * .7, m, 3.1), (e + s * .5, m, 3.3), .1, p)
        box(e + s * .5 - .03, m - .9, 2.9, .06, 1.8, 1.05, WHITE(), 0)
        tube([(e + s * .78 + .22 * math.cos(q * .524), m + .22 * math.sin(q * .524), 3.05) for q in range(12)], .015, plain('#9A5A3C', .5), 6, cyclic=True)
    anchor('court', cx + 9, m, 0)
    shrubs(12.4, 33, -5.6, 14, 1.0)
    tree(12.9, -7.6, 'neem', .62, 1), tree(23.5, -7.4, 'neem', .7, 2), tree(35.5, -6, 'neem', 1.0, 0), tree(37, 5, 'palm', 1.1, 1), tree(-5, -8, 'mango', 1.1, 2), tree(-6, 5, 'neem', 1.2, 1), tree(-4, 16, 'palm', 1.2, 0), tree(38, -17, 'neem', 1.0, 1)
    compound_wall([(-7, -60), (-7, 17), (60, 17)][::-1], 1.6)
    world(elev=36, azim=236)
    frame((0, -21.5, 6.2), (31.5, 10.5, 10.5), az=24, pitch=33, lens=50, fill=.98, up=-.005)


# ── office ────────────────────────────────────────────────────────────────────
def curtain(f, floors, fh, seed=1, w=1.45):
    """A curtain wall: single panes, some with their blinds down, mullions and pale floor bands."""
    rnd = random.Random(seed)
    n = round(f.w / w)
    b = f.w / n
    for k in range(floors):
        for i in range(n):
            f.box(i * b, k * fh, b, fh, -.12, .04, glass_window(rnd.choice(('#1B2A33', '#1B2A33', '#22323B', '#2B3B43', '#55636A'))), 0)
        f.box(0, (k + 1) * fh - .85, f.w, .85, -.1, .32, plain('#E3E2DD', .45), .01)
    for i in range(n + 1):
        f.box(min(i * b, f.w - .06), 0, .06, floors * fh - .01, -.09, .13, plain('#8C9297', .35, .8), 0)


def sc_office():
    surroundings([(-32, 30, 13, 10, 3), (-10, 38, 13, 9, 2), (14, 36, 12, 10, 3), (38, 34, 13, 10, 2), (58, 30, 11, 10, 3), (4, 62, 12, 9, 2)], 24)
    W, Dp, fh, fl = 27.0, 14.5, 3.4, 3
    a = PALE()
    plane(-9, -18.5, 38, 19, .01, tiles_floor('#B7B2A8', .5))
    plane(-9, -16.6, 38, -3.9, .016, asphalt())
    road(-32, -22)
    box(-.1, -.1, 0, W + .2, Dp + .2, .3, concrete())
    H = fl * fh
    curtain(Face((1.6, 0, .3), (1, 0), W - 3.2, H), fl, fh, 1), curtain(Face((W, 1.6, .3), (0, 1), Dp - 3.2, H), fl, fh, 2)
    for q in ((0, 0), (W - 1.6, 0), (0, Dp - 1.6), (W - 1.6, Dp - 1.6)):
        box(*q, .3, 1.6, 1.6, H, a, .01)
    box(.1, 1.6, .3, 1.0, Dp - 3.2, H, a, 0), box(1.6, Dp - 1.2, .3, W - 3.2, 1.0, H, a, 0)
    T = slab_roof(0, 0, W, Dp, .3 + H, a, .75)
    c = raised_array(1.2, .7, T, 18, 5, 9, 2.1, 3.0)
    anchor('panels', *c)
    for i in range(3):
        chiller(23.6, 1.6 + i * 3.0, T, 1.9, 2.5, 1.6, 1)
    headroom(23.3, 10.5, T, 3.0, 3.4, 2.5, False)
    anchor('plant', 24.5, 5.5, T + 2), anchor('facade', 26.9, 6, 6.6), anchor('lighting', 8, -.1, 5.6)
    # entrance and forecourt
    box(3.4, -2.6, 3.0, 5.2, 2.7, .3, plain('#E3E2DD', .45), .02)
    for x in (3.7, 8.3):
        cyl(x, -2.35, 0, .1, 3.0, ALU())
    shrubs(.2, 3.2, -1.1, 3, 1.0), shrubs(9.0, 26.6, -1.1, 14, 1.0)
    # carport over half the parking
    k = raised_array(9.3, -10.4, .016, 15, 2, 7, 2.6, 5.6)
    anchor('carport', *k), anchor('parking', 3, -7.4, 1.4), anchor('daytime', 17, 8, c[2] + .5)
    bays(-5.6, -10.6, -5.4, 12, 2.7, .024)
    for i, s, q in ((0, 0, 'hatch'), (1, 2, 'saloon'), (3, 1, 'hatch'), (4, 4, 'saloon'), (6, 3, 'saloon'), (7, 0, 'hatch'), (9, 2, 'hatch'), (10, 5, 'saloon'), (11, 4, 'hatch')):
        car(-5.6 + (i + .5) * 2.7, -8.1, -math.pi / 2, CARS[s], q)
    tree(-7, -3, 'neem', .9, 1), tree(-6, 9, 'mango', 1.2, 0), tree(32, 0, 'neem', .95, 2), tree(34, 12, 'palm', 1.2, 1), tree(31, 20, 'mango', 1.2, 0), tree(-7, 19, 'palm', 1.1, 2)
    world(elev=36, azim=236)
    frame((.4, -10.4, 1.6), (26.6, 14, 13.2), az=26, pitch=32, lens=50, fill=1.0, up=.0)


# ── retail ────────────────────────────────────────────────────────────────────
def shopfront(x, y, w, d, h, bays_, m, head=1.5):
    """A room with a glazed front: clear glass, pale floor, displays and ceiling strips."""
    g = h - head
    f = Face((x, y, .3), (1, 0), w, h)
    n = bays_
    b = w / n
    hs = [(i * b + .35, 0, b - .7, g) for i in range(n)]
    wall(f, hs, m, .3)
    for u, v, p, q in hs:
        for i in range(4):
            f.box(u + (p - .07) * i / 3, v, .07, q, -.2, .08, CHAR(), 0)
        f.box(u, v, p, .1, -.2, .081, CHAR(), 0), f.box(u, v + q - .07, p, .07, -.2, .081, CHAR(), 0), f.box(u, v + 2.4, p, .06, -.2, .081, CHAR(), 0)
        quad([f.at(u, v, -.16), f.at(u + p, v, -.16), f.at(u + p, v + q, -.16), f.at(u, v + q, -.16)], clear_glass())
    plane(x + .1, y + .1, x + w - .1, y + d - .1, .32, tiles_floor('#D8D3C8', .8, '#BDB7AB'))
    box(x + .3, y + 7.0, .32, w - .6, .15, g, plaster('#E8E4DA', .1), 0)
    rnd = random.Random(4)
    for i in range(int(w / 2.6)):
        u = x + 1.3 + i * 2.6
        box(u, y + 6.4, .33, 1.8, .5, 1.9, plain(rnd.choice(('#B9A78F', '#D7D2C7', '#8F8B84')), .6))
        box(u + rnd.uniform(-.1, .5), y + 1.7, .33, 1.3, .8, .5, plain(rnd.choice(('#E6E3DC', '#A79A88')), .5))
        box(u + .2, y + 1.9, .84, .6, .4, rnd.uniform(.3, .8), plain(rnd.choice(('#6F757A', '#C9BFAF', '#EDEBE6')), .5), .03)
        for q in (2.2, 4.6):
            box(u, y + q, .3 + g - .1, 1.5, .18, .05, lamp(7), 0)
    return f


def sc_retail():
    surroundings([(-34, 26, 13, 10, 2), (-14, 34, 13, 9, 2), (10, 32, 12, 10, 2), (33, 34, 13, 10, 3), (54, 24, 12, 10, 2), (2, 58, 12, 9, 2)], 22)
    plane(-9, -18.6, 38, 18, .01, tiles_floor('#B7B2A8', .5))
    plane(-9, -15.4, 38, -3.4, .016, asphalt())
    shrubs(-8, 37, -17, 26, 1.0)
    road(-32, -20.5)
    W, Dp, H = 28.0, 15.0, 5.0
    a, g = PALE(), GREY()
    box(-.12, -.12, 0, W + .24, Dp + .24, .3, concrete())
    f = shopfront(0, 0, W, Dp, H, 5, a)
    r = Face((W, 0, .3), (0, 1), Dp, H)
    hs = [(1.0, 0, 4.2, H - 1.5), (8.0, 2.4, 1.6, 1.1), (10.6, 2.4, 1.6, 1.1)]
    wall(r, hs, a, .3)
    for q in hs:
        window(r, *q, panes=3 if q[2] > 3 else 2, chajja=None if q[2] > 3 else CAPM())
    wall(Face((0, Dp, .3), (0, -1), Dp, H), [], a), wall(Face((W, Dp, .3), (-1, 0), W, H), [], a)
    f.box(-.02, H - 1.25, W + .06, 1.0, .0, .16, plain('#77797A', .5), .01)
    f.box(9.6, H - 1.0, 8.8, .5, .16, .05, plain('#E9E7E1', .45), .01)
    box(-.3, -1.7, .3 + H - 1.62, W + .6, 1.7, .22, plain('#DEDDD8', .45), .015)
    T = slab_roof(0, 0, W, Dp, .3 + H, a, .6)
    c = raised_array(.7, .5, T, 20, 6, 8, 1.4, 3.0)
    anchor('panels', *c)
    for i in range(3):
        ac_cube(24.9, 1.2 + i * 1.7, T, 1.2, 1.0, 1.4)
    headroom(24.6, 8.8, T, 2.8, 3.6, 2.4)
    # customer parking
    bays(-3.6, -11.9, -6.7, 14, 2.7, .024)
    for i, s, q in ((1, 0, 'hatch'), (2, 3, 'saloon'), (4, 2, 'hatch'), (6, 1, 'saloon'), (7, 4, 'hatch'), (9, 5, 'hatch'), (10, 2, 'saloon'), (12, 1, 'hatch')):
        car(-3.6 + (i + .5) * 2.7, -9.3, math.pi / 2 if i % 3 else -math.pi / 2, CARS[s], q)
    anchor('parking', 14, -9.3, 1.4)
    for i in range(7):
        scooter(21.4 + i * .95, -4.6, math.pi / 2, ('#5E6A73', '#8B8F92', '#3F4346', '#B9BDBF')[i % 4])
    for x in (.4, 5.9, 11.5, 17.1, 22.7, 27.4):
        pot(x, -.75, .3 - .29, 1.3)
    tree(-6, -1, 'neem', .95, 1), tree(-6, 10, 'mango', 1.2, 0), tree(33, 1, 'neem', .95, 2), tree(35, 12, 'palm', 1.2, 1), tree(30, 20, 'neem', 1.2, 0), tree(-7, 20, 'palm', 1.1, 2)
    world(elev=36, azim=236)
    frame((.2, -7.4, 1.0), (27.8, 14.4, 9.2), az=26, pitch=32, lens=50, fill=1.0, up=.0)


# ── petrol ────────────────────────────────────────────────────────────────────
def dispenser(x, y, z):
    """An unbranded fuel dispenser, faces towards -y and +y."""
    w, g = plain('#E7E7E3', .35, coat=.4), plain('#6E7478', .4, .3)
    box(x - .55, y - .28, z, 1.1, .56, .95, g, .02), box(x - .5, y - .25, z + .95, 1.0, .5, .95, w, .03)
    box(x - .58, y - .3, z + 1.9, 1.16, .6, .16, w, .03)
    for s in (-1, 1):
        box(x - .38, y + s * .255 - .008, z + 1.28, .76, .016, .42, plain('#15191C', .15), 0)
        for q in (-.42, .3):
            box(x + q, y + s * .31 - .04, z + .62, .12, .08, .3, BLACK(), .01)
            tube([(x + q + .06, y + s * .34, z + .7), (x + q + .06, y + s * .5, z + .35), (x + q + .1, y + s * .42, z + .3), (x + q + .06, y + s * .3, z + 1.7)], .017, BLACK(), 8, bez=True)


def sc_petrol():
    surroundings([(-34, 62, 13, 10, 2), (-6, 70, 13, 9, 1), (24, 64, 12, 10, 2), (52, 60, 13, 10, 2)], 47, n=55)
    plane(-16, -16, 46, 23, .01, concrete('#B7B3AA', '#969188'))
    # highway behind the forecourt
    plane(-120, 25, 160, 33, .0, asphalt()), plane(-120, 35, 160, 43, .0, asphalt())
    box(-120, 33, 0, 280, 2, .2, soil(), .02)
    for y0 in (25, 35):
        for y in (y0 + .35, y0 + 7.55):
            plane(-120, y, 160, y + .12, .008, LINE())
        for i in range(-20, 26):
            plane(i * 6, y0 + 3.94, i * 6 + 3, y0 + 4.06, .008, LINE())
    plane(-12, 22.5, -3, 25.2, .004, asphalt()), plane(30, 22.5, 39, 25.2, .004, asphalt())
    truck(4, 28.9, 0, stripe='#5D6B78'), car(24, 27.0, 0, CARS[1], 'saloon'), car(-14, 37, math.pi, CARS[2]), truck(33, 40.8, math.pi, body='#D9D5CA')
    anchor('highway', 24, 27, 1.4)
    for i in range(-14, 22):
        obj(tree_mesh('bush', i % 3), (i * 3.3, 34, .2), (0, 0, i), 1.0)
    # canopy
    W, Dp, zc = 20.6, 14.9, 5.1
    w = plain('#ECEBE6', .4)
    box(.1, .1, zc, W - .2, Dp - .2, .12, plain('#E8E7E2', .5), 0)
    for q in ((0, 0, W, .12), (0, Dp - .12, W, .12), (0, .12, .12, Dp - .24), (W - .12, .12, .12, Dp - .24)):
        box(q[0], q[1], zc - .06, q[2], q[3], 1.0, w, .01)
    s = plain('#5F7F78', .45)
    box(-.012, -.012, zc + .16, W + .024, .02, .16, s, 0), box(W - .008, .01, zc + .16, .02, Dp, .16, s, 0), box(-.012, .01, zc + .16, .02, Dp, .16, s, 0)
    plane(.12, .12, W - .12, Dp - .12, zc + .5, metal_sheet('#CBD0D3', .38, .25, 'x', .03, .5))
    c = raised_array(.45, .3, zc + .51, 17, 6, 5, .5, 3.2)
    anchor('panels', *c), anchor('canopy', 4.5, 2.5, zc + 1.25)
    for x in (2.5, 7.0, 11.5, 16.0):
        for y in (3.4, 10.4):
            box(x, y - .3, zc - .015, 1.6, .5, .014, lamp(5), 0)
    # islands, columns and dispensers
    for y in (3.4, 10.4):
        for x in (3.6, 13.0):
            box(x - .4, y - .6, 0, 4.8, 1.2, .18, concrete('#CFCBC1', '#ADA89E'), .03)
            box(x + 1.75, y - .22, .18, .44, .44, zc - .18, w, .02)
            dispenser(x + .7, y, .18), dispenser(x + 3.2, y, .18)
            for a in (-.55, 4.5):
                cyl(x + a, y - .4, 0, .06, .8, plain('#8D9296', .4, .5), 12), cyl(x + a, y + .4, 0, .06, .8, plain('#8D9296', .4, .5), 12)
    anchor('dispensers', 16.2, 3.4, 1.7)
    car(6.0, 1.5, 0, CARS[0]), car(15.0, 6.2, 0, CARS[3], 'saloon'), scooter(10.2, 2.2, .2)
    # sales building
    X, Y, w2, d2, h2 = 22.6, 1.6, 12.4, 8.4, 3.5
    a = PALE()
    box(X - .1, Y - .1, 0, w2 + .2, d2 + .2, .3, concrete())
    f = shopfront(X, Y, w2, d2, h2, 3, a, .95)
    r = Face((X + w2, Y, .3), (0, 1), d2, h2)
    hs = [(1.6, 1.0, 1.8, 1.4), (5.0, 1.0, 1.8, 1.4)]
    wall(r, hs, a)
    for q in hs:
        window(r, *q, sill=CAPM(), chajja=CAPM())
    wall(Face((X, Y + d2, .3), (0, -1), d2, h2), [], a), wall(Face((X + w2, Y + d2, .3), (-1, 0), w2, h2), [], a)
    box(X - .3, Y - 1.4, .3 + h2 - .9, w2 + .6, 1.4, .18, w, .015)
    T = slab_roof(X, Y, w2, d2, .3 + h2, a, .55)
    k = raised_array(X + .45, Y + .45, T, 8, 3, 8, 1.2, 2.8)
    anchor('sales', X + 6, Y, 2.0), anchor('sales-panels', *k)
    ac_cube(X + 10.6, Y + .8, T), ac_cube(X + 10.6, Y + 2.5, T), water_tank(X + 11.2, Y + 6.8, T, .65, 1.3)
    car(32.0, -3.4, math.pi / 2, CARS[4])
    bays(25.2, -6.0, -.9, 3, 2.7)
    shrubs(37, 45, 4, 6), shrubs(-14, -4, 21, 8)
    # exit kerb, planted strip and lane marks
    box(-13, -9.4, 0, 34, 2.6, .16, concrete('#CFCBC1', '#ADA89E'), .03)
    plane(-12.85, -9.25, 20.85, -6.95, .166, soil()), shrubs(-12.4, 20.4, -8.1, 17, 1.15, .16)
    for x0 in (-6, 21.6):
        plane(x0, -4.6, x0 + 2.0, -4.45, .02, LINE())
    tree(40.5, 6, 'neem', 1.0, 1), tree(42, 17, 'palm', 1.1, 0), tree(-9.5, 17, 'neem', 1.0, 2), tree(-10, 4, 'mango', .9, 0), tree(22.5, 19.6, 'neem', .8, 1)
    world(elev=36, azim=236)
    frame((0, 0, 1.0), (35.2, 14.5, 7.2), az=23, pitch=29, lens=50, fill=.98, up=-.03)


if __name__ == '__main__':
    from runner import run
    run(globals())
