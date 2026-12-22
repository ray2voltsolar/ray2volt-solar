"""Power plants, worksites and care. `./r3d.sh power.py solarfarm`"""
from homes import far_houses
from lib import *
from mathutils import noise as mn


# ── helpers ───────────────────────────────────────────────────────────────────
def merged(key, build):
    """Run build(), join everything it made into one mesh and return that mesh, ready to instance."""
    if key in MESHES:
        return MESHES[key]
    before = set(D.objects)
    build()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    V, F, UV, MI, SM, mats = [], [], [], [], [], []
    new = [o for o in D.objects if o not in before]
    for o in new:
        if o.type not in ('MESH', 'CURVE', 'FONT'):
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        k, M = len(V), e.matrix_world
        V += [tuple(M @ v.co) for v in me.vertices]
        ul = me.uv_layers.active
        slot = []
        for m in o.data.materials:
            if m not in mats:
                mats.append(m)
            slot.append(mats.index(m))
        for p in me.polygons:
            F.append(tuple(k + i for i in p.vertices))
            MI.append(slot[p.material_index] if slot else 0)
            SM.append(p.use_smooth)
            UV += [tuple(ul.data[i].uv) if ul else (0, 0) for i in p.loop_indices]
        e.to_mesh_clear()
    for o in new:
        D.objects.remove(o)
    me = mesh(key, V, F, mats, UV)
    me.polygons.foreach_set('material_index', MI)
    me.polygons.foreach_set('use_smooth', SM)
    MESHES[key] = me
    return me


def hazed(k, col, far=2600, air='#B9C6CF', top=.85):
    """Blend a colour towards the air with distance from the camera."""
    cd = k.n('ShaderNodeCameraData')
    r = k.n('ShaderNodeMapRange')
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 60, far
    r.inputs['To Max'].default_value = top
    k.link(cd.outputs['View Distance'], r.inputs['Value'])
    m = k.n('ShaderNodeMix', data_type='RGBA')
    k.link(r.outputs[0], m.inputs[0])
    k.link(col, m.inputs[6])
    m.inputs[7].default_value = hexlin(air)
    k.link(m.outputs[2], k.p.inputs['Base Color'])


def land(z=-.03):
    """Dry open ground with patches of grass, running to the horizon."""
    def go():
        k = Nodes('land')
        a, b = k.noise(.035, 8, .62), k.noise(1.6, 10, .75)
        m = k.n('ShaderNodeMath', operation='MULTIPLY_ADD')
        k.link(b, m.inputs[0])
        m.inputs[1].default_value = .4
        h = k.n('ShaderNodeMath', operation='MULTIPLY')
        k.link(a, h.inputs[0])
        h.inputs[1].default_value = .62
        k.link(h.outputs[0], m.inputs[2])
        hazed(k, k.ramp(m.outputs[0], [(.36, '#8C7855'), (.44, '#7A704C'), (.52, '#5F6340'), (.64, '#48522E')]), 2200, '#93A2A4', .5)
        k.set(Roughness=1)
        k.bump(k.noise(7, 8, .8), .5, .05)
        return k.m
    plane(-5000, -500, 5000, 5000, z, mat('land', go))


def gravel():
    def go():
        k = Nodes('gravel')
        m = k.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        m.inputs[0].default_value = .7
        k.link(k.ramp(k.noise(.35, 8, .7), [(.3, '#A2937D'), (.7, '#C2B59F')]), m.inputs[6])
        k.link(k.ramp(k.noise(26, 4, .8), [(.3, .55), (.6, 1.0)]), m.inputs[7])
        k.link(m.outputs[2], k.p.inputs['Base Color'])
        k.set(Roughness=1)
        k.bump(k.noise(26, 4, .8), .5, .03)
        return k.m
    return mat('gravel', go)


def ridges(y=1500, h=150, seed=4, x0=-3200, x1=3200):
    """The long, flat-topped Seshachalam ridge: scrub slopes, a paler band of rock near the crest."""
    def go():
        k = Nodes('ridge')
        s = k.n('ShaderNodeSeparateXYZ')
        k.link(k.coord('World'), s.inputs[0])
        z = k.n('ShaderNodeMath', operation='MULTIPLY_ADD')
        k.link(s.outputs[2], z.inputs[0])
        z.inputs[1].default_value = .75 / h
        n = k.n('ShaderNodeMath', operation='MULTIPLY')
        k.link(k.noise(.012, 9, .7), n.inputs[0])
        n.inputs[1].default_value = .5
        k.link(n.outputs[0], z.inputs[2])
        rock = k.ramp(z.outputs[0], [(.3, '#46532F'), (.62, '#565B3A'), (.84, '#7D6A50'), (1.0, '#4C5835')])
        scrub = k.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        scrub.inputs[0].default_value = .85
        k.link(rock, scrub.inputs[6])
        k.link(k.ramp(k.noise(.045, 10, .78), [(.38, .35), (.62, 1.0)]), scrub.inputs[7])
        hazed(k, scrub.outputs[2], 4400, '#8AA3B8', .9)
        k.bump(k.noise(.03, 9, .75), 1, 14)
        k.set(Roughness=1)
        return k.m
    N, M = 260, 34
    V, F = [], []
    for j in range(M + 1):
        for i in range(N + 1):
            x, d = x0 + (x1 - x0) * i / N, 1500 * j / M
            crest = .62 + .38 * mn.noise(Vector((x / 900, seed, 0))) + .1 * mn.noise(Vector((x / 260, seed + 5, 0)))
            spur = 230 * mn.noise(Vector((x / 210, 1.7, seed))) + 90 * mn.noise(Vector((x / 80, 9.1, seed)))
            t = max(0, min(1, (d + spur) / 620))
            t = t * t * (3 - 2 * t)
            t = t * .72 + (.28 if t > .8 else .28 * max(0, (t - .62) / .18))
            t *= min(1, d / 260)
            z = h * crest * t + 9 * t * mn.noise(Vector((x / 60, d / 60, seed)))
            V.append((x, y + d, max(z, -1) - 1))
    for j in range(M):
        for i in range(N):
            a = j * (N + 1) + i
            F.append((a, a + 1, a + N + 2, a + N + 1))
    obj(mesh('ridge', V, F, mat('ridge', go), smooth=True))


def scatter(n, x0, x1, y0, y1, kinds=('neem', 'mango', 'neem', 'bush'), s=(.8, 1.4), avoid=()):
    """Trees kept apart from each other and out of the given rectangles."""
    pts = []
    for _ in range(n * 12):
        if len(pts) >= n:
            break
        x, y = random.uniform(x0, x1), random.uniform(y0, y1)
        if any(a < x < c and b < y < d for a, b, c, d in avoid) or any((x - p) ** 2 + (y - q) ** 2 < 30 for p, q in pts):
            continue
        pts.append((x, y))
        k = random.choice(kinds)
        tree(x, y, k, random.uniform(*s) * (1.6 if k == 'bush' else 1))


def belt(y0, y1, x0, x1, n):
    """Scrub and trees thinning out towards the hills."""
    for _ in range(n):
        y = y0 + (y1 - y0) * random.random() ** 1.5
        k = random.choice(('neem', 'mango', 'neem', 'mango', 'bush', 'palm'))
        tree(random.uniform(x0, x1), y, k, random.uniform(.9, 1.7) * (2.6 if k == 'bush' else 1))


def table_mesh(cols=14, high=2, tilt=14, front=.7):
    """One ground-mounted table of modules on driven posts."""
    def build():
        g = GALV()
        ux, uy, uz, W, L = modules((0, 0, front), cols, high, tilt)
        o = Vector((0, 0, front))
        for q in (.1, .4, .6, .9):
            s = o + uy * (L * q) - uz * .05
            bar(s, s + ux * W, .05, g, .08)
        for i in range(5):
            u = .8 + (W - 1.6) * i / 4
            a, b = o + ux * u + uy * L * .06 - uz * .13, o + ux * u + uy * L * .94 - uz * .13
            bar(a, b, .06, g, .1)
            for q in (.2, .78):
                t = a.lerp(b, q)
                bar((t.x, t.y, -.3), t, .1, g)
            m = a.lerp(b, .5)
            f = a.lerp(b, .78)
            bar((f.x, f.y, .35), m, .05, g)
    return merged('table%d' % cols, build)


