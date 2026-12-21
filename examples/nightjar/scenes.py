"""Nightjar. Original miniature railway and tabletop sets. Run in a new background Blender session."""

import argparse
import sys
import time
from pathlib import Path
from math import sin, cos, pi, radians as rad, atan2, sqrt, exp
import random

import bpy
from mathutils import Vector, Matrix
import numpy as np


LENGTH = {
    "summit": 146,
    "approach": 88,
    "berth": 110,
    "morning": 102,
    "clock": 90,
    "ticket": 78,
    "night": 85,
    "alarm": 84,
}
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("shot", choices=LENGTH)
p.add_argument("out", type=Path)
p.add_argument("--frames", default="none")
p.add_argument("--percent", default=32, type=int)
p.add_argument("--samples", default=8, type=int)
p.add_argument("--cpu", action="store_true")
p.add_argument("--fonts", type=Path)
p.add_argument("--prints", type=Path)
p.add_argument("--save", action="store_true")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
    p.error("Start a fresh background session with factory settings.")
if not 10 <= a.percent <= 100 or not 1 <= a.samples <= 512:
    p.error("Use 10..100 percent and 1..512 samples.")
shot = a.shot
total = LENGTH[shot]


def requested(spec):
    if spec == "none":
        return []
    if spec == "all":
        return list(range(1, total + 1))
    frames = set()
    for item in spec.split(","):
        qs = [int(i) for i in item.split("-")]
        if not (1 <= qs[0] <= qs[-1] <= total) or len(qs) > 2:
            raise ValueError("Frame out of range")
        frames.update(range(qs[0], qs[-1] + 1))
    return sorted(frames)


