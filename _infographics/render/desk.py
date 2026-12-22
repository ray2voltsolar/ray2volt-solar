"""Paperwork on a ledge above a rooftop array: bills, quotations, a survey. `./r3d.sh desk.py bill`"""
from contextlib import contextmanager

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from homes import far_houses, hills, treeline
from lib import *

AZ, INK, PALE = 24, (92, 98, 106), (176, 181, 187)
SLATE, OCHRE, GREEN = (70, 86, 104), (186, 146, 78), (62, 116, 84)
A4 = (.21, .297)


# ── printed things (Pillow) ───────────────────────────────────────────────────
class Sheet:
    """A page to draw on. Text is only ever soft grey word shapes, never legible."""

    def __init__(self, w=1240, h=1754, bg=(238, 237, 232), seed=1):
        self.im = Image.new('RGB', (w, h), bg)
        self.d, self.r, self.w, self.h = ImageDraw.Draw(self.im), random.Random(seed), w, h

    def line(self, x0, y, x1, h=15, col=INK, fill=1.0):
        end = x0 + (x1 - x0) * fill
        while x0 < end - h:
            w = min(end - x0, self.r.uniform(1.6, 6.5) * h)
            self.d.rounded_rectangle((x0, y, x0 + w, y + h), h / 3, fill=col)
            x = x0 + h * .55
            while x < x0 + w - 3:                 # letter gaps, so it reads as print and not as a bar
                self.d.line([(x, y - 1), (x, y + h + 1)], fill=tuple(int(c + (246 - c) * .5) for c in col), width=max(2, int(h * .16)))
                x += h * self.r.uniform(.5, .75)
            x0 += w + h * .6

    def para(self, x0, y, x1, n, gap=32, h=13, col=INK):
        for i in range(n):
            self.line(x0, y + i * gap, x1, h, col, self.r.uniform(.45, .8) if i == n - 1 else self.r.uniform(.93, 1))

    def rect(self, x0, y0, x1, y1, fill=None, out=None, w=3):
        self.d.rectangle((x0, y0, x1, y1), fill=fill, outline=out, width=w)

    def tick(self, x, y, s=26, col=GREEN):
        self.d.line([(x, y + s * .5), (x + s * .4, y + s), (x + s * 1.2, y - s * .25)], fill=col, width=max(9, s // 4), joint='curve')

    def save(self, name, blur=1.3):
        p = os.path.join(TMP, 'desk_%s.png' % name)
        self.im.filter(ImageFilter.GaussianBlur(blur)).save(p)
        return p


def tex_bill():
    s = Sheet(seed=4)
    s.rect(0, 0, 1240, 175, SLATE)
    s.d.ellipse((70, 42, 160, 132), outline=(214, 220, 226), width=8)
    s.line(200, 55, 700, 34, (226, 230, 234)), s.line(200, 110, 560, 16, (176, 187, 198))
    s.rect(850, 45, 1170, 130, (240, 240, 236)), s.line(880, 78, 1140, 20, SLATE)
    for i in range(5):                            # customer block, then the two boxes that matter
        s.line(70, 225 + i * 38, 250, 14, PALE), s.line(290, 225 + i * 38, 600, 15)
    for x, c in ((650, (226, 231, 236)), (920, (240, 231, 212))):
        s.rect(x, 215, x + 250, 400, c)
        s.line(x + 24, 240, x + 200, 14, INK), s.line(x + 24, 292, x + 215, 34, SLATE), s.line(x + 24, 355, x + 150, 13, PALE)
    s.rect(70, 450, 1170, 850, None, (196, 200, 204))      # twelve months of use
    s.line(100, 475, 420, 18, SLATE)
    for i in range(4):
        s.d.line([(110, 560 + i * 70), (1130, 560 + i * 70)], fill=(222, 224, 226), width=2)
    for i, v in enumerate((.42, .46, .62, .85, .97, .9, .66, .6, .56, .5, .43, .4)):
        s.rect(130 + i * 84, 790 - 255 * v, 184 + i * 84, 790, OCHRE if i == 4 else (104, 128, 152))
        s.line(134 + i * 84, 808, 182 + i * 84, 11, PALE)
    s.rect(70, 890, 1170, 940, (214, 220, 226))
    for x, y in ((90, 380), (640, 760), (820, 940), (1020, 1150)):
        s.line(x, 907, y - 30, 16, SLATE)
    for i in range(8):
        y = 965 + i * 48
        s.line(90, y, s.r.uniform(300, 560), 14), s.line(690, y, 760, 14), s.line(860, y, 930, 14), s.line(1050, y, 1150, 14)
        s.d.line([(70, y + 31), (1170, y + 31)], fill=(226, 228, 229), width=2)
    s.rect(70, 1365, 1170, 1450, (226, 231, 236)), s.line(90, 1395, 420, 22, SLATE), s.line(960, 1390, 1150, 32, SLATE)
    for x in range(40, 1200, 26):
        s.d.line([(x, 1495), (x + 13, 1495)], fill=PALE, width=3)
    x = 760
    while x < 1165:                               # a bar code and the tear-off slip
        w = s.r.choice((3, 3, 5, 8))
        s.rect(x, 1540, x + w, 1640, (52, 56, 60))
        x += w + s.r.choice((4, 5, 8))
    s.para(70, 1545, 640, 5)
    return s.save('bill')


def tex_quote(i):
    """One of two quotations: same lines, different finish, ticks where a line was checked."""
    s = Sheet(seed=20 + i)
    ink = (60, 66, 74)
    c = (SLATE, (112, 104, 92))[i]
    if i:
        s.rect(70, 60, 200, 150, c), s.line(240, 80, 760, 34, c), s.line(240, 130, 600, 14, PALE)
    else:
        s.rect(0, 0, 1240, 34, c), s.line(70, 75, 640, 38, c), s.line(70, 135, 480, 14, PALE)
    s.para(860, 78, 1170, 3, 32, 13, PALE), s.para(70, 215, 1100, 3)
    s.rect(70, 350, 1170, 412, c)
    for x, y in ((95, 420), (700, 800), (870, 1000)):
        s.line(x, 372, y, 18, (232, 234, 236))
    for k in range(10):
        y = 440 + k * 82
        if k % 2:
            s.rect(70, y - 14, 1170, y + 60, (237, 238, 236))
        s.line(95, y, s.r.uniform(360, 560), 24, ink), s.line(95, y + 32, s.r.uniform(380, 620), 11, PALE)
        s.line(700, y + 8, 790, 22, ink), s.line(870, y + 8, 1000, 22, ink)
        if k not in ((7,), (2, 5, 8))[i]:
            s.tick(1070, y + 2, 50)
        else:
            s.d.ellipse((1066, y - 12, 1136, y + 58), outline=OCHRE, width=11)
    s.rect(650, 1285, 1170, 1405, (226, 231, 236)), s.line(680, 1312, 840, 18, INK), s.line(880, 1335, 1145, 40, c)
    s.para(70, 1290, 560, 4), s.para(70, 1490, 1160, 3, 32, 11, PALE)
    s.d.line([(800, 1680), (1160, 1680)], fill=PALE, width=3)
    return s.save('quote%d' % i)


def tex_text(name='text', seed=9, sign=False, seal=False):
    """A plain typed page; sign adds two signature lines, seal an official border and a blank embossed seal."""
    s = Sheet(seed=seed)
    y = 110
    if seal:
        s.rect(45, 45, 1195, 1709, None, (150, 138, 112), 7), s.rect(64, 64, 1176, 1690, None, (190, 180, 156), 3)
        s.d.ellipse((560, 105, 680, 225), outline=(120, 112, 96), width=8), s.d.ellipse((590, 135, 650, 195), outline=(150, 142, 124), width=6)
        y = 270
    s.line(330, y, 930, 38, SLATE), s.line(430, y + 62, 830, 16, PALE)
    y += 150
    for n in (4, 6, 5, 4 if sign or seal else 9):
        s.line(110, y, 470, 19, SLATE), s.para(110, y + 45, 1130, n)
        y += n * 32 + 85
    if sign:
        for x in (110, 720):
            s.d.line([(x, 1520), (x + 400, 1520)], fill=INK, width=4), s.line(x, 1545, x + 260, 14, PALE)
            p = [(x + 50 + k * 13, 1478 + 34 * math.sin(k * 1.15 + x) * (1 - k / 26)) for k in range(21)]
            s.d.line(p, fill=(44, 62, 108), width=6, joint='curve')
    if seal:
        for r, w in ((135, 9), (112, 4), (52, 6)):
            s.d.ellipse((930 - r, 1500 - r, 930 + r, 1500 + r), outline=(140, 78, 74), width=w)
        for k in range(26):
            a = k * 2 * math.pi / 26
            s.d.line([(930 + 74 * math.cos(a), 1500 + 74 * math.sin(a)), (930 + 97 * math.cos(a), 1500 + 97 * math.sin(a))], fill=(150, 92, 88), width=9)
        s.d.line([(130, 1560), (520, 1560)], fill=INK, width=4), s.line(130, 1585, 400, 14, PALE)
    return s.save(name)


def tex_plan():
    """A roof plan: walls, stair, tank, two blocks of modules, dimension lines and a north point."""
    s = Sheet(1754, 1240, (244, 245, 243), 6)
    d, c, f = s.d, (62, 78, 98), (120, 134, 150)
    for i in range(0, 1754, 50):
        d.line([(i, 0), (i, 1240)], fill=(230, 233, 235), width=1), d.line([(0, i), (1754, i)], fill=(230, 233, 235), width=1)
    s.rect(30, 30, 1724, 1210, None, c, 4)
    s.rect(170, 170, 1300, 1050, None, c, 14), s.rect(196, 196, 1274, 1024, None, c, 4)
    for x0, y0, n, m, fill in ((250, 480, 6, 3, (170, 186, 204)), (740, 480, 6, 3, None)):
        for i in range(n):
            for j in range(m):
                s.rect(x0 + i * 74, y0 + j * 160, x0 + i * 74 + 68, y0 + j * 160 + 152, fill, c, 4)
    s.rect(900, 196, 1274, 400, (222, 226, 229), c, 7)
    for i in range(9):
        d.line([(930 + i * 24, 220), (930 + i * 24, 376)], fill=f, width=3)
    d.ellipse((1165, 235, 1255, 325), outline=c, width=6)
    d.line([(170, 1115), (1300, 1115)], fill=f, width=3), d.line([(105, 170), (105, 1050)], fill=f, width=3)
    for x in (170, 735, 1300):
        d.line([(x - 12, 1127), (x + 12, 1103)], fill=c, width=5)
    for y in (170, 610, 1050):
        d.line([(93, y + 12), (117, y - 12)], fill=c, width=5)
    s.line(390, 1135, 500, 17), s.line(960, 1135, 1070, 17)
    d.ellipse((1450, 90, 1610, 250), outline=c, width=5), d.polygon([(1530, 70), (1562, 190), (1530, 165), (1498, 190)], fill=c)
    s.line(1370, 330, 1650, 24, c), s.para(1370, 390, 1680, 9, 38, 14)
    s.rect(1360, 900, 1690, 1180, None, c, 4)
    for y in (970, 1040, 1110):
        d.line([(1360, y), (1690, y)], fill=c, width=3), s.line(1380, y - 45, 1600, 16)
    return s.save('plan')


def tex_meter():
    """The face of a digital meter: a display with only ghost segments and the unit."""
    s = Sheet(720, 1020, (226, 228, 227), 8)
    s.rect(60, 90, 660, 380, (40, 44, 48)), s.rect(85, 115, 635, 355, (150, 163, 146))
    for i in range(6):                            # unlit segments: a display, but no reading
        x, y, w, h, c = 112 + i * 68, 165, 44, 66, (92, 104, 90)
        for a, b, p, q in ((x, y, x + w, y), (x, y + h, x + w, y + h), (x, y + 2 * h, x + w, y + 2 * h), (x, y, x, y + 2 * h), (x + w, y, x + w, y + 2 * h)):
            s.d.line([(a, b), (p, q)], fill=c, width=11)
    s.d.text((525, 245), 'kWh', fill=(66, 76, 64), font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 44))
    s.line(70, 430, 420, 26, INK), s.para(70, 490, 640, 4, 42, 15)
    s.d.ellipse((560, 420, 596, 456), fill=(150, 52, 46)), s.d.ellipse((610, 420, 646, 456), fill=(96, 104, 98))
    x = 110
    while x < 600:
        w = s.r.choice((4, 6, 10))
        s.rect(x, 690, x + w, 770, (60, 64, 68))
        x += w + s.r.choice((5, 7, 10))
    return s.save('meter', .8)


def tex_phone(kind='warn'):
    s = Sheet(720, 1520, (236, 238, 239), 3)
    s.rect(0, 0, 720, 210, (58, 68, 80)), s.d.ellipse((50, 95, 130, 175), fill=(120, 132, 144)), s.line(160, 115, 520, 30, (214, 219, 224))
    if kind == 'warn':
        s.d.rounded_rectangle((50, 270, 670, 940), 40, fill=(250, 250, 248))
        s.d.polygon([(360, 330), (530, 630), (190, 630)], fill=(196, 140, 58))
        s.d.rounded_rectangle((344, 420, 376, 545), 14, fill=(250, 248, 242)), s.d.ellipse((342, 565, 378, 601), fill=(250, 248, 242))
        s.line(170, 690, 550, 34, SLATE), s.para(110, 760, 610, 4, 42, 18)
        s.d.rounded_rectangle((50, 990, 520, 1190), 36, fill=(219, 224, 228)), s.para(90, 1030, 480, 3, 46, 18)
        s.d.rounded_rectangle((50, 1330, 670, 1430), 50, fill=(126, 62, 56)), s.line(230, 1366, 490, 28, (240, 230, 226))
    else:
        for i, v in enumerate((.4, .55, .72, .95, .86, .6, .5)):
            s.rect(70 + i * 86, 800 - 440 * v, 128 + i * 86, 800, (88, 116, 146))
        s.line(70, 270, 420, 28, SLATE), s.para(70, 880, 650, 5, 60, 22)
    return s.save('phone_' + kind, .8)


def tex_dial():
    s = Sheet(512, 512, (236, 235, 228), 1)
    for k in range(72):
        a, r = k * math.pi / 36, 200 if k % 9 else 175
        s.d.line([(256 + r * math.cos(a), 256 + r * math.sin(a)), (256 + 236 * math.cos(a), 256 + 236 * math.sin(a))], fill=(50, 54, 58), width=4 if k % 9 else 9)
    s.d.polygon([(256, 80), (276, 256), (236, 256)], fill=(150, 52, 46)), s.d.polygon([(256, 432), (276, 256), (236, 256)], fill=(70, 76, 82))
    s.d.ellipse((240, 240, 272, 272), fill=(190, 170, 120))
    return s.save('dial', .6)


# ── materials for close-ups ───────────────────────────────────────────────────
def printed(path, rough=.75, coat=0.0, glowing=0.0):
    def go():
        k = Nodes('print')
        t = k.n('ShaderNodeTexImage')
        t.image = D.images.load(path)
        k.link(k.coord('UV'), t.inputs[0]), k.link(t.outputs[0], k.p.inputs['Base Color'])
        k.set(Roughness=rough)
        k.p.inputs['Coat Weight'].default_value, k.p.inputs['Coat Roughness'].default_value = coat, .03
        if glowing:
            k.link(t.outputs[0], k.p.inputs['Emission Color'])
            k.p.inputs['Emission Strength'].default_value = glowing
        return k.m
    return mat('print%s%s' % (path, coat), go)


def stone(color='#BDB7AB', dark='#8F897D'):
    """Weathered cement coping, with grain fine enough for a close-up."""
    def go():
        k = Nodes('stone')
        m = k.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        m.inputs[0].default_value = .8
        k.link(k.ramp(k.noise(5, 10, .72), [(.32, dark), (.6, color)]), m.inputs[6])
        k.link(k.ramp(k.noise(170, 5, .7), [(.33, .55), (.5, 1.0)]), m.inputs[7])
        k.link(m.outputs[2], k.p.inputs['Base Color'])
        k.set(Roughness=.92)
        k.bump(k.noise(120, 8, .7), .35, .003)
        return k.m
    return mat('stone' + color, go)


def wood(a='#5E4C3E', b='#8B7664'):
    """Oiled teak boards; the grain runs along the object's x."""
    def go():
        k = Nodes('wood')
        o = k.coord('Object')
        m = k.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        m.inputs[0].default_value = .7
        k.link(k.ramp(k.noise(7, 9, .62, o, (.35, 5, 5)), [(.3, a), (.68, b)]), m.inputs[6])
        k.link(k.ramp(k.noise(40, 6, .7, o, (.12, 6, 6)), [(.36, .55), (.56, 1.0)]), m.inputs[7])
        k.link(m.outputs[2], k.p.inputs['Base Color'])
        k.set(Roughness=.48)
        k.bump(k.noise(40, 6, .7, o, (.12, 6, 6)), .12, .002)
        return k.m
    return mat('wood' + a, go)


def lens_glass():
    """Clear glass that lets the sun through, so its shadow is not black."""
    def go():
        k = Nodes('lens')
        g, t, mx = k.n('ShaderNodeBsdfGlass'), k.n('ShaderNodeBsdfTransparent'), k.n('ShaderNodeMixShader')
        g.inputs['IOR'].default_value, g.inputs['Roughness'].default_value = 1.3, 0
        k.link(k.n('ShaderNodeLightPath').outputs['Is Shadow Ray'], mx.inputs[0])
        k.link(g.outputs[0], mx.inputs[1]), k.link(t.outputs[0], mx.inputs[2]), k.link(mx.outputs[0], k.out.inputs['Surface'])
        return k.m
    return mat('lens', go)


STEEL = lambda: plain('#CBC7C0', .36, .75)
PLASTIC = lambda: plain('#25282B', .42)


# ── props, each built at the origin: x right, y away, z up ────────────────────
@contextmanager
def at(x, y, z, turn=0, tip=0, roll=0):
    """Move everything built inside to a place on the table."""
    old = set(D.objects)
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tip), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Y')
    yield M
    for o in set(D.objects) - old:
        if not o.parent:
            o.matrix_basis = M @ o.matrix_basis


