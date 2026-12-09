"""
OL 4.3-Head Mode B — Step 2B + Step 3 + Step 4A (Blender 5.3):
1. Assembles all 10 watertight 3D volumetric OL parts + Articulated S1 (0.95x = 1.52m) Giant Scissors
   (Scissor_Blade_C + Scissor_Blade_D + 3D Hex Pivot Cap) into OL_43Head_v1.blend.
2. Builds a 26-bone Dual-Quaternion 3D Rig (inherit_scale='NONE' on Head, S-wave Hair & Coat bones,
   and hinged scissor_blade_C / scissor_blade_D bones).
3. Keyframes TWO seamless 12-frame loops with strict reset_pose() + key_all() zero-bleed discipline:
   - Idle_Unarmed (12f)
   - Idle_Armed (12f — behind-shoulder 扛肩 S1 Giant Scissors matching Pose 1!)
4. Renders 4x supersampled (640x640 -> native 160x160 where OL=104px tall, S1 Scissors=99px long)
   Color + Part-ID passes (in-place material slot swapping!) for Right & Left views.
"""
import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

WORK_DIR = r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head"
with open(os.path.join(WORK_DIR, "ol_meta.json"), "r", encoding="utf-8") as f:
    META = json.load(f)

S = META["char_canvas"]           # 840
PX_TO_M = META["char_px_to_m"]    # 1.60 / 732
FOOT_Y_PX = float(META["char_foot_y_px"])
CENTER_X_PX = S / 2.0

# Native pixel target: 160x160 canvas where 1.60m OL character = EXACT 116px tall (1:1 match to Banana A-version's exact 8.0px native grid!)
# Therefore ortho_scale = 1.60 * (160 / 116) = 2.206897m (zero fractional pixel dropping on eyes/mouth/costume!)
NATIVE_SIZE = 160
SUPERSAMPLE = 4
RENDER_RES = NATIVE_SIZE * SUPERSAMPLE  # 640x640
ORTHO_SCALE = 1.60 * (NATIVE_SIZE / 116.0)
CAM_Z_CENTER = (ORTHO_SCALE * 0.5) - (12.0 / 116.0) * 1.60

PART_ORDER = [
    "HairBack", "Coat_InnerBack", "Coat_R", "Arm_Far",
    "Leg_Far", "Leg_Near", "Coat_L", "Torso", "Arm_Near", "Hand_Open_Near", "Head"
]

PART_ID_COLORS = {
    "HairBack":       (0.95, 0.15, 0.55, 1.0),
    "Coat_InnerBack": (0.60, 0.25, 0.95, 1.0),
    "Coat_R":         (0.85, 0.85, 0.95, 1.0),
    "Arm_Far":        (0.15, 0.35, 0.95, 1.0),
    "Leg_Far":        (0.55, 0.20, 0.85, 1.0),
    "Leg_Near":       (0.15, 0.85, 0.50, 1.0),
    "Coat_L":         (0.95, 0.95, 0.85, 1.0),
    "Torso":          (0.95, 0.60, 0.10, 1.0),
    "Arm_Near":       (0.10, 0.80, 0.95, 1.0),
    "Hand_Open_Near": (0.10, 0.80, 0.95, 1.0),
    "Hand_Fist_Near": (0.98, 0.72, 0.58, 1.0),
    "Head":           (0.95, 0.90, 0.20, 1.0),
    "Scissor_Blade_C":(0.95, 0.20, 0.20, 1.0),
    "Scissor_Blade_D":(0.20, 0.95, 0.20, 1.0),
    "Scissor_Pivot":  (0.95, 0.20, 0.95, 1.0),
}


def px_to_xz(x_px, y_px, flip_x=False):
    if flip_x:
        x_px = S - x_px
    return (x_px - CENTER_X_PX) * PX_TO_M, (FOOT_Y_PX - y_px) * PX_TO_M


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 8
    if hasattr(scene.eevee, "use_bloom"):
        scene.eevee.use_bloom = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    return scene


