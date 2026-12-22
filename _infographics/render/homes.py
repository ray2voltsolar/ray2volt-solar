"""Homes, and the shared surroundings. `./r3d.sh homes.py home`"""
from lib import *

CAM = {}
WOOD = lambda: plain('#6B4630', .5)


def hills(y=420, seed=2, n=5, h=60):
    """Low hills on the horizon, as around Tirupati."""
    rnd = random.Random(seed)

    def go():
        k = Nodes('hill')
        k.link(k.ramp(k.noise(.03, 8, .7), [(.3, '#6F7B62'), (.7, '#8E947C')]), k.p.inputs['Base Color'])
        k.set(Roughness=1)
        return k.m
    m = mat('hill', go)
    for i in range(n):
        W = 1400
        N = 90
        base = y + i * 130
        ph = [rnd.uniform(0, 6.28) for _ in range(6)]
        V, F = [], []
        for j in range(N + 1):
            x = -W + 2 * W * j / N
            z = h * (.55 + .2 * i) * max(.12, .55 + .3 * math.sin(x * .004 + ph[0]) + .18 * math.sin(x * .011 + ph[1]) + .07 * math.sin(x * .034 + ph[2]) + .03 * math.sin(x * .09 + ph[3]))
            V += [(x, base, 0), (x, base + 90, z)]
        for j in range(N):
            F.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1))
        obj(mesh('hill', V, F, m, smooth=True))


def treeline(y0, y1, x0, x1, n, kinds=('neem', 'mango', 'neem', 'palm'), s=(.9, 1.5)):
    for _ in range(n):
        tree(random.uniform(x0, x1), random.uniform(y0, y1), random.choice(kinds), random.uniform(*s))


def far_houses(spots):
    cols = ['#D8D2C4', '#C9B9A2', '#CBD0D0', '#D9C7B0', '#BFC7C3']
    for i, (x, y, w, d, fl) in enumerate(spots):
        m = plaster(cols[i % 5], .5)
        H = 3.1 * fl
        for f, W in ((Face((x, y), (1, 0), w, H), w), (Face((x + w, y), (0, 1), d, H), d), (Face((x, y + d), (0, -1), d, H), d)):
            hs = []
            n = max(1, int(W / 3))
            for a in range(fl):
                for b in range(n):
                    hs.append((W * (b + .5) / n - .65, a * 3.1 + 1.0, 1.3, 1.25))
            wall(f, hs, m)
            for h in hs:
                window(f, *h, chajja=m)
        box(x, y, H, w, d, .15, concrete(), 0)
        parapet(x, y, w, d, H + .15, .85, m, None, .12)
        water_tank(x + w * .75, y + d * .7, H + .9)
        box(x + w * .75 - .6, y + d * .7 - .6, H, 1.2, 1.2, .9, m, 0)


def hybrid_kit(f, k):
    """A battery cabinet, hybrid inverter, protection boxes and net meter on a clad bay of a wall; k is the conduit's place."""
    shell, dark, grey = plain('#E9EAE8', .32, 0, coat=.4), plain('#22282C', .3), plain('#C6C9CB', .5)
    f.box(.3, .45, 5.0, 3.0, .0, .04, plaster('#857E73', .25), 0)
    f.box(.3, 0, 5.0, .85, .02, .95, concrete('#B5AFA4', '#8F897E'))
    # battery: a floor-standing stack of modules
    f.box(.5, .86, 1.1, .1, .12, .46, dark, 0)
    for i in range(4):
        f.box(.45, .95 + i * .46, 1.2, .452, .08, .55, shell, .03)
    f.box(.45, 2.79, 1.2, .16, .08, .55, dark, .03)
    f.box(.9, 2.86, .3, .025, .631, .003, plain('#3FA06B', .4), 0)
    anchor('battery', *f.at(1.05, 1.9, .64)), anchor('battery-top', *f.at(1.05, 2.6, .64)), anchor('battery-low', *f.at(1.05, 1.2, .64))
    # hybrid inverter
    f.box(k - .02, 1.75, 1.05, 1.2, .07, .32, shell, .06)
    f.box(k + .22, 2.45, .57, .28, .391, .004, dark, 0)
    f.box(k + .04, 1.95, .93, .022, .391, .003, plain('#8A9196', .4), 0)
    anchor('inverter', *f.at(k + .5, 2.3, .4))
    # protection boxes, then the two-way meter
    f.box(3.15, 1.95, .48, .72, .05, .2, grey, .012), f.box(3.75, 1.95, .48, .72, .05, .2, grey, .012)
    f.box(4.45, 1.85, .6, .9, .05, .24, plain('#D9DAD6', .5), .012)
    f.box(4.54, 2.18, .42, .42, .291, .004, dark, 0)
    anchor('meter', *f.at(4.75, 2.35, .3))
    c = plain('#B4B9BC', .4, .5)
    for u in (k + .25, k + .75, 3.39, 3.99, 4.75):
        tube([f.at(u, 1.98, .12), f.at(u, 1.4, .12)], .025, c, 8)
    f.box(1.68, 1.3, 3.3, .1, .05, .14, c, .005)