def slab(w, d, h, r, m, z=0, bev=.0008):
    """A rounded-corner slab centred on the origin."""
    p = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        p += [(cx + r * math.cos(math.radians(a0 + i * 11.25)), cy + r * math.sin(math.radians(a0 + i * 11.25))) for i in range(9)]
    return bevel(prism(p, z, z + h, m), bev, 3)


def decal(w, d, z, m):
    return quad([(-w / 2, -d / 2, z), (w / 2, -d / 2, z), (w / 2, d / 2, z), (-w / 2, d / 2, z)], m)


def paper(tex, size=A4, lift=.012, wave=.0012, z=.0008, seed=0, corner=(1, 1)):
    """A sheet that is not quite flat. Returns f(u, v): a point on it, from its lower left corner."""
    w, d = size
    N = 28

    def f(u, v):
        s = max(0, (u if corner[0] else 1 - u) + (v if corner[1] else 1 - v) - 1.25) / .75
        return ((u - .5) * w, (v - .5) * d, z + lift * s * s + wave * (1 + math.sin(u * 5 + seed) * math.cos(v * 4 + seed * 2)))
    V = [f(i / N, j / N) for j in range(N + 1) for i in range(N + 1)]
    F, U = [], []
    for j in range(N):
        for i in range(N):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            F.append(tuple(b * (N + 1) + a for a, b in q))
            U += [(a / N, b / N) for a, b in q]
    obj(mesh('paper', V, F, printed(tex), U, True))
    return f


