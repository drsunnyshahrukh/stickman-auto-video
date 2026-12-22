import json
import math
import os
import bpy

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def add_capsule(name, start, end, radius):
    vec = (end[0] - start[0], end[1] - start[1], end[2] - start[2])
    length = math.sqrt(vec[0]**2 + vec[1]**2 + vec[2]**2)
    mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, (start[2] + end[2]) / 2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=max(length, 0.01), location=mid)
    obj = bpy.context.active_object
    obj.name = name

    up = (0.0, 0.0, 1.0)
    dot = vec[0]*up[0] + vec[1]*up[1] + vec[2]*up[2]
    norm = math.sqrt(sum(c*c for c in vec)) or 1.0
    angle = math.acos(max(-1.0, min(1.0, dot / norm)))
    axis = (up[1]*vec[2] - up[2]*vec[1], up[2]*vec[0] - up[0]*vec[2], up[0]*vec[1] - up[1]*vec[0])
    axis_len = math.sqrt(sum(c*c for c in axis))
    if axis_len > 1e-6:
        obj.rotation_mode = "AXIS_ANGLE"
        obj.rotation_axis_angle = (angle, axis[0]/axis_len, axis[1]/axis_len, axis[2]/axis_len)
    return obj

def build_stickman(arm_angle_deg=45.0):
    rad = math.radians(arm_angle_deg)
    add_capsule("Torso", (0, 0, 1.0), (0, 0, 2.2), 0.12)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(0, 0, 2.65))
    bpy.context.active_object.name = "Head"
    add_capsule("Leg_L", (0, 0, 1.0), (-0.35, 0, 0.0), 0.1)
    add_capsule("Leg_R", (0, 0, 1.0), (0.35, 0, 0.0), 0.1)
    add_capsule("Arm_L", (0, 0, 2.1), (-0.9, 0, 1.4), 0.08)
    add_capsule("Arm_R", (0, 0, 2.1), (0.9 * math.cos(rad), 0, 2.1 + 0.9 * math.sin(rad)), 0.08)

def setup_camera_and_light():
    bpy.ops.object.light_add(type="SUN", location=(4, -4, 8))
    bpy.context.active_object.data.energy = 3.0
    bpy.ops.object.camera_add(location=(0, -7.5, 2.2))
    cam = bpy.context.active_object
    cam.rotation_euler = (math.radians(82), 0, 0)
    bpy.context.scene.camera = cam

def configure_scene(frames_dir):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.render.fps = 12
    scene.render.image_settings.file_format = "PNG"
    os.makedirs(frames_dir, exist_ok=True)
    return scene

def main():
    repo_root = os.getcwd()
    plan_path = os.path.join(repo_root, "build", "plan.json")
    frames_dir = os.path.join(repo_root, "build", "frames")

    with open(plan_path, "r", encoding="utf-8") as f:
        plan = json.load(f)

    fps = 12
    frame_counter = 1
    scenes = plan.get("scenes", []) or [{"name": "wave", "duration_sec": 1, "arm_angle_deg": 65}]

    for sc in scenes:
        duration = min(max(int(sc.get("duration_sec", 1)), 1), 2)
        frames = duration * fps
        base_angle = float(sc.get("arm_angle_deg", 45.0))

        for f_i in range(frames):
            clear_scene()
            setup_camera_and_light()
            scene = configure_scene(frames_dir)

            wave_offset = math.sin(f_i * 0.5) * 25.0 if sc.get("name") == "wave" else 0.0
            jump_z = abs(math.sin(f_i * 0.4)) * 0.8 if sc.get("name") == "jump" else 0.0
            build_stickman(arm_angle_deg=base_angle + wave_offset)

            for obj in bpy.data.objects:
                if obj.type == "MESH":
                    obj.location.z += jump_z

            scene.render.filepath = os.path.join(frames_dir, f"frame_{frame_counter:04d}.png")
            bpy.ops.render.render(write_still=True)
            frame_counter += 1

    print(f"Rendered {frame_counter - 1} frames to {frames_dir}")

if __name__ == "__main__":
    main()
