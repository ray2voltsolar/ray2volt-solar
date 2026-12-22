"""The home and the business behind energy-flow.js. `./r3d.sh flow.py flow-home-noon`

One fixed camera each. If the camera, a building or a piece of equipment moves, render every state
of that building again and run `flow_assets.py`-style export at the foot of this file (see README line below).
"""
import homes
from homes import far_houses, hills, home_site, house_model, treeline
from lib import *

COLS = 5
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
    elif state == 'cloudy':
        flat_sky('#C9CED2', '#E4E8EB', .85)
        lamp(55, azim, .5, '#FFFFFF', 40)
        EXPOSURE['v'] = -.45
    elif state == 'evening':
        flat_sky('#C9A08C', '#7387AD', .3)
        lamp(9, 250, 1.1, '#FFB27A', 3)
        EXPOSURE['v'] = .1
    else:
        flat_sky('#2C3A58', '#1B2A4A', .16)
        lamp(48, 300, .16, '#9DB8E8', 2)
        EXPOSURE['v'] = .35


def home_gear(T, battery):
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
    o = (1.05, .7, T + 1.75)
    W, S = COLS * (PW + .022), 2 * (PL + .022)
    corner = slope_at(o, 14, W + .06, S - .1, -.05)
    path = [corner, f.at(.1, 2.36, .08), f.at(1.69, 2.36, .08)]
    tube(path, .035, GALV(), 8), tube([path[2], f.at(1.69, 2.1, .14)], .03, pipe, 8)
    route('pv', slope_at(o, 14, .55, PL + .01), slope_at(o, 14, W + .03, PL + .01), slope_at(o, 14, W + .03, S - .1), f.at(.1, 2.36, .1), f.at(1.69, 2.36, .72), f.at(1.69, 1.9, .26))
    c = T + 1.02
    tube([f.at(2.08, 1.1, .04), f.at(2.97, 1.1, .04)], .025, pipe, 8)
    route('load', f.at(1.9, 1.4, .26), f.at(2.2, 1.12, .1), f.at(2.98, 1.12, .1), (9.53, CY - .5, c), (9.53, .07, c), (9.3, -.32, T - .1), (8.6, -.3, T - 1.2))
    route('grid', f.at(2.0, 1.62, .26), f.at(2.65, 1.62, .22), f.at(2.65, 2.2, .1), (HX + .02, CY + .3, T + 2.35))
    route('batt', f.at(1.69, 1.45, .26), f.at(1.69, .5, .4))
    return f


def flow_home(state, battery=False):
    lit = state in ('evening', 'night')
    real, pipe = homes.raised_array, homes.tube
    top = []

    def array(x, y, z, c, r, tilt, front):
        top.append(z)
        return real(1.05, .7, z, COLS, 2, 14, 1.75)
    homes.raised_array, homes.tube = array, lambda *a, **k: None
    try:
        home_site(lit)
        house_model(False, lit)
    finally:
        homes.raised_array, homes.tube = real, pipe
    T = top[0]
    home_gear(T, battery)
    P = (11.0, 6.2)
    e = power_pole(*P, 10.4, -.35)
    for p in e:
        sagline(p, (p[0] + 34, p[1] + 60, p[2]), 1.2)
    sagline(e[0], (HX + .02, CY + .3, T + 2.35), .12, .016)
    route('wire', e[0], (e[0][0] + 1.7, e[0][1] + 3, e[0][2] - .22), (e[0][0] + 3.4, e[0][1] + 6, e[0][2] - .4))
    light(state, 200)
    frame((1.0, .5, T - 1.0), (11.35, 6.2, T + 3), az=28, pitch=29, lens=50, fill=.975, up=-.055)