def clipboard(w, d, m=None, clip=.12):
    slab(w, d, .004, .012, m or plain('#4B3A2C', .6))
    s = STEEL()
    box(-clip / 2, d / 2 - .034, .004, clip, .03, .007, s, .003)
    tube([(-clip * .32, d / 2 - .012, .011), (-clip * .3, d / 2 + .012, .02), (clip * .3, d / 2 + .012, .02), (clip * .32, d / 2 - .012, .011)], .0022, s, 8)
    lathe([(.0065, -clip * .36), (.0065, clip * .36)], s, 20, (0, d / 2 - .016, .0125), (0, math.pi / 2, 0))


def pen(m=None, L=.142):
    """A ball pen lying along x."""
    m = m or plain('#2B3440', .25, .1, coat=.8)
    r = (0, math.pi / 2, 0)
    z = .0052
    lathe([(.0006, 0), (.0011, .004), (.0034, .016), (.0036, .017)], STEEL(), 20, (-L / 2, 0, z), r)
    lathe([(.0043, .017), (.005, .03), (.005, L * .62)], m, 24, (-L / 2, 0, z), r)
    lathe([(.0052, L * .62), (.0052, L * .635)], STEEL(), 24, (-L / 2, 0, z), r)
    lathe([(.005, L * .635), (.0047, L - .01), (.003, L - .008), (.003, L)], m, 24, (-L / 2, 0, z), r)
    box(L * .17, -.0014, z + .0052, L * .28, .0028, .0011, STEEL(), .0004)


