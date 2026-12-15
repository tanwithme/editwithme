#!/usr/bin/env python3
"""Make an editable Blender insert from a simple embedded GLB or a new rosette."""

import argparse
import json
import math
import shutil
import struct
import subprocess
import sys
from pathlib import Path


def arguments(values):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="new folder inside the edit project")
    p.add_argument(
        "--model", type=Path, help="trusted, embedded static .glb with no external references"
    )
    p.add_argument("--size", type=int, default=512)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--turn", type=float, default=360, help="degrees per loop")
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--blender", type=Path)
    a = p.parse_args(values)
    if not (
        64 <= a.size <= 4096
        and 1 <= a.frames <= 1200
        and 1 <= a.fps <= 120
        and 1 <= a.samples <= 256
        and -720 <= a.turn <= 720
    ):
        p.error("Check size, frames, fps, samples or rotation.")
    return a


def glb(path):
    with path.open("rb") as f:
        header = f.read(20)
        if len(header) != 20:
            raise ValueError("Incomplete GLB.")
        magic, version, total, n, kind = struct.unpack("<4sIII4s", header)
        if (
            path.suffix.lower() != ".glb"
            or magic != b"glTF"
            or version != 2
            or kind != b"JSON"
            or total != path.stat().st_size
            or n > 8_000_000
        ):
            raise ValueError("Use a self-contained glTF 2.0 binary.")
        data = json.loads(f.read(n).decode())
    if (
        not isinstance(data, dict)
        or not data.get("meshes")
        or any(data.get(k) for k in ("animations", "skins", "cameras", "extensionsRequired"))
    ):
        raise ValueError("Use an unrigged mesh without cameras or required extensions.")

    def check(value):
        if isinstance(value, dict):
            for k, v in value.items():
                if k in ("uri", "extensions", "targets"):
                    raise ValueError("External, extended or morph assets need a reviewed scene.")
                check(v)
        elif isinstance(value, list):
            for v in value:
                check(v)

    check(data)


def scene(args):
    from math import cos, pi, sin

    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.frame_start = 1
    scene.frame_end = args.frames
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(args.out / "plate-")
    scene.render.use_overwrite = False
    world = bpy.data.worlds.new("Soft reflection")
    scene.world = world
    world.color = (0.4, 0.43, 0.53)

    if args.model:
        glb(args.model)
        bpy.ops.import_scene.gltf(filepath=str(args.model))
    else:
        # An original eight-lobed brass dial with a turned edge.
        p = []
        steps = 192
        for i in range(steps):
            t = i * pi * 2 / steps
            r = 0.91 + 0.12 * cos(8 * t)
            p.append((r * cos(t), r * sin(t)))
        vertices = [(x, y, z) for z in (-0.12, 0.12) for x, y in p]
        faces = [tuple(reversed(range(steps))), tuple(range(steps, steps * 2))]
        for i in range(steps):
            j = (i + 1) % steps
            faces.append((i, j, j + steps, i + steps))
        mesh = bpy.data.meshes.new("Scallops")
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new("Brass rosette", mesh)
        scene.collection.objects.link(obj)
        bevel = obj.modifiers.new("Edge radius", "BEVEL")
        bevel.width = 0.052
        bevel.segments = 5
        bevel.harden_normals = True
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.53,
            minor_radius=0.028,
            location=(0, 0, 0.12),
            major_segments=96,
            minor_segments=12,
        )
        ring = bpy.context.object
        ring.name = "Bead"
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(0, 0, 0.105))
        center = bpy.context.object
        center.name = "Enamel"
        center.scale = (0.47, 0.47, 0.18)
        for thing, value, metal in [
            (obj, (1, 0.43, 0.045, 1), 0.78),
            (ring, (1, 0.68, 0.15, 1), 0.75),
            (center, (0.008, 0.035, 0.45, 1), 0.13),
        ]:
            mat = bpy.data.materials.new(thing.name)
            mat.use_nodes = True
            node = mat.node_tree.nodes.get("Principled BSDF")
            node.inputs["Base Color"].default_value = value
            node.inputs["Metallic"].default_value = metal
            node.inputs["Roughness"].default_value = 0.26
            thing.data.materials.append(mat)
        for thing in [ring, center]:
            for face in thing.data.polygons:
                face.use_smooth = True
        for obj in list(scene.objects):
            obj.rotation_euler.x = pi / 2
            obj.location.y = -obj.location.z
            obj.location.z = 0
    bpy.context.view_layer.update()
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    if not meshes:
        raise ValueError("No renderable mesh.")
    points = [obj.matrix_world @ Vector(p) for obj in meshes for p in obj.bound_box]
    mid = Vector([(min(p[i] for p in points) + max(p[i] for p in points)) * 0.5 for i in range(3)])
    radius = max((p - mid).length for p in points)
    if not math.isfinite(radius) or radius < 1e-7:
        raise ValueError("Invalid model bounds.")
    roots = [obj for obj in scene.objects if not obj.parent]
    pivot = bpy.data.objects.new("Turntable", None)
    scene.collection.objects.link(pivot)
    for obj in roots:
        matrix = obj.matrix_world.copy()
        obj.parent = pivot
        matrix.translation -= mid
        obj.matrix_world = matrix
    pivot.scale = (1 / radius,) * 3
    for frame in range(1, args.frames + 1):
        pivot.rotation_euler.z = math.radians(args.turn) * (frame - 1) / args.frames
        pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)
    scene.frame_set(1)

    def aim(obj):
        obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add(location=(0.82, -5.5, 1.1))
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.13
    aim(camera)
    scene.camera = camera
    for name, pos, power, size in (
        ("Key", (-2, -3, 3), 390, 3),
        ("Edge", (1, 2, 3), 530, 2),
        ("Fill", (3, -1, 0.4), 140, 2),
    ):
        bpy.ops.object.light_add(type="AREA", location=pos)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.size = size
        aim(light)
    if args.model:
        bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "insert.blend"))
    bpy.ops.render.render(animation=True)


def run(args):
    args.out = args.out.resolve()
    if args.model:
        args.model = args.model.resolve()
        glb(args.model)
    default = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    executable = Path(args.blender or default)
    if not executable.is_file() or not shutil.which("ffmpeg"):
        raise ValueError("Install Blender and FFmpeg or specify --blender.")
    args.out.mkdir(exist_ok=False, parents=True, mode=0o700)
    job = [
        str(executable),
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        str(args.out),
        "--size",
        str(args.size),
        "--frames",
        str(args.frames),
        "--fps",
        str(args.fps),
        "--turn",
        str(args.turn),
        "--samples",
        str(args.samples),
    ]
    if args.model:
        job.extend(["--model", str(args.model)])
    subprocess.run(job, check=True)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-n",
            "-framerate",
            str(args.fps),
            "-start_number",
            "1",
            "-i",
            "plate-%04d.png",
            "-frames:v",
            str(args.frames),
            "-an",
            "-c:v",
            "qtrle",
            "-pix_fmt",
            "argb",
            "insert.mov",
        ],
        check=True,
        cwd=args.out,
    )
    print(f"Check the transparent edges, silhouette and timing in {args.out / 'insert.mov'}.")


if __name__ == "__main__":
    if "bpy" in sys.modules and "--" in sys.argv:
        scene(arguments(sys.argv[sys.argv.index("--") + 1 :]))
    else:
        try:
            run(arguments(sys.argv[1:]))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            sys.exit(f"insert: {exc}")
