"""
OL 4.3-Head — Step 12B (v1): JUMP 10-Frame 3D Blender Rig & 4x Render (right + left)
Translates the 6-keyframe jump reference (`1f -> 6f -> 7f -> 11f -> 16f -> 22f -> Land/Recover`)
into Akiba 2.5D's iconic 3/4 view for OL 4.3-Head:
  1. Expressive 3/4 `Stay_Upper` (full anime face, purple bangs, tie, billowing white lab coat
     + `Stay_HairBack` + 2 real hand-painted `HairBack_Side` trailing airflow curtains!).
  2. Real hand-painted straight side-facing OL stiletto legs (`OL_43Head_Leg_Far.obj` + `Leg_Far_tex_3d.png`)
     with flat ground-locked soles on grounded frames, tiptoe push-off on f03, and graceful pointed toes mid-air!
  3. Dynamic D1 Slender Giant Scissors with real pendulum weight & follow-through behind her back
     (dips low-back on squash/launch, trails behind on rise, floats UP-BACK on apex/fall, drops on landing —
     ZERO stiff blade-across-chest weirdness, ZERO chin/face clipping!).
  4. `Arm_Far` permanently locked behind torso (`Y = +0.048m`) with exact mathematical `Stay_Torso`
     shoulder tracking -> ZERO collar gap & ZERO chin/face overlap!
  5. Passes `verify_asset_contract_gate()` and `[JUMP_3D_GATE]` BEFORE rendering.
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
    SIDE_PELVIS_PX, SIDE_UPPER_SCALE, LOCAL_GRIP_D, LOCAL_GRIP_C,
    px_to_xz, side_px_to_xz, make_tex_mat, make_solid_emit_mat, import_part_obj,
    scale_and_shift_mesh, solve_ik_2bone_xz, bind_2bone_arm, bind_leg,
    verify_asset_contract_gate, make_3d_steel_mat, sculpt_slender_scissor_blade, create_scifi_pivot_hub,
)


def make_tinted_tex_mat(name, tex_path, brightness=1.0):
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
    if abs(brightness - 1.0) > 1e-3:
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "SCALE"
        mul.inputs["Scale"].default_value = brightness
        nt.links.new(tex.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs["Vector"], emit.inputs["Color"])
    else:
        nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def rotate_mesh_around_xz(obj, pivot_xz, deg_ccw_in_facing, sign):
    ang = math.radians(deg_ccw_in_facing)
    c, s = math.cos(ang), math.sin(ang)
    px, pz = pivot_xz
    for v in obj.data.vertices:
        dx = (v.co.x - px) * sign
        dz = v.co.z - pz
        nx = dx * c + dz * s
        nz = -dx * s + dz * c
        v.co.x = px + nx * sign
        v.co.z = pz + nz
    obj.data.update()


# 10-Frame JUMP Keyframe Table:
# (tag, mode, hip_dx_spx, hip_z_m, lean_deg, head_tilt_deg,
#  r_ax_spx, r_ay_spx, r_shoe_tilt,   # grounded: r_ax=world_dx, r_ay=lift_spx; airborne: rel to hip (+ay = down)
#  f_ax_spx, f_ay_spx, f_shoe_tilt,   # launch:   rear grounded tiptoe, front airborne rel to hip!
#  handD_sh_x, handD_sh_y,            # Right hand (near/back shoulder) rel spx (+y = down)
#  blade_deg, yaw_deg, axial_twist_deg, tilt_cam_deg,
#  off_rx_spx, off_ry_spx,            # Left hand (far/front shoulder) rel spx (+y = down)
#  hair_deg, coat_deg, coat_front_deg, show_air_hair)
JUMP_10F = [
    # f01 [Ref 1f]: Replaced verbatim by real D1 STAY f01 in Step 12C!
    ("f01_ready",   "ground",  0.0, 0.630,   0.0,  0.0,
     -22.0,  0.0,  0.0,   +24.0,  0.0,  0.0,
     -18.0, +36.0,  +49.0,  0.0,  0.0,  0.0,  +26.0, +34.0,    0.0,   0.0,   0.0, False),

    # f02 [Ref 6f]: DEEP SPRING SQUASH — Compressed coil (+24d forward lean, hip_z 0.420m, wide-winged arms)!
    ("f02_squash",  "ground", -4.0, 0.420, +24.0, +2.0,
     -32.0,  0.0,  0.0,   +28.0,  0.0,  0.0,
     -28.0, +28.0,  +33.0, -6.0, +6.0, +3.0,  +42.0, +16.0,  +14.0, +28.0, +36.0, False),

    # f03 [Ref 7f]: EXPLOSIVE ARCHED LAUNCH — Back-arch bow (-8d lean!), straight tiptoe push -> single upward force line!
    ("f03_launch",  "launch", +3.0, 0.670,  -8.0, -8.0,
     -24.0,  6.0, +38.0,  +18.0, +32.0, +26.0,
     -24.0, +34.0,  +38.0, -4.0, +6.0, +3.0,  +34.0, -18.0,  -12.0,  +2.0,  +4.0, True),

    # f04 [Ref 11f]: RISING STRETCH BOW — S-curve upward stretch (-6d lean), lead knee high, trail leg swept back straight!
    ("f04_rise",    "air",    +3.0, 0.720,  -6.0, -6.0,
     -18.0, +58.0, +34.0, +20.0, +24.0, +24.0,
     -24.0, +34.0,  +40.0, -4.0, +6.0, +3.0,  +36.0, -24.0,  -14.0,  +2.0,  +4.0, True),

    # f05 [11->16f]: RISING DECEL — Spine begins curling into C-tuck (+6d), rear knee folds up!
    ("f05_decel",   "air",    +1.0, 0.750,  +6.0, -1.0,
     -26.0, +40.0, +26.0, +20.0, +27.0, +24.0,
     -26.0, +28.0,  +46.0, -2.0, +5.0, +3.0,  +36.0, -34.0,   +2.0, +12.0, +12.0, True),

    # f06 [Ref 16f]: APEX HANG-TIME C-TUCK — Compact athletic C-curve (+14d lean!), both knees tightly tucked, high wide arm!
    ("f06_apex",    "air",     0.0, 0.770, +14.0, +2.0,
     -26.0, +31.0, +24.0, +20.0, +26.0, +24.0,
     -28.0, +24.0,  +52.0,  0.0, +5.0, +3.0,  +34.0, -40.0,  +18.0, +22.0, +20.0, True),

    # f07 [16->22f]: FALL TURNOVER — Spine opens out (+4d), front landing leg unfolds, hair & coat whip HIGH UP!
    ("f07_turn",    "air",     0.0, 0.735,  +4.0, +4.0,
     -26.0, +36.0, +24.0, +18.0, +46.0, +26.0,
     -26.0, +24.0,  +55.0,  0.0, +6.0, +3.0,  +42.0, -32.0,  +28.0, +28.0, +24.0, True),

    # f08 [Ref 22f]: OPEN-CHEST DESCENT REACH (EXACT LEG SWITCH!) — Proud chest (-3d), front leg straight down, rear bent!
    ("f08_fall",    "air",     0.0, 0.695,  -3.0, +6.0,
     -28.0, +40.0, +24.0, +16.0, +59.0, +24.0,
     -26.0, +24.0,  +58.0,  0.0, +6.0, +3.0,  +46.0, -22.0,  +36.0, +36.0, +28.0, True),

    # f09 [LAND]: DEEP WEIGHTED CUSHION — Heavy impact absorption (+24d lean, hip_z 0.425m, coat cleanly above floor)!
    ("f09_land",    "ground", +3.0, 0.425, +24.0, +6.0,
     -32.0,  0.0,  0.0,   +30.0,  0.0,  0.0,
     -28.0, +28.0,  +33.0, -6.0, +6.0, +3.0,  +36.0, +22.0,  +12.0, +28.0, +38.0, False),

    # f10 [RECOVER]: ELASTIC RISE TO STAY — Smooth rebound back to STAY f01!
    ("f10_recover", "ground",  0.0, 0.585,  +5.0, +1.0,
     -24.0,  0.0,  0.0,   +26.0,  0.0,  0.0,
     -22.0, +35.0,  +47.0,  0.0, +3.0, +2.0,  +28.0, +32.0,   +2.0,  +4.0,  +6.0, False),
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
        v.co = Vector((v.co.x * 0.040, v.co.y * 0.028, v.co.z * 0.038))
        for f in v.link_faces:
            f.material_index = 0
    for fi, dz in enumerate([-0.020, -0.006, +0.006, +0.020]):
        rf = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in rf["verts"]:
            v.co = Vector((+0.014 + v.co.x * 0.020, -0.012 + v.co.y * 0.016, dz + v.co.z * 0.011))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1
    rt = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in rt["verts"]:
        v.co = Vector((-0.012 + v.co.x * 0.018, -0.014 + v.co.y * 0.014, +0.020 + v.co.z * 0.014))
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


def make_weapon_rot_matrix(blade_deg, yaw_deg, axial_twist_deg, tilt_cam_deg, sign):
    m_rz_loc = Matrix.Rotation(math.radians(axial_twist_deg * sign), 3, "Z")
    m_ry     = Matrix.Rotation(math.radians((90.0 - blade_deg) * sign), 3, "Y")
    m_rx     = Matrix.Rotation(math.radians(tilt_cam_deg), 3, "X")
    m_rz_yaw = Matrix.Rotation(math.radians(yaw_deg * sign), 3, "Z")
    return m_rz_yaw @ m_rx @ m_ry @ m_rz_loc


def build_and_render_view(vname):
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0
    scene = reset_scene()

    col = bpy.data.collections.new(f"OL_Jump_{vname}")
    scene.collection.children.link(col)

    stay_parts_dir = os.path.join(WORK_DIR, "parts", vname)
    side_parts_dir = os.path.join(SIDE_DIR, "parts", vname)
    stay_mesh_dir  = os.path.join(WORK_DIR, "meshes", vname)
    side_mesh_dir  = os.path.join(SIDE_DIR, "meshes", vname)

    mat_sc_c = make_3d_steel_mat(f"Mat_ScissorD1_C_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex_d1.png"), sign)
    mat_sc_d = make_3d_steel_mat(f"Mat_ScissorD1_D_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex_d1.png"), sign)

    mat_skin_near = make_solid_emit_mat("Mat_Skin_Near", (0.95, 0.74, 0.65, 1.0))
    mat_skin_shd  = make_solid_emit_mat("Mat_Skin_Shd",  (0.76, 0.54, 0.48, 1.0))
    mat_skin_far  = make_solid_emit_mat("Mat_Skin_Far",  (0.86, 0.64, 0.56, 1.0))

    # 1. Load Iconic 3/4 STAY Upper Body (full OL anime face, purple bangs, tie, billowing lab coat!)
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

    # 2 Lush Real Hand-Painted Trailing Airflow Hair Curtains behind Stay_HairBack (seated snugly at nape!)
    hair_nape_raw = side_px_to_xz(645, 315, flip)
    hair_nape_rel = (stay_neck_raw[0] - 0.055 * sign, stay_neck_raw[1] + 0.055)
    m_hair_side = make_tex_mat(f"Mat_Real_HairSide_{vname}", os.path.join(side_parts_dir, "HairBack_Side_tex_3d.png"))
    air_hair_objs = []
    for hname, hscale, (dx_s, dz_s), hy_tgt, hrot in (
        ("AirHair_Top", 0.90, (-0.005, -0.005), +0.155,  -4.0),
        ("AirHair_Low", 0.94, (+0.008, -0.028), +0.165, -20.0),
    ):
        hobj = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_HairBack_Side.obj"),
                               hname, col, [m_hair_side], "HairBack")
        cur_yh = sum(v.co.y for v in hobj.data.vertices) / max(1, len(hobj.data.vertices))
        anchor = (hair_nape_rel[0] + dx_s * sign, hair_nape_rel[1] + dz_s)
        scale_and_shift_mesh(hobj, hair_nape_raw, cur_yh, hscale, anchor, hy_tgt)
        if abs(hrot) > 0.1:
            rotate_mesh_around_xz(hobj, anchor, hrot, sign)
        air_hair_objs.append(hobj)

    # 2. Load REAL Hand-Painted Straight Side-Facing OL Stiletto Legs (`OL_43Head_Leg_Far.obj` + `Leg_Far_tex_3d.png`)
    leg_src_hip = (0.145 * sign, 0.650)
    leg_src_kn  = (0.228 * sign, 0.365)
    leg_src_an  = (0.305 * sign, 0.105)
    leg_src_ft  = (0.430 * sign, 0.035)
    REAL_LEG_SCALE = 1.00

    hip_z_stay = stay_pelv_raw[1] - 0.020
    hip_near_rest = (stay_pelv_raw[0] - 0.048 * sign, hip_z_stay)
    hip_far_rest  = (stay_pelv_raw[0] + 0.048 * sign, hip_z_stay)

    leg_tex_path = os.path.join(stay_parts_dir, "Leg_Far_tex_3d.png")
    m_leg_n = make_tinted_tex_mat(f"Mat_RealLeg_Near_{vname}", leg_tex_path, brightness=1.00)
    m_leg_f = make_tinted_tex_mat(f"Mat_RealLeg_Far_{vname}",  leg_tex_path, brightness=0.89)

    leg_near = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Leg_Far.obj"),
                               "Leg_Near", col, [m_leg_n], "Leg_Near")
    cur_yn = sum(v.co.y for v in leg_near.data.vertices) / max(1, len(leg_near.data.vertices))
    scale_and_shift_mesh(leg_near, leg_src_hip, cur_yn, REAL_LEG_SCALE, hip_near_rest, -0.048)

    leg_far = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Leg_Far.obj"),
                              "Leg_Far", col, [m_leg_f], "Leg_Far")
    cur_yf = sum(v.co.y for v in leg_far.data.vertices) / max(1, len(leg_far.data.vertices))
    scale_and_shift_mesh(leg_far, leg_src_hip, cur_yf, REAL_LEG_SCALE, hip_far_rest, +0.052)

    d_hk = Vector((leg_src_kn[0] - leg_src_hip[0], leg_src_kn[1] - leg_src_hip[1])) * REAL_LEG_SCALE
    d_ka = Vector((leg_src_an[0] - leg_src_kn[0],  leg_src_an[1] - leg_src_kn[1]))  * REAL_LEG_SCALE
    d_af = Vector((leg_src_ft[0] - leg_src_an[0],  leg_src_ft[1] - leg_src_an[1]))  * REAL_LEG_SCALE
    THIGH_LEN_M, SHIN_LEN_M = d_hk.length, d_ka.length

    kn_near_rest = (hip_near_rest[0] + d_hk.x, hip_near_rest[1] + d_hk.y)
    an_near_rest = (kn_near_rest[0]  + d_ka.x, kn_near_rest[1]  + d_ka.y)
    ft_near_rest = (an_near_rest[0]  + d_af.x, an_near_rest[1]  + d_af.y)
    kn_far_rest  = (hip_far_rest[0]  + d_hk.x, hip_far_rest[1]  + d_hk.y)
    an_far_rest  = (kn_far_rest[0]   + d_ka.x, kn_far_rest[1]   + d_ka.y)
    ft_far_rest  = (an_far_rest[0]   + d_af.x, an_far_rest[1]   + d_af.y)

    # 3. Load Real Articulated 3D D1 Slender Sci-Fi Scissors + CNC Pivot Hub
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
        sobj.rotation_mode = "XYZ"

    # 4. Load REAL Hand-Painted OL Arms (`OL_43Head_Arm_{Near,Far}.obj` + `*_tex_3d_band.png`)
    m_arm_n = make_tex_mat(f"Mat_Real_ArmN_{vname}", os.path.join(stay_parts_dir, "Arm_Near_tex_3d_band.png"))
    m_arm_f = make_tex_mat(f"Mat_Real_ArmF_{vname}", os.path.join(stay_parts_dir, "Arm_Far_tex_3d_band.png"))
    arm_near_obj = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Arm_Near.obj"),
                                   "Arm_Near", col, [m_arm_n], "Arm_Near")
    cur_yan = sum(v.co.y for v in arm_near_obj.data.vertices) / max(1, len(arm_near_obj.data.vertices))
    for v in arm_near_obj.data.vertices:
        v.co.y += (-0.115 - cur_yan)
    arm_near_obj.data.update()

    arm_far_obj = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Arm_Far.obj"),
                                  "Arm_Far", col, [m_arm_f], "Arm_Far")
    cur_yaf = sum(v.co.y for v in arm_far_obj.data.vertices) / max(1, len(arm_far_obj.data.vertices))
    for v in arm_far_obj.data.vertices:
        v.co.y += (+0.048 - cur_yaf)
    arm_far_obj.data.update()

    sh_n_rest, el_n_rest, ha_n_rest = [px_to_xz(*pt, flip) for pt in STAY_ARM_NEAR_PX]
    sh_f_rest, el_f_rest, ha_f_rest = [px_to_xz(*pt, flip) for pt in STAY_ARM_FAR_PX]
    UARM_N_M = math.hypot(el_n_rest[0] - sh_n_rest[0], el_n_rest[1] - sh_n_rest[1])
    FARM_N_M = math.hypot(ha_n_rest[0] - el_n_rest[0], ha_n_rest[1] - el_n_rest[1])
    UARM_F_M = math.hypot(el_f_rest[0] - sh_f_rest[0], el_f_rest[1] - sh_f_rest[1])
    FARM_F_M = math.hypot(ha_f_rest[0] - el_f_rest[0], ha_f_rest[1] - el_f_rest[1])

    # Exact local shoulder sockets on Stay_Torso relative to stay_pelv_raw (ZERO collar gap at any lean!)
    SH_N_LOC_X = (sh_n_rest[0] - stay_pelv_raw[0]) * sign
    SH_N_LOC_Z = (sh_n_rest[1] - stay_pelv_raw[1])
    SH_F_LOC_X = (sh_f_rest[0] - stay_pelv_raw[0]) * sign
    SH_F_LOC_Z = (sh_f_rest[1] - stay_pelv_raw[1])

    fist_near_obj = create_gripping_fist_at_origin("Fist_Near", col, mat_skin_near, mat_skin_shd, "Fist_Near")
    fist_far_obj  = create_gripping_fist_at_origin("Fist_Far",  col, mat_skin_far,  mat_skin_shd, "Fist_Far")
    fist_near_obj.rotation_mode = "QUATERNION"
    fist_far_obj.rotation_mode  = "QUATERNION"

    # HARD GATE: Verify real hand-painted arms & side-hair BEFORE rigging or rendering!
    verify_asset_contract_gate(arm_near_obj, arm_far_obj, air_hair_objs)

    # 5. Build Armature
    arm_data = bpy.data.armatures.new(f"ARM_Jump_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_Jump_{vname}", arm_data)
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

    add_bone("root",       (0.0, 0.0), (0.0, 0.25), 0.0)
    add_bone("pelvis",     stay_pelv_raw, (stay_pelv_raw[0], stay_pelv_raw[1] + 0.12), 0.0, "root")
    add_bone("stay_upper", stay_pelv_raw, (stay_pelv_raw[0], stay_pelv_raw[1] + 0.45), 0.0, "pelvis")
    add_bone("stay_head",  stay_neck_raw, (stay_neck_raw[0], stay_neck_raw[1] + 0.35), -0.04, "stay_upper")
    add_bone("stay_hair",  hair_nape_rel, (hair_nape_rel[0] - 0.30 * sign, hair_nape_rel[1] - 0.08), +0.15, "stay_head")
    add_bone("coat_back",  (stay_pelv_raw[0] - 0.04 * sign, stay_pelv_raw[1] + 0.32),
             (stay_pelv_raw[0] - 0.06 * sign, stay_pelv_raw[1] - 0.22), +0.10, "stay_upper")
    add_bone("coat_front", (stay_pelv_raw[0] + 0.04 * sign, stay_pelv_raw[1] + 0.28),
             (stay_pelv_raw[0] + 0.04 * sign, stay_pelv_raw[1] - 0.22), -0.015, "stay_upper")

    add_bone("leg_near_th", hip_near_rest, kn_near_rest, -0.048, "pelvis")
    add_bone("leg_near_sh", kn_near_rest,  an_near_rest, -0.048, "leg_near_th")
    add_bone("foot_near",   an_near_rest,  ft_near_rest, -0.048, "leg_near_sh")

    add_bone("leg_far_th",  hip_far_rest,  kn_far_rest,  +0.052, "pelvis")
    add_bone("leg_far_sh",  kn_far_rest,   an_far_rest,  +0.052, "leg_far_th")
    add_bone("foot_far",    an_far_rest,   ft_far_rest,  +0.052, "leg_far_sh")

    add_bone("arm_near_up", sh_n_rest, el_n_rest, -0.115, None)
    add_bone("arm_near_lo", el_n_rest, ha_n_rest, -0.115, "arm_near_up")
    add_bone("arm_far_up",  sh_f_rest, el_f_rest, +0.048, None)
    add_bone("arm_far_lo",  el_f_rest, ha_f_rest, +0.048, "arm_far_up")

    bpy.ops.object.mode_set(mode="OBJECT")

    def bind_single(obj, bname):
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_single(stay_objs["Head"],           "stay_head")
    bind_single(stay_objs["Torso"],          "stay_upper")
    bind_single(stay_objs["Coat_L"],         "coat_back")
    bind_single(stay_objs["Coat_R"],         "coat_front")
    bind_single(stay_objs["Coat_InnerBack"], "coat_back")
    bind_single(stay_objs["HairBack"],       "stay_hair")
    for hobj in air_hair_objs:
        bind_single(hobj, "stay_hair")

    bind_leg(leg_near, arm_obj, "leg_near_th", "leg_near_sh", "foot_near", hip_near_rest, kn_near_rest, an_near_rest)
    bind_leg(leg_far,  arm_obj, "leg_far_th",  "leg_far_sh",  "foot_far",  hip_far_rest,  kn_far_rest,  an_far_rest)
    bind_2bone_arm(arm_near_obj, arm_obj, "arm_near_up", "arm_near_lo", sh_n_rest, el_n_rest)
    bind_2bone_arm(arm_far_obj,  arm_obj, "arm_far_up",  "arm_far_lo",  sh_f_rest, el_f_rest)

    def rest_fwd_deg(bname):
        b = arm_data.bones[bname]
        dv = b.tail_local - b.head_local
        return math.degrees(math.atan2(dv.x * sign, -dv.z))

    rest_th_n, rest_sh_n = rest_fwd_deg("leg_near_th"), rest_fwd_deg("leg_near_sh")
    rest_th_f, rest_sh_f = rest_fwd_deg("leg_far_th"),  rest_fwd_deg("leg_far_sh")
    rest_au_n, rest_al_n = rest_fwd_deg("arm_near_up"), rest_fwd_deg("arm_near_lo")
    rest_au_f, rest_al_f = rest_fwd_deg("arm_far_up"),  rest_fwd_deg("arm_far_lo")

    cam_data = bpy.data.cameras.new("Cam_Jump")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_obj = bpy.data.objects.new("Cam_Jump", cam_data)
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

    out_dir = os.path.join(WORK_DIR, "renders_4x_jump_d1", f"jump_{vname}")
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

    ANKLE_Z_FLAT = 0.091
    local_grip_d_3d = Vector((LOCAL_GRIP_D[0] * sign, 0.0, LOCAL_GRIP_D[1]))
    local_tip_3d    = Vector((0.0, 0.0, +0.852))

    def pose_frame(f_idx):
        (tag, mode, hip_dx_spx, hip_z_tgt, lean_deg, head_tilt,
         r_ax_spx, r_ay_spx, r_shoe_tilt,
         f_ax_spx, f_ay_spx, f_shoe_tilt,
         handD_sh_x_spx, handD_sh_y_spx,
         blade_deg, yaw_deg, axial_twist_deg, tilt_cam_deg,
         off_rx_spx, off_ry_spx,
         hair_deg, coat_deg, coat_front_deg, show_air_hair) = JUMP_10F[f_idx]

        for hobj in air_hair_objs:
            hobj.hide_render = not show_air_hair
            hobj.hide_viewport = not show_air_hair

        hip_x = hip_dx_spx * M_PER_SPX * sign
        hip_z = hip_z_tgt
        root_dx = hip_x - stay_pelv_raw[0]
        root_dz = hip_z - hip_z_stay
        set_world_loc("root", dx=root_dx, dz=root_dz)
        pb["root"].rotation_quaternion = (1, 0, 0, 0)
        pb["pelvis"].location = Vector((0.0, 0.0, 0.0))
        pb["pelvis"].rotation_quaternion = (1, 0, 0, 0)

        set_world_y_rot("stay_upper", lean_deg)
        set_world_y_rot("stay_head", -(lean_deg - head_tilt))
        set_world_y_rot("stay_hair", hair_deg)
        set_world_y_rot("coat_back", coat_deg)
        set_world_y_rot("coat_front", coat_front_deg)
        set_world_loc("coat_front", dz=(0.165 if (mode == "ground" and hip_z_tgt < 0.50) else 0.0))

        hip_near_w = (hip_x - 0.048 * sign, hip_z)
        hip_far_w  = (hip_x + 0.048 * sign, hip_z)

        if mode == "ground":
            rear_an_w  = (r_ax_spx * M_PER_SPX * sign, ANKLE_Z_FLAT + r_ay_spx * M_PER_SPX)
            front_an_w = (f_ax_spx * M_PER_SPX * sign, ANKLE_Z_FLAT + f_ay_spx * M_PER_SPX)
        elif mode == "launch":
            # Rear pushes off on tiptoe at ground; front knee drives UP relative to hip!
            rear_an_w  = (r_ax_spx * M_PER_SPX * sign, ANKLE_Z_FLAT + r_ay_spx * M_PER_SPX)
            front_an_w = (hip_far_w[0] + f_ax_spx * M_PER_SPX * sign, hip_far_w[1] - f_ay_spx * M_PER_SPX)
        else:  # "air"
            rear_an_w  = (hip_near_w[0] + r_ax_spx * M_PER_SPX * sign, hip_near_w[1] - r_ay_spx * M_PER_SPX)
            front_an_w = (hip_far_w[0]  + f_ax_spx * M_PER_SPX * sign, hip_far_w[1]  - f_ay_spx * M_PER_SPX)

        kn_n_w, an_n_w = solve_ik_2bone_xz(hip_near_w, rear_an_w,  THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)
        kn_f_w, an_f_w = solve_ik_2bone_xz(hip_far_w,  front_an_w, THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)

        def apply_real_leg_ik(b_th, b_sh, b_ft, r_th, r_sh, p_h, p_k, p_a, shoe_tilt_deg=0.0):
            th_fwd = math.degrees(math.atan2((p_k[0] - p_h[0]) * sign, -(p_k[1] - p_h[1])))
            sh_fwd = math.degrees(math.atan2((p_a[0] - p_k[0]) * sign, -(p_a[1] - p_k[1])))
            set_world_y_rot(b_th, r_th - th_fwd)
            set_world_y_rot(b_sh, (r_sh - r_th) + (th_fwd - sh_fwd))
            set_world_y_rot(b_ft, (sh_fwd - r_sh) + shoe_tilt_deg)

        apply_real_leg_ik("leg_near_th", "leg_near_sh", "foot_near", rest_th_n, rest_sh_n, hip_near_w, kn_n_w, an_n_w, r_shoe_tilt)
        apply_real_leg_ik("leg_far_th",  "leg_far_sh",  "foot_far",  rest_th_f, rest_sh_f, hip_far_w,  kn_f_w, an_f_w, f_shoe_tilt)

        # Floor lock ONLY on grounded & launch frames (so tiptoe/flat soles kiss exact Z=0.000m / y=208)!
        # Airborne frames stay centered around baseline so Godot `player_body.position.y` drives world jump height!
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        min_z = 1e9
        for lobj in (leg_near, leg_far):
            ev = lobj.evaluated_get(deps)
            me = ev.to_mesh()
            z0 = min((ev.matrix_world @ v.co).z for v in me.vertices)
            if z0 < min_z:
                min_z = z0
            ev.to_mesh_clear()

        if mode in ("ground", "launch"):
            set_world_loc("root", dx=root_dx, dz=root_dz - min_z)
            hip_z_final = hip_z - min_z
            floor_snap = min_z
        else:
            hip_z_final = hip_z
            floor_snap = 0.0

        # Exact Stay_Torso shoulder sockets rotated around pelvis (stay_pelv_raw shifted by root_dz)
        pelv_z_final = stay_pelv_raw[1] + (hip_z_final - hip_z_stay)
        lean_r = math.radians(lean_deg)
        cl, sl = math.cos(lean_r), math.sin(lean_r)
        sh_near_w = (
            hip_x + (SH_N_LOC_X * cl + SH_N_LOC_Z * sl) * sign,
            pelv_z_final + (-SH_N_LOC_X * sl + SH_N_LOC_Z * cl),
        )
        sh_far_w = (
            hip_x + (SH_F_LOC_X * cl + SH_F_LOC_Z * sl) * sign,
            pelv_z_final + (-SH_F_LOC_X * sl + SH_F_LOC_Z * cl),
        )

        # D1 Giant Scissors cleanly BEHIND torso & head (`Y = +0.068m`), moving with real jump pendulum inertia!
        grip_d_y = +0.068
        grip_d_3d = Vector((
            sh_near_w[0] + handD_sh_x_spx * M_PER_SPX * sign,
            grip_d_y,
            sh_near_w[1] - handD_sh_y_spx * M_PER_SPX,
        ))
        R_root = make_weapon_rot_matrix(blade_deg, yaw_deg, axial_twist_deg, tilt_cam_deg, sign)
        sc_d.rotation_euler = (0.0, 0.0, 0.0)
        sc_c.rotation_euler = (0.0, 0.0, 0.0)
        local_d_in_root = Vector((0.0, -0.008, 0.0)) + local_grip_d_3d
        sc_root.rotation_quaternion = R_root.to_quaternion()
        sc_root.location = grip_d_3d - (R_root @ local_d_in_root)

        tip_d_3d = sc_root.location + (R_root @ (Vector((0.0, -0.008, 0.0)) + local_tip_3d))
        grip_d_w = (grip_d_3d.x, grip_d_3d.z)

        def apply_real_arm_ik(b_up, b_lo, sh_rest, r_up, r_lo, p_sh, p_el, p_ha, y_shift=0.0):
            set_world_loc(b_up, dx=(p_sh[0] - sh_rest[0]), dy=y_shift, dz=(p_sh[1] - sh_rest[1]))
            up_fwd = math.degrees(math.atan2((p_el[0] - p_sh[0]) * sign, -(p_el[1] - p_sh[1])))
            lo_fwd = math.degrees(math.atan2((p_ha[0] - p_el[0]) * sign, -(p_ha[1] - p_el[1])))
            set_world_y_rot(b_up, r_up - up_fwd)
            set_world_y_rot(b_lo, (r_lo - r_up) - (lo_fwd - up_fwd))

        # Near Right Arm + Fist (holding D1 Scissors Ring D cleanly at back/hip!)
        el_near_w, ha_near_w = solve_ik_2bone_xz(sh_near_w, grip_d_w, UARM_N_M, FARM_N_M, sign, bend_dir=-1.0)
        apply_real_arm_ik("arm_near_up", "arm_near_lo", sh_n_rest, rest_au_n, rest_al_n,
                          sh_near_w, el_near_w, ha_near_w, y_shift=0.0)
        fist_near_obj.location = Vector((ha_near_w[0], -0.125, ha_near_w[1]))
        fist_near_obj.rotation_quaternion = R_root.to_quaternion()

        # Far Left Arm + Fist (free balance arm — permanently locked at Y=+0.048m BEHIND Torso & Head!)
        off_tgt_w = (
            sh_far_w[0] + off_rx_spx * M_PER_SPX * sign,
            sh_far_w[1] - off_ry_spx * M_PER_SPX,
        )
        el_far_w, ha_far_w = solve_ik_2bone_xz(sh_far_w, off_tgt_w, UARM_F_M, FARM_F_M, sign, bend_dir=-1.0)
        apply_real_arm_ik("arm_far_up", "arm_far_lo", sh_f_rest, rest_au_f, rest_al_f,
                          sh_far_w, el_far_w, ha_far_w, y_shift=0.0)
        fist_far_obj.location = Vector((ha_far_w[0], +0.042, ha_far_w[1]))
        fist_far_obj.rotation_quaternion = Euler((0.0, 0.0, 0.0), "XYZ").to_quaternion()

        bpy.context.view_layer.update()
        r_err = math.hypot(ha_near_w[0] - grip_d_w[0], ha_near_w[1] - grip_d_w[1])
        max_tip_x = abs(tip_d_3d.x)
        max_tip_z = tip_d_3d.z
        assert r_err <= 0.015, f"[JUMP_3D_GATE] {tag} Right grip error: {r_err:.4f}m"
        assert max_tip_x <= 1.62, f"[JUMP_3D_GATE] {tag} Scissor clipped X: {max_tip_x:.3f}m"
        assert max_tip_z <= (CAM_Z_CENTER + ORTHO_SCALE * 0.48), f"[JUMP_3D_GATE] {tag} Scissor clipped TOP Z: {max_tip_z:.3f}m"
        return floor_snap, min_z, r_err, max_tip_x, max_tip_z

    for fi in range(len(JUMP_10F)):
        fsnap, mz, r_err, max_tx, max_tz = pose_frame(fi)
        print(f"[{vname} f{fi+1:02d} {JUMP_10F[fi][0]}] snap={fsnap:+.4f}m min_z={mz:+.4f}m | r_err={r_err:.4f}m | tip=({max_tx:.3f}, {max_tz:.3f})")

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

    print(f"DONE {vname}: 10f JUMP v1 rendered to {out_dir}")


if __name__ == "__main__":
    argv = sys.argv
    views = ["right", "left"]
    if "--views" in argv:
        idx = argv.index("--views")
        views = argv[idx + 1:]
    for v in views:
        build_and_render_view(v)