def phone(kind='warn', w=.074, d=.157):
    slab(w, d, .0082, .011, plain('#202326', .3, .6), 0, .0022)
    decal(w - .007, d - .007, .0086, printed(tex_phone(kind), .12, 1.0, .55))


def meter_box(w=.125, h=.178, t=.05):
    """A single-phase digital meter, standing up with its face towards -y."""
    c = plain('#D9DBD9', .42)
    box(-w / 2, 0, .05, w, t, h - .05, c, .007)
    box(-w / 2 + .003, -.006, 0, w - .006, t + .004, .054, plain('#9FA4A6', .5), .006)
    for x in (-.04, .04):
        lathe([(.0052, 0), (.0052, .002)], STEEL(), 18, (x, -.006, .027), (math.pi / 2, 0, 0))
    q = w / 2 - .008
    quad([(-q, -.0008, .06), (q, -.0008, .06), (q, -.0008, h - .008), (-q, -.0008, h - .008)], printed(tex_meter(), .25, .7))


def tape_measure():
    """A pocket tape lying on its side, its blade pulled out along -x."""
    slab(.078, .072, .034, .02, plain('#34383C', .5), 0, .005)
    lathe([(.024, 0), (.024, .0012)], plain('#B9A77E', .5), 36, (0, 0, .0341))
    lathe([(.01, 0), (.01, .0022)], STEEL(), 28, (0, 0, .0341))
    y = plain('#C9AC4E', .4)
    box(-.225, -.03, .003, .19, .0012, .023, y, 0)
    for i in range(18):
        box(-.222 + i * .01, -.0304, .006, .0008, .0003, .009 if i % 5 else .015, BLACK(), 0)
    box(-.2265, -.0335, .004, .0014, .007, .023, STEEL(), 0)


