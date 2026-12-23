"""Noon, cloud, evening and night for stage.py."""
from lib import *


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


def light(state):
    if state == 'noon':
        world(elev=46, azim=222)
        EXPOSURE['v'] = -.68
    elif state == 'cloudy':
        flat_sky('#B9C0C6', '#D3D9DE', 1.0)
        lamp(55, 222, .4, '#FFFFFF', 40)
        EXPOSURE['v'] = .3
    elif state == 'evening':
        flat_sky('#B99A98', '#6F86B8', .95)
        lamp(9, 245, .7, '#FFB98C', 6)
        EXPOSURE['v'] = .45
    else:
        flat_sky('#33466E', '#22335C', 1.0)
        lamp(48, 215, .55, '#9DB8E8', 6)
        EXPOSURE['v'] = .75
