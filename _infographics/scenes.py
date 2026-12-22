"""Every isometric illustration on the site. `python3 _infographics/scenes.py [name…]`"""
import os
import sys
from iso import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'images', 'iso')


# ── Buildings (drawn at the current origin, footprint added to the queue) ──
def house(s, x, y, battery=False, scale=1):
    def go():
        W, D, H = 6.4, 5.2, 5.4
        s.shadow(x, y, x + W, y + D)
        s.box(x, y, 0, W, D, H, WALL)
        s.box(x - .1, y - .1, 0, W + .2, D + .2, .35, STONE)
        s.box(x - .06, y - .06, 2.65, W + .12, D + .12, .22, '#FFD98A')
        s.left(y + D, x + 2.7, x + 3.7, .35, 2.3, '#B4713D')
        s.left(y + D, x + 2.85, x + 3.55, .6, 2.1, '#C98A55')
        for a in (.6, 4.4):
            s.left(y + D, x + a, x + a + 1.4, .95, 2.15, GLASS, stroke='#FFFFFF', sw=1.4)
            s.box(x + a - .15, y + D, 2.25, 1.7, .4, .12, CORAL)
        for a in (.6, 2.5, 4.4):
            s.left(y + D, x + a, x + a + 1.4, 3.45, 4.75, GLASS if a != 2.5 else GLASSLIT, stroke='#FFFFFF', sw=1.4)
        for b, z in ((.7, 3.45), (3.1, 3.45), (.7, .95)):
            s.right(x + W, y + b, y + b + 1.3, z, z + 1.2, shade(GLASS, .1), stroke='#E6EDF4', sw=1.4)
        s.box(x, y, H, W, D, .3, STONE, top='#E9F0F6')
        s.top(H + .1, x + .25, x + W - .25, y + .25, y + D - .25, '#D3DEE9')
        s.cyl(x + 5.6, y + .85, H + .1, .5, 1.1, '#2E3644')
        s.tilt(x + .5, y + .5, H + .1, 1.3, 1.75, .85, 3, 3, 4)
        s.tilt(x + .5, y + 2.75, H + .1, 1.3, 1.75, .85, 4, 3, 4)
        # inverter, meter and battery on the side wall
        s.box(x + W, y + 3.0, 1.1, .3, .75, .95, '#FF9F1C')
        s.box(x + W, y + 4.1, 1.15, .22, .55, .7, SKY)
        if battery:
            s.box(x + W, y + .6, 0, .75, 1.7, 2.3, '#2FB574')
            for i in range(4):
                s.right(x + W + .75, y + .85, y + 2.05, .35 + i * .45, .65 + i * .45, '#D6F5E3')
    s.add(x, y, x + 6.6 + (.6 if battery else 0), y + 5.3, go)