def laser_meter():
    slab(.05, .125, .026, .009, plain('#3A3F44', .55), 0, .004)
    slab(.042, .052, .0012, .003, plain('#121518', .12, coat=1), .026, .0004).location.y = .03
    for i in range(3):
        for j in range(3):
            b = slab(.0095, .0075, .002, .003, plain('#8C3A34' if (i, j) == (1, 2) else '#8E9499', .5), .026, .0006)
            b.location.x, b.location.y = -.0135 + i * .0135, -.046 + j * .0125
    for i in range(3):
        box(-.015, .018 + i * .011, .0274, .03 - i * .007, .0035, .0002, plain('#B9C4BE', .5), 0)


def compass(r=.031):
    lathe([(r, 0), (r * 1.04, .002), (r * 1.04, .009), (r, .012), (r * .9, .012), (r * .88, .0095)], plain('#A08A5C', .3, .9), 48)
    n = 48
    v = [(r * .89 * math.cos(2 * math.pi * i / n), r * .89 * math.sin(2 * math.pi * i / n), .0098) for i in range(n)]
    obj(mesh('dial', v, [tuple(range(n))], printed(tex_dial(), .3, 1.0), [(.5 + x / (2 * r * .9), .5 + y / (2 * r * .9)) for x, y, _ in v]))


