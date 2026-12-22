"""Infographic kit: every function returns static HTML for visual.css.

    from kit import Kit
    k = Kit()          # pages in the root;  Kit('../') for blog/ and te/

Colours are named: sun (solar), sky (grid / information), green (battery, savings),
coral (diesel, warnings), navy (load, business), violet (finance, extra series).
Chart text is drawn twice, for wide and narrow containers, so it stays readable
on a phone. See README.md for a page of examples.
"""
import html
import math
import re

HEX = {'sun': 'var(--ig-sun)', 'sky': 'var(--ig-sky)', 'green': 'var(--ig-green)', 'coral': 'var(--ig-coral)',
       'navy': 'var(--ig-navy)', 'violet': 'var(--ig-violet)', 'grey': 'var(--ig-grey)', 'red': 'var(--ig-red)'}
CYCLE = ['sun', 'sky', 'green', 'coral', 'violet', 'navy']


def esc(s):
    """Escape bare ampersands and angle brackets, but let the kit's inline tags through."""
    s = re.sub(r'&(?!#?\w+;)', '&amp;', str(s))
    return re.sub(r'<(?!/?(?:b|strong|em|br|a|sup|sub|span|small)\b)', '&lt;', s)


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', str(s))).replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')


def pc(v):
    return max(0, min(100, int(round(v))))


def n1(v):
    s = '%.1f' % v
    return s[:-2] if s.endswith('.0') else s