# ── a home ────────────────────────────────────────────────────────────────────
def house_model(battery=False, lit=False, panels=(7, 2), px=.45):
    """Two storeys, a car porch, a balcony and a terrace with a raised array."""
    W, Dp, F = 9.6, 10.4, 3.15
    a, b, c = plaster('#ECE7DD', .28), plaster('#8C8579', .3), plaster('#D9D1C2', .3)
    fr = plain('#33373B', .4, .4)
    sill, ch = concrete('#CFCAC0', '#AAA498'), plaster('#ECE7DD', .5)
    L = 5 if lit else False
    H = 2 * F
    P = 3.3                                        # porch width, left bay
    # plinth and slabs
    box(-.15, -.15, 0, W + .3, Dp + .3, .45, concrete('#A8A196', '#7F786C'))
    z0 = .45
    # ground floor front: porch bay set back 4.6 m, living room forward
    f1 = Face((P, 0, z0), (1, 0), W - P, F)
    ws = [(1.0, .75, 2.2, 1.65), (4.3, .75, 1.2, 1.65)]
    wall(f1, ws, a)
    for w in ws:
        window(f1, *w, fr, panes=3 if w[2] > 2 else 2, sill=sill, chajja=ch, lit=L, transom=True)
    fp = Face((0, 4.8, z0), (1, 0), P, F)
    wall(fp, [(1.1, 0, 1.15, 2.2)], c)
    fp.box(1.1, 0, 1.15, 2.2, -.12, .05, WOOD())
    for i in range(4):
        fp.box(1.2, .15 + i * .5, .95, .4, -.075, .02, WOOD(), .01)
    fp.box(2.05, 1.0, .04, .3, -.05, .05, ALU())
    s1 = Face((P, 4.8, z0), (0, -1), 4.8, F)
    wall(s1, [(1.6, .9, 1.4, 1.4)], a)
    window(s1, 1.6, .9, 1.4, 1.4, fr, sill=sill, lit=L)
    # right side wall, both floors
    r = Face((W, 0, z0), (0, 1), Dp, H)
    rs = [(1.2, .9, 1.5, 1.4), (4.6, .9, 1.2, 1.4), (7.9, 1.5, .7, .7), (1.2, F + .9, 1.5, 1.4), (4.6, F + .9, 1.5, 1.4), (7.9, F + 1.5, .7, .7)]
    shown = [(i, w) for i, w in enumerate(rs) if not (battery and i in (0, 1))]     # the hybrid kit needs that wall
    wall(r, [w for _, w in shown], a)
    for i, w in shown:
        window(r, *w, fr, sill=sill, chajja=ch, lit=L if i in (0, 3, 4) else False)
    # left side
    l = Face((0, Dp, z0), (0, -1), Dp - 4.8, F)
    ls = [(1.0, .9, 1.3, 1.4), (3.4, .9, 1.3, 1.4)]
    wall(l, ls, a)
    for w in ls:
        window(l, *w, fr, sill=sill, chajja=ch, lit=L)
    l2 = Face((0, Dp, z0 + F), (0, -1), Dp, F)
    ls = [(1.0, .9, 1.3, 1.4), (4.0, .9, 1.5, 1.4), (7.6, .9, 1.5, 1.4)]
    wall(l2, ls, a)
    for i, w in enumerate(ls):
        window(l2, *w, fr, sill=sill, chajja=ch, lit=L if i else False)
    wall(Face((W, Dp, z0), (-1, 0), W, H), [], a)
    # porch columns, slab and beam
    for x, y in ((.02, .05), (.02, 4.3)):
        box(x, y, z0, .35, .35, F, b)
    box(-.35, -.55, z0 + F - .32, W + .75, .5 + .1, .32, ch, .015)
    box(.03, .03, z0 + F - .16, W - .06, Dp - .06, .16, ch, 0)
    # upper front: bedroom glazing behind a balcony, and a clad fin
    B = 1.5
    f2 = Face((0, B, z0 + F), (1, 0), 5.9, F)
    w2 = [(.7, 0, 2.4, 2.45), (4.0, .75, 1.3, 1.65)]
    wall(f2, w2, a)
    for w in w2:
        window(f2, *w, fr, panes=3 if w[2] > 2 else 2, lit=L, transom=w[2] < 2)
    fs = Face((5.9, B, z0 + F), (0, -1), B, F)
    wall(fs, [], b)
    f3 = Face((5.9, 0, z0 + F), (1, 0), W - 5.9, F)
    w3 = [(.75, .7, 2.2, 1.75)]
    wall(f3, w3, b)
    window(f3, *w3[0], fr, panes=3, sill=sill, lit=L)
    f3.box(.6, .55, 2.5, .1, 0, .45, ch), f3.box(.6, 2.5, 2.5, .1, 0, .45, ch)
    f3.box(.6, .55, .1, 2.05, 0, .45, ch), f3.box(3.0, .55, .1, 2.05, 0, .45, ch)
    railing([(.05, 1.5, z0 + F), (.05, .05, z0 + F), (5.85, .05, z0 + F)], 1.0, plain('#4A4E52', .3, .8), glass=True)
    box(-.2, -.2, z0 + F - .02, 6.1, 1.75, .06, tiles_floor('#A89F92', .5), 0)
    # terrace slab, parapet, headroom
    T = z0 + H
    box(-.3, -.3, T - .12, W + .6, Dp + .6, .2, ch, .02)
    plane(0, 0, W, Dp, T + .085, concrete('#B9B4AA', '#8E887D'))
    parapet(0, 0, W, Dp, T + .08, .92, a, sill)
    hx, hy = 6.4, 6.9
    for f, hs in ((Face((hx, hy, T), (1, 0), 3.0, 2.6), [(.4, .1, .95, 2.05)]), (Face((hx + 3.0, hy, T), (0, 1), 3.3, 2.6), [(1.0, 1.2, 1.0, .8)]), (Face((hx, hy + 3.3, T), (0, -1), 3.3, 2.6), [(1.0, 1.2, 1.0, .8)])):
        wall(f, hs, c)
        for w in hs:
            if w[3] > 2:
                f.box(*w, -.1, .05, plain('#5D4A3B', .6))
            else:
                window(f, *w, fr)
    box(hx - .2, hy - .3, T + 2.6, 3.4, 3.8, .16, ch)
    water_tank(hx + 1.0, hy + 1.3, T + 2.76, .62, 1.3)
    # the array faces the camera, clear of the headroom
    z = T + .08
    cols, rows = panels
    c0 = raised_array(px, .75, z, cols, rows, 13, 1.9)
    anchor('panels', *c0)
    anchor('panels-left', 1.8, 2.2, c0[2] - .1)
    pvc = plain('#D5D5D2', .5)
    k = 1.9 if battery else 3.26                  # where the conduit comes down the right wall
    ex = px + cols * 1.13                         # the array's right-hand end
    tube([(ex, 1.3, z + 1.9), (ex, 1.3, z + .06), (ex, k, z + .06), (W - .17, k, z + .06), (W - .17, k, z + 1.02), (W + .09, k, z + 1.02), (W + .09, k, 2.8 if battery else 2.4)], .022, pvc, 8)
    r2 = Face((W, 0, 0), (0, 1), Dp, 4)
    if battery:
        hybrid_kit(r2, k)
    else:
        inv = plain('#E4E6E7', .35, 0, coat=.4)
        r2.box(3.0, 1.75, .52, .62, .03, .19, inv, .03)
        r2.box(3.14, 2.1, .24, .12, .22, .004, plain('#15191C', .15), 0)
        r2.box(3.02, 1.83, .48, .02, .221, .004, plain('#F0A202', .4), 0)
        r2.box(3.75, 1.85, .34, .42, .03, .13, plain('#C6C9CB', .5), .01)
        r2.box(4.2, 1.85, .3, .42, .03, .13, plain('#C6C9CB', .5), .01)
        r2.box(6.5, 1.35, .6, .75, .03, .28, plain('#D9DAD6', .5), .012)
        r2.box(6.62, 1.65, .36, .32, .311, .004, plain('#22282C', .3), 0)
        anchor('inverter', W + .2, 3.26, 2.06)
        anchor('meter', W + .3, 6.8, 1.8)
    ac_unit(r, 6.3, F + .55), ac_unit(r, 3.35, F + .55)
    anchor('home', 6.5, 0, 2.0)
    anchor('roof', 5, 4, T)
    if lit:
        point(P / 2, 2.6, z0 + F - .5, 120, '#FFD9A0', .12)
        point(3.0, .9, z0 + 2 * F - .5, 45, '#FFD9A0', .1)