def magnifier(r=.044):
    """Lies with its handle towards -y."""
    s = STEEL()
    n = 64
    tube([(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), .012) for i in range(n)], .0042, s, 12, cyclic=True)
    e = [(r * i / 10, .002 * (1 - (i / 10) ** 2) + .0002) for i in range(11)]
    lathe([(max(a, .0002), .012 - b) for a, b in e] + [(max(a, .0002), .012 + b) for a, b in reversed(e)], lens_glass(), 64)
    q = (math.pi / 2, 0, 0)
    lathe([(.0042, 0), (.0042, .018)], s, 20, (0, -r - .001, .012), q)
    lathe([(.0062, 0), (.0085, .006), (.0078, .03), (.0092, .07), (.0085, .092), (.004, .098)], plain('#2A2522', .3, coat=.8), 28, (0, -r - .018, .012), q)


def padlock(w=.05, h=.042, t=.019):
    """Standing up, face towards -y."""
    b = plain('#9A8A66', .36, .8)
    box(-w / 2, -t / 2, 0, w, t, h, b, .004)
    for z in (.007, h - .007):
        box(-w / 2 - .0002, -t / 2 - .0002, z, w + .0004, t + .0004, .0009, plain('#6E5C36', .45, .8), 0)
    r = w * .31
    tube([(-r, 0, h - .002), (-r, 0, h + .02)] + [(-r * math.cos(math.pi * i / 16), 0, h + .02 + r * math.sin(math.pi * i / 16)) for i in range(1, 16)] + [(r, 0, h + .02), (r, 0, h - .002)], .0042, STEEL(), 16)
    lathe([(.0062, 0), (.0062, .0008)], STEEL(), 28, (0, -t / 2, h * .45), (math.pi / 2, 0, 0))
    box(-.0008, -t / 2 - .0012, h * .45 - .004, .0016, .0004, .008, BLACK(), 0)


def cup(r=.041, coffee=True):
    w = plain('#ECEBE6', .22, coat=.8)
    lathe([(.03, 0), (.045, .002), (.074, .011), (.076, .013), (.073, .0135), (.044, .005), (.0005, .0045)], w, 64)
    lathe([(.022, .006), (.025, .007), (r * .86, .03), (r, .066), (r - .003, .066), (r * .83, .03), (.0005, .012)], w, 64)
    if coffee:
        lathe([(.0005, .0562), (r * .945, .056)], plain('#3A2416', .08, coat=1), 48)
    tube([(r * .93, 0, .056), (r + .02, 0, .056), (r + .025, 0, .04), (r + .012, 0, .025), (r * .8, 0, .022)], .0042, w, 12, bez=True)


def helmet(m=None, a=.142, b=.112, h=.122):
    """A white site helmet: a ribbed dome, a gutter and a peak towards -y."""
    m = m or plain('#DEDEDA', .3, coat=.5)
    N, K = 144, 44
    V, F = [], []
    for j in range(K + 1):
        p = math.pi / 2 * (1 - j / K)
        for i in range(N):
            t = 2 * math.pi * i / N
            c = max(.0004, math.cos(p)) ** .62
            x, y = b * c * math.cos(t), -a * c * math.sin(t)
            rib = sum(math.exp(-((x - q) / .0075) ** 4) for q in (-.03, 0, .03)) * min(1, max(0, (math.sin(p) - .72) * 7))
            V.append((x, y, .012 + h * math.sin(p) + .0045 * rib))
    for k in range(1, 9):                         # the brim, deep at the front
        q = k / 8
        for i in range(N):
            t = 2 * math.pi * i / N
            out = .011 + .043 * max(0, math.sin(t)) ** 1.6
            V.append(((b + out * q) * math.cos(t), -(a + out * q) * math.sin(t), .012 - q * (.006 + .008 * max(0, math.sin(t)))))
    for j in range(K + 8):
        for i in range(N):
            k = (i + 1) % N
            F.append((j * N + i, (j + 1) * N + i, (j + 1) * N + k, j * N + k))
    o = obj(mesh('helmet', V, F, m, smooth=True))
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness, s.offset = .0026, 1
    for sx in (-1, 1):                            # accessory slots
        box(sx * (b + .0015) - .003, -.004, .026, .006, .024, .012, plain('#C9CAC7', .4), .002)
    return o


def folder(m, w=.235, d=.32, sheets=3):
    """A closed card folder with page edges showing."""
    slab(w, d, .0012, .006, m)
    for i in range(sheets):
        with at(.004 - i * .002, -.002 * i, .0014 + i * .0012, i * .7 - .6):
            decal(.21, .297, .0004, plain('#F2F1EB', .8))
    slab(w, d, .0012, .006, m, .0058)


