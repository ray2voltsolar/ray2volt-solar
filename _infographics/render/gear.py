"""Close-ups of the equipment: an exploded module, a plant wall and a hybrid wall. `./r3d.sh gear.py panel`"""
from homes import far_houses, hills, treeline
from lib import *

GREY = lambda: plain('#C4C8CA', .45, .1)
STEEL = lambda: plain('#AEB3B7', .38, .85)
PVC = lambda: plain('#D9D9D5', .45)
COPPER = lambda: plain('#A8683F', .35, .9)
EARTH = lambda: plain('#5F7A3C', .5)


# ── the exploded module ───────────────────────────────────────────────────────
MW, ML = 1.134, 1.722   # a 108 half-cell module


def film(tint, clear, rough=.35, sheen=.12, name='film'):
    """A see-through sheet: part clear, part milky, with a soft reflection."""
    def go():
        k = Nodes(name)
        tr, tl, df = k.n('ShaderNodeBsdfTransparent'), k.n('ShaderNodeBsdfTranslucent'), k.n('ShaderNodeBsdfDiffuse')
        tr.inputs[0].default_value = tl.inputs[0].default_value = df.inputs[0].default_value = hexlin(tint)
        a, b, c = (k.n('ShaderNodeMixShader') for _ in range(3))
        a.inputs[0].default_value, b.inputs[0].default_value = .5, clear
        k.link(tl.outputs[0], a.inputs[1]), k.link(df.outputs[0], a.inputs[2])
        k.link(a.outputs[0], b.inputs[1]), k.link(tr.outputs[0], b.inputs[2])
        g, f = k.n('ShaderNodeBsdfGlossy'), k.n('ShaderNodeLayerWeight')
        g.inputs['Roughness'].default_value, f.inputs[0].default_value = rough, sheen
        k.link(f.outputs['Facing'], c.inputs[0]), k.link(b.outputs[0], c.inputs[1]), k.link(g.outputs[0], c.inputs[2])
        k.link(c.outputs[0], k.out.inputs['Surface'])
        return k.m
    return mat('%s%s%s%s' % (name, tint, clear, rough), go)


def cell_mat():
    """Dark blue monocrystalline silicon with fine silver fingers."""
    def go():
        k = Nodes('cell')
        sep = k.n('ShaderNodeSeparateXYZ')
        k.link(k.coord('Object'), sep.inputs[0])
        s = k.n('ShaderNodeMath', operation='MULTIPLY')
        s.inputs[1].default_value = 2 * math.pi / .0055
        k.link(sep.outputs[1], s.inputs[0])
        w = k.n('ShaderNodeMath', operation='SINE')
        k.link(s.outputs[0], w.inputs[0])
        k.link(k.ramp(w.outputs[0], [(.0, '#101E48'), (.9, '#101E48'), (1, '#24386C')]), k.p.inputs['Base Color'])
        k.set(Roughness=.28)
        k.p.inputs['Coat Weight'].default_value = .5
        k.p.inputs['Coat Roughness'].default_value = .12
        return k.m
    return mat('cell', go)


def sheet(M, m, t=.004, curl=0.0, wave=0.0, w=MW, l=ML, n=36, corner=1):
    """A flexible sheet in card space (x across, y up, z to the front); one top corner may curl forward."""
    V, F = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = w * (i / n - .5), l * (j / n - .5)
            q = max(0, (corner * x / w + .5) + (y / l + .5) - 1.80) / .20
            z = curl * q * q + wave * math.sin(5 * x + 1.3) * math.cos(3.1 * y)
            V.append((x - corner * curl * .4 * q * q, y - curl * .4 * q * q, z))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            F.append((a, a + 1, a + n + 2, a + n + 1))
    o = obj(mesh('sheet', V, F, m, smooth=True))
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness = t
    if len(o.data.materials) > 1:
        s.material_offset_rim = 1
    o.matrix_world = M
    return o


def put(M, o):
    """Move an object built at the origin into card space."""
    bpy.context.view_layer.update()
    o.matrix_world = M @ o.matrix_world
    return o


def mc4(M, male=True, s=2.7):
    """One MC4 plug along +x, `s` times life size."""
    b, r = plain('#191A1C', .42), (0, math.pi / 2, 0)
    put(M, lathe([(.0062 * s, 0), (.0085 * s, .003 * s), (.0085 * s, .016 * s), (.0098 * s, .017 * s), (.0098 * s, .03 * s)], b, 28, rot=r))
    for i in range(10):
        a = 2 * math.pi * i / 10
        put(M, box(.004 * s, math.cos(a) * .0088 * s - .001 * s, math.sin(a) * .0088 * s - .001 * s, .012 * s, .002 * s, .002 * s, b, 0))
    put(M, box(.03 * s, -.0095 * s, -.0085 * s, .022 * s, .019 * s, .017 * s, b, .003 * s))
    if male:
        put(M, lathe([(.0072 * s, .052 * s), (.0072 * s, .074 * s), (.006 * s, .076 * s)], b, 24, rot=r))
        put(M, lathe([(.0025 * s, .07 * s), (.0025 * s, .084 * s)], STEEL(), 12, rot=r))
        for q in (-.0105, .0075):
            put(M, box(.05 * s, q * s, -.004 * s, .027 * s, .003 * s, .008 * s, b, .001 * s))
    else:
        put(M, lathe([(.0088 * s, .052 * s), (.0088 * s, .082 * s), (.0062 * s, .082 * s), (.0062 * s, .06 * s)], b, 24, rot=r))
    put(M, lathe([(.0086 * s, .031 * s), (.0104 * s, .032 * s), (.0104 * s, .035 * s), (.0086 * s, .036 * s)], plain('#8C2F28' if male else '#3A3D40', .5), 24, rot=r))