def home_site(lit=False, open_right=False):
    """Plot, street, back lane and neighbours. open_right leaves out the tree that would block a view from the right."""
    g = grass_ground()
    plane(-900, -400, 900, 900, -.02, g)
    # plot
    plane(-3.2, -6.0, 13.6, 13.6, .02, tiles_floor('#B8AFA2', .4))
    plane(-2.9, -5.6, 1.0 - 2.4, 13, .03, g), plane(5.2, -5.6, 13.2, -1.2, .03, g)
    plane(-60, -14.5, 80, -8.0, .0, asphalt())
    plane(-60, -8.0, 80, -6.4, .035, tiles_floor('#A9A49B', .3))
    box(-60, -8.12, 0, 140, .14, .13, concrete(), .02)
    for i in range(-14, 20):
        plane(i * 4, -11.3, i * 4 + 2, -11.17, .006, plain('#D9D7CF', .8))
    w = plaster('#E3DCCE', .4)
    compound_wall([(-3.2, 13.6), (-3.2, -6.0), (-.3, -6.0)], 1.35, w)
    compound_wall([(3.9, -6.0), (13.6, -6.0), (13.6, 13.6)], 1.35, w)
    compound_wall([(13.6, 13.6), (-3.2, 13.6)], 1.7, w)
    gate(-.1, 3.7, -6.0)
    for x, y, s in ((6.2, -4.8, 1.0), (7.5, -4.9, 1.2), (8.9, -4.8, .95), (10.2, -4.9, 1.2), (11.6, -4.8, 1.05), (12.6, -3.3, 1.0), (-2.4, -4.0, 1.1), (-2.4, -2.2, .9), (-2.4, .1, 1.1)):
        obj(tree_mesh('bush', int(x) % 3), (x, y, .02), (0, 0, x), s)
    for x in (4.0, 4.7):
        pot(x, -.7, .0, 1.1)
    pot(-.0, -.5), pot(9.9, -.6, 0, 1.2)
    tree(-7.5, 3.5, 'mango', .95, 0), tree(-8.5, 13.4, 'palm', 1.05, 1), tree(17.5, 11, 'palm', 1.15, 2), tree(21, 23, 'mango', 1.0, 1)
    if not open_right:
        tree(19, 1.0, 'neem', .9, 2)
    tufts(5.2, -5.6, 13.2, -1.3, 1600), tufts(-16, -6, -3.6, 12, 1500), tufts(14, -6, 26, 10, 1800)
    # a lane behind the plot, and the neighbours beyond it
    plane(-90, 16.4, 110, 20.6, .0, asphalt())
    for y in (15.6, 20.6):
        plane(-90, y, 110, y + .8, .012, concrete('#ADA79B', '#857F74'))
    far_houses([(-24, 23, 9, 8, 2), (24, 25, 10, 9, 2), (-11.5, 24, 9.5, 8, 1), (5, 24, 11, 9, 2), (-40, 24, 10, 10, 2), (42, 24, 11, 9, 1), (28, 44, 10, 8, 2), (12, 43, 10, 9, 1), (-6, 42, 11, 9, 2), (-23, 43, 10, 9, 1), (-42, 44, 11, 9, 2), (-20, -2, 8, 9, 2)])
    n = plaster('#CFC7B8', .5)
    for x0, x1 in ((-26, -13), (-12.6, 1.2), (3.6, 17.6), (22.5, 36)):
        compound_wall([(x0, 36), (x0, 22), (x1, 22), (x1, 36)], 1.3, n)
    for x, y in ((-13.8, 23.4), (-.4, 23.6), (18.8, 24), (-14, 35), (2.4, 35), (18.5, 38)):
        obj(tree_mesh('bush', int(abs(x)) % 3), (x, y, .02), (0, 0, x), 1.3)
    for x, y, k, q in ((-1.6, 33, 'mango', .7), (20.2, 30, 'neem', .8), (-28, 38, 'neem', 1), (3.3, 40, 'palm', 1), (24, 40, 'mango', .9)):
        tree(x, y, k, q)
    treeline(56, 130, -110, 130, 90)
    hills()


def lane_line(xs, y=21.3, h=8.2):
    """Poles and sagging wires along a lane. Returns the wire points of the first pole."""
    ends = [power_pole(x, y, h, math.pi / 2) for x in xs]
    for a, b in zip(ends, ends[1:]):
        for p, q in zip(a, b):
            sagline(p, q, .6)
    return ends[0]


