"""Turn finished PNG renders into the site's pictures, and put page labels where the renders say.

    python final.py pictures <png folder>        -> images/r3d/<scene>.webp (1200) and -640.webp
    python final.py labels <folder with .json>   -> updates the x/y classes of .ig-num and .ig-pin
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def pictures(src):
    from PIL import Image, ImageFilter
    for f in sorted(glob.glob(os.path.join(src, '*.png'))):
        n = os.path.basename(f)[:-4]
        im = Image.open(f).convert('RGB')
        for w, q, tag in ((1200, 74, ''), (640, 70, '-640')):
            a = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            if w < 700:
                a = a.filter(ImageFilter.UnsharpMask(.6, 45, 2))
            o = os.path.join(ROOT, 'images/r3d', n + tag + '.webp')
            a.save(o, quality=q, method=6)
            print(os.path.relpath(o, ROOT), os.path.getsize(o) // 1024, 'KB')


def spread(pts, gap, lo=5, hi=95):
    """Push labels apart until no two are closer than `gap` (in % of the width)."""
    pts = [list(p) for p in pts]
    for _ in range(200):
        moved = False
        for i in range(len(pts)):
            for j in range(i):
                dx, dy = pts[i][0] - pts[j][0], (pts[i][1] - pts[j][1]) * .75
                d = (dx * dx + dy * dy) ** .5 or .01
                if d < gap:
                    k = (gap - d) / 2 / d
                    for q, s in ((i, 1), (j, -1)):
                        pts[q][0] += s * dx * k
                        pts[q][1] += s * dy * k / .75
                    moved = True
        for p in pts:
            p[0], p[1] = min(hi, max(lo, p[0])), min(hi, max(lo, p[1]))
        if not moved:
            break
    return [(round(a), round(b)) for a, b in pts]


def labels(src):
    names, where, missing = {}, {}, []
    for f in glob.glob(os.path.join(HERE, 'pins_*.json')):
        for scene, m in json.load(open(f)).items():
            names.setdefault(scene, {}).update({k.replace('’', "'"): v for k, v in m.items()})
    for f in glob.glob(os.path.join(src, '*.json')):
        where[os.path.basename(f)[:-5]] = json.load(open(f))
    pages = [p for p in glob.glob(ROOT + '/*.html') + glob.glob(ROOT + '/blog/*.html') + glob.glob(ROOT + '/te/*.html')]
    for p in pages:
        s = open(p).read()
        out, at = [], 0
        for m in re.finditer(r'<img[^>]*?r3d/([a-z0-9-]+)\.webp[^>]*>', s):
            scene, end = m[1], s.find('</div>', m.end())
            seg = s[m.end():end]
            if 'ig-num' not in seg and 'ig-pin' not in seg:
                continue
            if scene not in where:
                missing.append((p, scene, 'no render data'))
                continue
            keys = [('pin', k) for k in re.findall(r'class="ig-pin[^"]*"><b>(.*?)</b>', seg)]
            if 'ig-num' in seg:
                ol = re.search(r'<ol>(.*?)</ol>', s[end:end + 9000], re.S)
                keys += [('num', k) for k in re.findall(r'<li><b>(.*?)</b>', ol[1], re.S)]
            pts, ok = [], True
            for kind, k in keys:
                k = k.replace('’', "'").replace('&amp;', '&').replace('&nbsp;', ' ').replace('\xa0', ' ')
                a = names.get(scene, {}).get(('pin: ' if kind == 'pin' else '') + k) or names.get(scene, {}).get(k)
                if a not in where[scene]:
                    missing.append((os.path.relpath(p, ROOT), scene, k, a))
                    ok = False
                else:
                    pts.append(where[scene][a])
            if not ok:
                continue
            pins = keys[0][0] == 'pin'
            it = iter(spread(pts, 26 if pins else 8.5, 16 if pins else 5, 84 if pins else 95))

            def put(q):
                x, y = next(it)
                return re.sub(r'\by\d+\b', 'y%d' % min(y, 92), re.sub(r'\bx\d+\b', 'x%d' % x, q[0]))
            new = re.sub(r'<(?:span|b|i|div)[^>]*class="ig-(?:num|pin)[^"]*"[^>]*>', put, seg)
            out += [s[at:m.end()], new]
            at = end
        if out:
            open(p, 'w').write(''.join(out) + s[at:])
    for x in missing:
        print('MISSING', *x)


if __name__ == '__main__':
    {'pictures': pictures, 'labels': labels}[sys.argv[1]](sys.argv[2])
