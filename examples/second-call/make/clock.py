"""The second call. Original toy clock, built and animated entirely in Blender."""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument("out", type=Path)
p.add_argument("--size", type=int, default=960)
p.add_argument("--samples", type=int, default=12)
p.add_argument("--metal", action="store_true")
p.add_argument("--still", type=int, nargs="+")
p.add_argument("--save", action="store_true")
args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = args.samples
s.cycles.max_bounces = 5
s.cycles.use_denoising = True
s.render.threads_mode = "FIXED"
s.render.threads = 4
if args.metal:
    cp = bpy.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = "METAL"
    cp.refresh_devices()
    for device in cp.devices:
        device.use = device.type == "METAL"
    s.cycles.device = "GPU"
s.render.resolution_percentage = 100
s.render.resolution_x, s.render.resolution_y = args.size, args.size * 5 // 4
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.fps, s.frame_start, s.frame_end = 24, 1, 120
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.render.film_transparent = False
s.world = bpy.data.worlds.new("Morning")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.83, 0.85, 1, 1)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.48
pi = math.pi


def color(value):
    rgb = bytes.fromhex(value)
    return tuple(((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb) + (1,)


def paint(name, value, rough=0.38, metal=0, finish=True):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color(value)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color(value)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    if finish:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 120
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.009
        mat.node_tree.links.new(noise.outputs[0], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat


cream = paint("Vanilla", "fff1cc")
blue = paint("Enamel", "2542cb", 0.31)
ink = paint("Ink", "101945", 0.45)
dark = paint("Interior", "141229", 0.9, 0, False)
red = paint("Tomato", "f23514", 0.28)
orange = paint("Paprika", "cc2008")
brass = paint("Satin gold", "ffbb55", 0.24, 0.73)
honey = paint("Honey", "ffac13", 0.29)
black = paint("Bead", "120e17", 0.15, 0, False)
wall = paint("Apricot wall", "ffcf94", 0.78)


def finish(obj, name, material, bevel=0, parent=None):
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    if bevel:
        mod = obj.modifiers.new("Roundover", "BEVEL")
        mod.width, mod.segments = bevel, 5
        mod.harden_normals = True
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj


def empty(name, xyz, parent=None):
    obj = bpy.data.objects.new(name, None)
    s.collection.objects.link(obj)
    obj.location = xyz
    obj.parent = parent
    return obj


def box(name, xyz, dims, material, bevel=0.02, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    obj = bpy.context.object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material, bevel, parent)


def egg(name, xyz, radii, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, location=xyz)
    obj = bpy.context.object
    obj.scale = radii
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return finish(obj, name, material, 0, parent)


def disc(name, xyz, radius, depth, material, bevel=0.02, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=radius, depth=depth, location=xyz, rotation=(pi / 2, 0, 0)
    )
    return finish(bpy.context.object, name, material, bevel, parent)


def slab(name, xyz, path, depth, material, bevel=0.02, parent=None):
    # Extrude a counterclockwise outline in the x-z plane.
    n = len(path)
    v = [(x, y, z) for y in (-depth / 2, depth / 2) for x, z in path]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    s.collection.objects.link(obj)
    obj.location = xyz
    return finish(obj, name, material, bevel, parent)


def arch(r, h):
    return [(-r, 0), (r, 0)] + [
        (r * math.cos(pi * i / 48), h + r * math.sin(pi * i / 48)) for i in range(49)
    ]


def key(obj, field, axis, values):
    for frame, value in values:
        getattr(obj, field)[axis] = value
        obj.keyframe_insert(data_path=field, index=axis, frame=frame)


box("Plaster", (0, 1.69, 0), (40, 0.2, 40), wall, 0)
house = [(-1.22, -1.32), (1.22, -1.32), (1.22, 1.25), (0, 2.21), (-1.22, 1.25)]
slab("Case", (0, 1.441, 0), house, 0.20, blue, 0.045)
for sign in (-1, 1):
    box("Return", (sign * 1.13, 0.49, -0.01), (0.18, 1.89, 2.55), blue, 0.045)
    roof = box("Roof", (sign * 0.727, 0.46, 1.72), (2.01, 2.23, 0.20), blue, 0.065)
    roof.rotation_euler.y = sign * 0.674
front = slab("Face", (0, -0.455, 0), house, 0.17, blue, 0)
hole = slab("Opening", (0, -0.46, 0.38), arch(0.542, 0.563), 0.6, None, 0)
mod = front.modifiers.new("Cutout", "BOOLEAN")
mod.operation, mod.object = "DIFFERENCE", hole
bpy.context.view_layer.objects.active = front
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(hole, do_unlink=True)
finish(front, "Face", None, 0.032)
slab("Dark lining", (0, 1.304, 0.34), arch(1.0, 0.55), 0.05, dark)
box("Sill", (0, -0.535, 0.35), (1.36, 0.42, 0.094), brass, 0.035)
box("Foot", (0, 0.43, -1.35), (2.76, 2.21, 0.195), blue, 0.06)
box("Gold reveal", (0, 0.43, -1.465), (2.46, 1.99, 0.055), brass, 0.022)
for sign in (-1, 1):
    hinge = empty("Hinge", (sign * 0.553, -0.557, 0.40))
    poly = [(-0.538, 0), (-0.005, 0), (-0.005, 0.556)] + [
        (-0.538 + 0.533 * math.cos(i * pi / 48), 0.556 + 0.533 * math.sin(i * pi / 48))
        for i in range(1, 25)
    ]
    if sign < 0:
        poly = [(-x, z) for x, z in reversed(poly)]
    slab("Shutter", (0, 0, 0), poly, 0.077, cream, 0.018, hinge)
    for i in range(3):
        box(
            "Vent",
            (-sign * 0.26, -0.045, 0.24 + 0.101 * i),
            (0.304, 0.019, 0.034),
            honey,
            0.008,
            hinge,
        )
    disc("Handle", (-sign * 0.445, -0.079, 0.58), 0.042, 0.092, brass, 0.013, hinge)
    key(
        hinge,
        "rotation_euler",
        2,
        [
            (f, sign * a)
            for f, a in [
                (1, 0),
                (5, 0),
                (16, 2.43),
                (19, 2.30),
                (37, 2.30),
                (46, 0),
                (75, 0),
                (84, 2.39),
                (87, 2.30),
                (102, 2.30),
                (112, 0),
                (120, 0),
            ]
        ],
    )

disc("Clock surround", (0, -0.554, -0.498), 0.774, 0.106, brass, 0.042)
disc("Clock face", (0, -0.61, -0.498), 0.699, 0.076, cream, 0.033)
for i in range(12):
    a = i * pi / 6
    obj = box(
        "Hour",
        (math.sin(a) * 0.584, -0.66, math.cos(a) * 0.584 - 0.498),
        (0.043, 0.028, 0.114 if i % 3 == 0 else 0.072),
        ink,
        0.012,
    )
    obj.rotation_euler.y = a
for i, (a, length) in enumerate([(-1.04, 0.38), (1.02, 0.51)]):
    origin = empty("Pin", (0, -0.70 - 0.04 * i, -0.498))
    origin.rotation_euler.y = a
    box("Hand", (0, 0, length / 2 - 0.029), (0.083 - 0.023 * i, 0.031, length), ink, 0.015, origin)
disc("Pivot", (0, -0.79, -0.498), 0.077, 0.066, red, 0.025)
swing = empty("Pendulum", (0, -0.12, -1.43))
box("Stem", (0, 0, -0.469), (0.055, 0.048, 1.02), brass, 0.02, swing)
disc("Bob", (0, 0, -1.009), 0.343, 0.135, brass, 0.06, swing)
disc("Inlay", (0, -0.064, -1.009), 0.264, 0.061, red, 0.023, swing)
key(
    swing, "rotation_euler", 1, [(i, 0.48 * math.cos(2 * pi * (i - 1) / 24)) for i in range(1, 121)]
)

# Two calls with a full extra pendulum cycle in between.
carriage = empty("Carriage", (0, 0.56, 0.451))
box("Slide", (0, 0.363, 0), (0.33, 1.119, 0.076), brass, 0.031, carriage)
bird = empty("Bird", (0, 0, 0.054), carriage)
egg("Breast", (0, 0, 0.301), (0.31, 0.465, 0.30), red, bird)
tail = egg("Tail", (0, 0.402, 0.42), (0.122, 0.296, 0.073), orange, bird)
tail.rotation_euler.x = 0.61
for side in (-1, 1):
    wing = egg("Wing", (side * 0.251, 0.047, 0.337), (0.087, 0.277, 0.16), orange, bird)
    wing.rotation_euler.x = 0.31
    for j in range(3):
        egg(
            "Spot",
            (side * 0.335, 0.012 + j * 0.052, 0.308 + j * 0.021),
            (0.009, 0.012, 0.012),
            honey,
            bird,
        )
head = empty("Head", (0, -0.234, 0.587), bird)
egg("Head", (0, 0, 0), (0.281, 0.283, 0.266), red, head)
for side in (-1, 1):
    egg("Eye", (side * 0.222, -0.151, 0.051), (0.041, 0.042, 0.046), black, head)
    egg("Glint", (side * 0.24, -0.18, 0.069), (0.012, 0.011, 0.012), cream, head)
for j in range(2):
    crest = egg("Feathers", (0, 0.05 + j * 0.075, 0.25), (0.053, 0.118, 0.052), red, head)
    crest.rotation_euler.x = -0.75 + j * 0.24
for j in range(2):
    beak = empty("Beak", (0, -0.237, -0.014 - 0.052 * j), head)
    egg("Bill", (0, -0.09, 0), (0.108, 0.154, 0.041), honey, beak)
    key(
        beak,
        "rotation_euler",
        0,
        [
            (f, (1 if j else -1) * a)
            for f, a in [(18, 0), (21, 0.30), (26, 0), (86, 0), (88, 0.31), (93, 0)]
        ],
    )
key(
    carriage,
    "location",
    1,
    [
        (1, 0.49),
        (11, 0.49),
        (21, -1.34),
        (24, -1.235),
        (32, -1.235),
        (43, 0.49),
        (80, 0.49),
        (89, -1.31),
        (92, -1.235),
        (98, -1.235),
        (108, 0.49),
        (120, 0.49),
    ],
)
key(
    head,
    "rotation_euler",
    0,
    [(1, 0), (17, 0), (21, -0.16), (27, 0.075), (33, 0), (83, 0), (88, -0.22), (92, 0.08), (98, 0)],
)
key(
    head,
    "rotation_euler",
    2,
    [(1, 0), (17, 0), (26, 0.28), (33, 0), (84, 0), (89, 0.54), (99, 0.18), (106, 0)],
)


def look(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, xyz, power, size, rgb):
    bpy.ops.object.light_add(type="AREA", location=xyz)
    obj = bpy.context.object
    obj.name = name
    obj.data.energy = power
    obj.data.shape = "DISK"
    obj.data.size = size
    obj.data.color = rgb
    look(obj, (0, 0, 0))


light("Window", (-4.5, -5, 6), 940, 3, (1, 0.89, 0.75))
light("Bounce", (4, -4, 1.4), 285, 4, (0.83, 0.91, 1))
light("Top", (2, 0.32, 5.2), 315, 2.3, (1, 0.9, 0.77))
bpy.ops.object.camera_add(location=(6.9, -12.8, 2.64))
cam = bpy.context.object
look(cam, (0, 0, -0.13))
cam.data.type = "ORTHO"
cam.data.ortho_scale = 5.94
s.camera = cam
s.render.filepath = str(out / "clock-")
if args.save:
    if (out / "clock.blend").exists():
        raise ValueError("Use a new folder for the scene")
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "clock.blend"))
s.render.use_overwrite = False
if args.still:
    for number in args.still:
        s.frame_set(number)
        s.render.filepath = str(out / f"test-{number:03}.png")
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