def area(loc, to, size, watts, color='#FFFFFF', sy=None):
    l = D.lights.new('a', 'AREA')
    l.energy, l.color, l.size = watts, hexlin(color)[:3], size
    if sy:
        l.shape, l.size_y = 'RECTANGLE', sy
    o = link(D.objects.new('a', l))
    o.location = loc
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def cyclorama(color='#C6C8C9', y=6.0, r=3.0):
    """A seamless studio floor that sweeps up into the background."""
    prof = [(-30, 0), (y, 0)] + [(y + r * math.sin(a), r - r * math.cos(a)) for a in [math.pi / 2 * i / 24 for i in range(1, 25)]] + [(y + r, 30)]
    V = [(x, a, b) for a, b in prof for x in (-40, 40)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
    obj(mesh('cyc', V, F, plain(color, .75, spec=.25), smooth=True))


def sc_panel():
    th, lean, s = math.radians(43), math.radians(7), .455
    B = Vector((math.sin(th), math.cos(th), 0))
    R = (Matrix.Rotation(-th, 4, 'Z') @ Matrix.Rotation(math.pi / 2 - lean, 4, 'X'))
    z0 = .13 + ML / 2
    card = lambda k: Matrix.Translation(B * s * k + Vector((0, 0, z0))) @ R
    at = lambda k, x, y, z=.0: tuple(card(k) @ Vector((x * MW, y * ML, z)))

    # 0 frame: a lipped aluminium section with mitred corners
    M, alu = card(0), plain('#C3C7CB', .3, .92)
    lip, dep, t = .021, .042, .005
    w, l = MW / 2 + .012, ML / 2 + .012
    for a, b, c, e in ((-w, -l, w, -l), (w, -l, w, l), (w, l, -w, l), (-w, l, -w, -l)):
        d = Vector((c - a, e - b, 0)).normalized()
        n = Vector((-d.y, d.x, 0))
        p, q = Vector((a, b, 0)), Vector((c, e, 0))

        def strip(i0, i1, za, zb):
            v = [p + n * i0 + d * i0, q + n * i0 - d * i0, q + n * i1 - d * i1, p + n * i1 + d * i1]
            v = [(*x[:2], za) for x in v] + [(*x[:2], zb) for x in v]
            bevel(obj(mesh('fr', v, CUBE, alu)), .0012, 2).matrix_world = M
        strip(0, lip, 0, t), strip(0, t, -dep, -.0001), strip(t + .0002, .034, -dep, -dep + t)
    anchor('frame', *at(0, -.50, .22))
    anchor('frame-corner', *at(0, -.3, -.505))

    # 1 glass, 2 front film, 4 rear film
    edge = plain('#6FA596', .15, coat=1)
    g = film('#EAF4F1', .86, .03, .2, 'glass')
    x, y, e = MW / 2, ML / 2, .005
    obj(mesh('glass', [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], g)).matrix_world = card(1)
    for a, b, c, d in ((-x, -y, 2 * x, e), (-x, y - e, 2 * x, e), (-x, -y + e, e, 2 * y - 2 * e), (x - e, -y + e, e, 2 * y - 2 * e)):
        put(card(1), box(a, b, -.005, c, d, .010, edge, 0))
    anchor('glass', *at(1, .30, .30))
    eva = [film('#F3F5F6', .62, .3, .1, 'eva'), film('#FFFFFF', .12, .3, .1, 'evarim')]
    sheet(card(2), eva, .004, .05, .012)
    anchor('front-film', *at(2, .30, -.02))
    sheet(card(4), eva, .004, .05, -.012)
    anchor('rear-film', *at(4, .32, .12))

    # 3 cells, ribbons and cross connectors
    M = card(3)
    cw, ch, gx, gy, mid = .182, .0918, .0035, .0025, .014
    c = .009
    cell = mesh('cell', [(-cw / 2 + c, -ch / 2, 0), (cw / 2 - c, -ch / 2, 0), (cw / 2, -ch / 2 + c, 0), (cw / 2, ch / 2, 0), (-cw / 2, ch / 2, 0), (-cw / 2, -ch / 2 + c, 0)], [(0, 1, 2, 3, 4, 5)], cell_mat())
    X = lambda i: (i - 2.5) * (cw + gx)
    Y = lambda j: (j - 8.5) * (ch + gy) + (mid / 2 if j > 8 else -mid / 2)
    for i in range(6):
        for j in range(18):
            o = obj(cell)
            s2 = o.modifiers.new('s', 'SOLIDIFY')
            s2.thickness = .0025
            o.matrix_world = M @ Matrix.Translation((X(i), Y(j), 0)) @ Matrix.Rotation(math.pi if j > 8 else 0, 4, 'Z') @ Matrix.Rotation(random.uniform(-.004, .004), 4, 'X')
    tin = plain('#C9CDD2', .28, .85)
    ye = Y(17) + ch / 2
    for i in range(6):
        for b in range(9):
            x = X(i) + (b - 4) * cw / 9.4
            for a, e in ((-ye - .014, -.003), (.003, ye + .014)):
                put(M, box(x - .0011, a, .0004, .0022, e - a, .0016, tin, 0))
    for y in (-ye - .018, 0, ye + .012):
        for i in range(3):
            put(M, box(X(2 * i) - cw / 2 + .004, y - .003, .0022, 2 * cw + gx - .008, .007, .002, tin, 0))
    anchor('cells', *at(3, .22, .16))

    # 5 backsheet, with the slots the ribbons come through
    sheet(card(5), plain('#F1F2F2', .5), .005, .0, .002)
    anchor('backsheet', *at(5, .36, -.12))

    # 6 junction box with its lid lifted off, two cables and MC4 plugs
    J = card(6.5) @ Matrix.Translation((.16, .26, 0)) @ Matrix.Rotation(math.radians(-8), 4, 'Y')
    k = plain('#1B1C1E', .45)
    q = 2.0
    jw, jh, jd = .15 * q, .115 * q, .026 * q
    put(J, box(-jw / 2, -jh / 2, -jd, jw, jh, .008, k, .004))
    for a, b, c, e in ((-jw / 2, -jh / 2, jw, .012), (-jw / 2, jh / 2 - .012, jw, .012), (-jw / 2, -jh / 2 + .012, .012, jh - .024), (jw / 2 - .012, -jh / 2 + .012, .012, jh - .024)):
        put(J, box(a, b, -jd + .008, c, e, jd - .008, k, .002))
    for i in range(4):
        put(J, box(-jw / 2 + .028 + i * .056, -.05, -jd + .008, .038, .10, .008, tin, .002))
    for i in range(3):
        put(J, box(-jw / 2 + .052 + i * .056, -.022, -jd + .017, .046, .044, .014, plain('#2D2F32', .3), .003))
    for x in (-1, 1):
        put(J, lathe([(.017, 0), (.017, .03), (.012, .045)], k, 20, (x * jw * .3, -jh / 2 + .002, -jd / 2), (math.pi / 2, 0, 0)))
    anchor('junction-box', *(J @ Vector((0, 0, 0))))
    cab = plain('#141516', .5)
    base = J @ Vector((0, 0, 0))
    for x, end, rot, male in ((-1, (1.98, .22), math.radians(-160), True), (1, (2.30, -.10), math.radians(-152), False)):
        a = J @ Vector((x * jw * .3, -jh / 2 - .04, -jd / 2))
        h = Vector((math.cos(rot), math.sin(rot), 0))
        e = Vector((*end, .028))
        # an evenly sampled spline: straight down, a loose turn on the floor, then out to the plug
        side = Vector((.34 + .05 * x, -.10, 0))
        ctl = [a, a + Vector((0, 0, -.35)), Vector((a.x + .02, a.y - .02, .30)), Vector((a.x + .10, a.y - .06, .06)), Vector((a.x, a.y, 0)) + side * .8 + Vector((0, 0, .011)),
               Vector((a.x + .30 + .05 * x, a.y - .38, .011)), e - h * .22 + Vector((0, 0, -.012)), e - h * .05, e]
        full = [ctl[0]] + ctl + [ctl[-1]]
        pts = []
        for n in range(1, len(full) - 2):
            p0, p1, p2, p3 = full[n - 1:n + 3]
            for m in range(10):
                u = m / 10
                v = .5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)
                pts.append((v.x, v.y, max(v.z, .0105)))
        tube(pts + [tuple(e)], .0098, cab, 16)
        mc4(Matrix.Translation(e) @ Matrix.Rotation(rot, 4, 'Z'), male)
        anchor('connector' if male else 'connector-2', *(e + h * .1))

    cyclorama()
    w = D.worlds.new('studio')
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = hexlin('#E9EDF2')
    w.node_tree.nodes['Background'].inputs[1].default_value = .35
    area((-3.6, -3.4, 4.2), (.9, .5, .8), 2.6, 260, '#FFF6EA')
    area((4.6, -1.6, 3.0), (1.0, .8, .8), 2.0, 90, '#E8F0FF')
    area((1.0, 4.2, 4.6), (1.0, 1.0, .6), 3.0, 170)
    EXPOSURE['v'] = .75
    frame((-.42, -.4, .0), (2.60, 2.0, 1.80), 0, 15, 72, .97)