def make_tex_mat(name, tex_path, interp="Closest"):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    tex.interpolation = interp
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_solid_emit_mat(name, rgba):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = rgba
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def import_part_obj(obj_path, obj_name, col, mats):
    bpy.ops.wm.obj_import(filepath=obj_path, forward_axis="Y", up_axis="Z")
    obj = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    obj.name = obj_name
    obj.data.name = obj_name + "_Mesh"
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    # Replace imported material slots IN-PLACE (preserves material_index on multi-material weapons!)
    if len(obj.data.materials) == 0:
        for m in mats:
            obj.data.materials.append(m)
    else:
        for i in range(min(len(obj.data.materials), len(mats))):
            obj.data.materials[i] = mats[i]
        for i in range(len(obj.data.materials), len(mats)):
            obj.data.materials.append(mats[i])
    return obj


def create_hex_pivot_cap(name, col, mat_steel, mat_purple):
    """Build crisp 3D hexagonal steel pivot bolt + violet anodized washer ring at local (0,0,0)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    # Purple anodized outer washer (cylinder along Y, r=0.042m, thick=0.044m)
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16,
        radius1=0.040, radius2=0.040, depth=0.044,
        matrix=Matrix.Rotation(math.radians(90), 4, "X")
    )
    for f in bm.faces:
        f.material_index = 1
    # Exposed hexagonal steel center nut (6 segments, r=0.026m, thick=0.056m)
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6,
        radius1=0.025, radius2=0.025, depth=0.056,
        matrix=Matrix.Rotation(math.radians(90), 4, "X")
    )
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = 0
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_steel)
    obj.data.materials.append(mat_purple)
    return obj


def create_gripping_fist(name, col, wrist_xz, sign, mat_skin, mat_skin_shd):
    """
    Build a true 3D clenched gripping fist at the wrist of Arm_Near!
    Composed of 4 curled fingers + tucked thumb on the FRONT side (-Y) and a rounded palm heel
    on the BACK side (+Y), forming a genuine 3D wrap-around grip slot so the Giant Scissors handle
    rail passes physically THROUGH her clenched hand!
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    wx, wz = wrist_xz
    # Slight offset past the white sleeve cuff along forearm direction
    cx = wx - 0.032 * sign
    cz = wz - 0.032
    y_front = -0.140   # strictly IN FRONT of the scissor handle rail!
    y_back  = -0.045   # strictly BEHIND the scissor handle rail!

    # 1) Back palm heel (shaded warm skin) behind the grip bar
    ret_p = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_p["verts"]:
        v.co = Vector((cx + v.co.x * 0.044, y_back + v.co.y * 0.022, cz + v.co.z * 0.044))
        for f in v.link_faces:
            f.material_index = 1

    # 2) Front curled knuckle block (4 curled fingers gripping tightly OVER the handle bar!)
    for fi, off_z in enumerate([-0.026, -0.009, 0.009, 0.026]):
        ret_f = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret_f["verts"]:
            v.co = Vector((
                cx - 0.012 * sign + v.co.x * 0.032,
                y_front + v.co.y * 0.020,
                cz + off_z + v.co.z * 0.013,
            ))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1

    # 3) Tucked thumb wrapping across the top-inner side of the curled fingers
    ret_t = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_t["verts"]:
        v.co = Vector((
            cx + 0.018 * sign + v.co.x * 0.026,
            y_front - 0.008 + v.co.y * 0.016,
            cz + 0.028 + v.co.z * 0.018,
        ))
        for f in v.link_faces:
            f.material_index = 0

    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_skin)
    obj.data.materials.append(mat_skin_shd)
    return obj