def business(state, battery=False):
    """The right-hand end of a 98 kW shed, with its inverters, generator, battery and transformer yard."""
    lit = state == 'evening'
    ground()
    plane(-30, -13, 66, 34, .01, concrete('#B7B3AA', '#918C83'))
    road(-25, -16)
    X = 38
    f, L = shed(0, 0, X, 25, 5.4, 10, doors=((25.2, 4.4, 4.0),), lit=lit)
    c = shed_array(f, 10, 1.4, .55, 32, 5)
    del c
    o = f(1.4, .55, .12)
    W, S = 32 * (PW + .02), 5 * (PL + .02)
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
    g0, u2 = .06, ix + 2.5
    tube([(X + .1, 6.5, 6.3), (X + .1, 6.5, .1)], .06, st, 8)
    route('pv', slope_at(o, 10, W - 13.2, 2 * (PL + .02) + PL + .01), slope_at(o, 10, W + .05, 2 * (PL + .02) + PL + .01), (X + .1, 6.9, 6.3), (X + .1, 6.9, g0), (u2 + .3, 6.9, g0), (u2 + .3, iy + 1.3, 3.1), (u2 + .1, iy + .45, 2.0))
    route('load', (ix + .9, iy + .45, 1.6), (ix + .9, iy - .9, g0), (X + .2, iy - .9, g0), (X + .1, iy - .9, 2.6), (X + .06, -.12, 2.6), (30.6, -.12, 2.6))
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
    route('dg', (gx + 2.6, gy + .9, 2.35), (gx + 2.6, gy + 2.6, g0), (ix + 1.9, gy + 2.6, g0), (ix + 1.9, iy + .45, 1.5))
    anchor('generator', gx + 1.0, gy, 1.0)
    if battery:
        bx, by = X + 5.0, -4.5
        box(bx - .25, by - .25, 0, 3.9, 2.7, .25, concrete())
        box(bx, by, .3, 3.4, 2.2, 2.4, white, .05)
        b = Face((bx, by, .3), (1, 0), 3.4, 2.4)
        for i in range(3):
            b.box(.14 + i * 1.05, .15, 1.0, 2.0, .002, .03, plain('#E3E6E6', .4), .012)
            b.box(1.0 + i * 1.05, .95, .05, .4, .034, .04, plain('#55606A', .4), .005)
        b.box(.03, 2.24, 3.34, .06, .034, .005, plain('#2E8B57', .4), 0)
        route('batt', (ix + 3.9, iy + .45, 1.6), (ix + 3.9, iy - 1.1, g0), (bx + 1.9, by + 3.2, g0), (bx + 1.9, by + 1.1, 2.75))
    transformer(X + 5.6, 11.0)
    tx = X + 6.8
    route('grid', (ix + 4.2, iy + .45, 1.9), (ix + 4.2, iy + 2.6, g0), (tx - 1.2, 10.8, g0), (tx - 1.2, 10.8, 3.2), (tx, 10.8, 4.5), (tx, 11.0, 8.4))
    for q in (-.85, -.3, .3, .85):
        sagline((X + 8.0 + q, 11, 8.45), (X + 40 + q, 50, 9.5), 1.2)
        sagline((X + 5.6 + q, 11, 8.45), (X + 8.0 + q, 11, 8.45), .06)
    route('wire', (X + 8.0, 11, 8.45), (X + 9.6, 12.95, 8.2), (X + 11.2, 14.9, 8.05))
    compound_wall([(-30, 31), (66, 31)], 1.8, plaster('#D9D4CA', .4))
    for i in range(16):
        obj(tree_mesh('bush', i % 3), (14 + i * 3.1, 29.6 + .3 * math.sin(i * 2), .02), (0, 0, i), 1.2 + .25 * math.sin(i * 5))
    for x, y, z, k in ((20, 40, .7, 'mango'), (30, 45, .8, 'neem'), (38, 38, .6, 'neem'), (47, 44, .75, 'mango'), (55, 37, .6, 'neem'), (60, 46, .8, 'mango')):
        tree(x, y, k, z)
    hills()


def business_scene(state, battery=False):
    business(state, battery)
    light(state, 220)
    frame((22.5, 0, 1.5), (46.5, 8.5, 8), az=27, pitch=29, lens=50, fill=.945, up=.02)


# Each state is rendered without a battery. The -batt scenes add the cabinet and are only used for a
# small patch round it, which the page lays over the picture on a hybrid system.
for _s in ('noon', 'cloudy', 'evening', 'night'):
    globals()['sc_flow_home_' + _s] = lambda s=_s: flow_home(s)
    globals()['sc_flow_home_%s_batt' % _s] = lambda s=_s: flow_home(s, True)
for _s in ('noon', 'cloudy', 'evening'):
    globals()['sc_flow_business_' + _s] = lambda s=_s: business_scene(s)
    globals()['sc_flow_business_%s_batt' % _s] = lambda s=_s: business_scene(s, True)


if __name__ == '__main__':
    from runner import run
    run(globals())