# ── equipment on a wall ───────────────────────────────────────────────────────
def saddles(f, pts, r, out=0.0):
    for u, v in pts:
        f.box(u - r * 1.7, v - .012, r * 3.4, .024, out, r * 2 + .008, STEEL(), .002)


def conduit(f, pts, r=.024, m=None, clips=True):
    """Rigid conduit on a wall through (u, v) points."""
    tube([f.at(u, v, r + .006) for u, v in pts], r, m or PVC(), 16)
    if clips:
        for (a, b), (c, e) in zip(pts, pts[1:]):
            L = math.hypot(c - a, e - b)
            for i in range(int(L / .6)):
                t = (i + .5) / int(L / .6)
                if abs(c - a) < .01:
                    saddles(f, [(a, b + (e - b) * t)], r)
                else:
                    f.box(a + (c - a) * t - .012, b - r * 1.7, .024, r * 3.4, 0, r * 2 + .008, STEEL(), .002)


def cabinet(f, u, v, w, h, d=.2, tag=None, breakers=0, m=None, warn=True):
    """A wall box: body, raised door, lock, hinges and an optional clear window over breakers."""
    m = m or GREY()
    f.box(u, v, w, h, .02, d, m, .012)
    o = d + .02
    f.box(u + .012, v + .012, w - .024, h - .024, o + .002, .014, m, .006)
    o += .016
    f.box(u + w - .055, v + h * .47, .026, .05, o, .012, BLACK(), .004)
    for q in (.16, .78):
        f.box(u + .004, v + h * q, .012, .05, o - .012, .018, STEEL(), .003)
    if breakers:
        a, b, c, e = u + w * .13, v + h * .50, w * .68, h * .26
        f.box(a - .012, b - .012, c + .024, e + .024, o, .006, plain('#3B3F43', .5), .003)
        n = breakers
        for i in range(n):
            f.box(a + .006 + i * (c - .012) / n, b + e * .12, (c - .012) / n - .004, e * .76, o + .006, .012, WHITE(), .002)
            f.box(a + .006 + i * (c - .012) / n + (c / n) * .3, b + e * .42, c / n * .32, e * .26, o + .018, .010, BLACK() if i else plain('#A6372D', .45), .002)
        quad([f.at(a, b, o + .032), f.at(a + c, b, o + .032), f.at(a + c, b + e, o + .032), f.at(a, b + e, o + .032)], clear_glass())
        for p, q, x, y in ((a - .012, b - .012, c + .024, .012), (a - .012, b + e, c + .024, .012), (a - .012, b, .012, e), (a + c, b, .012, e)):
            f.box(p, q, x, y, o + .006, .03, plain('#55595D', .5), .002)
    if tag:
        f.box(u + w * .2, v + h * .84, w * .6, h * .085, o, .003, WHITE(), 0)
        text(tag, h * .06, BLACK(), f.at(u + w / 2, v + h * .8825, o + .0045), (math.pi / 2, 0, f.rot), .0006)
    if warn:
        x, y, s = u + w * .42, v + h * .22, min(w, h) * .11
        obj(mesh('tri', [f.at(x - s, y - s * .8, o + .002), f.at(x + s, y - s * .8, o + .002), f.at(x, y + s, o + .002)], [(0, 1, 2)], plain('#D3A93A', .5)))
        obj(mesh('tri', [f.at(x + s * .1, y + s * .45, o + .003), f.at(x - s * .28, y - s * .12, o + .003), f.at(x + s * .24, y - s * .02, o + .003), f.at(x - s * .1, y - s * .62, o + .003)], [(0, 1, 2), (2, 1, 3)], BLACK()))


