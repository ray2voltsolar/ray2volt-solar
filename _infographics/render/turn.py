"""Turntables: a swing of the camera past the front of a model, panels always facing it (solar-360.js plays them).

./r3d.sh turn.py home --check             what stands between the camera and the panels, frame by frame; no render
./r3d.sh turn.py home --preview           frames 0 6 12 18 24 at 480x360, 12 samples, into $R3D_TMP/turn-preview/home
./r3d.sh turn.py home                     the final 25 frames, 720x540, into $R3D_TMP/turn/home. It stops by itself before
                                          r3d.sh's ten minutes are up; run it again and it carries on where it stopped
./r3d.sh turn.py home --pack              frames to images/r3d/turn/home/NN.webp, at most 900 KB for the model

Frame numbers follow the finger: 00 is the view from the right (az 60), 12 from the front, 24 from the left (az -60),
so a higher number is the model turned further to the right.
"""
import argparse
import glob
import importlib
import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.environ.get('R3D_TMP', '/tmp/r3d')
OUT = os.path.join(HERE, '..', '..', 'images', 'r3d', 'turn')
ARC, FRAMES = 60, 25                      # degrees each side of the front, frames in the swing
FILES = ('homes', 'works', 'public')      # looked through in this order for sc_<model>

# Per model, where the defaults do not suit: pitch, lens, fill (share of the width the array may take at its widest),
# only (x0, y0, x1, y1: swing round the modules in this rectangle, where a scene has several arrays),
# up (where the array centre sits above the middle of the picture, as a share of the width), and
# hide (circles x, y, radius on the ground whose contents are left out).
LOOK = dict(pitch=27, lens=50, fill=.7, up=.075, only=(-1e4, -1e4, 1e4, 1e4), hide=())
MODELS = {
    'factory': dict(fill=.88, up=.03, only=(-5, -5, 47, 34)),   # the front shed
}


def find(name):
    """The scene function, importing only as many files as it takes: the others may be half edited."""
    fn = 'sc_' + name.replace('-', '_')
    rest = sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(HERE, '*.py')))
    for m in dict.fromkeys(FILES + tuple(rest)):
        if m in ('lib', 'runner', 'turn', 'pack') or not os.path.exists(os.path.join(HERE, m + '.py')):
            continue
        if fn not in open(os.path.join(HERE, m + '.py')).read():
            continue
        g = importlib.import_module(m)
        if hasattr(g, fn):
            return getattr(g, fn)
    sys.exit('no scene %s in %s' % (fn, HERE))


