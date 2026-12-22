"""The home and the business behind energy-flow.js. `./r3d.sh flow.py home-noon,home-night`

One fixed camera each, with every corner of the flow lines exported as an anchor. If a camera, a building
or a cable moves, render every state of that building again and copy the new anchors into energy-flow.js
(`flow.py assets` cuts the pictures and prints them).
"""
import homes
from homes import hills, home_site, house_model
from lib import *

AX, AY, COLS = 3.75, .55, 3      # the home's array: 6 modules, about 3.5 kW, to match the 3 kW in the text
CX, CY, HX = 6.4, 6.9, 9.4      # house_model's stair headroom: its front wall carries the equipment


def route(name, *pts):
    """Corners of one flow line, exported as anchors name.0, name.1 and so on."""
    for i, p in enumerate(pts):
        anchor('%s.%d' % (name, i), *p)


def slope_at(o, tilt, u, v, up=.05):
    """A point on a plane of modules whose low left corner is o: u along, v up the slope."""
    t = math.radians(tilt)
    return (o[0] + u, o[1] + v * math.cos(t) - up * math.sin(t), o[2] + v * math.sin(t) + up * math.cos(t))


def lamp(elev, azim, watts, color, size=1.0):
    """A sun lamp: azim is clockwise from +y, as in world()."""
    l = D.lights.new('sun', 'SUN')
    l.energy, l.color, l.angle = watts, hexlin(color)[:3], math.radians(size)
    o = D.objects.new('sun', l)
    e, a = math.radians(elev), math.radians(azim)
    o.rotation_euler = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat('Z', 'Y').to_euler()
    return link(o)