def inverter(f, u, v, w=.95, h=.82, hybrid=False):
    """A string inverter: finned back, clean front cover, display, plugs below."""
    al, fr = plain('#8F959A', .4, .7), plain('#EEEFEF', .3, coat=.4)
    dk = plain('#3A4046', .4, .1)
    f.box(u + .06, v + .05, w - .12, h - .10, .0, .05, STEEL(), 0)
    f.box(u + .03, v + .02, w - .06, h - .04, .05, .045, al, .004)
    n = 26
    for i in range(n):
        f.box(u + .035 + i * (w - .076) / (n - 1), v + .012, .006, h - .024, .095, .07, al, 0)
    f.box(u, v, w, h, .168, .13, fr, .035)
    f.box(u, v + h * .30, w, .006, .2975, .0015, plain('#9DA2A6', .5), 0)
    f.box(u + .02, v + .02, w - .04, h * .26, .2965, .005, dk, .003)
    cx = u + w / 2
    f.box(cx - .13, v + h * .52, .26, .15, .2975, .006, plain('#0D1114', .12, coat=1), .006)
    f.box(cx - .105, v + h * .52 + .03, .21, .09, .3045, .001, glow('#8FB8C4', .7), 0)
    for i in range(3):
        f.box(cx - .05 + i * .042, v + h * .455, .016, .016, .2975, .004, glow('#4FBF73', 1.6) if i == 0 else dk, .003)
    if hybrid:
        f.box(u + w * .1, v + h * .90, w * .8, .012, .2975, .003, glow('#6FC08A', 1.2), .001)
    lathe([(.05, 0), (.05, .02), (.035, .024)], BLACK(), 28, f.at(u + .12, v + h * .15, .3), (math.pi / 2, 0, f.rot))
    f.box(u + .108, v + h * .15 - .042, .024, .084, .322, .02, BLACK(), .004)
    for i in range(6):
        cyl(*f.at(u + .13 + i * .055 + (.02 if i > 2 else 0), v - .055, .225), .014, .058, BLACK(), 14)
    for x in (.16, .28):
        cyl(*f.at(u + w - x, v - .05, .225), .025, .053, BLACK(), 18)


def droop(f, u0, v0, o0, u1, v1, o1, r=.008, m=None, dip=.1):
    """A flexible cable between two points of a wall."""
    a, b = Vector(f.at(u0, v0, o0)), Vector(f.at(u1, v1, o1))
    z = Vector((0, 0, -dip))
    tube([tuple(a), tuple(a + z), tuple(b + (a - b) * .15 + Vector((0, 0, abs(v0 - v1) * .15))), tuple(b)], r, m or BLACK(), 10, bez=True)


def isolator(f, u, v, s=.3):
    """A rotary AC isolator with a padlock hasp."""
    f.box(u, v, s, s * 1.25, .02, .14, GREY(), .015)
    f.box(u + s * .14, v + s * .3, s * .72, s * .72, .162, .005, plain('#BFA45A', .5), .004)
    c = f.at(u + s / 2, v + s * .66, .167)
    red = plain('#9E3329', .4)
    lathe([(s * .24, 0), (s * .24, .02), (s * .2, .026)], red, 32, c, (math.pi / 2, 0, f.rot))
    f.box(u + s * .43, v + s * .4, s * .14, s * .52, .19, .035, red, .008)
    f.box(u + s * .36, v + s * .06, s * .28, s * .2, .162, .03, plain('#B08D3E', .3, .8), .006)
    tube([f.at(u + s * .41, v + s * .24, .178), f.at(u + s * .41, v + s * .36, .178), f.at(u + s * .59, v + s * .36, .178), f.at(u + s * .59, v + s * .24, .178)], .006, STEEL(), 8)


def net_meter(f, u, v, w=.5, h=.68):
    """The bi-directional meter in its clear-fronted box."""
    f.box(u, v, w, h, .02, .17, GREY(), .015)
    f.box(u + .03, v + .03, w - .06, h - .06, .192, .005, plain('#4A5055', .6), 0)
    a, b, c, e = u + w * .17, v + h * .24, w * .66, h * .56
    f.box(a, b, c, e, .197, .05, WHITE(), .02)
    f.box(a + c * .12, b + e * .56, c * .76, e * .28, .247, .004, plain('#2E3438', .3), .003)
    f.box(a + c * .17, b + e * .60, c * .66, e * .20, .2515, .001, plain('#A9B8A4', .3), 0)
    text('1048.6', e * .15, plain('#20261F', .5), f.at(a + c / 2, b + e * .70, .253), (math.pi / 2, 0, f.rot), .0004)
    f.box(a + c * .1, b + e * .06, c * .8, e * .22, .247, .012, plain('#2B2F33', .5), .004)
    for i in range(2):
        f.box(a + c * (.3 + .3 * i), b + e * .40, c * .1, .012, .247, .003, plain('#A6372D', .4), 0)
    for p, q, x, y in ((u, v, w, .035), (u, v + h - .035, w, .035), (u, v + .035, .035, h - .07), (u + w - .035, v + .035, .035, h - .07)):
        f.box(p, q, x, y, .19, .085, GREY(), .008)
    quad([f.at(u + .03, v + .03, .268), f.at(u + w - .03, v + .03, .268), f.at(u + w - .03, v + h - .03, .268), f.at(u + .03, v + h - .03, .268)], clear_glass())


def tray(f, u0, u1, v, h=.13, d=.09):
    """A perforated galvanised cable tray along the wall."""
    f.box(u0, v, u1 - u0, h, .005, .004, STEEL(), 0)
    f.box(u0, v, u1 - u0, .005, .01, d, STEEL(), 0), f.box(u0, v + h, u1 - u0, .005, .01, d, STEEL(), 0)
    f.box(u0, v, u1 - u0, h, d, .005, STEEL(), .002)
    hole = plain('#5D6266', .7)
    for i in range(int((u1 - u0) / .11)):
        for q in (.3, .7):
            f.box(u0 + .03 + i * .11 + (.03 if q > .5 else 0), v + h * q - .009, .05, .018, d + .0055, .001, hole, 0)


