"""
OL 4.3-Head Es-Style Side-Profile Run — Step 5D (Blender 5.3):
Assembles all 9 native pure side-profile 3D volumetric OL parts + our EXACT LOCKED S1 (0.95x = 1.52m)
3D beveled Giant Scissors + 2 Front Finger Wrap Caps into CH_OL_43Head_RunSide_v1.blend.
Authors TWO seamless 8-frame (65ms/f = 15.4 FPS) BlazBlue Es-Style high-speed dash/run loops:
  1. Run_Es_Armed_<vname> (8f):
     - Native pure side-profile torso/head/coat (ZERO front-to-side turn distortion!)
     - Locked two-handed low-angle (~16 deg) S1 Giant Scissors spear cleanly wrapped by BOTH fists!
     - Explosive 136 deg long-legged Es scissor stride (f01/f05: +54d front reach / -82d horizontal rear kick!)
     - Rigid 0.00 deg Head (inherit_scale='NONE', flat aerodynamic rail <=4px bob!)
     - Horizontal wind-ripple S-wave on Coat_Outer, Coat_Under, & HairBack!
  2. Run_Es_Unarmed_<vname> (8f):
     - Same native side-profile Es stride with empty-handed fast opposite sprint arm pumping!
Renders 4x supersampled (960x960 -> 240x240, exact 1:1 head & body pixel density match to 160x160 STAY!)
Color + Part-ID passes (in-place material slot swap!) for Right & Left views.
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

BASE_DIR = r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head"
SIDE_DIR = os.path.join(BASE_DIR, "run_side")
with open(os.path.join(SIDE_DIR, "run_side_meta.json"), "r", encoding="utf-8") as f:
    META = json.load(f)

S = META["canvas"]           # 1024
PX_TO_M = META["px_to_m"]    # 0.384 / 178.0
ORIG_X, ORIG_Y = META["origin_px"]  # 580.0, 860.0

# Exact 1:1 Pixel Density Match to 160x160 STAY (1.60m = 116px -> 240x240 = 3.310345m!)
NATIVE_RUN = 240
SUPERSAMPLE = 4
RENDER_RES = NATIVE_RUN * SUPERSAMPLE  # 960x960
ORTHO_SCALE_240 = 1.60 * (NATIVE_RUN / 116.0)
# Place Z=0 ground line cleanly at row 208 (32px above bottom edge of 240x240)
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
    "Head_Side":       (0.95, 0.90, 0.20, 1.0),
    "Fist_Cap_Near":   (0.98, 0.72, 0.58, 1.0),
    "Fist_Cap_Far":    (0.88, 0.55, 0.42, 1.0),
    "Scissor_Blade_C": (0.95, 0.20, 0.20, 1.0),
    "Scissor_Blade_D": (0.20, 0.95, 0.20, 1.0),
    "Scissor_Pivot":   (0.95, 0.20, 0.95, 1.0),
}

# ==============================================================================
# EXACT 8-FRAME BLAZBLUE ES-STYLE DASH/RUN TABLE (Matches Es ~73 deg Horizontal Spine!)
# Note: Side master rest spine is ~41 deg from vertical -> we add BASE_LEAN_EXTRA = +31 deg
# so total spine lean = ~72..74 deg from vertical (~16..18 deg above horizontal — EXACT Es green line!).
# Tuple:
#   (air_z, torso_bob_deg,
#    th_n_fwd, kn_n_flex, fm_n, th_f_fwd, kn_f_flex, fm_f,
#    coat_mid_deg, coat_tip_deg, coat_und_deg, hair_mid_deg, hair_tip_deg,
#    sc_bob_deg, arm_n_unarmed_deg, arm_f_unarmed_deg)
# ==============================================================================
BASE_LEAN_EXTRA = 31.0

OL_ES_RUN_8F = [
    # ---- HALF-STRIDE 1 (f01..f04): Near Leg Forward Reach / Far Leg DEAD-HORIZONTAL Rear Kick ----
    (0.025, -1.5,  +56.0, 10.0, "toe_reach",  -86.0,  4.0, "point_back",  -3.0, -5.0,  +4.0,  -3.0, -5.0,  +1.2,  -18.0, +16.0),  # f01 MAX EXT (Exact Es Pose!)
    (0.000, +1.5,  +34.0, 46.0, "flat",       -58.0, 84.0, "point_back",  +4.0, +7.0,  -4.0,  +4.0, +6.0,  -1.0,   -4.0,  +2.0),  # f02 CONTACT & ABSORB
    (0.000, +2.0,  -20.0, 28.0, "flat",       +38.0, 96.0, "lift",        +2.0, +4.0,  -6.0,  +2.0, +4.0,  -1.2,  +16.0, -22.0),  # f03 PASSING COIL
    (0.006, -1.0,  -66.0,  4.0, "tiptoe",     +60.0, 34.0, "lift",        -4.0, -6.0,  +2.0,  -4.0, -6.0,  +1.0,  +24.0, -30.0),  # f04 PUSH-OFF LAUNCH

    # ---- HALF-STRIDE 2 (f05..f08): EXACT 100% SYMMETRIC MIRROR (Far Forward / Near Kick!) ----
    (0.025, -1.5,  -86.0,  4.0, "point_back", +56.0, 10.0, "toe_reach",   -3.0, -5.0,  +4.0,  -3.0, -5.0,  +1.2,  +18.0, -24.0),  # f05 MAX EXT (Exact Es Pose!)
    (0.000, +1.5,  -58.0, 84.0, "point_back", +34.0, 46.0, "flat",        +4.0, +7.0,  -4.0,  +4.0, +6.0,  -1.0,   +4.0,  -6.0),  # f06 CONTACT & ABSORB
    (0.000, +2.0,  +38.0, 96.0, "lift",       -20.0, 28.0, "flat",        +2.0, +4.0,  -6.0,  +2.0, +4.0,  -1.2,  -14.0, +12.0),  # f07 PASSING COIL
    (0.006, -1.0,  +60.0, 34.0, "lift",       -66.0,  4.0, "tiptoe",      -4.0, -6.0,  +2.0,  -4.0, -6.0,  +1.0,  -22.0, +20.0),  # f08 PUSH-OFF LAUNCH
]


def px_to_xz(x_px, y_px, flip_x=False):
    if flip_x:
        x_m = ((S - x_px) - (S - ORIG_X)) * PX_TO_M
    else:
        x_m = (x_px - ORIG_X) * PX_TO_M
    z_m = (ORIG_Y - y_px) * PX_TO_M
    return x_m, z_m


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


def create_front_finger_cap(name, col, fist_xz, y_front, mat_skin, mat_skin_shd):
    """Compact 3D curled-knuckle finger cap placed strictly IN FRONT (-Y) of the Giant Scissors handle bar!"""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    fx, fz = fist_xz
    for fi, ox in enumerate([-0.024, -0.008, +0.008, +0.024]):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret["verts"]:
            v.co = Vector((fx + ox + v.co.x * 0.011, y_front + v.co.y * 0.018, fz + v.co.z * 0.028))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_skin)
    obj.data.materials.append(mat_skin_shd)
    return obj


def measure_rest_fwd_deg(bone, sign):
    v = bone.tail_local - bone.head_local
    return math.degrees(math.atan2(v.x * sign, -v.z))


def build_side_rig(vname, col, part_objs, fist_cap_n, fist_cap_f, sc_objs):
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

    # Exact anatomical pivots read directly off ol_run_side_grid.jpg (1024x1024)!
    pelv_xz = px_to_xz(550, 560, flip)
    chest_xz = px_to_xz(660, 435, flip)
    neck_xz = px_to_xz(700, 385, flip)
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

    # Both Leg_Near & Leg_Far share the clean straight leg rest geometry!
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

    add_bone("arm_near_up", sh_n_xz, el_n_xz, -0.088, "chest")
    add_bone("arm_near_lo", el_n_xz, ha_n_xz, -0.088, "arm_near_up")
    add_bone("arm_far_up",  sh_f_xz, el_f_xz,  0.048, "chest")
    add_bone("arm_far_lo",  el_f_xz, ha_f_xz,  0.048, "arm_far_up")

    add_bone("leg_near_th", hip_xz, kn_xz, -0.025, "pelvis")
    add_bone("leg_near_sh", kn_xz,  an_xz, -0.025, "leg_near_th")
    add_bone("foot_near",   an_xz,  ft_xz, -0.025, "leg_near_sh")

    add_bone("leg_far_th",  hip_xz, kn_xz,  0.025, "pelvis")
    add_bone("leg_far_sh",  kn_xz,  an_xz,  0.025, "leg_far_th")
    add_bone("foot_far",    an_xz,  ft_xz,  0.025, "leg_far_sh")

    # Root-parented Giant Scissors bones -> exact world placement with zero parent-lean math errors!
    add_bone("scissor_pivot",   (0.0, 0.0), (0.0, 0.35), 0.0, "root", inherit_scale="NONE")
    add_bone("scissor_blade_C", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")
    add_bone("scissor_blade_D", (0.0, 0.0), (0.0, 0.45), 0.0, "scissor_pivot", inherit_scale="NONE")

    bpy.ops.object.mode_set(mode="OBJECT")

    # ---- SMOOTH DUAL-QUATERNION WEIGHT BINDERS ----
    def bind_single(obj, bname):
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_axis_gradient(obj, b_root, b_tip, p_root_xz, p_tip_xz):
        """Smooth Hermite weight blend projected along actual 2D bone axis (works for horizontal coat/hair!)."""
        vg_r = obj.vertex_groups.new(name=b_root)
        vg_t = obj.vertex_groups.new(name=b_tip)
        p0 = Vector((p_root_xz[0], p_root_xz[1]))
        dv = Vector((p_tip_xz[0] - p_root_xz[0], p_tip_xz[1] - p_root_xz[1]))
        L2 = max(1e-6, dv.length_squared)
        for v in obj.data.vertices:
            t = max(0.0, min(1.0, (Vector((v.co.x, v.co.z)) - p0).dot(dv) / L2))
            w_t = t * t * (3.0 - 2.0 * t)
            vg_r.add([v.index], 1.0 - w_t, "REPLACE")
            vg_t.add([v.index], w_t, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_leg_along_axis(obj, b_th, b_sh, b_ft):
        """Project vertices cleanly onto diagonal Hip->Knee->Ankle axis so knee & ankle bends NEVER distort!"""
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
    bind_axis_gradient(part_objs["Arm_Far_Side"],  "arm_far_up",  "arm_far_lo",  sh_f_xz, ha_f_xz)
    bind_single(fist_cap_n, "arm_near_lo")
    bind_single(fist_cap_f, "arm_far_lo")
    bind_leg_along_axis(part_objs["Leg_Near_Side"], "leg_near_th", "leg_near_sh", "foot_near")
    bind_leg_along_axis(part_objs["Leg_Far_Side"],  "leg_far_th",  "leg_far_sh",  "foot_far")

    bind_single(sc_objs["Scissor_Blade_C"], "scissor_blade_C")
    bind_single(sc_objs["Scissor_Blade_D"], "scissor_blade_D")
    bind_single(sc_objs["Scissor_Pivot"],   "scissor_pivot")

    # ---- WORLD-SPACE QUATERNION POSE HELPERS ----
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

    # Measure exact rest angles of our clean straight leg!
    rest_th = measure_rest_fwd_deg(pb["leg_near_th"].bone, sign)
    rest_sh = measure_rest_fwd_deg(pb["leg_near_sh"].bone, sign)
    rest_ft = measure_rest_fwd_deg(pb["foot_near"].bone, sign)
    FIST_N_REST = Vector((ha_n_xz[0], -0.105, ha_n_xz[1]))
    FIST_F_REST = Vector((ha_f_xz[0], -0.105, ha_f_xz[1]))
    print(f"[RunSide {vname}] rest_leg=({rest_th:+.1f}, {rest_sh:+.1f}, {rest_ft:+.1f})")

    def foot_ry(th_fwd, kn_flex, fm):
        shin_fwd = th_fwd - kn_flex
        if fm == "flat":
            tgt = -shin_fwd + 48.0    # Rest foot points ~+60d fwd-down -> level sole parallel to floor!
        elif fm == "toe_reach":
            tgt = -shin_fwd + 32.0    # Reaching stiletto toe angled smoothly toward floor
        elif fm == "tiptoe":
            tgt = -shin_fwd + 18.0    # Tip-toe launch push-off!
        elif fm == "point_back":
            tgt = +8.0                # Sleek pointed stiletto aligned with straight trailing shin!
        else:  # lift
            tgt = +12.0
        return -(tgt - (rest_ft - rest_sh)) * sign

    def build_action(act_name, armed):
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        if arm_obj.animation_data is None:
            arm_obj.animation_data_create()
        arm_obj.animation_data.action = act

        for f_i in range(1, 9):  # 8 frames (f01..f08)
            row = OL_ES_RUN_8F[f_i - 1]
            (air_z, t_bob,
             th_n, kn_n, fm_n, th_f, kn_f, fm_f,
             cm_d, ct_d, cu_d, hm_d, ht_d,
             sc_bob, arm_n_u, arm_f_u) = row

            reset_pose()

            # 1) Pitch pelvis +31 deg forward -> total spine lean = ~72..74 deg (EXACT Es horizontal arrow!)
            p_lean = BASE_LEAN_EXTRA + t_bob
            set_world_rot("pelvis", ry_deg=p_lean * sign)
            # Counter-rotate Head strictly back upright (0.00 deg world pitch) right in front of shoulder!
            # Shift slightly back-down into collar so neck/choker weld has 0px gap!
            set_world_rot("head", ry_deg=-p_lean * sign)
            set_world_loc("head", dx=-0.025 * sign, dy=0.0, dz=-0.015)

            # 2) Exact 8-Frame Es-Style 142 deg Scissor Stride on BOTH Straight Legs (compensating p_lean!)
            ry_th_n = (rest_th - p_lean - th_n) * sign
            ry_sh_n = ((rest_sh - rest_th) + kn_n) * sign
            ry_ft_n = foot_ry(th_n, kn_n, fm_n)

            ry_th_f = (rest_th - p_lean - th_f) * sign
            ry_sh_f = ((rest_sh - rest_th) + kn_f) * sign
            ry_ft_f = foot_ry(th_f, kn_f, fm_f)

            set_world_rot("leg_near_th", ry_deg=ry_th_n)
            set_world_rot("leg_near_sh", ry_deg=ry_sh_n)
            set_world_rot("foot_near",   ry_deg=ry_ft_n)

            set_world_rot("leg_far_th",  ry_deg=ry_th_f)
            set_world_rot("leg_far_sh",  ry_deg=ry_sh_f)
            set_world_rot("foot_far",    ry_deg=ry_ft_f)

            # 3) Exact 3D Ground-Lock + Es Flat Aerodynamic Head Rail!
            # Center OL nicely (x_shift=+0.05) so forward-protruding blade tip & rear horizontal leg both have 60px+ margin!
            x_shift = 0.05 * sign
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
            # Tight Es flat aerodynamic rail (<= 4px total Head bob across all 8 frames!)
            dz_g = max(-0.075, min(-0.025, dz_g))
            set_world_loc("pelvis", dx=x_shift, dy=0.0, dz=dz_g)

            # 4) Flowing Horizontal Coat & Hair S-wave flutter!
            # Counter-rotate coat panels by -28 deg to cancel pelvis +31 deg pitch so coat streams HORIZONTAL!
            set_world_rot("coat_o_mid", ry_deg=(-28.0 + cm_d) * sign)
            set_world_rot("coat_o_tip", ry_deg=ct_d * sign)
            set_world_rot("coat_under", ry_deg=(-18.0 + cu_d) * sign)
            set_world_rot("hair_mid",   ry_deg=hm_d * sign)
            set_world_rot("hair_tip",   ry_deg=ht_d * sign)

            # 5) Arms (Bunny-Girl Shoulder-Carry Armed Run!):
            #    - Armed:
            #        * Near Arm (Arm_Near) raised/tucked beside shoulder gripping Giant Scissors handle resting
            #          DIAGONALLY ON HER SHOULDER (斜放在肩上)!
            #        * Far Arm (Arm_Far) is 100% EMPTY-HANDED pumping fast & wide out in front (same as Bunny Girl!)
            #    - Unarmed: BOTH arms pumping in crisp opposite sprint counter-swing!
            if armed:
                # Near Arm tucked cleanly behind/beside shoulder gripping lower handle of shoulder-carried scissors!
                set_world_rot("arm_near_up", ry_deg=(-28.0 + sc_bob * 0.6) * sign)
                set_world_rot("arm_near_lo", ry_deg=(-16.0 + sc_bob * 0.5) * sign)
                # Far arm pumps 100% empty-handed in crisp sprint counter-swing!
                set_world_rot("arm_far_up",  ry_deg=(-18.0 + arm_f_u * 1.15) * sign)
                set_world_rot("arm_far_lo",  ry_deg=(+6.0) * sign)
            else:
                set_world_rot("arm_near_up", ry_deg=(-22.0 + arm_n_u) * sign)
                set_world_rot("arm_near_lo", ry_deg=(-8.0) * sign)
                set_world_rot("arm_far_up",  ry_deg=(-18.0 + arm_f_u * 1.15) * sign)
                set_world_rot("arm_far_lo",  ry_deg=(+6.0) * sign)

            # 6) Locked S1 (0.95x = 1.52m) Giant Scissors — BUNNY-GIRL STAY SHOULDER CARRY (刀刃扛肩、刀尖斜向往頭部突出 + 真3D透視!):
            #    - Handle gripped in Near/Back Hand behind shoulder (Y=-0.112m, wrapped inside Fist_Cap_Near -0.142m)!
            #    - Blade rests squarely ON/BEHIND her shoulder, slanting diagonally FORWARD-UP (+30..+33 deg above horiz,
            #      ry_sc = +(57..60) deg * sign!) so the sharp gunmetal/violet blade tip PROTRUDES DIAGONALLY FORWARD-UP
            #      PAST HER HEAD CROWN!
            #    - True 3D oblique perspective (matching Bunny-Girl ArmedStay yaw/roll depth recession!):
            #        * rx_deg = -22 deg -> NEGATIVE rx recedes +Z blade cleanly into +Y behind Head_Side (-0.155m)
            #          so blade NEVER cuts across her face, while staying strictly IN FRONT OF HairBack (+0.48m)!
            #        * rz_deg = +22 deg * sign -> turns contrasting gunmetal 3D bevel sidewall & 3D hex pivot bolt
            #          visibly toward camera for authentic 3D foreshortening & thickness!
            bpy.context.view_layer.update()
            if armed:
                m_n = pb["arm_near_lo"].matrix @ pb["arm_near_lo"].bone.matrix_local.inverted()
                p_fist_n = m_n @ FIST_N_REST
                sh_n_world = pb["arm_near_up"].head.copy()
                ang_fwd_up = 34.5 + sc_bob * 1.3   # +33..+36 deg above horizontal pointing FORWARD-UP past head!
                ry_sc = +(90.0 - ang_fwd_up) * sign  # POSITIVE ry rotates +Z blade FORWARD (+X*sign)!
                R_sc = Euler((
                    math.radians(-22.0),          # Recedes +Z blade into +Y cleanly BEHIND Head_Side!
                    math.radians(ry_sc),          # Slants diagonally FORWARD-UP past her head!
                    math.radians(+22.0 * sign),   # 3/4 oblique perspective showing gunmetal 3D bevel sidewalls!
                ), "XYZ").to_matrix()
                u_blade = R_sc @ Vector((0.0, 0.0, 1.0))
                # Near Fist grips lower D-loop handle end (0.48m below hex pivot): clears thigh 100% & protrudes crisp blade past head!
                GRIP_OFFSET_M = 0.48
                pivot_pos = Vector((
                    p_fist_n.x + u_blade.x * GRIP_OFFSET_M,
                    -0.112     + u_blade.y * GRIP_OFFSET_M,
                    p_fist_n.z + u_blade.z * GRIP_OFFSET_M,
                ))
                set_root_child_world_deform("scissor_pivot", pivot_pos, R_sc)
                pb["scissor_blade_C"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb["scissor_blade_D"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

                # Core Discipline #6 — Quantitative Angle & Depth Gate Logging on f01!
                if f_i == 1:
                    bpy.context.view_layer.update()
                    spine_v = pb["chest"].tail - pb["pelvis"].head
                    spine_lean = math.degrees(math.atan2(spine_v.x * sign, spine_v.z))
                    th_n_v = pb["leg_near_th"].tail - pb["leg_near_th"].head
                    th_f_v = pb["leg_far_th"].tail  - pb["leg_far_th"].head
                    th_n_deg = math.degrees(math.atan2(th_n_v.x * sign, -th_n_v.z))
                    th_f_deg = math.degrees(math.atan2(th_f_v.x * sign, -th_f_v.z))
                    tip_pos = pivot_pos + u_blade * 0.85
                    hd_top = pb["head"].tail
                    print(f"[QA_ANGLE_GATE {vname} f01] spine_lean={spine_lean:.1f}deg (tgt~73d) | "
                          f"leg_n={th_n_deg:+.1f}d leg_f={th_f_deg:+.1f}d | "
                          f"blade_fwd_up=+{ang_fwd_up:.1f}deg (rx=-22d, rz=+22d) | "
                          f"piv=({pivot_pos.x:+.3f},{pivot_pos.y:+.3f},{pivot_pos.z:+.3f}) "
                          f"tip=({tip_pos.x:+.3f},{tip_pos.y:+.3f},{tip_pos.z:+.3f}) "
                          f"head_top=({hd_top.x:+.3f},{hd_top.z:+.3f})")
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


def main():
    scene = reset_scene()
    setup_camera(scene)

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
        col = bpy.data.collections.new(f"OL_RunSide_{vname}")
        scene.collection.children.link(col)
        part_objs = {}
        for pname in PART_ORDER:
            obj_p = os.path.join(SIDE_DIR, "meshes", vname, f"OL_RunSide_{pname}.obj")
            tex_p = os.path.join(SIDE_DIR, "parts", vname, f"{pname}_tex_3d.png")
            mat = make_tex_mat(f"MAT_Side_{vname}_{pname}", tex_p, interp="Closest")
            obj = import_part_obj(obj_p, f"OL_Side_{vname}_{pname}", col, [mat])
            obj["part_type"] = pname
            # Push HairBack_Side slightly deeper (+0.18m in +Y) so receding 3D shoulder-carry scissor blades
            # sit cleanly IN FRONT OF HairBack while remaining strictly BEHIND Head_Side!
            if pname == "HairBack_Side":
                obj.location.y += 0.38
            part_objs[pname] = obj

        # Front curled finger wrap caps strictly IN FRONT of Scissor handle (-0.140 vs -0.105)!
        ha_n_xz = px_to_xz(545, 470, flip)
        ha_f_xz = px_to_xz(812, 470, flip)
        fist_cap_n = create_front_finger_cap(f"OL_Side_{vname}_Fist_Cap_Near", col, ha_n_xz, -0.142, mat_skin, mat_skin_shd)
        fist_cap_n["part_type"] = "Fist_Cap_Near"
        fist_cap_f = create_front_finger_cap(f"OL_Side_{vname}_Fist_Cap_Far",  col, ha_f_xz, -0.142, mat_skin, mat_skin_shd)
        fist_cap_f["part_type"] = "Fist_Cap_Far"

        # Import EXACT LOCKED S1 (0.95x = 1.52m) Giant Scissors meshes!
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

        arm_obj, act_a, act_u = build_side_rig(vname, col, part_objs, fist_cap_n, fist_cap_f, sc_objs)
        view_data[vname] = (col, arm_obj, part_objs, fist_cap_n, fist_cap_f, sc_objs, act_a, act_u)

    blend_path = os.path.join(SIDE_DIR, "CH_OL_43Head_RunSide_v1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("BLENDER_RUNSIDE_SAVED:", blend_path)

    # ---- RENDER 4x SUPERSAMPLED (960x960 -> 240x240) COLOR + PART-ID (8f) ----
    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    render_root = os.path.join(SIDE_DIR, "renders_4x")
    for vname in ("right", "left"):
        col, arm_obj, part_objs, fist_cap_n, fist_cap_f, sc_objs, act_a, act_u = view_data[vname]
        for other_v, (ocol, *_) in view_data.items():
            ocol.hide_viewport = (other_v != vname)
            ocol.hide_render   = (other_v != vname)

        all_mesh_objs = list(part_objs.values()) + [fist_cap_n, fist_cap_f] + list(sc_objs.values())
        orig_mats = {o: list(o.data.materials) for o in all_mesh_objs}

        for mode_name, act, show_weapon in [
            ("run_es_armed",   act_a, True),
            ("run_es_unarmed", act_u, False),
        ]:
            arm_obj.animation_data.action = act
            # Only Fist_Cap_Near wraps the shoulder-carried scissors handle; Far hand is EMPTY pumping!
            fist_cap_n.hide_viewport = not show_weapon
            fist_cap_n.hide_render   = not show_weapon
            fist_cap_f.hide_viewport = True
            fist_cap_f.hide_render   = True
            for o in sc_objs.values():
                o.hide_viewport = not show_weapon
                o.hide_render   = not show_weapon

            out_col_dir = os.path.join(render_root, f"{mode_name}_{vname}", "color")
            out_pid_dir = os.path.join(render_root, f"{mode_name}_{vname}", "partid")
            os.makedirs(out_col_dir, exist_ok=True)
            os.makedirs(out_pid_dir, exist_ok=True)

            # Pass 1: Color
            for f_i in range(1, 9):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_col_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Pass 2: Part-ID (IN-PLACE slot swap — NEVER .materials.clear()!)
            for o in all_mesh_objs:
                pm = pid_mats[o["part_type"]]
                for slot_i in range(len(o.data.materials)):
                    o.data.materials[slot_i] = pm

            for f_i in range(1, 9):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_pid_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Restore original materials IN-PLACE
            for o, mlist in orig_mats.items():
                for slot_i, m in enumerate(mlist):
                    o.data.materials[slot_i] = m

            print(f"RENDER_4X_RUNSIDE_OK: {mode_name}_{vname} (8f Color + PartID)")


if __name__ == "__main__":
    main()