def sc_home(battery=False, lit=False):
    home_site(lit)
    house_model(battery, lit)
    e = lane_line((-3.4, 30), 15.2)
    lane_line((-3.4, -36), 15.2)
    sagline(e[0], (9.3, 10.42, 6.4), .3, .014)
    anchor('grid', -3.4, 15.2, 7.8)
    anchor('street', 3, 18.5, 0)
    anchor('headroom', 7.4, 6.9, 8.4)
    anchor('terrace', 2.6, .5, 6.85)
    anchor('front', 3.6, 1.5, 6.1)
    anchor('panels-right', 7.3, 2.2, 9.1)
    anchor('panels-back', 5.0, 4.6, 9.65)
    car(1.65, 1.4, -math.pi / 2, '#C9CDD0')
    world(elev=36, azim=236)
    frame((-.4, -.4, 4.2), (10, 9.5, 10.4), az=28, pitch=27, lens=50, fill=.93, up=-.02)


def sc_home_3kw():
    """The same house with six modules, 3 kW: for the pictures that say 3 kW or 240 to 300 sq ft."""
    home_site()
    house_model(panels=(3, 2), px=3.1)
    e = lane_line((-3.4, 30), 15.2)
    lane_line((-3.4, -36), 15.2)
    sagline(e[0], (9.3, 10.42, 6.4), .3, .014)
    anchor('grid', -3.4, 15.2, 7.8)
    anchor('headroom', 7.4, 6.9, 8.4)
    anchor('terrace', 1.4, 2.6, 6.85)
    anchor('front', 3.6, 1.5, 6.1)
    anchor('beside', 7.6, 2.0, 6.85)               # the open terrace next to the array
    world(elev=36, azim=236)
    frame((1.7, -.2, 5.9), (8.3, 4.6, 10.3), az=30, pitch=27, lens=50, fill=.97)


def sc_home_hybrid():
    """The same house from its right-hand side, where the battery and inverter hang."""
    home_site(open_right=True)
    house_model(True, panels=(7, 3))
    e = lane_line((1.0, -34), 15.2)
    lane_line((1.0, 34), 15.2)
    sagline(e[0], (9.3, 10.42, 6.4), .3, .014)
    anchor('grid', 1.0, 15.2, 7.8)
    anchor('panels-right', 7.6, 2.2, 9.1)
    anchor('home', 9.6, 6.0, 5.4)
    car(1.65, 1.4, -math.pi / 2, '#C9CDD0')
    world(elev=38, azim=164)
    EXPOSURE['v'] = -.45
    frame((1.0, .0, .9), (10, 6.2, 10.5), az=50, pitch=25, lens=42, fill=.97)


# ── an apartment block ────────────────────────────────────────────────────────
def sc_apartment():
    W, Dp, N, F, B = 27, 15, 5, 3.1, 27 / 8
    ground()
    road(-19, -11)
    plane(-7, -10.6, 35, 24, .01, tiles_floor('#B4ADA1', .5))
    m, c, ch = plaster('#E8E3D9', .3), plaster('#A9A296', .3), concrete('#D3CFC6', '#B3AEA3')
    bal = (1, 2, 5, 6)
    T = block(0, 0, W, Dp, N, F, m, bay=B, z=.6, skip=[('f', a, i) for a in range(N) for i in bal])
    f = Face((0, 0, .6), (1, 0), W, F * N)
    fr = plain('#3A3F44', .4, .4)
    for a in range(N):
        for i in (1, 5):
            u, v = i * B + .1, a * F
            for q in (0, 1):
                window(f, u + .55 + q * B, v + .12, 2.1, 2.2, fr, panes=2, inset=-.06)
            if a:
                f.box(u, v - .12, 2 * B - .2, .2, .0, 1.5, ch)
                z = .6 + v + .08
                railing([(u + .05, -.05, z), (u + .05, -1.42, z), (u + 2 * B - .25, -1.42, z), (u + 2 * B - .25, -.05, z)], 1.0, plain('#5A6065', .4, .6), glass=True)
    for i in (1, 3, 5, 7):
        f.box(i * B - .12, 0, .24, F * N, .0, 1.55, c, .01)
    f.box(3 * B + .12, F * N - .5, 2 * B - .24, .3, 0, .9, ch)
    # stair and lift headrooms with the tanks on top
    for x, h in ((3.2, 3.0), (18.6, 4.3)):      # the taller one holds the lift machine
        hs = [(.5, .1, 1.0, 2.05), (2.6, h - 1.5, 1.2, .9)]
        g = Face((x, 11.1, T), (1, 0), 5, h)
        wall(g, hs, m)
        g.box(*hs[0], -.1, .05, plain('#5D4A3B', .6)), window(g, *hs[1], fr)
        wall(Face((x + 5, 11.1, T), (0, 1), 3.5, h), [], m), wall(Face((x, 14.6, T), (0, -1), 3.5, h), [], m)
        wall(Face((x + 5, 14.6, T), (-1, 0), 5, h), [], m)
        box(x - .2, 10.8, T + h, 5.4, 4.0, .16, ch)
        for q in (1.2, 2.55, 3.9):
            water_tank(x + q, 12.9, T + h + .16, .58, 1.3)
    a = raised_array(.65, .75, T, 11, 4, 11, 2.5)
    b = raised_array(13.7, .75, T, 11, 4, 11, 2.5)
    anchor('panels', *a), anchor('panels-right', *b), anchor('terrace', 13.4, .6, T + .8), anchor('headroom', 6, 11, T + 2.6)
    w = plaster('#DAD3C5', .4)
    compound_wall([(-7, 24), (-7, -10.4), (9, -10.4)], 1.6, w), compound_wall([(15, -10.4), (35, -10.4), (35, 24), (-7, 24)], 1.6, w)
    gate(9.2, 14.8, -10.4, 1.6)
    for x, y, r, q, k in ((31.5, 3, math.pi / 2, '#C6CACD', 'hatch'), (31.5, 9, math.pi / 2, '#7C8388', 'saloon'), (-4, 1, math.pi / 2, '#E4E5E3', 'hatch'), (19, -7, 0, '#D9DBDB', 'saloon')):
        car(x, y, r, q, k)
    # neighbours: another block and lower houses
    n = plaster('#D9D1C3', .45)
    R = block(-36, 6, 22, 13, 4, 3.1, n, bay=3.1, z=.4)
    water_tank(-20, 15, R + .1), rack_rows(-34, 8, R, 15, 2, 5)
    R = block(6, 38, 26, 13, 4, 3.1, plaster('#DFDAD0', .45), bay=3.2, z=.4)
    for x in (10, 11.6, 24):
        water_tank(x, 48.8, R + .1)
    rack_rows(8, 39.2, R, 18, 1, 5, high=3)
    far_houses([(-32, 30, 12, 10, 2), (-16, 32, 11, 10, 3), (41, 8, 11, 10, 2), (42, 26, 11, 10, 3), (38, 46, 12, 10, 2), (-14, 45, 12, 10, 2), (-34, 44, 12, 10, 3), (8, 63, 12, 10, 2), (26, 64, 12, 9, 2), (-30, 74, 12, 10, 2), (-10, 72, 12, 10, 3), (-50, 63, 12, 10, 2), (-52, 40, 11, 10, 2), (44, 68, 12, 10, 2), (-24, 92, 12, 10, 2), (-2, 90, 12, 10, 2), (20, 88, 12, 10, 3), (-52, 84, 12, 10, 2), (42, 92, 12, 10, 2)])
    for y in (57, 84):
        plane(-90, y, 110, y + 4.5, .0, asphalt())
    for x, y, k, q in ((-10, 5, 'neem', 1.1), (-10.5, 20, 'mango', 1.1), (-3, 27, 'neem', 1.2), (14, 29, 'mango', 1), (26, 29, 'neem', 1.1), (38, 3, 'palm', 1.2), (38, 21, 'neem', 1.1), (-18, 24, 'palm', 1.2), (1, 33, 'palm', 1.2), (-19, 50, 'mango', 1), (0, 80, 'neem', 1.1), (-16, 81, 'palm', 1.2), (33, 80, 'mango', 1.1), (-36, 70, 'neem', 1.2), (4, 70, 'mango', 1)):
        tree(x, y, k, q)
    treeline(104, 190, -150, 150, 110)
    hills()
    world(elev=36, azim=236)
    frame((-.2, -.5, 12.6), (27.2, 13, 21), az=26, pitch=29, lens=50, fill=.95, up=-.01)


