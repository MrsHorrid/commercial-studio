"""Build the two practical shots for the cutting exercise. Run from Blender in background mode."""

import argparse
import math
import random
import sys
import time
from math import sin, cos, pi, radians as deg
from pathlib import Path

import bpy
from mathutils import Euler, Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("scene", choices=("transport", "tear"))
parser.add_argument("out", type=Path, help="A new directory outside the skill")
parser.add_argument("--art", type=Path, help="Your own 25:32 artwork, required for tear")
parser.add_argument("--percent", type=int, default=32, help="32 for tests, 100 for final")
parser.add_argument("--samples", type=int)
parser.add_argument(
    "--device", choices=["auto", "cpu", "optix", "cuda", "hip", "metal", "oneapi"], default="auto"
)
parser.add_argument(
    "--frames", default="keys", help="keys, all, none or Blender frame numbers such as 1,20,43-50"
)
parser.add_argument("--accent", default="FF581C", help="Six hex digits without #")
cli = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
    parser.error("Run in a new background process using -b --factory-startup -P. No loaded file.")
if bpy.app.version < (4, 4, 0):
    parser.error("This example uses layered actions. Choose Blender 4.4 or newer. Tested in 5.2.")
tear = cli.scene == "tear"
if tear and (
    not cli.art or not cli.art.is_file() or cli.art.suffix.lower() not in [".png", ".jpg", ".jpeg"]
):
    parser.error("Supply --art with a local 25:32 PNG or JPEG for the tear.")
if not 5 <= cli.percent <= 100 or (cli.samples is not None and not 1 <= cli.samples <= 4096):
    parser.error("Use 5 to 100 percent and 1 to 4096 samples.")
if len(cli.accent) != 6 or set(cli.accent.upper()) - set("ABCDEF0123456789"):
    parser.error("--accent needs six hex digits")
last = 96 if tear else 136
keys = [1, 30, 43, 51, 63, 83] if tear else [1, 23, 47, 55, 80, 103, 123]


def selected(spec):
    if spec == "keys":
        return keys
    if spec == "none":
        return []
    if spec == "all":
        return list(range(1, last + 1))
    result = set()
    for item in spec.split(","):
        v = item.split("-")
        if len(v) > 2 or not all(i.isdigit() for i in v):
            parser.error("Expected 1,4,12-24")
        lo, hi = int(v[0]), int(v[-1])
        if not 1 <= lo <= hi <= last:
            parser.error("Source frames are 1 to " + str(last))
        result.update(range(lo, hi + 1))
    return sorted(result)


frames = selected(cli.frames)
root = cli.out.resolve()
if root.is_relative_to(Path(__file__).resolve().parent):
    parser.error("Render outside the example source folder.")
root.mkdir(parents=True, exist_ok=False)
preview = cli.percent < 100
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
# Device choices only affect this background session. No user preferences are saved.
if cli.device != "cpu":
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for api in (
        ["OPTIX", "METAL", "HIP", "CUDA", "ONEAPI"]
        if cli.device == "auto"
        else [cli.device.upper()]
    ):
        try:
            prefs.compute_device_type = api
            prefs.refresh_devices()
            for gpu in prefs.devices:
                gpu.use = gpu.type == api
            if any(g.use for g in prefs.devices):
                sc.cycles.device = "GPU"
                break
        except (TypeError, ValueError, RuntimeError):
            continue
print("Render device", sc.cycles.device, flush=True)
sc.cycles.samples = cli.samples or ((4 if tear else 6) if preview else (16 if tear else 32))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 4
sc.cycles.sample_clamp_indirect = 5.0
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.055 if preview else 0.021
sc.render.fps = 25
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = cli.percent
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 13
sc.render.use_persistent_data = True
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.28
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.14 if tear else -0.45
sc.frame_start = 1
sc.frame_end = last
wr = bpy.data.worlds.new("At night")
sc.world = wr
if wr.node_tree is None:
    wr.use_nodes = True
wr.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.35, 0.47, 0.61, 1)
wr.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.075


def coll(n):
    c = bpy.data.collections.new(n)
    sc.collection.children.link(c)
    return c


body = coll("01    |    Housing and head assembly")
wheels = coll("02    |    Supply and takeup reels")
dials = coll("03    |    Meters and buttons")
studio = coll("04    |    Camera and lighting")
random.seed(7)