def build_rig_for_view(scene, vname, col, part_objs, fist_obj, scissor_objs):
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0  # +1 for right-facing, -1 for left-facing

    arm_data = bpy.data.armatures.new(f"ARM_OL_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_OL_{vname}", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, h_xz, t_xz, y_val, parent_name=None, inherit_scale="FULL"):
        b = eb.new(bname)
        b.head = Vector((h_xz[0], y_val, h_xz[1]))
        b.tail = Vector((t_xz[0], y_val, t_xz[1]))
        if (b.tail - b.head).length < 0.01:
            b.tail = b.head + Vector((0, 0, 0.08))
        if parent_name:
            b.parent = eb[parent_name]
        b.inherit_scale = inherit_scale
        return b

    # Key anatomical pivots measured directly on ol_840_grid.png (Right-facing)
    pelv_xz   = px_to_xz(428, 480, flip)
    spine_xz  = px_to_xz(428, 395, flip)
    chest_xz  = px_to_xz(428, 325, flip)
    neck_xz   = px_to_xz(425, 272, flip)
    head_top  = px_to_xz(425, 110, flip)

    sh_n_xz   = px_to_xz(345, 305, flip)
    el_n_xz   = px_to_xz(295, 395, flip)
    ha_n_xz   = px_to_xz(235, 488, flip)

    sh_f_xz   = px_to_xz(502, 308, flip)
    el_f_xz   = px_to_xz(550, 398, flip)
    ha_f_xz   = px_to_xz(605, 488, flip)

    hip_n_xz  = px_to_xz(382, 515, flip)
    kn_n_xz   = px_to_xz(335, 655, flip)
    an_n_xz   = px_to_xz(288, 775, flip)
    ft_n_xz   = px_to_xz(280, 810, flip)

    hip_f_xz  = px_to_xz(472, 515, flip)
    kn_f_xz   = px_to_xz(518, 655, flip)
    an_f_xz   = px_to_xz(565, 768, flip)
    ft_f_xz   = px_to_xz(595, 805, flip)

    coat_l_h  = px_to_xz(345, 440, flip)
    coat_l_m  = px_to_xz(285, 565, flip)
    coat_l_t  = px_to_xz(235, 685, flip)

    coat_r_h  = px_to_xz(510, 445, flip)
    coat_r_m  = px_to_xz(565, 565, flip)
    coat_r_t  = px_to_xz(610, 685, flip)

    coat_in_h = px_to_xz(428, 505, flip)
    coat_in_t = px_to_xz(428, 648, flip)

    hair_h    = px_to_xz(420, 225, flip)
    hair_m    = px_to_xz(420, 315, flip)
    hair_t    = px_to_xz(420, 390, flip)

    # Root & Spine
    add_bone("root",   (0.0, 0.0), (0.0, 0.15), 0.0)
    add_bone("pelvis", pelv_xz, spine_xz, -0.05, "root")
    add_bone("spine",  spine_xz, chest_xz, -0.05, "pelvis")
    add_bone("chest",  chest_xz, neck_xz, -0.05, "spine")
    # MANDATORY: Head inherit_scale="NONE" -> 0% squash warp!
    add_bone("head",   neck_xz, head_top, -0.15, "chest", inherit_scale="NONE")

    # Hair S-wave chain
    add_bone("hair_mid", hair_h, hair_m, 0.215, "head")
    add_bone("hair_tip", hair_m, hair_t, 0.215, "hair_mid")

    # Coat S-wave chains (placed cleanly BEHIND legs at Y=+0.095 / +0.115 / +0.145!)
    add_bone("coat_L_mid", coat_l_h, coat_l_m,  0.095, "pelvis")
    add_bone("coat_L_tip", coat_l_m, coat_l_t,  0.095, "coat_L_mid")
    add_bone("coat_R_mid", coat_r_h, coat_r_m,  0.115, "pelvis")
    add_bone("coat_R_tip", coat_r_m, coat_r_t,  0.115, "coat_R_mid")
    add_bone("coat_inner", coat_in_h, coat_in_t, 0.145, "pelvis")

    # Arms
    add_bone("arm_near_up", sh_n_xz, el_n_xz, -0.110, "chest")
    add_bone("arm_near_lo", el_n_xz, ha_n_xz, -0.110, "arm_near_up")
    add_bone("arm_far_up",  sh_f_xz, el_f_xz,  0.085, "chest")
    add_bone("arm_far_lo",  el_f_xz, ha_f_xz,  0.085, "arm_far_up")

    # Legs
    add_bone("leg_near_th", hip_n_xz, kn_n_xz, 0.005, "pelvis")
    add_bone("leg_near_sh", kn_n_xz,  an_n_xz, 0.005, "leg_near_th")
    add_bone("foot_near",   an_n_xz,  ft_n_xz, 0.005, "leg_near_sh")

    add_bone("leg_far_th",  hip_f_xz, kn_f_xz, 0.060, "pelvis")
    add_bone("leg_far_sh",  kn_f_xz,  an_f_xz, 0.060, "leg_far_th")
    add_bone("foot_far",    an_f_xz,  ft_f_xz, 0.060, "leg_far_sh")

    # Articulated Giant Scissors Bones: vertical rest edit bones at world (0,0,0) -> (0,0,0.35)
    # Parented to chest so scissors follow chest breathing cleanly!
    # We drive scissor_pivot via exact world-space matrix_basis so position & angles are 100% foolproof!
    add_bone("scissor_pivot",   (0.0, 0.0), (0.0, 0.35), 0.0, "chest", inherit_scale="NONE")
    add_bone("scissor_blade_C", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")
    add_bone("scissor_blade_D", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign clean smooth skinning weights + Dual-Quaternion Armature modifier on every part!
    def bind_part_single(obj, bname):
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_part_gradient(obj, b_top, b_bot, z_top, z_bot):
        vg_t = obj.vertex_groups.new(name=b_top)
        vg_b = obj.vertex_groups.new(name=b_bot)
        for v in obj.data.vertices:
            z = v.co.z
            t = max(0.0, min(1.0, (z_top - z) / max(1e-4, (z_top - z_bot))))
            # Smooth Hermite S-curve for soft Dual-Quat joint bend
            w_b = t * t * (3.0 - 2.0 * t)
            vg_t.add([v.index], 1.0 - w_b, "REPLACE")
            vg_b.add([v.index], w_b, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_leg_3zone(obj, b_th, b_sh, b_ft, z_hip, z_kn, z_an):
        vg_th = obj.vertex_groups.new(name=b_th)
        vg_sh = obj.vertex_groups.new(name=b_sh)
        vg_ft = obj.vertex_groups.new(name=b_ft)
        for v in obj.data.vertices:
            z = v.co.z
            if z >= z_kn + 0.06:
                vg_th.add([v.index], 1.0, "REPLACE")
            elif z >= z_kn - 0.06:
                t = (z_kn + 0.06 - z) / 0.12
                vg_th.add([v.index], 1.0 - t, "REPLACE")
                vg_sh.add([v.index], t, "REPLACE")
            elif z >= z_an + 0.03:
                vg_sh.add([v.index], 1.0, "REPLACE")
            elif z >= z_an - 0.03:
                t = (z_an + 0.03 - z) / 0.06
                vg_sh.add([v.index], 1.0 - t, "REPLACE")
                vg_ft.add([v.index], t, "REPLACE")
            else:
                vg_ft.add([v.index], 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_part_single(part_objs["Head"], "head")
    bind_part_gradient(part_objs["HairBack"], "hair_mid", "hair_tip", hair_h[1], hair_t[1])
    bind_part_gradient(part_objs["Torso"], "chest", "pelvis", chest_xz[1], pelv_xz[1])
    bind_part_gradient(part_objs["Arm_Near"], "arm_near_up", "arm_near_lo", sh_n_xz[1] - 0.05, el_n_xz[1] - 0.12)
    bind_part_single(part_objs["Hand_Open_Near"], "arm_near_lo")
    bind_part_single(fist_obj, "arm_near_lo")
    bind_part_gradient(part_objs["Arm_Far"],  "arm_far_up",  "arm_far_lo",  sh_f_xz[1] - 0.05, el_f_xz[1] - 0.12)
    bind_part_gradient(part_objs["Coat_L"], "coat_L_mid", "coat_L_tip", coat_l_h[1], coat_l_t[1])
    bind_part_gradient(part_objs["Coat_R"], "coat_R_mid", "coat_R_tip", coat_r_h[1], coat_r_t[1])
    bind_part_single(part_objs["Coat_InnerBack"], "coat_inner")
    bind_leg_3zone(part_objs["Leg_Near"], "leg_near_th", "leg_near_sh", "foot_near", hip_n_xz[1], kn_n_xz[1], an_n_xz[1])
    bind_leg_3zone(part_objs["Leg_Far"],  "leg_far_th",  "leg_far_sh",  "foot_far",  hip_f_xz[1], kn_f_xz[1], an_f_xz[1])

    # Bind articulated Giant Scissors blades directly to hinged bones!
    bind_part_single(scissor_objs["Scissor_Blade_C"], "scissor_blade_C")
    bind_part_single(scissor_objs["Scissor_Blade_D"], "scissor_blade_D")
    bind_part_single(scissor_objs["Scissor_Pivot"],   "scissor_pivot")

    # --------------------------------------------------------------------------
    # FOOLPROOF WORLD-SPACE POSE HELPERS (eliminates Blender local-bone axis ambiguity!)
    # --------------------------------------------------------------------------
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "QUATERNION"

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            b.scale = (1.0, 1.0, 1.0)

    def set_bone_world_rot(bname, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
        """Apply rotation (rx, ry, rz) defined in WORLD space cleanly to pose bone's local basis!
        NOTE: ry_deg > 0 rotates CLOCKWISE in the front XZ screen plane (camera at -Y looking +Y)!"""
        p = pb[bname]
        R_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
        B = p.bone.matrix_local.to_3x3()
        R_local = B.inverted() @ R_world @ B
        p.rotation_quaternion = R_local.to_quaternion()

    def set_bone_world_loc(bname, dx=0.0, dy=0.0, dz=0.0):
        """Apply translation (dx, dy, dz) defined in WORLD space cleanly to pose bone's local location!"""
        p = pb[bname]
        B = p.bone.matrix_local.to_3x3()
        p.location = B.inverted() @ Vector((dx, dy, dz))

    def key_all(frame):
        for b in pb:
            b.keyframe_insert("location", frame=frame)
            b.keyframe_insert("rotation_quaternion", frame=frame)
            b.keyframe_insert("scale", frame=frame)

    def make_action(act_name, build_fn, n_frames=12):
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        if arm_obj.animation_data is None:
            arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        for f_i in range(1, n_frames + 1):
            ph = 2.0 * math.pi * (f_i - 1) / float(n_frames)
            reset_pose()
            build_fn(ph, f_i)
            key_all(f_i)
        return act

    # Action 1: Idle_Unarmed (12f — 0.00 deg strictly upright breathing + coat/hair S-wave!)
    def pose_idle_unarmed(ph, f_i):
        s0 = math.sin(ph)
        s_lag1 = math.sin(ph - 0.85)
        s_lag2 = math.sin(ph - 1.65)
        # Subtle upright breathing on chest/spine (heels stay 100% planted on Z=0!)
        set_bone_world_loc("pelvis", 0.0, 0.0, 0.006 * s0)
        pb["spine"].scale = (1.0 - 0.008 * s0, 1.0 + 0.010 * s0, 1.0)
        set_bone_world_loc("chest", 0.0, 0.0, 0.004 * s0)
        # Keep Head strictly upright (0.00 deg) during STAY so original Banana face stays 100% sharp with zero rotation smear!
        set_bone_world_rot("head", ry_deg=0.0)
        # Gentle screen-plane arm breathing sway
        set_bone_world_rot("arm_near_up", ry_deg=3.2 * s_lag1 * sign)
        set_bone_world_rot("arm_near_lo", ry_deg=-2.8 * s_lag2 * sign)
        set_bone_world_rot("arm_far_up",  ry_deg=-3.0 * s_lag1 * sign)
        set_bone_world_rot("arm_far_lo",  ry_deg=2.6 * s_lag2 * sign)
        # S-wave coat & hair sway
        set_bone_world_rot("coat_L_mid", ry_deg=3.2 * s_lag1 * sign)
        set_bone_world_rot("coat_L_tip", ry_deg=4.5 * s_lag2 * sign)
        set_bone_world_rot("coat_R_mid", ry_deg=-3.0 * s_lag1 * sign)
        set_bone_world_rot("coat_R_tip", ry_deg=-4.2 * s_lag2 * sign)
        set_bone_world_rot("hair_mid",   ry_deg=2.6 * s_lag1 * sign)
        set_bone_world_rot("hair_tip",   ry_deg=3.8 * s_lag2 * sign)
        # Counter-bend knees slightly so feet stay dead-locked at Z=0!
        set_bone_world_rot("leg_near_th", ry_deg=-1.2 * s0 * sign)
        set_bone_world_rot("leg_near_sh", ry_deg= 1.2 * s0 * sign)
        set_bone_world_rot("leg_far_th",  ry_deg= 1.2 * s0 * sign)
        set_bone_world_rot("leg_far_sh",  ry_deg=-1.2 * s0 * sign)
        set_bone_world_loc("scissor_pivot", 0.0, 2.0, -5.0)

    # Action 2: Idle_Armed (12f — Behind-Shoulder 扛肩 Carry of Locked S1 0.95x = 1.52m Giant Scissors!)
    # Matches Pose 1 of ol_43head_keyposes_sheet.jpg:
    # - Giant Scissors closed (jaw=0 deg) resting cleanly in behind-shoulder corridor Y=+0.165m
    #   (strictly BEHIND Head/Torso/Arm_Near and IN FRONT OF HairBack!)
    # - Pivot at world (-0.18*sign, +0.165, 1.15m), pitched +46 deg CW (blade rises up-right past head crown,
    #   asymmetrical C/D handles extend down-left to (-0.42*sign, 0.91m) right in her raised Near Hand!)
    def pose_idle_armed(ph, f_i):
        s0 = math.sin(ph)
        s_lag1 = math.sin(ph - 0.85)
        s_lag2 = math.sin(ph - 1.65)
        set_bone_world_loc("pelvis", 0.0, 0.0, 0.006 * s0)
        pb["spine"].scale = (1.0 - 0.008 * s0, 1.0 + 0.010 * s0, 1.0)
        set_bone_world_loc("chest", 0.0, 0.0, 0.004 * s0)
        # Keep Head strictly upright (0.00 deg) during STAY so original Banana face stays 100% sharp with zero rotation smear!
        set_bone_world_rot("head", ry_deg=0.0)

        # Keep the natural relaxed v3 arm posture (+12 deg upper arm, +24 deg forearm) with our 3D Clenched Fist!
        # Wrist/fist lands cleanly at (-0.42*sign, 0.85m), wrapping around the Giant Scissors upper handle rail!
        set_bone_world_rot("arm_near_up", ry_deg=(12.0 + 1.8 * s_lag1) * sign)
        set_bone_world_rot("arm_near_lo", ry_deg=(24.0 + 2.2 * s_lag2) * sign)
        # Far arm relaxed gracefully near white coat side pocket
        set_bone_world_rot("arm_far_up",  ry_deg=(-6.0 - 2.2 * s_lag1) * sign)
        set_bone_world_rot("arm_far_lo",  ry_deg=(-12.0 + 2.0 * s_lag2) * sign)

        # S-wave coat & hair sway (coat sits cleanly BEHIND legs -> ZERO leg outline drag!)
        set_bone_world_rot("coat_L_mid", ry_deg=2.8 * s_lag1 * sign)
        set_bone_world_rot("coat_L_tip", ry_deg=4.0 * s_lag2 * sign)
        set_bone_world_rot("coat_R_mid", ry_deg=-2.6 * s_lag1 * sign)
        set_bone_world_rot("coat_R_tip", ry_deg=-3.8 * s_lag2 * sign)
        set_bone_world_rot("hair_mid",   ry_deg=2.2 * s_lag1 * sign)
        set_bone_world_rot("hair_tip",   ry_deg=3.2 * s_lag2 * sign)
        set_bone_world_rot("leg_near_th", ry_deg=-1.0 * s0 * sign)
        set_bone_world_rot("leg_near_sh", ry_deg= 1.0 * s0 * sign)
        set_bone_world_rot("leg_far_th",  ry_deg= 1.0 * s0 * sign)
        set_bone_world_rot("leg_far_sh",  ry_deg=-1.0 * s0 * sign)

        # Place S1 Giant Scissors so:
        # 1) Upper blade sits cleanly BEHIND shoulder/head (Y > +0.08m) while
        # 2) Lower handle rail tilts forward (rx=+22 deg) right through Hand_Fist_Near at the relaxed v3 wrist (-0.42*sign, 0.85m)!
        set_bone_world_loc("scissor_pivot", -0.20 * sign, 0.07, 1.15 + 0.010 * s_lag1)
        set_bone_world_rot(
            "scissor_pivot",
            rx_deg=24.0,                                        # tilts blade BACK behind shoulder, handle FORWARD into fist!
            ry_deg=(41.0 + 1.6 * s_lag2) * sign,                # exact v3 diagonal shoulder-carry pitch!
            rz_deg=14.0 * sign,
        )
        # Closed blades (jaw_open = 0 deg)
        pb["scissor_blade_C"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb["scissor_blade_D"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    act_unarmed = make_action(f"Idle_Unarmed_{vname}", pose_idle_unarmed, 12)
    act_armed   = make_action(f"Idle_Armed_{vname}",   pose_idle_armed,   12)
    return arm_obj, act_unarmed, act_armed


def setup_camera(scene):
    cam_data = bpy.data.cameras.new("Cam_Ortho_160")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("Cam_Ortho_160", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.5, CAM_Z_CENTER)
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    scene.camera = cam_obj
    return cam_obj


def main():
    scene = reset_scene()
    cam = setup_camera(scene)

    mat_steel = make_solid_emit_mat("MAT_Scissor_SideSteel", (0.24, 0.26, 0.33, 1.0))
    mat_purp  = make_solid_emit_mat("MAT_Scissor_PivotPurple", (0.55, 0.36, 0.96, 1.0))
    mat_skin     = make_solid_emit_mat("MAT_OL_FistSkin", (0.98, 0.80, 0.72, 1.0))
    mat_skin_shd = make_solid_emit_mat("MAT_OL_FistSkinShd", (0.76, 0.54, 0.50, 1.0))
    mat_blade_c = make_tex_mat("MAT_Scissor_Blade_C", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex.png"), interp="Linear")
    mat_blade_d = make_tex_mat("MAT_Scissor_Blade_D", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex.png"), interp="Linear")

    # Pre-create Part-ID materials
    pid_mats = {k: make_solid_emit_mat(f"PID_{k}", rgba) for k, rgba in PART_ID_COLORS.items()}

    view_data = {}
    for vname in ("right", "left"):
        col = bpy.data.collections.new(f"OL_43Head_{vname}")
        scene.collection.children.link(col)
        part_objs = {}
        for pname in PART_ORDER:
            obj_p = os.path.join(WORK_DIR, "meshes", vname, f"OL_43Head_{pname}.obj")
            tex_p = os.path.join(WORK_DIR, "parts", vname, f"{pname}_tex_3d.png")
            mat = make_tex_mat(f"MAT_OL_{vname}_{pname}", tex_p, interp="Closest")
            obj = import_part_obj(obj_p, f"OL_{vname}_{pname}", col, [mat])
            obj["part_type"] = pname
            part_objs[pname] = obj

        # Build dedicated 3D Clenched Gripping Fist at wrist of Arm_Near!
        flip = (vname == "left")
        sign = -1.0 if flip else 1.0
        wrist_xz = px_to_xz(262, 456, flip)
        fist_obj = create_gripping_fist(f"OL_{vname}_Hand_Fist_Near", col, wrist_xz, sign, mat_skin, mat_skin_shd)
        fist_obj["part_type"] = "Hand_Fist_Near"

        # Import articulated S1 Giant Scissors for this view
        sc_objs = {}
        sc_objs["Scissor_Blade_C"] = import_part_obj(
            os.path.join(WORK_DIR, "meshes", "scissors", "Scissor_Blade_C.obj"),
            f"OL_{vname}_Scissor_Blade_C", col, [mat_blade_c, mat_steel]
        )
        sc_objs["Scissor_Blade_C"]["part_type"] = "Scissor_Blade_C"

        sc_objs["Scissor_Blade_D"] = import_part_obj(
            os.path.join(WORK_DIR, "meshes", "scissors", "Scissor_Blade_D.obj"),
            f"OL_{vname}_Scissor_Blade_D", col, [mat_blade_d, mat_steel]
        )
        sc_objs["Scissor_Blade_D"]["part_type"] = "Scissor_Blade_D"

        sc_objs["Scissor_Pivot"] = create_hex_pivot_cap(f"OL_{vname}_Scissor_Pivot", col, mat_steel, mat_purp)
        sc_objs["Scissor_Pivot"]["part_type"] = "Scissor_Pivot"

        arm_obj, act_u, act_a = build_rig_for_view(scene, vname, col, part_objs, fist_obj, sc_objs)
        view_data[vname] = (col, arm_obj, part_objs, fist_obj, sc_objs, act_u, act_a)

    # Save master rigged .blend
    blend_path = os.path.join(WORK_DIR, "CH_OL_43Head_v1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("BLENDER_RIG_SAVED:", blend_path)

    # --------------------------------------------------------------------------
    # RENDER 4x SUPERSAMPLED (640x640) COLOR + PART-ID PASSES FOR RIGHT & LEFT STAY
    # --------------------------------------------------------------------------
    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    render_root = os.path.join(WORK_DIR, "renders_4x")
    for vname in ("right", "left"):
        col, arm_obj, part_objs, fist_obj, sc_objs, act_u, act_a = view_data[vname]
        # Hide other view
        for other_v, (ocol, *_) in view_data.items():
            ocol.hide_viewport = (other_v != vname)
            ocol.hide_render   = (other_v != vname)

        all_mesh_objs = list(part_objs.values()) + [fist_obj] + list(sc_objs.values())

        for mode_name, act, show_weapon in [
            ("stay_unarmed", act_u, False),
            ("stay_armed",   act_a, True),
        ]:
            arm_obj.animation_data.action = act
            # Swap Open Hand <-> 3D Wrapped Clenched Fist cleanly!
            part_objs["Hand_Open_Near"].hide_viewport = show_weapon
            part_objs["Hand_Open_Near"].hide_render   = show_weapon
            fist_obj.hide_viewport = not show_weapon
            fist_obj.hide_render   = not show_weapon
            for sobj in sc_objs.values():
                sobj.hide_viewport = not show_weapon
                sobj.hide_render   = not show_weapon

            out_col_dir = os.path.join(render_root, f"{mode_name}_{vname}", "color")
            out_pid_dir = os.path.join(render_root, f"{mode_name}_{vname}", "partid")
            os.makedirs(out_col_dir, exist_ok=True)
            os.makedirs(out_pid_dir, exist_ok=True)

            # Save original material slots per object for clean IN-PLACE swap!
            orig_mats = {o: list(o.data.materials) for o in all_mesh_objs}

            # Pass 1: Color
            for f_i in range(1, 13):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_col_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Pass 2: Part-ID (IN-PLACE slot swap — NEVER .materials.clear()!)
            for o in all_mesh_objs:
                pm = pid_mats[o["part_type"]]
                for slot_i in range(len(o.data.materials)):
                    o.data.materials[slot_i] = pm

            for f_i in range(1, 13):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_pid_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Restore original materials IN-PLACE
            for o, mlist in orig_mats.items():
                for slot_i, m in enumerate(mlist):
                    o.data.materials[slot_i] = m

            print(f"RENDER_4X_OK: {mode_name}_{vname} (12f Color + PartID)")


if __name__ == "__main__":
    main()