# ── a small town ──────────────────────────────────────────────────────────────
def bake(fn, *a, **k):
    """Build something once and return it as one mesh, so it can be placed many times for free."""
    old = set(D.objects)
    fn(*a, **k)
    new = [o for o in D.objects if o not in old]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    V, verts, FS, MI, SM, UV, mats = 0, [], [], [], [], [], []
    for o in new:
        if o.type not in ('MESH', 'CURVE', 'FONT'):
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        verts += [tuple(mw @ v.co) for v in me.vertices]
        slots = []
        for x in me.materials:
            x = x.original if x else None
            if x not in mats:
                mats.append(x)
            slots.append(mats.index(x))
        uv = me.uv_layers.active
        for p in me.polygons:
            FS.append(tuple(V + i for i in p.vertices))
            MI.append(slots[p.material_index] if slots else 0)
            SM.append(p.use_smooth)
            UV += [tuple(uv.data[i].uv) for i in p.loop_indices] if uv else [(0, 0)] * len(p.vertices)
        V += len(me.vertices)
        e.to_mesh_clear()
    for o in new:
        D.objects.remove(o)
    me = mesh('baked', verts, FS, mats, UV)
    me.polygons.foreach_set('material_index', MI)
    me.polygons.foreach_set('use_smooth', SM)
    return me


def town_house(w, d, fl, cols, rows, color, raised=True, tilt=12):
    """A plain flat-roofed house at the origin with its roof covered in panels."""
    T = block(0, 0, w, d, fl, 3.1, plaster(color, .4), bay=3.3, z=.3, faces='flr', skip=[('f', 0, 1)])
    Face((0, 0, .3), (1, 0), w, 3).box(w / max(1, round(w / 3.3)) + 1.0, 0, 1.1, 2.1, .0, .04, WOOD())
    hx, hy = w - 3.2, d - 2.9
    m = plaster(color, .5)
    box(hx, hy, T, 2.9, 2.6, 2.4, m, 0), box(hx - .15, hy - .2, T + 2.4, 3.2, 2.95, .14, concrete('#D3CFC6', '#B3AEA3'), 0)
    box(hx + .4, hy - .03, T, .9, .04, 2.0, WOOD(), 0)
    water_tank(hx + 1.6, hy + 1.4, T + 2.54, .55, 1.2)
    x0 = (w - cols * (PW + .022)) / 2
    if raised:
        raised_array(x0, .35, T, cols, rows, tilt, 1.7, 3.2)
    else:
        rack_rows(x0, .45, T, cols, 1, 4, tilt, rows, .5)


def school(w=34):
    """Two storeys, an open corridor along the front, and a dusty playground."""
    m = plaster('#E6DFCF', .35)
    T = block(0, 0, w, 9, 2, 3.4, m, bay=3.4, z=.5, win=(1.5, 1.4), chajja=False)
    ch = concrete('#D3CFC6', '#B3AEA3')
    for a in (1, 2):
        box(-.1, -2.3, .5 + 3.4 * a - .16, w + .2, 2.3, .16, ch, 0)
    for i in range(11):
        box(i * (w - .35) / 10, -2.25, .3, .35, .35, 6.9, m, 0)
    box(0, -2.2, 3.95, w, .12, .85, m, 0), box(-.1, -2.4, 0, w + .2, 2.4, .4, ch, 0)
    box(-.1, -2.3, 7.3, w + .2, .14, .75, m, 0)
    box(w / 2 - 4, -2.3, 8.05, 8, .14, .45, m, 0)
    text('SCHOOL', .8, plain('#4C545C', .6), (w / 2, -2.32, 7.88), depth=.02)
    raised_array(.5, .4, T, 28, 3, 12, 1.5, 3.4)