def earth_pit(x, y, z=.02, s=.8, lid_open=True):
    """A brick-and-concrete earth pit with its cast cover drawn aside to show the electrode."""
    c, t = concrete('#C9C4BA', '#A39D92'), .11
    for a, b, w, d in ((x, y, s, t), (x, y + s - t, s, t), (x, y + t, t, s - 2 * t), (x + s - t, y + t, t, s - 2 * t)):
        box(a, b, z, w, d, .15, c, .01)
    plane(x + t, y + t, x + s - t, y + s - t, z + .02, soil())
    iron = plain('#4C5053', .55, .5)
    m = s / 2
    if lid_open:
        cyl(x + m, y + m, z + .02, .038, .17, plain('#9FA5A8', .4, .85), 24)
        cyl(x + m, y + m, z + .19, .022, .05, COPPER(), 20)
        box(x + m - .055, y + m - .055, z + .13, .11, .11, .02, COPPER(), .003)
        ox, oy, r = x + s * .62, y + s * .1, -.16
        box(ox, oy, z + .152, s * .74, s * .74, .03, iron, .008, r)
        k = Matrix.Translation((ox + s * .37, oy + s * .37, z + .183)) @ Matrix.Rotation(r, 4, 'Z')
    else:
        box(x + t * .6, y + t * .6, z + .152, s - t * 1.2, s - t * 1.2, .03, iron, .008)
        k = Matrix.Translation((x + m, y + m, z + .183))
    for i in range(-3, 4):
        for j in range(-3, 4):
            put(k, box(i * .078 - .02, j * .078 - .006, 0, .04, .012, .004, iron, 0, .78 if (i + j) % 2 else -.78))


def strip(pts, m=None, w=.045):
    """Flat galvanised earthing strip through points."""
    for a, b in zip(pts, pts[1:]):
        bar(a, b, w, m or STEEL(), .008) if abs(a[2] - b[2]) > .05 else bar(a, b, .045, m or STEEL(), .008)


def mast(x, y, z, h=2.8):
    """A lightning arrester: galvanised mast, multi-point copper head."""
    box(x - .22, y - .22, z, .44, .44, .16, concrete(), .012)
    cyl(x, y, z + .16, .13, .015, STEEL(), 24)
    lathe([(.045, 0), (.045, h * .55), (.034, h * .56), (.034, h * .92), (.024, h * .925)], STEEL(), 24, (x, y, z + .17))
    t = z + .17 + h * .92
    lathe([(.03, 0), (.07, .03), (.07, .07), (.03, .10)], COPPER(), 24, (x, y, t))
    lathe([(.015, 0), (.012, .30), (.001, .38)], COPPER(), 14, (x, y, t + .1))
    for i in range(4):
        a = i * math.pi / 2 + .5
        tube([(x + .04 * math.cos(a), y + .04 * math.sin(a), t + .06), (x + .15 * math.cos(a), y + .15 * math.sin(a), t + .14), (x + .19 * math.cos(a), y + .19 * math.sin(a), t + .30)], .008, COPPER(), 8, bez=True)
    for i in range(3):
        a = i * 2 * math.pi / 3 + .4
        bar((x + .55 * math.cos(a), y + .55 * math.sin(a), z), (x, y, z + h * .42), .018, STEEL())
    return t + .1


def plant_room(W, Dp, H, wall_c='#D9D4C8', cols=7, tilt=21, front=.75, x0=.55):
    """A plain single-storey block with a raised array; its front wall is bare for equipment."""
    a, ch = plaster(wall_c, .22), concrete('#CFCBC1', '#ADA89D')
    box(-.12, -.12, 0, W + .24, Dp + .24, .22, concrete('#A9A49A', '#86817A'))
    f = Face((0, 0, .22), (1, 0), W, H)
    wall(f, [], a)
    r = Face((W, 0, .22), (0, 1), Dp, H)
    hs = [(1.2, 1.1, 1.3, 1.2), (3.6, 1.1, 1.3, 1.2)]
    wall(r, hs, a)
    for h in hs:
        window(r, *h, sill=ch, chajja=ch)
    wall(Face((0, Dp, .22), (0, -1), Dp, H), [], a), wall(Face((W, Dp, .22), (-1, 0), W, H), [], a)
    T = .22 + H
    box(-.3, -.3, T - .02, W + .6, Dp + .6, .20, ch, .015)
    plane(-.1, -.1, W + .1, Dp + .1, T + .185, concrete('#C4BFB5', '#A39D92'))
    for p in ((-.3, -.3, .12, Dp + .6), (W + .18, -.3, .12, Dp + .6), (-.18, Dp + .18, W + .36, .12)):
        box(p[0], p[1], T + .18, p[2], p[3], .28, a, .01)
    z = T + .185
    c = raised_array(x0, .25, z, cols, 2, tilt, front, 2.6)
    n = max(1, round((cols * (PW + .022) - .022 - .5) / 2.6))
    Wm = cols * (PW + .022) - .022
    feet = []
    for i in range(n + 1):
        x, y = x0 + .25 + (Wm - .5) * i / n, .25 + .3 * math.cos(math.radians(tilt))
        box(x - .1, y - .1, z + .22, .2, .2, .012, STEEL(), .002)
        for p in (-.07, .07):
            for q in (-.07, .07):
                cyl(x + p, y + q, z + .232, .011, .035, STEEL(), 6)
        feet.append((x, y, z + .24))
    up = lambda u, v: (x0 + u, .25 + v * math.cos(math.radians(tilt)), z + front + v * math.sin(math.radians(tilt)) + .035)
    return f, T, z, c, feet, up, Wm


def yard(W, Dp):
    """Paving in front, planting and a quiet neighbourhood behind."""
    ground()
    plane(-9, -9, W + 9, Dp + 3, .012, tiles_floor('#BDB7AC', .5))
    far_houses([(-15, 17, 9, 8, 1), (17, 20, 10, 8, 2), (1, 30, 11, 9, 1), (-34, 32, 11, 9, 2), (36, 40, 12, 9, 1)])
    for i in range(16):
        obj(tree_mesh('bush', i % 3), (-8 + i * 1.7, Dp + 4.2 + .4 * math.sin(i * 2.1), 0), (0, 0, i), 1.5 + .3 * math.sin(i))
    treeline(14, 26, -26, -8, 6), treeline(12, 18, 7, 14, 3, ('neem', 'mango')), treeline(12, 16, -6, 5, 4, ('neem', 'mango'))
    treeline(42, 120, -90, 110, 70)
    hills()
    world(elev=36, azim=236)