class Swing:
    """The model on its turntable: one target, one distance, only the angle changes."""

    def __init__(self, name, w, h):
        import lib
        from mathutils import Vector
        self.lib, self.V, self.w, self.h = lib, Vector, w, h
        self.look = {**LOOK, **MODELS.get(name, {})}
        lib.reset()
        find(name)()
        self.scene = lib.bpy.context.scene
        lib.bpy.context.view_layer.update()
        self.mods = [o for o in self.scene.objects if o.data and o.data.name == 'module' and self.inside(o)]
        if not self.mods:
            sys.exit('%s has no modules to turn round' % name)
        half = [(x, y) for x in (-lib.PW / 2, lib.PW / 2) for y in (-lib.PL / 2, lib.PL / 2)]
        self.pts = [o.matrix_world @ Vector((x, y, .02)) for o in self.mods for x, y in half]
        self.lo = Vector([min(p[i] for p in self.pts) for i in range(3)])
        self.hi = Vector([max(p[i] for p in self.pts) for i in range(3)])
        self.centre = (self.lo + self.hi) / 2
        self.dist = self.fit()
        self.gone = self.clear()

    def inside(self, o):
        x0, y0, x1, y1 = self.look['only']
        return x0 < o.matrix_world.translation.x < x1 and y0 < o.matrix_world.translation.y < y1

    def az(self, i):
        return ARC - 2 * ARC * i / (FRAMES - 1)

    def ray(self, az):
        """From the target towards the camera."""
        a, p = self.lib.math.radians(az), self.lib.math.radians(self.look['pitch'])
        m = self.lib.math
        return self.V((m.sin(a) * m.cos(p), -m.cos(a) * m.cos(p), m.sin(p)))

    def fit(self):
        """The nearest distance at which every frame holds the whole array."""
        k, r = 36 / self.look['lens'], 0
        up = self.V((0, 0, 1))
        for i in range(FRAMES):
            back = self.ray(self.az(i))
            x = up.cross(back).normalized()
            y = back.cross(x)
            for p in self.pts:
                q = p - self.centre
                r = max(r, q.dot(back) + abs(q.dot(x)) * 2 / k / self.look['fill'],
                        q.dot(back) + abs(q.dot(y)) * 2 / k / (self.h / self.w - 2 * self.look['up'] - .06))
        return r

    def aim(self, i):
        s = self.scene
        if s.camera:
            self.lib.D.objects.remove(s.camera)
        return self.lib.camera(self.centre, self.dist, self.az(i), self.look['pitch'], self.look['lens'], (0, -self.look['up']))

    def clear(self):
        """Hide what would pass between the camera and the panels: trees, poles and wires. Returns [(name, where, why)]."""
        gone, V = [], self.V
        M = 8                                      # metres round the array that belong to the building: cleared only if in front of the panels

        def span(o):
            c = [o.matrix_world @ V(b) for b in o.bound_box]
            return V([min(p[i] for p in c) for i in range(3)]), V([max(p[i] for p in c) for i in range(3)])

        def hide(o, why):
            if o and not o.hide_render:
                o.hide_render = True
                lo, hi = span(o)
                gone.append((o.name, tuple(round(v, 1) for v in (lo + hi) / 2), why))

        solid = [o for o in self.scene.objects if o.type in ('MESH', 'CURVE') and o.data.name != 'module']
        for o in solid:
            lo, hi = span(o)
            c = (lo + hi) / 2
            if any((c.x - x) ** 2 + (c.y - y) ** 2 < r * r for x, y, r in self.look['hide']):
                hide(o, 'listed')
            elif o.data.name.startswith('tube') and (hi - lo).length > 12 and (
                    lo.x < self.lo.x - M or lo.y < self.lo.y - M or hi.x > self.hi.x + M or hi.y > self.hi.y + M):
                hide(o, 'wire')
        for o in solid:
            if o.data.name.startswith('tuft'):
                o.hide_viewport = True             # rays only: they are still rendered
        self.lib.bpy.context.view_layer.update()
        self.deps = self.lib.bpy.context.evaluated_depsgraph_get()
        k = 36 / self.look['lens']
        for i in range(0, FRAMES, 2):
            back = self.ray(self.az(i))
            cam = self.centre + back * self.dist
            x = V((0, 0, 1)).cross(back).normalized()
            y = back.cross(x)
            rays = [(p - cam, 'panels') for p in self.targets()]
            rays += [(x * (a / 24 * k) + y * ((b / 24 - self.look['up']) * k) - back, 'near') for a in range(-12, 13) for b in range(-9, 10)]
            for d, why in rays:
                for q, near in self.hits(cam, d, why):
                    lo, hi = span(q)
                    c = (lo + hi) / 2
                    if why == 'near' and (near > .6 * self.dist or max(hi - lo) > 60 or
                                          (self.lo.x - M < c.x < self.hi.x + M and self.lo.y - M < c.y < self.hi.y + M)):
                        break
                    if why == 'panels' and not q.data.name.startswith(('tree', 'tube')):
                        break
                    hide(q, why)
                    if not q.data.name.startswith('tree'):     # a pole is many parts: take the whole pole
                        for z in solid:
                            l, h = span(z)
                            e = (l + h) / 2
                            if max(h - l) < 14 and max(h.x - l.x, h.y - l.y) < 3 and abs(e.x - c.x) + abs(e.y - c.y) < 1.8:
                                hide(z, why)
        return gone

    def targets(self):
        """Five points on each module, or on an even pick of them where there are many."""
        return [o.matrix_world @ self.V((x, y, .03)) for o in self.mods[::max(1, len(self.mods) // 40)]
                for x, y in ((0, 0), (-.45, -.9), (.45, -.9), (-.45, .9), (.45, .9))]

    def hits(self, cam, d, why):
        """The objects along a ray, nearest first, up to the panels; hidden ones are passed through."""
        u, end, at = d.normalized(), d.length - .05 if why == 'panels' else 1e4, cam
        for _ in range(12):
            ok, p, _, _, o, _ = self.scene.ray_cast(self.deps, at, u)
            if not ok or (p - cam).length > end or o.data.name == 'module':
                return
            o = o.original
            if not o.hide_render:
                yield o, (p - cam).length
            at = p + u * .01

    def blocked(self, i):
        """What still covers part of the array in this frame: {object: share of the sample points}, from 1.5%."""
        cam, t, n = self.centre + self.ray(self.az(i)) * self.dist, self.targets(), {}
        for p in t:
            for o, _ in self.hits(cam, p - cam, 'panels'):
                n[o.name] = n.get(o.name, 0) + 1
                break
        return {k: '%.0f%%' % (100 * v / len(t)) for k, v in n.items() if v > .015 * len(t)}


def pack(name, src, dest, limit=900, quality=60):
    """PNG frames to webp. The quality comes down only if the model would pass the limit (KB)."""
    from PIL import Image
    files = [os.path.join(src, name, '%02d.png' % i) for i in range(FRAMES)]
    miss = [os.path.basename(f) for f in files if not os.path.exists(f)]
    if miss:
        sys.exit('%s: %d frames missing (%s). Render them first.' % (name, len(miss), ' '.join(miss)))
    im = [Image.open(f).convert('RGB') for f in files]
    if len({i.size for i in im}) > 1:
        sys.exit('%s: frames of different sizes' % name)
    for q in range(quality, 25, -4):
        out = []
        for i in im:
            b = io.BytesIO()
            i.save(b, 'WEBP', quality=q, method=6)
            out.append(b.getvalue())
        kb = sum(map(len, out)) / 1024
        if kb <= limit:
            break
    d = os.path.join(dest, name)
    os.makedirs(d, exist_ok=True)
    for i, b in enumerate(out):
        open(os.path.join(d, '%02d.webp' % i), 'wb').write(b)
    print('%s: %d frames, quality %d, %d KB, %s' % (name, len(out), q, kb, os.path.relpath(d)))
    if kb > limit:
        sys.exit('still over %d KB' % limit)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='+')
    ap.add_argument('--w', type=int, default=0)
    ap.add_argument('--h', type=int, default=0)
    ap.add_argument('--s', type=int, default=0)
    ap.add_argument('--frames', default='', help='only these, such as 0,12,24')
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--pack', action='store_true')
    ap.add_argument('--fresh', action='store_true', help='render again what is already there')
    ap.add_argument('--budget', type=int, default=530, help='seconds after which no new frame is begun')
    ap.add_argument('--src', default='')
    ap.add_argument('--dest', default=OUT)
    o = ap.parse_args()
    began = time.time()
    root = o.src or os.path.join(TMP, 'turn-preview' if o.preview else 'turn')
    if o.pack:
        for n in o.names:
            pack(n, root, o.dest)
        return
    w, h, s = (o.w or 480, o.h or 360, o.s or 12) if o.preview else (o.w or 720, o.h or 540, o.s or 64)
    want = [int(x) for x in o.frames.split(',')] if o.frames else range(0, FRAMES, 6) if o.preview else range(FRAMES)
    took = 0
    for n in o.names:
        todo = [i for i in want if o.fresh or not os.path.exists(os.path.join(root, n, '%02d.png' % i))]
        if not todo and not o.check:
            print(n, 'has all its frames')
            continue
        t = Swing(n, w, h)
        print('%s: %d modules, camera %.1f m from the array centre %s' % (n, len(t.mods), t.dist, tuple(round(v, 1) for v in t.centre)))
        for g in t.gone:
            print('  hidden', *g)
        if o.check:
            for i in range(FRAMES):
                b = t.blocked(i)
                if b:
                    print('  frame %02d (az %+d) panels covered by %s' % (i, t.az(i), b))
            print('  checked', FRAMES, 'frames')
            continue
        os.makedirs(os.path.join(root, n), exist_ok=True)
        for i in todo:
            if time.time() - began + took * 1.2 > o.budget:
                print('time is up; run the same command again for the rest')
                return
            a = time.time()
            t.aim(i)
            p = os.path.join(root, n, '%02d.png' % i)
            q = os.path.join(root, n, 'part.png')          # a frame that was cut short never counts as done
            t.lib.render(q, w, h, s, t.lib.EXPOSURE.get('v', -.3))
            os.replace(q, p)
            took = time.time() - a
            print('  %02d az %+d  %.0f s' % (i, t.az(i), took), flush=True)
    if not o.check:
        print('Final frames:  for i in 1 2 3 4 5 6; do ./r3d.sh turn.py %s; done\nThen:          ./r3d.sh turn.py %s --pack' % ((' '.join(o.names),) * 2))


if __name__ == '__main__':
    main()
