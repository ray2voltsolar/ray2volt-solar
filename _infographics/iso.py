"""Isometric scene engine for the site illustrations (images/iso/*.svg).

x runs down-right, y runs down-left, z runs up, in a 2:1 projection that matches
energy-flow.js. Objects are added with a footprint and sorted back to front.
Run `python3 _infographics/scenes.py` from the repo root to rebuild every scene.
"""
import math

U = 14.0

# ── Colours ────────────────────────────────────────────────────────────────
WALL, WALL2, STONE = '#FFFFFF', '#F1F5FA', '#DCE5EF'
NAVY, INK, SLATE = '#12305A', '#1B2735', '#7A8CA3'
SKY, BLUE, DEEP = '#7CC8F5', '#0288D1', '#01579B'
GOLD, AMBER, SUN = '#FFB300', '#F08C00', '#FFD54F'
GREEN, LEAF, GRASS = '#22A565', '#4DB878', '#CFEBD2'
RED, CORAL, ORANGE = '#E5484D', '#FF7A59', '#EA580C'
ROAD, PAVE, SOIL = '#64748B', '#E6EDF4', '#B98F62'
GLASS, GLASSLIT = '#A9D6F5', '#FFD98A'
PV, PVLINE, PVFRAME = '#17458C', '#5C8FD6', '#D5E0EC'


def hexrgb(c):
    c = c.lstrip('#')
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(c, d, t):
    a, b = hexrgb(c), hexrgb(d)
    return '#%02X%02X%02X' % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, t):
    return mix(c, '#1A3358', t) if t > 0 else mix(c, '#FFFFFF', -t)


def f(n):
    s = '%.1f' % n
    return s[:-2] if s.endswith('.0') else s


