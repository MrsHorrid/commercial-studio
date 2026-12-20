"""Match a level perspective camera to a tracked, fixed, front-facing span.

Call add_camera in Blender. No scene changes occur on import. Pixels are measured
from the upper left of the full frame at 100 percent resolution, before borders.
"""
from math import cos, sin, radians, pi, isfinite


def _triple(values, label):
    values = tuple(float(x) for x in values)
    if len(values) != 3 or not all(isfinite(x) for x in values):
        raise ValueError(label + " needs three finite numbers")
    return values


def track(first, last, *, incoming=(0, 0, 0), outgoing=(0, 0, 0), handles=(0, 0)):
    """Yield (frame, x, y, width). Interpolate in screen space, speeds in px/frame."""
    f0, *a = first
    f1, *b = last
    head, tail = handles
    if not all(type(n) is int for n in (f0, f1, head, tail)) or f0 >= f1 or min(head, tail) < 0:
        raise ValueError("Use two increasing integer frames and nonnegative integer handles")
    a, b = _triple(a, "first"), _triple(b, "last")
    v, w = _triple(incoming, "incoming"), _triple(outgoing, "outgoing")
    n = f1 - f0
    for frame in range(f0 - head, f1 + tail + 1):
        if frame < f0:
            q = [x + dx * (frame - f0) for x, dx in zip(a, v)]
        elif frame > f1:
            q = [x + dx * (frame - f1) for x, dx in zip(b, w)]
        else:
            t = (frame - f0) / n
            k = t*t*(3 - 2*t)
            q = [(1-k)*x + k*y + n*t*(1-t)*((1-t)*dx - t*dy)
                 for x, y, dx, dy in zip(a, b, v, w)]
        if q[2] <= 0 or not all(isfinite(x) for x in q):
            raise ValueError("Invalid span at frame %d. Check width, speeds and handles." % frame)
        yield frame, *q


def add_camera(scene, first, last, *, span, center=(0, 0, 0), yaw=0.0,
               lens_mm=50.0, sensor_mm=36.0, name="Matched move", **motion):
    """Add an unassigned camera to the scene. Span is in Blender units, yaw in degrees.

    Zero yaw looks along +Y. Positive yaw rotates around +Z. The stationary
    reference width must lie along camera-right. User retains the active camera.
    """
    import bpy
    from mathutils import Vector

    if not all(isfinite(n) and n > 0 for n in (span, lens_mm, sensor_mm)) or not isfinite(yaw):
        raise ValueError("Expected positive span, lens, sensor and finite yaw")
    center = Vector(_triple(center, "center"))
    rw, rh = scene.render.resolution_x, scene.render.resolution_y
    aspect = scene.render.pixel_aspect_y / scene.render.pixel_aspect_x
    angle = radians(yaw)
    right = Vector((cos(angle), sin(angle), 0))
    back = Vector((sin(angle), -cos(angle), 0))
    up = Vector((0, 0, 1))
    keys = []
    for f, x, y, width in track(first, last, **motion):
        scale = span / width
        depth = scale * rw * lens_mm / sensor_mm
        pos = center + scale*((rw/2-x)*right + (y-rh/2)*aspect*up) + depth*back
        keys.append((f, pos, depth))

    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    try:
        data.sensor_fit = "HORIZONTAL"
        data.lens, data.sensor_width = lens_mm, sensor_mm
        if abs(data.lens/lens_mm-1) > 1e-5 or abs(data.sensor_width/sensor_mm-1) > 1e-5:
            raise ValueError("Blender clamped the lens or sensor value")
        depths = [depth for _, _, depth in keys]
        data.clip_start = min(data.clip_start, min(depths)/10)
        data.clip_end = max(data.clip_end, max(depths)*2)
        if data.clip_start >= min(depths) or data.clip_end <= max(depths):
            raise ValueError("Move exceeds the camera depth range")
        obj.rotation_euler = (pi/2, 0, angle)
        for f, pos, _ in keys:
            obj.location = pos
            if not obj.keyframe_insert(data_path="location", frame=f, group="Matched move"):
                raise RuntimeError("Unable to insert location at %d" % f)
        # Use local key interpolation. Never change the user's keyframe preferences.
        action = obj.animation_data.action
        if hasattr(action, "layers"):
            curves = [curve for layer in action.layers for strip in layer.strips
                      for bag in strip.channelbags for curve in bag.fcurves]
        else:
            curves = action.fcurves
        for curve in curves:
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
            curve.update()
        scene.collection.objects.link(obj)
    except Exception:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.cameras.remove(data)
        raise
    return obj