# ── the terrace behind ────────────────────────────────────────────────────────
FLOOR = .3 + 3.3 * 2 + .165                       # the lower roof
TOP = FLOOR + 2.55                                # the table or ledge we look over


def spot(u, v, az=AZ):
    """A place on the table as the camera sees it: u to its right, v away from it."""
    a = math.radians(az)
    return u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)


def put(u, v, turn=0, z=0.0, tip=0, roll=0):
    return at(*spot(u, v), TOP + z, AZ + turn, tip, roll)


def eye(h=.46, pitch=25, lens=33, focus=.75, fstop=14, u=0):
    """The camera stands at u, v = 0 and h above the table."""
    p, r = math.radians(pitch), bpy.context.scene.render
    r.resolution_x, r.resolution_y = 1600, 1200   # labels are projected before the render sets its size
    x, y = spot(u, focus * math.cos(p))
    camera((x, y, TOP + h - focus * math.sin(p)), focus, AZ, pitch, lens, fstop=fstop)


def table(m, far=.86, near=-.4, w=3.2, t=.045, turn=3, boards=0):
    """A table top (or a coping) across the bottom of the picture."""
    if boards:
        b = (far - near) / boards
        for i in range(boards):
            with put(0, near + (i + .5) * b, turn, -t):
                box(-w / 2, -b / 2 + .0018, 0, w, b - .0036, t, m, .003)
    else:
        with put(0, (near + far) / 2, turn, -t):
            box(-w / 2, -(far - near) / 2, 0, w, far - near, t, m, .006)


def town(z=0):
    """Quiet surroundings below the roof."""
    ground()
    far_houses([(-34, 30, 11, 9, 2), (-19, 34, 10, 8, 1), (-4, 40, 11, 9, 2), (12, 36, 10, 9, 1), (-52, 38, 12, 9, 2), (26, 44, 11, 9, 2), (-30, 60, 12, 9, 2), (-8, 66, 11, 9, 2)])
    treeline(24, 34, -60, 30, 16), treeline(44, 140, -120, 70, 90)
    hills()


def solar_roof(cols=9, rows=3, x=-7.2, y=2.0, tilt=14, front=.55, stair=None):
    """The array that every one of these pictures is really about. stair: where a headroom and tank stand."""
    block(-15, .9, 24, 14.5, 2)
    c = raised_array(x, y, FLOOR, cols, rows, tilt, front, 2.6)
    anchor('panels', *c)
    if stair:
        headroom(*stair, FLOOR)
    return c


def headroom(x, y, z):
    """The stair room on a terrace, door to the front, water tank on top. Returns its front wall."""
    m, w, d, h = plaster('#E9E5DC', .3), 3.6, 3, 2.5
    f = Face((x, y, z), (1, 0), w, h)
    wall(f, [(.5, .1, .95, 2.05)], m), f.box(.5, .1, .95, 2.05, -.1, .05, plain('#5D4A3B', .6))
    wall(Face((x, y + d, z), (0, -1), d, h), [], m), wall(Face((x + w, y, z), (0, 1), d, h), [], m)
    box(x - .2, y - .3, z + h, w + .4, d + .5, .15, concrete('#D3CFC6', '#B3AEA3'))
    water_tank(x + 1.1, y + 1.4, z + h + .15)
    return f


def sun(**k):
    world(elev=36, azim=236, **k)


# ── scenes ────────────────────────────────────────────────────────────────────
def on(M, f, name, u, v):
    """Anchor a point on a sheet."""
    anchor(name, *(M @ Vector(f(u, v))))


def sc_bill():
    town()
    solar_roof()
    table(stone(), .8)
    with put(-.2, .62, 13):
        paper(tex_text('back', 12), (.225, .318), z=.0004, lift=.004, seed=2)
    with put(-.04, .612, 5) as M:
        f = paper(tex_bill(), (.255, .361), .016, z=.004, seed=1)
    for n, u, v in (('document', .1, .95), ('deadline', .88, .95), ('tariff', .55, .83), ('load', .92, .83), ('units', .42, .64), ('charges', .5, .36)):
        on(M, f, n, u, v)
    anchor('papers', *spot(-.28, .58), TOP)
    with put(.23, .66, -12):
        meter_box()
    anchor('meter', *spot(.23, .65), TOP + .13)
    with put(.215, .515, -16):
        phone('chart')
    with put(-.235, .5, 58, .003):
        pen()
    sun()
    eye()