def desk(f, u, v, w=1.9, d=.46):
    """A wall ledge with the handover file, a clipboard and the test meter."""
    f.box(u, v, w, .045, 0, d, concrete('#D3CFC6', '#B9B4A9'), .006)
    for q in (.12, w - .16):
        f.box(u + q, v - .22, .04, .22, 0, d * .75, STEEL(), .003)
    t = v + .045
    for i, c in enumerate(('#3E5063', '#6E7780')):
        x = u + w - .20 - i * .165
        f.box(x, t, .15, .46, .06, .33, plain(c, .5), .006)
        f.box(x + .025, t + .24, .10, .15, .3905, .002, WHITE(), 0)
        lathe([(.016, 0), (.016, .003), (.010, .003)], STEEL(), 16, f.at(x + .075, t + .10, .3905), (math.pi / 2, 0, f.rot))
    # the clipboard leans on the wall
    a = math.radians(24)
    M = Matrix.Translation(f.at(u + w * .55, t + .003, .25)) @ Matrix.Rotation(f.rot, 4, 'Z') @ Matrix.Scale(1.25, 4) @ Matrix.Rotation(math.pi / 2 - a, 4, 'X')
    put(M, box(-.16, 0, 0, .32, .44, .008, plain('#7A5B41', .55), .004))
    put(M, box(-.14, .015, .0085, .28, .385, .003, plain('#F4F3EE', .7), 0))
    ink = plain('#8B9096', .7)
    for i in range(11):
        put(M, box(-.115, .05 + i * .028, .012, .23 if i % 4 else .14, .006, .0006, ink, 0))
    put(M, box(-.055, .385, .009, .11, .045, .016, STEEL(), .005))
    # insulation tester with its leads
    M = Matrix.Translation(f.at(u + .16, t + .002, .30)) @ Matrix.Rotation(f.rot, 4, 'Z') @ Matrix.Scale(1.3, 4) @ Matrix.Rotation(math.radians(58), 4, 'X')
    put(M, box(0, 0, 0, .20, .30, .055, plain('#B5803A', .5), .02))
    put(M, box(.018, .018, .0555, .164, .264, .006, plain('#25282B', .45), .008))
    put(M, box(.035, .175, .062, .13, .085, .002, plain('#B4C0AC', .25), 0))
    put(M, lathe([(.04, 0), (.036, .012)], plain('#4B5054', .4), 24, (.10, .10, .062)))
    put(M, box(.094, .075, .074, .012, .05, .008, WHITE(), .002))
    for q, c in ((.05, '#8C2F28'), (.15, '#1B1C1E')):
        p = M @ Vector((q, .03, .064))
        e = Vector(f.at(u + .5 + q * .6, t + .012, .33 - q * .8))
        tube([tuple(p), tuple(p + Vector((0, -.05, .01))), tuple(p.lerp(e, .5) + Vector((0, -.09, -.03))), tuple(e)], .006, plain(c, .5), 8, bez=True)


def sc_components():
    W, Dp, H = 8.7, 5.4, 2.7
    f, T, z, c, feet, up, Wm = plant_room(W, Dp, H, cols=6, x0=.35)
    yard(W, Dp)
    anchor('panels', *up(Wm * .30, 2.6))
    anchor('panels-2', *up(Wm * .72, 3.4))
    anchor('structure', feet[2][0], feet[2][1], z + .52)
    anchor('structure-2', *up(Wm + .02, 1.2))
    anchor('anchoring', *feet[1])
    dc, tr = plain('#1D1F21', .5), .62
    # DC side
    for i, u in enumerate((.72, .87, 1.02)):
        conduit(f, [(u, 1.92), (u, H - .02)], .028)
    cabinet(f, .46, 1.02, .82, .90, .22, 'DCDB', 5)
    anchor('cables', *f.at(.87, 2.30, .06))
    anchor('dc-box', *f.at(.9, 1.30, .26))
    tray(f, .4, 6.3, tr)
    inverter(f, 1.68, 1.12, 1.32, 1.12)
    anchor('inverter', *f.at(2.34, 1.98, .3))
    for i in range(6):
        droop(f, 1.81 + i * .055 + (.02 if i > 2 else 0), 1.07, .225, 1.76 + i * .05, tr + .13, .06, .009, dc if i % 2 else plain('#6E2A25', .5), .12)
    for i in range(3):
        conduit(f, [(.72 + i * .15, 1.02), (.72 + i * .15, tr + .12)], .024, clips=False)
    anchor('string-inputs', *f.at(1.95, .96, .23))
    droop(f, 2.72, 1.07, .225, 2.78, tr + .13, .06, .018, dc, .12)
    droop(f, 2.84, 1.07, .225, 2.90, tr + .13, .06, .009, EARTH(), .12)
    # AC side
    cabinet(f, 3.36, 1.02, .88, .96, .22, 'ACDB', 6)
    anchor('ac-box', *f.at(3.8, 1.34, .26))
    isolator(f, 4.60, 1.22, .48)
    anchor('isolator', *f.at(4.84, 1.54, .22))
    net_meter(f, 5.44, 1.06, .68, .92)
    anchor('meter', *f.at(5.78, 1.6, .27))
    for u, v in ((3.65, 1.02), (3.95, 1.02), (4.84, 1.22), (5.68, 1.06), (5.88, 1.06)):
        conduit(f, [(u, v), (u, tr + .12)], .026, clips=False)
    conduit(f, [(5.78, 1.98), (5.78, H - .02)], .028)
    # earthing: bar, strips and two pits
    f.box(2.75, .30, .75, .07, .03, .012, COPPER(), .002)
    for i in range(6):
        lathe([(.013, 0), (.013, .014)], STEEL(), 6, f.at(2.83 + i * .118, .335, .042), (math.pi / 2, 0, f.rot), smooth=False)
    for i in range(3):
        droop(f, 2.90 + i * .236, tr, .05, 2.95 + i * .236, .34, .06, .008, EARTH(), .08)
    px, py = 3.0, -1.75
    strip([f.at(3.40, .33, .05), f.at(3.40, .0, .05)])
    strip([(3.40, -.05, .24), (3.40, -.15, .24)]), strip([(3.40, -.145, .24), (3.40, -.145, .03)]), strip([(3.40, -.14, .03), (3.40, py + .8, .03)])
    earth_pit(px, py)
    strip([(3.40, py + .82, .175), (3.40, py + .45, .175)]), strip([(3.40, py + .82, .03), (3.40, py + .82, .175)])
    anchor('earth-pit', px + .4, py + .4, .24)
    anchor('earth-strip', 3.40, -.6, .04)
    # the arrester has its own conductor and pit
    mx, my = W - .55, .85
    tip = mast(mx, my, z, 2.5)
    anchor('arrester', mx, my, tip - .05)
    strip([(mx, my, z + .19), (mx, -.33, z + .012)][1:] + [(mx, -.33, T + .06)])
    strip([(mx, my - .2, z + .012), (mx, -.33, z + .012)])
    strip([(mx, -.33, T - .03), (mx, -.03, T - .03)]), strip([(mx, -.03, T - .03), (mx, -.03, .24)])
    strip([(mx, -.03, .24), (mx, -.15, .24)]), strip([(mx, -.145, .24), (mx, -.145, .03)]), strip([(mx, -.14, .03), (mx, -.98, .03)])
    earth_pit(mx - .4, -1.75, lid_open=False)
    anchor('earth-pit-2', mx, -1.35, .2)
    anchor('down-conductor', mx, -.04, 1.9)
    desk(f, 6.36, .92, 1.62)
    anchor('file', *f.at(7.62, 1.25, .37))
    anchor('test-kit', *f.at(6.65, 1.14, .32))
    frame((-.1, -1.0, .1), (W + .2, 3.6, T + 2.2), az=21, pitch=17, lens=62, fill=.97, up=-.0)
    EXPOSURE['v'] = -.4


