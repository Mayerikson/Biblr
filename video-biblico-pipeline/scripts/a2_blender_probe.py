"""Run explicitly with Blender background mode; no external assets or network."""
import argparse
import sys
from pathlib import Path
import bpy
from mathutils import Vector

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, choices=(8, 16, 32, 64), default=16)
    parser.add_argument("--denoise", action="store_true")
    parser.add_argument("--directed", action="store_true")
    parser.add_argument("--frame", type=int, choices=(1, 96, 192), default=1)
    parser.add_argument("--motion-preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.motion_preview and not (args.directed and args.denoise and args.samples == 8):
        parser.error("motion preview requires directed scene, OIDN and 8 samples")
    args.output.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    # Ubuntu Blender 4.0.2 lacks OpenImageDenoiser (run 51137408921).
    scene.cycles.use_denoising = args.denoise
    if args.denoise:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_use_gpu = False
    print(f"A2 probe: CPU Cycles, {args.samples} samples, denoising={args.denoise}", flush=True)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 192
    def box(name, location, scale, color):
        bpy.ops.mesh.primitive_cube_add(size=2, location=location)
        obj = bpy.context.object
        obj.name = name
        obj.scale = scale
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        if args.directed:
            mat.use_nodes = True
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*color, 1)
            shader.inputs["Roughness"].default_value = .65
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            bevel = obj.modifiers.new("Soft edges", "BEVEL")
            bevel.width = .025
            bevel.segments = 3
            obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
        obj.data.materials.append(mat)
        return obj
    box("floor", (0,0,-.1), (5,5,.1), (.22,.25,.30))
    box("back wall", (0,4,2), (5,.1,2), (.35,.40,.48))
    box("left lower wall", (-4,0,.5), (.1,4,.5), (.35,.40,.48))
    box("left upper wall", (-4,0,3.5), (.1,4,.5), (.35,.40,.48))
    for y in (-3,3):
        box("window side", (-4,y,2), (.1,1,1), (.35,.40,.48))
    box("stationary cube", (0,1,.65), (.65,.65,.65), (.55,.36,.18))
    box("stationary plinth", (1.8,2,.35), (.55,.55,.35), (.25,.42,.55))
    if args.directed:
        scene.world = bpy.data.worlds.new("Cool exterior")
        scene.world.use_nodes = True
        background = scene.world.node_tree.nodes.get("Background")
        background.inputs["Color"].default_value = (.32, .46, .65, 1)
        background.inputs["Strength"].default_value = .35
        box("window sill", (-3.85, 0, 1.02), (.25, 2, .08), (.28,.20,.13))
        box("window mullion", (-3.95, 0, 2), (.12,.045,1), (.28,.20,.13))
        box("window header", (-3.85, 0, 2.98), (.25,2,.08), (.28,.20,.13))
    def aim(obj, target):
        obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.light_add(type="AREA", location=(-5,0,3))
    light = bpy.context.object
    light.data.energy = 1500
    light.data.color = (1,.72,.42)
    light.data.shape = "RECTANGLE"
    light.data.size = 2
    light.data.size_y = 2
    aim(light,(0,1,0))
    bpy.ops.object.light_add(type="AREA", location=(2,-2,3))
    light = bpy.context.object
    light.data.energy = 100
    light.data.color = (.45,.65,1)
    light.data.size = 3
    aim(light,(0,1,0))
    bpy.ops.object.camera_add(location=(3,-5,2.4))
    camera = bpy.context.object
    camera.data.lens = 32
    scene.camera = camera
    for frame, x in [(1,3),(192,1.5)]:
        camera.location.x = x
        aim(camera,(0,1,1.2))
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
    if args.motion_preview:
        scene.render.resolution_percentage = 25
        scene.render.image_settings.file_format = "PNG"
        # Two seconds of contiguous camera motion, not a full eight-second shot.
        for frame in range(73, 121):
            scene.frame_set(frame)
            scene.render.filepath = str(args.output.resolve() / f"frame-{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
        return
    scene.frame_set(args.frame)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(args.output.resolve() / "preview.png")
    bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    main()
