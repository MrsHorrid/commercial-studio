"""Run in a fresh Blender background process, never in an open production file."""
import math
import runpy
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


if not bpy.app.background or bpy.data.is_saved:
    raise RuntimeError("Use --background --factory-startup in a new Blender process")

helpers = runpy.run_path(str(Path(__file__).with_name('anchor_move.py')))
scene = bpy.context.scene
original_camera = scene.camera
center = Vector((1.1, -3, 1))
span = 0.6
worst = 0.0
tested = 0
for width, height, aspect, yaw in [(1920,1080,1,0),(1080,1920,1,37),(1440,1080,4/3,-25)]:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.pixel_aspect_x = aspect
    r = math.radians(yaw)
    delta = Vector((math.cos(r), math.sin(r), 0))*span/2
    # These are independent, known screen-space expectations for linear travel.
    endpoints = ((11, 640, 420, 240), (41, 940, 540, 600))
    opts = dict(incoming=(10,4,12), outgoing=(10,4,12), handles=(4,6))
    cam = helpers["add_camera"](scene, *endpoints, center=center, span=span,
                                lens_mm=65, yaw=yaw, **opts)
    for f in range(7,48):
        scene.frame_set(f)
        left, right = (world_to_camera_view(scene, cam, p) for p in (center-delta, center+delta))
        measured = ((left.x+right.x)*width/2, (1-left.y)*height, (right.x-left.x)*width)
        expected = (640+(f-11)*10, 420+(f-11)*4, 240+(f-11)*12)
        worst = max(worst, *(abs(a-b) for a,b in zip(measured,expected)))
        assert left.z > 0 and right.z > 0 and abs(right.y-left.y) < 0.00001
        tested += 1
    assert scene.camera is original_camera
assert worst < 0.02, worst
eased = list(helpers['track']((5, 0, 0, 100), (9, 100, 100, 200), handles=(1,1)))
assert [x[1] for x in eased] == [0, 0, 15.625, 50, 84.375, 100, 100]
# Rehearse the worked example using the printed mark's position at the join.
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.pixel_aspect_x = 1
cam = helpers["add_camera"](scene, (11, 630, 416, 228), (41, 960, 540, 720),
                            center=(0, 0, 1), span=0.6, incoming=(10, 4, 12),
                            outgoing=(0, 0, 0), handles=(8, 8))
for f,x,y,w in [(10,620,412,216), (11,630,416,228), (41,960,540,720), (49,960,540,720)]:
    scene.frame_set(f)
    p = world_to_camera_view(scene, cam, Vector((0,0,1)))
    edge = world_to_camera_view(scene, cam, Vector((.3,0,1)))
    assert max(abs(p.x*1920-x), abs((1-p.y)*1080-y), abs((edge.x-p.x)*3840-w)) < .02
assert scene.camera is original_camera
before = len(bpy.data.cameras), len(scene.objects)
for kwargs in [dict(span=0), dict(span=1,handles=(1,0),incoming=(0,0,500)),
               dict(span=1,sensor_mm=-3), dict(span=1,lens_mm=0.01)]:
    try:
        helpers["add_camera"](scene, *endpoints, **kwargs)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid input accepted")
    assert before == (len(bpy.data.cameras), len(scene.objects))
print("Checked %d linear frames, worst reprojection error %.6f px. Guide example, easing and rejection checks passed." % (tested, worst))