def battery_rack(f, u, w=1.05, h=1.95, d=.6, n=5):
    """A battery cabinet with its door open on the module drawers and the BMS."""
    sk, dk = plain('#DADDDE', .4, .1), plain('#2B2F33', .5, .2)
    f.box(u - .06, -.21, w + .12, .13, .02, d + .1, concrete(), .01)
    v, h, b = -.08, h, .04
    f.box(u, v, w, h, .04, .02, sk, 0)
    for a, q, x, y in ((u, v, b, h), (u + w - b, v, b, h), (u + b, v, w - 2 * b, .07), (u + b, v + h - .07, w - 2 * b, .07)):
        f.box(a, q, x, y, .06, d - .06, sk, .006)
    H = (h - .14 - .32) / n
    for i in range(n):
        q = v + .08 + i * H
        f.box(u + b + .012, q, w - 2 * b - .024, H - .022, .10, d - .19, dk, .006)
        f.box(u + b + .02, q + .008, w - 2 * b - .04, H - .038, d - .09, .012, plain('#4A5056', .42, .3), .004)
        for x in (.12, w - .16):
            tube([f.at(u + x, q + H * .2, d - .078), f.at(u + x, q + H * .2, d - .045), f.at(u + x, q + H * .68, d - .045), f.at(u + x, q + H * .68, d - .078)], .008, STEEL(), 8)
        for j in range(4):
            f.box(u + w * .30 + j * .035, q + H * .58, .018, .018, d - .078, .004, glow('#58B978', 1.6) if j < 3 else dk, .002)
        for j in range(9):
            f.box(u + w * .55 + j * .026, q + H * .25, .012, H * .4, d - .078, .002, BLACK(), 0)
        for x, c in ((.215, '#8C3A2C'), (w - .235, '#17181A')):
            if i < n - 1:
                tube([f.at(u + x, q + H * .45, d - .078), f.at(u + x, q + H * .6, d - .035), f.at(u + x, q + H * 1.3, d - .035), f.at(u + x, q + H * 1.45, d - .078)], .009, plain(c, .5), 8, bez=True)
    q = v + .08 + n * H
    f.box(u + b + .012, q, w - 2 * b - .024, .285, .10, d - .17, plain('#5A6167', .42, .3), .006)
    f.box(u + w * .3, q + .09, w * .40, .13, d - .07, .006, plain('#0D1114', .12, coat=1), .004)
    f.box(u + w * .33, q + .115, w * .34, .08, d - .063, .001, glow('#8FB8C4', .9), 0)
    f.box(u + w * .78, q + .10, .05, .10, d - .07, .03, plain('#A6372D', .4), .006)
    # the door, hinged on the left and swung past square
    a = math.radians(-104)
    M = Matrix.Translation(f.at(u + .01, v, d + .012)) @ Matrix.Rotation(f.rot + a, 4, 'Z')
    put(M, box(.0, 0, .02, w - .02, .028, h - .04, sk, .006))
    put(M, box(w - .10, -.022, h * .5, .03, .022, .16, BLACK(), .005))
    return q


def generator(x, y, w=2.1, d=.95, h=1.15):
    """A small canopied diesel set on a concrete plinth."""
    sk, dk = plain('#A3A9AD', .42, .2), plain('#2C3033', .6)
    box(x - .15, y - .15, 0, w + .3, d + .3, .20, concrete('#BDB8AE', '#99938A'), .015)
    box(x + .02, y + .02, .20, w - .04, d - .04, .11, dk, .01)
    z = .31
    box(x, y, z, w, d, h, sk, .035)
    box(x - .02, y - .02, z + h, w + .04, d + .04, .035, sk, .012)
    f = Face((x, y, z), (1, 0), w, h)
    for u, e in ((.10, .60), (.74, .60), (1.38, .62)):
        f.box(u, .08, e, h - .18, .0, .014, sk, .005)
        f.box(u + e - .09, h * .46, .045, .12, .014, .012, BLACK(), .004)
    for u in (.16, .80):
        for i in range(9):
            f.box(u, .18 + i * .045, .40, .022, .014, .012, dk, 0)
    f.box(1.46, .56, .36, .34, .014, .010, dk, .004)
    f.box(1.50, .72, .20, .13, .024, .004, plain('#A9B8A4', .3), 0)
    f.box(1.75, .78, .045, .045, .024, .02, plain('#A6372D', .4), .01)
    for i in range(3):
        f.box(1.52 + i * .07, .62, .035, .035, .024, .008, (STEEL(), GREY(), GREY())[i], .006)
    r = Face((x + w, y, z), (0, 1), d, h)
    r.box(.10, .14, d - .20, h - .30, .0, .010, dk, .004)
    for i in range(13):
        r.box(.12, .17 + i * .062, d - .24, .034, .010, .022, sk, .003)
    tube([(x + .42, y + d * .55, z + h), (x + .42, y + d * .55, z + h + .30), (x + .37, y + d * .55, z + h + .40), (x + .22, y + d * .55, z + h + .46)], .045, plain('#6B6660', .6, .7), 20)
    lathe([(.09, 0), (.09, .02)], STEEL(), 24, (x + .42, y + d * .55, z + h + .035))
    for q in (.5, w - .5):
        tube([(x + q - .07, y + d / 2, z + h + .03), (x + q - .07, y + d / 2, z + h + .10), (x + q + .07, y + d / 2, z + h + .10), (x + q + .07, y + d / 2, z + h + .03)], .012, STEEL(), 8)