def hospital(w=27, d=15):
    """Four storeys with ribbon windows, a porch and an H plate."""
    m, g = plaster('#EEEDE8', .2), plain('#5E7F86', .5)
    T = block(0, 0, w, d, 4, 3.4, m, bay=3.4, z=.5, ribbon=True, chajja=False, panes=3, win=(2, 1.5))
    f = Face((0, 0, .5), (1, 0), w, 13.6)
    f.box(w / 2 - 2.6, 0, 5.2, 14.9, 0, .5, m, .01)
    f.box(w / 2 - 1.05, 11.05, 2.1, 2.1, .5, .08, plain('#35587A', .5), .01)
    text('H', 1.75, WHITE(), (w / 2, -.6, .5 + 12.1), depth=.02)
    text('HOSPITAL', .95, g, (w / 2, -.55, 10.6), depth=.03)
    f.box(w / 2 - 4, 3.0, 8, .35, 0, 5, concrete('#D3CFC6', '#B3AEA3'))
    for x in (w / 2 - 3.7, w / 2 + 3.4):
        box(x, -4.8, 0, .35, .35, 3.6, m, 0)
    f.box(w / 2 - 2, 0, 4, 2.7, .5, .05, glass_window(), 0)
    raised_array(.7, .5, T, 22, 5, 9, 1.7, 3.4)
    box(w - 5, d - 3.2, T, 4, 2.8, 2.6, m, 0), water_tank(w - 3.8, d - 1.8, T + 2.6), water_tank(w - 2.2, d - 1.8, T + 2.6)


def shop_row(n=8, bay=4.4):
    """A single-storey parade with roller shutters, awnings and plain signboards."""
    W = n * bay
    m = plaster('#E1DACC', .4)
    box(0, 0, 0, W, 8, 4.0, m, 0), box(-.1, -1.2, 0, W + .2, 1.2, .25, concrete(), 0)
    sh, ch = metal_sheet('#9BA2A6', .5, .12, 'z', .02, .4), concrete('#D3CFC6', '#B3AEA3')
    cols = ['#5F7480', '#8C7B62', '#6D7A68', '#7E8589', '#94705C', '#566776']
    names = ['MEDICALS', 'KIRANA', 'TEXTILES', 'HARDWARE', 'BAKERY', 'MOBILES', 'TIFFINS', 'STATIONERY']
    for i in range(n):
        x = i * bay
        box(x + .35, -.03, .25, bay - .7, .04, 2.5, glass_window() if i % 3 == 0 else sh, 0)
        box(x + .15, -.16, 3.05, bay - .3, .16, .8, plain(cols[i % 6], .6), 0)
        text(names[i % 8], .5, WHITE(), (x + bay / 2, -.17, 3.45), depth=.01)
        q = [(x + .2, -.02, 2.98), (x + bay - .2, -.02, 2.98), (x + bay - .2, -1.5, 2.55), (x + .2, -1.5, 2.55)]
        quad(q[::-1], plain(('#CFC8B8', '#B9BDB9')[i % 2], .8))
    box(-.2, -.2, 4.0, W + .4, 8.4, .16, ch, 0)
    parapet(0, 0, W, 8, 4.16, .6, m, ch, .14)
    rack_rows(.6, .45, 4.16, int((W - 1.2) / (PW + .022)), 1, 4, 11, 3, .7)


def town_shed():
    f, L = shed(0, 0, 36, 20, 7, 6, doors=((4, 4.5, 4.6), (27, 4.5, 4.6)))
    shed_array(f, 6, .9, .6, 30, 4)


def sc_town():
    plane(-900, -400, 900, 900, -.03, soil())
    P, Q, RX, RY = 43, 30, 7, 7.5                # block pitch, and road widths
    I, J = range(-3, 3), range(-2, 7)
    for j in J:
        plane(-140, j * Q - RY, 140, j * Q, .0, asphalt())
        plane(-140, j * Q - RY - .9, 140, j * Q - RY, .02, concrete('#B5AFA3', '#8D877C')), plane(-140, j * Q, 140, j * Q + .9, .02, concrete('#B5AFA3', '#8D877C'))
    for i in I:
        plane(i * P - RX, -70, i * P, 220, .012 if i % 2 else .014, asphalt())
    V = [(9.6, 10, 2, 7, 3, '#E9E4DA'), (10.4, 10, 1, 8, 3, '#DDD3C3'), (9.0, 10.4, 2, 7, 3, '#D8D8D4'), (11, 10, 2, 8, 3, '#EAE6DF'), (9.6, 10, 3, 7, 3, '#DCD2C0'), (10.4, 10.2, 2, 8, 3, '#CFC6B6'), (8.6, 10, 1, 6, 3, '#E4DED2')]
    H = [(v[0], bake(town_house, *v[:5], v[5], k != 5)) for k, v in enumerate(V)]
    big = {(0, 0): ('shed', bake(town_shed), 0, 1.6), (0, 1): ('school', bake(school), 1, 11.5), (-1, 1): ('hospital', bake(hospital), 4, 6.2)}
    row = bake(shop_row)
    cars = [bake(car, 0, 0, 0, c, k) for c, k in (('#D9DBDB', 'hatch'), ('#6E767C', 'saloon'), ('#B9BDBF', 'hatch'))]
    pole = bake(power_pole, 0, 0, 7.6, math.pi / 2)
    rnd = random.Random(11)
    for j in J:
        for i in I:
            x0, y0 = i * P, j * Q
            x1 = x0 + P - RX
            if (i, j) in big:
                name, me, dx, dy = big[i, j]
                plane(x0 + .9, y0 + .95, x1 - .9, y0 + Q - RY - .95, .015, concrete('#B7B0A4', '#918A7E') if name != 'school' else soil())
                obj(me, (x0 + dx, y0 + dy, 0))
                anchor(name, x0 + dx + 14, y0 + dy + 3, 9)
                continue
            rows = [y0 + 1.6, y0 + 12.2]
            if (i, j) == (-1, 0):
                obj(row, (x0 + .5, y0 + 2.4, 0))
                anchor('shops', x0 + 18, y0 + 2, 4)
                rows = rows[1:]
            for y in rows:
                x = x0 + rnd.uniform(.3, .9)
                while True:
                    w, me = rnd.choice(H)
                    if x + w > x1 - .2:
                        break
                    if rnd.random() < .1 and j:            # a plot left as a small garden
                        plane(x, y, x + w, y + 9.5, .02, grass_ground())
                        for q in (.25, .72):
                            tree(x + w * q, y + rnd.uniform(3, 7), rnd.choice(('mango', 'palm', 'neem')), rnd.uniform(.7, .95))
                    else:
                        obj(me, (x, y + rnd.uniform(-.3, .3), 0))
                    x += w + rnd.uniform(1.0, 1.9)
        for i in range(-10, 9):
            if rnd.random() < .5:
                obj(rnd.choice(cars), (i * 14 + rnd.uniform(-4, 4), j * Q - (2.0 if rnd.random() < .5 else 5.4), .02), (0, 0, rnd.choice((0, math.pi))))
            if j < 5:
                obj(pole, (i * 21.5 - 3.5 + 11, j * Q + .45, 0))
            if rnd.random() < .5:
                tree(i * 14 + rnd.uniform(-3, 3), j * Q + .6, rnd.choice(('neem', 'mango', 'neem')), rnd.uniform(.5, .72))
    # school yard and hospital forecourt
    for x, y, s in ((3, 34, .8), (33, 34, .75), (17, 33, .6), (-41, 33.5, .7), (-9, 33.5, .75)):
        tree(x, y, 'neem', s)
    lathe([(.05, 0), (.03, 9)], WHITE(), 10, (17, 35.5, 0))
    for x in (8, 26):                                     # goalposts in the school yard
        for a in (-1.5, 1.5):
            bar((x, 36 + a, 0), (x, 36 + a, 2.1), .09, WHITE())
        bar((x, 34.5, 2.1), (x, 37.5, 2.1), .09, WHITE())
    for x in (-37, -34, -14):
        obj(cars[0], (x, 34.2, .02), (0, 0, math.pi / 2))
    treeline(205, 330, -260, 200, 150, s=(.9, 1.5))
    hills(520)
    anchor('panels', 16, 5, 9)
    world(elev=38, azim=236)
    frame((-34, 0, 0), (36, 46, 12), az=24, pitch=33, lens=50, fill=1.0, up=-.03)


