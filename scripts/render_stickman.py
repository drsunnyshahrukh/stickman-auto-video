import json
import math
import os
import bpy

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_ink_material(name, color=(0.02, 0.02, 0.025, 1.0), roughness=0.95):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
    return mat

def add_limb(name, start, end, radius, mat):
    vec = (end[0] - start[0], end[1] - start[1], end[2] - start[2])
    length = math.sqrt(vec[0]**2 + vec[1]**2 + vec[2]**2)
    mid = (
        (start[0] + end[0]) / 2,
        (start[1] + end[1]) / 2,
        (start[2] + end[2]) / 2,
    )
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=14,
        radius=radius,
        depth=max(length, 0.01),
        location=mid,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)

    up = (0.0, 0.0, 1.0)
    dot = vec[0]*up[0] + vec[1]*up[1] + vec[2]*up[2]
    norm = math.sqrt(sum(c*c for c in vec)) or 1.0
    angle = math.acos(max(-1.0, min(1.0, dot / norm)))
    axis = (
        up[1]*vec[2] - up[2]*vec[1],
        up[2]*vec[0] - up[0]*vec[2],
        up[0]*vec[1] - up[1]*vec[0],
    )
    axis_len = math.sqrt(sum(c*c for c in axis))
    if axis_len > 1e-6:
        obj.rotation_mode = "AXIS_ANGLE"
        obj.rotation_axis_angle = (
            angle,
            axis[0]/axis_len,
            axis[1]/axis_len,
            axis[2]/axis_len,
        )
    return obj

def build_figure(prefix, x_offset, scale, lean_deg, arm_reach, mat):
    s = scale
    lean_rad = math.radians(lean_deg)
    hip_z = 0.95 * s
    shoulder_z = 2.0 * s
    head_z = 2.52 * s
    top_x = x_offset + math.sin(lean_rad) * 1.05 * s

    add_limb(f"{prefix}_Torso", (x_offset, 0, hip_z), (top_x, 0, shoulder_z), 0.14 * s, mat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.34 * s, location=(top_x * 1.05, 0, head_z))
    head = bpy.context.active_object
    head.name = f"{prefix}_Head"
    head.data.materials.append(mat)

    add_limb(f"{prefix}_LegL", (x_offset, 0, hip_z), (x_offset - 0.35 * s, 0, 0.02), 0.11 * s, mat)
    add_limb(f"{prefix}_LegR", (x_offset, 0, hip_z), (x_offset + 0.35 * s, 0, 0.02), 0.11 * s, mat)

    direction = 1.0 if arm_reach >= 0 else -1.0
    reach = abs(arm_reach) * s
    add_limb(
        f"{prefix}_ArmFront",
        (top_x, 0, shoulder_z - 0.1 * s),
        (top_x + direction * reach, 0, shoulder_z - 0.35 * s),
        0.08 * s,
        mat,
    )
    add_limb(
        f"{prefix}_ArmBack",
        (top_x, 0, shoulder_z - 0.1 * s),
        (top_x - direction * 0.45 * s, 0, shoulder_z - 0.7 * s),
        0.075 * s,
        mat,
    )

def setup_fog_world_and_camera(cam_y, breath):
    scene = bpy.context.scene

    world = bpy.data.worlds.new("FogWorld")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.86, 0.87, 0.89, 1.0)
    bg.inputs["Strength"].default_value = 1.35

    vol = nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.92, 0.93, 0.95, 1.0)
    vol.inputs["Density"].default_value = 0.035

    links.new(bg.outputs["Background"], out.inputs["Surface"])
    links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Backlight + subtle rim so silhouettes pop against pale fog
    bpy.ops.object.light_add(type="AREA", location=(0, 6.5, 5.5))
    back_light = bpy.context.active_object
    back_light.data.energy = 1600.0
    back_light.data.size = 9.0
    back_light.rotation_euler = (math.radians(-68), 0, 0)

    bpy.ops.object.light_add(type="SUN", location=(2, -5, 8))
    sun = bpy.context.active_object
    sun.data.energy = 1.2
    sun.rotation_euler = (math.radians(65), 0, math.radians(15))

    bpy.ops.object.camera_add(location=(0, cam_y, 2.35 + breath * 0.08))
    cam = bpy.context.active_object
    cam.rotation_euler = (math.radians(85), 0, 0)
    scene.camera = cam

def configure_scene(frames_dir):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.fps = 12
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    os.makedirs(frames_dir, exist_ok=True)
    return scene

def main():
    repo_root = os.getcwd()
    plan_path = os.path.join(repo_root, "build", "plan.json")
    frames_dir = os.path.join(repo_root, "build", "frames")

    plan = {}
    if os.path.exists(plan_path):
        with open(plan_path, "r", encoding="utf-8") as f:
            plan = json.load(f)

    fps = 12
    scenes = plan.get("scenes") or [
        {"name": "loom", "duration_sec": 3, "shadow_scale": 2.4},
        {"name": "confront", "duration_sec": 3, "shadow_scale": 2.9},
    ]

    total_frames = sum(min(max(int(sc.get("duration_sec", 3)), 1), 4) * fps for sc in scenes)
    frame_idx = 0
    counter = 1

    for sc in scenes:
        duration = min(max(int(sc.get("duration_sec", 3)), 1), 4)
        frames = duration * fps
        base_shadow = float(sc.get("shadow_scale", 2.5))

        for f_i in range(frames):
            progress = frame_idx / max(total_frames - 1, 1)
            breath = math.sin(f_i * 0.35)

            clear_scene()
            cam_y = -9.6 + progress * 1.6
            setup_fog_world_and_camera(cam_y=cam_y, breath=breath)
            scene = configure_scene(frames_dir)

            mat_fg = make_ink_material("InkForeground", (0.02, 0.02, 0.025, 1.0))
            mat_shadow = make_ink_material("InkShadow", (0.05, 0.05, 0.06, 1.0))
            mat_ground = make_ink_material("MistFloor", (0.82, 0.84, 0.86, 1.0), roughness=1.0)

            bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
            floor = bpy.context.active_object
            floor.data.materials.append(mat_ground)

            # Giant looming shadow/memory behind the smaller figure
            shadow_scale = base_shadow + breath * 0.14
            build_figure(
                "Shadow",
                x_offset=-2.1,
                scale=shadow_scale,
                lean_deg=26 + breath * 4,
                arm_reach=1.1,
                mat=mat_shadow,
            )

            # Smaller figure on the left
            build_figure(
                "Child",
                x_offset=-1.05,
                scale=0.82,
                lean_deg=8,
                arm_reach=0.95,
                mat=mat_fg,
            )

            # Larger figure on the right
            build_figure(
                "Adult",
                x_offset=1.35,
                scale=1.18,
                lean_deg=-12,
                arm_reach=-0.95,
                mat=mat_fg,
            )

            scene.render.filepath = os.path.join(frames_dir, f"frame_{counter:04d}.png")
            bpy.ops.render.render(write_still=True)
            counter += 1
            frame_idx += 1

    print(f"Rendered {counter - 1} frames.")

if __name__ == "__main__":
    main()