def canopy(f, u, w, v, out=.95):
    """A small sheet-metal sunshade on brackets."""
    m, n = metal_sheet('#C6CACC', .42, .12, 'x', .02, .4), STEEL()
    fall = .16
    a = [f.at(u, v, .01), f.at(u + w, v, .01), f.at(u + w, v - fall, out), f.at(u, v - fall, out)]
    vs = a + [(x, y, z + .025) for x, y, z in a]
    obj(mesh('canopy', vs, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m))
    for q in (.12, w / 2, w - .12):
        bar(f.at(u + q, v - .02, .03), f.at(u + q, v - fall - .015, out - .04), .035, n)
        bar(f.at(u + q, v - .42, .02), f.at(u + q, v - fall * .72 - .03, out * .7), .025, n)


def sc_hybridkit():
    W, Dp, H = 8.0, 5.4, 2.85
    f, T, z, c, feet, up, Wm = plant_room(W, Dp, H, cols=6, x0=.5, front=.65)
    yard(W, Dp)
    anchor('panels', *up(Wm * .35, 2.6))
    anchor('panels-2', *up(Wm * .78, 3.2))
    tr = .55
    tray(f, .35, 3.22, tr), tray(f, 4.60, 7.1, tr)
    for u in (.62, .78, .94):
        conduit(f, [(u, 1.86), (u, H - .02)], .028)
    cabinet(f, .38, 1.0, .82, .86, .22, 'DC SPD', 5)
    anchor('dc-cable', *f.at(.78, 2.25, .06))
    anchor('dc-box', *f.at(.80, 1.26, .26))
    inverter(f, 1.55, 1.05, 1.28, 1.10, hybrid=True)
    anchor('inverter', *f.at(2.19, 1.86, .3))
    for i in range(4):
        droop(f, 1.68 + i * .055 + (.02 if i > 2 else 0), 1.0, .225, 1.64 + i * .05, tr + .13, .06, .009, BLACK() if i % 2 else plain('#6E2A25', .5), .1)
    for x in (.16, .28):
        droop(f, 1.55 + 1.28 - x, 1.0, .225, 1.55 + 1.28 - x + .05, tr + .13, .06, .018, BLACK(), .1)
    for u in (.62, .94):
        conduit(f, [(u, 1.0), (u, tr + .12)], .026, clips=False)
    battery_rack(f, 3.28)
    anchor('battery', *f.at(3.8, .72, .6))
    anchor('bms', *f.at(3.8, 1.68, .6))
    anchor('battery-cable', *f.at(3.02, tr + .07, .1))
    anchor('service-space', 4.0, -1.35, .02)
    canopy(f, 1.30, 3.35, 2.62)
    anchor('shade', *f.at(3.9, 2.54, .6))
    cabinet(f, 4.92, 1.0, .92, 1.0, .22, 'ACDB', 7)
    anchor('ac-box', *f.at(5.38, 1.32, .26))
    net_meter(f, 6.28, 1.04, .66, .90)
    anchor('meter', *f.at(6.61, 1.55, .27))
    for u, v in ((5.15, 1.0), (5.38, 1.0), (5.6, 1.0), (6.52, 1.04), (6.7, 1.04)):
        conduit(f, [(u, v), (u, tr + .12)], .026, clips=False)
    conduit(f, [(5.38, 2.0), (5.38, H - .02)], .028)
    conduit(f, [(6.61, 1.94), (6.61, H - .28)], .03)
    # grid pole and service cable
    px, py, ph = W + 1.55, 1.2, 5.75
    e = power_pole(px, py, ph, math.pi / 2.6)
    far = power_pole(px + 26, py + 16, 7.5, math.pi / 2.6)
    for p, q in zip(e, far):
        sagline(p, q, .5, .014)
    sx, sy = W - .55, .02
    tube([(sx, sy, T - .1), (sx, sy, z + .95), (sx + .04, sy, z + 1.06), (sx + .13, sy, z + 1.08), (sx + .18, sy, z + 1.0)], .032, STEEL(), 16)
    conduit(f, [(6.61, 1.94), (6.61, H - .22), (sx, H - .22), (sx, H - .02)], .03)
    sagline((px - .08, py - .1, ph - .8), (sx + .17, sy, z + 1.0), .22, .018)
    box(px - .17, py - .20, 2.0, .34, .07, .42, GREY(), .01)
    tube([(px - .02, py - .165, 2.42), (px - .02, py - .15, ph - .8)], .02, BLACK(), 10)
    anchor('grid', px, py, ph - .5)
    # generator, with its cable in conduit to the board
    gx, gy = 6.55, -2.35
    generator(gx, gy)
    anchor('generator', gx + .75, gy, 1.0)
    conduit(f, [(5.82, tr), (5.82, -.02)], .035, clips=False)
    tube([f.at(5.82, -.0, .041), (5.82, -.17, .20), (5.82, -.19, .045), (5.82, -1.95, .045), (6.5, -1.95, .045)], .035, STEEL(), 16)
    frame((-.1, -1.75, .1), (W + 2.0, 3.4, T + 2.25), az=21, pitch=17, lens=62, fill=.97)
    EXPOSURE['v'] = -.4


if __name__ == '__main__':
    from runner import run
    run(globals())