class Scene:
    def __init__(self, name):
        self.name, self.items, self.over = name, [], []
        self.out = []
        self.b = [1e9, 1e9, -1e9, -1e9]
        self.ox = self.oy = self.oz = 0
        self.defs, self.uid, self.track = [], 0, True

    # ── projection ─────────────────────────────────────────────────────────
    def p(self, x, y, z=0):
        x, y, z = x + self.ox, y + self.oy, z + self.oz
        X, Y = (x - y) * U, (x + y) * U * .5 - z * U
        if self.track:
            b = self.b
            b[0], b[1], b[2], b[3] = min(b[0], X), min(b[1], Y), max(b[2], X), max(b[3], Y)
        return X, Y

    def pts(self, cs):
        return ' '.join('%s,%s' % (f(a), f(b)) for a, b in (self.p(*c) for c in cs))

    def path(self, cs, close=False):
        return 'M' + ' L'.join('%s,%s' % (f(a), f(b)) for a, b in (self.p(*c) for c in cs)) + ('Z' if close else '')

    def w(self, s):
        self.out.append(s)

    # ── ordering ───────────────────────────────────────────────────────────
    def add(self, x0, y0, x1, y1, fn):
        """Queue fn() with its footprint; build() draws far objects first."""
        off = (self.ox, self.oy, self.oz)
        self.items.append(((x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1]), off, fn))

    def flush(self):
        n, items = len(self.items), self.items
        behind = [[] for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                a, b = items[i][0], items[j][0]
                e = .001
                if (a[2] <= b[0] + e or a[3] <= b[1] + e) and not (b[2] <= a[0] + e or b[3] <= a[1] + e):
                    behind[j].append(i)
        done, state = [], [0] * n
        order = sorted(range(n), key=lambda i: sum(items[i][0]))

        def visit(i):
            if state[i]:
                return
            state[i] = 1
            for k in sorted(behind[i], key=lambda q: sum(items[q][0])):
                visit(k)
            done.append(i)
        for i in order:
            visit(i)
        for i in done:
            self.ox, self.oy, self.oz = items[i][1]
            items[i][2]()
        self.ox = self.oy = self.oz = 0
        self.items = []

    def at(self, x, y, z=0):
        s = self

        class Ctx:
            def __enter__(c):
                c.o = (s.ox, s.oy, s.oz)
                s.ox, s.oy, s.oz = s.ox + x, s.oy + y, s.oz + z

            def __exit__(c, *a):
                s.ox, s.oy, s.oz = c.o
        return Ctx()

    # ── primitives ─────────────────────────────────────────────────────────
    def quad(self, cs, fill, stroke=None, sw=.8, op=None, extra=''):
        self.w('<polygon points="%s" fill="%s"%s%s%s/>' % (
            self.pts(cs), fill, ' stroke="%s" stroke-width="%s" stroke-linejoin="round"' % (stroke, sw) if stroke else '',
            ' opacity="%s"' % op if op else '', extra))

    def line(self, cs, c, sw=1, extra=''):
        self.w('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s/>' % (self.path(cs), c, sw, extra))

    def box(self, x, y, z, w, d, h, c, top=None, left=None, right=None):
        X, Y, Z = x + w, y + d, z + h
        self.quad([(x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)], left or shade(c, .05))
        self.quad([(X, y, z), (X, Y, z), (X, Y, Z), (X, y, Z)], right or shade(c, .17))
        self.quad([(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], top or shade(c, -.25))

    def left(self, y, x0, x1, z0, z1, c, **k):
        self.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], c, **k)

    def right(self, x, y0, y1, z0, z1, c, **k):
        self.quad([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], c, **k)

    def top(self, z, x0, x1, y0, y1, c, **k):
        self.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], c, **k)

    def disc(self, x, y, z, r, c, extra=''):
        a, b = self.p(x, y, z)
        self.p(x + r, y - r, z), self.p(x - r, y + r, z)
        self.w('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s/>' % (f(a), f(b), f(r * U * 1.414), f(r * U * .707), c, extra))

    def cyl(self, x, y, z, r, h, c, top=None):
        a, b = self.p(x, y, z)
        t = self.p(x, y, z + h)[1]
        self.p(x + r, y - r, z), self.p(x - r, y + r, z + h)
        rx, ry = r * U * 1.414, r * U * .707
        self.w('<path d="M%s,%s V%s A%s %s 0 0 0 %s,%s V%s Z" fill="%s"/>' % (f(a - rx), f(t), f(b), f(rx), f(ry), f(a + rx), f(b), f(t), shade(c, .06)))
        self.w('<path d="M%s,%s V%s A%s %s 0 0 0 %s,%s V%s Z" fill="%s"/>' % (f(a + rx * .15), f(t + ry), f(b + ry * .98), f(rx), f(ry), f(a + rx), f(b), f(t), shade(c, .17)))
        self.w('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>' % (f(a), f(t), f(rx), f(ry), top or shade(c, -.3)))

    def ball(self, x, y, z, r, c):
        a, b = self.p(x, y, z)
        R = r * U
        self.b[0], self.b[2] = min(self.b[0], a - R), max(self.b[2], a + R)
        self.b[1] = min(self.b[1], b - R)
        self.w('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(a), f(b), f(R), shade(c, .14)))
        self.w('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(a - R * .14), f(b - R * .14), f(R * .84), c))
        self.w('<circle cx="%s" cy="%s" r="%s" fill="%s" opacity=".55"/>' % (f(a - R * .32), f(b - R * .34), f(R * .42), shade(c, -.35)))

    # ── ground ─────────────────────────────────────────────────────────────
    def island(self, w, d, c=GRASS, side=None, h=.9):
        """The floating slab every scene stands on, drawn at once."""
        r = 1.1

        def rim(z, inset=0):
            pts = []
            for cx, cy, a0 in ((w - r, r, -90), (w - r, d - r, 0), (r, d - r, 90), (r, r, 180)):
                for i in range(5):
                    a = math.radians(a0 + i * 22.5)
                    pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
            return pts
        self.quad(rim(-h - 1.3), '#12305A', op='.10')
        for k, (z0, z1, col) in enumerate(((-h, -.28, side or SOIL), (-.28, 0, shade(c, .22)))):
            lo, hi = rim(z0), rim(z1)
            for i in range(1, 14):
                q = [lo[i - 1], lo[i], hi[i], hi[i - 1]]
                tone = .02 if i > 8 else (.1 + .015 * (8 - i))
                self.quad(q, shade(col, tone), stroke=shade(col, tone), sw=.6)
        self.quad(rim(0), c)

    def ground(self, x0, x1, y0, y1, c, **k):
        self.top(.01, x0, x1, y0, y1, c, **k)

    def road(self, x0, x1, y0, y1, along='x'):
        self.ground(x0, x1, y0, y1, '#7C8CA2')
        m = (y0 + y1) / 2 if along == 'x' else (x0 + x1) / 2
        a = (x0 + .4, m, .02) if along == 'x' else (m, y0 + .4, .02)
        b = (x1 - .4, m, .02) if along == 'x' else (m, y1 - .4, .02)
        self.line([a, b], '#FFFFFF', 1.4, ' stroke-dasharray="7 7" opacity=".8"')

    def shadow(self, x0, y0, x1, y1, reach=1.6):
        self.quad([(x1, y0, 0), (x1 + reach, y0 + reach * .4, 0), (x1 + reach, y1 + reach * .4, 0), (x1, y1, 0)], '#12305A', op='.10')

    # ── parts ──────────────────────────────────────────────────────────────
    def windows(self, face, at, a0, a1, z0, z1, cols, rows, c=GLASS, gap=.3, lit=()):
        W, H = (a1 - a0 + gap) / cols, (z1 - z0 + gap) / rows
        n = 0
        for r in range(rows):
            for q in range(cols):
                s, t = a0 + q * W, z0 + r * H
                col = GLASSLIT if n in lit else (c if face == 'left' else shade(c, .1))
                n += 1
                (self.left if face == 'left' else self.right)(at, s, s + W - gap, t, t + H - gap, col)

    def module(self, cs, cols=3, rows=5, frame=True):
        """One solar module (or block) on the plane bl, br, fr, fl."""
        def lerp(a, b, t):
            return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        bl, br, fr, fl = cs
        self.quad(cs, 'url(#pv)', stroke=PVFRAME, sw=1.1)
        d = ''.join(self.path([lerp(bl, br, i / cols), lerp(fl, fr, i / cols)]) for i in range(1, cols))
        d += ''.join(self.path([lerp(bl, fl, j / rows), lerp(br, fr, j / rows)]) for j in range(1, rows))
        if d:
            self.w('<path d="%s" stroke="%s" stroke-width=".5" opacity=".75" fill="none"/>' % (d, PVLINE))
        m0, m1 = lerp(bl, br, .12), lerp(bl, br, .34)
        n0, n1 = lerp(fl, fr, .30), lerp(fl, fr, .52)
        self.quad([m0, m1, n1, n0], '#FFFFFF', op='.13')

    def tilt(self, x, y, z, w, d, rise=.7, n=1, cols=3, rows=3, legs=True, gap=.08, base=.15):
        """A tilted row of n modules along x, facing the viewer's left."""
        if legs:
            for i in range(n + 1):
                xx = x + (w + gap) * i - (gap if i == n else 0)
                self.line([(xx, y, z), (xx, y, z + base + rise)], SLATE, 1.5)
                self.line([(xx, y + d, z), (xx, y + d, z + base)], SLATE, 1.5)
        for i in range(n):
            a = x + i * (w + gap)
            self.module([(a, y, z + base + rise), (a + w, y, z + base + rise), (a + w, y + d, z + base), (a, y + d, z + base)], cols, rows)

    def tree(self, x, y, s=1, c=LEAF):
        def go():
            self.disc(x + .25, y + .1, .01, .75 * s, '#12305A', ' opacity=".10"')
            self.box(x - .1 * s, y - .1 * s, 0, .2 * s, .2 * s, 1.2 * s, '#9A7556')
            self.ball(x, y, 1.75 * s, .95 * s, c)
            self.ball(x - .1, y, 2.75 * s, .66 * s, shade(c, -.1))
        self.add(x - .5 * s, y - .5 * s, x + .5 * s, y + .5 * s, go)

    def palm(self, x, y, s=1):
        def go():
            self.disc(x + .2, y + .1, .01, .6 * s, '#12305A', ' opacity=".10"')
            self.line([(x, y, 0), (x + .1, y, 1.6 * s), (x, y, 3.2 * s)], '#A98058', 3.4 * s)
            a, b = self.p(x, y, 3.2 * s)
            self.b[1] = min(self.b[1], b - 18 * s)
            for i, (dx, dy) in enumerate(((-20, 6), (-15, -10), (0, -16), (15, -10), (20, 6), (-8, 12), (9, 12))):
                self.w('<path d="M%s,%s q%s,%s %s,%s q%s,%s %s,%s z" fill="%s"/>' % (
                    f(a), f(b), f(dx * .4 * s), f((dy - 11) * .8 * s), f(dx * s), f(dy * s), f(-dx * .35 * s), f(-7 * s), f(-dx * s), f(-dy * s), shade(GREEN, -.12 * (i % 3))))
        self.add(x - .3, y - .3, x + .3, y + .3, go)

    def bush(self, x, y, s=.5, c=LEAF):
        self.add(x - s, y - s, x + s, y + s, lambda: self.ball(x, y, s * .7, s, c))

    def person(self, x, y, z=0, shirt=BLUE, helmet=GOLD, s=1, tool=None):
        def go():
            a, b = self.p(x, y, z)
            self.p(x, y, z + 2.1 * s)
            k = 10.5 * s
            q = lambda v: f(v * k)
            self.w('<g transform="translate(%s %s)"><ellipse rx="%s" ry="%s" fill="#12305A" opacity=".16"/>' % (f(a), f(b), q(.55), q(.24)))
            self.w('<path d="M%s,0 L%s,%s M%s,0 L%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (q(-.2), q(-.16), q(-1), q(.22), q(.16), q(-1), NAVY, q(.32)))
            self.w('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (q(-.4), q(-2), q(.8), q(1.15), q(.28), shirt))
            if tool == 'mop':
                self.w('<path d="M%s,%s L%s,%s" stroke="#7A8CA3" stroke-width="%s" stroke-linecap="round"/><path d="M%s,%s l%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (q(.1), q(-1.7), q(-2.3), q(.1), q(.13), q(-2.75), q(-.15), q(.9), q(.5), BLUE, q(.3)))
            self.w('<path d="M%s,%s L%s,%s L%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" fill="none"/>' % ((q(-.3), q(-1.75), q(-.75), q(-1.3), q(-.95), q(-1.35)) if tool else (q(-.34), q(-1.75), q(-.52), q(-1.25), q(-.46), q(-.95)) , *(shade(shirt, .12), q(.26))) if False else '')
            ax = (-.34, -1.72, -.8, -1.3, -1.0, -1.25) if tool else (-.36, -1.72, -.55, -1.2, -.5, -.9)
            self.w('<path d="M%s,%s L%s,%s L%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" fill="none"/>' % (*[q(v) for v in ax], shade(shirt, .12), q(.26)))
            self.w('<circle cy="%s" r="%s" fill="#C98F66"/>' % (q(-2.42), q(.4)))
            if helmet:
                self.w('<path d="M%s,%s a%s,%s 0 0 1 %s,0 z" fill="%s"/>' % (q(-.52), q(-2.46), q(.52), q(.52), q(1.04), helmet))
            else:
                self.w('<path d="M%s,%s a%s,%s 0 0 1 %s,0 z" fill="#2B2320"/>' % (q(-.42), q(-2.5), q(.42), q(.42), q(.84)))
            self.w('</g>')
        self.add(x - .3, y - .3, x + .3, y + .3, go)

    def car(self, x, y, c=BLUE, along='x'):
        L, W = (2.6, 1.3) if along == 'x' else (1.3, 2.6)

        def go():
            self.ground(x - .1, x + L + .3, y, y + W + .2, '#12305A', op='.12')
            self.box(x, y, .22, L, W, .5, c)
            if along == 'x':
                self.box(x + .45, y + .1, .72, 1.5, W - .2, .45, GLASS, top=shade(c, -.1))
                wh = [(x + .55, y + W), (x + 2.0, y + W)]
            else:
                self.box(x + .1, y + .5, .72, W, 1.5, .45, GLASS, top=shade(c, -.1)) if False else self.box(x + .1, y + .5, .72, L - .2, 1.5, .45, GLASS, top=shade(c, -.1))
                wh = [(x + L, y + .55), (x + L, y + 2.0)]
            for a, b in wh:
                X, Y = self.p(a, b, .24)
                self.w('<ellipse cx="%s" cy="%s" rx="3.3" ry="3.8" fill="%s"/><circle cx="%s" cy="%s" r="1.4" fill="#C3CEDB"/>' % (f(X), f(Y), INK, f(X), f(Y)))
        self.add(x, y, x + L, y + W, go)

    def truck(self, x, y, c=BLUE, along='x', body=WALL):
        def go():
            if along == 'x':
                self.ground(x, x + 5.3, y, y + 1.9, '#12305A', op='.12')
                self.box(x, y, .4, 3.6, 1.6, 1.9, body)
                self.left(y + 1.6, x + .25, x + 3.35, 1.2, 1.5, c)
                self.box(x + 3.7, y + .1, .4, 1.2, 1.4, 1.4, c)
                self.right(x + 4.9, y + .25, y + 1.35, 1.1, 1.6, GLASS)
                self.left(y + 1.5, x + 4.05, x + 4.75, 1.1, 1.6, GLASS)
                wh = [(x + .7, y + 1.6), (x + 1.5, y + 1.6), (x + 4.3, y + 1.6)]
            else:
                self.ground(x, x + 1.9, y, y + 5.3, '#12305A', op='.12')
                self.box(x, y, .4, 1.6, 3.6, 1.9, body)
                self.right(x + 1.6, y + .25, y + 3.35, 1.2, 1.5, c)
                self.box(x + .1, y + 3.7, .4, 1.4, 1.2, 1.4, c)
                self.left(y + 4.9, x + .25, x + 1.35, 1.1, 1.6, GLASS)
                self.right(x + 1.5, y + 4.05, y + 4.75, 1.1, 1.6, GLASS)
                wh = [(x + 1.6, y + .7), (x + 1.6, y + 1.5), (x + 1.6, y + 4.3)]
            for a, b in wh:
                X, Y = self.p(a, b, .36)
                self.w('<ellipse cx="%s" cy="%s" rx="4.4" ry="5.2" fill="%s"/><circle cx="%s" cy="%s" r="1.9" fill="#C3CEDB"/>' % (f(X), f(Y), INK, f(X), f(Y)))
        self.add(x, y, x + (5 if along == 'x' else 1.6), y + (1.6 if along == 'x' else 5), go)

    def pole(self, x, y, h=7):
        def go():
            self.box(x - .13, y - .13, 0, .26, .26, h, '#94A3B8')
            self.box(x - 1.1, y - .09, h - .7, 2.2, .18, .18, '#94A3B8')
            for i in (-1, 0, 1):
                self.cyl(x + i * .95, y, h - .5, .08, .28, '#E8F1F8')
        self.add(x - .3, y - .3, x + .3, y + .3, go)

    def pylon(self, x, y, h=11, s=1.1):
        def go():
            c = '#8395AB'
            t = h * .62
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.line([(x + a * s, y + b * s, 0), (x + a * s * .32, y + b * s * .32, t), (x + a * .1, y + b * .1, h)], c, 1.7)
            for lv in range(5):
                z0, z1 = t * lv / 5, t * (lv + 1) / 5
                r0, r1 = s * (1 - .68 * lv / 5), s * (1 - .68 * (lv + 1) / 5)
                self.line([(x - r0, y + r0, z0), (x + r1, y + r1, z1)], c, .8)
                self.line([(x + r0, y + r0, z0), (x - r1, y + r1, z1)], c, .8)
                self.line([(x + r0, y - r0, z0), (x + r1, y + r1, z1)], c, .8)
                self.line([(x + r0, y + r0, z0), (x + r1, y - r1, z1)], c, .8)
                self.line([(x - r1, y + r1, z1), (x + r1, y + r1, z1), (x + r1, y - r1, z1)], c, .8)
            for z, L in ((h * .66, 2.3), (h * .8, 1.8), (h * .93, 1.3)):
                self.line([(x - L, y, z), (x + L, y, z)], c, 1.8)
                self.line([(x - L, y, z), (x, y, z + .7), (x + L, y, z)], c, 1)
                for q in (-L, L):
                    self.line([(x + q, y, z), (x + q, y, z - .5)], '#DCE7F0', 2.4)
        self.add(x - s, y - s, x + s, y + s, go)

    def wire(self, a, b, sag=14, c='#94A3B8', sw=1, track=True):
        t, self.track = self.track, track
        (x0, y0), (x1, y1) = self.p(*a), self.p(*b)
        self.track = t
        self.over.append('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(x0), f(y0), f((x0 + x1) / 2), f((y0 + y1) / 2 + sag), f(x1), f(y1), c, sw))

    def flow(self, cs, c=GOLD, sw=3, rev=False, r=9, on_top=True):
        """An animated power line: a soft track with bright dashes moving along it."""
        p = [self.p(*q) for q in cs]
        d = 'M%s,%s' % (f(p[0][0]), f(p[0][1]))
        for i in range(1, len(p) - 1):
            a, b, e = p[i - 1], p[i], p[i + 1]
            la, le = math.dist(a, b) or 1, math.dist(b, e) or 1
            ra, re = min(r, la / 2), min(r, le / 2)
            s = (b[0] + (a[0] - b[0]) * ra / la, b[1] + (a[1] - b[1]) * ra / la)
            t = (b[0] + (e[0] - b[0]) * re / le, b[1] + (e[1] - b[1]) * re / le)
            d += ' L%s,%s Q%s,%s %s,%s' % (f(s[0]), f(s[1]), f(b[0]), f(b[1]), f(t[0]), f(t[1]))
        d += ' L%s,%s' % (f(p[-1][0]), f(p[-1][1]))
        s = '<path d="%s" fill="none" stroke="#FFFFFF" stroke-width="%s" stroke-linecap="round" opacity=".85"/><path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" opacity=".35"/><path class="fl%s" d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-dasharray="1 11"/>' % (
            d, sw + 2.6, d, c, sw, ' rv' if rev else '', d, shade(c, .08), sw + 1)
        (self.over if on_top else self.out).append(s)

    def badge(self, x, y, z, icon, c=BLUE, r=13, stem=1.6):
        """A round map-pin badge with a small glyph, floating over the scene."""
        a, b = self.p(x, y, z)
        t = b - stem * U
        self.b[1] = min(self.b[1], t - r * 2 - 2)
        g = GLYPH[icon]
        self.over.append('<g><path d="M%s,%s L%s,%s" stroke="%s" stroke-width="2"/><circle cx="%s" cy="%s" r="3" fill="%s"/>'
                         '<g class="bob"><circle cx="%s" cy="%s" r="%s" fill="#FFFFFF" stroke="%s" stroke-width="2.5"/>'
                         '<g transform="translate(%s %s) scale(%s)" fill="none" stroke="%s" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">%s</g></g></g>' % (
                             f(a), f(b), f(a), f(t), c, f(a), f(b), c, f(a), f(t - r), r, c, f(a - r * .62), f(t - r - r * .62), f(r * 1.24 / 24), shade(c, .1), g))

    # ── output ─────────────────────────────────────────────────────────────
    def svg(self, pad=12, sky=0):
        self.flush()
        x0, y0, x1, y1 = self.b
        x0, y0, x1, y1 = x0 - pad, y0 - pad - sky, x1 + pad, y1 + pad
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s %s %s %s" width="%d" height="%d">'
                '<style>.fl{animation:f 1.1s linear infinite}.rv{animation-direction:reverse}.bob{animation:b 4s ease-in-out infinite}'
                '.spin{animation:s 6s linear infinite;transform-box:fill-box;transform-origin:center}'
                '@keyframes f{to{stroke-dashoffset:-12}}@keyframes b{50%%{transform:translateY(-4px)}}@keyframes s{to{transform:rotate(360deg)}}'
                '@media (prefers-reduced-motion:reduce){.fl,.bob,.spin{animation:none}}</style>'
                '<defs><linearGradient id="pv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2F6FC4"/><stop offset=".55" stop-color="#17458C"/><stop offset="1" stop-color="#0F3270"/></linearGradient>%s</defs>%s%s</svg>') % (
            f(x0), f(y0), f(x1 - x0), f(y1 - y0), round(x1 - x0), round(y1 - y0), ''.join(self.defs), ''.join(self.out), ''.join(self.over))


GLYPH = {
    'bolt': '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    'sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6 19 19M5 19l1.4-1.4M17.6 6.4 19 5"/>',
    'rupee': '<path d="M7 4h10M7 9h10M7 4c8 0 8 9 0 9h-1l8 8"/>',
    'home': '<path d="m3 11 9-8 9 8v10H3zM9 21v-7h6v7"/>',
    'cross': '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/>',
    'factory': '<path d="M3 21V9l6 4V9l6 4V4h6v17z"/>',
    'snow': '<path d="M12 2v20M3.5 7l17 10M20.5 7l-17 10M9 3.5l3 2.5 3-2.5M9 20.5l3-2.5 3 2.5"/>',
    'check': '<path d="m4 12 6 6L20 6"/>',
    'shield': '<path d="M12 2 4 5v7c0 5 3.5 8.500 8 10 4.500-1.500 8-5 8-10V5z"/>',
    'drop': '<path d="M12 2s7 8 7 13a7 7 0 0 1-14 0c0-5 7-13 7-13z"/>',
    'wrench': '<path d="M15 6a4 4 0 0 0 5 5l-9 9a2.800 2.800 0 0 1-4-4l9-9"/><path d="M15 6a5 5 0 0 1 4-4l-2 4 1 1 4-2a5 5 0 0 1-2 6"/>',
    'pin': '<path d="M12 22s8-7 8-13a8 8 0 0 0-16 0c0 6 8 13 8 13z"/><circle cx="12" cy="9" r="3"/>',
    'battery': '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2M6 10v4M10 10v4M14 10v4"/>',
    'alert': '<path d="M12 3 2 20h20zM12 10v4M12 17v.1"/>',
    'cap': '<path d="M2 9l10-5 10 5-10 5zM6 11v5c3 3 9 3 12 0v-5"/>',
    'bed': '<path d="M2 5v14M2 15h20v4M22 15v-3a3 3 0 0 0-3-3h-8v6"/><circle cx="6.500" cy="11" r="2"/>',
    'cart': '<path d="M2 3h3l3 12h11l2-8H6"/><circle cx="9" cy="20" r="1.500"/><circle cx="18" cy="20" r="1.500"/>',
    'fuel': '<path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M2 21h14M7 7h4v4H7zM14 12h2v5a2 2 0 0 0 4 0V9l-3-3"/>',
    'doc': '<path d="M6 2h8l5 5v15H6zM14 2v5h5M9 12h7M9 16h7"/>',
    'phone': '<rect x="6" y="2" width="12" height="20" rx="2.500"/><path d="M11 18h2"/>',
    'search': '<circle cx="10.500" cy="10.500" r="6.500"/><path d="m16 16 5 5"/>',
    'people': '<circle cx="9" cy="8" r="3.500"/><path d="M2 21c0-9 14-9 14 0M16 4.800a3.500 3.500 0 0 1 0 6.500M18 14.500c3 .8 4 3 4 6.500"/>',
}
