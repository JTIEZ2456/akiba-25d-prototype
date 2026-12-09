"""
OL 4.3-Head Es-Style Side-Profile Run — Step 5F (Blender 5.3):
Implements the EXACT Green-V Arm + Red-Line (+19 deg) Shoulder-Carried Giant Scissors from user markup:
  1. Imports OL's exact STRAIGHT sleeve mesh (OL_43Head_Arm_Near.obj + white coat sleeve / black band / cuff)
     snapped cleanly to OL_RunSide's near shoulder + 2-layer 3D Clenched Gripping Fist (Hand_Fist_VCarry),
     bending cleanly into the exact Green-V (Shoulder -> Down-Back Elbow -42d -> Up-Back Forearm -132d!)
     with ZERO pre-bent elbow kink! (Unarmed Run keeps original Arm_Near_Side untouched!)
  2. Poses locked S1 (0.95x = 1.52m) Giant Scissors strictly along user's Red Line:
       - Asymmetrical handle loops extend behind her back/shoulder, gripped on the lower handle loop
         by her V-bent Near Fist!
       - Violet hex pivot rests ON her near shoulder / behind neck!
       - Closed tapered gunmetal/violet blades slant FORWARD-UP at +19..+21 deg above horizontal,
         protruding cleanly forward-up past her forehead/crown!
       - Authentic physical 3D perspective (rx=-16d, rz=+18d): handle in near fist (-0.10m) ->
         pivot on shoulder (+0.02m, behind Head_Side -0.155m) -> receding blade tip (+0.26m, in front of HairBack +0.48m)!
  3. Renders a 4-Panel 3D Multi-View Model Verification Sheet (Game Ortho + Front-3/4 Orbit + Back-3/4 Orbit + Top-Down)
     so BOTH 3D spatial contact & perspective are verified directly on the 3D model!
  4. Renders 4x supersampled Color + Part-ID passes (8f, Right & Left) for pixelization (v9)!
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

BASE_DIR = r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head"
SIDE_DIR = os.path.join(BASE_DIR, "run_side")
ART_DIR  = r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf"
with open(os.path.join(SIDE_DIR, "run_side_meta.json"), "r", encoding="utf-8") as f:
    META = json.load(f)

S = META["canvas"]
PX_TO_M = META["px_to_m"]
ORIG_X, ORIG_Y = META["origin_px"]

# STAY arm coordinates (840 canvas, 1.60/732 m/px) for exact shoulder snap!
STAY_S = 840.0
STAY_PX_TO_M = 1.60 / 732.0
STAY_FOOT_Y = 810.0

NATIVE_RUN = 240
SUPERSAMPLE = 4
RENDER_RES = NATIVE_RUN * SUPERSAMPLE
ORTHO_SCALE_240 = 1.60 * (NATIVE_RUN / 116.0)
CAM_Z_CENTER_240 = (ORTHO_SCALE_240 * 0.5) - (32.0 / 116.0) * 1.60

PART_ORDER = [
    "HairBack_Side", "Coat_Under_Side", "Coat_Outer_Side", "Arm_Far_Side",
    "Leg_Far_Side", "Leg_Near_Side", "Torso_Side", "Arm_Near_Side", "Head_Side"
]

PART_ID_COLORS = {
    "HairBack_Side":   (0.95, 0.15, 0.55, 1.0),
    "Coat_Under_Side": (0.60, 0.25, 0.95, 1.0),
    "Coat_Outer_Side": (0.95, 0.95, 0.85, 1.0),
    "Arm_Far_Side":    (0.15, 0.35, 0.95, 1.0),
    "Leg_Far_Side":    (0.55, 0.20, 0.85, 1.0),
    "Leg_Near_Side":   (0.15, 0.85, 0.50, 1.0),
    "Torso_Side":      (0.95, 0.60, 0.10, 1.0),
    "Arm_Near_Side":   (0.10, 0.80, 0.95, 1.0),
    "Arm_Near_VCarry": (0.10, 0.80, 0.95, 1.0),
    "Head_Side":       (0.95, 0.90, 0.20, 1.0),
    "Fist_Cap_Near":   (0.98, 0.72, 0.58, 1.0),
    "Scissor_Blade_C": (0.95, 0.20, 0.20, 1.0),
    "Scissor_Blade_D": (0.20, 0.95, 0.20, 1.0),
    "Scissor_Pivot":   (0.95, 0.20, 0.95, 1.0),
}

BASE_LEAN_EXTRA = 31.0

OL_ES_RUN_8F = [
    (0.025, -1.5,  +56.0, 10.0, "toe_reach",  -86.0,  4.0, "point_back",  -3.0, -5.0,  +4.0,  -3.0, -5.0,  +1.2,  -18.0, +16.0),
    (0.000, +1.5,  +34.0, 46.0, "flat",       -58.0, 84.0, "point_back",  +4.0, +7.0,  -4.0,  +4.0, +6.0,  -1.0,   -4.0,  +2.0),
    (0.000, +2.0,  -20.0, 28.0, "flat",       +38.0, 96.0, "lift",        +2.0, +4.0,  -6.0,  +2.0, +4.0,  -1.2,  +16.0, -22.0),
    (0.006, -1.0,  -66.0,  4.0, "tiptoe",     +60.0, 34.0, "lift",        -4.0, -6.0,  +2.0,  -4.0, -6.0,  +1.0,  +24.0, -30.0),

    (0.025, -1.5,  -86.0,  4.0, "point_back", +56.0, 10.0, "toe_reach",   -3.0, -5.0,  +4.0,  -3.0, -5.0,  +1.2,  +18.0, -24.0),
    (0.000, +1.5,  -58.0, 84.0, "point_back", +34.0, 46.0, "flat",        +4.0, +7.0,  -4.0,  +4.0, +6.0,  -1.0,   +4.0,  -6.0),
    (0.000, +2.0,  +38.0, 96.0, "lift",       -20.0, 28.0, "flat",        +2.0, +4.0,  -6.0,  +2.0, +4.0,  -1.2,  -14.0, +12.0),
    (0.006, -1.0,  +60.0, 34.0, "lift",       -66.0,  4.0, "tiptoe",      -4.0, -6.0,  +2.0,  -4.0, -6.0,  +1.0,  -22.0, +20.0),
]


def px_to_xz(x_px, y_px, flip_x=False):
    if flip_x:
        x_m = ((S - x_px) - (S - ORIG_X)) * PX_TO_M
    else:
        x_m = (x_px - ORIG_X) * PX_TO_M
    z_m = (ORIG_Y - y_px) * PX_TO_M
    return x_m, z_m


def stay_px_to_xz(x_px, y_px, flip_x=False):
    if flip_x:
        x_px = STAY_S - x_px
    return (x_px - STAY_S / 2.0) * STAY_PX_TO_M, (STAY_FOOT_Y - y_px) * STAY_PX_TO_M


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
        radius1=0.040, radius2=0.040, depth=0.044,
        matrix=Matrix.Rotation(math.radians(90), 4, "X")
    )
    for f in bm.faces:
        f.material_index = 1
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


def create_2layer_gripping_fist(name, col, wrist_xz, sign, mat_skin, mat_skin_shd):
    """2-layer 3D Clenched Gripping Fist (curled fingers front -Y=-0.138, palm back +Y=-0.055) wrapping handle bar!"""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    wx, wz = wrist_xz
    cx = wx - 0.026 * sign
    cz = wz - 0.026
    y_front = -0.140
    y_back  = -0.052

    ret_p = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_p["verts"]:
        v.co = Vector((cx + v.co.x * 0.042, y_back + v.co.y * 0.022, cz + v.co.z * 0.042))
        for f in v.link_faces:
            f.material_index = 1

    for fi, off_z in enumerate([-0.024, -0.008, +0.008, +0.024]):
        ret_f = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret_f["verts"]:
            v.co = Vector((
                cx - 0.010 * sign + v.co.x * 0.030,
                y_front + v.co.y * 0.019,
                cz + off_z + v.co.z * 0.013,
            ))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1

    ret_t = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_t["verts"]:
        v.co = Vector((
            cx + 0.016 * sign + v.co.x * 0.024,
            y_front - 0.008 + v.co.y * 0.016,
            cz + 0.026 + v.co.z * 0.017,
        ))
        for f in v.link_faces:
            f.material_index = 0

    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_skin)
    obj.data.materials.append(mat_skin_shd)
    return obj


def measure_rest_fwd_deg(bone, sign):
    v = bone.tail_local - bone.head_local
    return math.degrees(math.atan2(v.x * sign, -v.z))


def build_side_rig_vcarry(vname, col, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs):
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0

    arm_data = bpy.data.armatures.new(f"ARM_OL_RunSide_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_OL_RunSide_{vname}", arm_data)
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

    pelv_xz  = px_to_xz(550, 560, flip)
    chest_xz = px_to_xz(660, 435, flip)
    neck_xz  = px_to_xz(700, 385, flip)
    head_top = px_to_xz(735, 216, flip)

    hair_h = px_to_xz(635, 305, flip)
    hair_m = px_to_xz(525, 315, flip)
    hair_t = px_to_xz(420, 330, flip)

    coat_o_h = px_to_xz(500, 465, flip)
    coat_o_m = px_to_xz(355, 475, flip)
    coat_o_t = px_to_xz(205, 515, flip)

    coat_u_h = px_to_xz(515, 580, flip)
    coat_u_t = px_to_xz(435, 710, flip)

    sh_n_xz = px_to_xz(605, 385, flip)
    el_n_xz = px_to_xz(505, 415, flip)
    ha_n_xz = px_to_xz(545, 470, flip)

    sh_f_xz = px_to_xz(715, 440, flip)
    el_f_xz = px_to_xz(755, 515, flip)
    ha_f_xz = px_to_xz(812, 470, flip)

    # Exact shifted STAY straight-arm pivots snapped onto sh_n_xz!
    sh_st = stay_px_to_xz(345, 305, flip)
    el_st = stay_px_to_xz(295, 395, flip)
    wr_st = stay_px_to_xz(262, 456, flip)
    arm_dx = sh_n_xz[0] - sh_st[0]
    arm_dz = sh_n_xz[1] - sh_st[1]
    sh_v_xz = sh_n_xz
    el_v_xz = (el_st[0] + arm_dx, el_st[1] + arm_dz)
    wr_v_xz = (wr_st[0] + arm_dx, wr_st[1] + arm_dz)

    hip_xz = px_to_xz(555, 565, flip)
    kn_xz  = px_to_xz(655, 650, flip)
    an_xz  = px_to_xz(762, 804, flip)
    ft_xz  = px_to_xz(828, 842, flip)

    add_bone("root",   (0.0, 0.0), (0.0, 0.15), 0.0)
    add_bone("pelvis", pelv_xz, chest_xz, -0.06, "root")
    add_bone("chest",  chest_xz, neck_xz, -0.06, "pelvis")
    add_bone("head",   neck_xz, head_top, -0.155, "chest", inherit_scale="NONE")

    add_bone("hair_mid", hair_h, hair_m, 0.125, "head")
    add_bone("hair_tip", hair_m, hair_t, 0.125, "hair_mid")

    add_bone("coat_o_mid", coat_o_h, coat_o_m, 0.085, "pelvis")
    add_bone("coat_o_tip", coat_o_m, coat_o_t, 0.085, "coat_o_mid")
    add_bone("coat_under", coat_u_h, coat_u_t, 0.100, "pelvis")

    # Original running arm (for Unarmed Run)
    add_bone("arm_near_up", sh_n_xz, el_n_xz, -0.088, "chest")
    add_bone("arm_near_lo", el_n_xz, ha_n_xz, -0.088, "arm_near_up")

    # Straight V-bend arm (for Armed Run exact Green-V shoulder carry!)
    add_bone("arm_v_up", sh_v_xz, el_v_xz, -0.095, "chest")
    add_bone("arm_v_lo", el_v_xz, wr_v_xz, -0.095, "arm_v_up")

    add_bone("arm_far_up",  sh_f_xz, el_f_xz,  0.048, "chest")
    add_bone("arm_far_lo",  el_f_xz, ha_f_xz,  0.048, "arm_far_up")

    add_bone("leg_near_th", hip_xz, kn_xz, -0.025, "pelvis")
    add_bone("leg_near_sh", kn_xz,  an_xz, -0.025, "leg_near_th")
    add_bone("foot_near",   an_xz,  ft_xz, -0.025, "leg_near_sh")

    add_bone("leg_far_th",  hip_xz, kn_xz,  0.025, "pelvis")
    add_bone("leg_far_sh",  kn_xz,  an_xz,  0.025, "leg_far_th")
    add_bone("foot_far",    an_xz,  ft_xz,  0.025, "leg_far_sh")

    add_bone("scissor_pivot",   (0.0, 0.0), (0.0, 0.35), 0.0, "root", inherit_scale="NONE")
    add_bone("scissor_blade_C", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")
    add_bone("scissor_blade_D", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")

    bpy.ops.object.mode_set(mode="OBJECT")

    def bind_single(obj, bname):
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_axis_gradient(obj, b_root, b_tip, p_root_xz, p_tip_xz, mid_split=None, band=0.055):
        vg_r = obj.vertex_groups.new(name=b_root)
        vg_t = obj.vertex_groups.new(name=b_tip)
        p0 = Vector((p_root_xz[0], p_root_xz[1]))
        dv = Vector((p_tip_xz[0] - p_root_xz[0], p_tip_xz[1] - p_root_xz[1]))
        L = max(1e-5, dv.length)
        u = dv / L
        for v in obj.data.vertices:
            s = (Vector((v.co.x, v.co.z)) - p0).dot(u)
            if mid_split is not None:
                s_mid = (Vector((mid_split[0], mid_split[1])) - p0).dot(u)
                t = max(0.0, min(1.0, (s - (s_mid - band)) / (2.0 * band)))
            else:
                t = max(0.0, min(1.0, s / L))
            w_t = t * t * (3.0 - 2.0 * t)
            vg_r.add([v.index], 1.0 - w_t, "REPLACE")
            vg_t.add([v.index], w_t, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_leg_along_axis(obj, b_th, b_sh, b_ft):
        vg_th = obj.vertex_groups.new(name=b_th)
        vg_sh = obj.vertex_groups.new(name=b_sh)
        vg_ft = obj.vertex_groups.new(name=b_ft)
        p_h = Vector((hip_xz[0], hip_xz[1]))
        p_k = Vector((kn_xz[0],  kn_xz[1]))
        p_a = Vector((an_xz[0],  an_xz[1]))
        u_leg = (p_a - p_h).normalized()
        s_k = (p_k - p_h).dot(u_leg)
        s_a = (p_a - p_h).dot(u_leg)
        for v in obj.data.vertices:
            s = (Vector((v.co.x, v.co.z)) - p_h).dot(u_leg)
            if s <= s_k - 0.06:
                vg_th.add([v.index], 1.0, "REPLACE")
            elif s <= s_k + 0.06:
                t = (s - (s_k - 0.06)) / 0.12
                w = t * t * (3.0 - 2.0 * t)
                vg_th.add([v.index], 1.0 - w, "REPLACE")
                vg_sh.add([v.index], w, "REPLACE")
            elif s <= s_a - 0.03:
                vg_sh.add([v.index], 1.0, "REPLACE")
            elif s <= s_a + 0.03:
                t = (s - (s_a - 0.03)) / 0.06
                w = t * t * (3.0 - 2.0 * t)
                vg_sh.add([v.index], 1.0 - w, "REPLACE")
                vg_ft.add([v.index], w, "REPLACE")
            else:
                vg_ft.add([v.index], 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_single(part_objs["Head_Side"], "head")
    bind_axis_gradient(part_objs["HairBack_Side"], "hair_mid", "hair_tip", hair_h, hair_t)
    bind_axis_gradient(part_objs["Coat_Outer_Side"], "coat_o_mid", "coat_o_tip", coat_o_h, coat_o_t)
    bind_single(part_objs["Coat_Under_Side"], "coat_under")
    bind_single(part_objs["Torso_Side"], "pelvis")
    bind_axis_gradient(part_objs["Arm_Near_Side"], "arm_near_up", "arm_near_lo", sh_n_xz, ha_n_xz)
    # Crisp Dual-Quat elbow bend on straight Arm_Near_VCarry centered cleanly at el_v_xz!
    bind_axis_gradient(arm_vcarry_obj, "arm_v_up", "arm_v_lo", sh_v_xz, wr_v_xz, mid_split=el_v_xz, band=0.055)
    bind_single(fist_vcarry_obj, "arm_v_lo")
    bind_axis_gradient(part_objs["Arm_Far_Side"],  "arm_far_up",  "arm_far_lo",  sh_f_xz, ha_f_xz)
    bind_leg_along_axis(part_objs["Leg_Near_Side"], "leg_near_th", "leg_near_sh", "foot_near")
    bind_leg_along_axis(part_objs["Leg_Far_Side"],  "leg_far_th",  "leg_far_sh",  "foot_far")

    bind_single(sc_objs["Scissor_Blade_C"], "scissor_blade_C")
    bind_single(sc_objs["Scissor_Blade_D"], "scissor_blade_D")
    bind_single(sc_objs["Scissor_Pivot"],   "scissor_pivot")

    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "QUATERNION"

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            b.scale = (1.0, 1.0, 1.0)

    def set_world_rot(bname, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
        p = pb[bname]
        R_w = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
        B = p.bone.matrix_local.to_3x3()
        p.rotation_quaternion = (B.inverted() @ R_w @ B).to_quaternion()

    def set_world_loc(bname, dx=0.0, dy=0.0, dz=0.0):
        p = pb[bname]
        B = p.bone.matrix_local.to_3x3()
        p.location = B.inverted() @ Vector((dx, dy, dz))

    def set_root_child_world_deform(bname, world_pos, world_rot_mat3):
        p = pb[bname]
        m_rest = p.bone.matrix_local
        m_des = Matrix.Translation(world_pos) @ world_rot_mat3.to_4x4()
        m_basis = m_rest.inverted() @ (m_des @ m_rest)
        loc, rot, _ = m_basis.decompose()
        p.location = loc
        p.rotation_quaternion = rot
        p.scale = (1.0, 1.0, 1.0)

    def key_all(frame):
        for b in pb:
            b.keyframe_insert("location", frame=frame)
            b.keyframe_insert("rotation_quaternion", frame=frame)
            b.keyframe_insert("scale", frame=frame)

    rest_th   = measure_rest_fwd_deg(pb["leg_near_th"].bone, sign)
    rest_sh   = measure_rest_fwd_deg(pb["leg_near_sh"].bone, sign)
    rest_ft   = measure_rest_fwd_deg(pb["foot_near"].bone, sign)
    rest_v_up = measure_rest_fwd_deg(pb["arm_v_up"].bone, sign)
    rest_v_lo = measure_rest_fwd_deg(pb["arm_v_lo"].bone, sign)

    # Exact center of 2-layer 3D Clenched Gripping Fist slot!
    f_xs = [v.co.x for v in fist_vcarry_obj.data.vertices]
    f_ys = [v.co.y for v in fist_vcarry_obj.data.vertices]
    f_zs = [v.co.z for v in fist_vcarry_obj.data.vertices]
    FIST_V_CTR = Vector((0.5 * (min(f_xs) + max(f_xs)), 0.5 * (min(f_ys) + max(f_ys)), 0.5 * (min(f_zs) + max(f_zs))))

    def foot_ry(th_fwd, kn_flex, fm):
        shin_fwd = th_fwd - kn_flex
        if fm == "flat":
            tgt = -shin_fwd + 48.0
        elif fm == "toe_reach":
            tgt = -shin_fwd + 32.0
        elif fm == "tiptoe":
            tgt = -shin_fwd + 18.0
        elif fm == "point_back":
            tgt = +8.0
        else:
            tgt = +12.0
        return -(tgt - (rest_ft - rest_sh)) * sign

    def build_action(act_name, armed):
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        if arm_obj.animation_data is None:
            arm_obj.animation_data_create()
        arm_obj.animation_data.action = act

        for f_i in range(1, 9):
            row = OL_ES_RUN_8F[f_i - 1]
            (air_z, t_bob,
             th_n, kn_n, fm_n, th_f, kn_f, fm_f,
             cm_d, ct_d, cu_d, hm_d, ht_d,
             sc_bob, arm_n_u, arm_f_u) = row

            reset_pose()

            # 1) Exact Es ~71 deg horizontal spine + rigid 0.00 deg Head!
            p_lean = BASE_LEAN_EXTRA + t_bob
            set_world_rot("pelvis", ry_deg=p_lean * sign)
            set_world_rot("head",   ry_deg=-p_lean * sign)
            set_world_loc("head",   dx=-0.025 * sign, dy=0.0, dz=-0.015)

            # 2) Exact 8-Frame Es 142 deg Scissor Stride
            set_world_rot("leg_near_th", ry_deg=(rest_th - p_lean - th_n) * sign)
            set_world_rot("leg_near_sh", ry_deg=((rest_sh - rest_th) + kn_n) * sign)
            set_world_rot("foot_near",   ry_deg=foot_ry(th_n, kn_n, fm_n))

            set_world_rot("leg_far_th",  ry_deg=(rest_th - p_lean - th_f) * sign)
            set_world_rot("leg_far_sh",  ry_deg=((rest_sh - rest_th) + kn_f) * sign)
            set_world_rot("foot_far",    ry_deg=foot_ry(th_f, kn_f, fm_f))

            # 3) Exact Ground-Lock + 4px Flat Head Rail
            x_shift = 0.08 * sign
            set_world_loc("pelvis", dx=x_shift, dy=0.0, dz=0.0)
            bpy.context.view_layer.update()

            cand_zs = []
            if fm_n in ("flat", "tiptoe", "toe_reach"):
                cand_zs.append(min(pb["foot_near"].tail.z, pb["foot_near"].head.z - 0.04))
            if fm_f in ("flat", "tiptoe", "toe_reach"):
                cand_zs.append(min(pb["foot_far"].tail.z, pb["foot_far"].head.z - 0.04))
            if not cand_zs:
                cand_zs = [pb["foot_near"].tail.z, pb["foot_far"].tail.z]
            dz_g = (0.015 + air_z) - min(cand_zs)
            dz_g = max(-0.075, min(-0.025, dz_g))
            set_world_loc("pelvis", dx=x_shift, dy=0.0, dz=dz_g)

            # 4) Flowing Horizontal Coat & Hair
            set_world_rot("coat_o_mid", ry_deg=(-28.0 + cm_d) * sign)
            set_world_rot("coat_o_tip", ry_deg=ct_d * sign)
            set_world_rot("coat_under", ry_deg=(-18.0 + cu_d) * sign)
            set_world_rot("hair_mid",   ry_deg=hm_d * sign)
            set_world_rot("hair_tip",   ry_deg=ht_d * sign)

            # 5) Arms:
            #    - Armed: EXACT USER GREEN-V ARM!
            #        * Upper arm points DOWN-BACK (-42 deg from straight down -> bottom tip of green V!)
            #        * Forearm bends UP-BACK (-135 deg from straight down -> crisp ~93 deg V up to green fist circle!)
            #        * Far arm pumps 100% empty-handed in crisp sprint sync!
            if armed:
                ua_tgt = -40.0 + sc_bob * 0.7      # Down-back stroke of green V!
                fa_tgt = -132.0 + sc_bob * 0.5     # Up-back stroke of green V!
                # World fwd angle = rest - parent_rot - ry -> ry = (rest - parent_rot - tgt) * sign
                ry_v_up = (rest_v_up - p_lean - ua_tgt) * sign
                # Relative elbow bend from straight rest: (rest_v_lo - rest_v_up) - (fa_tgt - ua_tgt)
                ry_v_lo = ((rest_v_lo - rest_v_up) - (fa_tgt - ua_tgt)) * sign
                set_world_rot("arm_v_up", ry_deg=ry_v_up)
                set_world_rot("arm_v_lo", ry_deg=ry_v_lo)
                set_world_rot("arm_far_up", ry_deg=(-18.0 + arm_f_u * 1.15) * sign)
                set_world_rot("arm_far_lo", ry_deg=(+6.0) * sign)
            else:
                set_world_rot("arm_near_up", ry_deg=(-22.0 + arm_n_u) * sign)
                set_world_rot("arm_near_lo", ry_deg=(-8.0) * sign)
                set_world_rot("arm_far_up",  ry_deg=(-18.0 + arm_f_u * 1.15) * sign)
                set_world_rot("arm_far_lo",  ry_deg=(+6.0) * sign)

            # 6) Locked S1 Giant Scissors — EXACT USER RED LINE (+19.5 deg above horiz, handles behind back,
            #    pivot at shoulder/neck, tapered blade protruding forward-up past forehead + verified 3D perspective!)
            bpy.context.view_layer.update()
            if armed:
                m_v = pb["arm_v_lo"].matrix @ pb["arm_v_lo"].bone.matrix_local.inverted()
                p_fist_v = m_v @ FIST_V_CTR
                # User's measured red line = ~+18..+21 deg above horizontal!
                ang_fwd_up = 19.5 + sc_bob * 1.0
                ry_sc = +(90.0 - ang_fwd_up) * sign
                # Clean physical 3D perspective:
                #   rx = -16 deg (recedes blade smoothly from near fist Y=-0.095 -> shoulder Y=+0.02 -> tip Y=+0.28,
                #                 strictly BEHIND Head_Side -0.155 and IN FRONT OF HairBack +0.48!)
                #   rz = +16 deg * sign (subtle realistic 3/4 oblique bevel thickness without warping handle loops!)
                R_sc = Euler((
                    math.radians(-16.0),
                    math.radians(ry_sc),
                    math.radians(+16.0 * sign),
                ), "XYZ").to_matrix()
                u_blade = R_sc @ Vector((0.0, 0.0, 1.0))
                u_perp  = R_sc @ Vector((1.0, 0.0, 0.0))  # Lateral handle loop offset (perpendicular to shaft!)
                # Near Fist grips the LOWER asymmetrical handle bar (local z = -0.34m below pivot, offset -0.07m down)!
                # So the two red handle loops extend cleanly BEHIND her back, hex pivot rests RIGHT ON HER SHOULDER,
                # and the closed blade shoots diagonally FORWARD-UP (+19.5d) protruding past her forehead!
                pivot_pos = Vector((
                    p_fist_v.x + u_blade.x * 0.36 - u_perp.x * 0.06 * sign,
                    -0.095     + u_blade.y * 0.36,
                    p_fist_v.z + u_blade.z * 0.36 - u_perp.z * 0.06 * sign,
                ))
                set_root_child_world_deform("scissor_pivot", pivot_pos, R_sc)
                pb["scissor_blade_C"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb["scissor_blade_D"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

                if f_i == 1:
                    bpy.context.view_layer.update()
                    sh_w = pb["arm_v_up"].head
                    el_w = pb["arm_v_up"].tail
                    fa_w = pb["arm_v_lo"].tail
                    ua_meas = math.degrees(math.atan2((el_w.x - sh_w.x) * sign, -(el_w.z - sh_w.z)))
                    fa_meas = math.degrees(math.atan2((fa_w.x - el_w.x) * sign, -(fa_w.z - el_w.z)))
                    tip_pos = pivot_pos + u_blade * 0.85
                    hd_top = pb["head"].tail
                    print(f"[QA_V9_GATE {vname} f01] V_arm=(ua={ua_meas:+.1f}d, fa={fa_meas:+.1f}d) | "
                          f"red_blade=+{ang_fwd_up:.1f}d (rx=-16d, rz=+16d) | "
                          f"fist=({p_fist_v.x:+.3f},{p_fist_v.y:+.3f},{p_fist_v.z:+.3f}) "
                          f"piv=({pivot_pos.x:+.3f},{pivot_pos.y:+.3f},{pivot_pos.z:+.3f}) "
                          f"tip=({tip_pos.x:+.3f},{tip_pos.y:+.3f},{tip_pos.z:+.3f}) head_top=({hd_top.x:+.3f},{hd_top.z:+.3f})")
            else:
                set_world_loc("scissor_pivot", 0.0, 2.0, -5.0)

            key_all(f_i)

        return act

    act_armed   = build_action(f"Run_Es_Armed_{vname}",   armed=True)
    act_unarmed = build_action(f"Run_Es_Unarmed_{vname}", armed=False)
    return arm_obj, act_armed, act_unarmed


def setup_camera(scene):
    cam_data = bpy.data.cameras.new("Cam_Ortho_240_EsRun")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE_240
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("Cam_Ortho_240_EsRun", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.5, CAM_Z_CENTER_240)
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    scene.camera = cam_obj
    return cam_obj


def render_3d_multiview_verification(scene, cam_ortho, target_center):
    """Render 4-angle 3D verification views (Game Ortho + Front-3/4 Orbit + Back-3/4 Orbit + Top-Down) on f01!"""
    out_dir = os.path.join(SIDE_DIR, "verify_3d")
    os.makedirs(out_dir, exist_ok=True)
    scene.frame_set(1)
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512

    # View 1: Game Ortho Camera
    scene.camera = cam_ortho
    scene.render.filepath = os.path.join(out_dir, "view1_ortho.png")
    bpy.ops.render.render(write_still=True)

    # Create Perspective Orbit Camera aimed cleanly at target_center
    p_data = bpy.data.cameras.new("Cam_3D_Verify")
    p_data.type = "PERSP"
    p_data.lens = 50.0
    p_cam = bpy.data.objects.new("Cam_3D_Verify", p_data)
    scene.collection.objects.link(p_cam)
    scene.camera = p_cam

    def aim_and_render(fname, cam_loc):
        p_cam.location = Vector(cam_loc)
        direction = Vector(target_center) - p_cam.location
        p_cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True)

    cx, cy, cz = target_center
    aim_and_render("view2_front34.png", (cx + 1.85, cy - 2.35, cz + 0.75))  # Front-3/4 Orbit (shows blade behind head & 3D bevel!)
    aim_and_render("view3_back34.png",  (cx - 1.95, cy - 2.25, cz + 0.65))  # Rear-3/4 Orbit (shows Green-V arm gripping handle!)
    aim_and_render("view4_topdown.png", (cx + 0.05, cy - 0.55, cz + 3.10))  # Top-Down Depth Check (shows exact Y-layer corridor!)

    scene.camera = cam_ortho
    bpy.data.objects.remove(p_cam, do_unlink=True)
    bpy.data.cameras.remove(p_data, do_unlink=True)


def main():
    scene = reset_scene()
    cam_ortho = setup_camera(scene)

    mat_steel = make_solid_emit_mat("MAT_Scissor_SideSteel", (0.24, 0.26, 0.33, 1.0))
    mat_purp  = make_solid_emit_mat("MAT_Scissor_PivotPurple", (0.55, 0.36, 0.96, 1.0))
    mat_skin     = make_solid_emit_mat("MAT_OL_FistSkin", (0.98, 0.80, 0.72, 1.0))
    mat_skin_shd = make_solid_emit_mat("MAT_OL_FistSkinShd", (0.76, 0.54, 0.50, 1.0))
    mat_blade_c = make_tex_mat("MAT_Scissor_Blade_C", os.path.join(BASE_DIR, "scissors", "Scissor_Blade_C_tex.png"), interp="Linear")
    mat_blade_d = make_tex_mat("MAT_Scissor_Blade_D", os.path.join(BASE_DIR, "scissors", "Scissor_Blade_D_tex.png"), interp="Linear")
    pid_mats = {k: make_solid_emit_mat(f"PID_{k}", rgba) for k, rgba in PART_ID_COLORS.items()}

    view_data = {}
    for vname in ("right", "left"):
        flip = (vname == "left")
        sign = -1.0 if flip else 1.0
        col = bpy.data.collections.new(f"OL_RunSide_{vname}")
        scene.collection.children.link(col)
        part_objs = {}
        for pname in PART_ORDER:
            obj_p = os.path.join(SIDE_DIR, "meshes", vname, f"OL_RunSide_{pname}.obj")
            tex_p = os.path.join(SIDE_DIR, "parts", vname, f"{pname}_tex_3d.png")
            mat = make_tex_mat(f"MAT_Side_{vname}_{pname}", tex_p, interp="Closest")
            obj = import_part_obj(obj_p, f"OL_Side_{vname}_{pname}", col, [mat])
            obj["part_type"] = pname
            if pname == "HairBack_Side":
                obj.location.y += 0.38
            part_objs[pname] = obj

        # Import STRAIGHT OL_43Head_Arm_Near.obj (from STAY) and snap its shoulder cleanly to OL_RunSide's near shoulder!
        sh_n_xz = px_to_xz(605, 385, flip)
        sh_st   = stay_px_to_xz(345, 305, flip)
        wr_st   = stay_px_to_xz(262, 456, flip)
        arm_dx = sh_n_xz[0] - sh_st[0]
        arm_dz = sh_n_xz[1] - sh_st[1]
        wr_v_xz = (wr_st[0] + arm_dx, wr_st[1] + arm_dz)

        mat_v_arm = make_tex_mat(f"MAT_VCarryArm_{vname}", os.path.join(BASE_DIR, "parts", vname, "Arm_Near_tex_3d.png"), interp="Closest")
        arm_vcarry_obj = import_part_obj(
            os.path.join(BASE_DIR, "meshes", vname, "OL_43Head_Arm_Near.obj"),
            f"OL_Side_{vname}_Arm_Near_VCarry", col, [mat_v_arm]
        )
        # Bake shoulder snap directly into mesh vertices so bone rest space matches 100%!
        for v in arm_vcarry_obj.data.vertices:
            v.co.x += arm_dx
            v.co.y += 0.015  # Place cleanly at Y ~ -0.095 (matches scissor grip slot!)
            v.co.z += arm_dz
        arm_vcarry_obj.data.update()
        arm_vcarry_obj["part_type"] = "Arm_Near_VCarry"

        # 2-layer 3D Clenched Gripping Fist at wrist of straight V-carry arm!
        fist_vcarry_obj = create_2layer_gripping_fist(
            f"OL_Side_{vname}_Fist_VCarry", col, wr_v_xz, sign, mat_skin, mat_skin_shd
        )
        fist_vcarry_obj["part_type"] = "Fist_Cap_Near"

        sc_objs = {}
        sc_objs["Scissor_Blade_C"] = import_part_obj(
            os.path.join(BASE_DIR, "meshes", "scissors", "Scissor_Blade_C.obj"),
            f"OL_Side_{vname}_Scissor_Blade_C", col, [mat_blade_c, mat_steel]
        )
        sc_objs["Scissor_Blade_C"]["part_type"] = "Scissor_Blade_C"

        sc_objs["Scissor_Blade_D"] = import_part_obj(
            os.path.join(BASE_DIR, "meshes", "scissors", "Scissor_Blade_D.obj"),
            f"OL_Side_{vname}_Scissor_Blade_D", col, [mat_blade_d, mat_steel]
        )
        sc_objs["Scissor_Blade_D"]["part_type"] = "Scissor_Blade_D"

        sc_objs["Scissor_Pivot"] = create_hex_pivot_cap(f"OL_Side_{vname}_Scissor_Pivot", col, mat_steel, mat_purp)
        sc_objs["Scissor_Pivot"]["part_type"] = "Scissor_Pivot"

        arm_obj, act_a, act_u = build_side_rig_vcarry(vname, col, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs)
        view_data[vname] = (col, arm_obj, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs, act_a, act_u)

    blend_path = os.path.join(SIDE_DIR, "CH_OL_43Head_RunSide_v2_vcarry.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("BLENDER_RUNSIDE_VCARRY_SAVED:", blend_path)

    # 1) Render 4-angle 3D Multi-View Model Verification on RIGHT Armed f01!
    for other_v, (ocol, *_) in view_data.items():
        ocol.hide_viewport = (other_v != "right")
        ocol.hide_render   = (other_v != "right")
    col_r, arm_r, parts_r, av_r, fv_r, sc_r, act_ar, _ = view_data["right"]
    arm_r.animation_data.action = act_ar
    parts_r["Arm_Near_Side"].hide_viewport = True
    parts_r["Arm_Near_Side"].hide_render   = True
    av_r.hide_viewport = False
    av_r.hide_render   = False
    fv_r.hide_viewport = False
    fv_r.hide_render   = False
    for o in sc_r.values():
        o.hide_viewport = False
        o.hide_render   = False
    render_3d_multiview_verification(scene, cam_ortho, (0.15, 0.05, 0.85))
    print("VERIFY_3D_VIEWS_OK")

    # 2) Render 4x Supersampled (960x960 -> 240x240) Color + Part-ID Passes (8f, Right & Left)
    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    render_root = os.path.join(SIDE_DIR, "renders_4x")
    for vname in ("right", "left"):
        col, arm_obj, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs, act_a, act_u = view_data[vname]
        for other_v, (ocol, *_) in view_data.items():
            ocol.hide_viewport = (other_v != vname)
            ocol.hide_render   = (other_v != vname)

        all_mesh_objs = list(part_objs.values()) + [arm_vcarry_obj, fist_vcarry_obj] + list(sc_objs.values())
        orig_mats = {o: list(o.data.materials) for o in all_mesh_objs}

        for mode_name, act, show_weapon in [
            ("run_es_armed",   act_a, True),
            ("run_es_unarmed", act_u, False),
        ]:
            arm_obj.animation_data.action = act
            # Armed uses crisp straight Green-V arm + 2-layer fist; Unarmed keeps native Arm_Near_Side!
            part_objs["Arm_Near_Side"].hide_viewport = show_weapon
            part_objs["Arm_Near_Side"].hide_render   = show_weapon
            arm_vcarry_obj.hide_viewport  = not show_weapon
            arm_vcarry_obj.hide_render    = not show_weapon
            fist_vcarry_obj.hide_viewport = not show_weapon
            fist_vcarry_obj.hide_render   = not show_weapon
            for o in sc_objs.values():
                o.hide_viewport = not show_weapon
                o.hide_render   = not show_weapon

            out_col_dir = os.path.join(render_root, f"{mode_name}_{vname}", "color")
            out_pid_dir = os.path.join(render_root, f"{mode_name}_{vname}", "partid")
            os.makedirs(out_col_dir, exist_ok=True)
            os.makedirs(out_pid_dir, exist_ok=True)

            for f_i in range(1, 9):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_col_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            for o in all_mesh_objs:
                pm = pid_mats[o["part_type"]]
                for slot_i in range(len(o.data.materials)):
                    o.data.materials[slot_i] = pm

            for f_i in range(1, 9):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_pid_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            for o, mlist in orig_mats.items():
                for slot_i, m in enumerate(mlist):
                    o.data.materials[slot_i] = m

            print(f"RENDER_4X_VCARRY_OK: {mode_name}_{vname} (8f Color + PartID)")


if __name__ == "__main__":
    main()