def sc_quote():
    town()
    block(-15, .9, 24, 17, 2)
    rack_rows(-10.5, 1.9, FLOOR, 11, 3, 5.0, 15, 2, .5)
    anchor('panels', *spot(-.6, 5.2), FLOOR + 1.1)
    table(wood(), .84, boards=9)
    with put(0, .6, 3) as M:
        clipboard(.475, .335, clip=.2)
        with at(-.113, -.012, .0042, .6) as A:
            f = paper(tex_quote(0), lift=.006, seed=1, corner=(0, 0))
        with at(.113, -.012, .0042, -.8) as B:
            g = paper(tex_quote(1), lift=.012, seed=3, corner=(1, 0))
    on(M @ A, f, 'price', .74, .235), on(M @ A, f, 'line', .3, .6)
    on(M @ B, g, 'scope', .3, .6), on(M @ B, g, 'report', .86, .42)
    with put(.03, .56, 62, 0.0075):
        pen()
    sun()
    eye(.43, 25.5, 33, .72)


def sc_fraud():
    town()
    solar_roof(9, 3, -5.6, 2.2)
    table(stone('#A8A49C', '#7F7B74'), .82)
    with put(-.115, .57, 8) as M:
        f = paper(tex_text('notice', 31, seal=True), (.23, .325), .012, seed=2)
    on(M, f, 'ask', .4, .6)
    with put(.095, .55, -10) as M:
        phone('warn', .082, .172)
    anchor('pause', *(M @ Vector((0, .03, .01))))
    with put(-.07, .54, 34, .0045):
        magnifier()
    with put(.215, .6, -16):
        padlock(.062, .052, .024)
    anchor('padlock', *spot(.215, .6), TOP + .06)
    sun()
    eye(.415, 25, 33, .7)


def sc_partner():
    town()
    solar_roof(7, 3, -9.6, 2.0, stair=(-1.75, 11.2))
    table(wood('#75604B', '#A48B71'), .98, boards=10)
    with put(-.25, .79, 28):
        helmet()
    with put(.25, .82, -30):
        helmet()
    with put(-.15, .6, 9):
        folder(plain('#5F6E7D', .6))
    with put(.15, .61, -7):
        folder(plain('#A79A84', .6))
    with put(0, .6, 2, .0085) as M:
        f = paper(tex_text('agree', 15, sign=True), lift=.008, seed=1)
    on(M, f, 'agreement', .5, .6)
    with put(.055, .525, 24, .0105):
        pen()
    for u, v, t in ((-.32, .575, 140), (.33, .59, 20)):
        with put(u, v, t):
            cup()
    sun()
    eye(.54, 26.5, 31, .82)


def marked_out(x, y, z, cols, rows):
    """White tape on the floor where the next modules will go."""
    m, t = plain('#EFEFEA', .8), .05
    w, d = cols * 1.15, rows * 2.2
    for i in range(cols + 1):
        box(x + i * 1.15 - t / 2, y - .12, z, t, d + .24, .004, m, 0)
    for j in range(rows + 1):
        box(x - .12, y + j * 2.2 - t / 2, z + .002, w + .24, t, .004, m, 0)
    return x + w / 2, y + d / 2


def sc_audit():
    """Looking over a ledge at a terrace: half of it carries an array, half is measured and marked."""
    global TOP
    F = .3 + 3.3 + .165
    TOP = F + 2.5
    town()
    block(-12.5, .9, 17, 13.4, 1)
    c = raised_array(-7.4, 2.1, F, 4, 3, 14, .55)
    anchor('panels', *c)
    x, y = marked_out(-2.2, 2.5, F + .004, 3, 3)
    anchor('terrace', x, y + 1.2, F), anchor('area', x - .5, y - .2, F)
    f = headroom(-1.9, 10.4, F)
    f.box(2.0, 1.0, .5, .65, .02, .18, plain('#8A9196', .45, .3), .012), f.box(2.12, 1.28, .26, .24, .201, .006, glass_window('#C9D2D2'), 0)
    tube([f.at(2.25, 1.0, .1), f.at(2.25, .05, .1)], .02, plain('#D5D5D2', .5))
    anchor('access', *f.at(.97, 1.2)), anchor('meter', *f.at(2.25, 1.35, .2))
    with at(0, 0, 1.2):
        transformer(-6.7, 19.3)
    anchor('transformer', -5.5, 19, 4.9)
    tree(-13.7, 13, 'neem', 1.0, 1), anchor('tree', -13.4, 13, 5.6), anchor('shade', -2.7, 7.2, F)
    table(stone(), .82)
    with put(-.115, .635, 5) as M:
        g = paper(tex_plan(), (.42, .297), .02, seed=2)
    on(M, g, 'plan', .3, .5)
    with put(.215, .625, -9) as M:
        clipboard(.225, .325)
        with at(0, -.014, .0042) as A:
            b = paper(tex_bill(), lift=.006, corner=(0, 0))
    on(M @ A, b, 'bills', .5, .62)
    with put(.0, .53, 14, .004):
        tape_measure()
    with put(.395, .6, -24):
        laser_meter()
    with put(-.295, .52, 10, .004):
        compass()
    sun()
    eye(.52, 24.5, 28.5, .8)


if __name__ == '__main__':
    from runner import run
    run(globals())