def col(code):
    return tuple(((int(code[k : k + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for k in (0, 2, 4)) + (
        1.0,
    )


def mat(name, rgb, r=0.36, m=0, light=0, grit=0, coat=0):
    a = bpy.data.materials.new(name)
    if a.node_tree is None:
        a.use_nodes = True
    nodes = a.node_tree.nodes
    links = a.node_tree.links
    sh = nodes.get("Principled BSDF")
    for k, v in {
        "Base Color": col(rgb),
        "Roughness": r,
        "Metallic": m,
        "Coat Weight": coat,
    }.items():
        sh.inputs[k].default_value = v
    if light:
        sh.inputs["Emission Color"].default_value = col(rgb)
        sh.inputs["Emission Strength"].default_value = light
    if grit:
        tex = nodes.new("ShaderNodeTexCoord")
        pat = nodes.new("ShaderNodeTexNoise")
        pat.inputs["Scale"].default_value = 34
        pat.inputs["Detail"].default_value = 2.5
        links.new(tex.outputs["Object"], pat.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = grit
        bump.inputs["Distance"].default_value = 0.012
        links.new(pat.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs[0], sh.inputs["Normal"])
        remap = nodes.new("ShaderNodeMapRange")
        remap.inputs["To Min"].default_value = r - 0.105
        remap.inputs["To Max"].default_value = r + 0.105
        links.new(pat.outputs["Fac"], remap.inputs[0])
        links.new(remap.outputs[0], sh.inputs["Roughness"])
        tex.location = (-900, 0)
        pat.location = (-690, 0)
        bump.location = (-400, -160)
        remap.location = (-400, 300)
    return a


deck = mat("Baked basalt enamel", "252A2F", 0.43, 0.63, 0, 0.35)
rim = mat("Brushed nickel", "C5C7C9", 0.26, 0.94, 0, 0.24)
graph = mat("Graphite", "4E555B", 0.25, 0.85, 0, 0.2)
gun = mat("Anodized gray", "83898C", 0.29, 0.92, 0, 0.21)
silver = mat("Champagne aluminium", "ECE7DB", 0.30, 0.84, 0, 0.28)
steel = mat("Steel", "DBDFE7", 0.145, 0.98, 0, 0.05)
coal = mat("Rubber", "121517", 0.54, 0.04, 0, 0.37)
black = mat("Slots", "06090C", 0.61, 0.2)
bake = mat("Bakelite", "15181A", 0.35, 0.18, 0, 0.22, 0.23)
tape = mat("Oxide coating", "412D24", 0.4, 0.25, 0, 0.11)
fire = mat("Poppy lacquer", cli.accent, 0.255, 0.17, 0.11, 0.1, 0.17)
amber = mat("Transport enamel", "FB9125", 0.316, 0.23, 0.175, 0.09)
ice = mat("Blue-green enamel", "41E8FE", 0.32, 0.35, 0.25, 0.12)
warm = mat("Lettering", "F3EAD2", 0.399, 0.27, 0.115, 0.1)
gray = mat("Scale", "B6B7AD", 0.351, 0.42, 0, 0.23)
lit = mat("Incandescent", cli.accent, 0.21, 0.07, 6)
blue = mat("Play pilot", "2AE0FF", 0.19, 0.12, 4)
dial = mat("Warm linen", "FFB452", 0.65, 0.1, 1.5, 0.1)
blackInk = mat("Dial screen printing", "3C2112", 0.77)
current = body


def put(n, data, p, ma=None, par=None):
    o = bpy.data.objects.new(n, data)
    current.objects.link(o)
    o.parent = par
    o.location = p
    if ma:
        data.materials.append(ma)
    return o


def obj(n, v, pol, center, ma, bevel=0, par=None):
    me = bpy.data.meshes.new(n)
    me.from_pydata(v, [], pol)
    me.update()
    o = put(n, me, center, ma, par)
    if bevel:
        b = o.modifiers.new("Radius", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.harden_normals = True
        b.limit_method = "ANGLE"
        b.angle_limit = 0.24
        m = o.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        m.keep_sharp = True
    return o


def slab(n, pts, z, h, ma, b=0, par=None, x=0, y=0):
    count = len(pts)
    v = [(u, v, k * h / 2) for k in (-1, 1) for u, v in pts]
    pol = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    pol += [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count)]
    return obj(n, v, pol, (x, y, z), ma, b, par)


def box(n, x, y, z, w, d, h, ma, b=0, par=None, rot=0):
    o = slab(
        n,
        [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)],
        z,
        h,
        ma,
        b,
        par,
        x,
        y,
    )
    o.rotation_euler.z = deg(rot)
    return o


def wheel(n, x, y, z, rad, h, ma, b=0, par=None, num=96):
    o = slab(
        n,
        [(rad * cos(2 * pi * i / num), rad * sin(2 * pi * i / num)) for i in range(num)],
        z,
        h,
        ma,
        b,
        par,
        x,
        y,
    )
    for f in list(o.data.polygons)[2:]:
        f.use_smooth = True
    return o


def ann(n, x, y, z, r, R, h, ma, b=0, par=None, start=0, end=360, num=156):
    close = end - start > 359.99
    k = num if close else max(2, math.ceil(num * (end - start) / 360))
    pts = []
    for i in range(k + (0 if close else 1)):
        a = deg(start + (end - start) * i / k)
        pts.extend(
            [(s * cos(a), s * sin(a), zz * h / 2) for s, zz in ((r, -1), (R, -1), (R, 1), (r, 1))]
        )
    faces = []
    for i in range(k):
        l = i * 4
        q = ((i + 1) % (len(pts) // 4)) * 4
        for j in range(4):
            faces.append((l + j, q + j, q + (j + 1) % 4, l + (j + 1) % 4))
    if not close:
        faces += [(0, 1, 2, 3), (-1 + len(pts), -2 + len(pts), -3 + len(pts), -4 + len(pts))]
    o = obj(n, pts, faces, (x, y, z), ma, b, par)
    for p in list(o.data.polygons)[: 4 * k]:
        if p.index % 2 == 1:
            p.use_smooth = True
    return o


def letters(msg, x, y, z, size, m, par=None, rot=0, spacing=1.1):
    f = bpy.data.curves.new("Ink " + msg, "FONT")
    f.body = msg
    f.size = size
    f.space_character = spacing
    f.align_x = "CENTER"
    f.align_y = "CENTER"
    o = put(msg, f, (x, y, z), m, par)
    o.rotation_euler.z = deg(rot)
    return o


def screw(x, y, z, r, par=None):
    wheel("Countersink", x, y, z, r * 1.32, 0.024, black, 0.008, par, 42)
    wheel("Machined screw", x, y, z + 0.02, r, 0.09, steel, 0.028, par, 48)
    a = random.uniform(1, 80)
    for d in (a, a + 90):
        box("Crosshead", x, y, z + 0.068, r * 1.44, r * 0.33, 0.009, black, 0, par, d)


def key(o, p, frame):
    o.keyframe_insert(data_path=p, frame=frame)


if not tear:
    # cast chassis
    box("Rail", 0, 0, -2.35, 37.5, 41.5, 4.5, coal, 0.55)
    box("Outer shell", 0, 0, -0.64, 36.4, 40.6, 1.14, gun, 0.37)
    box("Main face", 0, 0, -0.44, 35.9, 40.15, 1, deck, 0.29)
    for x in [-17.1, 17.1]:
        for y in [-19, -6.5, 17.2]:
            screw(x, y, 0.073, 0.175)
    for y in [17.14, -6.97, -13.33]:
        box("Seam", 0, y, 0.069, 32.6, 0.06, 0.018, black)
        box("Silver edge", 0, y - 0.05, 0.069, 32.6, 0.015, 0.019, gun)
    letters("R E E L    /    2", 0, 18.64, 0.075, 0.76, gray)
    for j in [-1, 1]:
        for k in range(16):
            box("Vent", j * (5.5 + k * 0.65), 18.53, 0.07, 0.36, 1.57, 0.02, black, 0.009)
    # revolvers
    current = wheels
    rotors = []
    for left in [True, False]:
        x = -8.18 if left else 8.18
        y = 8.55
        r = 6.92 if left else 4.94
        a = put("SUPPLY" if left else "TAKEUP", None, (x, y, 0))
        rotors.append(a)
        a.empty_display_size = 0.6
        wheel("Recess", x, y, 0.075, 7.99, 0.045, black, 0.01, None, 164)
        ann("Seat edge", x, y, 0.135, 7.88, 8.015, 0.17, graph, 0.036)
        wheel("Flange", 0, 0, 0.46, 7.735, 0.19, gun, 0.058, a, 192)
        wheel("Hub", 0, 0, 0.99, 3.17, 0.98, bake, 0.04, a, 128)
        ann("Oxide stock", 0, 0, 0.949, 3.17, r, 0.76, tape, 0.025, a)
        for k in range(21):
            rr = 3.25 + (r - 3.35) * k / 21 + random.uniform(-0.047, 0.047)
            ann("Wound stock", 0, 0, 1.33, rr, rr + 0.010, 0.005, coal, 0, a)
        # lathed radial slots between the three spokes
        wheel("Carrier", 0, 0, 1.555, 3.62, 0.223, silver, 0.051, a, 178)
        ann("Outer band", 0, 0, 1.555, 6.56, 7.73, 0.224, silver, 0.049, a, num=208)
        for i in range(3):
            ang = 120 * i + 10
            ann("Spoke", 0, 0, 1.556, 3.49, 6.66, 0.221, silver, 0.050, a, ang - 21, ang + 21)
            ann(
                "Index stripe",
                0,
                0,
                1.675,
                3.68,
                7.61,
                0.016,
                fire if i == 0 else graph,
                0,
                a,
                ang - 14,
                ang + 14,
            )
            if i == 0:
                for u in range(3):
                    ann(
                        "Mark",
                        0,
                        0,
                        1.69,
                        6.34 + u * 0.23,
                        6.47 + u * 0.23,
                        0.004,
                        warm,
                        0,
                        a,
                        ang - 8,
                        ang + 8,
                    )
            else:
                letters(
                    "07   /   L" if i == 1 else "STEREO",
                    5.5 * cos(deg(ang)),
                    5.5 * sin(deg(ang)),
                    1.694,
                    0.60,
                    gray,
                    a,
                    ang,
                )
            for v in (ang - 43, ang + 43):
                wheel(
                    "Locating hole",
                    7.132 * cos(deg(v)),
                    7.132 * sin(deg(v)),
                    1.676,
                    0.223,
                    0.008,
                    black,
                    0,
                    a,
                    48,
                )
            ang = deg(ang)
            screw(3.13 * cos(ang), 3.13 * sin(ang), 1.688, 0.185, a)
        ann("Groove", 0, 0, 1.67, 7.503, 7.545, 0.009, graph, 0, a)
        ann("Spindle flange", 0, 0, 1.699, 2.34, 2.64, 0.127, steel, 0.021, a)
        wheel("Spindle rubber", 0, 0, 1.765, 2.429, 0.28, black, 0.07, a)
        wheel("Pressure cap", 0, 0, 2.07, 2.24, 0.666, bake, 0.14, a)
        for i in range(68):
            ang = 2 * pi * i / 68
            box(
                "Grip",
                2.24 * cos(ang),
                2.24 * sin(ang),
                2.057,
                0.096,
                0.11,
                0.395,
                graph,
                0.013,
                a,
                math.degrees(ang),
            )
        ann("Lock ring", 0, 0, 2.406, 1.83, 2.02, 0.042, gun, 0.015, a)
        wheel("Centre boss", 0, 0, 2.455, 1.3, 0.15, rim, 0.051, a)
        wheel("Lock", 0, 0, 2.543, 0.86, 0.119, steel, 0.017, a)
        for j in range(3):
            ang = 2 * pi * j / 3
            o = box(
                "Teeth",
                0.75 * cos(ang),
                0.75 * sin(ang),
                2.62,
                0.91,
                0.26,
                0.19,
                bake,
                0.08,
                a,
                math.degrees(ang),
            )
        wheel("Hub pin", 0, 0, 2.68, 0.49, 0.26, gun, 0.059, a)
        ann("Red line", 0, 0, 2.437, 1.69, 1.77, 0.02, fire, 0, a, 0, 135)
        # wind down, then reverse, and release
        for f, angle in [
            (0, -15),
            (30, 132),
            (42, 203),
            (43, 210),
            (52, 210),
            (55, 205),
            (64, 146),
            (65, 117),
            (86, -1250),
            (95, -1400),
            (96, -1400),
            (106, -1400),
            (118, -1330),
            (136, -1210),
            (138, -1198),
        ]:
            a.rotation_euler.z = deg(angle * 6.75 / r + (45 if left else -75))
            key(a, "rotation_euler", f)
    # tape exits the bottom of each reel and wraps over guides
    current = body
    for sign in [-1, 1]:
        for ax, ay, r in [(14.44, -1.13, 1.05), (10.32, -3.7, 1.33), (6.91, -3.5, 0.70)]:
            x = sign * ax
            y = ay
            wheel("Thrust washer", x, y, 0.25, r * 1.34, 0.32, graph, 0.06)
            wheel("Rubber guide", x, y, 0.95, r, 1.06, coal, 0.09)
            wheel("Chrome cap", x, y, 1.57, r * 1.06, 0.16, steel, 0.042)
            wheel("Guide insert", x, y, 1.7, r * 0.79, 0.11, graph, 0.042)
            screw(x, y, 1.76, 0.149)

        def span(x1, y1, x2, y2):
            box(
                "Magnetic tape",
                sign * (x1 + x2) / 2,
                (y1 + y2) / 2,
                0.943,
                math.hypot(x2 - x1, y2 - y1),
                0.043,
                0.74,
                tape,
                0.006,
                None,
                math.degrees(math.atan2(y2 - y1, sign * (x2 - x1))),
            )

        span(15.05 if sign == -1 else 12.78, 7.37, 15.46, -1.29)
        span(15.06, -2.0, 10.75, -4.96)
        span(10.42, -5.055, 0, -4.64)
    box("Record / playback head", 0, -2.34, 1.1, 11.3, 6.83, 2.0, black, 0.41)
    box("Bevel", 0, -2.34, 2.11, 11.22, 6.75, 0.23, gun, 0.112)
    box("Cover", 0, -2.34, 2.234, 10.99, 6.52, 0.19, deck, 0.082)
    for i in range(-8, 9):
        box("Head fins", i * 0.518, -0.58, 2.36, 0.224, 1.97, 0.07, black, 0.025)
    letters("M A G N E T I C", 0, -2.78, 2.345, 0.63, warm)
    letters("7.5   |   15   IPS", 0, -4.15, 2.345, 0.47, gray)
    for x in [-4.65, 4.65]:
        screw(x, -4.55, 2.342, 0.15)

    current = dials
    # Silk-screened meters, lacquered pointers
    for side, x in enumerate([-5.5, 5.5]):
        y = -10.05
        box("Pocket", x, y, 0.43, 10.62, 5.78, 0.74, black, 0.31)
        box("Surround", x, y, 0.74, 10.47, 5.63, 0.45, graph, 0.21)
        box("Light well", x, y, 0.867, 10.12, 5.41, 0.376, bake, 0.129)
        box("Backlight", x, y, 1.03, 9.58, 4.86, 0.095, dial, 0.045)
        cy = y - 4.99
        ann("Arc", x, cy, 1.086, 6.095, 6.18, 0.01, blackInk, 0, None, 73, 126)
        ann("Headroom", x, cy, 1.09, 5.95, 6.18, 0.013, fire, 0, None, 54, 73)
        for j in range(37):
            d = 126 - j * 2
            a = deg(d)
            big = j % 3 == 0
            rr = 6.35 if big else 6.27
            box(
                "Scale",
                x + rr * cos(a),
                cy + rr * sin(a),
                1.1,
                0.40 if big else 0.22,
                0.041 if big else 0.022,
                0.014,
                blackInk if d > 73 else fire,
                0,
                None,
                d,
            )
            if big:
                letters(
                    ["20", "10", "7", "5", "4", "3", "2", "1", "0", "+1", "2", "3", ""][j // 3],
                    x + 6.89 * cos(a),
                    cy + 6.89 * sin(a),
                    1.12,
                    0.407,
                    blackInk if d > 73 else fire,
                    None,
                    d - 90,
                )
        letters("VU", x, y - 0.57, 1.115, 0.90, blackInk)
        letters("L" if side == 0 else "R", x - 3.8, y - 1.56, 1.115, 0.57, blackInk)
        # motion arc around an off-screen pivot
        a = put("Needle", None, (x, cy, 1.174))
        a.empty_display_size = 0.05
        box("Carbon", 0, 4.94, 0, 0.073, 3.91, 0.047, black, 0.014, a)
        for f in range(0, 139, 3):
            val = (
                0
                if f in range(45, 106)
                else max(0, 0.6 + 0.22 * sin(0.73 * f + side * 0.31) + 0.13 * cos(0.314 * f))
            )
            a.rotation_euler.z = deg(34 - val * 64)
            key(a, "rotation_euler", f)
        box("Lower bezel", x, y - 2.42, 1.24, 10.29, 0.7, 0.34, coal, 0.132)
        for q in [-1, 1]:
            screw(x + q * 4.39, y - 2.42, 1.412, 0.084)
    for x in [-13.94, 13.94]:
        for y in [-10.11, -16.39]:
            wheel("Recess", x, y, 0.21, 2.5, 0.24, black, 0.08)
            for k in range(41):
                a = deg(-40 + 6.5 * k)
                ra = 2.33
                box(
                    "Gain",
                    x + ra * cos(a),
                    y + ra * sin(a),
                    0.35,
                    0.275 if k % 5 == 0 else 0.125,
                    0.034,
                    0.019,
                    warm,
                    0,
                    None,
                    math.degrees(a),
                )
            wheel("Gain control", x, y, 1.34, 1.88, 2.2, graph, 0.125)
            for i in range(65):
                a = 2 * pi * i / 65
                box(
                    "Knurl",
                    x + 1.88 * cos(a),
                    y + 1.88 * sin(a),
                    1.26,
                    0.12,
                    0.093,
                    1.74,
                    rim,
                    0.022,
                    None,
                    math.degrees(a),
                )
            wheel("Knob cap", x, y, 2.45, 1.73, 0.18, silver, 0.053)
            ann("Rim", x, y, 2.54, 1.52, 1.55, 0.01, graph)
            box("Index", x - 0.55, y + 1, 2.549, 0.135, 1.14, 0.014, fire, 0, None, 31)
            letters("LEVEL" if y > -12 else "SPEED", x, y - 2.28, 0.095, 0.404, warm)
    # Key bed
    box("Keys", 0, -16.41, 0.222, 20.58, 4.688, 0.42, black, 0.16)

    def triangle(x, y, z, s, m, par, d=1):
        pts = [(-0.52 * s, -0.654 * s), (0.58 * s, 0), (-0.52 * s, 0.654 * s)]
        if d < 0:
            pts = [(-u, v) for u, v in reversed(pts)]
        return slab("Legend", pts, z, 0.017, m, 0.003, par, x, y)

    for i in range(5):
        x = (i - 2) * 4
        y = -16.41
        a = put(["Wind", "Reverse", "Stop", "Play", "Record"][i], None, (x, y, 0))
        a.empty_display_size = 0.4
        box("Key", 0, 0, 1.0, 3.88, 4.08, 1.49, bake if i != 4 else fire, 0.205, a)
        box(
            "Key cap", 0, -0.05, 1.72, 3.71, 3.79, 0.178, [graph, fire, gun, ice, fire][i], 0.085, a
        )
        for h in range(3):
            box(
                "Milled line",
                0,
                -1.265 - 0.169 * h,
                1.813,
                3.18,
                0.063,
                0.037,
                coal if i != 4 else tape,
                0.014,
                a,
            )
        z = 1.829
        if i < 2:
            for p in [-1, 1]:
                triangle(p * 0.59, 0.24, z, 1.02, warm if i == 0 else black, a, 1 if i == 0 else -1)
        elif i == 2:
            box("Stop", 0, 0.21, z, 1.54, 1.54, 0.02, black, 0.009, a)
        elif i == 3:
            triangle(0.09, 0.185, z, 1.52, black, a)
        else:
            wheel("Record", 0, 0.21, z, 0.826, 0.036, warm, 0.011, a)
        if i in [1, 3]:
            pts = (
                [(0, 0), (44, 0), (48, -0.827), (51, -0.71), (90, -0.71), (95, 0)]
                if i == 1
                else [
                    (0, -0.69),
                    (39, -0.69),
                    (44, 0),
                    (98, 0),
                    (103, -0.83),
                    (108, -0.71),
                    (138, -0.71),
                ]
            )
            for f, z in pts:
                a.location.z = z
                key(a, "location", f)
        ann("Pilot", x, -13.803, 0.14, 0.107, 0.16, 0.106, steel, 0.015)
        wheel(
            "On",
            x,
            -13.803,
            0.197,
            0.111,
            0.097,
            lit if i == 1 else (blue if i == 3 else coal),
            0.038,
        )
    letters("M O N I T O R", 0, -19.202, 0.071, 0.46, gray)
    current = studio

    def area(name, loc, target, power, co, w, h, spread=146):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.color = co
        data.shape = "RECTANGLE"
        data.size = w
        data.size_y = h
        data.spread = deg(spread)
        o = put(name, data, loc)
        o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
        return o

    area("North softbox", (-14, 24, 28), (-6, 2, 0), 5880, (1, 0.74, 0.53), 21, 5)
    area("Cool strip", (19, 2, 13), (0, 1, 0), 5930, (0.29, 0.68, 1), 2.45, 27)
    area("Warm red rim", (-29, -13, 6), (-8, 0, 0), 5420, (1, 0.19, 0.046), 4.5, 32)
    area("Window", (1, -32, 25), (5, -4, 1), 2640, (0.8, 0.91, 1), 18, 6)
    area("Vertical catchlight", (-12, 4, 35), (0, 5, 0), 1940, (0.91, 0.96, 1), 3, 31)
    area("Cold edge", (-26, 13, 8), (-9, 9, 1), 2450, (0.23, 0.63, 1), 3, 17)
    area("Slot light", (17, 21, 8), (4, 9, 0), 4770, (0.85, 0.96, 1), 10, 2.7)
    camd = bpy.data.cameras.new("Macro 67")
    cam = put("Filmed transport", camd, (0, 0, 50))
    sc.camera = cam
    camd.lens = 67
    camd.dof.use_dof = True
    camd.dof.aperture_blades = 9
    camd.clip_start = 0.04

    def pose(f, target, span, dx, dy, roll, stop):
        origin = Vector(target)
        d = span * camd.lens / camd.sensor_width
        e = Euler((deg(dx), deg(dy), deg(roll)), "XYZ")
        cam.location = origin + e.to_matrix() @ Vector((0, 0, d))
        cam.rotation_euler = e
        camd.dof.focus_distance = d
        camd.dof.aperture_fstop = stop / (62 if 42 < f < 65 or 95 < f < 113 else 90)
        key(cam, "location", f)
        key(cam, "rotation_euler", f)
        key(camd.dof, "focus_distance", f)
        key(camd.dof, "aperture_fstop", f)

    # tall frame span equals vertical field at focus
    for a in [
        (0, (-7.78, 8.05, 2.42), 8.0, 37, -18, 40, 6.6),
        (9, (-7.64, 5.61, 2.10), 17.5, 21, -12, 20, 3.9),
        (20, (-6.94, 4.35, 1.75), 21.5, 12, -9, 11, 4.3),
        (34, (-6.6, 4.18, 1.8), 22.73, 9, -4, 8, 4.7),
        (42, (-5.06, 4.16, 1.76), 28.7, 4, -1, 3, 4.2),
        (43, (-4.85, -16.08, 1.81), 10.4, 50, -20, -17, 3.2),
        (48, (-4.0, -16.32, 1.08), 9.4, 46, -18, -19, 3.1),
        (56, (-3.95, -15.9, 1.15), 8.8, 42, -13, -17, 2.9),
        (64, (-3.94, -15.5, 1.12), 8.45, 36, -12, -16, 2.6),
        (65, (7.65, 7.8, 2.6), 10.6, 29, 21, -17, 3.2),
        (76, (3.15, 7.16, 1.6), 28, 17, 12, -27, 4.4),
        (86, (0.07, 5.78, 1.5), 36.77, 10, 5, -24, 4.8),
        (95, (0.07, 5.23, 1.7), 40.11, 7, 4, -21, 5.2),
        (96, (3.93, -16.45, 1.8), 10.0, 46, 18, 17, 3.1),
        (103, (4.01, -16.42, 1.06), 8.7, 37, 16, 14, 2.9),
        (112, (4.22, -16.31, 1.12), 8.3, 33, 13, 11, 2.9),
        (113, (-4.6, -10.14, 1.13), 15.1, 33, -8, 10, 4.4),
        (128, (-5.05, -9.55, 1.15), 11.5, 15, -5, 6, 4.2),
        (136, (-5.5, -9.7, 1.12), 9.52, 11, -1, 0, 4.9),
    ]:
        pose(*a)
    for o in [cam, camd] + rotors:
        for layer in o.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points:
                            if int(kp.co.x) in [42, 64, 95, 112] and o in [cam, camd]:
                                kp.interpolation = "CONSTANT"
                            elif o in rotors and kp.co.x < 43:
                                kp.interpolation = "LINEAR"
                            else:
                                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    for name, n in [
        ("Introduction", 1),
        ("Rewind key", 43),
        ("Reverse", 65),
        ("Play", 96),
        ("VU", 113),
    ]:
        sc.timeline_markers.new(name, frame=n)

else:
    import numpy as np

    rng = np.random.default_rng(142)
    # the desktop is real, with very shallow grooves
    desk = mat("Black pulp surface", "0F151B", 0.87, 0.02, 0, 0.39)
    box("Cover", 0, 0, -0.25, 29, 29, 0.45, desk, 0.15)
    # a warm light spill is just visible at the edge of the page
    pulp = mat("Fibre", "FFF5DC", 0.78, 0, 0, 0.05)
    printMat = mat("Ink and paper", "FFFBF6", 0.73, 0, 0, 0.10)
    im = bpy.data.images.load(str(cli.art.resolve()))
    if abs(im.size[0] / im.size[1] - 25 / 32) > 0.005:
        raise ValueError("Art ratio must be 25:32. Pad outside, without stretching type.")
    im.pack()
    im.filepath = "//Art" + cli.art.suffix.lower()
    nodes = printMat.node_tree.nodes
    links = printMat.node_tree.links
    node = nodes.new("ShaderNodeTexImage")
    node.image = im
    node.location = (-620, 560)
    node.extension = "EXTEND"
    links.new(node.outputs[0], nodes.get("Principled BSDF").inputs["Base Color"])

    # top and bottom of the sheet share an irregular tear profile until separated
    def noise(amt, n, seed):
        return np.interp(
            np.linspace(0, 1, n), np.linspace(0, 1, seed), rng.uniform(-amt, amt, seed)
        )

    nx = 450
    nr = 38
    seam = (
        0.017
        + noise(0.105, nx, 12)
        + noise(0.069, nx, 60)
        + noise(0.027, nx, 270)
        + noise(0.014, nx, nx)
    )
    fib = rng.uniform(0.005, 0.057, nx)
    xs = np.linspace(-4.5, 4.5, nx)

    def ease(x):
        u = np.clip(x, 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    def sheet(top):
        sign = 1 if top else -1
        rows = np.linspace(0, 1, nr) ** 1.3
        X = np.tile(xs, nr)
        Y = (seam[None, :] + rows[:, None] * (sign * 5.76 - seam[None, :])).ravel()
        # extra row at the edge for exposed inner fibres
        X = np.concatenate([xs + noise(0.023, nx, nx), X])
        Y = np.concatenate([seam - fib * sign, Y])
        U = (X + 4.5) / 9
        V = (Y + 5.76) / 11.52

        def verts(f):
            # the tensile wave travels right to left
            u = (4.5 - X) / 9.0
            q = ease((f - 35 - 17 * u) / 8.0)
            release = ease((f - 52) / 17.0)
            distance = Y * sign
            contact = ease((f - 29 - 17 * u) / 7.0)
            small = (
                0.026 * np.cos(1.7 * X + Y * 0.4)
                + 0.017 * np.sin(Y * 1.85 - X * 0.41)
                + 0.007 * np.cos(X * 5.0)
            )
            height = (
                0.41
                + 0.07 * (X / 4.5) ** 4
                + small
                + 0.025 * np.cos(Y * 4 + X * 0.55)
                + 0.047 * np.sin(X * 1.75 - Y * 0.14)
            )
            ripple = np.exp(-np.maximum(0.0, distance) * 0.65) * np.power((X + 4.6) / 9.1, 1.4)
            h = (
                height
                + 0.051 * np.sin(0.6 * X + f * 0.068 - Y * 0.24)
                + 0.24 * ripple * contact * (1 - q)
            )
            x = X.copy()
            y = Y.copy()
            if top:
                h += (
                    q
                    * (0.14 - 0.12 * release)
                    * (0.5 + 0.5 * np.sin(0.9 * X + f * 0.146))
                    * np.exp(-0.65 * distance)
                )
                y += q * (0.022 + 0.045 * (1 - release)) * (X + 4.5)
                x -= 0.15 * release
                y += 0.26 * release
            else:
                degree = q * (0.04 + 0.16 * (1 + np.sin(f * 0.123))) * np.exp(-0.27 * distance)
                x += q * (0.02 * (X + 4.5) - 0.20 * distance) + 1.32 * release
                y -= (
                    q * (0.065 + 0.255 * (X + 4.5)) * (0.95 - 0.025 * distance)
                    + 12.7 * release**1.7
                )
                h += (
                    q * (0.23 + 0.26 * (X + 4.5)) * np.exp(-0.22 * distance)
                    + 0.31 * degree
                    + 1.29 * release
                )
                h += q * (0.24 * np.sin(X + 0.25 * f - Y * 0.66)) + 0.58 * release * np.cos(
                    0.6 * X + f * 0.17
                ) * np.sin(0.61 * Y + f * 0.05)
            h[:nx] -= 0.012
            return np.stack([x, y, h], axis=-1).astype("f")

        faces = []
        for r in range(nr):
            for i in range(nx - 1):
                a = r * nx + i
                f = [a, a + 1, a + nx + 1, a + nx]
                faces.append(f if top else f[::-1])
        o = obj(
            "Print   /   upper" if top else "Print   /   lower",
            verts(1).tolist(),
            faces,
            (0, 0, 0),
            printMat,
        )
        me = o.data
        me.materials.append(pulp)
        for f in me.polygons:
            f.use_smooth = True
            f.material_index = int(f.index < nx - 1)
        uv = me.uv_layers.new(name="Transcript")
        idx = np.zeros(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", idx)
        uv.data.foreach_set("uv", np.stack([U[idx], V[idx]], axis=-1).astype("f").ravel())
        sh = o.shape_key_add(name="Base")
        for k in (
            [1, 15, 26, 30] + list(range(32, 70, 2)) + [73, 87, 96]
            if top
            else [1, 15, 26, 30] + list(range(32, 70, 2)) + [73, 96]
        ):
            keyframe = o.shape_key_add(name="Tension  %02d" % k, from_mix=False)
            keyframe.data.foreach_set("co", verts(k).ravel())
        ks = o.data.shape_keys
        ks.use_relative = False
        fs = [0, 1, 15, 26, 30] + list(range(32, 70, 2)) + ([73, 87, 96] if top else [73, 96])
        for j, k in enumerate(fs):
            ks.eval_time = j * 10
            key(ks, "eval_time", k)
        for sh in ks.key_blocks:
            sh.interpolation = "KEY_LINEAR"
        for layer in ks.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
        s = o.modifiers.new("Stock", "SOLIDIFY")
        s.thickness = 0.012
        s.offset = -1
        s.material_offset_rim = 1
        for f, x, y, rot in [
            (1, 0.05, 0.77, -5.1),
            (20, -0.01, 0.85, -3.7),
            (33, -0.06, 0.83, -2.8),
            (50, -0.09, 0.90, -1.6),
            (63, -0.22, 0.9, 1.9),
            (79, -0.37, 0.7, 1.19),
            (96, -0.44, 0.56, 0.62),
        ]:
            o.location = (x, y, 0)
            o.rotation_euler.z = deg(rot)
            key(o, "location", f)
            key(o, "rotation_euler", f)
        return o

    up = sheet(True)
    low = sheet(False)
    current = studio

    def area(name, loc, target, power, co, w, h, spread=146):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.color = co
        data.shape = "RECTANGLE"
        data.size = w
        data.size_y = h
        data.spread = deg(spread)
        o = put(name, data, loc)
        o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
        return o

    area("Top left", (-10, 9, 20), (0, 0, 0.3), 6300, (1.0, 0.925, 0.82), 11, 7)
    area("Fill", (13, -9, 8), (0, 0, 0), 1350, (0.6, 0.76, 1.0), 8, 4)
    area("Edge", (-6, -12, 4), (0, 1, 0.1), 330, (1.0, 0.54, 0.28), 8, 2)
    camd = bpy.data.cameras.new("Repro stand")
    cam = put("Overhead", camd, (0, 0, 32))
    sc.camera = cam
    camd.lens = 56
    camd.clip_start = 0.05
    for f, height in [(1, 30.6), (12, 31.48), (34, 30.6), (49, 30.42), (66, 30.47), (96, 29.75)]:
        cam.location.z = height
        key(cam, "location", f)

stem = "Paper" if tear else "Reel"
folder = root / "frames"
folder.mkdir()
if tear:
    for name, f in [
        ("Read", 1),
        ("Seam starts", 35),
        ("Drop driver", 52),
        ("Check separation", 55),
        ("Clean hold", 75),
    ]:
        sc.timeline_markers.new(name, frame=f)
sc.frame_set(50 if tear else 23)
sc.render.filepath = "//frames/" + stem + "_"
for window in bpy.context.screen.areas if bpy.context.screen else []:
    if window.type == "VIEW_3D":
        space = window.spaces.active
        space.region_3d.view_perspective = "CAMERA"
        space.region_3d.view_camera_zoom = 6
        space.overlay.show_overlays = False
        space.shading.color_type = "TEXTURE"
bpy.ops.wm.save_as_mainfile(
    filepath=str(root / (cli.scene + ".blend")), compress=True, relative_remap=False
)
for f in frames:
    fp = folder / (stem + "_%04d.png" % f)
    sc.frame_set(f)
    sc.render.filepath = str(fp)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    if not fp.is_file():
        raise RuntimeError("Frame failed: " + str(fp))
    print("Written", f, round(time.perf_counter() - t, 2), flush=True)
print("Finished", cli.scene, len(frames), str(root), flush=True)
