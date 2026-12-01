"""Shared helpers for the portfolio's procedural Blender builds (run inside Blender 5.x Python).

Blender is Z-up. The glTF exporter converts to three.js Y-up, so Blender (x, y, z) arrives as (x, z, -y).
All looping animations share one timeline of LOOP frames at FPS, exported as a single "Scene" clip,
so every period used here must divide LOOP evenly.
"""
import math
import random

import bmesh
import bpy
from bpy_extras import anim_utils
from mathutils import Matrix, Vector, noise

FPS = 24
LOOP = 240  # 10 s
FONT_PATH = "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf"
# Rotation that stands a flat XY item (text, screens) upright, facing the camera side (+Y).
FRONT = (math.pi / 2, 0, math.pi)


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = LOOP
    _mats.clear()


# ------------------------------------------------------------------ materials
_mats = {}


def hexc(h):
    """'#rrggbb' -> linear RGB tuple (Blender colour inputs are linear)."""
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def mat(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0, alpha=1.0, coat=0.0):
    """Principled material cached by name. `color`/`emit` are '#hex' strings."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*hexc(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*hexc(emit), 1)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    _mats[name] = m
    return m


# ------------------------------------------------------------------ object plumbing
def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    return o


def finish(o, name, material=None, parent=None, smooth=35, bevel=0.0, bevel_segs=3, flat=False):
    """Name, material, optional bevel, smoothing and parenting for a freshly added primitive."""
    o.name = name
    if o.data:
        o.data.name = name
    if material is not None and o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(material)
    if bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = bevel_segs
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(40)
        apply_mods(o)
    if o.type == "MESH":
        active(o)
        if flat:
            bpy.ops.object.shade_flat()
        elif smooth:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth))
    if parent is not None:
        # coordinates passed to the primitive helpers are local to `parent`
        o.parent = parent
    return o


def apply_mods(o):
    active(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def set_parent(o, parent):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = parent
    o.matrix_world = mw


def group(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.3
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    e.rotation_euler = rot
    if parent is not None:
        e.parent = parent
    return e


def marker(name, loc, parent=None, **props):
    """An empty the web scene reads (camera anchors, robot spots); props land in glTF extras."""
    e = group(name, loc, parent)
    for k, v in props.items():
        e[k] = v
    return e


# ------------------------------------------------------------------ primitives
def box(name, size, loc, material, parent=None, bevel=0.06, rot=(0, 0, 0), segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    active(o)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, material, parent, bevel=min(bevel, *(s / 2.05 for s in size)) if bevel else 0, bevel_segs=segs)


def cyl(name, r, depth, loc, material, parent=None, verts=32, rot=(0, 0, 0), bevel=0.0, r2=None, flat=False):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.active_object, name, material, parent, bevel=bevel, flat=flat)


def cone(name, r, depth, loc, material, parent=None, verts=24, rot=(0, 0, 0), r2=0.0, flat=False, bevel=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.active_object, name, material, parent, flat=flat, bevel=bevel)


def sphere(name, r, loc, material, parent=None, scale=(1, 1, 1), segs=32, rings=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    active(o)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, material, parent, smooth=80)


def ico(name, r, loc, material, parent=None, sub=1, scale=(1, 1, 1), flat=True, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    active(o)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, material, parent, flat=flat, smooth=0 if flat else 80)


def torus(name, R, r, loc, material, parent=None, rot=(0, 0, 0), major=48, minor=12, arc=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=major, minor_segments=minor, location=loc, rotation=rot)
    o = bpy.context.active_object
    if arc is not None:  # keep only part of the ring (e.g. a handle)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [v for v in bm.verts if math.atan2(v.co.y, v.co.x) < 0 and arc <= math.pi]
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    return finish(o, name, material, parent, smooth=80)


def text(name, body, size, loc, material, parent=None, depth=0.08, rot=FRONT, align="CENTER", bevel=0.012):
    cu = bpy.data.curves.new(name, type="FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    cu.size = size
    cu.extrude = depth
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.align_x = align
    cu.align_y = "CENTER"
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    active(o)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    return finish(o, name, material, parent, smooth=30)


def plane(name, size, loc, material, parent=None, rot=FRONT):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = (size[0], size[1], 1)
    active(o)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, material, parent, smooth=0)


def join(objs, name):
    """Merge meshes into one object (fewer draw calls). Keeps the first object's origin."""
    objs = [o for o in objs if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


# ------------------------------------------------------------------ nature
PAL = {
    "grass": "#79c26a",
    "grass2": "#5fae5c",
    "grassEdge": "#4c9a50",
    "soil": "#8a5a3e",
    "rock": "#6e5a7e",
    "rock2": "#58476a",
    "trunk": "#7b5236",
    "leaf": "#4fae5e",
    "leaf2": "#3e9650",
    "pine": "#2f8a58",
    "stone": "#a99bb8",
    "cloud": "#c9c4e6",
    "white": "#f4f1ea",
    "ink": "#1a1d24",
    "ember": "#ff6a3d",
    "path": "#e6d3a8",
}


def M(key, **kw):
    return mat(key, PAL[key], **kw)


def _outline(n, r, rnd, wob=0.16):
    return [r * (1 + wob * (rnd.random() - 0.5) + 0.12 * math.sin(i * 0.9 + rnd.random())) for i in range(n)]


def island(name, loc, r=5.5, seed=1, parent=None, depth=None):
    """A floating island: a smooth grass cap with a rounded lip, over a faceted rock spike."""
    rnd = random.Random(seed)
    root = group(name, loc, parent)
    n = 28
    radii = _outline(n, r, rnd)
    depth = depth or r * 0.95

    # grass cap: a fan with a slight dome, beveled down into a lip
    bm = bmesh.new()
    centre = bm.verts.new((0, 0, 0.12))
    ring = []
    for i in range(n):
        a = i / n * math.tau
        ring.append(bm.verts.new((math.cos(a) * radii[i], math.sin(a) * radii[i], 0.0)))
    lip = [bm.verts.new((v.co.x * 1.02, v.co.y * 1.02, -0.32)) for v in ring]
    mid = [bm.verts.new((v.co.x * 0.55, v.co.y * 0.55, 0.09)) for v in ring]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((centre, mid[i], mid[j]))
        bm.faces.new((mid[i], ring[i], ring[j], mid[j]))
        bm.faces.new((ring[i], lip[i], lip[j], ring[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_grass")
    bm.to_mesh(me)
    bm.free()
    g = bpy.data.objects.new(name + "_grass", me)
    bpy.context.scene.collection.objects.link(g)
    me.materials.append(M("grass", rough=0.9))
    g.parent = root
    m = g.modifiers.new("sub", "SUBSURF")
    m.levels = 1
    apply_mods(g)
    active(g)
    bpy.ops.object.shade_smooth()

    # soil band + rock spike: rings narrowing to a point, jittered, flat shaded
    bm = bmesh.new()
    rings = []
    levels = [(-0.28, 1.0), (-0.75, 0.93), (-depth * 0.45, 0.72), (-depth * 0.75, 0.42), (-depth, 0.12)]
    for k, (z, s) in enumerate(levels):
        rr = []
        for i in range(n // 2):
            a = i / (n // 2) * math.tau + k * 0.2
            ri = radii[(i * 2) % n] * s * (1 + (rnd.random() - 0.5) * (0.18 if k else 0.02))
            rr.append(bm.verts.new((math.cos(a) * ri, math.sin(a) * ri, z + (rnd.random() - 0.5) * 0.25 * k)))
        rings.append(rr)
    tip = bm.verts.new((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), -depth * 1.18))
    m2 = len(rings[0])
    for k in range(len(rings) - 1):
        for i in range(m2):
            j = (i + 1) % m2
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    for i in range(m2):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % m2], tip))
    bm.faces.new(rings[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_rock")
    bm.to_mesh(me)
    bm.free()
    rk = bpy.data.objects.new(name + "_rock", me)
    bpy.context.scene.collection.objects.link(rk)
    me.materials.append(M("soil", rough=0.95))
    me.materials.append(M("rock", rough=0.95))
    for p in me.polygons:  # top band soil, the rest rock
        p.material_index = 0 if p.center.z > -0.8 else 1
    rk.parent = root
    active(rk)
    bpy.ops.object.shade_flat()
    root["radius"] = r
    return root


def pine(name, loc, parent, h=2.2, seed=0):
    rnd = random.Random(seed)
    g = group(name, loc, parent)
    cyl(name + "_t", 0.12, 0.6, (0, 0, 0.3), M("trunk"), g, verts=8)
    for k in range(3):
        cone(name + f"_c{k}", (0.85 - k * 0.2) * h / 2.2, 0.95 * h / 2.2, (0, 0, 0.75 + k * 0.5 * h / 2.2), M("pine", rough=0.8), g, verts=8, flat=True,
             rot=(0, 0, rnd.random()))
    return g


def tree(name, loc, parent, s=1.0, seed=0):
    rnd = random.Random(seed)
    g = group(name, loc, parent)
    cyl(name + "_t", 0.13 * s, 1.0 * s, (0, 0, 0.5 * s), M("trunk"), g, verts=8, r2=0.09 * s)
    for k, (dx, dy, dz, rr) in enumerate([(0, 0, 1.45, 0.62), (0.32, 0.1, 1.2, 0.42), (-0.28, -0.15, 1.25, 0.45), (0.05, 0.2, 1.8, 0.4)]):
        ico(name + f"_l{k}", rr * s, (dx * s, dy * s, dz * s), M("leaf" if k % 2 == 0 else "leaf2", rough=0.8), g, sub=2, flat=False,
            rot=(rnd.random(), rnd.random(), rnd.random()))
    return g


def bush(name, loc, parent, s=1.0, seed=0):
    g = group(name, loc, parent)
    for k, (dx, dy, rr) in enumerate([(0, 0, 0.42), (0.35, 0.1, 0.3), (-0.3, 0.12, 0.32)]):
        ico(name + f"_b{k}", rr * s, (dx * s, dy * s, rr * 0.7 * s), M("leaf2", rough=0.85), g, sub=2, flat=False)
    return g


def rock(name, loc, parent, s=0.5, seed=0):
    rnd = random.Random(seed)
    return ico(name, s, loc, M("stone", rough=0.9), parent, sub=1, scale=(1.2, 1.0, 0.7), rot=(rnd.random(), rnd.random(), rnd.random()))


def flowers(name, centre, parent, count=6, spread=1.2, seed=0, colors=("#ffd166", "#ff8fab", "#ffffff")):
    rnd = random.Random(seed)
    for k in range(count):
        x = centre[0] + rnd.uniform(-spread, spread)
        y = centre[1] + rnd.uniform(-spread, spread)
        c = colors[k % len(colors)]
        sphere(f"{name}_{k}", 0.07, (x, y, 0.12), mat("flower" + c, c, rough=0.5), parent, segs=8, rings=6)


def cloud(name, loc, s=1.0, seed=0):
    rnd = random.Random(seed)
    g = group(name, loc)
    parts = []
    for k in range(5):
        parts.append(sphere(f"{name}_{k}", rnd.uniform(0.6, 1.0) * s, (rnd.uniform(-1.4, 1.4) * s, rnd.uniform(-0.4, 0.4) * s, rnd.uniform(-0.1, 0.4) * s),
                            M("cloud", rough=1.0), None, segs=16, rings=10))
    c = join(parts, name + "_m")
    set_parent(c, g)
    return g


# ------------------------------------------------------------------ animation
def _fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []


def _cyclic(o, linear=False):
    for fc in _fcurves(o):
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new("CYCLES")
        if linear:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def spin(o, axis="Z", turns=1, period=LOOP):
    """Continuous rotation: `turns` full turns every `period` frames."""
    i = "XYZ".index(axis)
    base = o.rotation_euler[i]
    o.rotation_euler[i] = base
    o.keyframe_insert("rotation_euler", index=i, frame=1)
    o.rotation_euler[i] = base + math.tau * turns
    o.keyframe_insert("rotation_euler", index=i, frame=1 + period)
    o.rotation_euler[i] = base
    _cyclic(o, linear=True)


def wave(o, prop, index, amp, period=LOOP // 2, phase=0.0, steps=8):
    """Sinusoidal offset on one channel (location / rotation_euler / scale)."""
    vec = getattr(o, prop)
    base = vec[index]
    for k in range(steps + 1):
        f = 1 + k * period / steps
        vec[index] = base + amp * math.sin(k / steps * math.tau + phase)
        o.keyframe_insert(prop, index=index, frame=f)
    vec[index] = base
    _cyclic(o)


def bob(o, amp=0.15, period=LOOP // 2, phase=0.0):
    wave(o, "location", 2, amp, period, phase)


def path(o, points, period=LOOP, prop="location", hold_scale=None):
    """Keyframe a closed loop through `points` (list of xyz tuples), evenly spaced in time."""
    n = len(points)
    for k, p in enumerate(points + [points[0]]):
        setattr(o, prop, p)
        o.keyframe_insert(prop, frame=1 + k * period / n)
    _cyclic(o)
    for fc in _fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def keys(o, prop, frames_values, cyclic=True, interp="BEZIER"):
    """Explicit keyframes: [(frame, value_tuple_or_scalar), ...]."""
    for f, v in frames_values:
        setattr(o, prop, v)
        o.keyframe_insert(prop, frame=f)
    if cyclic:
        _cyclic(o)
    for fc in _fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


# ------------------------------------------------------------------ export / preview
def export(path, draco=True):
    kw = dict(
        filepath=path,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
        export_animations=True,
        export_animation_mode="SCENE",
        export_frame_range=True,
        export_force_sampling=True,
        export_optimize_animation_size=True,
        export_image_format="NONE",
        export_texcoords=True,
    )
    if draco:
        kw.update(export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7)
    bpy.ops.export_scene.gltf(**kw)


def render(path, cam_loc, target, lens=40, size=(1100, 700), samples=24, frame=1):
    sc = bpy.context.scene
    sc.frame_set(frame)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    if not sc.world:
        w = bpy.data.worlds.new("w")
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (*hexc("#151a3a"), 1)
        bg.inputs["Strength"].default_value = 0.9
        sc.world = w
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy = 3.2
        sun.angle = math.radians(8)
        so = bpy.data.objects.new("sun", sun)
        sc.collection.objects.link(so)
        so.rotation_euler = (math.radians(52), math.radians(8), math.radians(35))
        fill = bpy.data.lights.new("fill", "SUN")
        fill.energy = 0.8
        fill.color = hexc("#ffb08a")
        fo = bpy.data.objects.new("fill", fill)
        sc.collection.objects.link(fo)
        fo.rotation_euler = (math.radians(70), 0, math.radians(-140))
    cam = bpy.data.objects.get("_cam")
    if not cam:
        cam = bpy.data.objects.new("_cam", bpy.data.cameras.new("_cam"))
        sc.collection.objects.link(cam)
    cam.data.lens = lens
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