# ── the branch office ─────────────────────────────────────────────────────────
def van(x, y, rot=0, color='#ECEDEB'):
    """A plain one-box service van about 4.4 m long, nose towards +x before rotation."""
    paint, g, dk = plain(color, .32, .1, coat=1), glass_window('#0E1418'), BLACK()
    side = [(.0, .32), (4.25, .32), (4.4, .5), (4.38, .92), (4.12, 1.1), (3.45, 1.86), (3.2, 1.95), (.2, 1.98), (.02, 1.84)]
    hw = lambda z: .82 - max(0, z - 1.05) * .11
    n = len(side)
    pts = [(a, -hw(b), b) for a, b in side] + [(a, hw(b), b) for a, b in side]
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    ps = [bevel(obj(mesh('van', pts, fs, paint)), .07, 4)]
    A = ps.append

    def pane(q, m):
        for s in (-1, 1):
            r = [(a, s * (hw(b) + .006), b) for a, b in q]
            A(obj(mesh('pane', r if s < 0 else r[::-1], [tuple(range(len(q)))], m)))
    pane([(2.5, 1.12), (3.86, 1.12), (3.36, 1.76), (2.5, 1.78)], g)
    for a in (2.42, 1.3):
        pane([(a, .42), (a + .014, .42), (a + .014, 1.86), (a, 1.86)], plain('#8C9092', .6))
    pane([(1.4, 1.02), (2.36, 1.02), (2.36, 1.04), (1.4, 1.04)], plain('#A9ADAF', .6))
    dx, dz = .67, .76
    q = [(4.09 - dx * t + .012, s * (hw(1.14 + dz * t) - .09), 1.14 + dz * t + .012) for t, s in ((0, -1), (0, 1), (.9, 1), (.9, -1))]
    A(obj(mesh('ws', q, [(0, 1, 2, 3)], g)))
    A(obj(mesh('rear', [(.004, .62, 1.2), (.004, -.62, 1.2), (.012, -.6, 1.74), (.012, .6, 1.74)], [(0, 1, 2, 3)], g)))
    tw, hub = wheel(.3)
    for wx in (.82, 3.55):
        for sy in (-1, 1):
            for k in (tw, hub):
                A(obj(k, (wx, sy * .72, .3), (math.pi / 2 * sy, 0, 0)))
            A(lathe([(.37, 0), (.37, .012)], dk, 28, (wx, sy * .826 + (.006 if sy < 0 else -.006), .33), (math.pi / 2 * -sy, 0, 0)))
    for sy in (-1, 1):
        A(box(4.3, sy * .58 - .15, .68, .1, .3, .17, plain('#E9EEF2', .1, 0, coat=1), .03))
        A(box(-.02, sy * .72 - .05, .85, .06, .1, .4, plain('#8E1B1B', .2, coat=1), .02))
        A(box(3.62, sy * .93 - .09, 1.14, .1, .18, .2, dk, .03))
    A(box(4.3, -.74, .32, .14, 1.48, .2, plain('#5A5F62', .6), .03)), A(box(-.05, -.74, .32, .1, 1.48, .18, plain('#5A5F62', .6), .03))
    A(box(4.44, -.25, .4, .01, .5, .11, WHITE(), 0))
    # roof rack with a ladder
    for a in (.7, 1.7, 2.7):
        A(box(a, -.7, 2.02, .04, 1.4, .04, GALV(), 0))
    for s in (-.5, -.15):
        A(box(.4, s, 2.07, 2.9, .04, .06, ALU(), 0))
    for i in range(9):
        A(box(.55 + i * .31, -.48, 2.085, .03, .35, .03, ALU(), 0))
    root = link(D.objects.new('van', None))
    for o in ps:
        o.parent = root
        o.location.x -= 2.2
    root.location, root.rotation_euler = (x, y, .02), (0, 0, rot)
    return root


