"""Scene, lighting and camera for review pictures. Not part of any delivered model."""
import math
import os

import bpy
from mathutils import Matrix, Vector as V


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def use_gpu(index=None):
    """Cycles on the GPUs. AEGIS_GPU picks a device by (part of) its name; 'cpu' forces the CPU."""
    want = os.environ.get("AEGIS_GPU", "3080")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    if want == "cpu":
        sc.cycles.device = "CPU"
        return
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX" and want.lower() in d.name.lower()
    sc.cycles.device = "GPU" if any(d.use for d in p.devices) else "CPU"


def studio(height=5.0, strength=1.0):
    """Overcast valley daylight: soft sky, warm key, cool rim, neutral floor."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .0, (.10, .095, .09, 1)
    e[1].position, e[1].color = 1.0, (.55, .62, .74, 1)
    m = e.new(.49)
    m.color = (.16, .15, .14, 1)
    m = e.new(.52)
    m.color = (.80, .82, .84, 1)
    bg.inputs[1].default_value = .75 * strength

    def sun(rot, power, col, angle):
        d = bpy.data.lights.new("sun", "SUN")
        d.energy, d.color, d.angle = power * strength, col, math.radians(angle)
        o = bpy.data.objects.new("sun", d)
        o.rotation_euler = [math.radians(x) for x in rot]
        sc.collection.objects.link(o)
    sun((52, 0, -38), 3.2, (1, .93, .82), 4)
    sun((60, 0, 150), 1.6, (.75, .86, 1), 8)
    me = bpy.data.meshes.new("floor")
    s = height * 12
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("floor", me)
    mt = bpy.data.materials.new("floor")
    if mt.node_tree is None:
        mt.use_nodes = True
    bs = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (.16, .165, .17, 1)
    bs.inputs["Roughness"].default_value = .7
    me.materials.append(mt)
    sc.collection.objects.link(fl)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    return fl


def person(x, y=0, h=1.75):
    """Grey 1.75 m figure as scale cue."""
    from .geo import Build, R, T
    b = Build("scale_person")
    k = h / 1.75
    with b.at(T(x, y, 0)):
        for s in (-1, 1):
            b.cyl((s * .09, 0, 0), (s * .10, 0, .86 * k), .06, .085, mat="gun")
            b.cyl((s * .24, 0, .80 * k), (s * .19, 0, 1.42 * k), .035, .05, mat="gun")
        b.cyl((0, 0, .84 * k), (0, 0, 1.46 * k), .15, .17, mat="gun")
        with b.at(T(0, 0, 1.62 * k)):
            b.lathe([(0, -.13), (.07, -.10), (.10, 0), (.08, .09), (0, .13)], mat="gun")
    return b.to_object()


def shoot(path, target, yaw=20, pitch=6, dist=None, height=5.0, lens=70, res=(900, 1200),
          samples=48, ortho=False):
    """Render from a camera that looks at `target`; yaw 0 is the front, 90 the character's left."""
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    ob = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(ob)
    t = V(target)
    a, p = math.radians(yaw), math.radians(pitch)
    d = V((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
    cam.lens = lens
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    if dist is None:
        dist = height * 1.12 * lens / 36
    ob.location = t + d * dist
    ob.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.clip_end = 2000
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = height * 1.1
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)


def pose(rig, turns):
    """turns: {bone: (axis, degrees) or [(axis, degrees), ...]} about world axes at the bone head."""
    bpy.context.view_layer.update()
    for name, ts in turns.items():
        pb = rig.pose.bones[name]
        ts = [ts] if isinstance(ts[0], str) else ts
        for ax, deg in ts:
            h = pb.matrix.to_translation()
            r = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) \
                @ Matrix.Translation(-h)
            pb.matrix = r @ pb.matrix
            bpy.context.view_layer.update()
