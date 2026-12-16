"""
OL 4.3-Head — Step 10B: Hurt / Defensive Guard Recoil 3D Blender Rig & 4x Render (8f, right + left)
Strictly imports Single Source of Truth constants, real hand-painted meshes, and `[ASSET_CONTRACT_GATE]`
from `ol_43head_rig_common.py`:
  - Uses OL's iconic 3/4 STAY upper body (`Stay_Head`, `Stay_Torso`, `Stay_Coat_*`, `Stay_HairBack`)
    so face, purple bangs, tie, and white coat match STAY/MOVE 100%.
  - ZERO procedural arms (uses real `OL_43Head_Arm_{Near,Far}.obj` + `*_tex_3d_band.png`).
  - Uses verified side-profile stiletto legs with flat-sole ground lock (`FLAT_FOOT_WORLD_DEG = +45.0 deg`, floor y=208).
  - TRUE 3D PERSPECTIVE SCISSORS (`Scissor_Blade_C.obj` + `Scissor_Blade_D.obj`):
      * Full 3D rotation `Rx(tilt_cam) @ Ry(blade_roll) @ Rz(axial_twist)` (Twist +30d -> +46d..+52d -> +4d).
      * Subtle 3D directional normal shading on the steel emission shader so bevels & thickness pop at 240px!
      * True 3D Y-depth layering (Torso/Head/Legs -> Far Arm/Fist on Ring C -> 3D Scissors -> Near Arm/Fist on Ring D)
        with ZERO body/leg clipping!
  - Instant hit reaction on f01 (zero idle startup delay in gameplay), 4 frames of unmistakable handle-in-front-of-face
    blade-down guard slide (f02..f05), smooth 2-frame untwist recovery back to STAY (f07..f08).
  - Passes `verify_asset_contract_gate()` BEFORE rendering.
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from ol_43head_rig_common import (
    WORK_DIR, SIDE_DIR, NATIVE_SIZE, SUPERSAMPLE, RENDER_RES, ORTHO_SCALE, CAM_Z_CENTER,
    M_PER_SPX, STAY_PELVIS_PX, STAY_NECK_PX, STAY_ARM_NEAR_PX, STAY_ARM_FAR_PX,
    SIDE_PELVIS_PX, SIDE_NECK_PX, SIDE_LEG_PX, LEG_SCALE, SIDE_UPPER_SCALE,
    FLAT_FOOT_WORLD_DEG, LOCAL_GRIP_D, LOCAL_GRIP_C,
    px_to_xz, side_px_to_xz, make_tex_mat, make_solid_emit_mat, import_part_obj,
    scale_and_shift_mesh, solve_ik_2bone_xz, bind_2bone_arm, bind_leg,
    verify_asset_contract_gate, sculpt_slender_scissor_blade, create_scifi_pivot_hub,
)

# 8-Frame Gameplay Hurt-Guard Keyframe Table (instant hit reaction on f01!):
# (hip_dx_spx, hip_drop_spx, lean_deg, head_tilt_deg,
#  rear_foot_dx_spx, front_foot_dx_spx, front_foot_lift_spx,
#  gripD_rx_spx, gripD_ry_spx, blade_deg,
#  axial_twist_deg, tilt_cam_deg,
#  off_blend, off_rx_spx, off_ry_spx,
#  sc_behind, hair_back_deg, coat_back_deg)
# Note: Positive `coat_back_deg` sweeps downward-hanging Coat_R/InnerBack BACKWARD (-X) with impact wind,
#       opening a razor-clean silhouette behind the downward-pointing 3D scissor blade!
HURT_8F = [
    # f01: INSTANT IMPACT SNAP -> 3D SWING TO FRONT (zero startup delay on hit!)
    ( -7.0,  6.0,  -6.0,  -4.0,  -28.0, +24.0,  3.0,  +16.0, -50.0,  -38.0,  +30.0, +16.0,  0.85, +16.0, -20.0, False, -12.0,  +7.0),
    # f02: GUARD LOCK (Handle rings snap cleanly in front of face, blade -72d DOWN, 2-hand 3/4 3D shield!)
    (-15.0, 11.0,  -9.0,  +5.0,  -36.0, +14.0,  0.0,  +22.0, -66.0,  -72.0,  +46.0, +18.0,  1.00,   0.0,   0.0, False, -20.0, +12.0),
    # f03: KNOCKBACK SLIDE PEAK (deepest 3/4 twist +52d, pitch +20d, skid back -22spx, hair/coat blown BACK!)
    (-22.0, 15.0, -12.0,  +7.0,  -46.0,  +6.0,  0.0,  +20.0, -67.0,  -66.0,  +52.0, +20.0,  1.00,   0.0,   0.0, False, -26.0, +15.0),
    # f04: BRACE & SKID STOP (heel brakes hard at -26spx, steady 3D guard +48d)
    (-26.0, 14.0, -10.0,  +6.0,  -52.0,  +2.0,  0.0,  +21.0, -66.0,  -68.0,  +48.0, +19.0,  1.00,   0.0,   0.0, False, -22.0, +13.0),
    # f05: GUARD HOLD A (strong readable defensive silhouette, hair/coat start settling)
    (-24.0, 11.0,  -7.0,  +4.0,  -50.0,  +4.0,  0.0,  +22.0, -65.0,  -72.0,  +44.0, +17.0,  1.00,   0.0,   0.0, False, -15.0,  +9.0),
    # f06: GUARD HOLD B (exhale & prepare recovery)
    (-20.0,  8.0,  -5.0,  +3.0,  -46.0,  +8.0,  0.0,  +22.0, -63.0,  -74.0,  +38.0, +14.0,  1.00,   0.0,   0.0, False, -10.0,  +6.0),
    # f07: RECOVER & UNTWIST (lowering guard & untwisting back toward shoulder)
    (-11.0,  4.0,  -2.0,  +1.0,  -36.0, +18.0,  3.5,   +3.0, -34.0,  -12.0,  +20.0,  +8.0,  0.30, +24.0, +16.0, False,  -5.0,  +3.0),
    # f08: RETURN TO STAY (handle ring cleanly visible at back-left hip, seamless handoff to STAY!)
    ( -2.0,  1.0,   0.0,   0.0,  -27.0, +27.0,  0.0,  -34.0,  -6.0,  +48.0,   +4.0,   0.0,  0.00, +26.0, +32.0, True,   -1.0,   0.0),
]

PART_ID_COLORS = {
    "HairBack":       (0.95, 0.15, 0.55, 1.0),
    "Coat_InnerBack": (0.60, 0.25, 0.95, 1.0),
    "Coat_R":         (0.85, 0.85, 0.95, 1.0),
    "Coat_L":         (0.95, 0.95, 0.85, 1.0),
    "Torso":          (0.95, 0.60, 0.10, 1.0),
    "Head":           (0.95, 0.90, 0.20, 1.0),
    "Leg_Far":        (0.55, 0.20, 0.85, 1.0),
    "Leg_Near":       (0.15, 0.85, 0.50, 1.0),
    "Arm_Far":        (0.15, 0.35, 0.95, 1.0),
    "Fist_Far":       (0.35, 0.55, 0.98, 1.0),
    "Arm_Near":       (0.10, 0.80, 0.95, 1.0),
    "Fist_Near":      (0.98, 0.72, 0.58, 1.0),
    "Scissor_Blade_C":(0.95, 0.20, 0.20, 1.0),
    "Scissor_Blade_D":(0.20, 0.95, 0.20, 1.0),
    "Scissor_Pivot":  (0.95, 0.20, 0.95, 1.0),
}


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


def make_3d_steel_mat(name, tex_path, sign):
    """
    Hand-painted scissor steel texture + subtle 3D directional normal shading so
    bevels, blade spine thickness, and 3/4 oblique perspective POP unmistakably at 240px!
    At 0 deg broadside facing camera (-Y), shade ~ 0.97 (matches STAY flat texture).
    """
    assert os.path.exists(tex_path), f"[ASSET_CONTRACT_GATE] Missing texture: {tex_path}"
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
    tex.interpolation = "Closest"
    tex.extension = "EXTEND"

    # Compute N dot L (key light from front-top-enemy side)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    lvec = Vector((0.46 * sign, -0.74, 0.49)).normalized()
    dot.inputs[1].default_value = (lvec.x, lvec.y, lvec.z)
    nt.links.new(geom.outputs["Normal"], dot.inputs[0])

    # Map N.L in [-0.2, 1.0] -> shade factor in [0.64, 1.12]
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = -0.25
    map_r.inputs["From Max"].default_value = 1.0
    map_r.inputs["To Min"].default_value = 0.62
    map_r.inputs["To Max"].default_value = 1.14
    nt.links.new(dot.outputs["Value"], map_r.inputs["Value"])

    # Multiply RGB texture by shade factor
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(tex.outputs["Color"], mul.inputs[0])
    nt.links.new(map_r.outputs["Result"], mul.inputs["Scale"])

    nt.links.new(mul.outputs["Vector"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def create_gripping_fist_at_origin(name, col, mat_skin, mat_skin_shd, part_type):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret["verts"]:
        v.co = Vector((v.co.x * 0.044, v.co.y * 0.032, v.co.z * 0.042))
        for f in v.link_faces:
            f.material_index = 0
    for fi, dz in enumerate([-0.024, -0.008, +0.008, +0.024]):
        rf = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in rf["verts"]:
            v.co = Vector((+0.016 + v.co.x * 0.024, -0.014 + v.co.y * 0.020, dz + v.co.z * 0.013))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1
    rt = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in rt["verts"]:
        v.co = Vector((-0.014 + v.co.x * 0.022, -0.018 + v.co.y * 0.018, +0.024 + v.co.z * 0.016))
        for f in v.link_faces:
            f.material_index = 0
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat_skin)
    obj.data.materials.append(mat_skin_shd)
    obj["part_type"] = part_type
    return obj


def create_hip_cap(name, col, hip_xz, y_val, mat_stocking, part_type):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    hx, hz = hip_xz
    for v in ret["verts"]:
        v.co = Vector((hx + v.co.x * 0.072, y_val + v.co.y * 0.024, hz - 0.006 + v.co.z * 0.072))
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat_stocking)
    obj["part_type"] = part_type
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
    obj["part_type"] = "Scissor_Pivot"
    return obj


def make_weapon_rot_matrix(blade_deg, axial_twist_deg, tilt_cam_deg, sign):
    """
    Build Blender 3x3 rotation matrix from scissor local space (+Z tip, -Z handle, -Y cam)
    to world space (+X right, +Y deeper into screen, +Z up):
      1. Rz(+axial_twist * sign): twists broad blade around longitudinal +Z axis so
         Grip D moves nearer camera (-Y) and Grip C moves deeper (+Y), turning broad face toward enemy!
      2. Ry((90 - blade_deg) * sign): tilts +Z to point along `blade_deg` in XZ screen plane.
      3. Rx(+tilt_cam): pitches handle (-Z) slightly nearer camera (-Y) and blade tip (+Z) deeper (+Y)!
    """
    m_rz = Matrix.Rotation(math.radians(axial_twist_deg * sign), 3, "Z")
    m_ry = Matrix.Rotation(math.radians((90.0 - blade_deg) * sign), 3, "Y")
    m_rx = Matrix.Rotation(math.radians(tilt_cam_deg), 3, "X")
    return m_rx @ m_ry @ m_rz


def build_and_render_view(vname):
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0
    scene = reset_scene()

    col = bpy.data.collections.new(f"OL_Hurt_{vname}")
    scene.collection.children.link(col)

    stay_parts_dir = os.path.join(WORK_DIR, "parts", vname)
    side_parts_dir = os.path.join(SIDE_DIR, "parts", vname)
    stay_mesh_dir  = os.path.join(WORK_DIR, "meshes", vname)
    side_mesh_dir  = os.path.join(SIDE_DIR, "meshes", vname)

    mat_sc_c = make_3d_steel_mat(f"Mat_Scissor3D_C_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex_d1.png"), sign)
    mat_sc_d = make_3d_steel_mat(f"Mat_Scissor3D_D_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex_d1.png"), sign)

    mat_skin_near  = make_solid_emit_mat("Mat_Skin_Near", (0.95, 0.74, 0.65, 1.0))
    mat_skin_shd   = make_solid_emit_mat("Mat_Skin_Shd",  (0.76, 0.54, 0.48, 1.0))
    mat_skin_far   = make_solid_emit_mat("Mat_Skin_Far",  (0.86, 0.64, 0.56, 1.0))
    mat_stock_near = make_solid_emit_mat("Mat_Stock_N",   (0.17, 0.12, 0.16, 1.0))
    mat_stock_far  = make_solid_emit_mat("Mat_Stock_F",   (0.12, 0.09, 0.13, 1.0))
    mat_steel      = make_solid_emit_mat("Mat_Steel",     (0.66, 0.69, 0.78, 1.0))
    mat_purple     = make_solid_emit_mat("Mat_Purple",    (0.42, 0.24, 0.72, 1.0))

    # 1. Load STAY 3/4 Upper Body (iconic OL face, purple bangs, tie, white coat!)
    stay_pelv_raw = px_to_xz(*STAY_PELVIS_PX, flip)
    stay_neck_raw = px_to_xz(*STAY_NECK_PX, flip)
    stay_upper_specs = [
        ("HairBack",       "HairBack",       +0.145),
        ("Coat_InnerBack", "Coat_InnerBack", +0.115),
        ("Coat_R",         "Coat_R",         +0.085),
        ("Coat_L",         "Coat_L",         -0.015),
        ("Torso",          "Torso",          -0.010),
        ("Head",           "Head",           -0.040),
    ]
    stay_objs = {}
    for pname, ptype, y_tgt in stay_upper_specs:
        m_part = make_tex_mat(f"Mat_Stay_{pname}_{vname}", os.path.join(stay_parts_dir, f"{pname}_tex_3d.png"))
        obj = import_part_obj(os.path.join(stay_mesh_dir, f"OL_43Head_{pname}.obj"),
                              f"Stay_{pname}", col, [m_part], ptype)
        cur_y = sum(v.co.y for v in obj.data.vertices) / max(1, len(obj.data.vertices))
        for v in obj.data.vertices:
            v.co.y += (y_tgt - cur_y)
        obj.data.update()
        stay_objs[pname] = obj

    # Dedicated strained/wincing hurt face material (`> <` + gritted teeth) used on f01..f06!
    mat_head_normal = stay_objs["Head"].data.materials[0]
    mat_head_hurt = make_tex_mat(
        f"Mat_Stay_Head_Hurt_{vname}",
        os.path.join(stay_parts_dir, "Head_tex_3d_hurt.png"),
    )

    # Also load a real HairBack_Side reference check mesh ONLY if needed for asset gate;
    # wait: `verify_asset_contract_gate` accepts hair_side_objs list (empty list if using Stay_HairBack,
    # OR let's keep Stay_HairBack AND add a hidden HairBack_Side? No, pass `[]`? Wait: let's check!)
    # Better: verify_asset_contract_gate checks `for hobj in hair_side_objs:` — passing real HairBack_Side
    # as trailing recoil hair accent behind Stay_HairBack makes the knockback hair sweep EVEN MORE DYNAMIC!
    side_pelv_raw = side_px_to_xz(*SIDE_PELVIS_PX, flip)
    hair_nape_raw = side_px_to_xz(645, 315, flip)
    hair_nape_rel = (
        stay_neck_raw[0] - 0.06 * sign,
        stay_neck_raw[1] + 0.08,
    )
    m_hair_side = make_tex_mat(f"Mat_Real_HairSide_{vname}", os.path.join(side_parts_dir, "HairBack_Side_tex_3d.png"))
    hair_recoil = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_HairBack_Side.obj"),
                                  "Recoil_HairBack_Side", col, [m_hair_side], "HairBack")
    cur_yhr = sum(v.co.y for v in hair_recoil.data.vertices) / max(1, len(hair_recoil.data.vertices))
    scale_and_shift_mesh(hair_recoil, hair_nape_raw, cur_yhr, 0.86, hair_nape_rel, +0.160)

    # 2. Load Verified Side-Profile Stiletto Legs
    side_hip_raw, side_kn_raw, side_an_raw, side_ft_raw = [side_px_to_xz(*pt, flip) for pt in SIDE_LEG_PX]
    hip_z_stay = stay_pelv_raw[1] - 0.025
    hip_near_rest = (stay_pelv_raw[0] - 0.055 * sign, hip_z_stay)
    hip_far_rest  = (stay_pelv_raw[0] + 0.055 * sign, hip_z_stay)

    m_leg_n = make_tex_mat(f"Mat_Leg_Near_{vname}", os.path.join(side_parts_dir, "Leg_Near_Side_tex_3d.png"))
    m_leg_f = make_tex_mat(f"Mat_Leg_Far_{vname}",  os.path.join(side_parts_dir, "Leg_Near_Side_tex_3d.png"))
    leg_near = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_Leg_Near_Side.obj"),
                               "Leg_Near", col, [m_leg_n], "Leg_Near")
    cur_yn = sum(v.co.y for v in leg_near.data.vertices) / max(1, len(leg_near.data.vertices))
    scale_and_shift_mesh(leg_near, side_hip_raw, cur_yn, LEG_SCALE, hip_near_rest, -0.050)

    leg_far = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_Leg_Near_Side.obj"),
                              "Leg_Far", col, [m_leg_f], "Leg_Far")
    cur_yf = sum(v.co.y for v in leg_far.data.vertices) / max(1, len(leg_far.data.vertices))
    scale_and_shift_mesh(leg_far, side_hip_raw, cur_yf, LEG_SCALE, hip_far_rest, +0.055)

    hip_cap_near = create_hip_cap("HipCap_Near", col, hip_near_rest, -0.048, mat_stock_near, "Leg_Near")
    hip_cap_far  = create_hip_cap("HipCap_Far",  col, hip_far_rest,  +0.052, mat_stock_far,  "Leg_Far")

    d_hk = Vector((side_kn_raw[0] - side_hip_raw[0], side_kn_raw[1] - side_hip_raw[1])) * LEG_SCALE
    d_ka = Vector((side_an_raw[0] - side_kn_raw[0],  side_an_raw[1] - side_kn_raw[1]))  * LEG_SCALE
    d_af = Vector((side_ft_raw[0] - side_an_raw[0],  side_ft_raw[1] - side_an_raw[1]))  * LEG_SCALE
    THIGH_LEN_M, SHIN_LEN_M = d_hk.length, d_ka.length

    kn_near_rest = (hip_near_rest[0] + d_hk.x, hip_near_rest[1] + d_hk.y)
    an_near_rest = (kn_near_rest[0]  + d_ka.x, kn_near_rest[1]  + d_ka.y)
    ft_near_rest = (an_near_rest[0]  + d_af.x, an_near_rest[1]  + d_af.y)
    kn_far_rest  = (hip_far_rest[0]  + d_hk.x, hip_far_rest[1]  + d_hk.y)
    an_far_rest  = (kn_far_rest[0]   + d_ka.x, kn_far_rest[1]   + d_ka.y)
    ft_far_rest  = (an_far_rest[0]   + d_af.x, an_far_rest[1]   + d_af.y)

    # 3. Load Real 3D Giant Scissors (`Scissor_Blade_C + D.obj`) + D1 Slender Sculpt & CNC Pivot Hub!
    sc_dir = os.path.join(WORK_DIR, "meshes", "scissors")
    sc_c = import_part_obj(os.path.join(sc_dir, "Scissor_Blade_C.obj"), "Scissor_Blade_C", col, [mat_sc_c], "Scissor_Blade_C")
    sc_d = import_part_obj(os.path.join(sc_dir, "Scissor_Blade_D.obj"), "Scissor_Blade_D", col, [mat_sc_d], "Scissor_Blade_D")
    sculpt_slender_scissor_blade(sc_c, width_scale=0.60, len_scale=1.12)
    sculpt_slender_scissor_blade(sc_d, width_scale=0.60, len_scale=1.12)
    sc_p = create_scifi_pivot_hub("Scissor_Pivot", col)
    if flip:
        for sobj in (sc_c, sc_d):
            for v in sobj.data.vertices:
                v.co.x = -v.co.x
            sobj.data.update()

    sc_root = bpy.data.objects.new("Scissor_Root", None)
    col.objects.link(sc_root)
    sc_root.rotation_mode = "QUATERNION"
    for sobj, y_off in ((sc_d, -0.008), (sc_c, +0.008), (sc_p, 0.0)):
        sobj.parent = sc_root
        sobj.location = (0.0, y_off, 0.0)

    # 4. Load REAL Hand-Painted OL Arms (`OL_43Head_Arm_{Near,Far}.obj` + `*_tex_3d_band.png`)
    m_arm_n = make_tex_mat(f"Mat_Real_ArmN_{vname}", os.path.join(stay_parts_dir, "Arm_Near_tex_3d_band.png"))
    m_arm_f = make_tex_mat(f"Mat_Real_ArmF_{vname}", os.path.join(stay_parts_dir, "Arm_Far_tex_3d_band.png"))
    arm_near_obj = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Arm_Near.obj"),
                                   "Arm_Near", col, [m_arm_n], "Arm_Near")
    cur_yan = sum(v.co.y for v in arm_near_obj.data.vertices) / max(1, len(arm_near_obj.data.vertices))
    for v in arm_near_obj.data.vertices:
        v.co.y += (-0.155 - cur_yan)
    arm_near_obj.data.update()

    arm_far_obj = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Arm_Far.obj"),
                                  "Arm_Far", col, [m_arm_f], "Arm_Far")
    cur_yaf = sum(v.co.y for v in arm_far_obj.data.vertices) / max(1, len(arm_far_obj.data.vertices))
    for v in arm_far_obj.data.vertices:
        v.co.y += (+0.042 - cur_yaf)
    arm_far_obj.data.update()

    sh_n_rest, el_n_rest, ha_n_rest = [px_to_xz(*pt, flip) for pt in STAY_ARM_NEAR_PX]
    sh_f_rest, el_f_rest, ha_f_rest = [px_to_xz(*pt, flip) for pt in STAY_ARM_FAR_PX]
    UARM_N_M = math.hypot(el_n_rest[0] - sh_n_rest[0], el_n_rest[1] - sh_n_rest[1])
    FARM_N_M = math.hypot(ha_n_rest[0] - el_n_rest[0], ha_n_rest[1] - el_n_rest[1])
    UARM_F_M = math.hypot(el_f_rest[0] - sh_f_rest[0], el_f_rest[1] - sh_f_rest[1])
    FARM_F_M = math.hypot(ha_f_rest[0] - el_f_rest[0], ha_f_rest[1] - el_f_rest[1])

    fist_near_obj = create_gripping_fist_at_origin("Fist_Near", col, mat_skin_near, mat_skin_shd, "Fist_Near")
    fist_far_obj  = create_gripping_fist_at_origin("Fist_Far",  col, mat_skin_far,  mat_skin_shd, "Fist_Far")
    fist_near_obj.rotation_mode = "QUATERNION"
    fist_far_obj.rotation_mode  = "QUATERNION"

    # MANDATORY HARD GATE: Verify real hand-painted arms & side hair BEFORE building rig or rendering!
    verify_asset_contract_gate(arm_near_obj, arm_far_obj, [hair_recoil])

    # 5. Build Armature
    arm_data = bpy.data.armatures.new(f"ARM_Hurt_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_Hurt_{vname}", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, h_xz, t_xz, y_val, parent_name=None):
        b = eb.new(bname)
        b.head = Vector((h_xz[0], y_val, h_xz[1]))
        b.tail = Vector((t_xz[0], y_val, t_xz[1]))
        if (b.tail - b.head).length < 0.01:
            b.tail = b.head + Vector((0.0, 0.0, 0.08))
        if parent_name:
            b.parent = eb[parent_name]
        return b

    add_bone("root", (0.0, 0.0), (0.0, 0.25), 0.0)
    add_bone("pelvis", stay_pelv_raw, (stay_pelv_raw[0], stay_pelv_raw[1] + 0.12), 0.0, "root")
    add_bone("stay_upper", stay_pelv_raw, (stay_pelv_raw[0], stay_pelv_raw[1] + 0.45), 0.0, "pelvis")
    add_bone("stay_head", stay_neck_raw, (stay_neck_raw[0], stay_neck_raw[1] + 0.35), -0.04, "stay_upper")
    add_bone("stay_hair", hair_nape_rel, (hair_nape_rel[0] - 0.30 * sign, hair_nape_rel[1] - 0.10), +0.15, "stay_head")
    add_bone("coat_back", (stay_pelv_raw[0] - 0.04 * sign, stay_pelv_raw[1] + 0.32),
             (stay_pelv_raw[0] - 0.06 * sign, stay_pelv_raw[1] - 0.22), +0.10, "stay_upper")

    add_bone("leg_near_th", hip_near_rest, kn_near_rest, -0.050, "pelvis")
    add_bone("leg_near_sh", kn_near_rest,  an_near_rest, -0.050, "leg_near_th")
    add_bone("foot_near",   an_near_rest,  ft_near_rest, -0.050, "leg_near_sh")

    add_bone("leg_far_th",  hip_far_rest,  kn_far_rest,  +0.055, "pelvis")
    add_bone("leg_far_sh",  kn_far_rest,   an_far_rest,  +0.055, "leg_far_th")
    add_bone("foot_far",    an_far_rest,   ft_far_rest,  +0.055, "leg_far_sh")

    add_bone("arm_near_up", sh_n_rest, el_n_rest, -0.155, None)
    add_bone("arm_near_lo", el_n_rest, ha_n_rest, -0.155, "arm_near_up")
    add_bone("arm_far_up",  sh_f_rest, el_f_rest, +0.042, None)
    add_bone("arm_far_lo",  el_f_rest, ha_f_rest, +0.042, "arm_far_up")

    bpy.ops.object.mode_set(mode="OBJECT")

    def bind_single(obj, bname):
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_single(stay_objs["Head"], "stay_head")
    bind_single(stay_objs["Torso"], "stay_upper")
    bind_single(stay_objs["Coat_L"], "coat_back")
    bind_single(stay_objs["Coat_R"], "coat_back")
    bind_single(stay_objs["Coat_InnerBack"], "coat_back")
    bind_single(stay_objs["HairBack"], "stay_hair")
    bind_single(hair_recoil, "stay_hair")

    bind_leg(leg_near, arm_obj, "leg_near_th", "leg_near_sh", "foot_near", hip_near_rest, kn_near_rest, an_near_rest)
    bind_leg(leg_far,  arm_obj, "leg_far_th",  "leg_far_sh",  "foot_far",  hip_far_rest,  kn_far_rest,  an_far_rest)
    bind_single(hip_cap_near, "leg_near_th")
    bind_single(hip_cap_far,  "leg_far_th")
    bind_2bone_arm(arm_near_obj, arm_obj, "arm_near_up", "arm_near_lo", sh_n_rest, el_n_rest)
    bind_2bone_arm(arm_far_obj,  arm_obj, "arm_far_up",  "arm_far_lo",  sh_f_rest, el_f_rest)

    def rest_fwd_deg(bname):
        b = arm_data.bones[bname]
        dv = b.tail_local - b.head_local
        return math.degrees(math.atan2(dv.x * sign, -dv.z))

    rest_th_n, rest_sh_n, rest_ft_n = rest_fwd_deg("leg_near_th"), rest_fwd_deg("leg_near_sh"), rest_fwd_deg("foot_near")
    rest_th_f, rest_sh_f, rest_ft_f = rest_fwd_deg("leg_far_th"),  rest_fwd_deg("leg_far_sh"),  rest_fwd_deg("foot_far")
    rest_au_n, rest_al_n = rest_fwd_deg("arm_near_up"), rest_fwd_deg("arm_near_lo")
    rest_au_f, rest_al_f = rest_fwd_deg("arm_far_up"),  rest_fwd_deg("arm_far_lo")

    cam_data = bpy.data.cameras.new("Cam_Hurt")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_obj = bpy.data.objects.new("Cam_Hurt", cam_data)
    col.objects.link(cam_obj)
    cam_obj.location = (0.0, -5.0, CAM_Z_CENTER)
    cam_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = cam_obj
    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    pid_mats = {k: make_solid_emit_mat(f"PID_{k}", rgba) for k, rgba in PART_ID_COLORS.items()}
    mesh_objs = [o for o in col.objects if o.type == "MESH"]
    orig_mats = {o.name: list(o.data.materials) for o in mesh_objs}

    out_dir = os.path.join(WORK_DIR, "renders_4x_hurt", f"hurt_{vname}")
    os.makedirs(out_dir, exist_ok=True)

    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "QUATERNION"

    def set_world_y_rot(bname, deg_fwd):
        b = pb[bname]
        q_world = Euler((0.0, math.radians(deg_fwd * sign), 0.0), "XYZ").to_quaternion()
        m_rest = b.bone.matrix_local.to_3x3()
        b.rotation_quaternion = (m_rest.inverted() @ q_world.to_matrix() @ m_rest).to_quaternion()

    def set_world_loc(bname, dx=0.0, dy=0.0, dz=0.0):
        b = pb[bname]
        m_rest = b.bone.matrix_local.to_3x3()
        b.location = m_rest.inverted() @ Vector((dx, dy, dz))

    ANKLE_Z_FLAT = 0.092
    TORSO_M = 53.3 * M_PER_SPX
    local_grip_d_3d = Vector((LOCAL_GRIP_D[0] * sign, +0.003, LOCAL_GRIP_D[1]))
    local_grip_c_3d = Vector((LOCAL_GRIP_C[0] * sign, -0.003, LOCAL_GRIP_C[1]))
    local_tip_3d    = Vector((0.0, 0.0, +0.765))

    def pose_frame(f_idx):
        (hip_dx_spx, hip_drop_spx, lean_deg, head_tilt,
         rf_dx_spx, ff_dx_spx, ff_lift_spx,
         grip_rx_spx, grip_ry_spx, blade_deg,
         axial_twist_deg, tilt_cam_deg,
         off_blend, off_rx_spx, off_ry_spx,
         sc_behind, hair_back_deg, coat_back_deg) = HURT_8F[f_idx]

        # Hide extra streaming side-hair on calm return frame f08 so STAY silhouette stays crisp
        show_recoil_hair = (abs(hair_back_deg) >= 8.0)
        hair_recoil.hide_render = not show_recoil_hair
        hair_recoil.hide_viewport = not show_recoil_hair

        hip_x = hip_dx_spx * M_PER_SPX * sign
        hip_z = hip_z_stay - hip_drop_spx * M_PER_SPX
        root_dx = hip_x - stay_pelv_raw[0]
        root_dz = hip_z - hip_z_stay
        set_world_loc("root", dx=root_dx, dz=root_dz)
        pb["root"].rotation_quaternion = (1, 0, 0, 0)
        pb["pelvis"].location = Vector((0.0, 0.0, 0.0))
        pb["pelvis"].rotation_quaternion = (1, 0, 0, 0)

        set_world_y_rot("stay_upper", lean_deg)
        set_world_y_rot("stay_head", -(lean_deg - head_tilt))
        set_world_y_rot("stay_hair", hair_back_deg)
        set_world_y_rot("coat_back", coat_back_deg)

        # Exact 2-bone IK for BOTH stiletto legs with flat-sole ground lock!
        hip_near_w = (hip_x - 0.055 * sign, hip_z)
        hip_far_w  = (hip_x + 0.055 * sign, hip_z)
        rear_an_w  = (rf_dx_spx * M_PER_SPX * sign, ANKLE_Z_FLAT)
        front_an_w = (ff_dx_spx * M_PER_SPX * sign, ANKLE_Z_FLAT + ff_lift_spx * M_PER_SPX)

        kn_n_w, an_n_w = solve_ik_2bone_xz(hip_near_w, rear_an_w,  THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)
        kn_f_w, an_f_w = solve_ik_2bone_xz(hip_far_w,  front_an_w, THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)

        def apply_leg_ik(b_th, b_sh, b_ft, r_th, r_sh, r_ft, p_h, p_k, p_a, ft_world_deg):
            th_fwd = math.degrees(math.atan2((p_k[0] - p_h[0]) * sign, -(p_k[1] - p_h[1])))
            sh_fwd = math.degrees(math.atan2((p_a[0] - p_k[0]) * sign, -(p_a[1] - p_k[1])))
            kn_flex = th_fwd - sh_fwd
            set_world_y_rot(b_th, r_th - th_fwd)
            set_world_y_rot(b_sh, (r_sh - r_th) + kn_flex)
            set_world_y_rot(b_ft, -((ft_world_deg - sh_fwd) - (r_ft - r_sh)))

        ft_front_deg = FLAT_FOOT_WORLD_DEG + (12.0 if ff_lift_spx > 1.0 else 0.0)
        apply_leg_ik("leg_near_th", "leg_near_sh", "foot_near", rest_th_n, rest_sh_n, rest_ft_n,
                     hip_near_w, kn_n_w, an_n_w, FLAT_FOOT_WORLD_DEG)
        apply_leg_ik("leg_far_th",  "leg_far_sh",  "foot_far",  rest_th_f, rest_sh_f, rest_ft_f,
                     hip_far_w,  kn_f_w, an_f_w, ft_front_deg)

        # Floor lock: snap lowest vertex of rear stiletto sole onto Z=0.000m (exact y=208)!
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        ev_n = leg_near.evaluated_get(deps)
        me_n = ev_n.to_mesh()
        min_z_rear = min((ev_n.matrix_world @ v.co).z for v in me_n.vertices)
        ev_n.to_mesh_clear()
        set_world_loc("root", dx=root_dx, dz=root_dz - min_z_rear)
        hip_z_locked = hip_z - min_z_rear

        # TRUE 3D SCISSOR PLACEMENT (ZERO BODY/LEG CLIPPING!)
        # In front guard (not sc_behind), place Grip D at Y=-0.54m so the entire pitched 3D scissor
        # (including its receding downward tip at Y~-0.16m) stays 100% cleanly in front of Head/Torso/Legs!
        grip_d_y = +0.065 if sc_behind else -0.540
        grip_d_3d = Vector((
            hip_x + grip_rx_spx * M_PER_SPX * sign,
            grip_d_y,
            hip_z_locked - grip_ry_spx * M_PER_SPX,
        ))
        R_3d = make_weapon_rot_matrix(blade_deg, axial_twist_deg, tilt_cam_deg, sign)
        sc_root.rotation_quaternion = R_3d.to_quaternion()
        sc_root.location = grip_d_3d - (R_3d @ local_grip_d_3d)

        grip_c_3d = sc_root.location + (R_3d @ local_grip_c_3d)
        tip_3d    = sc_root.location + (R_3d @ local_tip_3d)
        grip_d_w = (grip_d_3d.x, grip_d_3d.z)
        grip_c_w = (grip_c_3d.x, grip_c_3d.z)

        # Exact 2-bone IK for REAL Hand-Painted OL Arms with seamless shoulder attachment & 3D depth layering!
        lean_r = math.radians(lean_deg)
        # Rotate true Stay shoulder offsets around pelvis by `lean_deg` so sleeves connect cleanly to torso!
        sh_n_lx = (-0.155 if sc_behind else -0.105) * sign
        sh_n_lz = +0.395
        sh_f_lx = (+0.145 if sc_behind else +0.105) * sign
        sh_f_lz = +0.390
        cl, sl = math.cos(lean_r), math.sin(lean_r)
        sh_near_w = (hip_x + sh_n_lx * cl + sh_n_lz * sl * sign,
                     hip_z_locked - sh_n_lx * sl * sign + sh_n_lz * cl)
        sh_far_w  = (hip_x + sh_f_lx * cl + sh_f_lz * sl * sign,
                     hip_z_locked - sh_f_lx * sl * sign + sh_f_lz * cl)

        def apply_real_arm_ik(b_up, b_lo, sh_rest, r_up, r_lo, p_sh, p_el, p_ha, y_shift=0.0):
            set_world_loc(b_up, dx=(p_sh[0] - sh_rest[0]), dy=y_shift, dz=(p_sh[1] - sh_rest[1]))
            up_fwd = math.degrees(math.atan2((p_el[0] - p_sh[0]) * sign, -(p_el[1] - p_sh[1])))
            lo_fwd = math.degrees(math.atan2((p_ha[0] - p_el[0]) * sign, -(p_ha[1] - p_el[1])))
            set_world_y_rot(b_up, r_up - up_fwd)
            set_world_y_rot(b_lo, (r_lo - r_up) - (lo_fwd - up_fwd))

        # Near Right Arm + Fist: IN FRONT of Near Ring D (grip_d_y - 0.035)!
        el_near_w, ha_near_w = solve_ik_2bone_xz(sh_near_w, grip_d_w, UARM_N_M, FARM_N_M, sign, bend_dir=-1.0)
        arm_n_tgt_y = -0.105 if sc_behind else (grip_d_y - 0.035)
        apply_real_arm_ik("arm_near_up", "arm_near_lo", sh_n_rest, rest_au_n, rest_al_n,
                          sh_near_w, el_near_w, ha_near_w, y_shift=(arm_n_tgt_y - (-0.155)))
        fist_near_obj.location = Vector((ha_near_w[0], arm_n_tgt_y - 0.015, ha_near_w[1]))
        fist_near_obj.rotation_quaternion = R_3d.to_quaternion()

        # Far Left Arm + Fist: BEHIND the 3D scissor blade gripping Far Ring C (grip_c_3d.y + 0.025)!
        free_tgt_w = (sh_far_w[0] + off_rx_spx * M_PER_SPX * sign,
                      sh_far_w[1] - off_ry_spx * M_PER_SPX)
        off_tgt_w = (
            free_tgt_w[0] * (1.0 - off_blend) + grip_c_w[0] * off_blend,
            free_tgt_w[1] * (1.0 - off_blend) + grip_c_w[1] * off_blend,
        )
        el_far_w, ha_far_w = solve_ik_2bone_xz(sh_far_w, off_tgt_w, UARM_F_M, FARM_F_M, sign, bend_dir=-1.0)
        if off_blend >= 0.7 and not sc_behind:
            arm_f_tgt_y = grip_c_3d.y + 0.028  # Cleanly behind near blade, wrapping far ring C!
        else:
            arm_f_tgt_y = +0.042
        apply_real_arm_ik("arm_far_up", "arm_far_lo", sh_f_rest, rest_au_f, rest_al_f,
                          sh_far_w, el_far_w, ha_far_w, y_shift=(arm_f_tgt_y - (+0.042)))
        fist_far_obj.location = Vector((ha_far_w[0], arm_f_tgt_y - 0.005, ha_far_w[1]))
        fist_far_obj.rotation_quaternion = R_3d.to_quaternion()

        bpy.context.view_layer.update()
        r_err = math.hypot(ha_near_w[0] - grip_d_w[0], ha_near_w[1] - grip_d_w[1])
        l_err = math.hypot(ha_far_w[0] - grip_c_w[0], ha_far_w[1] - grip_c_w[1]) if off_blend >= 0.9 else 0.0
        assert r_err <= 0.008 and l_err <= 0.012, f"[HURT_3D_GATE] f{f_idx+1:02d} Grip error: R={r_err:.4f}m L={l_err:.4f}m"
        assert tip_3d.z >= -0.020, f"[HURT_3D_GATE] f{f_idx+1:02d} Scissor tip clipped below floor! tip_z={tip_3d.z:+.4f}m"
        return min_z_rear, r_err, l_err, tip_3d.z, tip_3d.y, grip_c_3d.y - grip_d_3d.y

    for fi in range(len(HURT_8F)):
        mz, r_err, l_err, tip_z, tip_y, gc_dy = pose_frame(fi)
        use_hurt_face = (fi <= 5)  # f01..f06: strained/wincing hurt expression; f07..f08: open eyes recovering!
        print(f"[{vname} f{fi+1:02d}] face={'HURT' if use_hurt_face else 'STAY'} | rear_snap={mz:+.4f}m | grip_err R={r_err:.4f}m L={l_err:.4f}m | tip_z={tip_z:+.3f}m tip_y={tip_y:+.3f}m | dY_C={gc_dy:+.3f}m")

        for o in mesh_objs:
            o.data.materials.clear()
            if o is stay_objs["Head"]:
                o.data.materials.append(mat_head_hurt if use_hurt_face else mat_head_normal)
            else:
                for m in orig_mats[o.name]:
                    o.data.materials.append(m)
        scene.render.filepath = os.path.join(out_dir, f"color_{fi+1:02d}.png")
        bpy.ops.render.render(write_still=True)

        old_samples = getattr(scene.eevee, "taa_render_samples", 8)
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 1
        for o in mesh_objs:
            o.data.materials.clear()
            o.data.materials.append(pid_mats[o["part_type"]])
        scene.render.filepath = os.path.join(out_dir, f"partid_{fi+1:02d}.png")
        bpy.ops.render.render(write_still=True)
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = old_samples

    print(f"DONE {vname}: 8f hurt rendered to {out_dir}")


if __name__ == "__main__":
    argv = sys.argv
    views = ["right", "left"]
    if "--views" in argv:
        idx = argv.index("--views")
        views = argv[idx + 1:]
    for v in views:
        build_and_render_view(v)