def fence(pts, h=2.1, step=3.0):
    """Chain-link on galvanised posts with an outrigger of barbed wire."""
    def go():
        k = Nodes('link')
        k.set(Base_Color=hexlin('#B4B9BC'), Roughness=.4, Metallic=.8)
        w = []
        s = k.n('ShaderNodeSeparateXYZ')
        k.link(k.coord('UV'), s.inputs[0])
        for op in ('ADD', 'SUBTRACT'):
            a = k.n('ShaderNodeMath', operation=op)
            k.link(s.outputs[0], a.inputs[0]), k.link(s.outputs[1], a.inputs[1])
            f = k.n('ShaderNodeMath', operation='PINGPONG')
            k.link(a.outputs[0], f.inputs[0])
            f.inputs[1].default_value = .06
            c = k.n('ShaderNodeMath', operation='LESS_THAN')
            k.link(f.outputs[0], c.inputs[0])
            c.inputs[1].default_value = .006
            w.append(c)
        x = k.n('ShaderNodeMath', operation='MAXIMUM')
        k.link(w[0].outputs[0], x.inputs[0]), k.link(w[1].outputs[0], x.inputs[1])
        k.link(x.outputs[0], k.p.inputs['Alpha'])
        return k.m
    net, g = mat('chainlink', go), GALV()
    for a, b in zip(pts, pts[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        up = Vector((0, 0, h))
        obj(mesh('net', [tuple(a), tuple(b), tuple(b + up), tuple(a + up)], [(0, 1, 2, 3)], net, [(0, 0), (L, 0), (L, h), (0, h)]))
        for i in range(int(L / step) + 1):
            p = a + (b - a) * min(1, i * step / L)
            bar(p, p + Vector((0, 0, h + .1)), .06, g)
            bar(p + Vector((0, 0, h + .08)), p + Vector((.25, 0, h + .4)), .04, g)
        for z in (.05, h):
            bar(a + Vector((0, 0, z)), b + Vector((0, 0, z)), .03, g)
        for i in range(3):
            q = Vector((.08 + i * .08, 0, h + .18 + i * .1))
            bar(a + q, b + q, .012, g)


def pylon_mesh(H=30):
    """A four-legged lattice transmission tower with three cross-arms."""
    def build():
        g = plain('#8F969A', .5, .6)
        hw = lambda z: 2.7 - 2.0 * min(1, z / (H * .62)) if z < H * .62 else .7 - .25 * (z / H - .62) / .38
        zs = [0, H * .17, H * .31, H * .43, H * .53, H * .62, H * .69, H * .76, H * .83, H * .9, H]
        c = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for a, b in zip(zs, zs[1:]):
            p, q = hw(a), hw(b)
            for i in range(4):
                (x, y), (u, v) = c[i], c[(i + 1) % 4]
                bar((x * p, y * p, a), (x * q, y * q, b), .16, g)
                bar((x * p, y * p, a), (u * q, v * q, b), .08, g)
                bar((u * p, v * p, a), (x * q, y * q, b), .08, g)
                bar((x * q, y * q, b), (u * q, v * q, b), .08, g)
        for z, r in ((H * .69, 4.4), (H * .8, 3.8), (H * .9, 3.2)):
            for s in (-1, 1):
                t = (s * r, 0, z + .1)
                for y in (-.6, .6):
                    bar((s * .5, y, z), t, .1, g), bar((s * .5, y, z + 1.3), t, .1, g)
                lathe([(.03, 0), *[(.13 if i % 2 else .07, i * .13) for i in range(1, 12)], (.03, 1.6)], plain('#5D4A40', .3), 8, (s * r, 0, z - 1.55))
        for x, y in c:
            box(x * 2.7 - .5, y * 2.7 - .5, -.2, 1, 1, .5, concrete(), 0)
    return merged('pylon', build)


def pylon(x, y, rot=0, s=1.0, H=30):
    """Stand a tower at (x, y) and return the points its wires hang from."""
    obj(pylon_mesh(H), (x, y, 0), (0, 0, rot), s)
    c, q = math.cos(rot), math.sin(rot)
    return [(x + c * a * r * s, y + q * a * r * s, (z - 1.5) * s) for z, r in ((H * .69, 4.4), (H * .8, 3.8), (H * .9, 3.2)) for a in (-1, 1)] + [(x, y, H * s)]


def wires(a, b, sag=3, r=.035):
    for p, q in zip(a, b):
        sagline(p, q, sag, r, plain('#3A3D40', .5, .4), 18)


def inverter(f, u, v, w=.62, h=.72, lit=False):
    """A white string inverter on a Face, with its screen, vents and cable glands."""
    f.box(u, v, w, h, .05, .24, plain('#E3E5E5', .35, coat=.4), .03)
    f.box(u + .05, v + .02, w - .1, h - .04, .02, .03, GALV(), 0)
    f.box(u + w * .3, v + h * .62, w * .4, h * .17, .291, .005, glow('#CFE4E6', 1.6) if lit else plain('#15191C', .12), 0)
    for i in range(3):
        f.box(u + w * (.36 + .1 * i), v + h * .53, .022, .022, .291, .004, plain('#4A9A68' if i == 0 else '#8A8F93', .4), 0)
    for i in range(6):
        f.box(u + w * .12, v + h * (.1 + i * .05), w * .76, .012, .29, .004, plain('#A9ADB0', .5), 0)
    for i in range(5):
        x = u + w * (.15 + .17 * i)
        a, b = Vector(f.at(x, v + .01, .16)), Vector(f.at(x, v - .16, .12))
        tube([tuple(a), tuple(b), f.at(x, v - .3, .04)], .012, BLACK(), 8, bez=True)


def panel_board(f, u, v, w=.5, h=.65, d=.2):
    """A plain grey switch box."""
    f.box(u, v, w, h, .02, d, plain('#C3C7C8', .5), .012)
    f.box(u + .03, v + .03, w - .06, h - .06, .02 + d, .008, plain('#CDD0D1', .45), .003)
    f.box(u + w - .1, v + h * .45, .025, .09, .03 + d, .02, BLACK(), .004)


def helmet(x, y, z, rot=0, color='#ECECE8', tilt=0):
    """A white safety helmet: shell, centre ridge and peak."""
    def build():
        m = plain(color, .28, coat=.6)
        o = lathe([(.128, 0), (.13, .03), (.124, .07), (.108, .105), (.08, .132), (.045, .147), (.002, .152)], m, 40)
        o.scale = (1.16, 1, 1)
        b = lathe([(.128, .002), (.147, -.004), (.147, .003), (.128, .012)], m, 40)
        b.scale = (1.16, 1, 1)
        pk = lathe([(.02, 0), (.118, -.006), (.118, .003), (.02, .012)], m, 32, (.082, 0, .004), (0, .1, 0))
        pk.scale = (1.0, .92, 1)
        for y0 in (-.026, 0, .026):
            tube([(.15 * math.cos(a) * .985, y0, .155 * math.sin(a) + .001) for a in [math.pi * (i + 1) / 16 for i in range(15)]], .007, m, 8)
        lathe([(.12, -.001), (.119, .012)], plain('#33363A', .8), 32).scale = (1.16, 1, 1)
    return obj(merged('helmet' + color, build), (x, y, z), (tilt, 0, rot))


def glove(x, y, z, rot=0, color='#8D8E88'):
    """One work glove lying flat."""
    def build():
        a, b = plain(color, .95), plain('#43484B', .7)
        bevel(box(-.05, -.09, 0, .1, .11, .03, a, 0), .014, 4)
        for i, (u, l) in enumerate(((-.037, .072), (-.013, .085), (.012, .08), (.036, .062))):
            tube([(u, .01, .016), (u * 1.25, .01 + l * .5, .02), (u * 1.45, .01 + l, .013)], .0125, a, 12, bez=True)
        tube([(.04, -.06, .015), (.075, -.025, .02), (.088, .015, .013)], .0135, a, 12, bez=True)
        bevel(box(-.048, -.15, 0, .096, .065, .028, b, 0), .012, 3)
    return obj(merged('glove' + color, build), (x, y, z), (0, 0, rot), 1.12)


def drill(x, y, z, rot=0):
    """A cordless drill lying on its side."""
    def build():
        a, b = plain('#3F4A50', .5), plain('#1B1C1E', .6)
        lathe([(.02, 0), (.031, .01), (.034, .06), (.034, .13), (.028, .15), (.027, .17)], a, 24, (-.08, 0, .036), (0, math.pi / 2, 0))
        lathe([(.024, 0), (.024, .03), (.013, .055), (.004, .058), (.003, .13), (.001, .131)], plain('#55595C', .35, .7), 16, (.09, 0, .036), (0, math.pi / 2, 0))
        bevel(bar((-.035, -.02, .036), (-.055, -.15, .036), .04, b, .034), .01, 3)
        bevel(box(-.105, -.205, .003, .105, .055, .066, a, 0), .01, 3)
        bevel(box(-.095, -.155, .008, .08, .02, .056, b, 0), .006, 2)
    return obj(merged('drill', build), (x, y, z), (0, 0, rot), 1.1)


def tool_case(x, y, z, rot=0, w=.56, d=.36, h=.26, color='#2E3235'):
    """A lidded tool case with latches and a handle."""
    def build():
        m, e = plain(color, .55), plain('#8C9195', .4, .5)
        bevel(box(-w / 2, -d / 2, 0, w, d, h * .66, m, 0), .018, 3)
        bevel(box(-w / 2 - .006, -d / 2 - .006, h * .67, w + .012, d + .012, h * .33, m, 0), .02, 3)
        for s in (-.3, .3):
            box(s * w - .03, -d / 2 - .02, h * .5, .06, .016, .085, e, .004)
        tube([(-.09, 0, h - .002), (-.08, 0, h + .035), (.08, 0, h + .035), (.09, 0, h - .002)], .011, BLACK(), 8)
    return obj(merged('case%s%s%s' % (w, h, color), build), (x, y, z), (0, 0, rot))


def spanner(x, y, z, rot=0, L=.24):
    m = plain('#A3A8AC', .3, .95)
    c, s = math.cos(rot), math.sin(rot)
    bar((x, y, z + .006), (x + c * L, y + s * L, z + .006), .02, m, .008)
    for k in (0, L):
        lathe([(.012, 0), (.024, 0), (.024, .01), (.012, .01)], m, 16, (x + c * k, y + s * k, z + .002))


def coil(x, y, z, R, r, turns, m, seed=1, tail=()):
    """Hose or cable lying in loose loops, with an optional tail."""
    rnd = random.Random(seed)
    pts = []
    N = 14
    ph = [rnd.uniform(-1, 1) for _ in range(turns + 2)]
    for i in range(turns * N):
        t = i / N
        k = int(t)
        q = ph[k] * (1 - t + k) + ph[k + 1] * (t - k)
        a = 2 * math.pi * t
        rr = R * (1 + .07 * q)
        pts.append((x + rr * math.cos(a) + .04 * q, y + rr * math.sin(a), z + r + 1.7 * r * (t * .75)))
    return tube(pts + list(tail), r, m, 10, bez=True)


def reel(x, y, z, rot=0, R=.36, W=.42):
    """A cable drum standing on its flanges, wound with black DC cable."""
    def build():
        w, k = plain('#A98F6C', .8), BLACK()
        for s in (-W / 2, W / 2 - .03):
            lathe([(.04, 0), (R, 0), (R, .03), (.04, .03)], w, 40, (0, s + .03, R), (math.pi / 2, 0, 0))
        lathe([(.16, 0), (.16, W)], w, 24, (0, W / 2, R), (math.pi / 2, 0, 0))
        n = 18
        p = [(.16, .035)]
        for i in range(n):
            a = .035 + (W - .07) * i / n
            q = (W - .07) / n
            p += [(R * .74, a + .001), (R * .77, a + q * .5), (R * .74, a + q - .001)]
        lathe(p + [(.16, W - .035)], k, 40, (0, W / 2, R), (math.pi / 2, 0, 0))
    return obj(merged('reel', build), (x, y, z), (0, 0, rot))


def pallet(x, y, z, n=6, rot=0):
    """Modules stacked flat on a wooden pallet, with card corners."""
    root = link(D.objects.new('pal', None))
    ps, w = [], plain('#B0946C', .85)
    for i in range(9):
        ps.append(box(-1.15 + i * .268, -.56, .1, .16, 1.12, .022, w, .003))
    for s in (-.56, -.05, .46):
        ps.append(box(-1.15, s, 0, 2.3, .1, .1, w, .004))
    for i in range(n):
        m = link(D.objects.new('module', module_mesh()))
        m.location, m.rotation_euler = (random.uniform(-.012, .012), random.uniform(-.012, .012), .128 + i * .047), (0, 0, math.pi / 2 + random.uniform(-.006, .006))
        ps.append(m)
        if i:
            for a in (-1, 1):
                for b in (-1, 1):
                    ps.append(box(a * 1.1 - .05, b * .53 - .045, .128 + i * .047 - .015, .1, .09, .015, plain('#B59E7C', .9), 0))
    for q in ps:
        q.parent = root
    root.location, root.rotation_euler = (x, y, z), (0, 0, rot)
    return z + .128 + n * .047


def clipboard(x, y, z, rot=0):
    """A checklist on a clipboard."""
    root = link(D.objects.new('clip', None))
    ps = [box(-.12, -.165, 0, .24, .33, .006, plain('#6E5742', .6), .002), box(-.105, -.155, .007, .21, .29, .002, WHITE(), 0),
          box(-.04, .13, .008, .08, .03, .014, ALU(), .003)]
    for i in range(8):
        ps.append(box(-.07, .09 - i * .028, .0095, .15 - .02 * (i % 3), .005, .001, plain('#6C7276', .7), 0))
        ps.append(box(-.095, .087 - i * .028, .0095, .012, .012, .001, plain('#6C7276', .7), 0))
    for q in ps:
        q.parent = root
    root.location, root.rotation_euler = (x, y, z), (0, 0, rot)


def ladder(a, b, w=.42, side=(1, 0, 0)):
    """An aluminium ladder from a to b."""
    a, b, s = Vector(a), Vector(b), Vector(side) * w / 2
    m = ALU()
    bar(a - s, b - s, .035, m, .07), bar(a + s, b + s, .035, m, .07)
    n = int((b - a).length / .29)
    for i in range(1, n):
        p = a.lerp(b, i / n)
        bar(p - s, p + s, .03, m)


def van(x, y, rot=0, z=.02):
    """A plain white service van with a ladder on its roof rack; nose towards +x before rotation."""
    L, W = 4.45, 1.76
    paint = plain('#E9EAE8', .3, .05, coat=1)
    st = [(0, .44, 1.02, 1.74, .76, .68), (.04, .33, 1.05, 1.86, .84, .74), (.4, .25, 1.06, 1.93, .87, .77), (1.6, .25, 1.06, 1.95, .87, .78), (2.42, .25, 1.05, 1.94, .87, .77),
          (2.5, .25, 1.05, 1.94, .87, .77), (3.12, .25, 1.03, 1.84, .87, .74), (3.7, .25, .99, 1.1, .86, .74), (4.12, .27, .84, .92, .82, .70), (4.34, .33, .66, .71, .74, .62), (4.45, .43, .55, .59, .63, .55)]
    rings = [[(sx, -hw * .95, a), (sx, -hw, (a + b) / 2), (sx, -hw * .99, b), (sx, -hr, c - .07), (sx, -hr * .82, c), (sx, hr * .82, c), (sx, hr, c - .07), (sx, hw * .99, b), (sx, hw, (a + b) / 2), (sx, hw * .95, a)] for sx, a, b, c, hw, hr in st]
    me = loft(rings, [paint, glass_window('#0E1418')])
    for p in me.polygons:
        j, i = divmod(p.index, 10)
        if (j == 5 and i in (2, 6)) or (j == 6 and i in (2, 3, 4, 5, 6)):
            p.material_index = 1
    root, o = link(D.objects.new('van', None)), obj(me)
    s = o.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 2
    ps = [o]
    A = ps.append
    tw, hub = wheel(.33)
    for wx in (.82, L - .78):
        for sy in (-1, 1):
            for q in (tw, hub):
                A(obj(q, (wx, sy * (W / 2 - .12), .33), (math.pi / 2 * sy, 0, 0)))
            A(lathe([(.39, 0), (.39, .02)], BLACK(), 28, (wx, sy * (W / 2 - .03), .35), (math.pi / 2, 0, 0)))
    for sy in (-1, 1):
        A(box(L - .3, sy * .6 - .14, .63, .14, .28, .13, plain('#E9EEF2', .1, 0, coat=1), .03))
        A(box(-.01, sy * .7 - .06, .8, .06, .12, .34, plain('#7E2020', .25, coat=1), .02))
        A(box(3.0, sy * .95 - .07, 1.08, .1, .14, .2, BLACK(), .03))
        A(box(.5, sy * .872 - .006, .52, 2.9, .012, .05, plain('#4A4F53', .5), .004))
        for u in (1.35, 2.42):
            A(box(u, sy * .868 - .006, .5, .012, .012, .56, plain('#8F9394', .5), 0))
        A(box(2.24, sy * .876 - .01, .95, .14, .02, .03, plain('#4A4F53', .5), .004))
        A(bar((.35, sy * .66, 2.06), (2.85, sy * .66, 2.06), .035, plain('#5A6064', .4, .7)))
    for u in (.5, 1.6, 2.7):
        A(bar((u, -.72, 2.06), (u, .72, 2.06), .035, plain('#5A6064', .4, .7)))
        for sy in (-.66, .66):
            A(bar((u, sy, 1.86), (u, sy, 2.06), .035, plain('#5A6064', .4, .7)))
    A(box(L - .08, -.24, .42, .06, .48, .11, WHITE(), .005)), A(box(-.02, -.24, .62, .03, .48, .11, WHITE(), .005))
    A(box(L - .16, -.62, .28, .16, 1.24, .12, BLACK(), .03)), A(box(-.06, -.78, .34, .14, 1.56, .14, plain('#33373A', .6), .03))
    before = set(D.objects)
    ladder((.1, -.25, 2.115), (3.3, -.25, 2.115), .4, (0, 1, 0))
    tube([(.35, .35, 2.13), (2.9, .35, 2.13)], .045, plain('#B9BCBC', .5), 12)
    ps += [q for q in D.objects if q not in before]
    for q in ps:
        q.parent = root
        q.matrix_basis = Matrix.Translation((-L / 2, 0, 0)) @ q.matrix_basis
    root.location, root.rotation_euler = (x, y, z), (0, 0, rot)
    return root


def yard(x0, y0, x1, y1, z=.01):
    plane(x0, y0, x1, y1, z, tiles_floor('#B4ADA1', .5))


def town(y, x0, x1, rows=3, seed=5):
    """Quiet, plain neighbours with trees between them."""
    rnd = random.Random(seed)
    spots = []
    for r in range(rows):
        x = x0 + rnd.uniform(0, 8)
        while x < x1:
            w, d = rnd.uniform(8, 13), rnd.uniform(8, 11)
            spots.append((x, y + r * 17 + rnd.uniform(0, 3), w, d, rnd.choice((1, 1, 2, 2))))
            x += w + rnd.uniform(4, 12)
    far_houses(spots)
    scatter(26 * rows, x0 - 10, x1 + 10, y - 5, y + rows * 17 + 10, ('neem', 'mango', 'neem', 'palm'), (.8, 1.25), [(a - 3, b - 3, a + w + 3, b + d + 3) for a, b, w, d, _ in spots])


def scaffold(o, ux, uy, uz, W, L, z, rows, bay=2.6, legs=2):
    """A bare galvanised frame for a module plane of W x L whose low corner is o."""
    g = GALV()
    for k in range(rows):
        for q in (.22, .78):
            s = o + uy * ((k + q) * (PL + .022)) - uz * .045
            bar(s - ux * .08, s + ux * (W + .08), .05, g, .06)
    n = max(1, round((W - .5) / bay))
    for i in range(n + 1):
        u = .25 + (W - .5) * i / n
        a, b = o + ux * u + uy * .1 - uz * .11, o + ux * u + uy * (L - .1) - uz * .11
        bar(a, b, .06, g, .08)
        ts = [a.lerp(b, .08 + .84 * j / (legs - 1)) for j in range(legs)]
        for t in ts:
            f = Vector((t.x, t.y, z))
            bar(f, t, .07, g)
            box(f.x - .16, f.y - .16, z, .32, .32, .2, concrete(), .01)
            box(f.x - .09, f.y - .09, z + .2, .18, .18, .012, g, 0)
        if i in (0, n):
            for p, q in zip(ts, ts[1:]):
                bar((p.x, p.y, z + .4), q - Vector((0, 0, .15)), .035, g)


# ── scenes ────────────────────────────────────────────────────────────────────
def station(x, y):
    """An inverter kiosk and a transformer on one plinth, inside a gravel pad."""
    plane(x - 1.6, y - 2.2, x + 8.6, y + 5.0, .015, gravel())
    box(x, y, 0, 7.4, 2.9, .35, concrete('#B9B5AB', '#97928A'))
    w = plaster('#E4E2DB', .3)
    box(x + .2, y + .2, .35, 3.6, 2.5, 2.5, w, .02), box(x + .05, y + .05, 2.85, 3.9, 2.8, .14, plain('#B5BABC', .5, .3), .02)
    f = Face((x + .2, y + .2, .35), (1, 0), 3.6, 2.5)
    g = plain('#9BA3A6', .5, .2)
    for u in (.2, 1.3, 2.4):
        f.box(u, .08, .98, 2.05, 0, .04, g, .008)
        for i in range(8):
            f.box(u + .14, 1.2 + i * .08, .7, .035, .04, .015, plain('#737B7F', .5), 0)
        f.box(u + .84, .95, .04, .2, .04, .03, BLACK(), .004)
    m = plain('#7F898D', .45, .2)
    tx, ty = x + 4.9, y + .75
    box(tx, ty, .5, 1.7, 1.2, 1.45, m, .04)
    for i in range(11):
        box(tx + .06 + i * .15, ty - .32, .7, .04, 1.84, 1.05, m, 0)
    box(tx + .1, ty + .1, 1.95, 1.5, 1.0, .06, m)
    lathe([(.17, 0), (.17, 1.0)], m, 20, (tx + .2, ty + .95, 2.35), (0, math.pi / 2, 0))
    for i in range(3):
        lathe([(.05, 0), *[(.11 if j % 2 else .07, j * .06) for j in range(1, 9)], (.03, .56)], plain('#6E4532', .3), 14, (tx + .35 + i * .5, ty + .35, 2.0))


def field(xr, ys, n, tilt=14, skip=lambda x, y: False):
    """Rows of tables going left from xr, a gap every fourth table."""
    t = table_mesh(14, 2, tilt)
    w = 14 * (PW + .022)
    for y in ys:
        for k in range(n):
            x = xr - (k + 1) * (w + .5) - (k // 4) * 4.2
            if not skip(x, y):
                obj(t, (x, y, 0))


def sc_solarfarm():
    land()
    ys = [-20 + i * 7.6 for i in range(30)]
    road_y = ys[8]
    ys = [y for y in ys if y != road_y]
    field(9, ys, 14, 14, lambda x, y: x > -10 and 8 < y < 20)
    station(-3.5, 12.6)
    g = gravel()
    plane(10.2, -60, 14.6, 215, .0, g), plane(-240, road_y - .4, 10.2, road_y + 4.0, .0, g)
    for i in range(4):
        plane(9 - (i + 1) * 4 * 16.63 - 4.6 - i * 4.2, -60, 9 - (i + 1) * 4 * 16.63 - .6 - i * 4.2, 212, -.01, g)
    fence([(17, -45), (17, 218)])
    scatter(26, 21, 60, 5, 215, ('neem', 'bush', 'mango', 'bush'), (.7, 1.3))
    belt(232, 1150, -760, 420, 1300)
    tufts(6, -20, 24, 60, 2600, [(9.9, -90, 14.8, 90)], 1.5)
    ridges(1300, 118)
    anchor('panels', -8, 8, 1.6)
    world(elev=24, azim=236)
    camera((0, 20, 1), 60, 20, 14, 35)


def sc_openaccess():
    land()
    ys = [-16 + i * 7.6 for i in range(13)]
    field(38, ys, 8, 14)
    g = gravel()
    plane(-125, 83, 60, 87.5, .0, g)
    f, L = shed(-150, 262, 74, 30, 13, 7, doors=((8, 5, 5), (34, 5, 5), (58, 5, 5)))
    shed(-70, 270, 34, 24, 9, 7, doors=((14, 5, 5),))
    block(-182, 262, 24, 14, 3, m=plaster('#E4E1D9', .3))
    lathe([(1.5, 0), (1.0, 34)], concrete('#CFCBC2', '#AAA59B'), 20, (-62, 306, 0))
    for i in range(3):
        lathe([(3.4, 0), (3.4, 13), (.4, 15.5)], plain('#C6CBCD', .4, .5), 28, (-26 + i * 8.2, 280, 0))
    plane(-190, 244, 10, 304, .0, concrete('#B7B0A2', '#958D7F'))
    a = [pylon(8, 101, .5), pylon(-32, 172, .5), pylon(-68, 243, .4, .95)]
    for p, q in zip(a, a[1:]):
        wires(p, q, 2.6, .05)
    station(12, 91)
    for i in range(3):
        sagline((17.25 + i * .5, 92, 2.6), a[0][i * 2 + 1], .8, .03)
    scatter(130, -330, 120, 104, 240, ('neem', 'bush', 'mango', 'bush', 'palm'), (.8, 1.4), [(-90, 98, 48, 172), (-190, 215, 12, 250)])
    belt(318, 1300, -900, 420, 1200)
    ridges(1500, 125, 6)
    anchor('panels', 0, 10, 1.6), anchor('grid', -32, 172, 22), anchor('factory', -100, 262, 10)
    world(elev=34, azim=236)
    camera((-2, 26, 3), 58, 24, 11, 35)


def sc_investor():
    plane(-900, -400, 900, 900, -.03, grass_ground())
    W, Dp = 37, 23
    T = block(0, 0, W, Dp, 2, 3.6, ribbon=True, bay=3.7, win=(2.6, 1.7), chajja=False, m=plaster('#E8E5DD', .25))
    rack_rows(1.6, 1.7, T, 21, 3, 6.5, 13, 2, .45)
    k = plain('#C2C5C4', .7, .2)
    for a in ((1.4, 6.75, 25.6, .7), (1.4, 13.25, 25.6, .7), (26.6, 1.2, .8, 15.0)):
        x, y, w, d = a
        box(x, y, T + .08, w, d, .035, k, 0)
        n = int(max(w, d) / 1.2)
        for i in range(n + 1):
            if w > d:
                box(x + (w - .1) * i / n, y, T, .1, d, .078, BLACK(), 0)
            else:
                box(x, y + (d - .1) * i / n, T, w, .1, .078, BLACK(), 0)
    hx, hy = 28.0, 15.4
    c = plaster('#DFDACF', .3)
    box(hx, hy, T, 8.2, 6.6, 3.1, c, 0), box(hx - .25, hy - .9, T + 3.1, 8.7, 7.7, .16, concrete('#D3CFC6', '#B3AEA3'))
    f = Face((hx, hy, T), (1, 0), 8.2, 3.1)
    f.box(1.0, 1.2, 1.4, 1.0, -.06, .03, glass_window(), 0), f.box(3.4, 1.2, 1.4, 1.0, -.06, .03, glass_window(), 0)
    # the inverter row on its own frame, under a small sunshade
    g, ix, iy = GALV(), 28.4, 2.6
    for i in range(4):
        x = ix + i * 2.15
        bar((x, iy, T), (x, iy, T + 2.25), .08, g), bar((x, iy + 1.1, T), (x, iy, T + 1.7), .05, g)
        box(x - .2, iy - .2, T, .4, .4, .16, concrete(), .01)
    for z in (.75, 1.45):
        bar((ix - .1, iy - .05, T + z), (ix + 6.55, iy - .05, T + z), .06, g)
    sh = quad([(ix - .3, iy - .75, T + 2.2), (ix + 6.75, iy - .75, T + 2.2), (ix + 6.75, iy + .55, T + 2.42), (ix - .3, iy + .55, T + 2.42)], plain('#C6CACB', .5, .3))
    sh.modifiers.new('s', 'SOLIDIFY').thickness = .04
    q = Face((ix, iy - .1, T), (1, 0), 6.5, 2.2)
    for i in range(4):
        inverter(q, .12 + i * 1.22, .72, 1.02, .84)
    panel_board(q, 5.15, .5, 1.1, 1.35, .32)
    box(ix, iy - .3, T + .02, 6.45, .16, .08, g, 0)
    f.box(6.5, 0, 1.05, 2.15, 0, .04, plain('#6B7174', .5, .3), .01), f.box(7.35, 1.0, .1, .05, .04, .04, ALU(), .01)
    for i in range(2):
        for j in range(2):
            ac_cube(29.6 + i * 2.9, 8.0 + j * 3.2, T, 1.5, 1.1, 1.7)
    water_tank(32.4, 19.2, T + 3.26, .8, 1.5)
    plane(-9, -9, W + 9, Dp + 8, .0, tiles_floor('#B5AEA2', .5))
    road(-24, -15)
    compound_wall([(-9, Dp + 8), (-9, -9), (8, -9)], 1.5), compound_wall([(16, -9), (W + 9, -9), (W + 9, Dp + 8)], 1.5), compound_wall([(W + 9, Dp + 8), (-9, Dp + 8)], 1.5)
    for i, col in enumerate(('#C9CDD0', '#E4E4E1', '#8E9498', '#D8DADB')):
        car(-5.5, 1 + i * 3.4, 0, col, 'saloon' if i % 2 else 'hatch')
        car(W + 5.6, 3 + i * 3.4, math.pi, col, 'hatch' if i % 2 else 'saloon')
    town(38, -75, 85, 4)
    town(-2, -75, -20, 2, 9), town(2, 56, 100, 2, 3)
    ridges(1100, 90)
    anchor('panels', 12, 4, T + 1), anchor('walkway', 27, 5, T + .1), anchor('inverters', ix + 2.4, iy - .4, T + 1.2)
    anchor('chillers', 31.5, 9, T + 1.8), anchor('panels-back', 12, 17, T + 1.2), anchor('meter-panel', ix + 5.7, iy - .45, T + 1.3), anchor('host', 20, 0, T - 2)
    world(elev=36, azim=236)
    frame((5, 0, T - .6), (W, Dp - 4, T + 1.6), az=27, pitch=27, lens=50, fill=1.06, up=0)


def sc_money():
    Z = 9.0
    plane(-900, -400, 900, 900, -.03, grass_ground())
    a = plaster('#E6E0D4', .35)
    box(-14, -5, 0, 28, 19, Z, a, 0)
    plane(-14, -5, 14, 14, Z + .005, concrete('#B9B4AA', '#8E887D'))
    parapet(-14, -5, 28, 19, Z, .95, a, concrete('#CFCAC0', '#AAA498'))
    for r in range(2):
        c = raised_array(-11.5, -.7 + r * 6.2, Z, 15, 2, 15, .75, 2.6)
        if r == 0:
            anchor('panels', c[0] - 1, c[1], c[2])
    # a galvanised stand with the inverter and an energy meter
    g = GALV()
    sx, sy, h = -.8, -1.9, .42
    for x in (sx, sx + 1.55):
        bar((x, sy, Z), (x, sy, Z + 1.78 + h), .05, g)
        box(x - .12, sy - .12, Z, .24, .24, .1, concrete(), .01)
    for z in (.82, 1.62):
        bar((sx - .06, sy - .04, Z + z + h), (sx + 1.61, sy - .04, Z + z + h), .042, g)
    f = Face((sx, sy - .06, Z + h), (1, 0), 1.6, 1.8)
    f.box(.06, .92, .7, .8, .03, .24, plain('#E3E5E5', .35, coat=.4), .035)
    f.box(.14, 1.33, .54, .29, .272, .004, plain('#1A1D20', .25, coat=.6), .0)
    f.box(.17, 1.355, .48, .24, .277, .002, glow('#B9D7DA', 1.5), 0)
    d = plain('#10202A', .5)
    text('4.86', .135, d, f.at(.36, 1.505, .2805), depth=.0004), text('kW', .055, d, f.at(.585, 1.49, .2805), depth=.0004)
    for i, q in enumerate((.12, .22, .36, .5, .66, .8, .92, 1, .96, .84, .7, .52, .34)):
        f.box(.2 + i * .033, 1.37, .023, .062 * q, .2805, .0006, d, 0)
    for i in range(3):
        f.box(.36 + .05 * i, 1.27, .02, .02, .272, .004, plain('#4A9A68' if i == 0 else '#8A8F93', .4), 0)
    for i in range(6):
        f.box(.16, .98 + i * .038, .5, .011, .27, .004, plain('#A9ADB0', .5), 0)
    m = plain('#D9DBD9', .4, coat=.3)
    f.box(.98, 1.02, .4, .6, .03, .15, m, .03), f.box(1.02, 1.3, .32, .25, .182, .004, plain('#23282B', .25, coat=.6), 0)
    f.box(1.045, 1.36, .27, .13, .187, .002, glow('#B7CFB4', 1.3), 0)
    text('04827.6', .062, d, f.at(1.165, 1.427, .1895), depth=.0004), text('kWh', .028, d, f.at(1.285, 1.415, .1895), depth=.0004)
    f.box(1.1, 1.17, .16, .05, .182, .004, WHITE(), 0)
    for u in (.2, .33, .46, .59):
        tube([f.at(u, .93, .15), f.at(u, .72, .14), f.at(u, .06 - h, .05)], .012, BLACK(), 8, bez=True)
    tube([f.at(.68, .93, .15), f.at(.75, .72, .12), f.at(1.1, .72, .12), f.at(1.18, 1.03, .1)], .014, BLACK(), 8, bez=True)
    anchor('inverter', *f.at(.4, 1.48, .3)), anchor('meter', *f.at(1.18, 1.42, .2))
    town(30, -90, 90, 4), ridges(1000, 95)
    world(elev=7, azim=248, haze=2.2, size=1.5)
    l = D.lights.new('gold', 'SUN')
    l.energy, l.color, l.angle = 1.6, hexlin('#FFA85C')[:3], .02
    link(D.objects.new('gold', l)).rotation_euler = Vector((math.sin(math.radians(248)), math.cos(math.radians(248)), math.tan(math.radians(9)))).to_track_quat('Z', 'Y').to_euler()
    EXPOSURE['v'] = .45
    camera((-1.16, -.36, Z + 1.54), 5, 14, 17, 34, fstop=9)


def worksite(W, Dp, T, m=None):
    """The roof deck shared by the two worksites. Returns the height to stand things on."""
    a = m or plaster('#E8E3D9', .3)
    ch = concrete('#D3CFC6', '#B3AEA3')
    box(-.25, -.25, T - .2, W + .5, Dp + .5, .2, ch, .015)
    plane(0, 0, W, Dp, T + .006, concrete('#BDB8AE', '#938D82'))
    parapet(0, 0, W, Dp, T, .75, a, ch, .16)


def house_walls(W, Dp, H, chajja=True):
    a, ch, fr = plaster('#E8E3D9', .3), concrete('#D3CFC6', '#B3AEA3'), plain('#33373B', .4, .4)
    for f, w in ((Face((0, 0), (1, 0), W, H), W), (Face((W, 0), (0, 1), Dp, H), Dp), (Face((0, Dp), (0, -1), Dp, H), Dp), (Face((W, Dp), (-1, 0), W, H), W)):
        n = int(w / 3)
        hs = [(w * (i + .5) / n - .8, H - 3.2 * (k + 1) + 1.0, 1.6, 1.4) for i in range(n) for k in range(int(H / 3.2))]
        wall(f, hs, a)
        for h in hs:
            window(f, *h, fr, sill=ch, chajja=ch if chajja else None)


def sc_install():
    plane(-900, -400, 900, 900, -.03, grass_ground())
    W, Dp, T = 15.5, 12.5, 6.6
    house_walls(W, Dp, T - .2), worksite(W, Dp, T)
    cols, rows, tilt, fr = 11, 2, 13, 1.05
    o = Vector((.9, 4.9, T + fr))
    t = math.radians(tilt)
    ux, uy = Vector((1, 0, 0)), Vector((0, math.cos(t), math.sin(t)))
    uz = ux.cross(uy)
    PWt, PLt = cols * (PW + .022) - .022, rows * (PL + .022) - .022
    scaffold(o, ux, uy, uz, PWt, PLt, T, rows, 2.5)
    modules(tuple(o), 6, 1, tilt), modules(tuple(o + uy * (PL + .022)), 5, 1, tilt)
    P = lambda u, v, h=0: tuple(o + ux * u + uy * v + uz * h)
    # loose DC leads hanging from the edge modules, clamps waiting on the rails
    for u, v in ((6.7, 1.0), (5.55, 3.4)):
        tube([P(u + .1, v, -.03), P(u + .35, v + .1, -.3), P(u + .55, v + .3, -.05)], .008, BLACK(), 6, bez=True)
    # headroom with the inverter
    hx, hy = 10.9, 9.9
    c = plaster('#DAD4C7', .3)
    box(hx + 1.3, hy - .1, T, 2.8, 2.3, 2.6, c, 0), box(hx + 1.1, hy - .4, T + 2.6, 3.2, 2.7, .15, concrete('#D3CFC6', '#B3AEA3'))
    f = Face((hx + 1.3, hy - .1, T), (1, 0), 2.8, 2.6)
    f.box(.25, 0, .95, 2.05, 0, .04, plain('#6B7174', .5, .3), .01)
    inverter(f, 1.55, 1.1, .6, .7), panel_board(f, 2.27, 1.15, .36, .5, .16)
    anchor('inverter', *f.at(1.85, 1.5, .3))
    # materials and tools in the foreground
    top = pallet(11.9, 2.7, T + .006, 7, .12)
    clipboard(12.55, 2.45, top + .002, .5), glove(11.5, 2.95, top + .002, .7), glove(11.68, 2.82, top + .002, 1.3)
    z = T + .008
    reel(8.6, 2.6, z, .5)
    tube([(8.35, 2.3, z + .02), (7.9, 2.0, z + .012), (7.5, 2.5, z + .012), (7.1, 2.1, z + .012), (6.7, 2.4, z + .012)], .011, BLACK(), 8, bez=True)
    for i, q in enumerate((0, .09, .18)):
        bar((1.6, 2.1 + q, z + .03), (5.6, 2.2 + q, z + .03), .05, GALV())
    bar((1.9, 2.18, z + .083), (5.4, 2.28, z + .083), .05, GALV())
    tool_case(6.1, 1.35, z, .25)
    tool_case(9.75, 1.5, z, -.25, .62, .4, .3)
    helmet(9.72, 1.5, z + .335, -1.0)
    drill(10.35, 1.25, z, .5), spanner(10.25, 1.62, z, .4), spanner(10.42, 1.66, z, .9, .2)
    b = plain('#B59E7C', .9)
    box(7.3, 1.1, z, .42, .3, .2, b, .006)
    for i in range(7):
        box(7.35 + (i % 4) * .085, 1.14 + (i // 4) * .1, z + .19, .05, .05, .035, ALU(), .004)
    ladder((W + .3, 6.6, .0), (W + .05, 6.6, T + 1.7), .45, (0, 1, 0))
    # below
    yard(-6, -7, W + 7.5, Dp + 6)
    compound_wall([(-6, Dp + 6), (-6, -7), (3, -7)], 1.4), compound_wall([(8, -7), (W + 7.5, -7), (W + 7.5, Dp + 6)], 1.4), compound_wall([(W + 7.5, Dp + 6), (-6, Dp + 6)], 1.4)
    van(W + 4.3, 6.6, math.pi / 2 + .02)
    road(-17, -9)
    anchor('modules', *P(2.2, 2.3)), anchor('modules-front', *P(4.4, 1.1)), anchor('frame', *P(9.4, 3.6)), anchor('legs', *P(12.2, .3, -.5))
    anchor('reel', 8.6, 2.6, z + .5), anchor('clipboard', 12.55, 2.45, top), anchor('van', W + 4.3, 6.6, 1.9), anchor('yard', W + 2.2, 3.0, 0), anchor('case', 9.72, 1.5, z + .4)
    town(26, -55, 60, 4), town(-4, -60, -14, 2, 9), town(-3, 30, 62, 2, 3)
    ridges(1100, 95)
    world(elev=36, azim=236)
    frame((.4, 1.0, T), (W + 1.5, 9.4, T + 1.8), az=26, pitch=28, lens=50, fill=1.0, up=-.01)


def sc_team():
    plane(-900, -400, 900, 900, -.03, grass_ground())
    W, Dp, T = 12.2, 12.0, 3.7
    house_walls(W, Dp, T - .2), worksite(W, Dp, T)
    c = raised_array(.8, 4.2, T, 9, 3, 14, 1.0, 2.4)
    z = T + .008
    tool_case(7.0, 1.75, z, .12, .74, .46, .36), tool_case(7.95, 1.55, z, -.2, .56, .36, .26, '#565D61')
    helmet(6.84, 1.76, z + .368, .5), helmet(7.18, 1.74, z + .368, -.9), helmet(7.95, 1.55, z + .3, .2)
    glove(8.5, 1.3, z, .6), glove(8.62, 1.45, z, 1.5), drill(6.3, 1.4, z, .4)
    coil(5.2, 1.7, z, .27, .011, 6, BLACK(), 2)
    clipboard(8.75, 1.95, z, .4)
    ladder((W + .85, 3.1, .02), (W - .02, 3.1, T + 1.7), .45, (0, 1, 0))
    f = Face((W, 0, 0), (0, 1), Dp, T)
    inverter(f, 7.35, 1.5, .62, .72), panel_board(f, 8.15, 1.55, .42, .6)
    yard(-6, -7, W + 9, Dp + 6)
    compound_wall([(-6, Dp + 6), (-6, -7), (2, -7)], 1.4), compound_wall([(7, -7), (W + 9, -7), (W + 9, Dp + 6)], 1.4), compound_wall([(W + 9, Dp + 6), (-6, Dp + 6)], 1.4)
    van(W + 4.0, 7.2, -math.pi / 2 + .06)
    tool_case(W + 2.35, 4.7, .012, .3, .74, .46, .36)
    road(-17, -9)
    anchor('panels', *c), anchor('van', W + 4, 7.2, 1.9), anchor('helmets', 7.0, 1.75, z + .5)
    town(26, -55, 60, 4), town(-4, -60, -14, 2, 9), town(-3, 32, 64, 2, 3)
    ridges(1100, 95)
    world(elev=36, azim=236)
    frame((.6, .8, T), (W + 4.6, 9.8, T + 1.9), az=33, pitch=26, lens=50, fill=1.0, up=.0)


def washed_pv(x0, slant=.12):
    """Module glass that is dusty left of x0 and wet, clean and beaded to the right of it."""
    m = pv_glass().copy()
    t = m.node_tree
    k = Nodes.__new__(Nodes)
    k.m, k.t = m, t
    k.p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    img = next(n for n in t.nodes if n.type == 'TEX_IMAGE')
    s = k.n('ShaderNodeSeparateXYZ')
    k.link(k.coord('World'), s.inputs[0])
    a = k.n('ShaderNodeMath', operation='MULTIPLY_ADD')           # x + slant * y + wobble
    k.link(s.outputs[1], a.inputs[0])
    a.inputs[1].default_value = slant
    k.link(s.outputs[0], a.inputs[2])
    b = k.n('ShaderNodeMath', operation='MULTIPLY_ADD')
    k.link(k.noise(5, 5, .6, stretch=(1, .25, .25)), b.inputs[0])
    b.inputs[1].default_value = .22
    k.link(a.outputs[0], b.inputs[2])
    r = k.n('ShaderNodeMapRange')
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = x0 + .06, x0 + .17
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 1, 0
    k.link(b.outputs[0], r.inputs['Value'])
    dust = r.outputs[0]
    amt = k.ramp(k.noise(2.4, 9, .68), [(.28, .42), (.72, .8)])
    fac = k.n('ShaderNodeMath', operation='MULTIPLY')
    k.link(dust, fac.inputs[0]), k.link(amt, fac.inputs[1])
    mx = k.n('ShaderNodeMix', data_type='RGBA')
    k.link(fac.outputs[0], mx.inputs[0]), k.link(img.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = hexlin('#A39782')
    k.link(mx.outputs[2], k.p.inputs['Base Color'])
    for name, dirty, clean in (('Roughness', .95, .18), ('Coat Weight', 0, .8)):
        q = k.n('ShaderNodeMapRange')
        q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = clean, dirty
        k.link(dust, q.inputs['Value'])
        k.link(q.outputs[0], k.p.inputs[name])
    v = k.n('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 38
    k.link(k.coord('World'), v.inputs['Vector'])
    drop = k.ramp(v.outputs['Distance'], [(.12, 1.0), (.3, 0.0)])
    wet = k.n('ShaderNodeMapRange')
    wet.inputs['To Min'].default_value, wet.inputs['To Max'].default_value = 1, 0
    k.link(dust, wet.inputs['Value'])
    h = k.n('ShaderNodeMath', operation='MULTIPLY')
    k.link(drop, h.inputs[0]), k.link(wet.outputs[0], h.inputs[1])
    bm = k.bump(h.outputs[0], .5, .004)
    k.link(bm.outputs[0], k.p.inputs['Coat Normal'])
    return m


def wet_roof(cx, cy, rx, ry):
    """Roof concrete with a dark, shining patch where the wash water ran."""
    def go():
        k = Nodes('wetroof')
        mp = k.n('ShaderNodeMapping')
        mp.vector_type = 'POINT'
        mp.inputs['Location'].default_value = (-cx / rx, -cy / ry, 0)
        mp.inputs['Scale'].default_value = (1 / rx, 1 / ry, 0)
        k.link(k.coord('World'), mp.inputs[0])
        ln = k.n('ShaderNodeVectorMath', operation='LENGTH')
        k.link(mp.outputs[0], ln.inputs[0])
        a = k.n('ShaderNodeMath', operation='MULTIPLY_ADD')
        k.link(k.noise(1.3, 7, .6), a.inputs[0])
        a.inputs[1].default_value = 1.6
        k.link(ln.outputs['Value'], a.inputs[2])
        r = k.n('ShaderNodeMapRange')
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 1.55, 1.75
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 1, 0
        k.link(a.outputs[0], r.inputs['Value'])
        mx = k.n('ShaderNodeMix', data_type='RGBA')
        k.link(r.outputs[0], mx.inputs[0])
        k.link(k.ramp(k.noise(.9, 10, .65), [(.3, '#938D82'), (.62, '#BDB8AE')]), mx.inputs[6])
        k.link(k.ramp(k.noise(.9, 10, .65), [(.3, '#58544D'), (.62, '#716C64')]), mx.inputs[7])
        k.link(mx.outputs[2], k.p.inputs['Base Color'])
        q = k.n('ShaderNodeMapRange')
        q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = .9, .22
        k.link(r.outputs[0], q.inputs['Value'])
        k.link(q.outputs[0], k.p.inputs['Roughness'])
        k.bump(k.noise(28, 6), .1, .008)
        return k.m
    return mat('wetroof', go)


def sc_raycare():
    Z = 7.0
    plane(-900, -400, 900, 900, -.03, grass_ground())
    a, ch = plaster('#E8E3D9', .3), concrete('#D3CFC6', '#B3AEA3')
    W0, W1, D0, D1 = -13, 7.6, -3.4, 11
    box(W0, D0, 0, W1 - W0, D1 - D0, Z, a, 0)
    plane(W0, D0, W1, D1, Z + .006, wet_roof(2.2, -.3, 3.4, 1.3))
    parapet(W0, D0, W1 - W0, D1 - D0, Z, .85, a, ch, .16)
    cols, tilt, fr = 13, 16, .62
    x0 = -9.4
    me = module_mesh().copy()
    me.materials[0] = washed_pv(.75)
    MESHES['module'], keep = me, MESHES['module']
    c = raised_array(x0, .2, Z, cols, 2, tilt, fr, 2.5)
    MESHES['module'] = keep
    raised_array(x0, 6.0, Z, cols, 2, tilt, fr, 2.5)
    t = math.radians(tilt)
    o, ux, uy = Vector((0, .2, Z + fr)), Vector((1, 0, 0)), Vector((0, math.cos(t), math.sin(t)))
    uz = ux.cross(uy)
    P = lambda u, v, h=0: tuple(o + ux * u + uy * v + uz * h)
    # the brush and its telescopic pole, lying on the glass at the edge of the washed part
    hd, e = Vector(P(.55, 2.75, .115)), Vector(P(1.75, -.75, .075))
    d = (hd - e).normalized()
    s = d.cross(uz).normalized()
    R = Matrix((s, d, uz)).transposed().to_4x4()
    for (w, dd, h, z, m) in ((.5, .085, .035, -.02, plain('#3D474C', .5)), (.49, .08, .06, -.083, plain('#D9DAD5', .95))):
        b = box(-w / 2, -dd / 2, 0, w, dd, h, m, .008)
        b.matrix_world = Matrix.Translation(hd + uz * z) @ R
    j = e.lerp(hd, .55)
    tube([tuple(hd), tuple(j)], .013, ALU(), 12), tube([tuple(j), tuple(e)], .018, plain('#34393C', .4), 12)
    tube([tuple(j - d * .06), tuple(j + d * .05)], .024, BLACK(), 12)
    # hose from the pole to a coil, and a bucket
    hz = Z + .012
    hose = plain('#5B6B62', .45)
    coil(3.9, -1.5, hz, .36, .017, 5, hose, 3)
    tube([tuple(e), tuple(e - d * .25 + Vector((0, 0, -.12))), (2.2, -1.0, hz + .02), (2.7, -1.75, hz + .017), (3.3, -1.8, hz + .017), (3.85, -1.87, hz + .05)], .015, hose, 10, bez=True)
    tube([(4.28, -1.5, hz + .02), (4.8, -1.2, hz + .017), (5.6, -1.7, hz + .017), (6.6, -1.3, hz + .017), (7.35, -1.4, hz + .02)], .017, hose, 10, bez=True)
    bx, by = 1.1, -1.55
    lathe([(.115, 0), (.12, .01), (.15, .27), (.158, .275), (.158, .287), (.146, .287), (.118, .03), (.02, .025)], plain('#C9CDCB', .4), 36, (bx, by, Z + .008))
    lathe([(.138, 0), (.138, .003)], plain('#8FA4A6', .04), 32, (bx, by, Z + .225))
    tube([(bx - .155, by, Z + .27), (bx - .13, by - .12, Z + .2), (bx, by - .18, Z + .17), (bx + .13, by - .12, Z + .2), (bx + .155, by, Z + .27)], .005, ALU(), 8, bez=True)
    tube([(bx + .05, by + .15, Z + .29), (bx + .11, by + .11, Z + .297), (bx + .16, by + .02, Z + .2), (bx + .165, by + .01, Z + .12)], .03, plain('#B8C3C4', .95), 10, bez=True)
    # droppings on the dusty part
    wh = plain('#E9E7DF', .9)
    for i, (u, v, q) in enumerate(((-1.45, 1.3, 1), (-1.32, 1.42, .55), (-2.9, 2.9, .9), (-.8, 3.4, .6))):
        n = 14
        rnd = random.Random(i)
        rr = [.042 * q * rnd.uniform(.65, 1.35) for _ in range(n)]
        obj(mesh('splat', [P(u + rr[a] * math.cos(6.283 * a / n), v + rr[a] * 1.5 * math.sin(6.283 * a / n), .0335) for a in range(n)], [tuple(range(n))], wh))
    # the inverter wall
    k = plaster('#DDD7CB', .3)
    box(6.15, 2.4, Z, 1.28, 6.2, 2.6, k, 0), box(5.9, 2.1, Z + 2.6, 1.68, 6.7, .14, ch)
    f = Face((6.15, 2.4, Z), (1, 0), 1.28, 2.6)
    inverter(f, .16, 1.05, .6, .72, True), panel_board(f, .86, 1.15, .32, .5, .15)
    tube([f.at(.46, .78, .05), f.at(.46, .12, .05), (5.6, 2.35, Z + .08), (5.55, 1.9, Z + .4)], .02, plain('#C9CCCB', .5), 10)
    clipboard(3.2, -.95, Z + .008, .5)
    # bonding lead between frames and the earth strip
    g = plain('#5E7D55', .5)
    for u in (1.73, 2.885, 4.04):
        tube([P(u - .14, -.004, .012), P(u, -.03, -.03), P(u + .14, -.004, .012)], .006, g, 6, bez=True)
    box(5.42, -.2, Z + .008, .03, 2.2, .006, GALV(), 0), box(5.42, -3.2, Z + .008, .03, 3.0, .006, GALV(), 0)
    anchor('dust', *P(-3.2, 1.6)), anchor('clean', *P(3.6, 3.0)), anchor('clean-front', *P(3.0, 1.0)), anchor('brush', *hd), anchor('pole', *e)
    anchor('inverter', *f.at(.46, 1.45, .3)), anchor('switch-box', *f.at(1.02, 1.4, .2)), anchor('conduit', *f.at(.46, .4, .06))
    anchor('water', 3.9, -1.5, hz + .1), anchor('bucket', bx, by, Z + .25), anchor('walkway', -1.2, -1.2, Z), anchor('droppings', *P(-1.42, 1.33, .04))
    anchor('clipboard', 3.2, -.95, Z + .03), anchor('air-gap', *P(4.9, .1, -.25)), anchor('bond', *P(2.885, -.02)), anchor('earth-strip', 5.43, -1.6, Z), anchor('wash-line', *P(.5, 1.4))
    town(22, -70, 60, 4), town(-6, -70, -22, 2, 9)
    ridges(1000, 90)
    world(elev=36, azim=236)
    camera((1.05, 1.0, Z + .75), 8.2, 24, 25, 35)


if __name__ == '__main__':
    from runner import run
    run(globals())