class Kit:
    def __init__(self, root=''):
        self.root = root

    # ── atoms ──────────────────────────────────────────────────────────────
    def icon(self, name, cls='ig-i'):
        return '<svg class="%s" aria-hidden="true"><use href="%simages/ig-icons.svg#%s"/></svg>' % (cls, self.root, name)

    def dot(self, name, c='sky', cls=''):
        """Icon in a tinted disc."""
        return '<span class="ig-dot c-%s %s">%s</span>' % (c, cls, self.icon(name))

    def fig(self, body, title=None, sub=None, note=None, cls=''):
        """The card every infographic sits in. note = small print / source."""
        cap = ''
        if title:
            cap = '<figcaption class="ig-cap"><b>%s</b>%s</figcaption>' % (esc(title), '<span>%s</span>' % esc(sub) if sub else '')
        return '<figure class="ig %s">%s%s%s</figure>' % (cls, cap, body, '<p class="ig-note">%s</p>' % esc(note) if note else '')

    def more(self, summary, body):
        """Full detail folded under a visual."""
        return '<details class="ig-more"><summary>%s</summary><div class="ig-more__body">%s</div></details>' % (esc(summary), body)

    def legend(self, items):
        return '<div class="ig-legend">%s</div>' % ''.join('<span class="c-%s"><i></i>%s</span>' % (c, esc(t)) for t, c in items)

    # ── pictures ───────────────────────────────────────────────────────────
    def scene(self, name, alt, pins=(), eager=False, cls=''):
        """An isometric scene from images/iso. pins: (x%, y%, title, text[, colour])."""
        w, h = self.size(name)
        p = ''.join('<span class="ig-pin x%d y%d c-%s"><b>%s</b>%s</span>' % (pc(q[0]), pc(q[1]), q[4] if len(q) > 4 else 'sky', esc(q[2]), esc(q[3])) for q in pins)
        return '<div class="ig-scene %s"><img src="%simages/iso/%s.svg" alt="%s" width="%d" height="%d" %s>%s</div>' % (
            cls, self.root, name, plain(alt), w, h, 'fetchpriority="high"' if eager else 'loading="lazy"', p)

    def callouts(self, name, alt, items, cls=''):
        """A scene with numbered dots, keyed to a list. items: (x%, y%, title, text)."""
        w, h = self.size(name)
        d = ''.join('<span class="ig-num x%d y%d">%d</span>' % (pc(q[0]), pc(q[1]), i + 1) for i, q in enumerate(items))
        li = ''.join('<li><b>%s</b><span>%s</span></li>' % (esc(q[2]), esc(q[3])) for q in items)
        return '<div class="ig-callouts %s"><div class="ig-scene"><img src="%simages/iso/%s.svg" alt="%s" width="%d" height="%d" loading="lazy">%s</div><ol>%s</ol></div>' % (cls, self.root, name, plain(alt), w, h, d, li)

    @staticmethod
    def size(name):
        import os
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'images', 'iso', name + '.svg')
        m = re.search(r'width="(\d+)" height="(\d+)"', open(p).read(600))
        return int(m[1]), int(m[2])

    # ── tiles, lists, steps ────────────────────────────────────────────────
    def stats(self, items, cls=''):
        """Big numbers. items: (icon, value, label[, colour])."""
        return '<div class="ig-stats n%d %s">%s</div>' % (len(items), cls, ''.join(
            '<div class="ig-stat c-%s">%s<b data-count>%s</b><span>%s</span></div>' % (q[3] if len(q) > 3 else CYCLE[i % 6], self.icon(q[0]), esc(q[1]), esc(q[2])) for i, q in enumerate(items)))

    def tiles(self, items, cols=None, cls=''):
        """Icon cards. items: (icon, title, text[, colour[, href]])."""
        out = []
        for i, q in enumerate(items):
            c = q[3] if len(q) > 3 and q[3] else CYCLE[i % 6]
            href = q[4] if len(q) > 4 else None
            out.append('<%s class="ig-tile c-%s"%s>%s<b>%s</b>%s</%s>' % ('a' if href else 'div', c, ' href="%s"' % href if href else '', self.dot(q[0], c), esc(q[1]), '<span>%s</span>' % esc(q[2]) if q[2] else '', 'a' if href else 'div'))
        return '<div class="ig-tiles k%d %s">%s</div>' % (cols or min(4, len(items)), cls, ''.join(out))

    def steps(self, items, cls=''):
        """A numbered road. items: (icon, title, text[, badge]) - badge is a time or cost."""
        return '<ol class="ig-steps n%d %s">%s</ol>' % (len(items), cls, ''.join(
            '<li class="c-%s">%s<em>%d</em><b>%s</b><span>%s</span>%s</li>' % (CYCLE[i % 6], self.dot(q[0], CYCLE[i % 6]), i + 1, esc(q[1]), esc(q[2]), '<small>%s</small>' % esc(q[3]) if len(q) > 3 and q[3] else '') for i, q in enumerate(items)))

    def checks(self, items, good=True, cols=1):
        """Tick or cross list."""
        return '<ul class="ig-checks %s k%d">%s</ul>' % ('is-good' if good else 'is-bad', cols, ''.join('<li>%s<span>%s</span></li>' % (self.icon('check' if good else 'x'), esc(t)) for t in items))

    def mini(self, items):
        """A small three-step picture for the top of a card. items: (icon, caption[, colour])."""
        return '<div class="ig-mini" aria-hidden="true">%s</div>' % '<b></b>'.join(
            '<span class="c-%s">%s%s</span>' % (q[2] if len(q) > 2 else CYCLE[i % 6], '<i>%s</i>' % self.icon(q[0]), esc(q[1])) for i, q in enumerate(items))

    def versus(self, a, b, vs='or'):
        """Two sides. Each: dict(icon, title, c, big, text, good=[...], bad=[...])."""
        def side(s):
            return '<div class="ig-side c-%s">%s<b>%s</b>%s%s%s%s</div>' % (
                s.get('c', 'sky'), self.dot(s['icon'], s.get('c', 'sky'), 'is-lg'), esc(s['title']),
                '<strong>%s</strong>' % esc(s['big']) if s.get('big') else '', '<span>%s</span>' % esc(s['text']) if s.get('text') else '',
                self.checks(s['good']) if s.get('good') else '', self.checks(s['bad'], False) if s.get('bad') else '')
        return '<div class="ig-versus">%s<i class="ig-vs">%s</i>%s</div>' % (side(a), esc(vs), side(b))

    def flow(self, items, cls=''):
        """Nodes joined by labelled arrows: ('icon','title','text','colour'), 'arrow label', (...), …"""
        out = []
        for q in items:
            if isinstance(q, str):
                out.append('<span class="ig-link"><small>%s</small></span>' % esc(q))
            else:
                c = q[3] if len(q) > 3 else 'sky'
                out.append('<div class="ig-node c-%s">%s<b>%s</b>%s</div>' % (c, self.dot(q[0], c, 'is-lg'), esc(q[1]), '<span>%s</span>' % esc(q[2]) if q[2] else ''))
        return '<div class="ig-flow %s">%s</div>' % (cls, ''.join(out))

    def formula(self, parts):
        """('icon','value','label','colour') terms between operator strings like '÷' and '='."""
        out = []
        for q in parts:
            if isinstance(q, str):
                out.append('<i>%s</i>' % esc(q))
            else:
                out.append('<div class="c-%s">%s<b>%s</b><span>%s</span></div>' % (q[3] if len(q) > 3 else 'sky', self.icon(q[0]), esc(q[1]), esc(q[2])))
        return '<div class="ig-formula">%s</div>' % ''.join(out)

    def tree(self, question, yes, no, icon='question'):
        """One decision. yes / no: (label, title, text[, colour])."""
        def arm(q, d):
            return '<div class="ig-arm c-%s"><em>%s</em><b>%s</b><span>%s</span></div>' % (q[3] if len(q) > 3 else d, esc(q[0]), esc(q[1]), esc(q[2]))
        return '<div class="ig-tree"><div class="ig-ask">%s<b>%s</b></div><div class="ig-arms">%s%s</div></div>' % (self.dot(icon, 'navy'), esc(question), arm(yes, 'green'), arm(no, 'sky'))

    def layers(self, items):
        """A stack, top first. items: (title, text[, colour])."""
        return '<ol class="ig-layers">%s</ol>' % ''.join('<li class="c-%s"><b>%s</b><span>%s</span></li>' % (q[2] if len(q) > 2 else CYCLE[i % 6], esc(q[0]), esc(q[1])) for i, q in enumerate(items))

    def matrix(self, head, rows, caption=''):
        """A comparison table. Cells: text, True / False (tick / cross), or ('icon','text')."""
        def cell(v):
            if v is True:
                return '<span class="ig-yes">%s<span class="ig-sr">Yes</span></span>' % self.icon('check')
            if v is False:
                return '<span class="ig-no">%s<span class="ig-sr">No</span></span>' % self.icon('x')
            if isinstance(v, tuple):
                return '<span class="ig-cell">%s%s</span>' % (self.icon(v[0]), esc(v[1]))
            return esc(v)
        th = ''.join('<th scope="col">%s</th>' % cell(h) if h else '<td></td>' for h in head)
        tr = ''.join('<tr><th scope="row">%s</th>%s</tr>' % (cell(r[0]), ''.join('<td data-label="%s">%s</td>' % (plain(head[i + 1][1] if isinstance(head[i + 1], tuple) else head[i + 1]), cell(v)) for i, v in enumerate(r[1:]))) for r in rows)
        return '<div class="ig-matrix"><table>%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % ('<caption class="ig-sr">%s</caption>' % esc(caption) if caption else '', th, tr)

    # ── bars in HTML ───────────────────────────────────────────────────────
    def bars(self, items, top=None):
        """Horizontal bars. items: (label, value, display[, colour])."""
        m = top or max(q[1] for q in items)
        return '<div class="ig-bars">%s</div>' % ''.join('<div class="c-%s"><span>%s</span><i class="w%d"></i><b>%s</b></div>' % (q[3] if len(q) > 3 else 'sky', esc(q[0]), max(1, pc(q[1] / m * 100)), esc(q[2])) for q in items)

    def ranges(self, items, top, ticks=(), low=0):
        """Range / timeline bars. items: (label, from, to, display[, colour]); ticks: (value, text)."""
        s = 100.0 / (top - low)
        rows = ''.join('<div class="c-%s"><span>%s</span><i class="ig-track"><i class="x%d w%d"></i></i><b>%s</b></div>' % (
            q[4] if len(q) > 4 else CYCLE[i % 6], esc(q[0]), pc((q[1] - low) * s), max(1, pc((q[2] - q[1]) * s)), esc(q[3])) for i, q in enumerate(items))
        ax = '<div class="ig-axis"><span></span><i class="ig-track">%s</i><b></b></div>' % ''.join('<small class="x%d%s">%s</small>' % (pc((v - low) * s), ' is-end' if v == top else '', esc(t)) for v, t in ticks) if ticks else ''
        return '<div class="ig-bars ig-ranges">%s%s</div>' % (rows, ax)

    def stack(self, items, unit='%'):
        """One whole split into parts. items: (label, value, colour[, display])."""
        t = float(sum(q[1] for q in items))
        seg = ''.join('<i class="c-%s w%d" title="%s">%s</i>' % (q[2], max(1, pc(q[1] / t * 100)), plain('%s: %s' % (q[0], q[3] if len(q) > 3 else n1(q[1]) + unit)), esc(q[3] if len(q) > 3 else n1(q[1]) + unit) if q[1] / t > .17 else '') for q in items)
        leg = self.legend([('%s <b>%s</b>' % (q[0], q[3] if len(q) > 3 else n1(q[1]) + unit), q[2]) for q in items])
        return '<div class="ig-stack">%s</div>%s' % (seg, leg)

    def picto(self, filled, total, icon, label, c='sun'):
        """n of m, as repeated icons."""
        return '<div class="ig-picto c-%s"><div>%s</div><p>%s</p></div>' % (c, ''.join(self.icon(icon, 'ig-i' + ('' if i < filled else ' is-off')) for i in range(total)), esc(label))

    # ── drawn charts ───────────────────────────────────────────────────────
    def donut(self, items, big, small):
        """items: (label, value, colour[, display]); big/small sit in the middle."""
        t, a, arcs = float(sum(q[1] for q in items)), 0, ''
        for q in items:
            p = q[1] / t * 100
            arcs += '<circle class="ig-arc" cx="60" cy="60" r="48" pathLength="100" stroke="%s" stroke-dasharray="%s 100" stroke-dashoffset="%s"><title>%s</title></circle>' % (HEX[q[2]], n1(max(.5, p - 1)), n1(-a), plain('%s: %s' % (q[0], q[3] if len(q) > 3 else n1(p) + '%')))
            a += p
        leg = self.legend([('%s <b>%s</b>' % (q[0], q[3] if len(q) > 3 else n1(q[1] / t * 100) + '%'), q[2]) for q in items])
        return '<div class="ig-donut"><div><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="48" class="ig-ring"/><g transform="rotate(-90 60 60)">%s</g></svg><p><b>%s</b><span>%s</span></p></div>%s</div>' % (arcs, esc(big), esc(small), leg)

    def gauge(self, value, top, big, label, c='green'):
        return '<div class="ig-gauge c-%s"><svg viewBox="0 0 120 66" aria-hidden="true"><path d="M12 60a48 48 0 0 1 96 0" class="ig-ring"/><path d="M12 60a48 48 0 0 1 96 0" class="ig-arc" pathLength="100" stroke-dasharray="%s 100"/></svg><b>%s</b><span>%s</span></div>' % (c, n1(value / float(top) * 100), esc(big), esc(label))

    def _twice(self, draw, alt):
        """draw(W, H, small) is called for a wide and a narrow plot."""
        a = draw(720, 300, False), draw(340, 270, True)
        return '<div class="ig-plot" role="img" aria-label="%s"><svg class="ig-wide" viewBox="0 0 720 300" aria-hidden="true">%s</svg><svg class="ig-narrow" viewBox="0 0 340 270" aria-hidden="true">%s</svg></div>' % (plain(alt), a[0], a[1])

    def columns(self, items, alt, top=None, unit=''):
        """Vertical bars. items: (label, value or [(value, colour, name)…], display[, colour])."""
        def total(q):
            return sum(v[0] for v in q[1]) if isinstance(q[1], list) else q[1]
        m = float(top or max(total(q) for q in items)) or 1

        def draw(W, H, small):
            L, R, T, B = 10, 10, 30, 46
            step = (W - L - R) / len(items)
            bw = min(64, step * .62)
            o = '<path class="ig-base" d="M%s %sH%s"/>' % (L, H - B, W - R)
            for i, q in enumerate(items):
                x = L + step * i + (step - bw) / 2
                y = H - B
                parts = q[1] if isinstance(q[1], list) else [(q[1], q[3] if len(q) > 3 else 'sky', '')]
                for j, v in enumerate(parts):
                    h = max(0, v[0] / m * (H - T - B))
                    y -= h
                    r = min(5, h) if j == len(parts) - 1 else 0
                    if h > 0:
                        o += '<path class="ig-col" fill="%s" d="M%s %sv%sq0 -%s %s -%sh%sq%s 0 %s %sv%sz"><title>%s</title></path>' % (HEX[v[1]], n1(x), n1(y + h - (2 if j else 0)), n1(-(h - r - (2 if j else 0))), n1(r), n1(r), n1(r), n1(bw - 2 * r), n1(r), n1(r), n1(r), n1(h - r - (2 if j else 0)), plain('%s %s' % (q[0], v[2] or q[2])))
                o += '<text class="ig-val" x="%s" y="%s" text-anchor="middle">%s</text>' % (n1(x + bw / 2), n1(y - 8), esc(q[2]))
                for li, part in enumerate(str(q[0]).split('|')):
                    o += '<text class="ig-lab" x="%s" y="%s" text-anchor="middle">%s</text>' % (n1(x + bw / 2), H - B + 18 + li * 15, esc(part))
            return o
        names = []
        for q in items:
            if isinstance(q[1], list):
                for v in q[1]:
                    if (v[2], v[1]) not in names and v[2]:
                        names.append((v[2], v[1]))
        return self._twice(draw, alt) + (self.legend(names) if len(names) > 1 else '')

    def lines(self, series, alt, xt, yt, x=None, y=None, marks=(), bands=(), xname='', yname=''):
        """Line chart. series: (name, [(x,y)…], colour[, 'area'|'dash']); xt / yt: ticks as (value, text);
        x / y: (min, max); marks: (x, y, label[, colour]); bands: (x0, x1, label, colour)."""
        xs = [p[0] for s in series for p in s[1]]
        ys = [p[1] for s in series for p in s[1]]
        x0, x1 = x or (min(xs), max(xs))
        y0, y1 = y or (min(0, min(ys)), max(ys) * 1.08)

        def draw(W, H, small):
            L, R, T, B = (42 if small else 52), (12 if small else 18), (26 if yname else 16), (44 if xname else 28)
            X = lambda v: L + (v - x0) / float(x1 - x0) * (W - L - R)
            Y = lambda v: H - B - (v - y0) / float(y1 - y0) * (H - T - B)
            o = ''
            for b in bands:
                o += '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity=".13"/>' % (n1(X(b[0])), T, n1(X(b[1]) - X(b[0])), H - T - B, HEX[b[3]])
                o += '<text class="ig-lab" x="%s" y="%s" text-anchor="middle">%s</text>' % (n1((X(b[0]) + X(b[1])) / 2), T + 14, esc(b[2]))
            for v, t in yt:
                o += '<path class="ig-gridline" d="M%s %sH%s"/><text class="ig-lab" x="%s" y="%s" text-anchor="end">%s</text>' % (L, n1(Y(v)), W - R, L - 7, n1(Y(v) + 4), esc(t))
            for i, (v, t) in enumerate(xt):
                o += '<text class="ig-lab" x="%s" y="%s" text-anchor="%s">%s</text>' % (n1(X(v)), H - B + 18, 'end' if X(v) > W - R - 12 else 'middle', esc(t))
            if xname:
                o += '<text class="ig-lab" x="%s" y="%s" text-anchor="middle">%s</text>' % (n1((L + W - R) / 2), H - 6, esc(xname))
            if yname:
                o += '<text class="ig-lab" x="4" y="13">%s</text>' % esc(yname)
            for s in series:
                kind = s[3] if len(s) > 3 else ''
                d = 'M' + 'L'.join('%s %s' % (n1(X(a)), n1(Y(b))) for a, b in s[1])
                if kind == 'area':
                    o += '<path d="%sL%s %sL%s %sz" fill="%s" opacity=".22"/>' % (d, n1(X(s[1][-1][0])), n1(Y(max(y0, 0))), n1(X(s[1][0][0])), n1(Y(max(y0, 0))), HEX[s[2]])
                o += '<path class="ig-line%s" pathLength="100" d="%s" stroke="%s"><title>%s</title></path>' % (' is-dash' if kind == 'dash' else '', d, HEX[s[2]], plain(s[0]))
            for mk in marks:
                px, py = X(mk[0]), Y(mk[1])
                a = 'end' if px > W * .66 else ('start' if px < W * .33 else 'middle')
                o += '<circle class="ig-mark" cx="%s" cy="%s" r="6" fill="%s"/><text class="ig-val" x="%s" y="%s" text-anchor="%s">%s</text>' % (n1(px), n1(py), HEX[mk[3] if len(mk) > 3 else 'navy'], n1(px + (0 if a == 'middle' else (10 if a == 'start' else -10))), n1(py - 12 if py > T + 24 else py + 24), a, esc(mk[2]))
            return o
        return self._twice(draw, alt) + (self.legend([(s[0], s[2]) for s in series]) if len(series) > 1 else '')

    def daycurve(self, load, peak=1.0, alt='', names=('Solar used on site', 'Your demand', 'Exported to the grid')):
        """A day of demand against a solar curve. load: 25 hourly values, 0-1; peak: solar noon height."""
        sun = [0 if not 6 <= h <= 18 else peak * math.sin(math.pi * (h - 6) / 12) ** 1.35 for h in [i / 2.0 for i in range(49)]]
        ld = [load[i // 2] if i % 2 == 0 else (load[i // 2] + load[i // 2 + 1]) / 2.0 for i in range(49)]
        m = max(max(sun), max(ld)) * 1.12

        def draw(W, H, small):
            L, R, T, B = 8, 8, 14, 34
            X = lambda i: L + i / 48.0 * (W - L - R)
            Y = lambda v: H - B - v / m * (H - T - B)
            pts = lambda a: ' '.join('%s,%s' % (n1(X(i)), n1(Y(v))) for i, v in enumerate(a))
            base = '%s,%s %s,%s' % (n1(X(48)), H - B, n1(X(0)), H - B)
            used = [min(a, b) for a, b in zip(sun, ld)]
            o = '<rect x="%s" y="%s" width="%s" height="%s" class="ig-night"/><rect x="%s" y="%s" width="%s" height="%s" class="ig-night"/>' % (L, T, n1(X(12) - L), H - T - B, n1(X(36)), T, n1(X(48) - X(36)), H - T - B)
            o += '<polygon points="%s %s" fill="var(--ig-sky)" opacity=".16"/>' % (pts(ld), base)
            o += '<polygon points="%s %s" fill="var(--ig-sun)" opacity=".3"/>' % (pts(sun), base)
            o += '<polygon points="%s %s" fill="var(--ig-sun)" opacity=".9"/>' % (pts(used), base)
            o += '<polyline class="ig-line" pathLength="100" points="%s" stroke="var(--ig-sun)"/><polyline class="ig-line" pathLength="100" points="%s" stroke="var(--ig-navy)"/>' % (pts(sun[12:37]) if False else ' '.join('%s,%s' % (n1(X(i)), n1(Y(sun[i]))) for i in range(12, 37)), pts(ld))
            o += '<path class="ig-base" d="M%s %sH%s"/>' % (L, H - B, W - R)
            for h, t in ((0, '12 am'), (6, '6 am'), (12, 'Noon'), (18, '6 pm'), (24, '12 am')):
                o += '<text class="ig-lab" x="%s" y="%s" text-anchor="%s">%s</text>' % (n1(X(h * 2)), H - 12, 'start' if h == 0 else 'end' if h == 24 else 'middle', t)
            return o
        leg = [(names[0], 'sun'), (names[1], 'navy'), ('Bought from the grid', 'sky')]
        if any(a > b + .02 for a, b in zip(sun, ld)):
            leg.insert(1, (names[2], 'sun is-light'))
        return self._twice(draw, alt or 'A day of demand against solar output') + self.legend(leg)

    # ── the district map ───────────────────────────────────────────────────
    TOWNS = {'Srikalahasti': (13.75, 79.70, 'office'), 'Tirupati': (13.63, 79.42, 'branch'), 'Nagari': (13.32, 79.585, 'branch'), 'Puttur': (13.44, 79.55, 'branch'),
             'Renigunta': (13.65, 79.515, ''), 'Yerpedu': (13.69, 79.60, ''), 'Satyavedu': (13.437, 79.956, ''), 'Sri City': (13.53, 80.00, ''), 'Tada': (13.587, 80.03, ''),
             'Sullurupeta': (13.70, 80.02, ''), 'Naidupeta': (13.905, 79.895, ''), 'Gudur': (14.15, 79.85, ''), 'Nellore': (14.44, 79.99, ''), 'Chittoor': (13.217, 79.10, ''),
             'Kadapa': (14.467, 78.82, '')}

    def map(self, focus=(), only=None, alt='Map of the towns Ray2Volt works in around Tirupati district'):
        """A schematic map placed by latitude and longitude. focus: towns to highlight."""
        T = {n: v for n, v in self.TOWNS.items() if (only is None or n in only)}
        la = [v[0] for v in T.values()]
        lo = [v[1] for v in T.values()]
        a0, a1, o0, o1 = min(la) - .1, max(la) + .1, min(lo) - (.2 if only else .12), max(max(lo) + .3, 80.36)
        W = 560.0
        s = W / ((o1 - o0) * .97)
        H = (a1 - a0) * s
        X = lambda v: (v - o0) * .97 * s
        Y = lambda v: (a1 - v) * s
        coast = [(12.9, 80.25), (13.1, 80.30), (13.3, 80.34), (13.45, 80.30), (13.6, 80.21), (13.75, 80.25), (13.9, 80.15), (14.1, 80.13), (14.3, 80.14), (14.5, 80.17), (14.7, 80.10)]
        c = 'L'.join('%s %s' % (n1(X(b)), n1(Y(a))) for a, b in coast)
        o = '<path class="ig-sea" d="M%sL%s -200L1400 -200L1400 1400L%s 1400z"/><path class="ig-coast" d="M%s"/>' % (c, n1(X(80.1)), n1(X(80.25)), c)
        so = T.get('Srikalahasti')
        for n, v in T.items():
            if v[2] == 'branch' and so:
                o += '<path class="ig-route" d="M%s %sL%s %s"/>' % (n1(X(so[1])), n1(Y(so[0])), n1(X(v[1])), n1(Y(v[0])))
        left = {'Tirupati', 'Puttur', 'Satyavedu', 'Nagari', 'Naidupeta', 'Gudur', 'Nellore', 'Yerpedu'} | ({'Sullurupeta'} if only else set())
        up = {'Yerpedu': -13, 'Renigunta': 20, 'Tada': 2, 'Sullurupeta': 0, 'Sri City': 14}
        for n, v in sorted(T.items(), key=lambda q: q[0] in focus):
            x, y = X(v[1]), Y(v[0])
            k = 'is-office' if v[2] == 'office' else 'is-branch' if v[2] else ''
            hot = n in focus
            if hot:
                o += '<circle class="ig-ping" cx="%s" cy="%s" r="20"/>' % (n1(x), n1(y))
            o += '<circle class="ig-town %s%s" cx="%s" cy="%s" r="%d"><title>%s</title></circle>' % (k, ' is-hot' if hot else '', n1(x), n1(y), 9 if v[2] or hot else 5, n)
            lf = n in left
            mid = n == 'Renigunta'
            o += '<text class="ig-place%s" x="%s" y="%s" text-anchor="%s">%s</text>' % (' is-hot' if v[2] or hot else '', n1(x + (0 if mid else (-18 if hot else -14) if lf else 24 if hot else 14)), n1(y + 5 + up.get(n, 0)), 'middle' if mid else 'end' if lf else 'start', n)
        sy = n1(H * .42)
        o += '<text class="ig-seaname" x="%s" y="%s" text-anchor="middle" transform="rotate(-90 %s %s)">Bay of Bengal</text>' % (n1(W - 12), sy, n1(W - 12), sy)
        leg = '<div class="ig-legend"><span class="c-red"><i></i>Registered office</span><span class="c-sun"><i></i>Branch</span><span class="c-sky"><i></i>%s</span></div>' % ('This page' if focus and not any(T[q][2] for q in focus if q in T) else 'Towns we work in')
        return '<div class="ig-map" role="img" aria-label="%s"><svg viewBox="-24 0 %d %d" aria-hidden="true">%s</svg></div>%s' % (plain(alt), W + 24, H, o, leg)


# ── editing pages ──────────────────────────────────────────────────────────
def put(path, anchor, block, where='after', count=1):
    """Insert block next to a string that occurs exactly once in the file."""
    s = open(path, encoding='utf-8').read()
    assert s.count(anchor) == count, '%s: anchor found %d times: %.80s' % (path, s.count(anchor), anchor)
    s = s.replace(anchor, anchor + '\n' + block if where == 'after' else block + '\n' + anchor)
    open(path, 'w', encoding='utf-8').write(s)


def swap(path, start, end, block, keep_end=True):
    """Replace everything from start up to end (kept by default). Both must be unambiguous."""
    s = open(path, encoding='utf-8').read()
    assert s.count(start) == 1, '%s: start found %d times: %.80s' % (path, s.count(start), start)
    a = s.index(start)
    b = s.index(end, a + len(start))
    s = s[:a] + block + '\n' + s[b if keep_end else b + len(end):]
    open(path, 'w', encoding='utf-8').write(s)
