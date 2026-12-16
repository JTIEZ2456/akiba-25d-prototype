"""
OL 4.3-Head — Step 8B (v7): Attack 1 Windup / Low-Crouch Draw-Back 3D Blender Rig & 4x Render (8f)
Strictly imports Single Source of Truth constants, real hand-painted meshes, and `[ASSET_CONTRACT_GATE]`
from `ol_43head_rig_common.py`:
  - ZERO procedural arms (uses real `OL_43Head_Arm_{Near,Far}.obj` + `*_tex_3d_band.png`).
  - ZERO procedural hair (uses real fanned `OL_RunSide_HairBack_Side.obj` + `HairBack_Side_tex_3d.png` at full 1.0x volume,
    100% exact color match to `Head_Side_tex_3d.png`!).
  - Exact verified flat-sole stiletto feet (`FLAT_FOOT_WORLD_DEG = +45.0 deg`).
  - Low-slung coiled blade finish at `+202 deg` (`-22 deg` below -X) matching user's green indicator line.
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
    verify_asset_contract_gate, make_3d_steel_mat, sculpt_slender_scissor_blade, create_scifi_pivot_hub,
)

# 8-Frame Keyframe Table (with natural hair follow-through `hair_pitch_deg`):
# (hip_dx_spx, hip_drop_spx, lean_deg, head_tilt_deg,
#  ff_dx_spx, ff_lift_spx, gripD_rx_spx, gripD_ry_spx, blade_deg,
#  off_blend, off_rx_spx, off_ry_spx, sc_behind, use_side_upper, hair_pitch_deg)
ATK1_8F = [
    # f01: (Replaced verbatim by real approved STAY f01 in Step 8C!)
    ( 0.0,  0.0,   0.0,  0.0,    0.0,  0.0,  -26.0, -14.0,   +49.0,   0.00, +28.0, +34.0, True,  False,   0.0),
    # f02: STEP LAUNCH & LIFT (3/4 STAY upper tilting +10d, scissors lifting BEHIND shoulder at +82d)
    (+6.0,  5.0, +10.0, +2.0,  +12.0,  8.0,  -16.0, -28.0,   +82.0,   0.65, +12.0, +16.0, True,  False,   0.0),
    # f03: OVERHEAD CATCH (turn into side profile, blade +124d swinging into foreground, hair trailing up +6d)
    (+15.0, 14.0, +24.0, +5.0,  +26.0,  5.0,   -8.0, -32.0,  +124.0,   1.00,   0.0,   0.0, False, True,   +6.0),
    # f04: FRONT STOMP & WHIP (+36spx bent-knee lunge stomp, +35d lean, blade +162d, hair streaming 0d)
    (+22.0, 24.0, +35.0, +6.0,  +36.0,  0.0,    0.0, -16.0,  +162.0,   1.00,   0.0,   0.0, False, True,    0.0),
    # f05: LOW PRESS & DROP (+42d lean, blade dropping below horizontal +186d, hair settling -5d)
    (+25.0, 31.0, +42.0, +6.0,  +36.0,  0.0,   +6.0, -10.0,  +186.0,   1.00,   0.0,   0.0, False, True,   -5.0),
    # f06: DEEP CROUCH SINK OVERSHOOT (+47d lean, blade dips lowest +206d, hair cascading -11d)
    (+27.0, 36.0, +47.0, +5.0,  +36.0,  0.0,   +8.0,  -6.0,  +206.0,   1.00,   0.0,   0.0, False, True,  -11.0),
    # f07: COIL SETTLE (+46d lean, blade +203d, hair settling -9d)
    (+26.5, 34.5, +46.0, +5.0,  +36.0,  0.0,   +7.5,  -7.0,  +203.0,   1.00,   0.0,   0.0, False, True,   -9.0),
    # f08: FINAL COIL LOCK (+45d crouch, blade +202d = -22d below -X, 2-hand LOCK, natural cascading hair -8d!)
    (+26.0, 34.0, +45.0, +5.0,  +36.0,  0.0,   +7.0,  -7.0,  +202.0,   1.00,   0.0,   0.0, False, True,   -8.0),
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


def create_coat_lining_bridge(name, col, sign, mat_lining):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    nx, nz = 5, 4
    verts = []
    for j in range(nz):
        tv = j / (nz - 1)
        row = []
        for i in range(nx):
            tu = i / (nx - 1)
            x_top = (-0.16 + tu * (-0.44)) * sign
            z_top = 0.74 + tu * (-0.06)
            x_bot = (-0.12 + tu * (-0.36)) * sign
            z_bot = 0.54 + tu * (-0.12)
            row.append(bm.verts.new((x_bot + tv * (x_top - x_bot), 0.112, z_bot + tv * (z_top - z_bot))))
        verts.append(row)
    for j in range(nz - 1):
        for i in range(nx - 1):
            v00, v10 = verts[j][i], verts[j][i + 1]
            v11, v01 = verts[j + 1][i + 1], verts[j + 1][i]
            if sign > 0:
                bm.faces.new((v00, v10, v11, v01))
            else:
                bm.faces.new((v00, v01, v11, v10))
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    ext_v = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_v, vec=(0.0, 0.014, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_lining)
    obj["part_type"] = "Coat_InnerBack"
    return obj


def rotate_mesh_around_xz(obj, pivot_xz, deg_ccw_in_facing, sign):
    """Rotate mesh vertices in XZ around `pivot_xz` (positive = tip swings UP, negative = tip cascades DOWN!)."""
    ang = math.radians(deg_ccw_in_facing)
    c, s = math.cos(ang), math.sin(ang)
    px, pz = pivot_xz
    for v in obj.data.vertices:
        dx = (v.co.x - px) * sign
        dz = v.co.z - pz
        # For trailing hair (-X*sign), rotating by -ang around +Y swings tip DOWN (-Z)!
        nx = dx * c + dz * s
        nz = -dx * s + dz * c
        v.co.x = px + nx * sign
        v.co.z = pz + nz
    obj.data.update()


def build_and_render_view(vname):
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0
    scene = reset_scene()

    col = bpy.data.collections.new(f"OL_Atk1_{vname}")
    scene.collection.children.link(col)

    stay_parts_dir = os.path.join(WORK_DIR, "parts", vname)
    side_parts_dir = os.path.join(SIDE_DIR, "parts", vname)
    stay_mesh_dir  = os.path.join(WORK_DIR, "meshes", vname)
    side_mesh_dir  = os.path.join(SIDE_DIR, "meshes", vname)

    mat_sc_c = make_3d_steel_mat(f"Mat_ScissorD1_C_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex_d1.png"), sign)
    mat_sc_d = make_3d_steel_mat(f"Mat_ScissorD1_D_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex_d1.png"), sign)

    mat_skin_near  = make_solid_emit_mat("Mat_Skin_Near", (0.95, 0.74, 0.65, 1.0))
    mat_skin_shd   = make_solid_emit_mat("Mat_Skin_Shd",  (0.76, 0.54, 0.48, 1.0))
    mat_skin_far   = make_solid_emit_mat("Mat_Skin_Far",  (0.86, 0.64, 0.56, 1.0))
    mat_stock_near = make_solid_emit_mat("Mat_Stock_N",   (0.17, 0.12, 0.16, 1.0))
    mat_stock_far  = make_solid_emit_mat("Mat_Stock_F",   (0.12, 0.09, 0.13, 1.0))
    mat_steel      = make_solid_emit_mat("Mat_Steel",     (0.66, 0.69, 0.78, 1.0))
    mat_purple     = make_solid_emit_mat("Mat_Purple",    (0.42, 0.24, 0.72, 1.0))
    mat_lining     = make_solid_emit_mat("Mat_Lining",    (0.32, 0.18, 0.52, 1.0))

    # 1. Load STAY 3/4 Upper Body (used on f02 transition)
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

    # 2. Load RUN Side-Profile Upper Body + REAL Hand-Painted Layered HairBack_Side (100% EXACT COLOR MATCH!)
    side_pelv_raw = side_px_to_xz(*SIDE_PELVIS_PX, flip)
    stay_pelv_raw = px_to_xz(*STAY_PELVIS_PX, flip)
    side_neck_raw = side_px_to_xz(*SIDE_NECK_PX, flip)
    side_neck_rel = (
        stay_pelv_raw[0] + (side_neck_raw[0] - side_pelv_raw[0]) * SIDE_UPPER_SCALE,
        stay_pelv_raw[1] + (side_neck_raw[1] - side_pelv_raw[1]) * SIDE_UPPER_SCALE,
    )
    hair_nape_raw = side_px_to_xz(645, 315, flip)
    hair_nape_rel = (
        stay_pelv_raw[0] + (hair_nape_raw[0] - side_pelv_raw[0]) * SIDE_UPPER_SCALE,
        stay_pelv_raw[1] + (hair_nape_raw[1] - side_pelv_raw[1]) * SIDE_UPPER_SCALE,
    )

    side_upper_specs = [
        ("Coat_Under_Side", "Coat_InnerBack", +0.115),
        ("Coat_Outer_Side", "Coat_L",         +0.080),
        ("Torso_Side",      "Torso",          -0.010),
        ("Head_Side",       "Head",           -0.045),
    ]
    side_objs = {}
    for pname, ptype, y_tgt in side_upper_specs:
        m_part = make_tex_mat(f"Mat_Side_{pname}_{vname}", os.path.join(side_parts_dir, f"{pname}_tex_3d.png"))
        obj = import_part_obj(os.path.join(side_mesh_dir, f"OL_RunSide_{pname}.obj"),
                              f"Side_{pname}", col, [m_part], ptype)
        cur_y = sum(v.co.y for v in obj.data.vertices) / max(1, len(obj.data.vertices))
        scale_and_shift_mesh(obj, side_pelv_raw, cur_y, SIDE_UPPER_SCALE, stay_pelv_raw, y_tgt)
        side_objs[pname] = obj

    # REAL Hand-Painted HairBack_Side (2 fanned natural layers of the EXACT SAME real `HairBack_Side_tex_3d.png`!)
    # Full 1.02x scale anchored right at `hair_nape_rel` -> rich volume, ZERO color mismatch, ZERO procedural sausage!
    m_hair_side = make_tex_mat(f"Mat_Real_HairSide_{vname}", os.path.join(side_parts_dir, "HairBack_Side_tex_3d.png"))
    hair_main = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_HairBack_Side.obj"),
                                "Side_HairBack_Main", col, [m_hair_side], "HairBack")
    cur_yh1 = sum(v.co.y for v in hair_main.data.vertices) / max(1, len(hair_main.data.vertices))
    scale_and_shift_mesh(hair_main, hair_nape_raw, cur_yh1, 1.00, hair_nape_rel, +0.138)
    side_objs["HairBack_Side"] = hair_main

    hair_low = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_HairBack_Side.obj"),
                               "Side_HairBack_Low", col, [m_hair_side], "HairBack")
    cur_yh2 = sum(v.co.y for v in hair_low.data.vertices) / max(1, len(hair_low.data.vertices))
    scale_and_shift_mesh(hair_low, hair_nape_raw, cur_yh2, 0.96, (hair_nape_rel[0] + 0.015 * sign, hair_nape_rel[1] - 0.025), +0.152)
    # Fan the lower real hair curtain gently downward (-18 deg) for rich, natural layered hair volume!
    rotate_mesh_around_xz(hair_low, hair_nape_rel, -18.0, sign)
    side_objs["HairBack_Low"] = hair_low

    coat_bridge = create_coat_lining_bridge("Side_Coat_Bridge", col, sign, mat_lining)
    scale_and_shift_mesh(coat_bridge, side_pelv_raw, 0.112, SIDE_UPPER_SCALE, stay_pelv_raw, +0.110)
    side_objs["Coat_Bridge"] = coat_bridge

    # 3. Load Verified Side-Profile Stiletto Legs (from `ol_43head_rig_common.py`!)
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

    # 4. Load Real 3D Giant Scissors + D1 Slender Sculpt & CNC Pivot Hub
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
    for sobj, y_off in ((sc_d, -0.008), (sc_c, +0.008), (sc_p, 0.0)):
        sobj.parent = sc_root
        sobj.location = (0.0, y_off, 0.0)

    # 5. Load REAL Hand-Painted OL Arms (`OL_43Head_Arm_{Near,Far}.obj` + `*_tex_3d_band.png`)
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

    # MANDATORY HARD GATE: Verify real hand-painted arms & side hair BEFORE building rig or rendering!
    verify_asset_contract_gate(arm_near_obj, arm_far_obj, [hair_main, hair_low])

    # 6. Build Armature
    arm_data = bpy.data.armatures.new(f"ARM_Atk1_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_Atk1_{vname}", arm_data)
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
    stay_neck = px_to_xz(*STAY_NECK_PX, flip)
    add_bone("stay_head", stay_neck, (stay_neck[0], stay_neck[1] + 0.35), -0.04, "stay_upper")

    add_bone("side_upper", stay_pelv_raw, side_neck_rel, 0.0, "pelvis")
    add_bone("side_head", side_neck_rel, (side_neck_rel[0], side_neck_rel[1] + 0.35), -0.045, "side_upper")
    add_bone("side_hair", hair_nape_rel, (hair_nape_rel[0] - 0.35 * sign, hair_nape_rel[1]), +0.145, "side_head")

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

    for pname, obj in stay_objs.items():
        bind_single(obj, "stay_head" if pname == "Head" else "stay_upper")
    for pname, obj in side_objs.items():
        if pname == "Head_Side":
            bind_single(obj, "side_head")
        elif pname in ("HairBack_Side", "HairBack_Low"):
            bind_single(obj, "side_hair")
        else:
            bind_single(obj, "side_upper")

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

    cam_data = bpy.data.cameras.new("Cam_Atk1")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_obj = bpy.data.objects.new("Cam_Atk1", cam_data)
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

    out_dir = os.path.join(WORK_DIR, "renders_4x_atk1_d1", f"atk1_{vname}")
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

    REAR_ANKLE_X_FIXED = -26.0 * M_PER_SPX * sign
    FRONT_ANKLE_X_STAY = +28.0 * M_PER_SPX * sign
    ANKLE_Z_FLAT       = 0.092
    TORSO_M = 53.3 * M_PER_SPX

    def pose_frame(f_idx):
        (hip_dx_spx, hip_drop_spx, lean_deg, head_tilt,
         ff_dx_spx, ff_lift_spx, grip_rx_spx, grip_ry_spx, blade_deg,
         off_blend, off_rx_spx, off_ry_spx, sc_behind, use_side_upper, hair_pitch_deg) = ATK1_8F[f_idx]

        for o in stay_objs.values():
            o.hide_render = use_side_upper
            o.hide_viewport = use_side_upper
        for o in side_objs.values():
            o.hide_render = not use_side_upper
            o.hide_viewport = not use_side_upper

        hip_x = hip_dx_spx * M_PER_SPX * sign
        hip_z = hip_z_stay - hip_drop_spx * M_PER_SPX
        root_dx = hip_x - stay_pelv_raw[0]
        root_dz = hip_z - hip_z_stay
        set_world_loc("root", dx=root_dx, dz=root_dz)
        pb["root"].rotation_quaternion = (1, 0, 0, 0)
        pb["pelvis"].location = Vector((0.0, 0.0, 0.0))
        pb["pelvis"].rotation_quaternion = (1, 0, 0, 0)

        if not use_side_upper:
            set_world_y_rot("stay_upper", lean_deg)
            set_world_y_rot("stay_head", -(lean_deg - head_tilt))
        else:
            delta_side = lean_deg - 40.6
            set_world_y_rot("side_upper", delta_side)
            set_world_y_rot("side_head", -delta_side + (head_tilt - 4.0))
            set_world_y_rot("side_hair", hair_pitch_deg)

        # Exact 2-bone IK for BOTH legs with verified flat-sole `FLAT_FOOT_WORLD_DEG = +45.0`!
        hip_near_w = (hip_x - 0.055 * sign, hip_z)
        hip_far_w  = (hip_x + 0.055 * sign, hip_z)
        rear_an_w  = (REAR_ANKLE_X_FIXED, ANKLE_Z_FLAT)
        front_an_w = (FRONT_ANKLE_X_STAY + ff_dx_spx * M_PER_SPX * sign,
                      ANKLE_Z_FLAT + ff_lift_spx * M_PER_SPX)

        kn_n_w, an_n_w = solve_ik_2bone_xz(hip_near_w, rear_an_w,  THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)
        kn_f_w, an_f_w = solve_ik_2bone_xz(hip_far_w,  front_an_w, THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)

        def apply_leg_ik(b_th, b_sh, b_ft, r_th, r_sh, r_ft, p_h, p_k, p_a, ft_world_deg):
            th_fwd = math.degrees(math.atan2((p_k[0] - p_h[0]) * sign, -(p_k[1] - p_h[1])))
            sh_fwd = math.degrees(math.atan2((p_a[0] - p_k[0]) * sign, -(p_a[1] - p_k[1])))
            kn_flex = th_fwd - sh_fwd
            set_world_y_rot(b_th, r_th - th_fwd)
            set_world_y_rot(b_sh, (r_sh - r_th) + kn_flex)
            set_world_y_rot(b_ft, -((ft_world_deg - sh_fwd) - (r_ft - r_sh)))

        ft_front_deg = FLAT_FOOT_WORLD_DEG + (14.0 if ff_lift_spx > 1.0 else 0.0)
        apply_leg_ik("leg_near_th", "leg_near_sh", "foot_near", rest_th_n, rest_sh_n, rest_ft_n,
                     hip_near_w, kn_n_w, an_n_w, FLAT_FOOT_WORLD_DEG)
        apply_leg_ik("leg_far_th",  "leg_far_sh",  "foot_far",  rest_th_f, rest_sh_f, rest_ft_f,
                     hip_far_w,  kn_f_w, an_f_w, ft_front_deg)

        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        ev_n = leg_near.evaluated_get(deps)
        me_n = ev_n.to_mesh()
        min_z_rear = min((ev_n.matrix_world @ v.co).z for v in me_n.vertices)
        ev_n.to_mesh_clear()
        set_world_loc("root", dx=root_dx, dz=root_dz - min_z_rear)
        hip_z_locked = hip_z - min_z_rear

        grip_d_w = (hip_x + grip_rx_spx * M_PER_SPX * sign,
                    hip_z_locked - grip_ry_spx * M_PER_SPX)
        rot_y_sc = -math.radians(blade_deg - 90.0) * sign
        sc_root.rotation_euler = (0.0, rot_y_sc, 0.0)
        lx_d, lz_d = LOCAL_GRIP_D[0] * sign, LOCAL_GRIP_D[1]
        cy, sy = math.cos(rot_y_sc), math.sin(rot_y_sc)
        sc_y = +0.065 if sc_behind else -0.125
        sc_root.location = Vector((grip_d_w[0] - (lx_d * cy + lz_d * sy), sc_y,
                                   grip_d_w[1] - (-lx_d * sy + lz_d * cy)))

        lx_c, lz_c = LOCAL_GRIP_C[0] * sign, LOCAL_GRIP_C[1]
        grip_c_w = (sc_root.location.x + lx_c * cy + lz_c * sy,
                    sc_root.location.z - lx_c * sy + lz_c * cy)

        # Exact 2-bone IK for REAL Hand-Painted OL Arms (`OL_43Head_Arm_{Near,Far}.obj`)!
        lean_r = math.radians(lean_deg)
        sh_base = (hip_x + TORSO_M * math.sin(lean_r) * sign,
                   hip_z_locked + TORSO_M * math.cos(lean_r))
        sh_near_w = (sh_base[0] - 0.055 * sign, sh_base[1] - 0.020)
        sh_far_w  = (sh_base[0] + 0.055 * sign, sh_base[1] - 0.020)

        def apply_real_arm_ik(b_up, b_lo, sh_rest, r_up, r_lo, p_sh, p_el, p_ha, y_shift=0.0):
            set_world_loc(b_up, dx=(p_sh[0] - sh_rest[0]), dy=y_shift, dz=(p_sh[1] - sh_rest[1]))
            up_fwd = math.degrees(math.atan2((p_el[0] - p_sh[0]) * sign, -(p_el[1] - p_sh[1])))
            lo_fwd = math.degrees(math.atan2((p_ha[0] - p_el[0]) * sign, -(p_ha[1] - p_el[1])))
            set_world_y_rot(b_up, r_up - up_fwd)
            set_world_y_rot(b_lo, (r_lo - r_up) - (lo_fwd - up_fwd))

        el_near_w, ha_near_w = solve_ik_2bone_xz(sh_near_w, grip_d_w, UARM_N_M, FARM_N_M, sign, bend_dir=-1.0)
        apply_real_arm_ik("arm_near_up", "arm_near_lo", sh_n_rest, rest_au_n, rest_al_n,
                          sh_near_w, el_near_w, ha_near_w, y_shift=(+0.050 if sc_behind else 0.0))
        arm_n_y = -0.105 if sc_behind else -0.155
        fist_near_obj.location = Vector((ha_near_w[0], arm_n_y - 0.012, ha_near_w[1]))
        fist_near_obj.rotation_euler = (0.0, rot_y_sc, 0.0)

        free_tgt_w = (sh_far_w[0] + off_rx_spx * M_PER_SPX * sign,
                      sh_far_w[1] - off_ry_spx * M_PER_SPX)
        off_tgt_w = (
            free_tgt_w[0] * (1.0 - off_blend) + grip_c_w[0] * off_blend,
            free_tgt_w[1] * (1.0 - off_blend) + grip_c_w[1] * off_blend,
        )
        el_far_w, ha_far_w = solve_ik_2bone_xz(sh_far_w, off_tgt_w, UARM_F_M, FARM_F_M, sign,
                                               bend_dir=+1.0 if off_blend >= 0.9 else -1.0)
        apply_real_arm_ik("arm_far_up", "arm_far_lo", sh_f_rest, rest_au_f, rest_al_f,
                          sh_far_w, el_far_w, ha_far_w, y_shift=0.0)
        fist_far_y = -0.138 if (off_blend >= 0.9 and not sc_behind) else +0.040
        fist_far_obj.location = Vector((ha_far_w[0], fist_far_y, ha_far_w[1]))
        fist_far_obj.rotation_euler = (0.0, rot_y_sc, 0.0)

        bpy.context.view_layer.update()
        r_err = math.hypot(ha_near_w[0] - grip_d_w[0], ha_near_w[1] - grip_d_w[1])
        l_err = math.hypot(ha_far_w[0] - grip_c_w[0], ha_far_w[1] - grip_c_w[1]) if off_blend >= 0.9 else 0.0
        assert r_err <= 0.005 and l_err <= 0.005, f"[ASSET_CONTRACT_GATE] Grip error exceeded 5mm: R={r_err:.4f}, L={l_err:.4f}"
        return min_z_rear, r_err, l_err

    for fi in range(len(ATK1_8F)):
        mz, r_err, l_err = pose_frame(fi)
        print(f"[{vname} f{fi+1:02d}] rear_snap={mz:+.4f}m | grip_err R={r_err:.4f}m L={l_err:.4f}m")

        for o in mesh_objs:
            o.data.materials.clear()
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

    print(f"DONE {vname}: 8f rendered to {out_dir}")


if __name__ == "__main__":
    argv = sys.argv
    views = ["right", "left"]
    if "--views" in argv:
        idx = argv.index("--views")
        views = argv[idx + 1:]
    for v in views:
        build_and_render_view(v)
