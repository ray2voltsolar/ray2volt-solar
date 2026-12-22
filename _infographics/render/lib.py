"""Photoreal building models for the site, built and rendered with Blender (pip install bpy).

Units are metres. x runs right, y runs away from the camera, z runs up.
scenes3d.py holds the scenes; this file holds materials, parts and the camera.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

D = bpy.data
TMP = os.environ.get('R3D_TMP', '/tmp/r3d')
os.makedirs(TMP, exist_ok=True)


# ── scene reset ───────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    MESHES.clear()
    ANCHORS.clear()
    FRAME.clear()
    EXPOSURE.clear()
    random.seed(7)


MATS, MESHES, ANCHORS = {}, {}, {}


def hexlin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return (*out, 1)


# ── materials ─────────────────────────────────────────────────────────────────
class Nodes:
    """A small helper around a material's node tree."""

    def __init__(self, name):
        self.m = D.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')
        self.p = self.n('ShaderNodeBsdfPrincipled')
        self.link(self.p.outputs[0], self.out.inputs['Surface'])
        self.co = None

    def n(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def coord(self, which='Object'):
        if which == 'World':
            return self.n('ShaderNodeNewGeometry').outputs['Position']
        return self.n('ShaderNodeTexCoord').outputs[which]

    def noise(self, scale, detail=6, rough=.55, vec=None, stretch=None):
        n = self.n('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        v = vec or self.coord('World')
        if stretch:
            m = self.n('ShaderNodeMapping')
            m.inputs['Scale'].default_value = stretch
            self.link(v, m.inputs['Vector'])
            v = m.outputs[0]
        self.link(v, n.inputs['Vector'])
        return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[0]

    def ramp(self, fac, stops):
        r = self.n('ShaderNodeValToRGB')
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (pos, col) in zip(e, stops):
            el.position = pos
            el.color = hexlin(col) if isinstance(col, str) else (col, col, col, 1)
        self.link(fac, r.inputs[0])
        return r.outputs[0]

    def bump(self, h, strength=.2, dist=.02):
        b = self.n('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        self.link(h, b.inputs['Height'])
        self.link(b.outputs[0], self.p.inputs['Normal'])
        return b

    def set(self, **kw):
        for k, v in kw.items():
            self.p.inputs[k.replace('_', ' ')].default_value = v


def mat(name, make):
    if name not in MATS:
        MATS[name] = make()
    return MATS[name]


def plain(color, rough=.6, metal=0, spec=.5, coat=0):
    def go():
        k = Nodes('plain')
        k.set(Base_Color=hexlin(color), Roughness=rough, Metallic=metal)
        k.p.inputs['Specular IOR Level'].default_value = spec
        k.p.inputs['Coat Weight'].default_value = coat
        return k.m
    return mat('plain%s%s%s%s' % (color, rough, metal, coat), go)


def plaster(color, dirt=.35):
    """Painted exterior plaster: fine grain, faint rain streaks, uneven paint."""
    def go():
        k = Nodes('plaster')
        base = hexlin(color)
        dark = tuple(c * (1 - .45 * dirt) for c in base[:3]) + (1,)
        streak = k.noise(1.6, 8, .7, stretch=(1, 1, .12))
        patch = k.noise(.35, 4)
        mix = k.n('ShaderNodeMath', operation='MULTIPLY')
        k.link(streak, mix.inputs[0])
        k.link(patch, mix.inputs[1])
        r = k.n('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .14, .34
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = dark, base
        k.link(mix.outputs[0], r.inputs[0])
        k.link(r.outputs[0], k.p.inputs['Base Color'])
        k.set(Roughness=.86)
        k.bump(k.noise(45, 4), .12, .01)
        return k.m
    return mat('plaster%s%s' % (color, dirt), go)


def concrete(color='#A9A7A1', dark='#7E7C77'):
    def go():
        k = Nodes('concrete')
        c = k.ramp(k.noise(.9, 10, .65), [(.3, dark), (.62, color)])
        k.link(c, k.p.inputs['Base Color'])
        k.set(Roughness=.9)
        k.bump(k.noise(28, 6), .18, .012)
        return k.m
    return mat('concrete' + color + dark, go)


def tiles_floor(color='#B9B2A6', size=.6, dark='#8F897E'):
    def go():
        k = Nodes('pavers')
        b = k.n('ShaderNodeTexBrick')
        b.offset = .5
        b.inputs['Scale'].default_value = 1 / size
        b.inputs['Mortar Size'].default_value = .012
        b.inputs['Color1'].default_value = hexlin(color)
        b.inputs['Color2'].default_value = tuple(c * .88 for c in hexlin(color)[:3]) + (1,)
        b.inputs['Mortar'].default_value = hexlin(dark)
        k.link(k.coord('World'), b.inputs['Vector'])
        m = k.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        m.inputs[0].default_value = .5
        k.link(b.outputs[0], m.inputs[6])
        k.link(k.ramp(k.noise(.6, 8), [(.3, .62), (.65, 1.0)]), m.inputs[7])
        k.link(m.outputs[2], k.p.inputs['Base Color'])
        k.set(Roughness=.85)
        k.bump(b.outputs[1], -.25, .01)
        return k.m
    return mat('pavers%s%s' % (color, size), go)


def asphalt():
    def go():
        k = Nodes('asphalt')
        c = k.ramp(k.noise(.5, 10, .7), [(.3, '#3C3D3F'), (.7, '#5A5A5A')])
        k.link(c, k.p.inputs['Base Color'])
        k.set(Roughness=.88)
        k.bump(k.noise(60, 4), .25, .01)
        return k.m
    return mat('asphalt', go)


def grass_ground():
    def go():
        k = Nodes('grass')
        big = k.noise(.12, 6, .6)
        fine = k.noise(2.2, 10, .75)
        m = k.n('ShaderNodeMath', operation='MULTIPLY_ADD')
        k.link(fine, m.inputs[0])
        m.inputs[1].default_value = .55
        mm = k.n('ShaderNodeMath', operation='MULTIPLY')
        k.link(big, mm.inputs[0])
        mm.inputs[1].default_value = .5
        k.link(mm.outputs[0], m.inputs[2])
        c = k.ramp(m.outputs[0], [(.36, '#85795F'), (.46, '#6C6D4C'), (.55, '#565F3C'), (.7, '#414B2D')])
        k.link(c, k.p.inputs['Base Color'])
        k.set(Roughness=.95)
        k.bump(k.noise(9, 8, .8), .6, .06)
        return k.m
    return mat('grass', go)


def soil():
    def go():
        k = Nodes('soil')
        k.link(k.ramp(k.noise(.8, 10, .7), [(.3, '#8E6F4E'), (.7, '#B59A76')]), k.p.inputs['Base Color'])
        k.set(Roughness=.95)
        k.bump(k.noise(12, 8, .8), .4, .03)
        return k.m
    return mat('soil', go)


def metal_sheet(color='#C9CDD0', rough=.42, pitch=.2, axis='x', depth=.03, metal=.55):
    """Profiled roofing sheet: real ribs through bump along one object axis."""
    def go():
        k = Nodes('sheet')
        sep = k.n('ShaderNodeSeparateXYZ')
        k.link(k.coord('World'), sep.inputs[0])
        s = k.n('ShaderNodeMath', operation='MULTIPLY')
        k.link(sep.outputs['XYZ'.index(axis.upper())], s.inputs[0])
        s.inputs[1].default_value = 2 * math.pi / pitch
        w = k.n('ShaderNodeMath', operation='SINE')
        k.link(s.outputs[0], w.inputs[0])
        r = k.n('ShaderNodeMapRange')
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = .25, .75
        k.link(w.outputs[0], r.inputs['Value'])
        base = hexlin(color)
        c = k.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        c.inputs[0].default_value = .55
        c.inputs[6].default_value = base
        k.link(k.ramp(k.noise(.25, 8, .7), [(.3, .6), (.62, 1.0)]), c.inputs[7])
        k.link(c.outputs[2], k.p.inputs['Base Color'])
        k.set(Roughness=rough, Metallic=metal)
        k.bump(r.outputs[0], .9, depth)
        return k.m
    return mat('sheet%s%s%s%s%s' % (color, pitch, axis, rough, metal), go)


def glass_window(tint='#1B2A33'):
    """Building glass seen from outside: mostly reflection over a dark room."""
    def go():
        k = Nodes('winglass')
        k.set(Base_Color=hexlin(tint), Roughness=.04)
        k.p.inputs['IOR'].default_value = 1.75
        k.bump(k.noise(.7, 2), .03, .05)
        return k.m
    return mat('winglass' + tint, go)


def glow(color='#FFD9A0', strength=6):
    def go():
        k = Nodes('glow')
        k.set(Base_Color=hexlin(color), Roughness=.4)
        k.p.inputs['Emission Color'].default_value = hexlin(color)
        k.p.inputs['Emission Strength'].default_value = strength
        return k.m
    return mat('glow%s%s' % (color, strength), go)


def lit_window(strength=5, seed=0):
    """A window with the lights on: warm, uneven, with a curtain edge."""
    def go():
        k = Nodes('litwin')
        e = k.ramp(k.noise(1.1, 2), [(.3, '#C98A45'), (.55, '#FFD79A'), (.8, '#FFF0D2')])
        k.link(e, k.p.inputs['Emission Color'])
        k.p.inputs['Emission Strength'].default_value = strength
        k.set(Base_Color=hexlin('#2A2018'), Roughness=.05)
        return k.m
    return mat('litwin%s%s' % (strength, seed), go)


def leaf(color='#4F6B2A', light='#7C9440'):
    def go():
        k = Nodes('leaf')
        info = k.n('ShaderNodeObjectInfo')
        geo = k.n('ShaderNodeNewGeometry')
        r = k.ramp(geo.outputs['Random Per Island'], [(0, color), (1, light)])
        k.link(r, k.p.inputs['Base Color'])
        k.set(Roughness=.55)
        tr = k.n('ShaderNodeBsdfTranslucent')
        k.link(r, tr.inputs[0])
        mx = k.n('ShaderNodeMixShader')
        mx.inputs[0].default_value = .35
        k.link(k.p.outputs[0], mx.inputs[1])
        k.link(tr.outputs[0], mx.inputs[2])
        k.link(mx.outputs[0], k.out.inputs['Surface'])
        del info
        return k.m
    return mat('leaf' + color, go)


def bark():
    def go():
        k = Nodes('bark')
        k.link(k.ramp(k.noise(6, 8, stretch=(1, 1, .2)), [(.3, '#4A3B2D'), (.7, '#8A7560')]), k.p.inputs['Base Color'])
        k.set(Roughness=.95)
        k.bump(k.noise(14, 6, stretch=(1, 1, .15)), .6, .02)
        return k.m
    return mat('bark', go)


def pv_texture():
    """A monocrystalline half-cut module: 6 x 24 cells, busbars, backsheet gaps."""
    path = os.path.join(TMP, 'pv.png')
    if not os.path.exists(path):
        from PIL import Image, ImageDraw
        W, H = 1024, 2048
        im = Image.new('RGB', (W, H), (186, 192, 200))
        d = ImageDraw.Draw(im)
        rnd = random.Random(3)
        mx, my, mid = 20, 26, 18
        cw, ch = (W - 2 * mx) / 6, (H - 2 * my - mid) / 24
        for r in range(24):
            for c in range(6):
                x0 = mx + c * cw + 1.5
                y0 = my + r * ch + (mid if r >= 12 else 0) + 1.5
                v = rnd.randint(-3, 3)
                d.polygon([(x0 + 8, y0), (x0 + cw - 11, y0), (x0 + cw - 3, y0 + 8), (x0 + cw - 3, y0 + ch - 3), (x0, y0 + ch - 3), (x0, y0 + 8)],
                          fill=(13 + v, 24 + v, 54 + v))
                for b in range(10):
                    bx = x0 + (b + .5) * (cw - 3) / 10
                    d.line([(bx, y0), (bx, y0 + ch - 3)], fill=(92, 106, 134), width=1)
        im.save(path)
    return path


def pv_glass():
    def go():
        k = Nodes('pv')
        t = k.n('ShaderNodeTexImage')
        t.image = D.images.load(pv_texture())
        t.interpolation = 'Cubic'
        k.link(k.coord('UV'), t.inputs[0])
        k.link(t.outputs[0], k.p.inputs['Base Color'])
        k.set(Roughness=.3)
        k.p.inputs['Specular IOR Level'].default_value = .3
        k.p.inputs['Coat Weight'].default_value = .45
        k.p.inputs['Coat Roughness'].default_value = .045
        k.p.inputs['Coat IOR'].default_value = 1.33
        return k.m
    return mat('pv', go)


ALU = lambda: plain('#B9BEC3', .35, .9)
GALV = lambda: plain('#9CA1A5', .45, .8)
BLACK = lambda: plain('#17181A', .5)
WHITE = lambda: plain('#E8E8E5', .5)


# ── geometry ──────────────────────────────────────────────────────────────────
def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mesh(name, verts, faces, m=None, uvs=None, smooth=False):
    me = D.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uvs:
        l = me.uv_layers.new()
        for i, uv in enumerate(uvs):
            l.data[i].uv = uv
    me.update()
    if m:
        for x in (m if isinstance(m, (list, tuple)) else [m]):
            me.materials.append(x)
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return me


def obj(me, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    o = D.objects.new(me.name, me)
    o.location, o.rotation_euler = loc, rot
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return link(o)


def bevel(o, w=.015, seg=2):
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments, b.limit_method = w, seg, 'ANGLE'
    return o


CUBE = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(x, y, z, w, d, h, m, bev=.012, rot=0):
    """A box from its near lower-left corner."""
    v = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)]
    v += [(a, b, h) for a, b, _ in v]
    o = obj(mesh('box', v, CUBE, m), (x + w / 2, y + d / 2, z), (0, 0, rot))
    return bevel(o, min(bev, w / 4, d / 4, h / 4)) if bev else o


def prism(poly, z0, z1, m, bev=0):
    """Extrude a plan polygon (counter-clockwise) between two heights."""
    n = len(poly)
    v = [(a, b, z0) for a, b in poly] + [(a, b, z1) for a, b in poly]
    fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = obj(mesh('prism', v, fs, m))
    return bevel(o, bev) if bev else o


def plane(x0, y0, x1, y1, z, m):
    return obj(mesh('plane', [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m))


def quad(pts, m, uv=True):
    return obj(mesh('quad', pts, [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)] if uv else None))


def lathe(profile, m, seg=32, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    """Spin (radius, height) pairs round the z axis."""
    v, fs = [], []
    n = len(profile)
    for r, h in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((r * math.cos(a), r * math.sin(a), h))
    for j in range(n - 1):
        for i in range(seg):
            k = (i + 1) % seg
            fs.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    fs.append(tuple(range(seg - 1, -1, -1)))
    fs.append(tuple(range((n - 1) * seg, n * seg)))
    o = obj(mesh('lathe', v, fs, m, smooth=smooth), loc, rot)
    if smooth:
        e = o.modifiers.new('e', 'EDGE_SPLIT')
        e.split_angle = math.radians(35)
    return o


def cyl(x, y, z, r, h, m, seg=24):
    return lathe([(r, 0), (r, h)], m, seg, (x, y, z))


def tube(pts, r, m, seg=8, cyclic=False, bez=False):
    """A pipe, cable or rail through points."""
    c = D.curves.new('tube', 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', r, max(1, seg // 4)
    c.use_fill_caps = True
    s = c.splines.new('BEZIER' if bez else 'POLY')
    if bez:
        s.bezier_points.add(len(pts) - 1)
        for p, q in zip(s.bezier_points, pts):
            p.co = q
            p.handle_left_type = p.handle_right_type = 'AUTO'
    else:
        s.points.add(len(pts) - 1)
        for p, q in zip(s.points, pts):
            p.co = (*q, 1)
    s.use_cyclic_u = cyclic
    o = D.objects.new('tube', c)
    c.materials.append(m)
    return link(o)


def bar(a, b, w, m, h=None):
    """A square steel member from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    h = h or w
    v = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    v += [(p, q, L) for p, q, _ in v]
    o = obj(mesh('bar', v, CUBE, m))
    o.matrix_world = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def sagline(a, b, sag=.5, r=.012, m=None, n=14):
    a, b = Vector(a), Vector(b)
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(tuple(p))
    return tube(pts, r, m or BLACK(), 4)


def text(s, size, m, loc, rot=(math.pi / 2, 0, 0), depth=.02, align='CENTER'):
    c = D.curves.new('text', 'FONT')
    c.body, c.size, c.extrude, c.align_x, c.align_y = s, size, depth, align, 'CENTER'
    c.materials.append(m)
    f = os.environ.get('R3D_FONT')
    if f and os.path.exists(f):
        c.font = D.fonts.load(f)
    o = D.objects.new('text', c)
    o.location, o.rotation_euler = loc, rot
    return link(o)


def anchor(name, x, y, z):
    ANCHORS[name] = (x, y, z)


# ── walls with real openings ──────────────────────────────────────────────────
class Face:
    """A wall plane. u runs along it, v up it, and outward is the visible side."""

    def __init__(self, origin, along, width, height):
        self.o, self.a = Vector((*origin, 0)) if len(origin) == 2 else Vector(origin), Vector((*along, 0)).normalized()
        self.n = Vector((self.a.y, -self.a.x, 0))
        self.w, self.h = width, height
        self.rot = math.atan2(self.a.y, self.a.x)

    def at(self, u, v, out=0):
        return tuple(self.o + self.a * u + Vector((0, 0, v)) + self.n * out)

    def box(self, u, v, w, h, out, thick, m, bev=.008):
        """A box on the wall: its back is `out` metres off the face, `thick` deep."""
        p = [self.at(u, v, out), self.at(u + w, v, out), self.at(u + w, v, out + thick), self.at(u, v, out + thick)]
        vs = p + [(a, b, c + h) for a, b, c in p]
        o = obj(mesh('fb', vs, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m))
        return bevel(o, min(bev, w / 4, h / 4, thick / 4)) if bev else o


def wall(face, holes, m, thick=.23):
    """A wall with rectangular holes (u, v, w, h) and plastered reveals."""
    us = sorted({0, face.w, *[h[0] for h in holes], *[h[0] + h[2] for h in holes]})
    vs = sorted({0, face.h, *[h[1] for h in holes], *[h[1] + h[3] for h in holes]})
    V, F = [], []

    def q(*p):
        i = len(V)
        V.extend(p)
        F.append((i, i + 1, i + 2, i + 3))

    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(h[0] < cu < h[0] + h[2] and h[1] < cv < h[1] + h[3] for h in holes):
                continue
            q(face.at(us[i], vs[j]), face.at(us[i + 1], vs[j]), face.at(us[i + 1], vs[j + 1]), face.at(us[i], vs[j + 1]))
    for u, v, w, h in holes:
        a, b, c, d = (u, v), (u + w, v), (u + w, v + h), (u, v + h)
        for s, e in ((a, b), (b, c), (c, d), (d, a)):
            q(face.at(*s), face.at(*s, -thick), face.at(*e, -thick), face.at(*e))
    return obj(mesh('wall', V, F, m))


def window(face, u, v, w, h, frame=None, glass=None, panes=2, transom=False, sill=None, chajja=None, grille=False, lit=False, curtain=True, inset=.12, bars=.05):
    """Frame, glass, sill, sunshade and grille for one opening."""
    frame = frame or plain('#4A4F55', .4, .5)
    g = lit_window(lit if lit is not True else 5) if lit else (glass or glass_window())
    face.box(u, v, w, h, -inset - .02, .01, g, 0)
    if curtain and not lit:
        pass
    b = bars
    for x in [0] + [w * i / panes - b / 2 for i in range(1, panes)] + [w - b]:
        face.box(u + x, v, b, h, -inset - .01, .05, frame, .004)
    for y in [0, h - b] + ([h * .72] if transom else []):
        face.box(u, v + y, w, b, -inset - .01, .052, frame, .004)
    if grille:
        for i in range(1, int(h / .14)):
            face.box(u, v + i * .14, w, .012, -inset + .05, .012, plain('#D9D9D6', .5), 0)
    if sill:
        face.box(u - .06, v - .06, w + .12, .06, -.05, .13, sill)
    if chajja:
        face.box(u - .15, v + h + .05, w + .3, .09, -.02, .5, chajja)


def parapet(x, y, w, d, z, h, m, cap=None, t=.14):
    """A roof parapet with no overlapping faces."""
    for a, b, c, e in ((x, y, w, t), (x, y + d - t, w, t), (x, y + t, t, d - 2 * t), (x + w - t, y + t, t, d - 2 * t)):
        box(a, b, z, c, e, h, m, 0)
    if cap:
        o = .045
        for a, b, c, e in ((x - o, y - o, w + 2 * o, t + 2 * o), (x - o, y + d - t - o, w + 2 * o, t + 2 * o), (x - o, y + t + o, t + 2 * o, d - 2 * t - 2 * o), (x + w - t - o, y + t + o, t + 2 * o, d - 2 * t - 2 * o)):
            box(a, b, z + h, c, e, .06, cap, 0)


def railing(pts, h=1.0, m=None, glass=False, post=1.2):
    m = m or plain('#6F7478', .3, .9)
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        n = max(1, round(L / post))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            bar(p, p + Vector((0, 0, h)), .035, m)
        bar(a + Vector((0, 0, h)), b + Vector((0, 0, h)), .05, m)
        if glass:
            o = quad([tuple(a + Vector((0, 0, .1))), tuple(b + Vector((0, 0, .1))), tuple(b + Vector((0, 0, h - .06))), tuple(a + Vector((0, 0, h - .06)))], clear_glass())
            del o
        else:
            for i in range(1, 5):
                z = Vector((0, 0, h * i / 5))
                bar(a + z, b + z, .016, m)


def clear_glass():
    def go():
        k = Nodes('clear')
        g = k.n('ShaderNodeBsdfGlossy')
        g.inputs['Roughness'].default_value = .02
        t = k.n('ShaderNodeBsdfTransparent')
        t.inputs[0].default_value = hexlin('#DCE9E6')
        f = k.n('ShaderNodeFresnel')
        f.inputs[0].default_value = 1.5
        mx = k.n('ShaderNodeMixShader')
        k.link(f.outputs[0], mx.inputs[0])
        k.link(t.outputs[0], mx.inputs[1])
        k.link(g.outputs[0], mx.inputs[2])
        k.link(mx.outputs[0], k.out.inputs['Surface'])
        return k.m
    return mat('clear', go)


# ── solar ─────────────────────────────────────────────────────────────────────
PW, PL = 1.13, 2.28   # a 580 W class module


def module_mesh():
    if 'module' not in MESHES:
        t, e = .032, .012
        w, l = PW / 2, PL / 2
        v = [(-w + e, -l + e, t - .003), (w - e, -l + e, t - .003), (w - e, l - e, t - .003), (-w + e, l - e, t - .003)]
        f, mi = [(0, 1, 2, 3)], [0]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]

        def bx(x0, y0, x1, y1):
            i = len(v)
            v.extend([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0, y0, t), (x1, y0, t), (x1, y1, t), (x0, y1, t)])
            for q in CUBE:
                f.append(tuple(i + a for a in q))
                mi.append(1)
                uv.extend([(0, 0)] * 4)
        bx(-w, -l, w, -l + e), bx(-w, l - e, w, l), bx(-w, -l + e, -w + e, l - e), bx(w - e, -l + e, w, l - e)
        i = len(v)
        v.extend([(-w + e, -l + e, .006), (-w + e, l - e, .006), (w - e, l - e, .006), (w - e, -l + e, .006)])
        f.append((i, i + 1, i + 2, i + 3)), mi.append(2), uv.extend([(0, 0)] * 4)
        me = mesh('module', v, f, [pv_glass(), ALU(), plain('#D8DADB', .7)], uv)
        me.polygons.foreach_set('material_index', mi)
        MESHES['module'] = me
    return MESHES['module']


def modules(origin, cols, rows, tilt=12, az=0, gap=.022, landscape=False):
    """A plane of modules. origin is its low front-left corner; it rises away from it."""
    a = math.radians(az)
    t = math.radians(tilt)
    ux = Vector((math.cos(a), math.sin(a), 0))
    uy = Vector((-math.sin(a) * math.cos(t), math.cos(a) * math.cos(t), math.sin(t)))
    uz = ux.cross(uy)
    w, l = (PL, PW) if landscape else (PW, PL)
    R = Matrix((ux, uy, uz)).transposed()
    if landscape:
        R = R @ Matrix.Rotation(math.pi / 2, 3, 'Z')
    o = Vector(origin)
    me = module_mesh()
    for i in range(cols):
        for j in range(rows):
            p = o + ux * ((i + .5) * w + i * gap) + uy * ((j + .5) * l + j * gap)
            m = D.objects.new('module', me)
            jit = random.uniform(-.0015, .0015)
            m.matrix_world = Matrix.Translation(p) @ (R @ Matrix.Rotation(jit, 3, 'X')).to_4x4()
            link(m)
    W, L = cols * w + (cols - 1) * gap, rows * l + (rows - 1) * gap
    return ux, uy, uz, W, L


def raised_array(x, y, z, cols, rows, tilt=12, front=2.3, bay=2.6, az=0):
    """Panels on a raised galvanised frame, the way most Andhra terraces carry them."""
    g = GALV()
    ux, uy, uz, W, L = modules((x, y, z + front), cols, rows, tilt, az)
    o = Vector((x, y, z + front))
    for k in range(rows):
        for q in (.22, .78):
            s = o + uy * ((k + q) * (PL + .022)) - uz * .045
            bar(s - ux * .08, s + ux * (W + .08), .05, g, .06)
    n = max(1, round((W - .5) / bay))
    m = max(1, round((L - .6) / 3.0))
    for i in range(n + 1):
        u = .25 + (W - .5) * i / n
        a, b = o + ux * u + uy * .1 - uz * .11, o + ux * u + uy * (L - .1) - uz * .11
        bar(a, b, .06, g, .08)
        for j in range(m + 1):
            t = o + ux * u + uy * (.3 + (L - .6) * j / m) - uz * .14
            f = Vector((t.x, t.y, z))
            bar(f, t, .07, g)
            box(f.x - .16, f.y - .16, z, .32, .32, .22, concrete(), .01)
            if i in (0, n) and j < m:
                t2 = o + ux * u + uy * (.3 + (L - .6) * (j + 1) / m) - uz * .14
                bar(f + Vector((0, 0, .5)), t2 - Vector((0, 0, .2)), .035, g)
    c = o + ux * W / 2 + uy * L / 2
    return tuple(c)


def rack_rows(x0, y0, z, cols, nrows, pitch, tilt=12, high=2, front=.35, az=0):
    """Low rows on a flat roof or on the ground."""
    g = GALV()
    for r in range(nrows):
        y = y0 + r * pitch
        ux, uy, uz, W, L = modules((x0, y, z + front), cols, high, tilt, az)
        o = Vector((x0, y, z + front))
        for q in ((.2, .8) if high == 1 else (.1, .4, .6, .9)):
            s = o + uy * (L * q) - uz * .04
            bar(s, s + ux * W, .045, g)
        n = max(1, round(W / 3))
        for i in range(n + 1):
            u = .2 + (W - .4) * i / n
            a, b = o + ux * u + uy * L * .15 - uz * .07, o + ux * u + uy * L * .85 - uz * .07
            bar((a.x, a.y, z), a, .05, g)
            bar((b.x, b.y, z), b, .05, g)
            bar(a, b, .05, g)


# ── site parts ────────────────────────────────────────────────────────────────
def water_tank(x, y, z, r=.55, h=1.15, color='#1C1D1F'):
    p = [(r * .98, 0), (r, .04)]
    n = 5
    for i in range(n):
        a = .08 + (h * .72) * i / n
        b = .08 + (h * .72) * (i + 1) / n
        p += [(r, a), (r * 1.025, a + .03), (r * 1.025, b - .05), (r, b - .02)]
    p += [(r * .98, h * .8), (r * .8, h * .9), (r * .38, h * .97), (r * .36, h * 1.03), (r * .3, h * 1.05)]
    lathe(p, plain(color, .38), 40, (x, y, z))


def ac_unit(face, u, v):
    w = plain('#DAD9D2', .5)
    face.box(u, v, .8, .55, .02, .28, w, .02)
    c = Vector(face.at(u + .3, v + .275, .305))
    rot = (math.pi / 2, 0, face.rot)
    for r in (.21, .15, .09):
        t = D.curves.new('ring', 'CURVE')
        t.dimensions, t.bevel_depth = '3D', .006
        s = t.splines.new('POLY')
        s.points.add(23)
        for i, q in enumerate(s.points):
            a = 2 * math.pi * i / 24
            q.co = (r * math.cos(a), r * math.sin(a), 0, 1)
        s.use_cyclic_u = True
        t.materials.append(BLACK())
        o = D.objects.new('ring', t)
        o.location, o.rotation_euler = c, rot
        link(o)
    lathe([(.23, 0), (.23, .004)], plain('#2A2B2D', .7), 32, tuple(c - face.n * .004), rot)
    for k in (.1, .62):
        face.box(u + k, v - .12, .04, .12, 0, .3, GALV(), 0)


def ac_cube(x, y, z, w=1.1, d=.9, h=1.3, m=None):
    """A rooftop condenser."""
    box(x, y, z + .12, w, d, h, m or plain('#C9CAC5', .5), .02)
    lathe([(min(w, d) * .4, 0), (min(w, d) * .4, .06)], plain('#2C2E30', .7), 28, (x + w / 2, y + d / 2, z + h + .12))
    for i in range(7):
        box(x + .06, y - .012, z + .25 + i * h * .12, w - .12, .015, h * .05, plain('#55585B', .7), 0)


def power_pole(x, y, h=8, rot=0, lt=True):
    m = concrete('#B4B1A9', '#8E8B84')
    lathe([(.15, 0), (.09, h)], m, 12, (x, y, 0))
    c, s = math.cos(rot), math.sin(rot)
    ends = []
    for z in ((h - .35,) if lt else (h - .3, h - 1.1)):
        bar((x - c * .95, y - s * .95, z), (x + c * .95, y + s * .95, z), .07, GALV(), .09)
        for q in (-.85, -.3, .3, .85):
            lathe([(.03, 0), (.06, .04), (.04, .08), (.06, .12), (.02, .17)], plain('#6E4532', .3), 12, (x + c * q, y + s * q, z + .05))
            ends.append((x + c * q, y + s * q, z + .22))
    return ends


def transformer(x, y):
    for q in (0, 2.4):
        power_pole(x + q, y, 8.5)
    box(x - .2, y - .3, 3, 2.8, .1, .12, GALV())
    box(x - .2, y + .3, 3, 2.8, .1, .12, GALV())
    m = plain('#7E878C', .45, .3)
    box(x + .7, y - .4, 3.15, 1.1, .8, 1.0, m, .04)
    for i in range(9):
        box(x + .72 + i * .12, y - .62, 3.25, .03, 1.24, .8, m, 0)
    for i in range(3):
        lathe([(.05, 0), (.09, .06), (.06, .12), (.09, .18), (.06, .24), (.02, .34)], plain('#6E4532', .3), 12, (x + .95 + i * .3, y, 4.15))


def street_light(x, y, h=7, d=(0, -1), on=False):
    m = plain('#8D9296', .4, .8)
    lathe([(.09, 0), (.05, h)], m, 12, (x, y, 0))
    e = (x + d[0] * 1.4, y + d[1] * 1.4, h + .25)
    tube([(x, y, h - .1), (x + d[0] * .5, y + d[1] * .5, h + .2), e], .035, m, 8, bez=True)
    box(e[0] - .15, e[1] - .15, e[2] - .05, .3, .3, .07, glow('#FFE3B0', 60) if on else plain('#D8DADC', .4))
    if on:
        point(e[0], e[1], e[2] - .25, 420, '#FFD59A', .15)


def compound_wall(pts, h=1.5, m=None, cap=None, posts=3.2):
    m = m or plaster('#D9D3C6')
    cap = cap or concrete('#C9C4B8', '#A29D91')
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        first = k == 0
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        f = Face((a.x, a.y), ((b - a).x, (b - a).y), L, h)
        f.box(0, 0, L, h, -.075, .15, m, 0)
        f.box(-.03, h, L + .06, .06, -.11, .22, cap)
        n = max(1, round(L / posts))
        for i in range(0 if first else 1, n + 1):
            f.box(L * i / n - .15, 0, .3, h + .12, -.15, .3, m)
            f.box(L * i / n - .19, h + .12, .38, .07, -.19, .38, cap)


def gate(x0, x1, y, h=1.45, m=None):
    m = m or plain('#2F3336', .45, .6)
    for a, b in ((x0, (x0 + x1) / 2 - .02), ((x0 + x1) / 2 + .02, x1)):
        for z in (.1, h * .5, h):
            bar((a, y, z), (b, y, z), .05, m)
        n = int((b - a) / .13)
        for i in range(n + 1):
            q = a + (b - a) * i / n
            bar((q, y, .1), (q, y, h), .05 if i in (0, n) else .022, m)


def point(x, y, z, watts, color='#FFD9A8', r=.1):
    l = D.lights.new('p', 'POINT')
    l.energy, l.color, l.shadow_soft_size = watts, hexlin(color)[:3], r
    o = D.objects.new('p', l)
    o.location = (x, y, z)
    return link(o)


# ── plants ────────────────────────────────────────────────────────────────────
def tree_mesh(kind, seed):
    key = 'tree%s%d' % (kind, seed)
    if key in MESHES:
        return MESHES[key]
    rnd = random.Random(seed * 17 + 3)
    V, F, MI = [], [], []

    def limb(a, b, r0, r1, seg=7):
        d = (b - a)
        q = d.to_track_quat('Z', 'Y').to_matrix()
        i = len(V)
        for c, r in ((a, r0), (b, r1)):
            for k in range(seg):
                t = 2 * math.pi * k / seg
                V.append(tuple(c + q @ Vector((r * math.cos(t), r * math.sin(t), 0))))
        for k in range(seg):
            F.append((i + k, i + (k + 1) % seg, i + seg + (k + 1) % seg, i + seg + k))
            MI.append(0)

    def lf(p, size, up=None):
        n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(.5, 1))).normalized()
        t = n.orthogonal().normalized()
        t = Matrix.Rotation(rnd.uniform(0, 6.28), 3, n) @ t
        s = n.cross(t)
        i = len(V)
        w = size * .34
        V.extend([tuple(p - t * size * .5), tuple(p + s * w), tuple(p + t * size * .55), tuple(p - s * w)])
        F.append((i, i + 1, i + 2, i + 3))
        MI.append(1)

    if kind == 'palm':
        H = 7.5 + rnd.uniform(-1, 1.5)
        lean = Vector((rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), 0))
        prev = Vector((0, 0, 0))
        for i in range(1, 13):
            t = i / 12
            c = lean * t * t + Vector((0, 0, H * t))
            limb(prev, c, .17 - .06 * (t - 1 / 12), .17 - .06 * t, 10)
            prev = c
        for f in range(22):
            az = f * 2.399 + rnd.uniform(-.2, .2)
            lift = rnd.uniform(-.25, .95)
            L = rnd.uniform(2.6, 3.5)
            h = Vector((math.cos(az), math.sin(az), 0))
            side = Vector((-h.y, h.x, 0))
            p = prev.copy()
            v = (h * math.cos(lift) + Vector((0, 0, math.sin(lift)))).normalized()
            n = 22
            for i in range(n):
                q = p + v * (L / n)
                limb(p, q, .022 * (1 - i / n) + .004, .022 * (1 - (i + 1) / n) + .003, 4)
                ll = .75 * math.sin(math.pi * min(1, (i + 2) / n) ** .8) + .12
                for s in (-1, 1):
                    d = (side * s * .85 + v * .55 + Vector((0, 0, -.38))).normalized()
                    k = len(V)
                    wv = v * .035
                    V.extend([tuple(q - wv), tuple(q + wv), tuple(q + d * ll + wv * .2), tuple(q + d * ll - wv * .2)])
                    F.append((k, k + 1, k + 2, k + 3))
                    MI.append(1)
                v = (v + Vector((0, 0, -.075 - .03 * i / n))).normalized()
                p = q
        me = mesh(key, V, F, [bark(), leaf('#46602A', '#8A9B45')])
    else:
        bush = kind == 'bush'
        H = 1.0 if bush else rnd.uniform(1.7, 2.3)
        tips = []

        def grow(a, d, L, r, depth):
            b = a + d * L
            limb(a, b, r, r * .68, 8 if depth > 2 else 5)
            if depth == 0:
                tips.append(b)
                return
            for _ in range(rnd.choice((2, 3, 3))):
                nd = (d + Vector((rnd.gauss(0, .55), rnd.gauss(0, .55), rnd.uniform(-.05, .4)))).normalized()
                grow(b, nd, L * rnd.uniform(.66, .84), r * .64, depth - 1)
            if depth < 4:
                tips.append(b)
        if bush:
            for _ in range(170):
                p = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), abs(rnd.gauss(0, 1)))).normalized() * rnd.uniform(.25, .62)
                tips.append(p + Vector((0, 0, .15)))
        else:
            grow(Vector((0, 0, 0)), Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 1)).normalized(), H, .16, 5)
        per = 60 if bush else max(20, int(46000 / max(1, len(tips))))
        for t in tips:
            for _ in range(per):
                o = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, .8))) * (.12 if bush else .36)
                lf(t + o, rnd.uniform(.04, .075) if bush else rnd.uniform(.075, .15))
        cols = {'neem': ('#4A6326', '#86973F'), 'mango': ('#31491F', '#5C7432'), 'bush': ('#3E5A25', '#7A8F3D')}
        me = mesh(key, V, F, [bark(), leaf(*cols.get(kind, cols['neem']))])
    me.polygons.foreach_set('material_index', MI)
    MESHES[key] = me
    return me


def tree(x, y, kind='neem', s=1.0, seed=None, z=0):
    seed = random.randint(0, 2) if seed is None else seed % 3
    return obj(tree_mesh(kind, seed), (x, y, z), (0, 0, random.uniform(0, 6.28)), s)


def tufts(x0, y0, x1, y1, n=2500, avoid=(), s=1.0):
    """Grass tufts scattered over a patch, away from the given rectangles."""
    if 'tuft' not in MESHES:
        rnd = random.Random(5)
        V, F = [], []
        for _ in range(46):
            a = rnd.uniform(0, 6.28)
            b = Vector((rnd.gauss(0, .07), rnd.gauss(0, .07), 0))
            d = Vector((math.cos(a), math.sin(a), 0))
            h, bend = rnd.uniform(.06, .17), rnd.uniform(.02, .09)
            w = Vector((-d.y, d.x, 0)) * .005
            i = len(V)
            V.extend([tuple(b - w), tuple(b + w), tuple(b + d * bend + Vector((0, 0, h)))])
            F.append((i, i + 1, i + 2))
        MESHES['tuft'] = mesh('tuft', V, F, leaf('#56652B', '#8A8A48'))
    k = 0
    while k < n:
        x, y = random.uniform(x0, x1), random.uniform(y0, y1)
        k += 1
        if any(a <= x <= c and b <= y <= d for a, b, c, d in avoid):
            continue
        obj(MESHES['tuft'], (x, y, 0), (0, 0, random.uniform(0, 6.28)), random.uniform(.7, 1.6) * s)


def pot(x, y, z=0, s=1):
    lathe([(.13 * s, 0), (.2 * s, .3 * s), (.22 * s, .31 * s), (.22 * s, .35 * s), (.18 * s, .35 * s), (.17 * s, .3 * s)], plain('#8A5A42', .8), 24, (x, y, z))
    obj(tree_mesh('bush', 1), (x, y, z + .25 * s), (0, 0, x * 7), .42 * s)


# ── vehicles ──────────────────────────────────────────────────────────────────
def loft(sections, m, sub=2):
    """Skin a list of closed rings (same point count) and smooth it."""
    n = len(sections[0])
    v = [p for s in sections for p in s]
    f = []
    for j in range(len(sections) - 1):
        for i in range(n):
            k = (i + 1) % n
            f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    f += [tuple(range(n - 1, -1, -1)), tuple(range((len(sections) - 1) * n, len(sections) * n))]
    me = mesh('loft', v, f, m, smooth=True)
    return me


def wheel(r=.32, w=.2):
    key = 'wheel%s' % r
    if key not in MESHES:
        prof = [(r * .62, -w / 2), (r * .93, -w / 2), (r, -w * .36), (r, w * .36), (r * .93, w / 2), (r * .62, w / 2)]
        o = lathe(prof, plain('#151617', .8), 36)
        h = lathe([(r * .64, w * .1), (r * .64, w * .42), (r * .2, w * .34), (.02, w * .36)], plain('#A8ADB2', .3, .9), 10, smooth=False)
        MESHES[key] = (o.data, h.data)
        D.objects.remove(o), D.objects.remove(h)
    return MESHES[key]


def car(x, y, rot=0, color='#D8DBDD', kind='hatch'):
    """A small hatchback or saloon, about 3.9 m long, nose towards +x before rotation."""
    paint = plain(color, .32, .25, coat=1)
    L, W = (3.85, 1.7) if kind == 'hatch' else (4.35, 1.74)
    # side profile stations: x, sill z, waist z, roof z, half width at waist, half width at roof
    st = [(0, .42, .62, .66, .66, .60), (.06, .28, .74, .80, .76, .66), (.35, .22, .86, 1.10, .82, .66),
          (.8, .2, .90, 1.44, .85, .62), (1.5, .2, .91, 1.50, .85, .62), (2.15, .2, .90, 1.45, .85, .62),
          (2.95, .2, .88, .97, .84, .70), (3.4, .22, .80, .86, .82, .68), (3.75, .28, .66, .72, .74, .62), (3.85, .40, .56, .60, .62, .54)]
    if kind != 'hatch':
        st = [(0, .42, .74, .78, .64, .58), (.06, .28, .84, .90, .76, .66), (.6, .22, .90, .98, .84, .68), (1.2, .2, .92, 1.38, .86, .62),
              (1.9, .2, .92, 1.47, .86, .62), (2.55, .2, .90, 1.41, .86, .62), (3.35, .2, .87, .96, .85, .70), (3.85, .22, .78, .84, .82, .68),
              (4.22, .28, .65, .70, .74, .62), (4.35, .40, .55, .59, .62, .54)]
    rings = []
    for sx, a, b, c, hw, hr in st:
        rings.append([(sx, -hw * .93, a), (sx, -hw, (a + b) / 2), (sx, -hw * .99, b), (sx, -hr, c - .05), (sx, -hr * .75, c), (sx, hr * .75, c), (sx, hr, c - .05), (sx, hw * .99, b), (sx, hw, (a + b) / 2), (sx, hw * .93, a)])
    me = loft(rings, [paint, glass_window('#0E1418')])
    # glasshouse: faces between waist and roof on the cabin stations, plus screens
    n = 10
    lo, hi = (1, 6) if kind == 'hatch' else (2, 6)
    for p in me.polygons:
        j, i = divmod(p.index, n)
        if lo <= j < hi and i in (2, 6):
            p.material_index = 1
        if j in (lo, hi - 1) and i in (3, 4, 5):
            p.material_index = 1
    root = D.objects.new('car', None)
    link(root)
    o = obj(me)
    s = o.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 2
    parts = [o]
    tw, hub = wheel(.31)
    for wx in (.72, L - .72):
        for sy in (-1, 1):
            for q in (tw, hub):
                w = obj(q, (wx, sy * (W / 2 - .13), .31), (math.pi / 2 * sy, 0, 0))
                parts.append(w)
            parts.append(lathe([(.37, 0), (.37, .02)], BLACK(), 28, (wx, sy * (W / 2 - .045), .33), (math.pi / 2, 0, 0)))
    for sy in (-1, 1):
        parts.append(box(L - .22, sy * .56 - .13, .58, .12, .26, .11, plain('#E9EEF2', .1, 0, coat=1), .03))
        parts.append(box(.0, sy * .56 - .12, .68, .1, .24, .13, plain('#8E1B1B', .2, coat=1), .03))
        parts.append(box(L * .62, sy * .9 - .08, .92, .1, .16, .1, paint, .03))
    parts.append(box(L - .06, -.24, .4, .06, .48, .11, WHITE(), .005))
    parts.append(box(.0, -.24, .5, .03, .48, .11, plain('#E6C94A', .5), .005))
    for q in parts:
        q.parent = root
    root.location, root.rotation_euler = (x, y, .02), (0, 0, rot)
    # centre the pivot
    for q in parts:
        q.location.x -= L / 2
    return root


def truck(x, y, rot=0, cab='#D9DDE0', body='#ECECE8', L=7.2, stripe=None):
    """A box-body goods truck, nose towards +x before rotation."""
    root = link(D.objects.new('truck', None))
    parts = []
    A = parts.append
    pc, pb = plain(cab, .35, .1, coat=.8), plain(body, .45)
    B = L - 1.9
    A(box(0, -1.15, 1.0, B, 2.3, 2.35, pb, .03))
    for i in range(int(B / .45)):
        for s in (-1.165, 1.15):
            A(box(.2 + i * .45, s, 1.05, .04, .016, 2.25, pb, 0))
    if stripe:
        for s in (-1.17, 1.152):
            A(box(.0, s, 1.6, B, .018, .35, plain(stripe, .4), 0))
    A(box(0, -.45, .72, L - .6, .9, .2, BLACK(), .01))
    v = [(0, 0), (1.55, 0), (1.62, .5), (1.55, .95), (1.18, 1.85), (.1, 1.95), (0, 1.85)]
    n = len(v)
    pts = [(B + .15 + a, -1.08, .62 + b) for a, b in v] + [(B + .15 + a, 1.08, .62 + b) for a, b in v]
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    A(bevel(obj(mesh('cab', pts, fs, pc)), .08, 4))
    g = glass_window('#0E1418')
    cx = B + .15
    A(obj(mesh('ws', [(cx + 1.565, -.92, 1.66), (cx + 1.565, .92, 1.66), (cx + 1.245, .88, 2.34), (cx + 1.245, -.88, 2.34)], [(0, 1, 2, 3)], g)))
    for s in (-1.095, 1.095):
        A(obj(mesh('sw', [(cx + .35, s, 1.62), (cx + 1.38, s, 1.62), (cx + 1.14, s, 2.3), (cx + .35, s, 2.3)], [(0, 1, 2, 3)], g)))
        A(box(cx + 1.45, s * 1.12 - .06, 1.75, .06, .12, .4, BLACK(), .02))
    for s in (-.8, .55):
        A(box(cx + 1.55, s, .85, .1, .28, .16, plain('#E9EEF2', .1, coat=1), .03))
    A(box(cx + 1.5, -1.05, .45, .18, 2.1, .28, BLACK(), .04))
    tw, hub = wheel(.48, .28)
    for wx in (1.1, B * .42 if L > 8 else None, L - 1.15):
        if wx is None:
            continue
        for sy in (-1, 1):
            for q in (tw, hub):
                A(obj(q, (wx, sy * .96, .48), (math.pi / 2 * sy, 0, 0)))
    for q in parts:
        q.parent = root
        q.location.x -= L / 2
    root.location, root.rotation_euler = (x, y, .02), (0, 0, rot)
    return root


def scooter(x, y, rot=0, color='#5E6A73'):
    root = link(D.objects.new('sc', None))
    ps = []
    c = plain(color, .3, .2, coat=1)
    tw, hub = wheel(.21, .1)
    for wx in (0, 1.22):
        for q in (tw, hub):
            ps.append(obj(q, (wx, 0, .21), (math.pi / 2, 0, 0)))
    ps += [bevel(box(-.25, -.16, .38, .75, .32, .34, c, 0), .09, 4), bevel(box(-.22, -.14, .72, .72, .28, .1, BLACK(), 0), .04, 3), box(.45, -.13, .24, .5, .26, .07, c, .02)]
    ps += [tube([(1.2, 0, .3), (1.02, 0, .72), (.94, 0, 1.0)], .05, c), tube([(.92, -.32, 1.02), (.96, 0, 1.0), (.92, .32, 1.02)], .018, BLACK()), bevel(box(.93, -.2, .3, .08, .4, .55, c, 0), .035, 3)]
    for q in ps:
        q.parent = root
    root.location, root.rotation_euler = (x, y, .02), (0, 0, rot)
    return root


# ── world, camera, render ─────────────────────────────────────────────────────
def world(elev=42, azim=215, strength=.13, haze=1.0, sun=1.0, clouds=False, size=1.2):
    """A physical sky. azim is where the sun stands, clockwise from +y."""
    w = D.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    out, bg, sky = t.nodes.new('ShaderNodeOutputWorld'), t.nodes.new('ShaderNodeBackground'), t.nodes.new('ShaderNodeTexSky')
    kinds = [e.identifier for e in sky.bl_rna.properties['sky_type'].enum_items]
    sky.sky_type = next(k for k in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING') if k in kinds)
    sky.sun_elevation, sky.sun_rotation = math.radians(elev), math.radians(azim)
    sky.sun_size, sky.sun_intensity = math.radians(size), sun
    sky.sun_disc = sun > 0
    for a, v in (('air_density', 1.0), ('dust_density', haze), ('aerosol_density', haze), ('ozone_density', 1.4)):
        if hasattr(sky, a):
            setattr(sky, a, v)
    bg.inputs[1].default_value = strength
    col = sky.outputs[0]
    if clouds:
        co = t.nodes.new('ShaderNodeTexCoord')
        mp = t.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1, 1, 3.4)
        nz = t.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value, nz.inputs['Roughness'].default_value = 1.7, 10, .58
        rp = t.nodes.new('ShaderNodeValToRGB')
        lo, hi = clouds if isinstance(clouds, tuple) else (.52, .74)
        rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = lo, hi
        mx = t.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.inputs[7].default_value = (2.4, 2.45, 2.55, 1)
        t.links.new(co.outputs['Generated'], mp.inputs[0])
        t.links.new(mp.outputs[0], nz.inputs[0])
        t.links.new(nz.outputs[0], rp.inputs[0])
        t.links.new(rp.outputs[0], mx.inputs[0])
        t.links.new(col, mx.inputs[6])
        col = mx.outputs[2]
    t.links.new(col, bg.inputs[0])
    t.links.new(bg.outputs[0], out.inputs[0])


def camera(target, dist, az=-35, pitch=20, lens=50, shift=(0, 0), fstop=None):
    """az turns the camera round the target: 0 looks along +y, negative from the left."""
    a, p = math.radians(az), math.radians(pitch)
    T = Vector(target)
    c = T + Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p))) * dist
    cam = D.cameras.new('cam')
    cam.lens, cam.shift_x, cam.shift_y = lens, *shift
    cam.clip_end = 5000
    o = link(D.objects.new('cam', cam))
    o.location = c
    o.rotation_euler = (T - c).to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = True, dist, fstop
    bpy.context.scene.camera = o
    return o


def render(path, w=1600, h=1200, samples=96, exposure=0, look='AgX - Medium High Contrast', noise=.03, transparent=False):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'CPU', samples, True, noise
    c.use_denoising = True
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 6, 3, 3, 8
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.film_transparent = transparent
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = 'AgX'
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


FRAME = {}
EXPOSURE = {}   # EXPOSURE['v'] = -.3 is a normal sunny day


def frame(lo, hi, az, pitch, lens=50, fill=.9, up=0.0, fstop=None):
    """Ask for a camera that fits this box; aim() places it once the shape of the picture is known."""
    FRAME.update(lo=Vector(lo), hi=Vector(hi), az=az, pitch=pitch, lens=lens, fill=fill, up=up, fstop=fstop)


def aim(w, h, **over):
    from bpy_extras.object_utils import world_to_camera_view as wv
    q = {**FRAME, **over}
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = w, h
    lo, hi = q['lo'], q['hi']
    pts = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    T, d = (lo + hi) / 2, (hi - lo).length * 2
    for i in range(14):
        if s.camera:
            D.objects.remove(s.camera)
        o = camera(T, d, q['az'], q['pitch'], q['lens'], fstop=None)
        bpy.context.view_layer.update()
        c = [wv(s, o, p) for p in pts]
        x0, x1, y0, y1 = min(p.x for p in c), max(p.x for p in c), min(p.y for p in c), max(p.y for p in c)
        R = o.matrix_world.to_3x3()
        span = d / q['lens'] * 36
        sx, sy = (span, span * h / w) if w >= h else (span * w / h, span)
        T = T + R @ Vector((((x0 + x1) / 2 - .5) * sx, ((y0 + y1) / 2 - .5 - q['up']) * sy, 0))
        d *= max((x1 - x0), (y1 - y0)) / q['fill']
    D.objects.remove(s.camera)
    return camera(T, d, q['az'], q['pitch'], q['lens'], fstop=q['fstop'])


def orbit_aim(w, h, turn):
    """The camera for one frame of a turntable: a fixed distance, so the building does not breathe."""
    if 'orbit' not in FRAME:
        far = [aim(w, h, az=FRAME['az'] + a).location.copy() for a in (0, 45, 90, 135)]
        T = (FRAME['lo'] + FRAME['hi']) / 2
        FRAME['orbit'] = (T, max((c - T).length for c in far))
    if bpy.context.scene.camera:
        D.objects.remove(bpy.context.scene.camera)
    T, d = FRAME['orbit']
    return camera(T, d, FRAME['az'] + turn, FRAME['pitch'], FRAME['lens'])


def project(names=None):
    """Anchor positions as percentages of the frame, for labels and flow lines."""
    from bpy_extras.object_utils import world_to_camera_view as wv
    s = bpy.context.scene
    bpy.context.view_layer.update()
    out = {}
    for n, p in ANCHORS.items():
        q = wv(s, s.camera, Vector(p))
        out[n] = (round(q.x * 100, 2), round((1 - q.y) * 100, 2))
    return out


# ── whole buildings (solar first: walls stay pale and plain) ──────────────────
def block(x, y, w, d, floors, fh=3.3, m=None, base=None, bay=3.2, win=(1.7, 1.5), sill_h=.95, z=.3, lit=False, frame=None,
          band=None, faces='flrb', ribbon=False, chajja=True, panes=2, cap=True, skip=()):
    """A flat-roofed building with real window openings. Returns the height of its roof.

    faces: which sides get windows (front, left, right, back). ribbon joins the windows into strips.
    skip: ('f', floor, bay) openings to leave out, for doors and porches."""
    m = m or plaster('#E9E5DC', .3)
    ch = concrete('#D3CFC6', '#B3AEA3')
    fr = frame or plain('#3A3F44', .4, .4)
    box(x - .1, y - .1, 0, w + .2, d + .2, z, base or concrete('#A9A49A', '#837E75'))
    H = fh * floors
    sides = {'f': (Face((x, y, z), (1, 0), w, H), w), 'r': (Face((x + w, y, z), (0, 1), d, H), d),
             'b': (Face((x + w, y + d, z), (-1, 0), w, H), w), 'l': (Face((x, y + d, z), (0, -1), d, H), d)}
    rnd = random.Random(int(x * 7 + y * 3))
    for key, (f, W) in sides.items():
        hs = []
        if key in faces:
            n = max(1, round(W / bay))
            b = W / n
            ww = b - .35 if ribbon else min(win[0], b - .5)
            for a in range(floors):
                for i in range(n):
                    if (key, a, i) not in skip:
                        hs.append((i * b + (b - ww) / 2, a * fh + sill_h, ww, min(win[1], fh - sill_h - .45)))
        wall(f, hs, m)
        for h in hs:
            window(f, *h, fr, panes=panes, sill=ch if not ribbon else None, chajja=ch if chajja else None,
                   lit=(rnd.choice((3, 5, 7)) if lit and rnd.random() < .72 else False))
        if band:
            for a in range(1, floors):
                f.box(0, a * fh - .12, W, .22, 0, .06, band)
    T = z + H
    box(x - .18, y - .18, T - .02, w + .36, d + .36, .18, ch, .015)
    plane(x, y, x + w, y + d, T + .165, concrete('#C2BDB3', '#9A948A'))
    if cap:
        parapet(x, y, w, d, T + .16, .8, m, ch, .16)
    return T + .165


def shed(x, y, w, d, eave=7.5, slope=6, wall_m=None, roof_m=None, base_h=2.4, ridge='x', doors=(), win=True, lit=False, vents=True, skylights=0):
    """A portal-frame shed. ridge='x' leaves one whole roof slope facing the camera.

    Returns f(u, v) for a point on the front slope (u along the ridge, v up the slope, metres) plus the slope length."""
    wm = wall_m or metal_sheet('#D5D8DA', .5, .22, 'x', .02, .3)
    wmy = metal_sheet('#D5D8DA', .5, .22, 'y', .02, .3) if wall_m is None else wall_m
    rm = roof_m or metal_sheet('#CBD0D3', .38, .25, 'x' if ridge == 'x' else 'y', .03, .5)
    ms = plaster('#D9D4CA', .4)
    assert ridge == 'x'
    t = math.radians(slope)
    R = eave + d / 2 * math.tan(t)
    o = .5
    F, Rt = Face((x, y, 0), (1, 0), w, base_h), Face((x + w, y, 0), (0, 1), d, base_h)
    holes = [(a, 0, b, min(c, base_h)) for a, b, c in doors]
    wall(F, holes, ms), wall(Rt, [], ms), wall(Face((x, y + d, 0), (0, -1), d, base_h), [], ms), wall(Face((x + w, y + d, 0), (-1, 0), w, base_h), [], ms)
    up = Face((x, y - .04, base_h), (1, 0), w, eave - base_h)
    hs = [(a, 0, b, c - base_h) for a, b, c in doors if c > base_h]
    if win:
        n = int(w / 6)
        for i in range(n):
            u = (i + .5) * w / n - 1.6
            if not any(a - 3.4 < u < a + b + .2 and c > base_h + (eave - base_h) * .35 for a, b, c in doors):
                hs.append((u, (eave - base_h) * .45, 3.2, 1.1))
    wall(up, hs, wm, .1)
    for h in hs:
        if h[1] > 0:
            window(up, *h, panes=4, lit=5 if lit else False, inset=.05)
    for a, b, c in doors:
        sh = metal_sheet('#8F969B', .5, .12, 'z', .02, .4)
        Face((x, y, 0), (1, 0), w, eave).box(a, 0, b, c, -.2, .04, sh, 0)
    wall(Face((x + w, y + d, base_h), (-1, 0), w, eave - base_h), [], wm)
    for X, s in ((x + w + .04, 1), (x - .04, -1)):
        v = [(X, y, base_h), (X, y + d, base_h), (X, y + d, eave), (X, y + d / 2, R), (X, y, eave)]
        obj(mesh('gable', v, [tuple(range(5)) if s > 0 else tuple(range(4, -1, -1))], wmy))
    lo, k = eave - o * math.tan(t), .06
    for s in (1, -1):
        y0, y1 = (y - o, y + d / 2) if s > 0 else (y + d + o, y + d / 2)
        v = [(x - o, y0, lo), (x + w + o, y0, lo), (x + w + o, y1, R), (x - o, y1, R)]
        v += [(a, b, c + k) for a, b, c in v]
        fs = CUBE if s > 0 else [tuple(reversed(q)) for q in CUBE]
        obj(mesh('roof', v, fs, rm))
    box(x - o, y + d / 2 - .25, R + .02, w + 2 * o, .5, .08, rm, .02)
    box(x - o, y - o - .16, lo - .1, w + 2 * o, .16, .16, plain('#AEB4B8', .5, .5))
    for i in range(int(w / 12) + 1):
        u = x + min(w - .3, .2 + i * 12)
        tube([(u, y - o - .08, lo - .05), (u, y - .1, lo - .6), (u, y - .1, .2)], .06, plain('#C9CCCC', .5))
    if vents:
        for i in range(max(2, int(w / 7))):
            u = x + (i + .5) * w / max(2, int(w / 7))
            lathe([(.22, 0), (.22, .25), (.38, .34), (.42, .52), (.36, .7), (.12, .8)], ALU(), 18, (u, y + d / 2, R + .08))
    c0 = Vector((x, y, eave + k))
    L = d / 2 / math.cos(t)
    for i in range(skylights):
        u = (i + .5) * w / skylights
        a, b = c0 + Vector((u - .5, .6 * math.cos(t), .6 * math.sin(t) + .02)), Vector((0, (L - 1.2) * math.cos(t), (L - 1.2) * math.sin(t)))
        quad([tuple(a), tuple(a + Vector((1, 0, 0))), tuple(a + Vector((1, 0, 0)) + b), tuple(a + b)], plain('#DCE6E8', .3))

    def f(u, v, up_=0.0):
        return tuple(c0 + Vector((u, v * math.cos(t) - up_ * math.sin(t), v * math.sin(t) + up_ * math.cos(t))))
    return f, L


def shed_array(f, slope, u, v, cols, rows, landscape=False):
    """Modules flush on a shed's front slope, from the point (u, v)."""
    g = ALU()
    ux, uy, uz, W, L = modules(f(u, v, .12), cols, rows, slope, 0, .02, landscape)
    o = Vector(f(u, v, .07))
    for k in range(rows):
        for q in (.22, .78):
            s = o + uy * ((k + q) * ((PW if landscape else PL) + .02))
            bar(s, s + ux * W, .04, g)
    return tuple(o + ux * W / 2 + uy * L / 2)


def ground(kind='grass'):
    plane(-900, -400, 900, 900, -.03, grass_ground() if kind == 'grass' else soil())


def road(y0, y1, x0=-90, x1=110, kerb=True):
    """A straight road along x with a dashed centre line."""
    plane(x0, y0, x1, y1, .0, asphalt())
    m = (y0 + y1) / 2
    for i in range(int(x0 // 5), int(x1 // 5)):
        plane(i * 5, m - .06, i * 5 + 2.4, m + .06, .006, plain('#D9D7CF', .8))
    if kerb:
        for y in (y0 - .15, y1):
            box(x0, y, 0, x1 - x0, .15, .13, concrete(), .02)