def sc_branch():
    font = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
    if os.path.exists(font):
        os.environ.setdefault('R3D_FONT', font)
    W, Dp, F, z0 = 12.4, 12.4, 3.3, .3
    ground()
    road(-17, -9.6)
    plane(-60, -9.45, 80, -7.8, .02, tiles_floor('#A9A49B', .3))
    plane(-2.5, -7.8, 17.5, 15.4, .012, tiles_floor('#B9B3A8', .5))
    m, c, ch = plaster('#EBE8E1', .22), plaster('#8F8D88', .25), concrete('#D3CFC6', '#B3AEA3')
    fr = plain('#33383C', .4, .4)
    box(-.15, -.15, 0, W + .3, Dp + .3, z0, concrete('#A9A49A', '#837E75'))
    H = 2 * F
    f = Face((0, 0, z0), (1, 0), W, H)
    shop, door = (.7, .12, 7.6, 2.55), (9.0, .02, 2.3, 2.65)
    up = [(1.0, F + 1.15, 2.6, 1.45), (4.9, F + 1.15, 2.6, 1.45), (8.8, F + 1.15, 2.6, 1.45)]
    wall(f, [shop, door] + up, m)
    window(f, *shop, fr, panes=4, inset=.1), window(f, *door, fr, panes=2, inset=.1)
    for u in (1.02, 1.32):
        f.box(door[0] + u - .02, 1.0, .03, .5, -.05, .04, ALU())
    for w in up:
        window(f, *w, fr, panes=3, sill=ch, chajja=ch)
    for q, (o, a, b) in enumerate((((W, 0, z0), (0, 1), Dp), ((0, Dp, z0), (0, -1), Dp), ((W, Dp, z0), (-1, 0), W))):
        s = Face(o, a, b, H)
        hs = [(1.4, F + 1.0, 1.7, 1.4), (5.6, F + 1.0, 1.7, 1.4), (1.4, 1.0, 1.7, 1.4), (5.6, 1.0, 1.7, 1.4)] if q < 2 else []
        wall(s, hs, m)
        for w in hs:
            window(s, *w, fr, sill=ch, chajja=ch)
        if q == 0:
            ac_unit(s, 3.9, F + .6), ac_unit(s, 7.9, F + .6)
    # sign band over the shopfront
    f.box(-.02, 2.84, W + .04, .86, 0, .55, plain('#2B3A46', .45), .015)
    text('Ray2Volt Solar', .72, WHITE(), (W / 2, -.565, z0 + 3.25), depth=.012)
    T = z0 + H
    box(-.25, -.45, T - .02, W + .5, Dp + .7, .18, ch, .015)
    plane(0, 0, W, Dp, T + .165, concrete('#C2BDB3', '#9A948A'))
    parapet(0, 0, W, Dp, T + .16, .7, m, ch, .16)
    T += .165
    g = Face((8.6, 9.8, T), (1, 0), 3.2, 2.4)
    wall(g, [(.4, .05, .95, 2.0)], c), g.box(.4, .05, .95, 2.0, -.1, .05, WOOD())
    wall(Face((11.8, 9.8, T), (0, 1), 2.4, 2.4), [], c), wall(Face((8.6, 12.2, T), (0, -1), 2.4, 2.4), [], c), wall(Face((11.8, 12.2, T), (-1, 0), 3.2, 2.4), [], c)
    box(8.4, 9.6, T + 2.4, 3.6, 2.8, .14, ch), water_tank(9.4, 11, T + 2.54, .62, 1.6), water_tank(11, 11, T + 2.54, .62, 1.6)
    p = raised_array(.44, .4, T, 10, 4, 13, 1.35)
    van(5.4, -3.5, math.pi, '#ECEDEB')
    scooter(12.0, -2.9, math.pi / 2 + .1), scooter(13.0, -2.9, math.pi / 2 - .05, '#8B8F92')
    for x in (.3, 8.65, 11.7):
        pot(x, -.65, .012, 1.15)
    anchor('panels', *p), anchor('sign', W / 2, -.6, z0 + 3.27), anchor('van', 5.4, -4.3, 1.3), anchor('shopfront', 4.5, 0, 1.6)
    anchor('door', 10.1, 0, 1.7), anchor('headroom', 10.2, 9.8, T + 3), anchor('office', 6.2, 0, 5.4)
    # neighbours along the same street
    w = plaster('#D6CFC1', .45)
    R = block(-17, .5, 12.5, 10, 2, 3.2, w, bay=3.2)
    water_tank(-7, 8, R)
    R = block(20.5, .5, 12, 10, 1, 3.4, plaster('#CEC8BC', .45), bay=3.2)
    water_tank(30, 8, R)
    compound_wall([(-2.6, 15.4), (17.6, 15.4), (17.6, .5)], 1.7, w), compound_wall([(-2.6, .5), (-2.6, 15.4)], 1.7, w)
    plane(-90, 17.5, 110, 22, .0, asphalt())
    far_houses([(-28, 24, 11, 9, 2), (-13, 24, 11, 9, 2), (1, 25, 11, 9, 1), (15, 24, 11, 9, 2), (30, 24, 11, 9, 2), (-36, 42, 11, 9, 2), (-20, 42, 11, 9, 1), (-4, 43, 12, 9, 2), (12, 43, 11, 9, 2), (28, 42, 11, 9, 1)])
    for x, y, k, q in ((-4.4, 14.5, 'neem', .9), (7.5, 23, 'mango', .8), (18.8, 15, 'neem', .85), (13.4, 24, 'palm', 1), (-15, 38, 'mango', 1), (8.8, 38, 'neem', 1), (25.5, 38, 'palm', 1.1), (-1.5, 38, 'palm', 1.1)):
        tree(x, y, k, q)
    e = power_pole(-19, -8.4, 8, math.pi / 2)
    for p, q in zip(e, power_pole(-52, -8.4, 8, math.pi / 2)):
        sagline(p, q, .7)
    treeline(58, 130, -110, 120, 90)
    hills()
    world(elev=36, azim=236)
    frame((-.2, -4.0, .4), (12.6, 9.4, 10.8), az=24, pitch=28, lens=55, fill=.97)


if __name__ == '__main__':
    from runner import run
    run(globals())