selected = requested(a.frames)
out = a.out.resolve()
out.mkdir(exist_ok=False, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
if not a.cpu:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for api in ["OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"]:
        try:
            prefs.compute_device_type = api
            prefs.refresh_devices()
            for device in prefs.devices:
                device.use = device.type == api
            if any(i.use for i in prefs.devices):
                sc.cycles.device = "GPU"
                break
        except (TypeError, ValueError, RuntimeError):
            continue
print("Engine", sc.cycles.device, flush=True)
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 3
sc.cycles.transparent_max_bounces = 9
sc.cycles.sample_clamp_indirect = 3.0
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02 if a.samples >= 24 else 0.04
sc.render.fps = 25
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = a.percent
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 10
sc.render.use_persistent_data = True
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.42
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.25
sc.frame_start = 1
sc.frame_end = total
rng = random.Random(57)
U = rng.uniform
pick = rng.choice
TAU = pi * 2


def col(code):
    if not isinstance(code, str):
        return tuple(code) + (1.0,) * (4 - len(code))
    return tuple(((int(code[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)) + (
        1.0,
    )


def bg(hue, amount):
    wr = bpy.data.worlds.new("Bounce")
    sc.world = wr
    if wr.node_tree is None:
        wr.use_nodes = True
    wr.node_tree.nodes.get("Background").inputs[0].default_value = col(hue)
    wr.node_tree.nodes.get("Background").inputs[1].default_value = amount


def mat(name, color, rough=0.46, metal=0, light=0, bump=0, freq=18, tint=None, sheen=0):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    s = n.get("Principled BSDF")
    for k, v in (
        ("Base Color", col(color)),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Sheen Weight", sheen),
    ):
        s.inputs[k].default_value = v
    if light:
        s.inputs["Emission Color"].default_value = col(tint or color)
        s.inputs["Emission Strength"].default_value = light
    if bump:
        tex = n.new("ShaderNodeTexCoord")
        pat = n.new("ShaderNodeTexNoise")
        pat.inputs["Scale"].default_value = freq
        pat.inputs["Detail"].default_value = 4.0
        link(tex.outputs["Object"], pat.inputs["Vector"])
        node = n.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = bump
        node.inputs["Distance"].default_value = 0.21 / freq
        link(pat.outputs["Fac"], node.inputs["Height"])
        link(node.outputs[0], s.inputs["Normal"])
        tex.location = (-980, -100)
        pat.location = (-750, -100)
        node.location = (-430, -100)
    m.diffuse_color = col(color)
    return m


def flat(name, color, amp=1):
    m = mat(name, color)
    n = m.node_tree.nodes
    e = n.new("ShaderNodeEmission")
    e.inputs[0].default_value = col(color)
    e.inputs[1].default_value = amp
    m.node_tree.links.new(e.outputs[0], n.get("Material Output").inputs[0])
    try:
        m.cycles.emission_sampling = "NONE"
    except TypeError:
        pass
    return m


def group(name):
    global scene_group
    scene_group = bpy.data.collections.new(name)
    sc.collection.children.link(scene_group)


def put(name, data, loc=(0, 0, 0), parent=None, rot=None):
    ob = bpy.data.objects.new(name, data)
    scene_group.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    return ob


def mesh(
    name, vs, fs, m=None, loc=(0, 0, 0), parent=None, rot=None, bevel=0, smooth=False, segments=3
):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    return finish(me, name, m, loc, parent, rot, bevel, smooth, segments)


def finish(me, name, m, loc, parent, rot, bevel, smooth, segments=3):
    if m is not None:
        me.materials.append(m)
    ob = put(name, me, loc, parent, rot)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    if bevel:
        b = ob.modifiers.new("Roundover", "BEVEL")
        b.width = bevel
        b.segments = segments
        b.harden_normals = True
        b.limit_method = "ANGLE"
        b.angle_limit = 0.48
        ob.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return ob


CB_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def cubeverts(x, y, z):
    return [
        (u * x * 0.5, v * y * 0.5, t * z * 0.5)
        for t in (-1, 1)
        for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]


def box(name, loc, size, m, b=0, parent=None, rot=None, seg=3):
    return mesh(name, cubeverts(*size), CB_F, m, loc, parent, rot, b, False, seg)


def cyl(name, loc, r, h, m, b=0, parent=None, rot=None, n=48, r2=None):
    vs = [
        (x * cos(i * TAU / n), x * sin(i * TAU / n), z)
        for z, x in [(-h / 2, r), (h / 2, r if r2 is None else r2)]
        for i in range(n)
    ]
    fs = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [
        tuple(reversed(range(n))),
        tuple(range(n, 2 * n)),
    ]
    ob = mesh(name, vs, fs, m, loc, parent, rot, b)
    for i in range(n):
        ob.data.polygons[i].use_smooth = True
    return ob


def tube(name, points, r, m, parent=None, cyclic=False, bezier=False, res=2):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 8
    cu.bevel_depth = r
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    s = cu.splines.new("BEZIER" if bezier else "POLY")
    if bezier:
        s.bezier_points.add(len(points) - 1)
        for p, pt in zip(s.bezier_points, points):
            p.co = pt
            p.handle_left_type = p.handle_right_type = "AUTO"
    else:
        s.points.add(len(points) - 1)
        for p, pt in zip(s.points, points):
            p.co = (*pt, 1)
    s.use_cyclic_u = cyclic
    cu.materials.append(m)
    return put(name, cu, parent=parent)


def ring(name, loc, r, thick, m, parent=None, rot=None, n=90):
    ob = tube(
        name,
        [(cos(i * TAU / n) * r, sin(i * TAU / n) * r, 0) for i in range(n)],
        thick,
        m,
        parent,
        True,
        res=3,
    )
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    return ob


def faceplate(name, loc, size, r, depth, m, parent=None, rot=None, b=0.0, step=10):
    x, y = size[0] / 2, size[1] / 2
    if r > min(x, y) + 0.000001:
        raise ValueError("Radius exceeds size of " + name)
    profile = []
    for k, (h, v) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for i in range(step + 1):
            t = pi / 2 * (k + i / step)
            profile.append((h * (x - r) + r * cos(t), v * (y - r) + r * sin(t)))
    n = len(profile)
    vs = [(u, v, z) for z in (-depth / 2, depth / 2) for u, v in profile]
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    fs.extend([tuple(reversed(range(n))), tuple(range(n, n * 2))])
    return mesh(name, vs, fs, m, loc, parent, rot, b)


def block(name, items, m, parent=None):
    vs = []
    fs = []
    for loc, size in items:
        k = len(vs)
        vs.extend((x + loc[0], y + loc[1], z + loc[2]) for x, y, z in cubeverts(*size))
        fs.extend(tuple(i + k for i in row) for row in CB_F)
    if vs:
        return mesh(name, vs, fs, m, parent=parent)


fonts = {}


def text(
    name,
    body,
    loc,
    h,
    m,
    parent=None,
    rot=None,
    font="arialbd",
    spacing=1.0,
    align="CENTER",
    width=None,
):
    cu = bpy.data.curves.new(name, "FONT")
    if a.fonts and (a.fonts / (font + ".ttf")).is_file():
        if font not in fonts:
            fonts[font] = bpy.data.fonts.load(str((a.fonts / (font + ".ttf")).resolve()))
        cu.font = fonts[font]
    cu.body = body
    cu.size = h
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.space_character = spacing
    cu.resolution_u = 6
    cu.materials.append(m)
    ob = put(name, cu, loc, parent, rot)
    if width:
        b = ob.bound_box
        w = b[4][0] - b[0][0]
        if w > 0:
            ob.scale.x = width / w
    return ob


def aim(obj, target, roll=0):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_matrix()
        @ Matrix.Rotation(rad(roll), 3, "Z")
    ).to_euler()


def area(name, loc, target, power, color, w, h=None, spread=158):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = power
    d.color = col(color)[:3]
    d.shape = "RECTANGLE"
    d.size = w
    d.size_y = h or w
    d.spread = rad(spread)
    ob = put(name, d, loc)
    aim(ob, target)
    return ob


def sun(name, position, power, color, angle=4):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = power
    d.color = col(color)[:3]
    d.angle = rad(angle)
    ob = put(name, d, position)
    aim(ob, (0, 0, 0))
    return ob


def point(name, loc, watts, color, radius=0.1, parent=None):
    d = bpy.data.lights.new(name, "POINT")
    d.energy = watts
    d.shadow_soft_size = radius
    d.color = col(color)[:3]
    return put(name, d, loc, parent)


def camera(lens, stop=None):
    d = bpy.data.cameras.new("Portrait")
    d.lens = lens
    d.sensor_fit = "VERTICAL"
    d.sensor_height = 36.0
    d.clip_start = 0.01
    d.clip_end = 20000
    if stop:
        d.dof.use_dof = True
        d.dof.aperture_fstop = stop
        d.dof.aperture_blades = 9
    ob = put("Picture", d)
    sc.camera = ob
    return ob


def k(o, prop, f, mode="BEZIER"):
    o.keyframe_insert(data_path=prop, frame=f)
    ad = o.id_data.animation_data
    if o != o.id_data:
        prop = o.path_from_id(prop)
    if not ad or not ad.action:
        return
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(ad.action_slot)
            if not bag:
                continue
            for fc in bag.fcurves:
                if fc.data_path != prop:
                    continue
                for key in fc.keyframe_points:
                    if key.co.x != f:
                        continue
                    key.interpolation = mode
                    if mode == "BEZIER":
                        key.handle_left_type = key.handle_right_type = "AUTO_CLAMPED"


def pose(cam, f, loc, tgt, roll=0, focus=None, lens=None, mode="BEZIER"):
    cam.location = loc
    aim(cam, tgt, roll)
    if lens is not None:
        cam.data.lens = lens
        k(cam.data, "lens", f, mode)
    cam.data.dof.focus_distance = (Vector(focus or tgt) - cam.location).length
    k(cam, "location", f, mode)
    k(cam, "rotation_euler", f, mode)
    k(cam.data.dof, "focus_distance", f, mode)


FRONT = (pi / 2, 0, 0)
SIDE = (pi / 2, 0, pi / 2)
group("00   House")

if shot in ("summit", "approach", "night", "berth", "morning"):
    """Travel sets share a livery, a curve and the same mountain silhouettes."""
    ruby = mat("Vermilion enamel", "D63022", 0.26, 0.42, 0.036)
    red = mat("Oxblood", "831920", 0.34, 0.36, 0.019)
    coal = mat("Running gear", "142131", 0.38, 0.6)
    cream = mat("Parchment enamel", "FFDA9D", 0.33, 0.45, 0.05)
    brass = mat("Inlaid stripe", "FFAF48", 0.27, 0.68, 0.08)
    tin = mat("Windscreen trim", "9CA4A2", 0.28, 0.8)
    glass = mat("Deep blue glass", "173246", 0.13, 0.65, 0.12)
    luma = 1 if shot == "summit" else 3.8
    pane = [mat("Warm room", "FFBC6B", 0.25, 0.23, i * luma) for i in (0.28, 0.58, 1.0)]
    lamp = mat("Tungsten", "FFE196", 0.19, 0.08, 9 if shot == "summit" else 24)
    iron = mat("Iron", "29313A", 0.37, 0.72)
    sill = mat("Sleeper", "443135", 0.86)
    steel = mat("Rail head", "A6BAC6", 0.25, 0.78)

    def skyline(name, colors, z0, z1, y=2100, parent=None):
        m = flat(name, colors[0][1])
        n = m.node_tree.nodes
        link = m.node_tree.links.new
        tx = n.new("ShaderNodeTexCoord")
        sep = n.new("ShaderNodeSeparateXYZ")
        ramp = n.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.interpolation = "EASE"
        for j, (t, c, power) in enumerate(colors):
            e = cr.elements[j] if j < 2 else cr.elements.new(t)
            e.position = t
            e.color = tuple(v * power for v in col(c)[:3]) + (1.0,)
        link(tx.outputs["Generated"], sep.inputs[0])
        link(sep.outputs["Z"], ramp.inputs[0])
        link(ramp.outputs["Color"], n.get("Emission").inputs["Color"])
        me = mesh(
            name,
            [(-21000, y, z0), (21000, y, z0), (21000, y, z1), (-21000, y, z1)],
            [(0, 1, 2, 3)],
            m,
            parent=parent,
        )
        me.visible_shadow = False
        roof = flat(name + " pole", colors[-1][1], colors[-1][2])
        cap = mesh(
            name + " high",
            [(-21000, y, z1), (21000, y, z1), (21000, y, 11000), (-21000, y, 11000)],
            [(0, 1, 2, 3)],
            roof,
            parent=parent,
        )
        cap.visible_shadow = False
        return me

    def curve_y(x, radius=0):
        return 0 if not radius else x * x / (2 * radius)

    def follow(ob, u, radius, level=0):
        ob.location = (u, curve_y(u, radius), level)
        ob.rotation_euler.z = atan2(u, radius) if radius else 0

    def rails(lo, hi, radius=0, level=0):
        group("Track    |    continuous rails")
        for y in (-0.92, 0.92):
            for h, w, m in [(0.11, 0.09, iron), (0.19, 0.073, steel)]:
                pts = [(x, y + curve_y(x, radius), level + h) for x in np.arange(lo, hi + 1, 0.85)]
                tube("Rail", pts, w, m, res=1)
        parts = []
        for x in np.arange(lo, hi, 0.69):
            parts.append(((x, curve_y(x, radius), level + 0.035), (0.34, 3.1, 0.15)))
        block("Ties", parts, sill)

    def line_train(x0, speed, number=5, radius=0, level=0.27, windows=9):
        group("Nightjar    |    coaches")
        cars = []
        for j in range(number):
            root = put(("Locomotive" if j == 0 else "Sleeping car") + " %02d" % j, None)
            cars.append(root)
            root.empty_display_type = "CUBE"
            root.empty_display_size = 0.4
            for f in range(-4, total + 11, 10):
                u = x0 + speed * (f - 1) - 15.98 * j
                follow(root, u, radius, level)
                k(root, "location", f, "LINEAR")
                k(root, "rotation_euler", f, "LINEAR")
            for shift in (-5.25, 5.25):
                box("Suspension", (shift, 0, 0.64), (3.7, 3.02, 0.51), iron, 0.09, root)
                for dx in (-1, 1):
                    cyl("Axle", (shift + dx, 0, 0.5), 0.51, 3.28, coal, 0.035, root, FRONT, n=28)
                    for side in (-1, 1):
                        cyl(
                            "Bearing",
                            (shift + dx, side * 1.65, 0.53),
                            0.17,
                            0.12,
                            tin,
                            0.022,
                            root,
                            FRONT,
                            n=24,
                        )
            box("Chassis", (0, 0, 0.96), (15.74, 3.51, 0.71), coal, 0.16, root)
            box("Coach", (0, 0, 2.46), (15.61, 3.78, 3.37), ruby, 0.36, root, seg=6)
            box("Roof", (0, 0, 3.93), (15.27, 3.55, 0.68), red, 0.3, root, seg=6)
            if j:
                box("Connector", (8.0, 0, 2.38), (0.86, 3.14, 2.72), coal, 0.16, root)
            for xx in (-4.3, 0, 4.3):
                box("Vent", (xx, 0, 4.28), (2.7, 1.7, 0.24), iron, 0.09, root)
                block(
                    "Louvers",
                    [((xx + 0.27 * i, 0, 4.42), (0.12, 1.3, 0.03)) for i in range(-4, 5)],
                    tin,
                    root,
                )
            for side in (-1, 1):
                yy = 1.89 * side
                box("Waist stripe", (0, yy, 1.22), (15.07, 0.04, 0.09), brass, 0.012, root)
                box("Waist line", (0, yy, 1.37), (15.07, 0.04, 0.03), cream, 0, root)
                box("Window ribbon", (0, yy, 2.84), (15.06, 0.037, 1.51), cream, 0.018, root)
                for i in range(windows):
                    xx = -6.15 + i * 12.3 / (windows - 1)
                    if not j and xx > 2.7:
                        continue
                    faceplate(
                        "Frame",
                        (xx, yy * 1.014, 2.84),
                        (1.23, 1.14),
                        0.18,
                        0.054,
                        coal,
                        root,
                        FRONT,
                        step=4,
                    )
                    m = pick(pane + [glass, glass]) if j else glass
                    faceplate(
                        "Compartment",
                        (xx, yy * 1.031, 2.84),
                        (1.04, 0.96),
                        0.13,
                        0.036,
                        m,
                        root,
                        FRONT,
                        step=4,
                    )
                    if m != glass:
                        box(
                            "Shade",
                            (xx, yy * 1.047, 3.18),
                            (1.02, 0.027, U(0.10, 0.36)),
                            pick([red, ruby, cream]),
                            0.01,
                            root,
                        )
                        box(
                            "Divider",
                            (xx + 0.26, yy * 1.047, 2.85),
                            (0.046, 0.027, 0.89),
                            iron,
                            0,
                            root,
                        )
                if not j:
                    faceplate(
                        "Cab glass",
                        (5.28, yy * 1.016, 2.86),
                        (3.5, 1.22),
                        0.19,
                        0.072,
                        glass,
                        root,
                        FRONT,
                        step=4,
                    )
                    for sep in (4.35, 6.25):
                        box(
                            "Cab pillars",
                            (sep, yy * 1.045, 2.86),
                            (0.12, 0.04, 1.27),
                            cream,
                            0.01,
                            root,
                        )
                if side < 0:
                    text(
                        "Signature",
                        "N I G H T J A R",
                        (-0.55, yy * 1.03, 1.78),
                        0.43,
                        cream,
                        root,
                        FRONT,
                        "arialbd",
                        1.28,
                    )
                for x in (-7.15, 7.15):
                    box("Door seal", (x, yy * 1.018, 2.42), (0.065, 0.028, 2.65), iron, 0, root)
            if j == 0:
                faceplate(
                    "Nose trim",
                    (7.796, 0, 2.86),
                    (3.32, 1.37),
                    0.35,
                    0.068,
                    cream,
                    root,
                    SIDE,
                    0.022,
                )
                for y in (-0.736, 0.736):
                    faceplate(
                        "Windshield",
                        (7.854, y, 2.87),
                        (1.375, 1.07),
                        0.21,
                        0.075,
                        glass,
                        root,
                        SIDE,
                        0.023,
                    )
                    tube(
                        "Wiper",
                        [(7.901, y - 0.42, 2.41), (7.915, y + 0.42, 2.78)],
                        0.026,
                        coal,
                        root,
                    )
                for y, z, rr in [(0, 1.72, 0.46), (-1.13, 1.38, 0.19), (1.13, 1.38, 0.19)]:
                    for x, r, ma in [
                        (7.84, rr, tin),
                        (7.96, rr * 0.91, coal),
                        (8.04, rr * 0.81, brass),
                        (8.1, rr * 0.72, lamp),
                    ]:
                        cyl(
                            "Headlight",
                            (x, y, z),
                            r,
                            0.157,
                            ma,
                            0.022,
                            root,
                            (0, pi * 0.5, 0),
                            n=70,
                        )
                box("Buffer", (7.89, 0, 0.83), (0.45, 3.57, 0.32), coal, 0.09, root)
                if shot != "summit":
                    point("Thrown light", (9.4, 0, 1.7), 775, "FFDB91", 0.72, root)
                for h in (2.05, 2.14):
                    for sy in (-1, 1):
                        tube(
                            "Wing",
                            [(7.856, 0.41 * sy, h - 0.12), (7.89, 1.51 * sy, h + 0.1)],
                            0.034,
                            brass,
                            root,
                        )
            else:
                box("Running board", (0, -1.77, 0.8), (14.5, 0.33, 0.133), coal, 0.033, root)
        return cars

    def landscape(
        seed, xc, y, base, top, extent, deep, colors, fac=1, parent=None, snow=True, nx=201, ny=62
    ):
        """Raised relief with separate scree, broken snowline, crags and shadow faces."""
        rand = np.random.default_rng(seed)

        def cells(nx, ny, ux, uy):
            arr = rand.uniform(-1, 1, (uy + 1, ux + 1))
            xx = np.linspace(0, ux - 0.001, nx)
            yy = np.linspace(0, uy - 0.001, ny)
            xi = xx.astype(int)
            yi = yy.astype(int)
            fx = xx - xi
            fy = yy - yi
            fx = fx * fx * (3 - 2 * fx)
            fy = fy * fy * (3 - 2 * fy)
            dx = arr[:, xi] * (1 - fx) + arr[:, xi + 1] * fx
            return dx[yi] * (1 - fy[:, None]) + dx[yi + 1] * fy[:, None]

        def fractal(ux, uy):
            return sum(cells(nx, ny, ux * 2**i, uy * 2**i) * 0.53**i for i in range(5))

        x, z = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny))
        ridge = 0.66 + 0.06 * fractal(6, 2)
        r = abs(x) * 1.03 + abs(z - ridge) * 1.35
        mass = np.maximum(0, 1 - r)
        ripples = fractal(12, 5)
        crags = fractal(25, 4)
        height = (
            mass**1.04 + 0.125 * ripples + 0.045 * crags + 0.044 * np.cos(x * 22 + z * 6.6)
        ) * fac
        height *= np.minimum(1, np.maximum(0, (1 - abs(x)) * 9))
        xx = xc + x * extent + fractal(9, 4) * extent * 0.014
        yy = y + z * deep + fractal(8, 4) * deep * 0.04
        zz = base + (top - base) * height
        rows = np.column_stack((xx.ravel(), yy.ravel(), zz.ravel()))
        mask = fractal(18, 6) * 0.062
        fs = []
        indices = []
        for iy in range(ny - 1):
            for ix in range(nx - 1):
                j = iy * nx + ix
                for tri in ((j, j + 1, j + nx + 1), (j, j + nx + 1, j + nx)):
                    fs.append(tri)

        def cut(ts):
            vs = rows[np.asarray(ts)]
            ax, ay, az = np.cross(vs[:, 1] - vs[:, 0], vs[:, 2] - vs[:, 0]).T
            nz = abs(az) / np.maximum(1e-6, np.sqrt(ax * ax + ay * ay + az * az))
            ht = (vs[:, :, 2].mean(axis=1) - base) / (top - base)
            score = ht + 0.47 * nz + np.repeat(mask[:-1, :-1].ravel(), 2)
            return np.where(
                (score > 1.015) & snow,
                2,
                np.where((score > 0.87) & snow, 3, np.where((nx > 0) & (ax > 0), 1, 0)),
            )

        indices = cut(fs)
        ob = mesh("Mountain %d" % seed, rows.tolist(), fs, None, parent=parent)
        for c in colors:
            ob.data.materials.append(c)
        ob.data.polygons.foreach_set("material_index", indices.astype(np.int32))
        return ob

    def alpine(parent=None):
        def family(shades, fog, strength):
            return [mat("Mountain", q, 0.92, 0.0, strength, 0, tint=fog) for q in shades]

        far = family(("6E6382", "887289", "FFF7ED", "ECC7BD"), "F69A85", 0.36)
        mid = family(("404365", "525477", "FFF5EC", "E99A87"), "E98C7F", 0.19)
        near = family(("262F49", "303D54", "D9E5EF", "AE96A5"), "B47788", 0.092)
        front = family(("1C303E", "153044", "A9C9DE", "7D8392"), "6A6582", 0.052)
        landscape(112, -630, 815, -180, 459, 920, 490, far, parent=parent)
        landscape(113, 50, 770, -148, 326, 630, 560, far, parent=parent)
        landscape(35, -357, 420, -146, 291, 408, 305, mid, parent=parent, nx=315, ny=94)
        landscape(65, -131, 337, -82, 125, 370, 196, mid, parent=parent)
        landscape(64, 151, 368, -132, 245, 385, 235, near, parent=parent)
        landscape(13, -398, 206, -100, 162, 370, 214, near, parent=parent)
        landscape(14, -263, 99, -117, 48, 293, 177, front, parent=parent, snow=False)
        landscape(18, 95, 92, -114, 55, 273, 167, front, parent=parent, snow=False)

    def morning_sky(parent=None):
        skyline(
            "First light",
            [
                (0, "FF7559", 1.65),
                (0.36, "FF8856", 2.3),
                (0.44, "FFB15F", 2.85),
                (0.565, "88AFD5", 0.94),
                (0.65, "4585B6", 0.76),
                (1, "305C8B", 0.86),
            ],
            -1100,
            3150,
            2100,
            parent,
        )
        sun("Dawn   /   east", (-160, -45, 74), 7.2, "FFB881", 6)
        sun("Sky   /   west", (220, 80, 110), 1.4, "A8CEFD", 21)
        bg("BCCDF9", 0.61)

    def firs(name, points, materials, parent=None):
        vs = []
        fs = []
        idx = []
        for x, y, z, h in points:
            rr = h * U(0.089, 0.171)
            for t in range(7):
                low = z + h * (0.026 + t * 0.135)
                rad = rr * (1 - t * 0.123)
                high = z + h * (0.408 + t * 0.098)
                n = 8
                k = len(vs)
                offset = U(0, 1)
                for j in range(n):
                    a = offset + j * TAU / n
                    r = rad * U(0.72, 1.25)
                    vs.append((x + r * cos(a), y + r * sin(a), low + U(-0.036, 0.036) * h))
                vs.append((x + U(-0.18, 0.18) * rad, y + U(-0.18, 0.18) * rad, high))
                i = rng.randrange(len(materials))
                for j in range(n):
                    fs.append((k + j, k + (j + 1) % n, k + n))
                    idx.append(i if rng.random() < 0.89 else max(0, i - 1))
        ob = mesh(name, vs, fs, parent=parent)
        for m in materials:
            ob.data.materials.append(m)
        ob.data.polygons.foreach_set("material_index", np.asarray(idx, dtype=np.int32))
        return ob


if shot in ("approach", "berth"):
    """A night skyline made from architecture, lit windows and structure."""

    def cityscape(parent=None, dx=0, wide=135, tint=1, close=True):
        group("City    |    last lights")
        blockm = [
            mat("Buildings " + str(i), c, 0.65, 0.25, 0.15, tint="37577A")
            for i, c in enumerate(["122638", "1B3852", "1F3B50", "253C50", "182F4A", "142B47"])
        ]
        roofs = mat("Roof", "1F303B", 0.49, 0.45)
        ledge = mat("Cornices", "39495D", 0.5, 0.38)
        gold = [
            flat("Apartment", q, tint * w)
            for q, w in [
                ("6E92AC", 0.74),
                ("C6E3EE", 2.2),
                ("FAC18B", 2.36),
                ("F7B069", 1.14),
                ("F3AD55", 4.35),
                ("7496B0", 0.68),
            ]
        ]
        beacon = flat("Beacon", "FF4117", 5.2)
        rows = {m: [] for m in [*blockm, roofs, ledge, *gold, beacon]}
        for row, depth in enumerate(([18, 37, 65, 107, 162] if close else [59, 85, 125, 174])):
            x = -wide + dx
            while x < wide + dx:
                w = U(7.3, 15.4)
                y = depth + U(-3.2, 4.1)
                x += w / 2
                h = U(10, 23) + row * 3 + U(0, row * row * 2.35)
                if row and rng.random() < 0.12:
                    h += U(9, 26)
                if not row and close:
                    h *= 0.59
                d = U(5, 11)
                zz = -16.0
                hull = pick(blockm)
                rows[hull].append(((x, y + d / 2, (zz + h) / 2), (w, d, h - zz)))
                rows[ledge].append(((x, y + d / 2, h + 0.2), (w + 0.3, d + 0.24, 0.41)))
                rows[roofs].append(((x, y + d / 2, h + 1), (w * 0.65, d * 0.66, 2.13)))
                if row > 1 and rng.random() < 0.46:
                    rows[roofs].append(((x, y + d / 2, h + 3), (0.17, 0.17, 7)))
                    rows[beacon].append(((x, y + d / 2, h + 6.7), (0.36, 0.36, 0.36)))
                spacing = U(1.49, 2.81)
                a = U(0.78, 0.91) * spacing
                hh = U(0.62, 1.58)
                bright = U(0.21, 0.66)
                main = pick(gold)
                for z in np.arange(-7.46, h - 0.75, 3.2):
                    if row < 2 and rng.random() < 0.52:
                        rows[ledge].append(((x, y - 0.1, z + 0.99), (w, 0.28, 0.18)))
                    for xx in np.arange(
                        x - w / 2 + spacing * 0.65, x + w / 2 - spacing * 0.45, spacing
                    ):
                        if rng.random() > bright:
                            continue
                        matl = main if rng.random() < 0.67 else pick(gold)
                        rows[matl].append(((xx, y - 0.09, z), (a, 0.09, hh)))
                        if row == 0 and rng.random() < 0.7:
                            rows[roofs].append(((xx, y - 0.15, z), (0.07, 0.06, hh)))
                    if row <= 1:
                        for yy in np.arange(y + 0.75, y + d - 0.75, 1.82):
                            if rng.random() < bright:
                                rows[main].append(((x + w / 2 + 0.05, yy, z), (0.08, 1.42, hh)))
                x += w / 2 + U(0.15, 2.91)
        for m, items in rows.items():
            block(m.name, items, m, parent)

    def nocturne(tone=0.55):
        bg("658DC8", tone)
        sun("Long cool key", (-4, -6, 6), 1.8, "77ACFF", 11)
        sun("Edge", (14, 27, 31), 2.35, "B9DCFF", 8)
        skyline(
            "Evening",
            [
                (0, "6A677F", 0.62),
                (0.194, "375579", 1.26),
                (0.33, "162D55", 1.1),
                (0.52, "0C162D", 0.75),
                (1, "0C173C", 0.82),
            ],
            -550,
            2700,
            1860,
        )


if shot in ("ticket", "clock", "alarm"):
    """Objects for the two tactile inserts."""
    if not a.prints:
        p.error("Run prints.py first and supply --prints")

    def art(name, f, base="FFDEAA", shine=0.0):
        m = mat(name, base, 0.55, 0.02, shine, 0.25, 93)
        im = bpy.data.images.load(str((a.prints / f).resolve()))
        im.pack()
        im.filepath = "//" + f
        n = m.node_tree.nodes
        src = n.new("ShaderNodeTexImage")
        src.image = im
        src.extension = "EXTEND"
        sh = n.get("Principled BSDF")
        m.node_tree.links.new(src.outputs[0], sh.inputs["Base Color"])
        m.node_tree.links.new(src.outputs[0], sh.inputs["Emission Color"])
        return m

    def uv(obj, coords):
        me = obj.data
        layer = me.uv_layers.new(name="Ink")
        uv = np.asarray(coords, dtype=np.float32)
        indices = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", indices)
        layer.data.foreach_set("uv", uv[indices].ravel())
        return obj

    def screw(loc, s, parent=None):
        x, y, z = loc
        cyl("Countersink", (x, y, z), s * 1.38, s * 0.21, black, s * 0.075, parent, n=37)
        cyl("Stainless", (x, y, z + s * 0.21), s, s * 0.366, nickel, s * 0.12, parent, n=40)
        box(
            "Slot",
            (x, y, z + s * 0.414),
            (s * 1.43, s * 0.19, s * 0.044),
            black,
            0.002,
            parent,
            (0, 0, U(0, pi)),
        )

    def wing(x, y, z, s, m, parent=None):
        def fill(pts):
            mesh(
                "Wings",
                [(x + u * s, y - v * s, z) for u, v in pts],
                [tuple(range(len(pts)))],
                m,
                parent=parent,
            )

        fill(
            [
                (-98, -21),
                (-24, -19),
                (0, 2),
                (24, -19),
                (98, -21),
                (74, -7),
                (33, -7),
                (0, 26),
                (-33, -7),
                (-74, -7),
            ]
        )
        for t in (-1, 1):
            fill([(t * u, v) for u, v in [(37, -1), (68, -1), (53, 8), (27, 8)]])
        fill([(0, -38), (5, -24), (19, -20), (5, -16), (0, -2), (-5, -16), (-19, -20), (-5, -24)])

    black = mat("Onyx", "10151B", 0.34, 0.45)
    red = mat("Vermilion", "B6291A", 0.296, 0.58, 0, 0.19, 83)
    nickel = mat("Brushed metal", "ABACA8", 0.34, 0.89, 0, 0.19, 71)
    gold = mat("Champagne", "FFC281", 0.225, 0.88, 0, 0.16, 51)
    dark = mat("Slate", "162538", 0.39, 0.59, 0, 0.32, 63)
    flap = mat("Flap", "192433", 0.63, 0.21)
    letter = mat("Ivory", "FFE7B7", 0.35, 0.4, 0.26)
    ruby = mat("Lamp", "FF671B", 0.24, 0.11, 4.7)


if shot == "summit":
    """Arc viaduct and first view of the valley."""
    group("01    |    Above the clouds")
    morning_sky()
    alpine()
    sc.view_settings.exposure = -0.43
    disk = flat("Disk", "FFE7A9", 11)
    sunbg = cyl("Early sun", (-185, 1470, 494), 83, 1, disk, 0, None, FRONT, n=120)
    sunbg.visible_shadow = False
    warm = flat("Vapour", "FFAA6F", 1.79)
    haze = flat("Vapour thin", "FFD99F", 2.75)
    for j in range(34):
        x = U(-1540, 1120)
        zz = U(305, 803)
        w = U(49, 330)
        h = U(1.8, 15)
        shape = [
            (x - w, 1520, zz),
            (x - w * 0.53, 1520, zz + h * 0.37),
            (x - w * 0.42, 1520, zz + h * 0.71),
            (x - w * 0.24, 1520, zz + h * 0.64),
            (x - w * 0.17, 1520, zz + h),
            (x + w * 0.27, 1520, zz + h * 0.74),
            (x + w * 0.36, 1520, zz + h * 0.51),
            (x + w, 1520, zz + h * 0.18),
            (x + w * 0.6, 1520, zz - h * 0.11),
            (x - w * 0.34, 1520, zz - h * 0.32),
        ]
        o = mesh("Stratus", shape, [tuple(range(len(shape)))], pick([warm, haze]))
        o.visible_shadow = False
    group("02    |    Stone viaduct")
    stone = mat("Stone", "B7876B", 0.89, 0, 0, 0.27, 4)
    trim = mat("Masonry", "DCA87C", 0.92, 0, 0, 0.22, 5)
    shadows = mat("Stone seam", "694E49", 0.89)
    rings = [
        mat("Arch stone", q, 0.92, 0, 0, 0.27, 5) for q in ("C3916B", "B47C5F", "DEAA7E", "CEA17A")
    ]
    R = 170.0
    spacing = 16.0

    def arch(x):
        root = put("Span", None)
        follow(root, x, R)
        pts = []
        for i in range(45):
            t = i * pi / 44
            pts.append((-6.65 * cos(t), -9.64 + 6.65 * sin(t)))
        pts = [(-8.25, -9.64)] + pts + [(8.25, -9.64), (8.25, -0.59), (-8.25, -0.59)]
        n = len(pts)
        vs = [(x, y, z) for y in (-2.64, 2.64) for x, z in pts]
        fs = [tuple(range(n)), tuple(reversed(range(n, n * 2)))] + [
            (i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)
        ]
        mesh("Barrel", vs, fs, stone, parent=root)
        for side in (-1, 1):
            y = side * 2.67
            for i in range(23):
                t0 = i * pi / 23 + 0.002
                t1 = (i + 1) * pi / 23 - 0.002
                vv = [
                    (-r * cos(t), y + dx, -9.64 + r * sin(t))
                    for dx in (-0.101, 0.101)
                    for t, r in [(t0, 6.63), (t0, 7.50), (t1, 7.50), (t1, 6.63)]
                ]
                mesh("Voussoir", vv, CB_F, pick(rings), parent=root)
        x = -8.0
        box("Buttress", (x, 0, -23.4), (2.78, 5.32, 28.2), stone, 0.055, root)
        box("Foot", (x, 0, -31), (3.59, 6.36, 27.2), stone, 0.09, root)
        for z in (-9.83, -17.98, -26.21):
            box("Impost", (x, 0, z), (3.66, 6.42, 0.52), trim, 0.04, root)
        for z, w, h, ma in [
            (-0.67, 5.86, 0.44, trim),
            (-0.98, 5.62, 0.19, shadows),
            (-0.23, 5.33, 0.44, stone),
        ]:
            box("Parapet", (0, 0, z), (16.44, w, h), ma, 0.043, root)

    for ix in np.arange(-72, 85, 16.0):
        arch(ix)
    for y in (-2.51, 2.51):
        for z, thick in [(0.1, 0.21), (0.41, 0.044), (0.78, 0.048), (1.09, 0.067)]:
            tube(
                "Parapet rail",
                [(x, curve_y(x, R) + y, z) for x in range(-72, 82)],
                thick,
                steel if z > 1 else iron,
                res=1,
            )
        block(
            "Parapet posts",
            [((x, curve_y(x, R) + y, 0.58), (0.095, 0.1, 1.1)) for x in np.arange(-72, 84, 1.45)],
            iron,
        )
    rails(-86, 82, R)
    line_train(-23.5, 0.464, 6, R)
    group("04    |    Valley")
    pine = [
        mat("Larch", q, 0.92, 0.02, 0.035, tint="727D9C")
        for q in ("163D3E", "10534C", "276557", "354E48")
    ]
    glow = [
        mat("Ridge", q, 0.95, 0.02, 0.18, tint="A498BD") for q in ("314859", "2E465F", "47586C")
    ]
    grass = mat("Meadow", "213A33", 0.88, 0, 0.17, tint="5B7284")
    box("Valley floor", (0, 0, -45), (335, 370, 4), grass)
    firs("Distant larches", [(U(-159, 123), U(14, 130), -43, U(16, 31)) for i in range(1850)], glow)
    firs("East ridge", [(U(8, 114), U(31, 98), -38, U(25, 34)) for i in range(450)], glow)
    firs("Forest", [(U(-104, 91), U(-35, -5), U(-47, -39), U(17, 32)) for i in range(1020)], pine)
    firs(
        "Forest   /   against lens",
        [(U(-37, -5), U(-36, -20), U(-40, -29), U(10, 25)) for i in range(56)],
        pine,
    )
    firs("West edge", [(U(21, 43), U(-46, -33), U(-30, -20), U(13, 23)) for i in range(29)], pine)
    firs("Parallax", [(U(-20, 44), U(-42, -28), -44, U(22, 36)) for i in range(320)], pine)
    firs(
        "Pines above the ravine",
        [
            (7.56, -25, -30, 34.3),
            (6.5, -26.5, -30, 31),
            (23, -32, -35, 38.2),
            (26, -34, -33, 41.5),
            (15, -43, -33, 34),
            (12, -44, -33, 31.2),
            (32, -42, -31, 37),
        ],
        pine,
    )
    group("05   |    Crane")
    cam = camera(30, 0.29)
    pose(cam, 1, (16, -31, -4), (-11, 0, 2.2), -3, (-11, 0, 2.2), 29)
    pose(cam, 28, (20, -38, 1), (-5, 0, 2.4), -1.2, (-5, 0, 2.4), 28)
    pose(cam, 80, (22, -54, 9), (6, 1, 6), 0.2, (6, 0, 2), 27.5)
    pose(cam, 146, (21, -62, 12), (11, 2, 8.7), 0, (11, 0, 2), 28)


elif shot == "approach":
    """Start on the inspection lamp, travel with the cab and let it overtake the lens."""

    nocturne(0.74)
    cityscape(None, -35, 145, 1.4)
    group("Station    |   Platform three")
    ground = mat("Wet basalt", "1C2433", 0.23, 0.42, 0, 0.185, 4.0)
    grid = mat("Riveted iron", "1B3038", 0.34, 0.69)
    road = mat("Underpass", "1A2936", 0.37, 0.36)
    bricks = mat("Tile", "796556", 0.39, 0.13)
    yellow = mat("Platform line", "FFA34B", 0.34, 0.47, 0.11)
    signboard = mat("Platform signs", "12253C", 0.37, 0.29)
    typeface = flat("Lightbox type", "FFF2BB", 1.6)
    tubeLight = flat("Tracks", "FFD69A", 9)
    coolLight = flat("Fluorescent", "CDF8FF", 6)
    redLight = flat("Signal", "FF2C19", 11)
    box("Platform", (-30, 8.9, 0.10), (252, 9.78, 1.86), bricks, 0.092)
    box("Edge", (-30, 4.23, 1.09), (252, 0.5, 0.19), ground, 0.03)
    box("Mind the gap", (-30, 4.71, 1.057), (252, 0.29, 0.089), yellow, 0.015)
    box("Track bed", (-26, -1, -0.19), (300, 27, 0.3), ground, 0.02)
    for x in np.arange(-140, 61, 3.1):
        box("Slab", (x, 9, 1.04), (3.06, 7.9, 0.1), road, 0.02)
    box("Canopy", (-27, 9.01, 7.64), (147, 9, 0.51), road, 0.08)
    for x in range(-102, 48, 8):
        box("Stanchion", (x, 8, 4.27), (0.27, 0.49, 6.67), grid, 0.02)
        box("Footing", (x, 8, 1.7), (0.53, 0.72, 1.2), iron, 0.034)
        for sy in (-1, 1):
            tube("Brace", [(x, 8, 5.7), (x, 8 + sy * 1.66, 7.52)], 0.117, grid, res=1)
        box("Rafter", (x, 9, 7.19), (0.18, 9, 0.48), grid, 0.01)
        box("Fluorescent", (x, 5.5, 7.24), (6.44, 0.24, 0.126), coolLight, 0.03)
        box("Ceramic lamp", (x, 9.95, 7.24), (6.18, 0.23, 0.12), tubeLight, 0.02)
        if x % 3 != 0:
            box("Track number", (x, 6.06, 5.97), (2.55, 0.21, 1.72), signboard, 0.08)
            text("Number", "3", (x, 5.928, 5.94), 1.49, typeface, rot=FRONT)
        if -53 < x < 19:
            area("Platform lamps", (x, 5, 6.93), (x, 1, 1.21), 560, "C3F4FF", 6.2, 0.6)
    for x in range(-125, 29, 7):
        for y, z, r in [(-3.6, 0.7, 0.074), (3.3, 0.57, 0.079)]:
            box("Footlight stand", (x - 0.07, y, z / 2), (0.14, 0.16, z + 0.18), coal, 0.025)
            cyl("Reflector", (x - 0.06, y, z), r * 1.48, 0.158, iron, 0.014, None, SIDE, n=24)
            cyl("Low signs", (x + 0.05, y, z), r, 0.1, tubeLight, 0.02, None, SIDE, n=24)
        if x < -41 or x > 9:
            box("Post", (x, -5, 4), (0.3, 0.3, 8), iron, 0.022)
            point("Sodium", (x, -4.73, 7.65), 310, "FF9738", 0.4)
    for x in range(-93, 25, 16):
        box("Transom", (x, 0, 10), (0.23, 19, 0.3), grid, 0.016)
        for y in (-8, 8):
            box("Pylon", (x, y, 4.91), (0.24, 0.23, 10.33), grid, 0.016)
            cyl("Signals", (x, y * 0.88, 6), 0.15, 0.35, redLight, 0.03, None, (0, pi / 2, 0), n=18)
    for y in (-2.09, -1.91, 0.22, 2):
        tube("Line", [(-123, y, 8.9), (69, y, 8.9)], 0.028, iron, res=1)
    for x in (-47, -35, -23, -10, 3, 15, 27):
        area("Departure sign", (x, -5.88, 8.4), (x, 0, 2.5), 970, "FFBD7D", 7, 0.45, 117)
        area("High strip", (x, -2.22, 10.51), (x, 0, 3.2), 1120, "BCC6F1", 8.6, 1.59)
        box("Moving glint", (x, -7.95, 5.92), (8, 0.07, 0.2), tubeLight, 0.04)
    rails(-125, 55)
    car = line_train(-53, 0.91, 5)
    group("Lens")
    cam = camera(32, 0.66)
    # The first 10 frames follow the lamp. Then the platform overtakes the viewpoint.
    pose(cam, 1, (-43.38, -0.04, 1.99), (-44.9, 0, 1.99), 0, None, 44)
    pose(cam, 10, (-34.62, -0.37, 1.92), (-36.71, 0, 2.0), -2, None, 40)
    pose(cam, 22, (-19.39, -2.69, 1.77), (-25.92, 0, 2.2), -6, None, 31)
    pose(cam, 36, (-4.74, -4.93, 1.43), (-13.71, 0, 2.62), -5, None, 28)
    pose(cam, 49, (3.84, -5.08, 1.98), (-3.79, 0.05, 2.45), -1, None, 29)
    pose(cam, 59, (7.29, -5.93, 2.11), (3.21, 0, 2.46), 1.2, None, 30)
    pose(cam, 69, (9.41, -6.77, 2.4), (8.65, -1.85, 2.5), 0, None, 30)
    pose(cam, 88, (12.94, -7.46, 2.73), (14.4, -1.9, 2.69), 0, None, 33)
    sc.view_settings.exposure = -0.93
    sc.render.motion_blur_shutter = 0.31


elif shot == "night":
    """The middle movement. Lit windows continue the diagonal when most sound drops away."""
    group("01    |    Snow")
    bg("4870A9", 0.46)
    sun("Moon", (-8, 13, 8), 3.88, "9EC1FF", 4.7)
    sun("Bounce", (1, -8, 4), 0.86, "61A1E9", 11)
    snow = mat("Snow", "B4D6EF", 0.8, 0, 0.035, 0.13, 9, tint="88BFEA")
    dirt = mat("Ballast", "44516A", 0.86, 0, 0.012, 0.37, 22)
    woods = [
        mat("Pine", q, 0.84, 0, 0.022, tint="44709C")
        for q in ("0A1721", "0A2832", "1C3343", "2B4954")
    ]
    tint = [
        mat("Hoarfrost", q, 0.94, 0, 0.055, tint="456D98")
        for q in ("112136", "374D60", "678194", "A4C0D3")
    ]
    R = 128.0

    def floor(x, y):
        inner = abs(y - curve_y(x, R))
        return -0.19 + (
            0.59 * sin(y * 0.32)
            + 0.58 * sin(x * 0.43)
            + 0.12 * cos(0.31 * x + 0.52 * y)
            + 0.47 * cos(y * 0.13 + 0.26 * x)
            + 0.97
        ) * min(1.0, max(0.0, (inner - 2.3) * 0.14))

    nx, ny = 251, 218
    vs = []
    fs = []
    idx = []
    for j in range(ny):
        for i in range(nx):
            x = (i - nx / 2) * 0.65 + 7.1
            y = curve_y(x, R) + (j - ny / 2) * 0.65
            vs.append((x, y, floor(x, y)))
            if i < nx - 1 and j < ny - 1:
                s = i + j * nx
                fs.append((s, s + 1, s + nx + 1, s + nx))
                idx.append(int(abs((j + 0.5 - ny / 2) * 0.65) < 2.32))
    ob = mesh("Drifts", vs, fs, snow, smooth=True)
    ob.data.materials.append(dirt)
    ob.data.polygons.foreach_set("material_index", np.asarray(idx, dtype=np.int32))
    trees = []
    powder = []
    for j in range(1270):
        x = U(-55, 75)
        y = curve_y(x, R) + pick([-1, 1]) * U(4.5, 54)
        z = floor(x, y)
        h = min(U(3.3, 13.4), abs(y - curve_y(x, R)) * 0.72 + 1)
        if abs(y - curve_y(x, R)) < 7:
            h = min(h, U(2.1, 4.6))
        (trees if rng.random() < 0.79 else powder).append((x, y, z, h))
    firs("Framed valley", trees, woods)
    firs("Dusting", powder, tint)
    rails(-115, 127, R)
    cars = line_train(-32.2, 1.04, 6, R)
    # Window pools pass across the snow with each coach.
    for car in cars:
        for side in (-1, 1):
            for x in (-4.6, 0.12, 4.57):
                point(
                    "Passing pools",
                    (x, side * 2.06, 2.78),
                    56 if x < 0 else 34,
                    "FF963C",
                    0.78,
                    car,
                )
    for sy in (-1, 1):
        point("Beam", (12.22, sy * 0.76, 1.88), 590, "FFC972", 1.7, cars[0])
    for d in (14.0, 17.0):
        point("Throw", (d, 0, 1.62), 280.0 if d < 16 else 150, "FFDCAC", 1.86, cars[0])
    group("04    |    Across")
    cam = camera(30, 0.42)
    pose(cam, 1, (-8.55, -21.97, 22.1), (-16, 0, 1), -51, (-15, 0, 1.6), 31)
    pose(cam, 27, (4, -23.68, 29.57), (-0.4, -0.3, 1.35), -61, (0.1, 0, 1.9), 32)
    pose(cam, 61, (16.7, -24.45, 38.36), (18, 1.01, 0.6), -68, (15, 1, 2.0), 34)
    pose(cam, 85, (25.4, -25.68, 45.76), (29, 4.22, 0.74), -72, (30, 3.0, 2.0), 36)
    sc.view_settings.exposure = -1.13
    sc.render.motion_blur_shutter = 0.54


elif shot in ("morning", "berth"):
    """One compartment. One practical light. The outside moves while the passenger rests."""
    am = shot == "morning"
    if am:
        group("Open sky")
        morning_sky()
        top = put("Peaks passing", None)
        alpine(top)
        for f, x in [(1, 17), (102, -43)]:
            top.location.x = x
            k(top, "location", f, "LINEAR")
        halo = flat("Sun", "FFE197", 8.0)
        o = cyl("Sun", (188, 1460, 474), 76, 1, halo, 0, None, FRONT, n=128)
        o.visible_shadow = False
        fir = [
            mat("Pine" + str(i), q, 0.83, 0, 0.22, tint="8C87A7")
            for i, q in enumerate(("102735", "233444", "263C45"))
        ]
        near = put("Nearer trees", None)
        for f, x in [(1, 36), (102, -35)]:
            near.location.x = x
            k(near, "location", f, "LINEAR")
        firs(
            "Along the ridge",
            [(U(-68, 68), U(16, 51), U(-24, -18), U(15.5, 21.0)) for i in range(430)],
            fir,
            near,
        )
        box("Valley", (0, 43, -26), (305, 184, 3.0), fir[2])
    else:
        nocturne(0.24)
        top = put("Passing skyline", None)
        cityscape(top, 0, 139, 3.85)
        top.scale.z = 0.51
        top.location.y = 19.0
        top.location.z = -1.05
        for f, x in [(1, 32), (110, -43)]:
            top.location.x = x
            k(top, "location", f, "LINEAR")
        posts = put("Posts passing", None)
        for f, x in [(1, 32), (110, -43)]:
            posts.location.x = x
            k(posts, "location", f, "LINEAR")
        for x in range(-42, 49, 12):
            box("Bridge struts", (x, 4, 1.43), (0.14, 0.22, 17), iron, 0.02, posts)
            box("Low running lamps", (x + 0.17, 3.74, 1.1), (0.156, 0.32, 0.33), lamp, 0.06, posts)
        for z in (0.08, -1.1, 0.32):
            box("Bridge rail", (0, 3.9, z), (136, 0.1, 0.082), steel, 0.013, top)

    group("01    |    Sleeper 08")
    velvet = mat("Midnight velvet", "11465E", 0.86, 0.0, 0, 0.24, 329, sheen=0.21)
    walnut = mat("Walnut", "693727", 0.41, 0.14, 0, 0.30, 32)
    sapele = mat("Mahogany", "8E4630", 0.37, 0.25, 0.01, 0.22, 49)
    inset = mat("Walnut inlay", "381D22", 0.36, 0.29)
    polished = mat("Brass", "CB8848", 0.26, 0.82)
    satin = mat("Warm trim", "FFBC59", 0.23, 0.77)
    rubber = mat("Window rubber", "151D26", 0.38)
    ivory = mat("Bed linen", "FFF1D4", 0.76, 0, 0, 0.23, 447, sheen=0.1)
    linen = mat("Cream pillow", "F3DEC3", 0.85, 0, 0, 0.19, 422, sheen=0.2)
    thread = mat("Piping", "AD7051", 0.61, 0.31)
    wine = mat("Velvet quilt", "A32828", 0.83, 0, 0, 0.21, 452, sheen=0.17)
    quilt = mat("Indigo quilt", "163049", 0.91, 0, 0, 0.22, 390, sheen=0.17)
    shade = mat("Pleated shade", "FFC269", 0.65, 0.02, 0.0 if am else 3.1, 0.16, 368, tint="FFB755")

    def wood(m):
        n = m.node_tree.nodes
        link = m.node_tree.links.new
        t = n.new("ShaderNodeTexCoord")
        v = n.new("ShaderNodeVectorMath")
        v.operation = "MULTIPLY"
        v.inputs[1].default_value = (1, 8, 32)
        noise = n.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3
        noise.inputs["Detail"].default_value = 4
        link(t.outputs["Object"], v.inputs[0])
        link(v.outputs[0], noise.inputs[0])
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = col("341A19")
        r.color_ramp.elements[0].position = 0.22
        r.color_ramp.elements[1].color = col("A45635")
        r.color_ramp.elements[1].position = 0.78
        link(noise.outputs[0], r.inputs[0])
        link(r.outputs[0], n.get("Principled BSDF").inputs["Base Color"])

    wood(walnut)

    # The window has a real opening. Quarter arcs are joined to horizontal and vertical wall panels.
    def boundary(x, z, w, h, r, n=22):
        path = []
        for k, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
            for i in range(n + 1):
                t = pi / 2 * (k + i / n)
                path.append(
                    (x + (w * 0.5 - r) * sx + r * cos(t), z + (h * 0.5 - r) * sz + r * sin(t))
                )
        return path

    def rim(name, m, y0, w, h, r, width, thick, w2=None, h2=None, rad2=None):
        i = boundary(0.075, 1.49, w, h, r)
        u = boundary(0.075, 1.49, w2 or w + 2 * width, h2 or h + 2 * width, rad2 or r + width)
        n = len(i)
        vs = [(x, y, z) for y in (y0, y0 + thick) for path in (i, u) for x, z in path]
        fs = []
        for t in range(n):
            j = (t + 1) % n
            fs.extend(
                [
                    (t, t + n, j + n, j),
                    (t + 2 * n, j + 2 * n, j + 3 * n, t + 3 * n),
                    (t, j, j + 2 * n, t + 2 * n),
                    (j + n, t + n, t + 3 * n, j + 3 * n),
                ]
            )
        return mesh(name, vs, fs, m, bevel=min(thick * 0.18, width * 0.115))

    rim("Railcar wall", walnut, 0, 1.55, 1.02, 0.17, 0.15, 0.11, 3.4, 3.25, 0.01)
    rim("Polished cherry reveal", sapele, -0.047, 1.47, 0.97, 0.16, 0.074, 0.072)
    rim("Gilded channel", satin, -0.052, 1.452, 0.952, 0.15, 0.04, 0.056)
    rim("Seal", rubber, -0.056, 1.43, 0.93, 0.14, 0.013, 0.074)
    for z in (0.902, 0.846, 0.772, 2.133, 2.218, 2.315):
        box("Reed moulding", (0, -0.024, z), (2.93, 0.068, 0.036), inset, 0.015)
        box("Inlay", (0, -0.06, z + 0.009), (2.95, 0.008, 0.006), satin, 0.002)
    for x in (-1.23, 1.23):
        box("Side", (x, -1.36, 1.5), (0.19, 3.1, 2.97), walnut, 0.02)
        for i in range(7):
            box("Divider", (x * 0.917, -0.171 - i * 0.36, 1.45), (0.044, 0.04, 2.54), sapele, 0.01)
    box("Ceiling", (0, -1.1, 2.52), (3, 3, 0.16), walnut, 0.03)
    for z in (2.335, 2.393):
        box("Crown", (0, -0.014, z), (2.72, 0.264, 0.09), sapele, 0.02)
        box("Crown trim", (0, -0.148, z - 0.021), (2.71, 0.026, 0.031), brass, 0.009)
    for x in (-1.036, 1.036):
        box("Pelmet support", (x, -0.09, 1.6), (0.072, 0.185, 1.38), walnut, 0.017)
    cyl("Pole", (0.072, -0.151, 2.137), 0.019, 2.1, polished, 0.004, None, (0, pi / 2, 0))
    for sx in (-1, 1):
        cyl(
            "End piece",
            (0.072 + sx * 1.02, -0.151, 2.137),
            0.038,
            0.074,
            brass,
            0.009,
            None,
            (0, pi / 2, 0),
        )

    def drape(side):
        nx, nz = 163, 34

        def xyz(pull, i, j):
            u = i / (nx - 1)
            v = j / (nz - 1)
            phase = u * TAU * 7.0 + 0.33 * sin(v * 3.81 + 0.2) + 0.22 * sin(u * TAU * 3) * v
            wave = sin(phase) + 0.13 * cos(2 * phase) + 0.06 * sin(3 * phase)
            edge = 0.001 + (0.696 * pull) + 0.056 * pull * sin(pi * v)
            x = 0.075 + side * (edge + (0.956 - edge) * u - 0.021 * pull * v * sin(v * 6 + u * 4))
            z = 2.113 - 1.224 * v + 0.018 * (v**5) * wave - 0.014 * sin(u * 7) ** 2 * v
            y = (
                -0.152
                - (0.035 - 0.013 * pull) * wave
                - 0.048 * v**3
                - 0.024 * sin(v * pi) * cos(4 * u)
            )
            return (x, y, z)

        fs = []
        mode = []
        for j in range(nz - 1):
            for i in range(nx - 1):
                t = j * nx + i
                fs.append((t, t + 1, t + 1 + nx, t + nx))
                mode.append(int(i in (2, 5) or j in (nz - 4, nz - 3)))
        poses = [[(xyz(pull, i, j)) for j in range(nz) for i in range(nx)] for pull in (0, 1)]
        o = mesh("Curtain", poses[0], fs, velvet, smooth=True)
        o.data.materials.append(thread)
        o.data.polygons.foreach_set("material_index", np.array(mode, dtype=np.int32))
        o.shape_key_add(name="Closed")
        key = o.shape_key_add(name="Open")
        key.data.foreach_set("co", np.asarray(poses[1], dtype=np.float32).ravel())
        for f, v in (
            [(1, 0), (10, 0.002), (23, 0.30), (42, 0.91), (54, 1), (76, 0.99), (102, 1)]
            if am
            else [(1, 1), (57, 1), (72, 0.99), (87, 0.62), (100, 0.05), (110, 0)]
        ):
            key.value = v
            k(key, "value", f)
        sub = o.modifiers.new("Soft folds", "SUBSURF")
        sub.levels = 1
        sub.render_levels = 1
        for j in range(8):
            knob = ring(
                "Curtain ring", (0, -0.151, 2.131), 0.032, 0.0051, satin, None, (0, pi / 2, 0), 30
            )
            for f, v in (
                [(1, 0), (10, 0.002), (23, 0.30), (42, 0.91), (54, 1), (102, 1)]
                if am
                else [(1, 1), (72, 1), (87, 0.62), (100, 0.05), (110, 0)]
            ):
                knob.location.x = xyz(v, (nx - 1) * j / 7, 0)[0]
                k(knob, "location", f)

    for side in [-1, 1]:
        drape(side)

    group("02    |    Cotton and wool")
    box("Bed", (0, -0.656, 0.36), (2.26, 1.14, 0.23), walnut, 0.036)
    for z in (0.288, 0.371, 0.441):
        box("Edge", (0, -1.232, z), (2.22, 0.036, 0.016), satin, 0.005)
    box("Mattress", (0, -0.68, 0.54), (2.23, 1.13, 0.186), ivory, 0.076, seg=7)

    def pillow(pos, L, W, T, rot, m):
        # Two tensioned faces with a piped seam and finer wrinkles near the four edges.
        n = 69

        def form(i, j, sign):
            u = i * 2 / (n - 1) - 1
            v = j * 2 / (n - 1) - 1
            a = 1.0 - u * u
            b = 1.0 - v * v
            x = 0.5 * L * u * (0.963 + 0.044 * v * v + 0.014 * sin(v * 4))
            y = 0.5 * W * v * (0.972 + 0.035 * u * u + 0.015 * sin(u * 4))
            p = max(0, a * b) ** 0.435
            c = 0.074 * cos(25 * v + sin(u * 5) * 0.7) * exp(-a * 4) + 0.066 * sin(
                21 * u + v * 1.44
            ) * exp(-b * 3)
            lift = 0.015 * sin(v * 5.8 + u * 3) + 0.008 * cos(13 * u - 2 * v) + 0.017 * u * v
            z = (
                sign * T * p * (1 - 0.114 * sin(u * 3 + v) + c * 2)
                + lift
                - 0.04 * p * exp(-((u + 0.14) ** 2 + (v - 0.08) ** 2) * 4)
            )
            return (x, y, z)

        vs = [form(i, j, sgn) for sgn in [1, -1] for j in range(n) for i in range(n)]
        fs = []
        for j in range(n - 1):
            for i in range(n - 1):
                t = i + n * j
                face = (t, t + 1, t + n + 1, t + n)
                fs.append(face)
                fs.append(tuple(n * n + p for p in reversed(face)))
        parent = put("Pillow", None, pos, rot=rot)
        mesh("Percale", vs, fs, m, parent=parent, smooth=True)
        path = (
            [(j, 0) for j in range(n)]
            + [(n - 1, j) for j in range(1, n)]
            + [(n - 1 - j, n - 1) for j in range(1, n)]
            + [(0, n - 1 - j) for j in range(1, n - 1)]
        )
        tube("Sewn edge", [form(i, j, 1) for i, j in path], 0.006, thread, parent, True, res=2)

    pillow((-0.65, -0.58, 0.852), 0.731, 0.632, 0.15, (0.4, 0.46, -0.19), linen)
    pillow((-0.539, -0.759, 0.802), 0.682, 0.539, 0.167, (0.407, 0.201, 0.132), ivory)
    nx, ny = 154, 106

    def bedding(i, j):
        u = i / (nx - 1)
        v = j / (ny - 1)
        x = -0.143 + 1.226 * u + 0.052 * sin(v * 5 + 0.3) * (1 - u) + 0.051 * v
        y = -0.158 - 1.39 * v + 0.015 * sin(u * 13)
        top = (
            0.714 + 0.031 * exp(-u * 5) + 0.022 * cos(v * 10 + u * 7) + 0.016 * sin(u * 17 - v * 5)
        )
        top += (
            0.014 * sin(31 * u + sin(v * 9))
            + 0.004 * cos(34 * v + 5 * u)
            + 0.004 * sin(u * 82 + v * 11)
        )
        top += 0.009 * (1 - cos(u * TAU * 6)) + 0.012 * (1 - cos(v * TAU * 5))
        top += 0.038 * exp(-(((u - 0.11) / 0.10) ** 2)) * sin(v * pi)
        if v > 0.726:
            y = -1.17 - 0.12 * (1 - exp(-(v - 0.726) * 14)) + 0.016 * cos(u * 21)
            top -= 0.468 * ((v - 0.726) / 0.274) ** 1.4
        return [x, y, top]

    vs = [bedding(i, j) for j in range(ny) for i in range(nx)]
    fs = []
    ms = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            t = j * nx + i
            fs.append((t + nx, t + nx + 1, t + 1, t))
            ms.append(
                2
                if i in (10, 13, 22, 23, 99) or j in (14, 15, 70, 72, 101)
                else (1 if i < 22 else 0)
            )
    duvet = mesh("Travel quilt", vs, fs, quilt, smooth=True)
    duvet.data.materials.append(wine)
    duvet.data.materials.append(thread)
    duvet.data.polygons.foreach_set("material_index", np.asarray(ms, dtype=np.int32))
    th = duvet.modifiers.new("Thickness", "SOLIDIFY")
    th.thickness = 0.023
    for i in (0, 12):
        tube("Bound edge", [bedding(i, j) for j in range(ny)], 0.009, wine if i == 0 else thread)
    # Cylindrical reading lamp on its own switch.
    group("03    |    Brass sconce")
    lx, ly, lz = -0.628, -0.49, 1.452
    cyl("Mount", (-0.953, -0.064, 1.16), 0.106, 0.14, polished, 0.016, None, FRONT)
    tube(
        "Arm",
        [
            (-0.953, -0.09, 1.16),
            (-0.946, -0.36, 1.16),
            (-0.869, -0.488, 1.16),
            (lx, -0.49, 1.18),
            (lx, ly, lz),
        ],
        0.018,
        satin,
        bezier=True,
        res=4,
    )
    for z, r, h, c in [
        (1.232, 0.044, 0.064, polished),
        (1.276, 0.052, 0.042, brass),
        (1.321, 0.033, 0.05, inset),
        (1.368, 0.039, 0.071, polished),
    ]:
        cyl("Knuckle", (lx, ly, z), r, h, c, 0.006)
    n = 152
    vs = [
        (
            lx + (r + 0.007 * (i % 2)) * cos(i * TAU / n),
            ly + (r + 0.007 * (i % 2)) * sin(i * TAU / n),
            lz + z,
        )
        for z, r in [(-0.115, 0.167), (0.142, 0.094)]
        for i in range(n)
    ]
    fs = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    mesh("Silk", vs, fs, shade)
    for z, r in [(-0.115, 0.174), (0.142, 0.101)]:
        ring("Braided edge", (lx, ly, lz + z), r, 0.006, satin)
    for j in range(23):
        cyl(
            "Pull bead",
            (lx + 0.071, ly - 0.064, 1.338 - j * 0.0067),
            0.0036,
            0.0052,
            polished,
            0.001,
            n=8,
        )
    cyl("Toggle", (lx + 0.071, ly - 0.064, 1.175), 0.012, 0.041, polished, 0.004)
    if not am:
        down = point("Reading pool", (lx, ly, 1.255), 12, "FFB368", 0.119)
        up = point("Lamp glow", (lx, ly, 1.646), 9, "FFA75A", 0.085)
        spill = area(
            "Passenger bounce", (0.29, -1.86, 1.64), (-0.45, -0.47, 0.94), 4.6, "FFB481", 0.73, 0.66
        )
        for ob in [down, up, spill]:
            base = ob.data.energy
            for f, v in [(1, 1), (61, 1), (63, 0.02), (65, 0)]:
                ob.data.energy = base * v
                k(ob.data, "energy", f)
        power = shade.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"]
        for f, v in [(1, 2.7), (61, 2.7), (63, 0.25), (65, 0)]:
            power.default_value = v
            k(power, "default_value", f)
        area("Streetlight", (1.2, 0.5, 2.5), (-0.42, -0.55, 0.68), 51, "75B9FF", 0.74, 1.8)
        area("Moon bounce", (-0.02, -1.73, 2.33), (-0.5, -0.44, 0.98), 11.4, "769FC9", 0.61, 1.2)
        pulse = area(
            "Passing light", (-0.02, 0.23, 1.5), (-0.1, -0.8, 0.64), 26, "FFC88B", 0.19, 0.86
        )
        for f, watts, x in [
            (1, 0, 1.1),
            (17, 3, 1.1),
            (25, 20, 0.52),
            (41, 14, -0.475),
            (47, 0, -0.92),
            (78, 0, -0.94),
        ]:
            pulse.location.x = x
            k(pulse, "location", f)
            pulse.data.energy = watts
            k(pulse.data, "energy", f)
    else:
        sun("Light across blanket", (0.89, 1.75, 1.23), 11.9, "FFB765", 6.9)
        area("Window fill", (0.14, 0.48, 2.2), (-0.34, -0.6, 0.55), 48, "FFD59F", 1.56, 0.53)
        glow = area(
            "Bounced sun", (-0.05, -1.61, 2.15), (0.1, -0.12, 0.69), 9.1, "FFD597", 1.4, 0.4
        )
        for f, watts in [(1, 0.37), (13, 0.87), (44, 10.0), (102, 12.2)]:
            glow.data.energy = watts
            k(glow.data, "energy", f)
    group("Camera    |    the passenger")
    cam = camera(33, 3.15)
    if not am:
        sc.view_settings.exposure = -0.70
        pose(cam, 1, (-0.078, -1.275, 1.478), (-0.612, -0.538, 1.455), -4.0, (lx, ly, 1.44), 39)
        pose(cam, 24, (0.072, -1.85, 1.461), (-0.373, -0.356, 1.298), -1.9, (lx, ly, 1.38), 31)
        pose(
            cam, 54, (0.054, -2.175, 1.183), (-0.113, -0.26, 1.289), -0.4, (-0.14, -0.36, 1.02), 26
        )
        pose(cam, 83, (0.092, -2.172, 1.131), (-0.09, -0.23, 1.27), 0, (-0.08, -0.21, 1.15), 25)
        pose(cam, 110, (0.141, -2.162, 1.105), (-0.062, -0.20, 1.28), 0, (-0.04, -0.19, 1.18), 25)
    else:
        sc.view_settings.exposure = -0.59
        pose(cam, 1, (0.141, -2.162, 1.105), (-0.062, -0.20, 1.28), 0, (-0.04, -0.19, 1.18), 25)
        pose(cam, 37, (0.132, -1.97, 1.10), (-0.036, -0.17, 1.28), -0.5, (0.02, 0.26, 1.26), 25.9)
        pose(cam, 68, (0.049, -1.39, 1.165), (0.034, -0.09, 1.48), -0.7, (0.044, 2.0, 1.92), 27)
        pose(cam, 88, (-0.009, -0.62, 1.351), (0.04, 0.51, 1.541), 0, (0.044, 8.0, 2.09), 28)
        pose(cam, 102, (-0.052, -0.16, 1.38), (0.05, 1.14, 1.614), 0, (0.033, 66.0, 5), 28)
        for f, stop in [(1, 5.0), (53, 6.0), (74, 11.0), (102, 16)]:
            cam.data.dof.aperture_fstop = stop
            k(cam.data.dof, "aperture_fstop", f)


elif shot in ("clock", "alarm"):
    """Working split-flap indicator. One hinge carries two different printed faces."""

    am = shot == "alarm"
    bg("9ECFFA", 0.60 if am else 0.28)
    group("01    |    Clock")
    faceplate("Case", (0, 0, -0.85), (13.69, 9.1), 0.63, 1.36, dark, b=0.09)
    faceplate("Chrome", (0, 0, -0.26), (13.48, 8.89), 0.58, 0.228, nickel, b=0.067)
    faceplate("Frame", (0, 0, -0.152), (13.32, 8.74), 0.54, 0.183, red, b=0.052)
    faceplate("Face", (0, 0, -0.068), (12.93, 8.35), 0.37, 0.177, dark, b=0.042)
    faceplate("Recess", (0, 0, 0.039), (10.78, 3.97), 0.216, 0.102, black, b=0.03)
    for s in (-1, 1):
        for t in (-1, 1):
            screw((s * 6.19, t * 3.8, 0.061), 0.125)
        for i in range(-9, 10):
            faceplate(
                "Vent",
                (s * 5.76, i * 0.192, 0.031),
                (0.416, 0.062),
                0.028,
                0.04,
                black,
                b=0.009,
                step=3,
            )
        for j in (-1, 1):
            faceplate(
                "Line",
                (s * 4.15, j * 2.95, 0.037),
                (2.425, 0.039),
                0.015,
                0.04,
                gold,
                b=0.008,
                step=3,
            )
    for y in (-0.598, 0.598):
        cyl("Dot socket", (0, y, 0.063), 0.254, 0.16, nickel, 0.025)
        cyl("Dot", (0, y, 0.177), 0.171, 0.142, ruby, 0.04)
    wing(0, 2.903, 0.08, 0.016, letter)
    label = "ARRIVAL" if am else "DEPARTURE"
    text("Action", label, (0, -2.95, 0.048), 0.643, letter, font="arialbd", spacing=1.27)
    for i in range(-3, 4):
        cyl("Cable", (i * 3.34, 0.2, -2.8), 0.24, 39, black, 0.045, None, FRONT, n=14)
    box("Backing", (0, 0, -3.65), (67, 76, 1.1), dark, 0.01)
    box("Rail lamp", (0, 5.42, -1.16), (30, 0.238, 0.26), ruby, 0.05)
    box("Rail base", (0, -5.36, -1.26), (30, 0.184, 0.236), nickel, 0.06)
    for i in range(36):
        faceplate("Slat", (0, -20.6 + i * 1.21, -2.29), (38, 1.03), 0.3, 0.41, black, b=0.075)
    # a single stem sits behind the gap on each side of the half flap
    group("02    |    Minute leaves")
    digits = {i: art("Ink %s" % i, str(i) + ".png", shine=0.10) for i in range(10)}

    def leaf(parent, x, side, z, digit, flip=False):
        w = 1.044
        h = 1.66
        y = 0.035
        yn = h * side
        vs = [(x - w, y * side, z), (x + w, y * side, z), (x + w, yn, z), (x - w, yn, z)]
        start = 0.5 + (0.012 if (side > 0) != flip else -0.012)
        end = 0.995 if (side > 0) != flip else 0.005
        fs = [(3, 2, 1, 0)] if (side < 0) != flip else [(0, 1, 2, 3)]
        page = mesh("Printed leaf", vs, fs, digits[int(digit)], parent=parent)
        uv(page, [(0, start), (1, start), (1, end), (0, end)])

    def train(c, from_, to_, f):
        root = put("Hinge " + str(c), None, (c, 0, 0.172))
        for side in [-1, 1]:
            faceplate(
                "Dark leaves",
                (c, 0.847 * side, 0.116),
                (2.14, 1.682),
                0.083,
                0.075,
                flap,
                None,
                None,
                0.014,
            )
        leaf(None, c, -1, 0.159, from_)
        leaf(None, c, 1, 0.159, to_)
        faceplate(
            "Falling leaf", (0, 0.847, 0), (2.13, 1.677), 0.079, 0.024, flap, root, None, 0.008
        )
        leaf(root, 0, 1, 0.015, from_)
        leaf(root, 0, 1, -0.015, to_, True)
        if from_ != to_:
            for t, r in [
                (-3, 0),
                (-1, 4),
                (1, 42),
                (3, 122),
                (5, 172),
                (6, 180),
                (7, 177),
                (9, 180),
            ]:
                root.rotation_euler.x = rad(r)
                k(root, "rotation_euler", f + t)
        for u in (-1, 1):
            box("Hinge", (c + 1.091 * u, 0, 0.207), (0.137, 0.296, 0.19), nickel, 0.047)
            cyl(
                "Axle",
                (c + 1.04 * u, 0, 0.219),
                0.062,
                0.198,
                black,
                0.009,
                None,
                (0, pi / 2, 0),
                n=16,
            )

    start = "2210" if am else "2209"
    end = "0655" if am else "2210"
    for i, x in enumerate((-3.945, -1.682, 1.682, 3.945)):
        train(x, start[i], end[i], [16, 18, 20, 21][i] if am else [11, 11, 18, 13][i])
    group("03    |    Canopy")
    area("Key", (-5, -6, 13), (0, 0, 0), 1250, "FFE3B2" if am else "C2DEFF", 10, 4)
    area("Raking strip", (9, 1, 3.5), (3, 0, 0.15), 650, "FFAC58", 8, 1.04)
    area("Fill", (-12, 8, 6), (0, 0, 0.21), 720, "FFB953" if am else "7FC4FF", 10, 1)
    area("Edge", (-0.3, 9, -0.3), (0, 0, 0), 495, "FFE69A", 14, 1.2)
    if am:
        area("East", (-7, 2, 2.3), (-1, 0, 0), 506, "FF994E", 2.5, 8.0)
    cam = camera(49, 0.17)
    if am:
        pose(cam, 1, (-3.5, -6.71, 25.71), (0, 0, 0), 4, None, 44.0)
        pose(cam, 18, (-1.84, -6.63, 25.87), (0.05, 0, 0), 2.16, None, 44.0)
        pose(cam, 36, (-0.84, -6.0, 26.76), (0, -0.15, 0), 0, None, 43.0)
        pose(cam, 84, (1.2, -5, 27.5), (0, 0, 0), 0, None, 43)
    else:
        pose(cam, 1, (2.877, -8.33, 7.07), (3.45, 0.042, 0.16), -9, (3.68, 0, 0.16), 47)
        pose(cam, 11, (2.72, -7.04, 9.35), (2.79, 0, 0.17), -8, (3.22, 0, 0.16), 46)
        pose(cam, 19, (1.68, -7.76, 15.8), (1.21, 0, 0.17), -4, (2.8, 0, 0.16), 44)
        pose(cam, 27, (1.35, -7.97, 25.95), (0.12, 0.09, 0.166), -1, (1.85, 0, 0.18), 43.57)
        pose(cam, 45, (-0.4, -6.8, 26.5), (0, 0.12, 0.15), 0, None, 43.7)
        pose(cam, 90, (-2.9, -6.8, 26.26), (0, 0.12, 0.15), 0, None, 43.7)
    line = flat("Neon", "FEA04C" if am else "A4DDFF", 4.5)
    for sy in [-1, 1]:
        box("Tube", (0.49, sy * 8.91, -2.06), (52, 0.38, 0.27), line, 0.069)
        box("Recess", (0.49, sy * 8.91, -2.25), (52, 0.57, 0.33), nickel, 0.096)
    sc.render.motion_blur_shutter = 0.28
    sc.view_settings.exposure = -0.18 if am else -0.38


elif shot == "ticket":
    """Ticket, plug, brass punch and light. The plug and stock share one printed UV layout."""

    bg("76ACDC", 0.48)
    group("01    |    Inspection table")
    deck = mat("Pine green lacquer", "123B43", 0.43, 0.44, 0, 0.27, 9)
    darkgold = mat("Old brass", "8D5825", 0.31, 0.85, 0, 0.23, 75)
    lining = mat("Walnut", "7C3620", 0.45, 0.15, 0, 0.19, 31)
    fiber = mat("Cut edge", "FFDA98", 0.85)
    ink = art("City to Alps", "Pass.png", shine=0.073)

    def aperture(name, l, r, b, t, hole, material, parent=None, z=0, print_uv=False):
        vs = []
        fs = []
        coords = []
        path = []
        for q, s in [((l, b), (r, b)), ((r, b), (r, t)), ((r, t), (l, t)), ((l, t), (l, b))]:
            for i in range(96):
                path.append(tuple(x + (y - x) * i / 96 for x, y in zip(q, s)))
        for i, (u, v) in enumerate(path):
            norm = sqrt(u * u + v * v)
            for xx, yy in [(u, v), (u / norm * hole, v / norm * hole)]:
                vs.append((xx, yy, z))
                coords.append(((xx - l) / (r - l), (yy - b) / (t - b)))
            a0 = i * 2
            n = (a0 + 2) % (len(path) * 2)
            fs.append((a0, n, n + 1, a0 + 1))
        obj = mesh(name, vs, fs, material, parent=parent)
        if print_uv:
            uv(obj, coords)
        return obj

    aperture("Inspection bed", -31, 31, -34, 41, 1.244, deck, z=-0.279)
    for i in range(-9, 10):
        for side in (-1, 1):
            box("Groove", (side * 6.65, 1.1 * i + 4, -0.243), (1.73, 0.054, 0.08), dark, 0.009)
    for side in [-1, 1]:
        box("Side rails", (5.31 * side, 3.9, -0.044), (0.374, 38, 0.4), gold, 0.078)
        box("Edge strip", (5.36 * side, 3.9, 0.149), (0.043, 38, 0.01), black, 0.002)
    for x in (-7.67, 7.67):
        box("Walnut", (x, 4.6, -0.113), (0.245, 37, 0.33), lining, 0.035)
        for y in [-3.26, 3.17, 8.73]:
            screw((x * 0.739, y, -0.138), 0.129)
    for i in range(9):
        ring("Depth", (0, 0, -0.24 - 0.068 * i), 1.255, 0.038, darkgold)
    cyl("Beam", (0, 0, -0.98), 1.51, 0.12, flat("Inspection beam", "FFE2A1", 17), n=128)
    for x in (-0.46, 0, 0.46):
        faceplate("Slide", (x, -5.83, -0.193), (0.158, 2.78), 0.066, 0.122, gold, b=0.012)

    group("02    |    Boarding pass")
    card = put("Ticket", None)
    left, right, bottom, top = -4.9, 4.9, -2.595, 13.205
    stock = aperture("Printed stock", left, right, bottom, top, 1.124, ink, card, 0, True)
    stock.data.materials.append(fiber)
    wall = stock.modifiers.new("Letterpress stock", "SOLIDIFY")
    wall.thickness = 0.057
    wall.material_offset_rim = 1
    wall.material_offset = 1
    points = [(1.124 * cos(i * TAU / 144), 1.124 * sin(i * TAU / 144), 0) for i in range(144)]
    plug = mesh("Cut piece", points, [tuple(range(144))], ink, parent=card)
    uv(plug, [((x - left) / 9.8, (y - bottom) / 15.8) for x, y, z in points])
    plug.data.materials.append(fiber)
    wall = plug.modifiers.new("Cut-out", "SOLIDIFY")
    wall.thickness = 0.053
    wall.material_offset_rim = 1
    for f, y in [(1, 6.07), (9, 3.99), (19, -0.19), (22, 0), (78, 0)]:
        card.location.y = y
        k(card, "location", f)
    for f, z in [(1, 0), (34, 0), (36, -0.31), (41, -2.25), (58, -9)]:
        plug.location.z = z
        k(plug, "location", f)
    # The stock is on two guide strips with a brass collar under the point of impact.
    for x in (-3.86, 3.86):
        box("Guide", (x, 3.26, -0.17), (0.6, 27, 0.216), darkgold, 0.035)
    ring("Anvil", (0, 0, -0.165), 1.354, 0.103, gold)

    group("03    |    Hand press")
    post = put("Pivot", None, (8.6, 0, 1.06))
    box("Base", (8.75, 0, -0.04), (3.2, 4.43, 0.45), black, 0.12)
    for sy in [-1, 1]:
        box("Trunnion", (8.6, sy * 0.942, 0.654), (1.47, 0.415, 1.52), red, 0.146)
        cyl("Axis", (8.6, sy * 1.22, 1.061), 0.307, 0.215, nickel, 0.041, None, FRONT)
        cyl("Axle head", (8.6, sy * 1.36, 1.06), 0.21, 0.098, gold, 0.012, None, FRONT)
    cyl("Pivot axis", (8.6, 0, 1.06), 0.32, 2.33, black, 0.04, None, FRONT)
    box("Lever", (-4.36, 0, 0.275), (9.44, 1.44, 0.742), red, 0.264, post, seg=6)
    box("Shoulder", (-4.7, 0, 0.594), (7.31, 0.89, 0.18), gold, 0.052, post)
    box("Pinstripe", (-4.7, 0, 0.689), (6.9, 0.053, 0.018), black, 0.009, post)
    for z, rr, h, ma in [
        (-0.879, 1.105, 0.951, nickel),
        (-0.32, 1.684, 0.257, gold),
        (-0.125, 1.412, 0.176, black),
        (0.562, 1.558, 1.339, darkgold),
        (1.28, 1.644, 0.162, gold),
        (1.381, 1.406, 0.081, black),
        (1.454, 1.25, 0.143, red),
        (1.557, 1.161, 0.094, red),
    ]:
        cyl("Die", (-8.6, 0, z), rr, h, ma, min(h * 0.22, 0.08), post, n=100)
    for j in range(46):
        t = j * TAU / 46
        cyl(
            "Flute",
            (-8.6 + 1.553 * cos(t), 1.553 * sin(t), 0.57),
            0.045,
            1.25,
            gold,
            0.009,
            post,
            n=10,
        )
    ring("Cap edge", (-8.6, 0, 1.608), 1.111, 0.028, gold, post)
    wing(-8.6, 0, 1.622, 0.009, letter, post)
    for f, angle in [
        (1, 68),
        (16, 64),
        (24, 59),
        (29, 35),
        (33, 6.8),
        (34, 2.0),
        (35, 0.4),
        (36, 0),
        (38, 0),
        (41, 3.5),
        (46, 33),
        (52, 68),
        (55, 72),
        (78, 75),
    ]:
        post.rotation_euler.y = rad(angle)
        k(post, "rotation_euler", f)

    group("Lens  |   ticket to lamp")
    area("Main", (-6, -11, 19), (0, 3, 0), 4930, "FFEABF", 9, 6)
    area("Reflection", (12, 1, 11), (0, 2, 0), 2840, "FFD39A", 1.92, 15.1)
    area("Blue", (-11, 10, 4.6), (0, 3, 0), 3630, "8CE4FF", 11, 2)
    cam = camera(43, 0.165)
    pose(cam, 1, (-5.03, -5, 29.4), (0.21, 6.22, 0), -13, (0, 6.38, 0), 43)
    pose(cam, 17, (-3.39, -6.3, 27.16), (0.09, 5.6, 0.12), -8, (0, 6.32, 0), 42)
    pose(cam, 22, (-2.75, -6.5, 25.7), (0, 4.31, 0.11), -4, (0, 4.86, 0), 41)
    pose(cam, 34, (-2.53, -7.11, 14.47), (0, 1.46, 0.27), 3, (0, 0.58, 1.14), 39)
    pose(cam, 38, (-2.26, -6.65, 14.06), (0, 0.81, 0.36), 4, (0, 0.4, 1.76), 39)
    pose(cam, 44, (-1.74, -5.44, 12.99), (0, 0.36, 0.24), 4, (0, 0.3, 0.64), 37)
    pose(cam, 49, (-0.78, -2.32, 8.15), (0, 0.1, 0), 0.7, None, 33)
    pose(cam, 54, (-0.16, -0.62, 3.04), (0, 0, 0), 0, None, 32)
    pose(cam, 64, (0, -0.145, 1.11), (0, 0, 0), 0, None, 33)
    pose(cam, 78, (0, -0.07, 0.38), (0, 0, 0), 0, None, 36)
    sc.view_settings.exposure = -0.56
    sc.render.motion_blur_shutter = 0.275

sc.frame_set(1)
sc.render.filepath = "//" + shot + "_"
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (shot + ".blend")), compress=True)
print("Set ready", shot, len(sc.objects), "objects", flush=True)
for f in selected:
    path = out / (shot + ("_%04d.png" % f))
    sc.frame_set(f)
    sc.render.filepath = str(path)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    if not path.is_file():
        raise RuntimeError("Missing frame " + str(f))
    print("Wrote", f, "%.2f" % (time.perf_counter() - t), flush=True)
print("Done", shot, len(selected), flush=True)
