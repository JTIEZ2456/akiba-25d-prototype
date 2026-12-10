"""
OL 4.3-Head STAY — 16-Frame Unified 240x240 Spec Upgrade (Blender 5.3):
Matches RUN v21's exact production specification for seamless 1:1 Godot 4.7.2 integration:
  - Unified 240x240 native canvas (116px standing height, floor Z=0.0 at EXACT y=208 -> 0px jump STAY<->RUN!)
  - 16-frame continuous C-infinity breathing cycle (75ms/f = 13.3fps, 1.20s loop)
  - Dedicated `chest_bust` lagged soft breathing bounce + volume-preserving breath expansion
  - Richer phase-lagged S-wave on Coat_L, Coat_R, Coat_InnerBack, and HairBack
  - Consistent black upper-arm sleeve bands on BOTH Arm_Near & Arm_Far (matching RUN v21!)
  - Smooth lagged shoulder-carry Giant Scissors micro-sway (+41 deg +- 2.5 deg) with locked 3D fist
  - Renders 4x supersampled (960x960) Color + Part-ID passes for Armed & Unarmed, Right & Left!
"""
import os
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

# EXACT UNIFIED 240x240 CANVAS & FLOOR LINE (y=208) MATCHING RUN v21!
NATIVE_SIZE = 240
SUPERSAMPLE = 4
RENDER_RES = NATIVE_SIZE * SUPERSAMPLE  # 960x960
ORTHO_SCALE = 1.60 * (NATIVE_SIZE / 116.0)
CAM_Z_CENTER = (ORTHO_SCALE * 0.5) - (32.0 / 116.0) * 1.60
N_FRAMES = 16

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
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16,
        radius1=0.042, radius2=0.042, depth=0.042,
        matrix=Matrix.Rotation(math.radians(90), 4, "X")
    )
    for f in bm.faces:
        f.material_index = 1
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6,
        radius1=0.026, radius2=0.026, depth=0.056,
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
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    wx, wz = wrist_xz
    cx = wx - 0.032 * sign
    cz = wz - 0.032
    y_front = -0.145
    y_back  = -0.045

    ret_p = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_p["verts"]:
        v.co = Vector((cx + v.co.x * 0.044, y_back + v.co.y * 0.024, cz + v.co.z * 0.044))
        for f in v.link_faces:
            f.material_index = 1

    for fi, off_z in enumerate([-0.025, -0.008, +0.009, +0.026]):
        ret_f = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret_f["verts"]:
            v.co = Vector((
                cx - 0.012 * sign + v.co.x * 0.032,
                y_front + v.co.y * 0.020,
                cz + off_z + v.co.z * 0.014,
            ))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1

    ret_t = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_t["verts"]:
        v.co = Vector((
            cx + 0.016 * sign + v.co.x * 0.025,
            y_front - 0.008 + v.co.y * 0.017,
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
    sign = -1.0 if flip else 1.0

    arm_data = bpy.data.armatures.new(f"ARM_OL_Stay16_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_OL_Stay16_{vname}", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head_xz, tail_xz, y_val, parent_name=None, inherit_scale="FULL"):
        b = eb.new(bname)
        b.head = Vector((head_xz[0], y_val, head_xz[1]))
        b.tail = Vector((tail_xz[0], y_val, tail_xz[1]))
        if (b.tail - b.head).length < 0.01:
            b.tail = b.head + Vector((0.0, 0.0, 0.08))
        if parent_name:
            b.parent = eb[parent_name]
        b.inherit_scale = inherit_scale
        return b

    pelv_xz   = px_to_xz(428, 480, flip)
    spine_xz  = px_to_xz(428, 395, flip)
    chest_xz  = px_to_xz(428, 325, flip)
    neck_xz   = px_to_xz(425, 272, flip)
    head_top  = px_to_xz(425, 110, flip)
    bust_xz   = px_to_xz(440, 355, flip)
    bust_tip  = px_to_xz(440, 315, flip)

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

    # SCHEME A: 3-strand x 3-segment soft wave hair chains (Back trailing / Center / Front leading)
    hair_strands = [
        ("hair_back",  -0.25 * sign, (1.265, 1.155, 1.045, 0.925)),
        ("hair_ctr",   -0.02 * sign, (1.265, 1.155, 1.045, 0.930)),
        ("hair_front", +0.21 * sign, (1.265, 1.155, 1.045, 0.945)),
    ]

    add_bone("root",       (0.0, 0.0), (0.0, 0.15), 0.0)
    add_bone("pelvis",     pelv_xz, spine_xz, -0.05, "root")
    add_bone("spine",      spine_xz, chest_xz, -0.05, "pelvis")
    add_bone("chest",      chest_xz, neck_xz, -0.05, "spine")
    add_bone("chest_bust", bust_xz, bust_tip, -0.05, "chest")
    add_bone("head",       neck_xz, head_top, -0.15, "chest", inherit_scale="NONE")

    # SCHEME B: Outer lower front sidelock bones (face safe zone stays 100% rigid on `head`!)
    add_bone("sidelock_back",  (-0.185 * sign, 1.365), (-0.215 * sign, 1.180), -0.15, "head")
    add_bone("sidelock_front", (+0.165 * sign, 1.365), (+0.195 * sign, 1.180), -0.15, "head")

    for sname, sx_m, (z0, z1, z2, z3) in hair_strands:
        add_bone(f"{sname}_up",  (sx_m, z0), (sx_m, z1), 0.215, "head")
        add_bone(f"{sname}_mid", (sx_m, z1), (sx_m, z2), 0.215, f"{sname}_up")
        add_bone(f"{sname}_tip", (sx_m, z2), (sx_m, z3), 0.215, f"{sname}_mid")

    add_bone("coat_L_mid", coat_l_h, coat_l_m,  0.095, "pelvis")
    add_bone("coat_L_tip", coat_l_m, coat_l_t,  0.095, "coat_L_mid")
    add_bone("coat_R_mid", coat_r_h, coat_r_m,  0.115, "pelvis")
    add_bone("coat_R_tip", coat_r_m, coat_r_t,  0.115, "coat_R_mid")
    add_bone("coat_inner", coat_in_h, coat_in_t, 0.145, "pelvis")

    add_bone("arm_near_up", sh_n_xz, el_n_xz, -0.110, "chest")
    add_bone("arm_near_lo", el_n_xz, ha_n_xz, -0.110, "arm_near_up")
    add_bone("arm_far_up",  sh_f_xz, el_f_xz,  0.085, "chest")
    add_bone("arm_far_lo",  el_f_xz, ha_f_xz,  0.085, "arm_far_up")

    add_bone("leg_near_th", hip_n_xz, kn_n_xz, 0.005, "pelvis")
    add_bone("leg_near_sh", kn_n_xz,  an_n_xz, 0.005, "leg_near_th")
    add_bone("foot_near",   an_n_xz,  ft_n_xz, 0.005, "leg_near_sh")

    add_bone("leg_far_th",  hip_f_xz, kn_f_xz, 0.060, "pelvis")
    add_bone("leg_far_sh",  kn_f_xz,  an_f_xz, 0.060, "leg_far_th")
    add_bone("foot_far",    an_f_xz,  ft_f_xz, 0.060, "leg_far_sh")

    add_bone("scissor_pivot",   (0.0, 0.0), (0.0, 0.35), 0.0, "chest", inherit_scale="NONE")
    add_bone("scissor_blade_C", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")
    add_bone("scissor_blade_D", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")

    bpy.ops.object.mode_set(mode="OBJECT")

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
            w_b = t * t * (3.0 - 2.0 * t)
            vg_t.add([v.index], 1.0 - w_b, "REPLACE")
            vg_b.add([v.index], w_b, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_torso_with_bust(obj, b_chest, b_pelvis, b_bust, z_top, z_bot, bust_ctr):
        vg_c = obj.vertex_groups.new(name=b_chest)
        vg_p = obj.vertex_groups.new(name=b_pelvis)
        vg_b = obj.vertex_groups.new(name=b_bust)
        bx, bz = bust_ctr
        rx, rz = 0.145, 0.095
        for v in obj.data.vertices:
            t = max(0.0, min(1.0, (z_top - v.co.z) / max(1e-4, (z_top - z_bot))))
            w_p = t * t * (3.0 - 2.0 * t)
            w_c = 1.0 - w_p
            dx = (v.co.x - bx) / rx
            dz = (v.co.z - bz) / rz
            r2 = dx * dx + dz * dz
            w_b = min(0.92, ((1.0 - r2) ** 2) * 1.15) if r2 < 1.0 else 0.0
            rem = 1.0 - w_b
            if w_b > 1e-4:       vg_b.add([v.index], w_b, "REPLACE")
            if w_c * rem > 1e-4: vg_c.add([v.index], w_c * rem, "REPLACE")
            if w_p * rem > 1e-4: vg_p.add([v.index], w_p * rem, "REPLACE")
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

    def bind_head_with_sidelocks(obj):
        vg_h = obj.vertex_groups.new(name="head")
        vg_b = obj.vertex_groups.new(name="sidelock_back")
        vg_f = obj.vertex_groups.new(name="sidelock_front")
        for v in obj.data.vertices:
            xs = v.co.x * sign
            z = v.co.z
            if z >= 1.385 or (-0.150 <= xs <= 0.135):
                vg_h.add([v.index], 1.0, "REPLACE")
                continue
            tz = max(0.0, min(1.0, (1.385 - z) / (1.385 - 1.185)))
            tz = tz * tz * (3.0 - 2.0 * tz)
            if xs < -0.150:
                tx = max(0.0, min(1.0, (-0.150 - xs) / 0.055))
                tx = tx * tx * (3.0 - 2.0 * tx)
                w = 0.85 * tz * tx
                vg_h.add([v.index], 1.0 - w, "REPLACE")
                if w > 1e-4:
                    vg_b.add([v.index], w, "REPLACE")
            else:
                tx = max(0.0, min(1.0, (xs - 0.135) / 0.055))
                tx = tx * tx * (3.0 - 2.0 * tx)
                w = 0.85 * tz * tx
                vg_h.add([v.index], 1.0 - w, "REPLACE")
                if w > 1e-4:
                    vg_f.add([v.index], w, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_hairback_3x3(obj):
        s_centers = [("hair_back", -0.25), ("hair_ctr", -0.02), ("hair_front", +0.21)]
        sigma_x = 0.145
        vgs = {}
        for sname, _ in s_centers:
            for seg in ("up", "mid", "tip"):
                bname = f"{sname}_{seg}"
                vgs[bname] = obj.vertex_groups.new(name=bname)
        for v in obj.data.vertices:
            xs = v.co.x * sign
            z = v.co.z
            wx_raw = [math.exp(-0.5 * ((xs - cx) / sigma_x) ** 2) for _, cx in s_centers]
            wx_sum = sum(wx_raw) + 1e-8
            wx = [w / wx_sum for w in wx_raw]
            t1 = max(0.0, min(1.0, (1.235 - z) / 0.115))
            t1 = t1 * t1 * (3.0 - 2.0 * t1)
            t2 = max(0.0, min(1.0, (1.095 - z) / 0.135))
            t2 = t2 * t2 * (3.0 - 2.0 * t2)
            wz = (1.0 - t1, t1 * (1.0 - t2), t1 * t2)
            for (sname, _), wxi in zip(s_centers, wx):
                for seg, wzi in zip(("up", "mid", "tip"), wz):
                    w = wxi * wzi
                    if w > 1e-4:
                        vgs[f"{sname}_{seg}"].add([v.index], w, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_head_with_sidelocks(part_objs["Head"])
    bind_hairback_3x3(part_objs["HairBack"])
    bind_torso_with_bust(part_objs["Torso"], "chest", "pelvis", "chest_bust", chest_xz[1], pelv_xz[1], bust_xz)
    def bind_arm_elbow_clean(obj, b_up, b_lo, sh_xz, el_xz):
        vg_u = obj.vertex_groups.new(name=b_up)
        vg_l = obj.vertex_groups.new(name=b_lo)
        p_sh = Vector((sh_xz[0], sh_xz[1]))
        p_el = Vector((el_xz[0], el_xz[1]))
        axis = (p_el - p_sh)
        L = max(1e-4, axis.length)
        u_dir = axis / L
        band = 0.055
        for v in obj.data.vertices:
            p = Vector((v.co.x, v.co.z))
            d = (p - p_sh).dot(u_dir)
            t = max(0.0, min(1.0, (d - (L - band)) / (2.0 * band)))
            w_l = t * t * (3.0 - 2.0 * t)
            vg_u.add([v.index], 1.0 - w_l, "REPLACE")
            vg_l.add([v.index], w_l, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_arm_elbow_clean(part_objs["Arm_Near"], "arm_near_up", "arm_near_lo", sh_n_xz, el_n_xz)
    bind_part_single(part_objs["Hand_Open_Near"], "arm_near_lo")
    bind_part_single(fist_obj, "arm_near_lo")
    bind_arm_elbow_clean(part_objs["Arm_Far"],  "arm_far_up",  "arm_far_lo",  sh_f_xz, el_f_xz)
    bind_part_gradient(part_objs["Coat_L"], "coat_L_mid", "coat_L_tip", coat_l_h[1], coat_l_t[1])
    bind_part_gradient(part_objs["Coat_R"], "coat_R_mid", "coat_R_tip", coat_r_h[1], coat_r_t[1])
    bind_part_single(part_objs["Coat_InnerBack"], "coat_inner")
    bind_leg_3zone(part_objs["Leg_Near"], "leg_near_th", "leg_near_sh", "foot_near", hip_n_xz[1], kn_n_xz[1], an_n_xz[1])
    bind_leg_3zone(part_objs["Leg_Far"],  "leg_far_th",  "leg_far_sh",  "foot_far",  hip_f_xz[1], kn_f_xz[1], an_f_xz[1])

    bind_part_single(scissor_objs["Scissor_Blade_C"], "scissor_blade_C")
    bind_part_single(scissor_objs["Scissor_Blade_D"], "scissor_blade_D")
    bind_part_single(scissor_objs["Scissor_Pivot"],   "scissor_pivot")

    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "QUATERNION"

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            b.scale = (1.0, 1.0, 1.0)

    def set_bone_world_rot(bname, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
        p = pb[bname]
        R_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
        B = p.bone.matrix_local.to_3x3()
        p.rotation_quaternion = (B.inverted() @ R_world @ B).to_quaternion()

    def set_bone_world_loc(bname, dx=0.0, dy=0.0, dz=0.0):
        p = pb[bname]
        B = p.bone.matrix_local.to_3x3()
        p.location = B.inverted() @ Vector((dx, dy, dz))

    def key_all(frame):
        for b in pb:
            b.keyframe_insert("location", frame=frame)
            b.keyframe_insert("rotation_quaternion", frame=frame)
            b.keyframe_insert("scale", frame=frame)

    def make_action(act_name, build_fn):
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        if arm_obj.animation_data is None:
            arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        for f_i in range(1, N_FRAMES + 1):
            ph = 2.0 * math.pi * (f_i - 1) / float(N_FRAMES)
            reset_pose()
            build_fn(ph, f_i)
            key_all(f_i)
        return act

    def apply_common_idle_physics(ph):
        s0 = math.sin(ph)
        s_bust = math.sin(ph - 0.55)
        s_lag1 = math.sin(ph - 0.90)
        s_lag2 = math.sin(ph - 1.75)

        # Ground-locked pure vertical upright breathing (ZERO outward foot splay, heels 100% planted!)
        dz_pelv = 0.009 * s0
        set_bone_world_loc("pelvis", 0.0, 0.0, dz_pelv)
        pb["spine"].scale = (1.0 - 0.010 * s0, 1.0 + 0.015 * s0, 1.0)
        set_bone_world_loc("chest", 0.0, 0.0, 0.007 * s0)
        set_bone_world_rot("head", ry_deg=0.0)

        # Soft lagged chest bust breathing bounce + volume-preserving expansion!
        set_bone_world_loc("chest_bust", 0.0, 0.0, 0.016 * s_bust)
        pb["chest_bust"].scale = (1.0 - 0.032 * s_bust, 1.0, 1.0 + 0.048 * s_bust)

        # Expressive silky S-wave breeze on coat!
        set_bone_world_rot("coat_L_mid", ry_deg=(+5.2 * s_lag1) * sign)
        set_bone_world_rot("coat_L_tip", ry_deg=(+8.2 * s_lag2) * sign)
        set_bone_world_rot("coat_R_mid", ry_deg=(-4.8 * s_lag1) * sign)
        set_bone_world_rot("coat_R_tip", ry_deg=(-7.6 * s_lag2) * sign)
        set_bone_world_rot("coat_inner", ry_deg=(+2.6 * s_lag2) * sign)

        # SCHEME A: Silky 3-strand x 3-segment idle breeze S-wave + subtle breathing float/flare!
        set_bone_world_rot("hair_back_up",  ry_deg=(+2.0 +  5.8 * math.sin(ph - 0.70) + 1.4 * math.sin(2.0 * ph - 0.90)) * sign)
        set_bone_world_rot("hair_back_mid", ry_deg=(+1.5 +  9.2 * math.sin(ph - 1.55) + 2.0 * math.sin(2.0 * ph - 1.80)) * sign)
        set_bone_world_rot("hair_back_tip", ry_deg=(+1.0 + 13.5 * math.sin(ph - 2.45) + 2.5 * math.sin(2.0 * ph - 2.70)) * sign)
        set_bone_world_loc(
            "hair_back_tip",
            dx=(-0.012 * math.sin(ph - 1.85)) * sign,
            dz=+0.016 * math.sin(ph - 1.40),
        )
        set_bone_world_rot("hair_ctr_up",   ry_deg=(+1.5 +  4.0 * math.sin(ph - 0.95)) * sign)
        set_bone_world_rot("hair_ctr_mid",  ry_deg=(+1.0 +  6.8 * math.sin(ph - 1.80)) * sign)
        set_bone_world_rot("hair_ctr_tip",  ry_deg=(+0.8 + 10.2 * math.sin(ph - 2.70)) * sign)
        set_bone_world_loc("hair_ctr_tip",  dz=+0.012 * math.sin(ph - 1.65))
        set_bone_world_rot("hair_front_up",  ry_deg=(-1.0 -  4.8 * math.sin(ph - 1.15) - 1.2 * math.sin(2.0 * ph - 1.20)) * sign)
        set_bone_world_rot("hair_front_mid", ry_deg=(-0.8 -  7.8 * math.sin(ph - 2.00) - 1.8 * math.sin(2.0 * ph - 2.10)) * sign)
        set_bone_world_rot("hair_front_tip", ry_deg=(-0.6 - 11.2 * math.sin(ph - 2.90) - 2.2 * math.sin(2.0 * ph - 3.00)) * sign)
        set_bone_world_loc(
            "hair_front_tip",
            dx=(+0.010 * math.sin(ph - 1.75)) * sign,
            dz=+0.014 * math.sin(ph - 1.35),
        )

        # SCHEME B: Gentle cheek sidelock tips breathing smoothly (face & temple 100% clean!)
        set_bone_world_rot("sidelock_back",  ry_deg=(+1.5 + 6.5 * math.sin(ph - 1.55)) * sign)
        set_bone_world_loc("sidelock_back",  dz=+0.004 * math.sin(ph - 1.35))
        set_bone_world_rot("sidelock_front", ry_deg=(-1.2 - 5.5 * math.sin(ph - 1.85)) * sign)
        set_bone_world_loc("sidelock_front", dz=+0.004 * math.sin(ph - 1.60))

        # Lock BOTH legs & feet 100% horizontally (0.000m outward splay, 0.000m foot slip!)
        # Counter-translate thigh roots by -dz_pelv so feet stay dead-planted while upper body bobs vertically!
        set_bone_world_loc("leg_near_th", 0.0, 0.0, -dz_pelv)
        set_bone_world_loc("leg_far_th",  0.0, 0.0, -dz_pelv)
        set_bone_world_rot("leg_near_th", ry_deg=0.0)
        set_bone_world_rot("leg_near_sh", ry_deg=0.0)
        set_bone_world_rot("leg_far_th",  ry_deg=0.0)
        set_bone_world_rot("leg_far_sh",  ry_deg=0.0)
        return s0, s_lag1, s_lag2

    def pose_idle_unarmed(ph, f_i):
        s0, s_lag1, s_lag2 = apply_common_idle_physics(ph)
        set_bone_world_rot("arm_near_up", ry_deg=3.8 * s_lag1 * sign)
        set_bone_world_rot("arm_near_lo", ry_deg=-3.4 * s_lag2 * sign)
        set_bone_world_rot("arm_far_up",  ry_deg=-3.6 * s_lag1 * sign)
        set_bone_world_rot("arm_far_lo",  ry_deg=3.2 * s_lag2 * sign)
        set_bone_world_loc("scissor_pivot", 0.0, 2.0, -5.0)

    def pose_idle_armed(ph, f_i):
        s0, s_lag1, s_lag2 = apply_common_idle_physics(ph)
        set_bone_world_rot("arm_near_up", ry_deg=(12.0 + 2.2 * s_lag1) * sign)
        set_bone_world_rot("arm_near_lo", ry_deg=(24.0 + 2.6 * s_lag2) * sign)
        set_bone_world_rot("arm_far_up",  ry_deg=(-6.0 - 2.8 * s_lag1) * sign)
        set_bone_world_rot("arm_far_lo",  ry_deg=(-12.0 + 2.4 * s_lag2) * sign)

        # Gentle lagged shoulder-carry Giant Scissors breathing micro-sway!
        set_bone_world_loc("scissor_pivot", -0.20 * sign, 0.07, 1.15 + 0.014 * s_lag1)
        set_bone_world_rot(
            "scissor_pivot",
            rx_deg=24.0,
            ry_deg=(41.0 + 2.4 * s_lag2) * sign,
            rz_deg=14.0 * sign,
        )
        pb["scissor_blade_C"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb["scissor_blade_D"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    act_unarmed = make_action(f"Idle_Unarmed_16f_{vname}", pose_idle_unarmed)
    act_armed   = make_action(f"Idle_Armed_16f_{vname}",   pose_idle_armed)
    return arm_obj, act_unarmed, act_armed


def setup_camera(scene):
    cam_data = bpy.data.cameras.new("Cam_Ortho_240_Stay")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("Cam_Ortho_240_Stay", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.5, CAM_Z_CENTER)
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    scene.camera = cam_obj
    return cam_obj


def main():
    scene = reset_scene()
    setup_camera(scene)

    mat_steel    = make_solid_emit_mat("MAT_Scissor_SideSteel", (0.24, 0.26, 0.33, 1.0))
    mat_purp     = make_solid_emit_mat("MAT_Scissor_PivotPurple", (0.55, 0.36, 0.96, 1.0))
    mat_skin     = make_solid_emit_mat("MAT_OL_FistSkin", (0.98, 0.80, 0.72, 1.0))
    mat_skin_shd = make_solid_emit_mat("MAT_OL_FistSkinShd", (0.76, 0.54, 0.50, 1.0))
    mat_blade_c  = make_tex_mat("MAT_Scissor_Blade_C", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex.png"), interp="Linear")
    mat_blade_d  = make_tex_mat("MAT_Scissor_Blade_D", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex.png"), interp="Linear")
    pid_mats     = {k: make_solid_emit_mat(f"PID_{k}", rgba) for k, rgba in PART_ID_COLORS.items()}

    view_data = {}
    for vname in ("right", "left"):
        col = bpy.data.collections.new(f"OL_43Head_Stay16_{vname}")
        scene.collection.children.link(col)
        part_objs = {}
        for pname in PART_ORDER:
            obj_p = os.path.join(WORK_DIR, "meshes", vname, f"OL_43Head_{pname}.obj")
            if pname in ("Arm_Near", "Arm_Far"):
                tex_p = os.path.join(WORK_DIR, "parts", vname, f"{pname}_tex_3d_band.png")
            else:
                tex_p = os.path.join(WORK_DIR, "parts", vname, f"{pname}_tex_3d.png")
            mat = make_tex_mat(f"MAT_OL_{vname}_{pname}", tex_p, interp="Closest")
            obj = import_part_obj(obj_p, f"OL_{vname}_{pname}", col, [mat])
            obj["part_type"] = pname
            part_objs[pname] = obj

        flip = (vname == "left")
        sign = -1.0 if flip else 1.0
        wrist_xz = px_to_xz(262, 456, flip)
        fist_obj = create_gripping_fist(f"OL_{vname}_Hand_Fist_Near", col, wrist_xz, sign, mat_skin, mat_skin_shd)
        fist_obj["part_type"] = "Hand_Fist_Near"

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

    blend_path = os.path.join(WORK_DIR, "CH_OL_43Head_Stay16_v2.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("BLENDER_STAY16_SAVED:", blend_path)

    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    render_root = os.path.join(WORK_DIR, "renders_4x_stay240")
    for vname in ("right", "left"):
        col, arm_obj, part_objs, fist_obj, sc_objs, act_u, act_a = view_data[vname]
        for other_v, (ocol, *_) in view_data.items():
            ocol.hide_viewport = (other_v != vname)
            ocol.hide_render   = (other_v != vname)

        all_mesh_objs = list(part_objs.values()) + [fist_obj] + list(sc_objs.values())
        orig_mats = {o: list(o.data.materials) for o in all_mesh_objs}

        for mode_name, act, show_weapon in [
            ("stay_unarmed", act_u, False),
            ("stay_armed",   act_a, True),
        ]:
            arm_obj.animation_data.action = act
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

            for f_i in range(1, N_FRAMES + 1):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_col_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            for o in all_mesh_objs:
                pm = pid_mats[o["part_type"]]
                for slot_i in range(len(o.data.materials)):
                    o.data.materials[slot_i] = pm

            for f_i in range(1, N_FRAMES + 1):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_pid_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            for o, mlist in orig_mats.items():
                for slot_i, m in enumerate(mlist):
                    o.data.materials[slot_i] = m

            print(f"RENDER_4X_STAY16_OK: {mode_name}_{vname} ({N_FRAMES}f 240x240 Color + PartID)")


if __name__ == "__main__":
    main()
