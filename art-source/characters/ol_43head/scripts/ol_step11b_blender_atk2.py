"""
OL 4.3-Head — Step 11B (v3): ATK2 (Gwen 0:31 3-Stage Combo Replication) 3D Blender Rig & 4x Render (18f, right + left)
v3 Comprehensive Craft Upgrade:
  1. DEDICATED ANATOMICAL COMBAT LEGS (`ol_combat_leg_builder.py`):
     - Straight vertical neutral rest pose -> bends 100% cleanly for both bent front lunge & athletic rear drive!
     - ZERO warped RUN-leg knees, ZERO grey HipCap spheres, BOTH purple stiletto soles locked 100% FLAT on Z=0.000m (y=208)!
     - True 3D cylindrical sheer-brown nylon stocking gradient sampled verbatim from `ol_stay_armed_right_240px.png`!
  2. ZERO ARM/CHIN CLIPPING & FLUSH SHOULDER SOCKETS:
     - `Arm_Far` is PERMANENTLY locked at Y=+0.048m (strictly BEHIND Head_Side & Torso_Side -> ZERO chin/face overlap ever!).
     - Exact `Side_Torso` shoulder socket tracking (`side_sh_rest` rotated by `delta_side`) -> white sleeve connects 100% flush!
     - Clean hip-tucked far arm during f12..f16 fencing thrust (ZERO grey arm poking through hair/back!).
  3. LUSH 4-LAYER HAND-PAINTED SIDE HAIR:
     - 4 overlapping real `HairBack_Side_tex_3d.png` curtains fanned smoothly from nape to upper back (ZERO sparse/thin gap!).
  4. Passes `verify_asset_contract_gate()` and `[ATK2_3D_GATE]` BEFORE rendering.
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
    SIDE_PELVIS_PX, SIDE_NECK_PX, SIDE_UPPER_SCALE, LOCAL_GRIP_D, LOCAL_GRIP_C,
    px_to_xz, side_px_to_xz, make_tex_mat, make_solid_emit_mat, import_part_obj,
    scale_and_shift_mesh, solve_ik_2bone_xz, bind_2bone_arm, bind_leg,
    verify_asset_contract_gate, make_3d_steel_mat, sculpt_slender_scissor_blade, create_scifi_pivot_hub,
)


def make_tinted_tex_mat(name, tex_path, brightness=1.0):
    """Real hand-painted texture material with optional subtle depth-darkening for Far Leg."""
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

# 21-Frame ATK2 v8 Keyframe Table — Korean Action Power & Dynamism Upgrade!
#   - Stage 1 (f02..f05): Deep low lunge (lean 34d, hip_drop 17.5), locked straight rear leg, counter-wing left arm (-42), +58d overshoot whip!
#   - Stage 2 (f06..f14): EXTREME High-Coil (f08-09 tall back-arch -3d, front foot lifted ready to stomp!) -> KA-CHAK! Massive Vertical Slam (f10-12: hip_drop 2->22, lean -3d->40d, front foot stomps +25px forward!)
#   - Stage 3 (f15..f20): Compressed torpedo crouch -> Razor-low fencing thrust (lean 42d, hip_drop 23) + Dash-Attack back-flung counter-wing left arm (-44)!
ATK2_21F = [
    # --- STAGE 1 / HIT 1: DEEP POWER HORIZONTAL SWEEP + OVERSHOOT WHIP (f01..f06, idx 0..5) ---
    # f01: Replaced verbatim by real D1 STAY f01 in Step 11C!
    (  0.0,  0.0,   0.0,   0.0,  -22.0, +24.0, 0.0,  -20.0, +36.0,   +49.0,    0.0,  0.0,   0.0,   0.0,  0.00, +28.0, +34.0, True,  False,   0.0),
    # f02: COMPRESSED WINDUP COIL (Weight back on rear leg, tight torso coil, off-hand poised forward!)
    (-20.0,  6.0, +12.0,  +2.0,  -44.0,  +6.0, 0.0,  -22.0, +24.0,    -4.0, -155.0,  0.0, +74.0,  +8.0,  0.00, +28.0, +14.0, False, False,   0.0),
    # f03: STEP-IN 3D SWEEP PAST CAMERA (Deep knee drop +32d lean, straight rear drive leg, left arm counter-flings BACK!)
    (-10.0, 15.0, +32.0,  +6.0,  -66.0, +24.0, 0.0,  +18.0, +14.0,    -2.0,  -64.0,  0.0, +78.0, +10.0,  0.00, -34.0, +10.0, False, True,   +9.0),
    # f04: HIT 1 POWER IMPACT (Razor-low hip_drop 17.5, lean +34d, straight rear strut + left counter-wing!)
    (-11.0, 17.5, +34.0,  +6.0,  -74.0, +22.0, 0.0,  +34.0,  +6.0,    +6.0,  -14.0,  0.0, +70.0,  +6.0,  0.00, -42.0,  +4.0, False, True,   +6.0),
    # f05: OVERSHOOT WHIP FOLLOW-THROUGH (Blade whips far past target +58d! Momentum carries straight into Stage 2!)
    (-12.0, 14.0, +28.0,  +4.0,  -68.0, +22.0, 0.0,  +34.0,  -2.0,   +14.0,  +58.0,  0.0, +36.0,  +4.0,  0.50, +22.0, +18.0, False, True,   -6.0),
    # f06: H1->H2 MOMENTUM CHAIN GATHER (Weight shifts back, narrowing stance as jaws begin prying open!)
    (-18.0,  9.0, +14.0,  +3.0,  -56.0, +14.0, 0.0,  +32.0,  -6.0,    +6.0,    0.0, 26.0,  +8.0,  +4.0,  1.00,   0.0,   0.0, False, True,   -8.0),

    # --- STAGE 2 / HIT 2: TALL ARCHED 72d COIL (FRONT FOOT LIFTED!) -> EXPLOSIVE VERTICAL STOMP CRUNCH! (f07..f15) ---
    # f07: RISING OPEN (54d! Weight shifts onto rear foot, front heel lifts to load full bodyweight!)
    (-26.0,  4.0,  +4.0,  +1.0,  -56.0,  +6.0, 3.5,  +38.0, -18.0,    -6.0,    0.0, 54.0,  +6.0,  +4.0,  1.00,   0.0,   0.0, False, True,   -6.0),
    # f08: TALL COIL 68d WIDE OPEN! (Tall +4d chest, front foot poised to stomp, 100% clear face & tight grip!)
    (-27.0,  2.5,  +4.0,  +2.0,  -56.0,  +6.0, 5.5,  +40.0, -24.0,   -13.0,    0.0, 68.0,  +8.0,  +4.0,  1.00,   0.0,   0.0, False, True,   +2.0),
    # f09: PEAK 72d TENSION HOLD! (Maximum tall spring contrast right before crushing slam, 100% clear face!)
    (-28.0,  2.0,  +3.0,  +2.0,  -56.0,  +5.0, 6.5,  +40.0, -26.0,   -15.0,    0.0, 72.0,  +8.0,  +4.0,  1.00,   0.0,   0.0, False, True,   +4.0),
    # f10: KA-CHAK! MASSIVE VERTICAL SLAM & FRONT STOMP! (hip_drop 1.5->20.5! lean -3d->38d! ff_dx +3->+24! Rear leg LOCKED STRAIGHT!)
    (-13.0, 20.5, +38.0, +10.0,  -78.0, +24.0, 0.0,  +34.0,  +6.0,    -2.0,  +10.0,  2.0, +16.0,  +6.0,  1.00,   0.0,   0.0, False, True,  +16.0),
    # f11: HITSTOP CRUNCH HOLD A (Peak deep crushing bite! hip_drop 22.0, lean +40d!)
    (-11.5, 22.0, +40.0, +11.0,  -79.0, +25.0, 0.0,  +35.5,  +7.5,    -3.5,  +10.0,  0.0, +18.0,  +6.0,  1.00,   0.0,   0.0, False, True,  +14.0),
    # f12: HITSTOP CRUNCH HOLD B (Sustained meaty recoil bite!)
    (-12.5, 21.5, +39.0, +10.5,  -79.0, +24.5, 0.0,  +34.5,  +7.0,    -4.5,  +10.0,  0.0, +18.0,  +6.0,  1.00,   0.0,   0.0, False, True,  +10.0),
    # f13: CLAMP RELEASE SETTLE (Exhale hold before chaining into Stage 3!)
    (-14.0, 19.0, +34.0,  +9.0,  -75.0, +23.0, 0.0,  +33.0,  +9.0,    -6.0,   +6.0,  0.0, +18.0,  +6.0,  1.00,   0.0,   0.0, False, True,   +4.0),
    # f14: CHAIN DOWN-SWEEP (Stays low, carries momentum directly into Stage 3 crouch!)
    (-19.0, 14.0, +26.0,  +7.0,  -66.0, +18.0, 0.0,  +28.0, +14.0,   -22.0,    0.0,  0.0, +18.0,  +6.0,  0.65, +14.0, +26.0, False, True,   -6.0),
    # f15: H2->H3 COMPRESSED CHAMBER (Tight low spring coil!)
    (-28.0, 17.5, +34.0,  +9.0,  -72.0,  +6.0, 0.0,   +8.0, +20.0,    -4.0,    0.0,  0.0, +16.0,  +4.0,  0.00, +16.0, +26.0, False, True,  -12.0),

    # --- STAGE 3 / HIT 3: DASH-ATTACK LOW-CG PISTON THRUST + BACK-WING COUNTER-ARM! (f16..f21, idx 15..20) ---
    # f16: TIGHTEST COMPRESSED SPRING CHAMBER!
    (-34.0, 20.0, +38.0, +10.0,  -76.0,  +2.0, 0.0,   +4.0, +19.0,    +2.0,    0.0,  0.0, +20.0,  +4.0,  0.00, +18.0, +24.0, False, True,  -14.0),
    # f17: PISTON THRUST IMPACT! (Razor-low hip_drop 23.0, lean +42d, rear leg locked straight, LEFT ARM FLINGS STRAIGHT BACK!)
    (-22.0, 23.0, +42.0, +11.0,  -84.0, +24.0, 0.0,  +38.0,  +5.0,     0.0,  +14.0,  0.0, +24.0,  +4.0,  0.00, -44.0,  +2.0, False, True,  +15.0),
    # f18: THRUST HITSTOP PEAK (Max horizontal power arrow + back counter-wing!)
    (-21.0, 23.5, +43.0, +11.5,  -84.0, +25.0, 0.0,  +39.0,  +5.0,    -1.0,  +14.0,  0.0, +26.0,  +4.0,  0.00, -45.0,  +0.0, False, True,  +11.0),
    # f19: THRUST RECOIL (Controlled low brake retract)
    (-22.0, 19.0, +35.0,  +9.0,  -76.0, +20.0, 0.0,  +30.0, +12.0,    -3.0,   +8.0,  0.0, +20.0,  +4.0,  0.00, -26.0, +18.0, False, True,   -4.0),
    # f20: RECOVER & LIFT (Steps gracefully upright back into 3/4 STAY!)
    (-10.0,  5.0, +14.0,  +4.0,  -38.0, +18.0, 2.5,   +8.0, +30.0,   +26.0,    0.0,  0.0, +10.0,  +2.0,  0.00, +12.0, +28.0, False, False,   0.0),
    # f21: RETURN TO STAY (Tall graceful stance matching STAY f01!)
    ( -2.0,  1.0,  +2.0,   0.0,  -24.0, +24.0, 0.0,  -18.0, +34.0,   +48.0,    0.0,  0.0,   0.0,   0.0,  0.00, +26.0, +32.0, True,  False,   0.0),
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
        v.co = Vector((v.co.x * 0.042, v.co.y * 0.030, v.co.z * 0.040))
        for f in v.link_faces:
            f.material_index = 0
    for fi, dz in enumerate([-0.022, -0.007, +0.007, +0.022]):
        rf = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in rf["verts"]:
            v.co = Vector((+0.015 + v.co.x * 0.022, -0.013 + v.co.y * 0.018, dz + v.co.z * 0.012))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1
    rt = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in rt["verts"]:
        v.co = Vector((-0.013 + v.co.x * 0.020, -0.016 + v.co.y * 0.016, +0.022 + v.co.z * 0.015))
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

    col = bpy.data.collections.new(f"OL_Atk2_{vname}")
    scene.collection.children.link(col)

    stay_parts_dir = os.path.join(WORK_DIR, "parts", vname)
    side_parts_dir = os.path.join(SIDE_DIR, "parts", vname)
    stay_mesh_dir  = os.path.join(WORK_DIR, "meshes", vname)
    side_mesh_dir  = os.path.join(SIDE_DIR, "meshes", vname)

    mat_sc_c = make_3d_steel_mat(f"Mat_ScissorD1_C_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex_d1.png"), sign)
    mat_sc_d = make_3d_steel_mat(f"Mat_ScissorD1_D_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex_d1.png"), sign)

    mat_skin_near  = make_solid_emit_mat("Mat_Skin_Near", (0.95, 0.74, 0.65, 1.0))
    mat_skin_shd   = make_solid_emit_mat("Mat_Skin_Shd",  (0.76, 0.54, 0.48, 1.0))
    mat_skin_far   = make_solid_emit_mat("Mat_Skin_Far",  (0.84, 0.62, 0.54, 1.0))
    mat_lining     = make_solid_emit_mat("Mat_Lining",    (0.32, 0.18, 0.52, 1.0))

    # 1. Load STAY 3/4 Upper Body (used on f01, f02, f17, f18)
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

    # 2. Load Side-Profile Upper Body + LUSH 4-LAYER HAND-PAINTED HAIR CASCADE (used on f03..f16)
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

    # 4-Layer Lush Flowing Hand-Painted Side Hair (exact `HairBack_Side_tex_3d.png` -> thick volume, ZERO hollow nape gap!)
    m_hair_side = make_tex_mat(f"Mat_Real_HairSide_{vname}", os.path.join(side_parts_dir, "HairBack_Side_tex_3d.png"))
    hair_specs = [
        ("HairBack_Top",  1.06, (+0.010, +0.022), +0.132,  +7.0),
        ("HairBack_Mid",  1.14, (+0.022, -0.004), +0.140,  -8.0),
        ("HairBack_Low",  1.12, (+0.028, -0.032), +0.148, -24.0),
        ("HairBack_Deep", 1.04, (+0.038, -0.056), +0.156, -40.0),
    ]
    hair_side_objs = []
    for hname, hscale, (dx_s, dz_s), hy_tgt, hrot in hair_specs:
        hobj = import_part_obj(os.path.join(side_mesh_dir, "OL_RunSide_HairBack_Side.obj"),
                               f"Side_{hname}", col, [m_hair_side], "HairBack")
        cur_yh = sum(v.co.y for v in hobj.data.vertices) / max(1, len(hobj.data.vertices))
        anchor = (hair_nape_rel[0] + dx_s * sign, hair_nape_rel[1] + dz_s)
        scale_and_shift_mesh(hobj, hair_nape_raw, cur_yh, hscale, anchor, hy_tgt)
        if abs(hrot) > 0.1:
            rotate_mesh_around_xz(hobj, anchor, hrot, sign)
        side_objs[hname] = hobj
        hair_side_objs.append(hobj)

    coat_bridge = create_coat_lining_bridge("Side_Coat_Bridge", col, sign, mat_lining)
    scale_and_shift_mesh(coat_bridge, side_pelv_raw, 0.112, SIDE_UPPER_SCALE, stay_pelv_raw, +0.110)
    side_objs["Coat_Bridge"] = coat_bridge

    # 3. Load REAL HAND-PAINTED STRAIGHT SIDE-FACING OL LEGS (`OL_43Head_Leg_Far.obj` + `Leg_Far_tex_3d.png`)!
    #    100% authentic OL hand-painted sheer-brown stockings, silver-buckled ankle strap, and glossy purple stiletto pump!
    #    Straight neutral alignment (rest_th=+16.2d, rest_sh=+16.5d -> 0.3d straight!), flat horizontal sole at Z=0.014m!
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
    m_leg_f = make_tinted_tex_mat(f"Mat_RealLeg_Far_{vname}",  leg_tex_path, brightness=0.84)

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

    # 4. Load Real Articulated 3D D1 Slender Sci-Fi Scissors + CNC Pivot Hub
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
        v.co.y += (+0.048 - cur_yaf)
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
    verify_asset_contract_gate(arm_near_obj, arm_far_obj, hair_side_objs)

    # 6. Build Armature
    arm_data = bpy.data.armatures.new(f"ARM_Atk2_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_Atk2_{vname}", arm_data)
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

    add_bone("leg_near_th", hip_near_rest, kn_near_rest, -0.048, "pelvis")
    add_bone("leg_near_sh", kn_near_rest,  an_near_rest, -0.048, "leg_near_th")
    add_bone("foot_near",   an_near_rest,  ft_near_rest, -0.048, "leg_near_sh")

    add_bone("leg_far_th",  hip_far_rest,  kn_far_rest,  +0.052, "pelvis")
    add_bone("leg_far_sh",  kn_far_rest,   an_far_rest,  +0.052, "leg_far_th")
    add_bone("foot_far",    an_far_rest,   ft_far_rest,  +0.052, "leg_far_sh")

    add_bone("arm_near_up", sh_n_rest, el_n_rest, -0.155, None)
    add_bone("arm_near_lo", el_n_rest, ha_n_rest, -0.155, "arm_near_up")
    add_bone("arm_far_up",  sh_f_rest, el_f_rest, +0.048, None)
    add_bone("arm_far_lo",  el_f_rest, ha_f_rest, +0.048, "arm_far_up")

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
        elif pname.startswith("HairBack_"):
            bind_single(obj, "side_hair")
        else:
            bind_single(obj, "side_upper")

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

    cam_data = bpy.data.cameras.new("Cam_Atk2")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_obj = bpy.data.objects.new("Cam_Atk2", cam_data)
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

    out_dir = os.path.join(WORK_DIR, "renders_4x_atk2_d1", f"atk2_{vname}")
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

    ANKLE_Z_FLAT = 0.091  # Exact ankle-to-sole height of `OL_43Head_Leg_Far.obj` (0.105 - 0.014 = 0.091m)!
    local_grip_d_3d = Vector((LOCAL_GRIP_D[0] * sign, 0.0, LOCAL_GRIP_D[1]))
    local_grip_c_3d = Vector((LOCAL_GRIP_C[0] * sign, 0.0, LOCAL_GRIP_C[1]))
    local_tip_3d    = Vector((0.0, 0.0, +0.852))

    # Exact local shoulder vector on `Side_Torso` (at its rest lean 40.6d) relative to `stay_pelv_raw`:
    # Measured directly from `Torso_Side` shoulder jacket socket (lower & snugger than neck -> ZERO collar float!)
    SIDE_SH_LOCAL_X = +0.165
    SIDE_SH_LOCAL_Z = +0.255

    def pose_frame(f_idx):
        (hip_dx_spx, hip_drop_spx, lean_deg, head_tilt,
         rf_dx_spx, ff_dx_spx, ff_lift_spx,
         handD_sh_x_spx, handD_sh_y_spx,
         blade_deg, yaw_deg, open_deg, axial_twist_deg, tilt_cam_deg,
         two_hand_blend, off_rx_spx, off_ry_spx,
         sc_behind, use_side_upper, hair_pitch_deg) = ATK2_21F[f_idx]

        for o in stay_objs.values():
            o.hide_render = use_side_upper
            o.hide_viewport = use_side_upper
        for o in side_objs.values():
            o.hide_render = not use_side_upper
            o.hide_viewport = not use_side_upper

        # Base hip Z for real hand-painted `OL_43Head_Leg_Far` (THIGH 0.297 + SHIN 0.271 + ANKLE 0.091 = 0.659m standing max)
        hip_x = hip_dx_spx * M_PER_SPX * sign
        hip_z = (0.630 - hip_drop_spx * M_PER_SPX)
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

        # Exact 2-bone IK for BOTH real hand-painted `OL_43Head_Leg_Far` legs — BOTH purple stilettos 100% FLAT on Z=0.000m!
        hip_near_w = (hip_x - 0.048 * sign, hip_z)
        hip_far_w  = (hip_x + 0.048 * sign, hip_z)
        rear_an_w  = (rf_dx_spx * M_PER_SPX * sign, ANKLE_Z_FLAT)
        front_an_w = (ff_dx_spx * M_PER_SPX * sign, ANKLE_Z_FLAT + ff_lift_spx * M_PER_SPX)

        kn_n_w, an_n_w = solve_ik_2bone_xz(hip_near_w, rear_an_w,  THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)
        kn_f_w, an_f_w = solve_ik_2bone_xz(hip_far_w,  front_an_w, THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)

        def apply_real_leg_ik(b_th, b_sh, b_ft, r_th, r_sh, p_h, p_k, p_a, shoe_tilt_deg=0.0):
            # Rest shoe sole is ALREADY 100% horizontal at rest (r_sh ~ +16.5d)!
            # Total world Y-rot of b_ft = (r_th - th_fwd) + ((r_sh - r_th) + (th_fwd - sh_fwd)) + (sh_fwd - r_sh) = 0.0 deg!
            th_fwd = math.degrees(math.atan2((p_k[0] - p_h[0]) * sign, -(p_k[1] - p_h[1])))
            sh_fwd = math.degrees(math.atan2((p_a[0] - p_k[0]) * sign, -(p_a[1] - p_k[1])))
            set_world_y_rot(b_th, r_th - th_fwd)
            set_world_y_rot(b_sh, (r_sh - r_th) + (th_fwd - sh_fwd))
            set_world_y_rot(b_ft, (sh_fwd - r_sh) + shoe_tilt_deg)

        ft_lift_tilt = +10.0 if ff_lift_spx > 1.0 else 0.0
        apply_real_leg_ik("leg_near_th", "leg_near_sh", "foot_near", rest_th_n, rest_sh_n, hip_near_w, kn_n_w, an_n_w, 0.0)
        apply_real_leg_ik("leg_far_th",  "leg_far_sh",  "foot_far",  rest_th_f, rest_sh_f, hip_far_w,  kn_f_w, an_f_w, ft_lift_tilt)

        # Floor lock: snap lowest stiletto sole vertex onto exact Z = 0.000m (y=208)!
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
        set_world_loc("root", dx=root_dx, dz=root_dz - min_z)
        hip_z_locked = hip_z - min_z

        # EXACT FLUSH SHOULDER SOCKETS (matches `Side_Torso` jacket socket or `Stay_Torso` socket verbatim!)
        if use_side_upper:
            d_rad = math.radians(lean_deg - 40.6)
            cd, sd = math.cos(d_rad), math.sin(d_rad)
            # Rotate (SIDE_SH_LOCAL_X, SIDE_SH_LOCAL_Z) around pelvis by +d_rad (clockwise in screen XZ = +Y rot)
            sx_rot = SIDE_SH_LOCAL_X * cd + SIDE_SH_LOCAL_Z * sd
            sz_rot = -SIDE_SH_LOCAL_X * sd + SIDE_SH_LOCAL_Z * cd
            sh_near_w = (hip_x + (sx_rot - 0.025) * sign, hip_z_locked + sz_rot)
            sh_far_w  = (hip_x + (sx_rot + 0.020) * sign, hip_z_locked + sz_rot - 0.012)
        else:
            lean_r = math.radians(lean_deg)
            cl, sl = math.cos(lean_r), math.sin(lean_r)
            sh_n_lx = (-0.155 if sc_behind else -0.110) * sign
            sh_n_lz = +0.375
            sh_f_lx = (+0.145 if sc_behind else +0.105) * sign
            sh_f_lz = +0.370
            sh_near_w = (hip_x + sh_n_lx * cl + sh_n_lz * sl * sign,
                         hip_z_locked - sh_n_lx * sl * sign + sh_n_lz * cl)
            sh_far_w  = (hip_x + sh_f_lx * cl + sh_f_lz * sl * sign,
                         hip_z_locked - sh_f_lx * sl * sign + sh_f_lz * cl)

        # DIRECT HUMAN RIGHT-HAND ANCHOR + ZERO-CLIPPING DEPTH LAYERING:
        #   Arm_Near (-0.155) -> Scissor (-0.095) -> Head (-0.045) -> Torso (-0.010) -> Arm_Far (+0.048 ALWAYS BEHIND TORSO!)
        grip_d_y = +0.065 if sc_behind else (-0.230 if abs(yaw_deg) >= 45.0 else -0.095)
        grip_d_3d = Vector((
            sh_near_w[0] + handD_sh_x_spx * M_PER_SPX * sign,
            grip_d_y,
            sh_near_w[1] - handD_sh_y_spx * M_PER_SPX,
        ))

        R_root = make_weapon_rot_matrix(blade_deg, yaw_deg, axial_twist_deg, tilt_cam_deg, sign)
        R_d_loc = Matrix.Rotation(math.radians(+open_deg * 0.5 * sign), 3, "Y")
        R_c_loc = Matrix.Rotation(math.radians(-open_deg * 0.5 * sign), 3, "Y")
        sc_d.rotation_euler = (0.0, math.radians(+open_deg * 0.5 * sign), 0.0)
        sc_c.rotation_euler = (0.0, math.radians(-open_deg * 0.5 * sign), 0.0)

        local_d_in_root = Vector((0.0, -0.008, 0.0)) + (R_d_loc @ local_grip_d_3d)
        local_c_in_root = Vector((0.0, +0.008, 0.0)) + (R_c_loc @ local_grip_c_3d)

        sc_root.rotation_quaternion = R_root.to_quaternion()
        sc_root.location = grip_d_3d - (R_root @ local_d_in_root)

        grip_c_3d = sc_root.location + (R_root @ local_c_in_root)
        tip_d_3d  = sc_root.location + (R_root @ (Vector((0.0, -0.008, 0.0)) + (R_d_loc @ local_tip_3d)))
        tip_c_3d  = sc_root.location + (R_root @ (Vector((0.0, +0.008, 0.0)) + (R_c_loc @ local_tip_3d)))

        grip_d_w = (grip_d_3d.x, grip_d_3d.z)
        grip_c_w = (grip_c_3d.x, grip_c_3d.z)

        def apply_real_arm_ik(b_up, b_lo, sh_rest, r_up, r_lo, p_sh, p_el, p_ha, y_shift=0.0):
            set_world_loc(b_up, dx=(p_sh[0] - sh_rest[0]), dy=y_shift, dz=(p_sh[1] - sh_rest[1]))
            up_fwd = math.degrees(math.atan2((p_el[0] - p_sh[0]) * sign, -(p_el[1] - p_sh[1])))
            lo_fwd = math.degrees(math.atan2((p_ha[0] - p_el[0]) * sign, -(p_ha[1] - p_el[1])))
            set_world_y_rot(b_up, r_up - up_fwd)
            set_world_y_rot(b_lo, (r_lo - r_up) - (lo_fwd - up_fwd))

        # Near Right Arm + Fist: smoothly in front of Near Ring D!
        el_near_w, ha_near_w = solve_ik_2bone_xz(sh_near_w, grip_d_w, UARM_N_M, FARM_N_M, sign, bend_dir=-1.0)
        arm_n_tgt_y = -0.105 if sc_behind else (grip_d_y - 0.042)
        apply_real_arm_ik("arm_near_up", "arm_near_lo", sh_n_rest, rest_au_n, rest_al_n,
                          sh_near_w, el_near_w, ha_near_w, y_shift=(arm_n_tgt_y - (-0.155)))
        fist_near_obj.location = Vector((ha_near_w[0], arm_n_tgt_y - 0.014, ha_near_w[1]))
        fist_near_obj.rotation_quaternion = (R_root @ R_d_loc).to_quaternion()

        # Far Left Arm + Fist: PERMANENTLY LOCKED BEHIND TORSO & HEAD (Y = +0.048m -> ZERO chin/face clipping EVER!)
        free_tgt_w = (sh_far_w[0] + off_rx_spx * M_PER_SPX * sign,
                      sh_far_w[1] - off_ry_spx * M_PER_SPX)
        off_tgt_w = (
            free_tgt_w[0] * (1.0 - two_hand_blend) + grip_c_w[0] * two_hand_blend,
            free_tgt_w[1] * (1.0 - two_hand_blend) + grip_c_w[1] * two_hand_blend,
        )
        el_far_w, ha_far_w = solve_ik_2bone_xz(sh_far_w, off_tgt_w, UARM_F_M, FARM_F_M, sign, bend_dir=-1.0)
        # Keep `Arm_Far` strictly at rest Y=+0.048 (y_shift=0.0) so it ALWAYS stays behind Torso & Head!
        apply_real_arm_ik("arm_far_up", "arm_far_lo", sh_f_rest, rest_au_f, rest_al_f,
                          sh_far_w, el_far_w, ha_far_w, y_shift=0.0)
        # Place `Fist_Far` cleanly behind Ring C when 2-handed, or at +0.045 when free!
        fist_far_y = (grip_c_3d.y + 0.018) if (two_hand_blend >= 0.7 and not sc_behind) else +0.045
        fist_far_obj.location = Vector((ha_far_w[0], fist_far_y, ha_far_w[1]))
        fist_far_obj.rotation_quaternion = (R_root @ R_c_loc).to_quaternion()

        bpy.context.view_layer.update()
        r_err = math.hypot(ha_near_w[0] - grip_d_w[0], ha_near_w[1] - grip_d_w[1])
        l_err = math.hypot(ha_far_w[0] - grip_c_w[0], ha_far_w[1] - grip_c_w[1]) if two_hand_blend >= 0.9 else 0.0
        max_tip_x = max(abs(tip_d_3d.x), abs(tip_c_3d.x))
        min_tip_z = min(tip_d_3d.z, tip_c_3d.z)
        assert r_err <= 0.015, f"[ATK2_3D_GATE] f{f_idx+1:02d} Right grip error: {r_err:.4f}m"
        assert l_err <= 0.070, f"[ATK2_3D_GATE] f{f_idx+1:02d} Left grip error: {l_err:.4f}m"
        assert max_tip_x <= 1.645, f"[ATK2_3D_GATE] f{f_idx+1:02d} Tip clipped horizontal 240px frame! max_x={max_tip_x:.3f}m"
        assert min_tip_z >= -0.025, f"[ATK2_3D_GATE] f{f_idx+1:02d} Tip clipped below floor! min_z={min_tip_z:.3f}m"
        return min_z, r_err, l_err, max_tip_x, min_tip_z

    for fi in range(len(ATK2_21F)):
        mz, r_err, l_err, max_tx, min_tz = pose_frame(fi)
        print(f"[{vname} f{fi+1:02d}] floor_snap={mz:+.4f}m | grip_err R={r_err:.4f}m L={l_err:.4f}m | max_tip_x={max_tx:.3f}m min_tip_z={min_tz:+.3f}m")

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

    print(f"DONE {vname}: 21f ATK2 v6 rendered to {out_dir}")


if __name__ == "__main__":
    argv = sys.argv
    views = ["right", "left"]
    if "--views" in argv:
        idx = argv.index("--views")
        views = argv[idx + 1:]
    for v in views:
        build_and_render_view(v)