def tower(s, x, y, W, D, H, wall=WALL, accent=BLUE, cols=4, rowsz=1.9, glass=GLASS, lit=(), panels=True, door=True, side=3, base=0):
    """A framed block with window bands and an optional rooftop array."""
    def go():
        s.shadow(x, y, x + W, y + D, 2)
        s.box(x, y, 0, W, D, H, wall)
        rows = int((H - .5) // rowsz)
        for r in range(rows):
            z = .55 + r * rowsz
            if r == 0 and door:
                s.left(y + D, x + W / 2 - .8, x + W / 2 + .8, 0, 1.6, NAVY)
                s.left(y + D, x + W / 2 - .65, x + W / 2 - .05, .05, 1.45, GLASSLIT)
                s.left(y + D, x + W / 2 + .05, x + W / 2 + .65, .05, 1.45, GLASSLIT)
                s.box(x + W / 2 - 1.2, y + D, 1.7, 2.4, .9, .16, accent)
                s.windows('left', y + D, x + .4, x + W / 2 - 1.3, z, z + 1.05, max(1, cols // 2 - 1), 1, glass)
                s.windows('left', y + D, x + W / 2 + 1.3, x + W - .4, z, z + 1.05, max(1, cols // 2 - 1), 1, glass)
            else:
                s.windows('left', y + D, x + .4, x + W - .4, z, z + 1.05, cols, 1, glass, lit=[c for a, c in lit if a == r])
            s.windows('right', x + W, y + .4, y + D - .4, z, z + 1.05, side, 1, glass)
        s.box(x, y, H, W, D, .35, STONE, top='#EDF3F8')
        s.left(y + D, x, x + W, H, H + .35, accent)
        s.right(x + W, y, y + D, H, H + .35, shade(accent, .18))
        s.top(H + .12, x + .25, x + W - .25, y + .25, y + D - .25, '#CFDBE7')
        if panels:
            n = int((W - .8) // 1.38)
            m = int((D - .5) // 2.05)
            for j in range(m):
                s.tilt(x + .4, y + .35 + j * 2.05, H + .12, 1.3, 1.5, .7, n, 3, 3)
    s.add(x, y, x + W, y + D, go)


def shed(s, x, y, W, D, H, rise=1.5, wall='#F4F8FC', stripe=BLUE, cols=6, rows=3, doors=(), roof='#CBD8E5', vents=0, windows=True):
    """A gable-roof industrial shed, ridge along x, with modules on the visible slope."""
    def go():
        yc = y + D / 2
        s.shadow(x, y, x + W, y + D, 2.4)
        s.left(y + D, x, x + W, 0, H, shade(wall, .04))
        s.quad([(x + W, y, 0), (x + W, y + D, 0), (x + W, y + D, H), (x + W, yc, H + rise), (x + W, y, H)], shade(wall, .15))
        s.left(y + D, x, x + W, 0, .5, shade(STONE, .1))
        s.left(y + D, x, x + W, H - .55, H - .2, stripe)
        s.right(x + W, y, y + D, H - .55, H - .2, shade(stripe, .18))
        if windows:
            n = int((W - 1) // 1.5)
            for i in range(n):
                a = x + .6 + i * 1.5
                if not any(a < d1 + .2 and a + 1 > d0 - .2 for d0, d1 in doors):
                    s.left(y + D, a, a + 1.0, H * .42, H * .42 + .85, GLASS)
        for d0, d1 in doors:
            s.left(y + D, d0, d1, 0, H * .62, '#8FA3BA')
            for k in range(1, 6):
                s.line([(d0, y + D, H * .62 * k / 6), (d1, y + D, H * .62 * k / 6)], '#B9C8D8', .8)
        s.right(x + W, yc - .95, yc + .95, 0, H * .62, '#7E93AC')
        for k in range(1, 6):
            s.line([(x + W, yc - .95, H * .62 * k / 6), (x + W, yc + .95, H * .62 * k / 6)], '#A6B7CA', .8)
        o = .25
        s.quad([(x - o, y - o, H - .08), (x + W + o, y - o, H - .08), (x + W + o, yc, H + rise), (x - o, yc, H + rise)], shade(roof, .12))
        s.quad([(x - o, yc, H + rise), (x + W + o, yc, H + rise), (x + W + o, y + D + o, H - .1), (x - o, y + D + o, H - .1)], roof)
        s.left(y + D + o, x - o, x + W + o, H - .28, H - .1, shade(roof, .2))
        # modules lie on the front slope
        def pt(a, t):
            return (a, yc + (D / 2 + o) * t, H + rise + .1 + (-.1 - rise) * t)
        cw = (W - .5) / cols
        for j in range(rows):
            t0, t1 = .07 + j * .9 / rows, .07 + (j + 1) * .9 / rows - .03
            for i in range(cols):
                a, b = x + .25 + i * cw, x + .25 + (i + 1) * cw - .12
                s.module([pt(a, t0), pt(b, t0), pt(b, t1), pt(a, t1)], 3, 2)
        for i in range(vents):
            a = x + W * (i + 1) / (vents + 1)
            s.cyl(a, yc - D * .22, H + rise * .56, .32, .75, '#E3EBF2')
            s.cyl(a, yc - D * .22, H + rise * .56 + .75, .45, .2, '#B7C4D3')
    s.add(x - .1, y - .1, x + W + .1, y + D + .1, go)


def silo(s, x, y, r=1, h=5.5, c='#DDE6EF'):
    def go():
        s.disc(x + .5, y + .2, .01, r * 1.1, '#12305A', ' opacity=".10"')
        s.cyl(x, y, 0, r, h, c)
        for k in range(1, 5):
            s.cyl(x, y, h * k / 5, r + .03, .08, shade(c, .1))
        a, b = s.p(x, y, h)
        t = s.p(x, y, h + r * .9)[1]
        rx, ry = r * U * 1.414, r * U * .707
        s.w('<path d="M%s,%s L%s,%s L%s,%s A%s %s 0 0 1 %s,%s Z" fill="%s"/>' % (f(a - rx), f(b), f(a), f(t), f(a + rx), f(b), f(rx), f(ry), f(a - rx), f(b), shade(c, .1)))
        s.w('<path d="M%s,%s L%s,%s L%s,%s Z" fill="%s"/>' % (f(a - rx), f(b), f(a), f(t), f(a + rx * .1), f(b + ry), c))
    s.add(x - r, y - r, x + r, y + r, go)


def carport(s, x, y, n=4, cars=(BLUE, CORAL, WALL)):
    def go():
        for i in (0, n):
            xx = x + i * 1.75
            s.box(xx - .1, y + 1.3, 0, .2, .2, 2.9, SLATE)
        for i in range(n):
            a = x + i * 1.75
            s.module([(a, y - .2, 3.5), (a + 1.68, y - .2, 3.5), (a + 1.68, y + 3, 2.7), (a, y + 3, 2.7)], 3, 5)
    for i, c in enumerate(cars):
        s.car(x + .25 + i * 2.2, y + .1, c, 'y')
    s.add(x, y + 2.85, x + n * 1.75, y + 3.0, go)


def genset(s, x, y):
    def go():
        s.shadow(x, y, x + 2.6, y + 1.5, .8)
        s.box(x, y, .15, 2.6, 1.5, 1.7, '#F2B24C')
        for i in range(5):
            s.left(y + 1.5, x + .3 + i * .28, x + .42 + i * .28, .5, 1.5, '#B97A1F')
        s.right(x + 2.6, y + .3, y + 1.2, .5, 1.5, '#B97A1F')
        s.cyl(x + .5, y + .5, 1.85, .14, .9, '#64748B')
    s.add(x, y, x + 2.6, y + 1.5, go)


def batterybank(s, x, y, n=2):
    def go():
        s.shadow(x, y, x + 1.5 * n, y + 1.3, .9)
        for i in range(n):
            a = x + i * 1.5
            s.box(a, y, 0, 1.4, 1.3, 2.7, '#2FB574')
            for k in range(4):
                s.left(y + 1.3, a + .25, a + 1.15, .4 + k * .52, .75 + k * .52, '#D6F5E3')
    s.add(x, y, x + 1.5 * n, y + 1.3, go)


def transformer(s, x, y):
    def go():
        s.shadow(x, y, x + 1.7, y + 1.5, .8)
        s.box(x, y, 0, 1.7, 1.5, .25, STONE)
        s.box(x + .2, y + .2, .25, 1.3, 1.1, 1.5, '#9FB2C7')
        for i in range(5):
            s.left(y + 1.3, x + .3 + i * .24, x + .4 + i * .24, .45, 1.55, '#7086A0')
        for i in range(3):
            s.cyl(x + .45 + i * .4, y + .7, 1.75, .09, .5, '#FFF1D6')
    s.add(x, y, x + 1.7, y + 1.5, go)


def farm(s, x, y, rows=4, n=6, gap=2.5, w=1.5, d=1.7):
    for j in range(rows):
        yy = y + j * gap
        s.add(x, yy, x + n * (w + .08), yy + d, lambda yy=yy: (
            s.quad([(x, yy + .2, .01), (x + n * (w + .08) + .4, yy + .2, .01), (x + n * (w + .08) + .4, yy + d + .3, .01), (x, yy + d + .3, .01)], '#12305A', op='.12'),
            s.tilt(x, yy, 0, w, d, .95, n, 3, 4, base=.45)))


# ── Scenes ─────────────────────────────────────────────────────────────────
def sc_home(s, battery=False):
    s.island(13, 11)
    s.ground(3.6, 4.9, 6.9, 10.9, PAVE)
    s.ground(9.6, 11, .1, 10.9, PAVE)
    s.pole(11.8, 1.6, 7.4)
    house(s, 1.4, 1.6, battery)
    s.tree(11.6, 6.4, .95); s.tree(1.3, 9.2, .8); s.bush(6.7, 8.9, .5); s.bush(7.7, 8.4, .42, '#7CCB8F'); s.bush(2.6, 8.4, .4)
    s.car(9.7, 7.4, CORAL, 'y')
    s.person(5.6, 9.2, shirt=GOLD, helmet=None); s.person(6.3, 10.0, shirt=BLUE, helmet=None, s=.72)
    s.flush()
    s.flow([(7.0, 5.0, 6.0), (7.9, 5.0, 5.4), (7.9, 5.0, 2.2)], GOLD)
    s.flow([(8.1, 5.9, 1.9), (9.0, 5.9, 5.6), (10.75, 1.6, 6.8)], BLUE)
    if battery:
        s.flow([(8.15, 4.6, 1.5), (8.5, 3.6, 1.5)], GREEN)
    s.wire((12.8, 1.6, 7.2), (17.5, -1.5, 8.2), 10, track=False)
    s.badge(3.6, 2.8, 7.0, 'sun', AMBER)
    if battery:
        s.badge(8.4, 3.0, 2.3, 'battery', GREEN, stem=1.2)


def sc_apartment(s):
    s.island(17, 13)
    s.ground(1, 16, 10, 12.6, PAVE)
    tower(s, 1.4, 1.2, 6.2, 6.6, 12.5, WALL, GOLD, 4, 2.05, lit=((2, 1), (4, 3), (5, 0)))
    tower(s, 9.2, 1.2, 6, 6.6, 9.2, '#FFF8EC', CORAL, 4, 2.05, lit=((1, 2), (3, 0)))
    s.car(9.4, 10.2, BLUE); s.car(12.8, 10.2, WALL)
    s.add(8.4, 9.6, 8.8, 10, lambda: (s.box(8.4, 9.6, 0, .45, .4, 1.6, GREEN), s.left(10, 8.48, 8.77, .9, 1.4, '#D6F5E3')))
    for a in (1.6, 4.0, 6.4):
        s.tree(a, 9.3, .8)
    s.person(5.2, 11.4, shirt=CORAL, helmet=None); s.person(6.2, 11.7, shirt=GREEN, helmet=None, s=.7)
    s.flush()
    s.flow([(8.0, 7.8, 9.8), (8.4, 7.8, 9.8), (8.4, 9.0, 0.6), (8.6, 9.7, 1.0)], GOLD)
    s.badge(4.5, 4, 14, 'people', AMBER); s.badge(8.6, 9.8, 1.6, 'bolt', GREEN, stem=1)


def sc_factory(s):
    s.island(24, 16, '#E3ECF4', '#94A6BB')
    s.road(.2, 23.8, 13, 15.4)
    s.ground(.6, 23.4, 11.8, 12.8, GRASS)
    s.pole(21.8, 1.8, 8)
    shed(s, 1.6, 2, 15, 8.6, 4.6, 1.8, cols=9, rows=3, doors=((4, 6.4), (10.5, 12.9)), vents=4)
    silo(s, 19.6, 3.4, 1.05, 5.6); silo(s, 19.6, 6.2, 1.05, 5.6)
    transformer(s, 18.4, 8.6)
    s.truck(8.2, 13.6, BLUE); s.truck(1.2, 13.6, CORAL)
    s.person(15.5, 11.6, shirt=ORANGE); s.person(16.4, 11.9, shirt=BLUE)
    s.tree(21.4, 11.6, .85); s.tree(22.6, 10.0, .75); s.bush(3, 12.3, .4); s.bush(18.5, 12.3, .4)
    s.flush()
    s.flow([(16.7, 9.4, 4.6), (17.6, 9.4, 4.4), (17.6, 9.4, .6), (18.5, 9.4, .8)], GOLD)
    s.flow([(19.3, 9.2, 1.9), (20.9, 7, 7.0), (20.8, 1.8, 7.4)], BLUE)
    s.badge(9, 6.3, 6.5, 'sun', AMBER); s.badge(5.2, 10.6, 2.8, 'factory', BLUE, stem=1.3)


def sc_hotel(s):
    s.island(20, 15)
    s.ground(1, 12, 9.4, 14.4, '#F6E7CE')
    tower(s, 1.4, 1.4, 10.6, 5.6, 9.2, '#FFF7E8', AMBER, 7, 2.1, lit=((1, 2), (2, 5), (3, 1), (3, 4)))
    tower(s, 12.4, 2.4, 5.4, 5.2, 5.2, WALL, AMBER, 3, 2.1, door=False)

    def pool():
        s.box(2.4, 10.2, 0, 7.4, 3.2, .15, '#FFFFFF')
        s.top(.12, 2.75, 9.45, 10.5, 13.1, '#39B8EC')
        for i in range(3):
            s.line([(3.4 + i * 1.9, 11.1 + i * .5, .13), (4.4 + i * 1.9, 11.1 + i * .5, .13)], '#C9F0FF', 1.6)
    s.add(2.4, 10.2, 9.8, 13.4, pool)
    for i, c in enumerate((CORAL, GOLD)):
        X = 11 + i * 1.7
        s.add(X, 11, X + 1.1, 12.8, lambda X=X, c=c: (s.box(X, 11, .1, .9, 1.7, .25, WALL), s.line([(X + .45, 11.3, 0), (X + .45, 11.3, 2)], SLATE, 1.6), s.cyl(X + .45, 11.3, 1.95, .95, .12, c)))
    s.palm(1.4, 10.6, 1.05); s.palm(1.6, 13.6, .95); s.palm(15.4, 12.6, 1.05); s.palm(18.2, 10.4, 1.1); s.palm(17.2, 13.6, .85)
    s.person(12.4, 9.0, shirt=BLUE, helmet=None)
    s.flush()
    s.badge(6.4, 4, 10.4, 'sun', AMBER); s.badge(15, 5, 6.3, 'bed', BLUE)


def sc_hospital(s):
    s.island(21, 15)
    s.ground(1, 20.4, 9.6, 14.6, PAVE)
    tower(s, 1.4, 1.6, 8.4, 6.4, 9.2, WALL, RED, 5, 2.1, lit=((1, 1), (2, 3)))
    tower(s, 10.2, 1.6, 8.6, 6.4, 5.2, WALL, BLUE, 5, 2.1, door=False)

    def cross():
        s.left(8.03, 4.9, 6.3, 6.8, 8.6, RED)
        s.left(8.04, 5.35, 5.85, 7.0, 8.4, '#FFFFFF')
        s.left(8.04, 5.05, 6.15, 7.45, 7.95, '#FFFFFF')
    s.add(4.9, 8.01, 6.3, 8.05, cross)
    batterybank(s, 16.4, 9.9, 2)
    s.truck(5.6, 11.4, RED)
    s.add(6.8, 13.02, 7.8, 13.05, lambda: (s.left(13.04, 7.0, 7.9, 1.55, 1.8, RED), s.left(13.05, 7.33, 7.57, 1.25, 2.1, RED)))
    s.person(3.4, 10.6, shirt=WALL, helmet=None); s.person(4.3, 11.2, shirt='#6EC1E4', helmet=None)
    s.tree(12.4, 10.2, .85); s.tree(13.8, 13.2, .8); s.tree(1.4, 13.4, .8); s.bush(11.2, 9.3, .4); s.bush(14.6, 9.1, .4)
    s.flush()
    s.flow([(14.6, 8.0, 5.0), (14.6, 8.5, .8), (16.4, 10.5, .8)], GOLD)
    s.badge(5.6, 4, 10.4, 'cross', RED); s.badge(17.8, 10.6, 2.8, 'battery', GREEN, stem=1.2)


def sc_school(s):
    s.island(21, 16)
    s.ground(8.8, 19.6, 8.6, 15, '#F8DDB2')
    s.ground(1.4, 8, 12.4, 15, PAVE)
    tower(s, 1.4, 1.4, 17, 5, 5.2, '#FFF3D6', GOLD, 11, 2.1, side=2)
    tower(s, 1.4, 6.9, 5.4, 4.6, 5.2, '#FFF3D6', CORAL, 3, 2.1, door=False, side=2)

    def court():
        s.quad([(10, 9.4, .02), (18.6, 9.4, .02), (18.6, 14.2, .02), (10, 14.2, .02)], 'none', stroke='#FFFFFF', sw=1.6)
        s.line([(14.3, 9.4, .02), (14.3, 14.2, .02)], '#FFFFFF', 1.6)
        s.disc(14.3, 11.8, .02, .9, 'none', ' stroke="#fff" stroke-width="1.6"')
    court()
    s.truck(1.8, 13.0, GOLD, body='#FFC933')
    s.add(8.2, 7.6, 8.4, 7.8, lambda: (s.line([(8.3, 7.7, 0), (8.3, 7.7, 5)], SLATE, 1.8), s.quad([(8.3, 7.7, 5), (10, 7.7, 5), (10, 7.7, 4.6), (8.3, 7.7, 4.6)], '#FF9933'), s.quad([(8.3, 7.7, 4.6), (10, 7.7, 4.6), (10, 7.7, 4.2), (8.3, 7.7, 4.2)], '#FFFFFF'), s.quad([(8.3, 7.7, 4.2), (10, 7.7, 4.2), (10, 7.7, 3.8), (8.3, 7.7, 3.8)], '#138808')))
    for a, b, c in ((11.6, 10.6, BLUE), (13, 12.8, RED), (16, 11, GREEN), (17, 13, BLUE)):
        s.person(a, b, shirt=c, helmet=None, s=.72)
    s.tree(20, 3, .9); s.tree(20, 6, .8); s.tree(19.9, 15.2, .7); s.tree(8.6, 15.2, .7)
    s.flush()
    s.badge(12, 3.8, 6.3, 'cap', BLUE); s.badge(4, 9, 6.3, 'sun', AMBER)


def sc_office(s):
    s.island(18, 14, '#E3ECF4', '#94A6BB')
    s.ground(1, 17, 9.4, 13.4, GRASS); s.ground(6.6, 8.2, 9.2, 13.8, PAVE)
    tower(s, 1.6, 1.6, 6.2, 6.8, 14.2, '#DCEBFA', BLUE, 5, 1.75, '#5FB4EE', lit=((3, 2), (5, 0), (6, 4)), side=5)
    tower(s, 9.4, 2.4, 6.8, 6, 8.0, '#E9F2FB', DEEP, 5, 1.75, '#7CC8F5', lit=((2, 1),), side=4)
    s.car(10.6, 11.4, WALL); s.tree(2.6, 11, .85); s.tree(4.8, 12, .75); s.tree(15.6, 10.4, .85); s.bush(9.4, 10.4, .45)
    s.person(7.3, 10.6, shirt=NAVY, helmet=None); s.person(7.9, 11.6, shirt=CORAL, helmet=None)
    s.flush()
    s.badge(4.6, 5, 15.6, 'sun', AMBER); s.badge(12.8, 5.4, 9.2, 'people', BLUE)


def sc_retail(s):
    s.island(23, 17, '#E3ECF4', '#94A6BB')
    s.ground(.8, 22.2, 9.2, 16.4, '#B4C1D1')
    for i in range(9):
        s.line([(1.4 + i * 2.2, 13.6, .02), (1.4 + i * 2.2, 16.2, .02)], '#FFFFFF', 1.4)

    def mall():
        s.shadow(1.6, 1.4, 19.6, 7.8, 2.4)
        s.box(1.6, 1.4, 0, 18, 6.4, 5, WALL)
        s.left(7.8, 1.6, 19.6, 3.5, 5, shade(CORAL, -.05)); s.right(19.6, 1.4, 7.8, 3.5, 5, shade(CORAL, .16))
        for i in range(8):
            s.left(7.8, 2 + i * 2.2, 3.9 + i * 2.2, .2, 2.7, GLASSLIT if i in (3, 4) else GLASS)
            s.box(1.95 + i * 2.2, 7.8, 2.75, 2, .7, .14, (GOLD, WALL)[i % 2])
        s.windows('right', 19.6, 1.9, 7.3, .4, 2.7, 3, 1)
        s.top(5.0, 1.6, 19.6, 1.4, 7.8, STONE); s.top(5.02, 1.9, 19.3, 1.7, 7.5, '#CFDBE7')
        for j in range(3):
            s.tilt(2.3, 1.9 + j * 1.9, 5.02, 1.4, 1.45, .65, 11, 3, 3)
    s.add(1.6, 1.4, 19.6, 8.5, mall)
    carport(s, 2.2, 10, 5, (BLUE, WALL, GOLD)); carport(s, 13, 10, 5, (CORAL, GREEN, BLUE))
    s.person(11.8, 9.9, shirt=CORAL, helmet=None); s.person(12.5, 11.2, shirt=BLUE, helmet=None, s=.75)
    s.tree(21.4, 4, .85); s.tree(21.6, 7, .75)
    s.flush()
    s.badge(10.6, 4.4, 6.2, 'cart', CORAL); s.badge(17.4, 11.4, 3.4, 'sun', AMBER)


def sc_coldstore(s):
    s.island(22, 16, '#E3ECF4', '#94A6BB')
    s.road(.2, 21.8, 12.8, 15.4)
    tower(s, 1.6, 1.6, 13.4, 7.6, 6.2, '#F2FAFF', '#29B6F6', 6, 9, panels=True, door=False, side=1)

    def face():
        for i in range(4):
            a = 2.6 + i * 3.1
            s.box(a - .15, 9.2, 0, 2.5, .25, 3.1, '#BFD6E8'); s.left(9.46, a + .1, a + 2.1, .2, 2.8, '#7FA6C4')
            for k in range(1, 5):
                s.line([(a + .1, 9.46, .2 + k * .52), (a + 2.1, 9.46, .2 + k * .52)], '#A9C6DC', .8)
        a, b = s.p(8.3, 9.2, 4.9)
        s.w('<g transform="matrix(1 .5 0 1 %s %s) scale(1.2)" fill="none" stroke="#0288D1" stroke-width="2.4" stroke-linecap="round"><g transform="translate(-12 -12)">%s</g></g>' % (f(a), f(b), GLYPH['snow']))
    s.add(2, 9.21, 14.8, 9.5, face)
    for i in range(3):
        y0 = 2 + i * 2.5
        s.add(15.6, y0, 17.4, y0 + 2, lambda y0=y0: (s.box(15.6, y0, .2, 1.8, 1.9, 2.1, '#C9D7E4'), s.disc(16.5, y0 + .95, 2.31, .62, '#6E86A0'), s.disc(16.5, y0 + .95, 2.33, .16, '#E8F1F8')))
    s.truck(3.4, 13.3, '#29B6F6'); s.truck(11.4, 13.3, GREEN)
    s.pole(20.4, 2, 7.6); s.tree(19.8, 9.6, .8); s.person(16.6, 11, shirt=ORANGE)
    s.flush()
    s.flow([(15.0, 8.2, 6.2), (15.4, 8.2, 6.0), (15.4, 8.2, 1.2), (15.6, 7.9, 1.2)], GOLD)
    s.badge(8.3, 5.4, 7.3, 'sun', AMBER); s.badge(16.5, 4.9, 2.4, 'snow', BLUE, stem=1.4)


def sc_warehouse(s):
    s.island(25, 17, '#E3ECF4', '#94A6BB')
    s.road(.2, 24.8, 14, 16.6)
    shed(s, 1.6, 1.6, 20, 9.4, 4.4, 1.6, stripe=GREEN, cols=12, rows=3, doors=[(2.6 + i * 3.2, 4.7 + i * 3.2) for i in range(6)], windows=False)
    s.truck(2.8, 11.5, GREEN, 'x'); s.truck(12.4, 11.5, BLUE, 'x')
    s.truck(17.4, 14.6, GREEN)
    s.add(20.2, 12, 20.7, 12.4, lambda: (s.box(20.2, 12, 0, .5, .4, 1.7, GREEN), s.left(12.4, 20.3, 20.6, 1, 1.5, '#D6F5E3')))
    for i, (dx, dy) in enumerate(((0, 0), (.95, 0), (0, .95), (.95, .95))):
        s.add(9 + dx, 12 + dy, 9.85 + dx, 12.85 + dy, lambda dx=dx, dy=dy, i=i: s.box(9 + dx, 12 + dy, 0, .85, .85, .85 if i else 1.7, '#D8A668'))
    s.person(8.1, 13.2, shirt=ORANGE); s.tree(23.4, 3.4, .85); s.tree(23.4, 6.4, .75)
    s.flush()
    s.badge(11, 6, 6.2, 'sun', AMBER); s.badge(20.45, 12.2, 1.7, 'bolt', GREEN, stem=1)


def sc_petrol(s):
    s.island(18, 15, '#D9E4EE', '#94A6BB')
    s.road(.2, 17.8, 12.2, 14.6)
    tower(s, 1.4, 1.4, 5.6, 4, 3.6, WALL, RED, 3, 3, side=2, panels=True)

    def canopy():
        for a, b in ((8.4, 4.4), (14.6, 4.4), (8.4, 9), (14.6, 9)):
            s.box(a, b, 0, .3, .3, 4.6, '#E8EFF6')
        s.box(7.2, 3.4, 4.6, 9, 7, .8, WALL)
        s.left(10.4, 7.2, 16.2, 4.75, 5.2, RED); s.right(16.2, 3.4, 10.4, 4.75, 5.2, shade(RED, .16))
        for j in range(3):
            s.tilt(7.6, 3.7 + j * 2.2, 5.4, 1.35, 1.6, .6, 6, 3, 3)
    for a in (9.6, 12.6):
        for b in (5.4, 8.2):
            s.add(a, b, a + .8, b + .6, lambda a=a, b=b: (s.box(a - .3, b - .2, 0, 1.4, 1, .15, STONE), s.box(a, b, .15, .8, .6, 1.7, RED), s.left(b + .6, a + .12, a + .68, 1.05, 1.6, '#FFFFFF')))
    s.car(9.4, 9.4, BLUE)
    s.items.append(((7.2, 11.0, 16.2, 11.05), (0, 0, 0), canopy))
    s.truck(2.2, 12.6, GOLD); s.car(12.6, 12.8, WALL); s.tree(16.8, 1.6, .8); s.person(7.2, 7.4, shirt=RED, helmet=None)
    s.flush()
    s.badge(11.7, 6.9, 6.4, 'sun', AMBER); s.badge(4.2, 3.4, 4.8, 'fuel', RED)


def sc_ricemill(s):
    s.island(23, 16)
    s.ground(1, 22, 11, 15.2, '#F1E2C4')
    for i in range(4):
        silo(s, 2.4 + i * 2.5, 2.4, 1.05, 6.4, '#E6D9BD')
    shed(s, 1.6, 5, 14, 5.6, 4, 1.4, wall='#FFF8EA', stripe=AMBER, cols=8, rows=2, doors=((3.4, 5.4), (9.4, 11.4)), vents=0)
    genset(s, 18, 8.6); transformer(s, 18.6, 5)
    for i in range(3):
        for j in range(2 - (i == 2)):
            s.add(6.6 + i * 1.1, 12 + j, 7.6 + i * 1.1, 12.9 + j, lambda i=i, j=j: (s.box(6.6 + i * 1.1, 12 + j, 0, 1, .85, .55, '#E9CF9A'), s.box(6.65 + i * 1.1, 12.05 + j, .55, .9, .75, .5, '#F2DDB0')))
    s.truck(12.4, 12.4, GREEN, body='#E9CF9A'); s.person(11, 13.4, shirt=ORANGE); s.person(5.2, 12.4, shirt=GREEN, helmet=None)
    s.pole(21, 2, 7.4); s.tree(21.6, 11.4, .8)
    s.flush()
    s.flow([(15.8, 9.6, 3.8), (17.0, 9.6, 3.2), (17.0, 7.4, .8), (18.6, 6.0, .8)], GOLD)
    s.badge(8.6, 7.8, 5.6, 'sun', AMBER); s.badge(19.3, 9.3, 1.9, 'fuel', ORANGE, stem=1.2)


def sc_textile(s):
    s.island(25, 17, '#E3ECF4', '#94A6BB')
    s.road(.2, 24.8, 14, 16.6)
    shed(s, 1.6, 1.4, 16.5, 5.4, 4.2, 1.3, stripe='#8E6BD8', cols=10, rows=2, windows=False, vents=5)
    shed(s, 1.6, 6.9, 16.5, 5.4, 4.2, 1.3, stripe='#8E6BD8', cols=10, rows=2, doors=((4, 6), (13, 15)))
    for i, c in enumerate(('#8E6BD8', CORAL, SKY)):
        s.add(20 + i * 1.3, 9.6, 21 + i * 1.3, 10.6, lambda i=i, c=c: (s.cyl(20.5 + i * 1.3, 10.1, 0, .55, .15, '#C99A63'), s.cyl(20.5 + i * 1.3, 10.1, .15, .42, 1.2, c), s.cyl(20.5 + i * 1.3, 10.1, 1.35, .55, .15, '#C99A63')))
    transformer(s, 20.4, 4.4); s.pole(23.2, 1.6, 8); s.truck(5, 14.6, '#8E6BD8'); s.truck(14, 14.6, BLUE)
    s.person(19.4, 12.2, shirt=ORANGE); s.tree(23, 7.4, .8)
    s.flush()
    s.flow([(18.2, 5.6, 4.0), (19.4, 5.6, 3.6), (19.4, 5.2, .8), (20.4, 5.2, .8)], GOLD)
    s.badge(9.6, 9.4, 5.6, 'sun', AMBER)


def sc_solarfarm(s):
    s.island(23, 16)
    farm(s, 1.4, 1.6, 5, 9, 2.5)
    s.add(17.4, 4, 20, 6, lambda: (s.shadow(17.4, 4, 20, 6, 1), s.box(17.4, 4, 0, 2.6, 2, 2.1, WALL), s.left(6, 17.7, 18.6, 0, 1.6, BLUE), s.windows('right', 20, 4.3, 5.7, .8, 1.5, 2, 1), s.box(17.3, 3.9, 2.1, 2.8, 2.2, .2, SKY)))
    transformer(s, 18, 7.4)
    s.pylon(20.8, 13.4, 11.5)
    s.person(16.8, 10.4, shirt=ORANGE); s.person(16.4, 11.4, shirt=BLUE); s.tree(21.6, 2, .8); s.bush(16.4, 14.6, .5); s.tree(1.4, 14.9, .7)
    s.flush()
    s.flow([(15.8, 5.0, .4), (17.4, 5.0, .6)], GOLD)
    s.flow([(18.9, 8.2, 2.0), (18.9, 11.5, 6.0), (19.0, 13.4, 7.2)], BLUE)
    s.wire((23.1, 13.4, 7.2), (30, 8.5, 9), 12, track=False); s.wire((22.6, 13.4, 8.8), (30, 8, 10.6), 12, track=False)
    s.badge(8.4, 6.6, 1.9, 'sun', AMBER)


def sc_openaccess(s):
    s.island(13, 11)
    farm(s, 1.2, 1.4, 4, 5, 2.4)
    s.pylon(11.2, 5, 9.6, .9); s.tree(11.4, 9.4, .7)
    s.flush()
    with s.at(19, -9):
        s.island(15, 12, '#E3ECF4', '#94A6BB')
        s.pylon(2, 8.6, 9.6, .9)
        shed(s, 4.4, 1.8, 9, 6, 4, 1.5, cols=6, rows=0, doors=((6, 8),), vents=2)
        transformer(s, 4.6, 9.2); s.truck(8, 9.4, BLUE); s.tree(13.8, 9.6, .7)
        s.flush0 = s.flush
    s.flush()
    a, b = (12.7, 5, 6.2), (19.4, -.4, 6.2)
    s.flow([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 5.0), b], BLUE, r=60)
    s.wire((12.4, 5, 7.6), (19.6, -.4, 7.6), 12); s.wire((12.1, 5, 8.8), (19.9, -.4, 8.8), 12)
    s.flow([(22.6, -.4, 5.8), (24.4, .6, 2.0)], BLUE)
    s.badge(5, 5, 1.8, 'sun', AMBER); s.badge(27.6, -4, 5.6, 'factory', BLUE)


def sc_raycare(s):
    s.island(16, 13, '#DDE7F0', '#94A6BB')
    s.quad([(.5, .5, .02), (15.5, .5, .02), (15.5, 12.5, .02), (.5, 12.5, .02)], 'none', stroke='#C3D0DE', sw=1.4)
    for j in range(3):
        yy = 1.2 + j * 3.4
        s.add(1.2, yy, 11.2, yy + 2, lambda yy=yy: (s.top(.02, 1.2, 11.6, yy + .2, yy + 2.4, '#12305A', op='.12'), s.tilt(1.2, yy, 0, 1.9, 2, 1.1, 5, 3, 5, base=.4)))
    s.person(6, 7.0, shirt=BLUE, tool='mop'); s.person(12.9, 9.4, shirt=ORANGE)
    s.add(12.4, 3, 14, 4.2, lambda: (s.box(12.4, 3, 0, 1.6, 1, 2.2, '#FF9F1C'), s.left(4, 12.6, 13.8, 1.2, 1.9, '#FFF1D6'), s.box(12.4, 3, 2.2, 1.6, 1, .12, '#FFD28A')))
    s.add(13.6, 10.4, 14.4, 11.2, lambda: s.cyl(14, 10.8, 0, .4, .7, SKY, top='#C9F0FF'))
    for a, b, z in ((5.2, 5.4, 2.2), (4.5, 6.0, 1.7), (3.9, 5.6, 2.0)):
        s.flush() if False else None
    s.flush()
    for a, b, z, r in ((4.6, 5.4, 2.0, 3.4), (3.9, 5.9, 1.7, 2.4), (5.3, 5.2, 2.4, 2.2)):
        X, Y = s.p(a, b, z)
        s.over.append('<path class="bob" d="M%s %s l0 -7 M%s %s l7 0" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" transform="translate(-3.500 3.500)"/>' % (f(X + 3.5), f(Y + 3.5), f(X), f(Y)))
    s.badge(9, 2.2, 1.6, 'check', GREEN); s.badge(13.2, 3.5, 2.3, 'wrench', AMBER, stem=1.2); s.badge(2.4, 9, 1.4, 'drop', BLUE)


def sc_hybridkit(s):
    s.island(20, 14, '#E3ECF4', '#94A6BB')
    s.pole(18.4, 2, 7.6)
    shed(s, 1.4, 1.6, 10, 6.6, 3.8, 1.5, cols=6, rows=3, doors=((3, 5),))
    s.add(12.8, 4.4, 14, 5.4, lambda: (s.box(12.8, 4.4, 0, 1.3, 1, 2.6, '#FF9F1C'), s.left(5.4, 13, 13.9, 1.5, 2.2, '#FFF1D6')))
    batterybank(s, 8.4, 10.2, 3); genset(s, 15.4, 9.4)
    s.tree(1.6, 11.6, .8); s.person(5, 10.6, shirt=BLUE)
    s.flush()
    s.flow([(11.5, 7.0, 3.8), (12.2, 7.0, 3.4), (12.2, 5.2, 1.6), (12.8, 4.9, 1.6)], GOLD)
    s.flow([(13.4, 5.4, .3), (13.4, 8.6, .3), (11.4, 8.8, .3), (11.4, 10.2, .4)], GREEN)
    s.flow([(16.6, 9.4, .3), (16.6, 6.6, .3), (14.1, 5.0, .3)], ORANGE)
    s.flow([(14.1, 4.6, 2.0), (16, 4.6, 5.6), (17.4, 2, 7.0)], BLUE)
    s.badge(6.4, 5, 5.4, 'sun', AMBER); s.badge(10.6, 10.8, 2.8, 'battery', GREEN, stem=1); s.badge(16.7, 10.1, 1.9, 'fuel', ORANGE, stem=1)


def sc_town(s):
    """The homepage panorama: every kind of customer on one grid."""
    s.island(43, 25)
    s.road(.2, 42.8, 12, 14.2); s.road(20, 22.2, .2, 24.8, 'y')
    s.ground(20, 22.2, 12, 14.2, '#7C8CA2')
    s.ground(23.2, 42, 1, 11.4, '#E3ECF4'); s.ground(1, 19.2, 1, 11.4, '#EDF4EE')
    # hospital + office block, back left
    tower(s, 1.8, 2, 7.2, 5.4, 9.2, WALL, RED, 4, 2.1, lit=((1, 1), (2, 2)))
    s.add(4.2, 7.42, 6, 7.45, lambda: (s.left(7.44, 4.7, 6.1, 6.7, 8.5, RED), s.left(7.45, 5.15, 5.65, 6.9, 8.3, '#FFFFFF'), s.left(7.45, 4.85, 5.95, 7.35, 7.85, '#FFFFFF')))
    tower(s, 11.6, 1.8, 5.6, 5.4, 13, '#DCEBFA', BLUE, 5, 1.75, '#5FB4EE', lit=((3, 2), (5, 0)), side=4)
    s.tree(10.3, 8.8, .8); s.tree(18.4, 3.4, .8); s.tree(18.4, 9.6, .85); s.tree(2.4, 9.8, .8); s.car(5.2, 9.4, WALL); s.tree(13.4, 9.8, .75)
    # factory, back right
    shed(s, 24.4, 1.8, 13, 7.6, 4.6, 1.8, cols=8, rows=3, doors=((26.4, 28.6), (32.4, 34.6)), vents=3)
    silo(s, 39.6, 3.2, 1.0, 5.2); silo(s, 39.6, 5.8, 1.0, 5.2)
    s.truck(29, 9.9, CORAL)
    # homes, front left
    house(s, 2, 16.2); house(s, 11, 16.2, True)
    s.tree(1.4, 23.4, .8); s.tree(19.2, 16.6, .8); s.tree(9.9, 23.4, .75); s.bush(5.4, 23, .45); s.bush(14, 23, .45); s.tree(19, 23.2, .8)
    s.person(7, 22.8, shirt=GOLD, helmet=None); s.person(7.8, 23.3, shirt=CORAL, helmet=None, s=.7)
    # farm and pylon, front right
    farm(s, 24, 15.6, 4, 8, 2.3)
    transformer(s, 38, 16.6); s.pylon(39.8, 21.4, 11.5)
    s.person(37.6, 20.4, shirt=ORANGE); s.person(37.2, 21.4, shirt=BLUE)
    s.car(8, 12.3, BLUE); s.truck(26, 12.2, GREEN); s.car(15, 12.9, CORAL); s.car(20.4, 17, GOLD, 'y'); s.car(36, 12.6, WALL)
    s.pole(22.9, 11.5, 7); s.pole(22.9, 14.9, 7); s.pole(10.3, 14.9, 6.6)
    s.flush()
    s.flow([(36.8, 17.4, .3), (38, 17.4, .5)], GOLD)
    s.flow([(39.2, 17.4, 2), (39.2, 19.6, 6), (38.0, 21.4, 7.2)], BLUE)
    s.flow([(18.2, 19.6, 6.0), (19.0, 19.6, 5.4), (19.0, 19.6, 2)], GOLD)
    s.flow([(23.8, 14.9, 6.5), (23.8, 11.5, 6.5)], BLUE, r=1)
    s.flow([(37.6, 8.4, 4.6), (38.4, 8.4, 4.2), (38.4, 8.4, .4)], GOLD)
    s.wire((21.9, 14.9, 6.5), (11.3, 14.9, 6.2), 12); s.wire((22.9, 14.9, 6.5), (10.3, 14.9, 6.2), 14)
    s.wire((23.9, 14.9, 6.5), (37.9, 21.4, 7.1), 14)
    s.badge(5.4, 4.6, 10.5, 'cross', RED); s.badge(14.4, 4.6, 14.4, 'people', BLUE); s.badge(31, 5.4, 6.6, 'factory', DEEP); s.badge(5, 18, 7.0, 'home', AMBER); s.badge(28.6, 18, 1.9, 'sun', AMBER)


def coins(s, x, y, n, c=GOLD, r=.62):
    def go():
        s.disc(x + .3, y + .1, .01, r * 1.15, '#12305A', ' opacity=".12"')
        for i in range(n):
            s.cyl(x, y, i * .26, r, .22, c, top=shade(c, -.35))
        a, b = s.p(x, y, n * .26 - .04)
        s.w('<g transform="matrix(.7 .35 -.7 .35 %s %s) scale(.62)" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><g transform="translate(-12 -12)">%s</g></g>' % (f(a), f(b), shade(c, .35), GLYPH['rupee']))
    s.add(x - r, y - r, x + r, y + r, go)


def sc_money(s):
    s.island(15, 11, '#EAF3FB', '#A9BACC')
    for j in range(2):
        yy = 1.4 + j * 2.6
        s.add(1.4, yy, 6.6, yy + 1.8, lambda yy=yy: s.tilt(1.4, yy, 0, 1.65, 1.8, 1.0, 3, 3, 4, base=.4))
    for i, n in enumerate((3, 6, 10, 15)):
        coins(s, 8.2 + i * 1.75, 5.4 - i * .2, n)
        coins(s, 8.2 + i * 1.75, 7.0 - i * .2, max(2, n - 3), AMBER)
    s.person(3.2, 8.4, shirt=BLUE, helmet=None); s.person(4.4, 8.9, shirt=CORAL, helmet=None)
    s.bush(1.6, 9.4, .45); s.tree(13.6, 1.8, .7); s.bush(13.6, 9.6, .4)
    s.flush()
    s.flow([(6.7, 2.4, .5), (8.2, 2.4, .5), (8.2, 4.4, .5)], GOLD)
    s.badge(13.4, 4.8, 4.0, 'rupee', AMBER, stem=1.3)


def sheet(s, x, y, w, d, z, lines=6, head=BLUE, hl=None):
    """A flat paper document with ruled content."""
    def go():
        s.top(z - .08, x + .15, x + w + .25, y + .1, y + d + .2, '#12305A', op='.14')
        s.box(x, y, z, w, d, .07, '#FFFFFF')
        zz = z + .075
        s.top(zz, x + .35, x + w * .55, y + .35, y + .8, head)
        for i in range(lines):
            yy = y + 1.25 + i * (d - 1.8) / lines
            c = '#C7D4E1' if i != hl else GOLD
            s.top(zz, x + .35, x + w * (.62 if i % 2 else .52), yy, yy + .2, c)
            s.top(zz, x + w - 1.25, x + w - .35, yy, yy + .2, '#8FA6BF' if i != hl else AMBER)
    s.add(x, y, x + w, y + d, go)


def sc_bill(s):
    s.island(15, 11, '#EAF3FB', '#A9BACC')
    sheet(s, 1.6, 1.4, 5.6, 7.4, .02, 7, BLUE, 4)

    def meter():
        s.box(9, 1.6, 0, 2.6, 1.5, 4.0, '#DDE7F0')
        s.left(3.1, 9.25, 11.35, 1.9, 3.6, '#1D2B40'); s.left(3.11, 9.45, 11.15, 2.5, 3.3, '#B9F3D0')
        for i, a in enumerate((9.5, 10.1, 10.7)):
            s.left(3.12, a, a + .35, 2.65, 3.15, '#1F7A4D')
        s.left(3.12, 9.45, 9.75, 2.05, 2.3, RED); s.left(3.12, 9.95, 10.25, 2.05, 2.3, GREEN)
    s.add(9, 1.6, 11.6, 3.1, meter)

    def phone():
        s.box(9.6, 6, .02, 2.6, 4, .25, INK); s.top(.29, 9.8, 12, 6.3, 9.7, '#E9F7EF')
        s.top(.3, 10, 11.4, 6.7, 7.5, '#FFFFFF'); s.top(.3, 10.4, 11.8, 7.9, 8.9, '#BDF0CC')
    s.add(9.6, 6, 12.2, 10, phone)
    s.person(13, 4.6, shirt=GOLD, helmet=None); s.bush(13.6, 1.6, .5); s.bush(1.4, 9.8, .4)
    s.flush()
    s.flow([(7.4, 5, .1), (8.8, 5, .1), (9.6, 7.6, .3)], BLUE)
    s.badge(4.6, 5, .1, 'search', BLUE, stem=2.4); s.badge(10.3, 2.4, 4.0, 'bolt', AMBER, stem=1.1)


def sc_quote(s):
    s.island(15, 11, '#EAF3FB', '#A9BACC')
    sheet(s, 1.2, 1.4, 4.8, 7.2, .02, 7, BLUE); sheet(s, 7.4, 1.4, 4.8, 7.2, .02, 7, GREEN, 3)

    def pan():
        s.box(6.35, 4.6, 0, .5, .5, 4.6, SLATE)
    s.person(13.4, 6.6, shirt=BLUE, helmet=GOLD); s.person(13.4, 8.4, shirt=CORAL, helmet=None); s.bush(13.6, 2, .5)
    s.flush()
    for i in range(7):
        yy = 1.4 + 1.25 + i * 5.4 / 7
        s.track = False
        X, Y = s.p(6.7, yy + .1, .02)
        ok = i not in (2, 5)
        s.over.append('<circle cx="%s" cy="%s" r="5.200" fill="%s"/><path d="%s" stroke="#fff" stroke-width="1.700" fill="none" stroke-linecap="round" transform="translate(%s %s)"/>' % (f(X), f(Y), GREEN if ok else RED, 'M-2.4 0l1.700 1.800 3.200-3.600' if ok else 'M-2-2l4 4M2-2l-4 4', f(X), f(Y)))
        s.track = True
    s.badge(3.6, 4.6, .1, 'doc', BLUE, stem=2.6); s.badge(9.8, 4.6, .1, 'search', GREEN, stem=2.6)


def sc_audit(s):
    s.island(16, 12)
    s.ground(1, 15.4, 9, 11.4, PAVE)
    house(s, 1.6, 1.8)
    s.truck(9, 9.4, GOLD); s.person(10.2, 7.4, shirt=BLUE); s.person(11.4, 7.9, shirt=ORANGE); s.person(7.6, 9.2, shirt=CORAL, helmet=None)
    sheet(s, 10.4, 1.6, 3.6, 4.4, .02, 5, BLUE, 2)
    s.tree(14.8, 7.4, .75); s.tree(1.4, 10, .7); s.bush(5, 8, .4)
    s.flush()
    s.badge(4.6, 4, 7, 'search', BLUE); s.badge(12.2, 3.6, .1, 'doc', AMBER, stem=2.2)


def sc_fraud(s):
    s.island(14, 11, '#EAF3FB', '#A9BACC')

    def phone():
        s.box(4.2, 2.2, 0, 5.2, .7, 8.2, INK); s.left(2.91, 4.5, 9.1, .5, 7.7, '#F4F9FD')
        s.left(2.92, 4.8, 7.8, 5.9, 7.1, '#FFE0E0'); s.left(2.92, 5.8, 8.8, 4.3, 5.5, '#DDF0FC'); s.left(2.92, 4.8, 8.1, 2.7, 3.9, '#FFE0E0')
        for z, a, b, c in ((6.6, 5.1, 7.4, RED), (6.2, 5.1, 6.7, '#F2A7A9'), (5.0, 6.1, 8.4, BLUE), (4.65, 6.1, 7.6, '#8CC7EA'), (3.4, 5.1, 7.7, RED), (3.0, 5.1, 6.9, '#F2A7A9')):
            s.left(2.93, a, b, z, z + .2, c)
    s.add(4.2, 2.2, 9.4, 2.9, phone)

    def lock():
        a, b = s.p(3, 7.4, 2.2)
        s.w('<path d="M%s,%s v-14 a14,14 0 0 1 28,0 v14" fill="none" stroke="#7A8CA3" stroke-width="6"/>' % (f(a - 14), f(b + 8)))
        s.box(1.9, 6.7, 0, 2.2, 1.4, 1.9, GOLD); s.left(8.1, 2.8, 3.2, .5, 1.3, NAVY)
    s.add(1.9, 6.7, 4.1, 8.1, lock)
    coins(s, 10.8, 5.4, 5); coins(s, 12, 4.4, 8, AMBER)
    s.person(7.6, 7.4, shirt=BLUE, helmet=None); s.person(8.8, 8.1, shirt=GREEN, helmet=None)
    s.flush()
    s.badge(6.8, 2.6, 8.2, 'alert', RED, stem=1); s.badge(3, 7.4, 3.6, 'shield', GREEN, stem=1.4)


def sc_partner(s):
    s.island(17, 12)
    s.ground(1, 16.4, 8.4, 11.4, PAVE)
    house(s, 8, 1.6)
    s.truck(1.6, 8.8, BLUE); s.person(4.6, 6.4, shirt=ORANGE); s.person(6.2, 7.2, shirt=BLUE); s.person(7.4, 9.8, shirt=GOLD, helmet=None); s.person(8.6, 9.4, shirt=CORAL, helmet=None)
    coins(s, 1.9, 3.4, 5); coins(s, 3.4, 3.4, 8, AMBER); s.tree(1.6, 6.4, .7); s.tree(15.8, 7.4, .75)
    s.flush()
    s.badge(11, 4, 7, 'home', AMBER); s.badge(5.4, 6.8, 2.2, 'people', BLUE, stem=1.4)


def sc_branch(s):
    s.island(18, 13)
    s.ground(1, 17.4, 8.6, 12.2, PAVE)
    tower(s, 2, 1.6, 9.4, 5.6, 5.4, WALL, GOLD, 5, 2.1, lit=((1, 2),))

    def sign():
        s.left(7.24, 3.2, 10.2, 5.75, 7.0, '#FFFFFF', stroke=GOLD, sw=1.6)
        a, b = s.p(6.7, 7.25, 6.1)
        s.w('<text transform="matrix(1 .5 0 1 %s %s)" text-anchor="middle" font-family="Google Sans Flex,Arial,sans-serif" font-size="13" font-weight="800" fill="#0277BD">RAY2VOLT</text>' % (f(a), f(b)))
    s.add(3.2, 7.21, 10.2, 7.26, sign)
    s.truck(11.4, 9, GOLD); s.car(3, 9.4, BLUE); s.tree(13.6, 3, .9); s.tree(16.2, 6, .8); s.bush(12.6, 6.8, .45)
    s.person(7.6, 9.4, shirt=BLUE); s.person(8.7, 9.9, shirt=ORANGE); s.person(9.7, 9.3, shirt=GOLD, helmet=None)
    s.flush()
    s.badge(9.4, 3.2, 6.4, 'pin', RED, stem=2)


def sc_investor(s):
    s.island(25, 16, '#E3ECF4', '#94A6BB')
    shed(s, 1.6, 1.8, 15, 8.4, 4.4, 1.7, cols=9, rows=3, doors=((4, 6.2), (11, 13.2)), vents=3)
    for i, n in enumerate((4, 8, 13, 19)):
        coins(s, 19.4 + (i % 2) * 1.7, 3 + i * 2.2, n, GOLD if i % 2 else AMBER, .72)
    sheet(s, 5, 11.6, 4.4, 3.4, .02, 3, BLUE); s.person(11.4, 12.4, shirt=NAVY, helmet=None); s.person(12.8, 12.9, shirt=CORAL, helmet=None); s.person(14.4, 11.8, shirt=ORANGE)
    s.tree(23.4, 13.4, .8); s.tree(2.2, 13.8, .75)
    s.flush()
    s.flow([(16.8, 6, 4.8), (18, 6, 4.4), (18, 6, .3), (18.8, 6, .3)], GOLD)
    s.badge(9, 6, 6.2, 'sun', AMBER); s.badge(21.1, 9.6, 5.0, 'rupee', AMBER, stem=1.3)


def sc_team(s):
    s.island(18, 11)
    farm(s, 1.4, 1.4, 2, 9, 2.6)
    for i, (c, h) in enumerate(((BLUE, GOLD), (ORANGE, WALL), (GOLD, None), (GREEN, GOLD), (CORAL, None), (BLUE, WALL))):
        s.person(3.4 + i * 2.1, 8.2 + (i % 2) * .7, shirt=c, helmet=h, s=1.25)
    s.tree(16.6, 2.2, .85); s.bush(1.6, 9.4, .45); s.bush(16.8, 8, .5)
    s.flush()
    s.badge(8, 3, 1.6, 'sun', AMBER)


def sc_install(s):
    """A plant being built: structure, modules going up, a van below."""
    s.island(17, 13)
    s.ground(1, 16.4, 10, 12.4, PAVE)

    def roof():
        s.shadow(1.6, 1.4, 12.6, 8.4, 2)
        s.box(1.6, 1.4, 0, 11, 7, 3.4, WALL); s.windows('left', 8.4, 2.4, 11.8, 1.1, 2.4, 5, 1); s.windows('right', 12.6, 2, 7.8, 1.1, 2.4, 3, 1)
        s.box(1.6, 1.4, 3.4, 11, 7, .3, STONE); s.top(3.55, 1.85, 12.35, 1.65, 8.15, '#D3DEE9')
        s.tilt(2.2, 1.9, 3.55, 1.45, 2.1, 1, 6, 3, 4); s.tilt(2.2, 5.2, 3.55, 1.45, 2.1, 1, 3, 3, 4)
        for a in (6.9, 8.4, 9.9, 11.4):
            s.line([(a, 5.2, 3.55), (a, 5.2, 4.75)], SLATE, 2); s.line([(a, 7.3, 3.55), (a, 7.3, 3.75)], SLATE, 2); s.line([(a, 5.2, 4.75), (a, 7.3, 3.75)], SLATE, 2)
        s.line([(6.9, 5.2, 4.75), (11.4, 5.2, 4.75)], SLATE, 2); s.line([(6.9, 7.3, 3.75), (11.4, 7.3, 3.75)], SLATE, 2)
    s.add(1.6, 1.4, 12.6, 8.4, roof)
    s.flush()
    s.person(8.4, 7.8, 3.6, shirt=ORANGE); s.person(10.4, 7.8, 3.6, shirt=BLUE)
    s.truck(8, 10.4, GOLD); s.person(5.6, 10.6, shirt=BLUE); s.tree(15.2, 3, .85); s.tree(15.4, 7, .75); s.bush(2, 9.4, .4)
    s.flush()
    s.badge(4.4, 3, 5.0, 'sun', AMBER); s.badge(9.4, 6, 4.9, 'wrench', BLUE, stem=2.2)


def sc_components(s):
    """The quote anatomy: a shed roof opened up into its priced parts."""
    s.island(24, 16, '#EEF5FB', '#A9BACC')
    s.pole(22, 2.2, 7.4)
    shed(s, 1.6, 1.6, 12.6, 8, 4.2, 1.7, cols=7, rows=3, doors=((3.4, 5.4),), vents=0)
    s.add(15.4, 4.2, 16.8, 5.2, lambda: (s.shadow(15.4, 4.2, 16.8, 5.2, .8), s.box(15.4, 4.2, 0, 1.4, 1, 2.8, '#FF9F1C'), s.left(5.2, 15.6, 16.6, 1.6, 2.4, '#FFF1D6')))
    s.add(17.6, 4.2, 18.5, 5.0, lambda: (s.box(17.6, 4.2, 0, 1, .8, 2.0, SKY), s.left(5, 17.8, 18.4, 1.0, 1.6, '#FFFFFF')))
    s.add(19.5, 4.2, 20.3, 5.0, lambda: (s.box(19.5, 4.2, 0, .8, .7, 1.8, '#B9C8D8'), s.left(4.9, 19.65, 20.15, 1.0, 1.5, '#1D2B40')))
    # lightning arrester and earth pits
    s.add(15.0, 1.8, 15.2, 2.0, lambda: s.line([(15.1, 1.9, 0), (15.1, 1.9, 8.4)], '#7A8CA3', 2.4))
    for i in range(3):
        s.add(15 + i * 1.7, 9.4, 16 + i * 1.7, 10.4, lambda i=i: (s.cyl(15.5 + i * 1.7, 9.9, 0, .5, .2, '#8FA3BA', top='#5F7189'), s.disc(15.5 + i * 1.7, 9.9, .22, .16, '#C98A55')))
    # rail profile + cable drum
    s.add(3, 12, 8, 13, lambda: [s.box(3, 12 + k * .7, 0, 5, .3, .3, '#B7C4D3') for k in range(3)])

    def drum():
        s.cyl(11, 12.8, 0, .9, .2, '#C99A63'); s.cyl(11, 12.8, .2, .65, .9, RED); s.cyl(11, 12.8, 1.1, .9, .2, '#C99A63')
    s.add(10.1, 11.9, 11.9, 13.7, drum)
    sheet(s, 14.4, 12, 3.6, 3, .02, 3, BLUE); s.person(20.4, 12.4, shirt=BLUE); s.person(21.6, 13, shirt=ORANGE)
    s.flush()
    s.flow([(14.4, 8, 4.0), (14.9, 8, 3.6), (14.9, 4.8, 1.0), (15.4, 4.8, 1.0)], GOLD)
    s.flow([(16.8, 4.7, 1.0), (17.6, 4.7, 1.0)], BLUE); s.flow([(18.6, 4.7, 1.0), (19.5, 4.7, 1.0)], BLUE)
    s.flow([(20.2, 4.4, 1.8), (20.8, 4.0, 6.2), (21, 2.2, 6.8)], BLUE)


def sc_panel(s):
    """A module opened into its layers."""
    s.island(11, 9, '#EAF3FB', '#A9BACC')
    s.flush()
    for i, (z, c, kind) in enumerate(((1.0, '#64748B', 'jb'), (2.3, '#E8EEF4', 'back'), (3.6, '#CFE7F7', 'eva'), (4.9, None, 'cells'), (6.2, '#CFE7F7', 'eva'), (7.5, '#DDF1FC', 'glass'), (8.8, '#B9C8D8', 'frame'))):
        x0, x1, y0, y1 = 2, 9, 1.8, 7
        q = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        if kind == 'cells':
            for a in range(6):
                for b in range(4):
                    s.box(x0 + a * 1.17, y0 + b * 1.3, z, 1.07, 1.2, .1, PV, top='url(#pv)')
        elif kind == 'frame':
            s.w('<path fill-rule="evenodd" d="%s%s" fill="#C3D0DE" stroke="#8FA3BA" stroke-width="1"/>' % (s.path(q, True), s.path([(x0 + .3, y0 + .3, z), (x1 - .3, y0 + .3, z), (x1 - .3, y1 - .3, z), (x0 + .3, y1 - .3, z)], True)))
        elif kind == 'jb':
            s.box(4.7, 3.6, z - .2, 1.6, 1, .5, INK); s.line([(5.2, 4.6, z), (5.2, 7.4, z - .7), (6.0, 8.2, z - .95)], RED, 2.4); s.line([(6.3, 4.2, z), (9.4, 4.2, z - .7), (10, 5, z - .95)], INK, 2.4)
        else:
            s.box(x0, y0, z, 7, 5.2, .12, c, top=c)
            if kind == 'glass':
                s.quad([(3, y0, z + .13), (4.4, y0, z + .13), (3.6, y1, z + .13), (2.2, y1, z + .13)], '#FFFFFF', op='.6')
    for a, b in ((x0, y1), (x1, y1), (x1, y0)):
        s.line([(a, b, 1), (a, b, 8.8)], '#94A3B8', 1, ' stroke-dasharray="3 4"')


SCENES = {k[3:]: v for k, v in list(globals().items()) if k.startswith('sc_')}


def main(names):
    os.makedirs(OUT, exist_ok=True)
    jobs = {n.replace('_', '-'): (fn, {}) for n, fn in SCENES.items()}
    jobs['home-hybrid'] = (sc_home, {'battery': True})
    for n, (fn, kw) in jobs.items():
        if names and n not in names:
            continue
        s = Scene(n)
        fn(s, **kw)
        svg = s.svg()
        with open(os.path.join(OUT, n + '.svg'), 'w') as h:
            h.write(svg)
        print('%-14s %5.1f KB' % (n, len(svg) / 1024))


if __name__ == '__main__':
    main(sys.argv[1:])