def flat_sky(low, high, strength):
    """A plain sky from the horizon colour to the colour overhead, for cloud, dusk and night."""
    w = D.worlds.new('flat')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    out, bg = t.nodes.new('ShaderNodeOutputWorld'), t.nodes.new('ShaderNodeBackground')
    co, sp, rp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = hexlin(low), hexlin(high)
    rp.color_ramp.elements[1].position = .55
    t.links.new(co.outputs['Generated'], sp.inputs[0])
    t.links.new(sp.outputs['Z'], rp.inputs[0])
    t.links.new(rp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    t.links.new(bg.outputs[0], out.inputs[0])


def light(state, azim):
    """noon, cloudy, evening or night. The sun stands to the right so the wall with the equipment is lit."""
    if state == 'noon':
        world(elev=40, azim=azim)
        EXPOSURE['v'] = -.5
    elif state == 'cloudy':
        flat_sky('#C9CED2', '#E4E8EB', .85)
        lamp(55, azim, .5, '#FFFFFF', 40)
        EXPOSURE['v'] = .5
    elif state == 'evening':
        flat_sky('#CDB4A4', '#8C9DBC', .62)
        lamp(10, 238, 1.5, '#FFC596', 3)
        EXPOSURE['v'] = .95
    elif state == 'dusk':
        flat_sky('#B7A29C', '#7288B2', .46)
        EXPOSURE['v'] = .85
    else:
        flat_sky('#33456B', '#22355C', .8)
        lamp(48, 230, .6, '#9DB8E8', 4)      # clear of its own reflection in the glass
        EXPOSURE['v'] = .3


def home_gear(T, battery, line):
    """Inverter, meter and battery on the headroom wall, under a small canopy, with their pipes."""
    f = Face((CX, CY, T), (1, 0), HX - CX, 2.6)
    white, pipe = plain('#EEF0F0', .3, 0, coat=.5), plain('#D5D5D2', .5)
    f.box(1.12, 2.3, 1.86, .08, -.02, .7, concrete('#D6D2C8', '#B5AFA3'))
    f.box(1.3, 1.2, .78, .92, .03, .22, white, .04)
    f.box(1.49, 1.72, .4, .22, .251, .004, plain('#15191C', .15), 0)
    f.box(1.33, 1.33, .72, .028, .251, .004, plain('#F0A202', .4), 0)
    f.box(2.42, 1.28, .46, .64, .03, .18, plain('#6B747B', .5), .015)
    f.box(2.5, 1.52, .3, .28, .211, .004, plain('#DDE3E2', .3), 0)
    f.box(2.08, 1.58, .34, .06, .05, .06, pipe, 0)
    if battery:
        f.box(1.24, .06, .9, 1.02, .05, .34, white, .045)
        f.box(1.28, .95, .82, .022, .391, .004, plain('#2E8B57', .4), 0)
        f.box(1.66, 1.08, .06, .12, .1, .06, pipe, 0)
    # the array's cable reaches the wall on a tray, then drops to the inverter
    o = (AX, AY, T + 1.8)
    W, S = COLS * (PW + .022), 2 * (PL + .022)
    corner = slope_at(o, 14, W + .06, S - .1, -.05)
    path = [corner, f.at(.1, 2.36, .08), f.at(1.69, 2.36, .08)]
    tube(path, .035, GALV(), 8), tube([path[2], f.at(1.69, 2.1, .14)], .03, pipe, 8)
    route('pv', slope_at(o, 14, .5, PL + .01), slope_at(o, 14, W + .03, PL + .01), slope_at(o, 14, W + .03, S - .1), f.at(.1, 2.36, .1), f.at(1.69, 2.36, .72), f.at(1.69, 1.9, .26))
    c = T + 1.02
    tube([f.at(2.08, 1.1, .04), f.at(2.97, 1.1, .04)], .025, pipe, 8)
    route('load', f.at(1.9, 1.4, .26), f.at(2.2, 1.12, .1), f.at(2.98, 1.12, .1), (9.53, CY - .5, c), (9.53, 5.35, c), (9.93, 5.35, T - .02), (10.1, 5.35, T - .65), (9.62, 5.35, T - 1.95))
    route('grid', f.at(2.0, 1.62, .26), f.at(2.65, 1.62, .22), f.at(2.65, 2.2, .1), (HX + .02, CY + .3, T + 2.35), *line)
    anchor('inverter', *f.at(1.69, 1.83, .26))
    route('batt', f.at(1.69, 1.45, .26), f.at(1.69, .5, .4))
    return f


def flow_home(state, battery=False):
    lit = state in ('evening', 'night')
    real = homes.raised_array, homes.tube, homes.water_tank
    top = []

    def array(x, y, z, c, r, tilt, front):
        top.append(z)
        return real[0](AX, AY, z, COLS, 2, 14, 1.8)
    home_site(lit)
    # this file runs its own cables, and a tank would stand behind the grid label
    homes.raised_array, homes.tube, homes.water_tank = array, lambda *a, **k: None, lambda *a, **k: None
    try:
        house_model(False, lit)
    finally:
        homes.raised_array, homes.tube, homes.water_tank = real
    T = top[0]
    e = power_pole(10.25, 6.7, 10.3, -.35)
    a, b, c = e[0]
    home_gear(T, battery, [(a, b, c), (a + 1.7, b + 3, c - .22), (a + 3.4, b + 6, c - .4)])
    for p in e:
        sagline(p, (p[0] + 34, p[1] + 60, p[2]), 1.2)
    sagline(e[0], (HX + .02, CY + .3, T + 2.35), .12, .016)
    if lit:
        point(CX + 1.7, CY - .55, T + 2.2, 22, '#FFDDB0', .06)      # the lamp under the canopy
    light(state, 200)
    frame((4.2, 1.0, T - .6), (10.05, 6.4, T + 2.9), az=28, pitch=31, lens=50, fill=.98, up=-.068)


def business(state, battery=False):
    """The right-hand end of a 98 kW shed, with its inverters, generator, battery and transformer yard."""
    lit = state == 'evening'
    ground()
    plane(-30, -13, 66, 34, .01, concrete('#B7B3AA', '#918C83'))
    road(-25, -16)
    X = 38
    f, _ = shed(0, 0, X, 25, 5.4, 10, doors=((25.2, 4.4, 4.0),), lit=lit)
    shed_array(f, 10, 1.4, .55, 32, 5)
    o = f(1.4, .55, .12)
    W = 32 * (PW + .02)
    # inverter station: a plinth, a frame and a small roof, facing the yard
    ix, iy = X + 1.6, 2.6
    st, white = GALV(), plain('#EEF0F0', .3, 0, coat=.5)
    box(ix, iy, 0, 5.0, 1.5, .22, concrete())
    for u in (.15, 4.85):
        bar((ix + u, iy + .9, .2), (ix + u, iy + .9, 3.0), .1, st)
    q = Face((ix, iy + .85, 0), (1, 0), 5, 3)
    q.box(.1, 2.95, 4.8, .1, -.5, 1.5, metal_sheet('#D5D8DA', .5, .22, 'x', .02, .3))
    for v in (1.0, 2.2):
        bar((ix + .1, iy + .85, v), (ix + 4.9, iy + .85, v), .06, st)
    for i in range(3):
        u = .4 + i * 1.5
        q.box(u, .95, 1.15, 1.45, .06, .36, white, .05)
        q.box(u + .32, 1.8, .5, .26, .421, .005, plain('#15191C', .15), 0)
        q.box(u + .05, 1.16, 1.05, .035, .421, .005, plain('#F0A202', .4), 0)
    g0 = .06
    v, iz = 2 * (PL + .02) + PL + .01, iy + .45
    route('pv', slope_at(o, 10, W - 13.2, v), slope_at(o, 10, W + .05, v), slope_at(o, 10, W + .05, 2.4), (X + .1, iz, 5.6), (X + .1, iz, 1.75), (ix + .5, iz, 1.75))
    route('load', (ix + .9, iz, 1.5), (ix + .9, iy - 1.0, g0), (X + .1, iy - 1.0, g0), (X + .1, iy - 1.0, 2.6), (X + .06, -.12, 2.6), (30.6, -.12, 2.6))
    # generator in its acoustic canopy
    gx, gy = X - 1.2, -4.6
    g = plain('#B9B49F', .5)
    box(gx - .3, gy - .3, 0, 5.2, 2.3, .25, concrete())
    box(gx, gy, .3, 4.6, 1.7, 2.0, g, .06)
    k = Face((gx, gy, .3), (1, 0), 4.6, 2)
    for i in range(9):
        k.box(.25, .4 + i * .13, 1.1, .05, .002, .03, plain('#4A4C48', .7), 0)
    for u in (1.7, 3.1):
        k.box(u, .2, 1.25, 1.6, .002, .02, plain('#A9A48F', .5), .01)
    tube([(gx + 4.0, gy + .85, 2.2), (gx + 4.0, gy + .85, 3.2), (gx + 4.25, gy + .85, 3.4)], .09, plain('#6E7174', .5, .6), 10)
    anchor('inverter', ix + 2.48, iz, 1.93)
    route('dg', (gx + 4.62, gy + .85, .7), (ix + 2.48, gy + .85, g0), (ix + 2.48, iy - .6, g0), (ix + 2.48, iz, 1.5))
    if battery:
        bx, by = X + 5.0, -4.5
        box(bx - .25, by - .25, 0, 3.9, 2.7, .25, concrete())
        box(bx, by, .3, 3.4, 2.2, 2.4, white, .05)
        b = Face((bx, by, .3), (1, 0), 3.4, 2.4)
        for i in range(3):
            b.box(.14 + i * 1.05, .15, 1.0, 2.0, .002, .03, plain('#E3E6E6', .4), .012)
            b.box(1.0 + i * 1.05, .95, .05, .4, .034, .04, plain('#55606A', .4), .005)
        b.box(.03, 2.24, 3.34, .06, .034, .005, plain('#2E8B57', .4), 0)
        route('batt', (ix + 3.98, iz, 1.5), (ix + 3.98, iy - .8, g0), (bx + 1.5, by + 1.1, 2.75))
    transformer(X + 5.6, 11.0)
    tx = X + 6.8
    route('grid', (ix + 4.55, iz, 1.6), (ix + 5.7, iz + .3, g0), (tx - 1.2, 10.8, g0), (tx - 1.2, 10.8, 3.2), (tx, 10.8, 4.5), (tx, 11.0, 8.4), (X + 8.0, 11, 8.45), (X + 9.6, 12.95, 8.2), (X + 11.2, 14.9, 8.05))
    for q in (-.85, -.3, .3, .85):
        sagline((X + 8.0 + q, 11, 8.45), (X + 40 + q, 50, 9.5), 1.2)
        sagline((X + 5.6 + q, 11, 8.45), (X + 8.0 + q, 11, 8.45), .06)
    compound_wall([(-30, 31), (66, 31)], 1.8, plaster('#D9D4CA', .4))
    for i in range(16):
        obj(tree_mesh('bush', i % 3), (14 + i * 3.1, 29.6 + .3 * math.sin(i * 2), .02), (0, 0, i), 1.2 + .25 * math.sin(i * 5))
    for x, y, z, k in ((20, 40, .7, 'mango'), (30, 45, .8, 'neem'), (38, 38, .6, 'neem'), (47, 44, .75, 'mango'), (55, 37, .6, 'neem'), (60, 46, .8, 'mango')):
        tree(x, y, k, z)
    hills()


def business_scene(state, battery=False):
    business(state, battery)
    if state == 'evening':
        for x, y, z, w in ((27.4, -1.2, 4.8, 160), (35, -1.2, 4.6, 110), (42.1, 2.2, 2.75, 90), (45.5, 10, 7, 160)):
            point(x, y, z, w, '#FFDDB0', .1)
    light('dusk' if state == 'evening' else state, 220)
    frame((22.5, 0, 1.5), (47.4, 8.5, 8), az=27, pitch=29, lens=50, fill=.95, up=.034)


# Each state is rendered without a battery. The -batt scenes add the cabinet and are only used for a
# small patch round it, which the page lays over the picture on a hybrid system.
STATES = {'home': ('noon', 'cloudy', 'evening', 'night'), 'business': ('noon', 'cloudy', 'evening')}
PATCH = {'home': (64, 30, 18, 24), 'business': (55, 70, 45, 30)}      # left, top, width, height in %
for _b, _f in (('home', flow_home), ('business', business_scene)):
    for _s in STATES[_b]:
        globals()['sc_flow_%s_%s' % (_b, _s)] = lambda f=_f, s=_s: f(s)
        globals()['sc_flow_%s_%s_batt' % (_b, _s)] = lambda b=_b, f=_f, s=_s: (f(s, True), patch_only(b))


def assets(out='../../images/r3d/flow', tag=''):
    """Cut the finished renders into the webp files the page uses, and print the flow lines for energy-flow.js."""
    import json
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    os.makedirs(out, exist_ok=True)
    for b, states in STATES.items():
        x, y, w, h = PATCH[b]
        cuts = []
        for s in states:
            im = Image.open('%s/flow-%s-%s%s.png' % (TMP, b, s, tag)).convert('RGB')
            W, H = im.size
            im.save('%s/%s-%s.webp' % (out, b, s), quality=78, method=6)
            im.resize((720, 540), Image.LANCZOS).save('%s/%s-%s-720.webp' % (out, b, s), quality=76, method=6)
            box = tuple(round(v) for v in (W * x / 100, H * y / 100, W * (x + w) / 100, H * (y + h) / 100))
            c = Image.open('%s/flow-%s-%s-batt%s.png' % (TMP, b, s, tag)).convert('RGB').crop(box)
            # keep only what the cabinet changes, with a soft edge that never reaches a cut side
            d = ImageChops.difference(c, im.crop(box)).convert('L').filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 9 else 0)
            m = d.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(4))
            e = Image.new('L', m.size, 0)
            n = round(W / 60)
            ImageDraw.Draw(e).rectangle((n, n, m.width if x + w == 100 else m.width - n, m.height if y + h == 100 else m.height - n), fill=255)
            m = ImageChops.multiply(m, e.filter(ImageFilter.GaussianBlur(n / 3)))
            c.putalpha(m)
            cuts.append(c)
        strip = Image.new('RGBA', (cuts[0].width, cuts[0].height * len(cuts)))
        for i, c in enumerate(cuts):
            strip.paste(c, (0, i * c.height))
        strip.save('%s/%s-battery.webp' % (out, b), quality=80, method=6)
        flows = {}
        for k, v in json.load(open('%s/flow-%s-noon-batt%s.json' % (TMP, b, tag))).items():
            if k == 'inverter':
                print(b, 'inverter:', v)
            elif '.' in k:
                flows.setdefault(k.split('.')[0], []).append([round(q, 1) for q in v])
        print(b, 'battery:', list(PATCH[b]))
        for k in flows:
            print('                %s: %s,' % (k, flows[k]))


def patch_only(b):
    """Render just the part of the frame that the battery cut-out uses."""
    x, y, w, h = PATCH[b]
    r = bpy.context.scene.render
    r.use_border, r.border_min_x, r.border_max_x = True, x / 100 - .005, min(1, (x + w) / 100 + .005)
    r.border_min_y, r.border_max_y = max(0, 1 - (y + h) / 100 - .005), 1 - y / 100 + .005


def several(names, extra):
    """Render a few scenes one after another in one turn of the lock."""
    import sys
    from runner import run
    for n in names.split(','):
        sys.argv = ['flow.py', 'flow-' + n, *extra]
        run(globals())


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['assets']:
        assets(*sys.argv[2:])
    else:
        several(sys.argv[1].replace('flow-', ''), sys.argv[2:])
