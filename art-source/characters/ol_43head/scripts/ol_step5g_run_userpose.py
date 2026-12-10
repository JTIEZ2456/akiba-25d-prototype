"""
OL 4.3-Head Side-Profile Run — Step 5G (User-Posed Blender Mannequin Match v10):
Implements the EXACT 3D pose & angles posed by the user in Blender (`media_1796847710213_975d9bf2.jpg`):
  - Spine forward lean: +46.1 deg from vertical (athletic anime sprint lean; +5.5 deg on OL's 40.6 deg side master)
  - Head: upright (~0..+4 deg), looking straight ahead (+X), crown-welded zero-shimmer lock
  - Near/Right V-Arm: upper_arm = -44.7 deg (down-back), forearm = -128.0 deg (up-back, crisp 83 deg V-bend),
    2-layer 3D Clenched Fist gripping the UPPER smooth C-handle ring behind her shoulder!
  - Giant Scissors (locked S1 0.95x = 1.52m):
      * Pitch = +14.9 deg forward-up above horizontal
      * Blade_C (smooth loop) on TOP inside near fist; Blade_D (industrial jagged spur) on BOTTOM behind back!
      * Violet hex pivot sits cleanly behind cheek/ear level (~0.75 down head height)
      * Closed tapered blade protrudes cleanly forward-up past eye/nose/visor height (~0.42 down head height)
      * Clean 3D perspective (rx=-11 deg, rz=+12 deg) strictly behind Head_Side (-0.155) & in front of HairBack (+0.48)
  - Far/Left Arm: athletic forward sprint pump in front of chest (upper ~+10 deg, forearm ~+122 deg)
  - 8-Frame Athletic Sprint Cycle anchored to user's exact Frame-1 stride (+45 deg / 28 deg front leg, -55 deg / 88 deg curled rear leg)
"""
import os
import sys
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

# Rest OL_RunSide spine lean (pelvis 550,560 -> neck 700,385) = +40.6 deg!
# User posed mannequin spine lean = +46.1 deg -> BASE_LEAN_EXTRA = +5.5 deg!
BASE_LEAN_EXTRA = 5.5

# 16-FRAME ULTRA-SMOOTH CHIE SATONAKA FULL-STRIDE RUN CYCLE (v18 — 48ms/f = 20.8fps, 2x frame smoothness!)
# Odd frames (F01, F03, F05, F07 + mirrors F09, F11, F13, F15) = EXACT Chie P4A keyframes!
# Even frames (F02, F04, F06, F08 + mirrors F10, F12, F14, F16) = C1 smooth anticipation, parabolic flight & weight absorption!
# (stance_leg, air_z, t_bob, th_n, kn_n, ft_n_w, th_f, kn_f, ft_f_w, arm_n_u, arm_f_u)
N_FRAMES = 16
OL_USER_RUN_16F = [
    # --- HALF-CYCLE A (F01..F08) ---
    # F01: LAUNCH / PUSH-OFF (Far straight -44d vertical tiptoe | Near high-tucked knee +64d)
    ("far",  0.000, -1.5,  +64.0, 112.0, -34.0,   -44.0,   2.0,  +4.0,  -18.0, +20.0),
    # F02: TAKEOFF LIFT (Parabolic rise -> target head_z = 1.484m! Near shin whips forward +58d/kn30d clearly airborne!)
    ("air",  1.484, -1.0,  +58.0,  30.0, +72.0,   -50.0,  24.0, -24.0,  -12.0, +14.0),
    # F03: AIRBORNE FULL-SPLIT PEAK (TRUE PARABOLIC PEAK head_z = 1.498m! Near straight +47d toe-up | Far horiz kick -52d)
    ("air",  1.498, -0.5,  +47.0,   2.0, +90.0,   -52.0,  50.0, -50.0,   -6.0,  +8.0),
    # F04: PRE-LANDING DESCENT (Smooth descent head_z = 1.486m! Near prepares to strike | Far curls high up-back)
    ("air",  1.486, +0.5,  +47.0,  16.0, +76.0,   -46.0,  74.0, -68.0,   +3.0,  -3.0),
    # F05: FLAT CONTACT + HIGH REAR KICK (Near 100% flat on floor | Far high rear kick peak)
    ("near", 0.000, +1.5,  +46.0,  34.0, +60.0,   -38.0,  95.0, -85.0,  +12.0, -14.0),
    # F06: WEIGHT ABSORPTION (Smooth sink into coil! Near flat knee 62d | Far swings down-forward)
    ("near", 0.000, +2.2,  +36.0,  62.0, +52.0,    -6.0, 108.0, -82.0,  +18.0, -20.0),
    # F07: DEEP SPRING COIL (LOWEST! Deep 74d crouch under hip | Far tucked high ahead)
    ("near", 0.000, +2.5,  +28.0,  74.0, +44.0,   +30.0, 116.0, -75.0,  +22.0, -24.0),
    # F08: EXTENSION DRIVE (Smooth rise into launch! Near pushes off ball of foot | Far drives high knee upward)
    ("near", 0.000, +0.5,  -18.0,  42.0, +20.0,   +49.0, 118.0, -55.0,   +4.0,  -4.0),

    # --- HALF-CYCLE B (F09..F16 — 100% EXACT SYMMETRIC MIRROR!) ---
    # F09: LAUNCH MIRROR
    ("near", 0.000, -1.5,  -44.0,   2.0,  +4.0,   +64.0, 112.0, -34.0,  +20.0, -20.0),
    # F10: TAKEOFF LIFT MIRROR
    ("air",  1.484, -1.0,  -50.0,  24.0, -24.0,   +58.0,  30.0, +72.0,  +14.0, -14.0),
    # F11: AIRBORNE FULL-SPLIT PEAK MIRROR
    ("air",  1.498, -0.5,  -52.0,  50.0, -50.0,   +47.0,   2.0, +90.0,   +8.0,  -8.0),
    # F12: PRE-LANDING DESCENT MIRROR
    ("air",  1.486, +0.5,  -46.0,  74.0, -68.0,   +47.0,  16.0, +76.0,   -3.0,  +3.0),
    # F13: FLAT CONTACT MIRROR
    ("far",  0.000, +1.5,  -38.0,  95.0, -85.0,   +46.0,  34.0, +60.0,  -12.0, +14.0),
    # F14: WEIGHT ABSORPTION MIRROR
    ("far",  0.000, +2.2,   -6.0, 108.0, -82.0,   +36.0,  62.0, +52.0,  -18.0, +20.0),
    # F15: DEEP SPRING COIL MIRROR
    ("far",  0.000, +2.5,  +30.0, 116.0, -75.0,   +28.0,  74.0, +44.0,  -22.0, +24.0),
    # F16: EXTENSION DRIVE MIRROR
    ("far",  0.000, +0.5,  +49.0, 118.0, -55.0,   -18.0,  42.0, +20.0,   -4.0,  +4.0),
]


def eval_continuous_secondary_physics(f_idx_0):
    """
    C-infinity continuous sinusoidal traveling-wave physics across 8-frame half-cycle (16-frame full cycle)!
    """
    phi = 2.0 * math.pi * (f_idx_0 % 8) / 8.0
    b_wave = math.sin(phi - 0.18 * math.pi)
    b_dz = 0.032 * b_wave
    b_ry = -13.5 * b_wave
    b_sx = 1.0 - 0.08 * b_wave
    b_sz = 1.0 + 0.08 * b_wave

    co1 = -2.0  - 22.0 * math.cos(phi - 0.25)
    co2 = -2.0  - 20.0 * math.cos(phi - 1.35)
    co3 = -4.0  - 28.0 * math.cos(phi - 2.35)
    # Coat_Under now rides parented under coat_o_1 with coordinated gentle cloth lag (NEVER splits hollow!)
    cu1 = -4.0  -  9.0 * math.sin(phi - 0.50)
    cu2 = +4.0  - 16.0 * math.sin(phi - 1.40)

    hr1 = -5.0  + 15.0 * math.cos(phi - 0.20)
    hr2 = +2.0  + 20.0 * math.cos(phi - 1.55)
    hr3 = +2.0  + 28.0 * math.cos(phi - 2.65)

    sc_wave = -math.cos(phi)
    sc_pitch = 17.75 + 4.75 * sc_wave   # +13.0 .. +22.5 deg (+-3.5d/frame smooth!)
    piv_dz   = 0.001 + 0.017 * sc_wave  # -0.016 .. +0.018 m

    return (b_dz, b_ry, b_sx, b_sz), (co1, co2, co3, cu1, cu2), (hr1, hr2, hr3), (sc_pitch, piv_dz)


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


def create_reversed_middle_grip_hand(name, col, sign, mat_skin, mat_skin_shd):
    """
    3D Reversed Palm-Outward Hand matching user's exact reference (`media_1796850296364_90296e2c.png`):
      - Wrist rises smoothly from bottom-front (`P_WRIST_LOCAL`)
      - Clean bright lit PALM (`掌心朝外`) faces outward toward game camera (+cam_y)
      - THUMB stands upright on the front/head-ward side (+Z, +X) right beside the curled index finger
      - 4 CURLED FINGERS step in a crisp diagonal staircase on the back/top (-Z, +X), wrapping
        around the middle scissor handle bar (z=-0.50, x=+0.02) and curling inward into the palm!
    Bound 100% to `scissor_pivot` -> 0.0000m slip on all 8 frames!
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    cam_y = sign

    # 1) Wrist base (connects cleanly to white sleeve cuff below-front of middle bar)
    ret_w = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_w["verts"]:
        v.co = Vector((-0.056 + v.co.x * 0.024, +0.032 * cam_y + v.co.y * 0.016, -0.486 + v.co.z * 0.026))
        for f in v.link_faces:
            f.material_index = 0

    # 2) Broad Lit Outward-Facing Palm (`掌心朝外`) + Thenar Pad on right/front side
    ret_p = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_p["verts"]:
        v.co = Vector((-0.016 + v.co.x * 0.036, +0.038 * cam_y + v.co.y * 0.017, -0.492 + v.co.z * 0.038))
        for f in v.link_faces:
            f.material_index = 0

    # 3) Upright Thumb on the FRONT (+Z, toward head/blade) side of palm — exact match to reference drawing!
    ret_t1 = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_t1["verts"]:
        v.co = Vector((+0.014 + v.co.x * 0.026, +0.044 * cam_y + v.co.y * 0.015, -0.452 + v.co.z * 0.018))
        for f in v.link_faces:
            f.material_index = 0
    ret_t2 = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret_t2["verts"]:
        v.co = Vector((+0.046 + v.co.x * 0.024, +0.046 * cam_y + v.co.y * 0.014, -0.446 + v.co.z * 0.015))
        for f in v.link_faces:
            f.material_index = 0

    # 4) 4 Stepped Curled Fingers wrapping around the middle handle bar in a diagonal staircase
    #    (Index highest at top-middle -> Middle -> Ring -> Pinky stepping down-left into palm crease!)
    finger_specs = [
        # (x_top, z_pos, r_len, mat_idx_front)
        (+0.056, -0.474, 0.020, 0),  # Index (tallest right beside thumb!)
        (+0.042, -0.494, 0.020, 1),  # Middle
        (+0.028, -0.514, 0.019, 0),  # Ring
        (+0.014, -0.532, 0.017, 1),  # Pinky (lowest outer step)
    ]
    for fx, fz, fr, fm_idx in finger_specs:
        # Back knuckle curving behind bar through upper ring opening
        ret_b = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret_b["verts"]:
            v.co = Vector((fx + 0.006 + v.co.x * 0.016, -0.024 * cam_y + v.co.y * 0.016, fz + v.co.z * 0.012))
            for f in v.link_faces:
                f.material_index = 1
        # Top arch wrapping cleanly over middle handle bar
        ret_a = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret_a["verts"]:
            v.co = Vector((fx + 0.004 + v.co.x * 0.015, +0.012 * cam_y + v.co.y * 0.022, fz + v.co.z * 0.012))
            for f in v.link_faces:
                f.material_index = 1
        # Curled front finger pad tucking cleanly into palm crease (`y = +0.050*cam_y`)!
        ret_f = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret_f["verts"]:
            v.co = Vector((fx - 0.016 + v.co.x * fr, +0.050 * cam_y + v.co.y * 0.014, fz + 0.004 + v.co.z * 0.011))
            for f in v.link_faces:
                f.material_index = fm_idx

    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_skin)
    obj.data.materials.append(mat_skin_shd)
    return obj


def create_coat_lining_bridge(name, col, sign, mat_lining):
    """
    Solid subdivided 3D purple inner-lining bridge strictly behind both legs (Y=+0.112) sealing the
    thigh-cutout void between Coat_Outer_Side and Coat_Under_Side so the trench coat stays 100% continuous!
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    # 5x4 grid spanning from upper edge (tucked inside Coat_Outer_Side) down to lower edge (tucked inside Coat_Under_Side)
    # Top row (v=1): (-0.16, 0.72) -> (-0.60, 0.68)
    # Bot row (v=0): (-0.12, 0.54) -> (-0.48, 0.42)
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
            x = x_bot + tv * (x_top - x_bot)
            z = z_bot + tv * (z_top - z_bot)
            row.append(bm.verts.new((x, 0.112, z)))
        verts.append(row)
    for j in range(nz - 1):
        for i in range(nx - 1):
            v00, v10 = verts[j][i], verts[j][i + 1]
            v11, v01 = verts[j + 1][i + 1], verts[j + 1][i]
            if sign > 0:
                bm.faces.new((v00, v10, v11, v01))
            else:
                bm.faces.new((v00, v01, v11, v10))
    # Give slight 3D cloth thickness via solidify-style extrusion (+0.014 in +Y)
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    ext_v = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_v, vec=(0.0, 0.014, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_lining)
    return obj


def create_thigh_hip_cap(name, col, hip_xz, y_val, sign, mat_tights):
    """
    Rounded volumetric hip-socket ball cap at top of each thigh (`Leg_Near_Side` / `Leg_Far_Side`)
    bound to `leg_*_th` with matching `part_type` -> rotates seamlessly inside skirt at ANY angle
    (+64d forward to -52d back) with ZERO cutout bite/notch!
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    hx, hz = hip_xz
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret["verts"]:
        # Slightly elongated smoothly into the upper thigh axis so it blends with zero ridge!
        v.co = Vector((
            hx + 0.018 * sign + v.co.x * 0.092,
            y_val + v.co.y * 0.024,
            hz - 0.018 + v.co.z * 0.092,
        ))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_tights)
    return obj


def measure_rest_fwd_deg(bone, sign):
    v = bone.tail_local - bone.head_local
    return math.degrees(math.atan2(v.x * sign, -v.z))


def build_side_rig_userpose(vname, col, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs, coat_bridge_obj, hip_cap_near, hip_cap_far):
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

    # 3-segment HairBack S-wave chain (nape -> mid -> lower -> tip)
    hair_0 = px_to_xz(640, 305, flip)
    hair_1 = px_to_xz(565, 310, flip)
    hair_2 = px_to_xz(485, 320, flip)
    hair_3 = px_to_xz(405, 335, flip)

    # 3-segment Coat_Outer traveling cloth wave chain
    coat_o_0 = px_to_xz(520, 440, flip)
    coat_o_1 = px_to_xz(405, 455, flip)
    coat_o_2 = px_to_xz(295, 478, flip)
    coat_o_3 = px_to_xz(185, 515, flip)

    # 2-segment Coat_Under sweeping hem chain
    coat_u_0 = px_to_xz(520, 575, flip)
    coat_u_1 = px_to_xz(468, 642, flip)
    coat_u_2 = px_to_xz(412, 705, flip)

    # Dedicated Chest Bust spring bone centered on Torso_Side bust apex (658, 446)!
    bust_xz = px_to_xz(658, 446, flip)
    bust_tip = px_to_xz(705, 446, flip)

    sh_n_xz = px_to_xz(605, 385, flip)
    el_n_xz = px_to_xz(505, 415, flip)
    ha_n_xz = px_to_xz(545, 470, flip)

    sh_f_xz = px_to_xz(715, 440, flip)
    el_f_xz = px_to_xz(755, 515, flip)
    ha_f_xz = px_to_xz(812, 470, flip)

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

    add_bone("chest_bust", bust_xz, bust_tip, -0.06, "pelvis")

    # 3-layer x 3-segment silky streaming HairBack_Side (Top flyaway / Mid core / Low under-curtain)
    hair_layers = [
        ("hair_top", +0.10),
        ("hair_mid",  0.00),
        ("hair_low", -0.10),
    ]
    for lname, dz_l in hair_layers:
        h0 = (hair_0[0], hair_0[1] + dz_l)
        h1 = (hair_1[0], hair_1[1] + dz_l)
        h2 = (hair_2[0], hair_2[1] + dz_l)
        h3 = (hair_3[0], hair_3[1] + dz_l)
        add_bone(f"{lname}_1", h0, h1, 0.125, "head")
        add_bone(f"{lname}_2", h1, h2, 0.125, f"{lname}_1")
        add_bone(f"{lname}_3", h2, h3, 0.125, f"{lname}_2")

    add_bone("coat_o_1", coat_o_0, coat_o_1, 0.085, "pelvis")
    add_bone("coat_o_2", coat_o_1, coat_o_2, 0.085, "coat_o_1")
    add_bone("coat_o_3", coat_o_2, coat_o_3, 0.085, "coat_o_2")

    add_bone("coat_u_1", coat_u_0, coat_u_1, 0.100, "coat_o_1")
    add_bone("coat_u_2", coat_u_1, coat_u_2, 0.100, "coat_u_1")

    add_bone("arm_near_up", sh_n_xz, el_n_xz, -0.088, "chest")
    add_bone("arm_near_lo", el_n_xz, ha_n_xz, -0.088, "arm_near_up")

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

    def bind_3bone_chain(obj, b1, b2, b3, p0_xz, p1_xz, p2_xz, p3_xz):
        vg1 = obj.vertex_groups.new(name=b1)
        vg2 = obj.vertex_groups.new(name=b2)
        vg3 = obj.vertex_groups.new(name=b3)
        p0 = Vector((p0_xz[0], p0_xz[1]))
        p3 = Vector((p3_xz[0], p3_xz[1]))
        dv = p3 - p0
        L = max(1e-5, dv.length)
        u = dv / L
        s1 = (Vector((p1_xz[0], p1_xz[1])) - p0).dot(u) / L
        s2 = (Vector((p2_xz[0], p2_xz[1])) - p0).dot(u) / L
        for v in obj.data.vertices:
            s = max(0.0, min(1.0, (Vector((v.co.x, v.co.z)) - p0).dot(u) / L))
            if s <= s1:
                t = max(0.0, min(1.0, s / max(1e-4, s1)))
                w2 = 0.5 * (t * t * (3.0 - 2.0 * t))
                vg1.add([v.index], 1.0 - w2, "REPLACE")
                vg2.add([v.index], w2, "REPLACE")
            elif s <= s2:
                t = max(0.0, min(1.0, (s - s1) / max(1e-4, s2 - s1)))
                # Smooth transition from (0.5 b1 + 0.5 b2) -> (0.5 b2 + 0.5 b3)
                w1 = 0.5 * (1.0 - t)
                w3 = 0.5 * t
                w2 = 1.0 - w1 - w3
                if w1 > 1e-4: vg1.add([v.index], w1, "REPLACE")
                vg2.add([v.index], w2, "REPLACE")
                if w3 > 1e-4: vg3.add([v.index], w3, "REPLACE")
            else:
                t = max(0.0, min(1.0, (s - s2) / max(1e-4, 1.0 - s2)))
                w3 = 0.5 + 0.5 * (t * t * (3.0 - 2.0 * t))
                vg2.add([v.index], 1.0 - w3, "REPLACE")
                vg3.add([v.index], w3, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_torso_with_bust(obj, b_pelv, b_bust, bust_ctr_xz):
        vg_p = obj.vertex_groups.new(name=b_pelv)
        vg_b = obj.vertex_groups.new(name=b_bust)
        bx, bz = bust_ctr_xz
        # Smooth localized elliptical Gaussian falloff around bust apex (collar & waist stay 100% solid!)
        rx, rz = 0.155, 0.125
        for v in obj.data.vertices:
            dx = (v.co.x - bx) / rx
            dz = (v.co.z - bz) / rz
            r2 = dx * dx + dz * dz
            # Restrict strictly to front-chest side (never deform back/shoulder spine!)
            fwd_ok = (v.co.x - bx) * sign > -0.10
            if r2 < 1.0 and fwd_ok:
                w_b = (1.0 - r2) * (1.0 - r2)
                w_b = min(0.95, w_b * 1.15)
            else:
                w_b = 0.0
            if w_b > 1e-4:
                vg_b.add([v.index], w_b, "REPLACE")
            if 1.0 - w_b > 1e-4:
                vg_p.add([v.index], 1.0 - w_b, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    def bind_hairback_side_3x3(obj, p0_xz, p1_xz, p2_xz, p3_xz):
        z_layers = [("hair_top", 1.23), ("hair_mid", 1.11), ("hair_low", 0.99)]
        sigma_z = 0.095
        vgs = {}
        for lname, _ in z_layers:
            for seg in ("1", "2", "3"):
                bname = f"{lname}_{seg}"
                vgs[bname] = obj.vertex_groups.new(name=bname)
        p0 = Vector((p0_xz[0], p0_xz[1]))
        p3 = Vector((p3_xz[0], p3_xz[1]))
        dv = p3 - p0
        L = max(1e-5, dv.length)
        u = dv / L
        s1 = (Vector((p1_xz[0], p1_xz[1])) - p0).dot(u) / L
        s2 = (Vector((p2_xz[0], p2_xz[1])) - p0).dot(u) / L
        for v in obj.data.vertices:
            wz_raw = [math.exp(-0.5 * ((v.co.z - zc) / sigma_z) ** 2) for _, zc in z_layers]
            wz_sum = sum(wz_raw) + 1e-8
            wz = [w / wz_sum for w in wz_raw]
            s = max(0.0, min(1.0, (Vector((v.co.x, v.co.z)) - p0).dot(u) / L))
            if s <= s1:
                t = max(0.0, min(1.0, s / max(1e-4, s1)))
                w2 = 0.5 * (t * t * (3.0 - 2.0 * t))
                ws = (1.0 - w2, w2, 0.0)
            elif s <= s2:
                t = max(0.0, min(1.0, (s - s1) / max(1e-4, s2 - s1)))
                w1 = 0.5 * (1.0 - t)
                w3 = 0.5 * t
                ws = (w1, 1.0 - w1 - w3, w3)
            else:
                t = max(0.0, min(1.0, (s - s2) / max(1e-4, 1.0 - s2)))
                w3 = 0.5 + 0.5 * (t * t * (3.0 - 2.0 * t))
                ws = (0.0, 1.0 - w3, w3)
            for (lname, _), wzi in zip(z_layers, wz):
                for seg, wsi in zip(("1", "2", "3"), ws):
                    w = wzi * wsi
                    if w > 1e-4:
                        vgs[f"{lname}_{seg}"].add([v.index], w, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bind_single(part_objs["Head_Side"], "head")
    bind_hairback_side_3x3(part_objs["HairBack_Side"], hair_0, hair_1, hair_2, hair_3)
    bind_3bone_chain(part_objs["Coat_Outer_Side"], "coat_o_1", "coat_o_2", "coat_o_3", coat_o_0, coat_o_1, coat_o_2, coat_o_3)
    bind_axis_gradient(part_objs["Coat_Under_Side"], "coat_u_1", "coat_u_2", coat_u_0, coat_u_2, mid_split=coat_u_1, band=0.08)
    # Smoothly skin Coat_Lining_Bridge vertically between coat_u_1 (bottom) and coat_o_1/coat_o_2 (top)!
    vg_bo1 = coat_bridge_obj.vertex_groups.new(name="coat_o_1")
    vg_bu1 = coat_bridge_obj.vertex_groups.new(name="coat_u_1")
    for v in coat_bridge_obj.data.vertices:
        t = max(0.0, min(1.0, (v.co.z - 0.44) / 0.28))
        w_top = t * t * (3.0 - 2.0 * t)
        vg_bo1.add([v.index], w_top, "REPLACE")
        vg_bu1.add([v.index], 1.0 - w_top, "REPLACE")
    mod_br = coat_bridge_obj.modifiers.new("Armature", "ARMATURE")
    mod_br.object = arm_obj
    mod_br.use_deform_preserve_volume = True
    bind_torso_with_bust(part_objs["Torso_Side"], "pelvis", "chest_bust", bust_xz)
    bind_axis_gradient(part_objs["Arm_Near_Side"], "arm_near_up", "arm_near_lo", sh_n_xz, ha_n_xz)
    bind_axis_gradient(arm_vcarry_obj, "arm_v_up", "arm_v_lo", sh_v_xz, wr_v_xz, mid_split=el_v_xz, band=0.055)
    # LOCK Reversed Palm-Outward Grip Hand directly onto `scissor_pivot` -> 0.000m slip during full 16d swing!
    bind_single(fist_vcarry_obj, "scissor_pivot")
    bind_axis_gradient(part_objs["Arm_Far_Side"],  "arm_far_up",  "arm_far_lo",  sh_f_xz, ha_f_xz)
    bind_leg_along_axis(part_objs["Leg_Near_Side"], "leg_near_th", "leg_near_sh", "foot_near")
    bind_leg_along_axis(part_objs["Leg_Far_Side"],  "leg_far_th",  "leg_far_sh",  "foot_far")
    bind_single(hip_cap_near, "leg_near_th")
    bind_single(hip_cap_far,  "leg_far_th")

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
    L_ARM_UP  = (pb["arm_v_up"].bone.tail_local - pb["arm_v_up"].bone.head_local).length
    L_ARM_LO  = (pb["arm_v_lo"].bone.tail_local - pb["arm_v_lo"].bone.head_local).length
    # Exact local wrist connection point on the locked Reference Palm-Outward Hand!
    P_WRIST_LOCAL = Vector((-0.056, +0.032 * sign, -0.486))

    def solve_2bone_v_ik(sh_xz, wr_xz):
        """Exact 2-bone analytical Elbow-Down V-bend IK from shoulder sh_xz to wrist wr_xz!"""
        sx, sz = sh_xz
        wx, wz = wr_xz
        dx = wx - sx
        dz = wz - sz
        D = math.hypot(dx, dz)
        d_min = abs(L_ARM_UP - L_ARM_LO) + 0.008
        d_max = (L_ARM_UP + L_ARM_LO) - 0.006
        if D < 1e-5:
            dx, dz, D = -0.1 * sign, -0.1, 0.1414
        if D > d_max:
            sc = d_max / D
            dx *= sc; dz *= sc; D = d_max
        elif D < d_min:
            sc = d_min / D
            dx *= sc; dz *= sc; D = d_min
        a = (L_ARM_UP * L_ARM_UP - L_ARM_LO * L_ARM_LO + D * D) / (2.0 * D)
        h = math.sqrt(max(0.0, L_ARM_UP * L_ARM_UP - a * a))
        ux, uz = dx / D, dz / D
        # Two perpendicular candidates: (-uz, +ux) and (+uz, -ux). Pick the one pointing MORE DOWNWARD (smaller z)!
        c1x, c1z = sx + a * ux - h * uz, sz + a * uz + h * ux
        c2x, c2z = sx + a * ux + h * uz, sz + a * uz - h * ux
        ex, ez = (c1x, c1z) if c1z < c2z else (c2x, c2z)
        ua_deg = math.degrees(math.atan2((ex - sx) * sign, -(ez - sz)))
        fa_deg = math.degrees(math.atan2((wx - ex) * sign, -(wz - ez)))
        return ua_deg, fa_deg, (ex, ez)

    def foot_ry_world(th_fwd, kn_flex, ft_world_tgt):
        shin_fwd = th_fwd - kn_flex
        return -((ft_world_tgt - shin_fwd) - (rest_ft - rest_sh)) * sign

    def eval_mesh_min_z(obj):
        deps = bpy.context.evaluated_depsgraph_get()
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        mz = min((eo.matrix_world @ v.co).z for v in me.vertices)
        eo.to_mesh_clear()
        return mz

    def build_action(act_name, armed):
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        if arm_obj.animation_data is None:
            arm_obj.animation_data_create()
        arm_obj.animation_data.action = act

        for f_i in range(1, N_FRAMES + 1):
            row = OL_USER_RUN_16F[f_i - 1]
            (stance_leg, air_z, t_bob,
             th_n, kn_n, ft_n_w, th_f, kn_f, ft_f_w,
             arm_n_u, arm_f_u) = row

            reset_pose()

            # 1) EXACT USER SPINE LEAN (+46.1 deg from vertical) + Upright Head!
            p_lean = BASE_LEAN_EXTRA + t_bob
            set_world_rot("pelvis", ry_deg=p_lean * sign)
            set_world_rot("head",   ry_deg=-p_lean * sign)

            # 2) Smooth 16-Frame Chie Full-Stride Leg Arc + Exact World Foot Angles!
            set_world_rot("leg_near_th", ry_deg=(rest_th - p_lean - th_n) * sign)
            set_world_rot("leg_near_sh", ry_deg=((rest_sh - rest_th) + kn_n) * sign)
            set_world_rot("foot_near",   ry_deg=foot_ry_world(th_n, kn_n, ft_n_w))

            set_world_rot("leg_far_th",  ry_deg=(rest_th - p_lean - th_f) * sign)
            set_world_rot("leg_far_sh",  ry_deg=((rest_sh - rest_th) + kn_f) * sign)
            set_world_rot("foot_far",    ry_deg=foot_ry_world(th_f, kn_f, ft_f_w))

            # 3) Exact Mesh-Evaluated Ground Lock (0.000m Stance Flush + Parabolic Flight Arc!)
            x_shift = 0.04 * sign
            set_world_loc("pelvis", dx=x_shift, dy=0.0, dz=0.0)
            bpy.context.view_layer.update()

            mz_n = eval_mesh_min_z(part_objs["Leg_Near_Side"])
            mz_f = eval_mesh_min_z(part_objs["Leg_Far_Side"])
            if stance_leg == "near":
                dz_g = 0.000 - mz_n
            elif stance_leg == "far":
                dz_g = 0.000 - mz_f
            else:
                # True parabolic flight apex: directly drive head_z along smooth single-peak arc!
                dz_g = air_z - pb["head"].tail.z
            set_world_loc("pelvis", dx=x_shift, dy=0.0, dz=dz_g)
            bpy.context.view_layer.update()

            if armed and vname == "right":
                mz_n2 = eval_mesh_min_z(part_objs["Leg_Near_Side"])
                mz_f2 = eval_mesh_min_z(part_objs["Leg_Far_Side"])
                print(f"[RUN_LEG_GATE f{f_i:02d} {stance_leg:4s}] near_z={mz_n2:+.3f}m far_z={mz_f2:+.3f}m | "
                      f"head_z={pb['head'].tail.z:.3f}m | dz_g={dz_g:+.3f}m")
                if stance_leg == "near":
                    assert abs(mz_n2) <= 0.005, f"f{f_i} near stance not flush: {mz_n2}"
                    assert mz_f2 >= 0.045, f"f{f_i} swing far foot drags near floor: {mz_f2}"
                elif stance_leg == "far":
                    assert abs(mz_f2) <= 0.005, f"f{f_i} far stance not flush: {mz_f2}"
                    assert mz_n2 >= 0.045, f"f{f_i} swing near foot drags near floor: {mz_n2}"
                else:
                    assert min(mz_n2, mz_f2) >= 0.012, f"f{f_i} flight frame touches floor: {min(mz_n2, mz_f2)}"

            # 4) C-Infinity Continuous Traveling-Wave Secondary Physics (Bust + 3-Seg Coat + 3-Seg Hair!)
            (b_dz, b_ry, b_sx, b_sz), (co1, co2, co3, cu1, cu2), (hr1, hr2, hr3), (ang_fwd_up, piv_dz) = \
                eval_continuous_secondary_physics(f_i - 1)
            set_world_loc("chest_bust", dx=0.008 * sign if b_dz < 0 else 0.004 * sign, dy=0.0, dz=b_dz)
            set_world_rot("chest_bust", ry_deg=b_ry * sign)
            pb["chest_bust"].scale = (b_sx, 1.0, b_sz)

            set_world_rot("coat_o_1", ry_deg=co1 * sign)
            set_world_rot("coat_o_2", ry_deg=co2 * sign)
            set_world_rot("coat_o_3", ry_deg=co3 * sign)
            set_world_rot("coat_u_1", ry_deg=cu1 * sign)
            set_world_rot("coat_u_2", ry_deg=cu2 * sign)

            # 3-layer x 3-segment silky streaming wind-wave hair (phase-staggered top/mid/low + vertical fan breath!)
            phi_h = 2.0 * math.pi * ((f_i - 1) % 8) / 8.0
            # Top flyaway strand (leads -0.38 rad, airier whip + upward billow)
            set_world_rot("hair_top_1", ry_deg=(-6.0 + 17.0 * math.cos(phi_h + 0.18)) * sign)
            set_world_rot("hair_top_2", ry_deg=(+3.0 + 23.0 * math.cos(phi_h - 1.15)) * sign)
            set_world_rot("hair_top_3", ry_deg=(+4.0 + 32.0 * math.cos(phi_h - 2.25)) * sign)
            set_world_loc("hair_top_3", dz=+0.024 * math.sin(phi_h - 1.40))
            # Mid core stream
            set_world_rot("hair_mid_1", ry_deg=hr1 * sign)
            set_world_rot("hair_mid_2", ry_deg=hr2 * sign)
            set_world_rot("hair_mid_3", ry_deg=hr3 * sign)
            set_world_loc("hair_mid_3", dz=+0.012 * math.sin(phi_h - 1.70))
            # Lower under-curtain (lags +0.42 rad, opens downward/outward for volume breathing!)
            set_world_rot("hair_low_1", ry_deg=(-3.0 + 13.0 * math.cos(phi_h - 0.62)) * sign)
            set_world_rot("hair_low_2", ry_deg=(+1.0 + 19.0 * math.cos(phi_h - 1.97)) * sign)
            set_world_rot("hair_low_3", ry_deg=(+1.0 + 26.0 * math.cos(phi_h - 3.07)) * sign)
            set_world_loc("hair_low_3", dz=-0.022 * math.sin(phi_h - 1.90))

            # 5 & 6) Continuous Sinusoidal Giant Scissors Swing + Locked Reference Palm-Out Hand + Open V-Arm IK!
            bpy.context.view_layer.update()
            if armed:
                set_world_rot("arm_far_up", ry_deg=(+4.0 + arm_f_u * 0.95) * sign)
                set_world_rot("arm_far_lo", ry_deg=(-4.0) * sign)

                sh_w = pb["arm_v_up"].head.copy()
                ry_sc = +(90.0 - ang_fwd_up) * sign
                R_base = Euler((
                    math.radians(-11.0),
                    math.radians(ry_sc),
                    math.radians(+12.0 * sign),
                ), "XYZ").to_matrix()
                R_sc = (R_base @ Matrix.Rotation(math.radians(180.0), 3, "Z")) if not flip else R_base

                u_blade = R_sc @ Vector((0.0, 0.0, 1.0))
                pivot_pos = Vector((
                    sh_w.x + 0.148 * sign,
                    +0.072,
                    sh_w.z + 0.142 + piv_dz,
                ))
                set_root_child_world_deform("scissor_pivot", pivot_pos, R_sc)
                pb["scissor_blade_C"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb["scissor_blade_D"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

                w_tgt = pivot_pos + (R_sc @ P_WRIST_LOCAL)
                ua_tgt, fa_tgt, el_xz = solve_2bone_v_ik((sh_w.x, sh_w.z), (w_tgt.x, w_tgt.z))
                ry_v_up = (rest_v_up - p_lean - ua_tgt) * sign
                ry_v_lo = ((rest_v_lo - rest_v_up) - (fa_tgt - ua_tgt)) * sign
                set_world_rot("arm_v_up", ry_deg=ry_v_up)
                set_world_rot("arm_v_lo", ry_deg=ry_v_lo)

                bpy.context.view_layer.update()
                fa_w = pb["arm_v_lo"].tail
                grip_err = math.hypot(fa_w.x - w_tgt.x, fa_w.z - w_tgt.z)
                v_u = Vector((el_xz[0] - sh_w.x, el_xz[1] - sh_w.z))
                v_f = Vector((w_tgt.x - el_xz[0], w_tgt.z - el_xz[1]))
                el_bend = math.degrees(v_u.angle(v_f))
                if vname == "right":
                    tip_pos = pivot_pos + u_blade * 0.765
                    print(f"[V18_16F_GATE f{f_i:02d}] sc_pitch={ang_fwd_up:+5.1f}d (dz={piv_dz:+.3f}m) | "
                          f"V_arm=(ua={ua_tgt:+5.1f}d, fa={fa_tgt:+6.1f}d, bend={el_bend:5.1f}d) | "
                          f"wrist_err={grip_err:.4f}m | tip_z={tip_pos.z:.3f}m")
                assert grip_err <= 0.012, f"f{f_i} V-arm detached from locked scissor grip: {grip_err:.4f}m"
                assert 65.0 <= el_bend <= 118.0, f"f{f_i} V-arm elbow too squished/collapsed: {el_bend:.1f}d"
            else:
                set_world_rot("arm_near_up", ry_deg=(-8.0 + arm_n_u) * sign)
                set_world_rot("arm_near_lo", ry_deg=(-6.0) * sign)
                set_world_rot("arm_far_up",  ry_deg=(+4.0 + arm_f_u * 0.95) * sign)
                set_world_rot("arm_far_lo",  ry_deg=(-4.0) * sign)
                set_world_loc("scissor_pivot", 0.0, 2.0, -5.0)

            key_all(f_i)

        return act

    act_armed   = build_action(f"Run_UserPose_Armed_{vname}",   armed=True)
    act_unarmed = build_action(f"Run_UserPose_Unarmed_{vname}", armed=False)
    return arm_obj, act_armed, act_unarmed


def setup_camera(scene):
    cam_data = bpy.data.cameras.new("Cam_Ortho_240_UserRun")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE_240
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("Cam_Ortho_240_UserRun", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.5, CAM_Z_CENTER_240)
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    scene.camera = cam_obj
    return cam_obj


def render_3d_multiview_verification(scene, cam_ortho, target_center):
    out_dir = os.path.join(SIDE_DIR, "verify_3d_v10")
    os.makedirs(out_dir, exist_ok=True)
    scene.frame_set(1)
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512

    scene.camera = cam_ortho
    scene.render.filepath = os.path.join(out_dir, "view1_ortho.png")
    bpy.ops.render.render(write_still=True)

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
    aim_and_render("view2_front34.png", (cx + 1.85, cy - 2.35, cz + 0.75))
    aim_and_render("view3_back34.png",  (cx - 1.95, cy - 2.25, cz + 0.65))
    aim_and_render("view4_topdown.png", (cx + 0.05, cy - 0.55, cz + 3.10))

    scene.camera = cam_ortho
    bpy.data.objects.remove(p_cam, do_unlink=True)
    bpy.data.cameras.remove(p_data, do_unlink=True)


def main():
    verify_only = ("--verify-only" in sys.argv)
    scene = reset_scene()
    cam_ortho = setup_camera(scene)

    mat_steel = make_solid_emit_mat("MAT_Scissor_SideSteel", (0.24, 0.26, 0.33, 1.0))
    mat_purp  = make_solid_emit_mat("MAT_Scissor_PivotPurple", (0.55, 0.36, 0.96, 1.0))
    mat_skin     = make_solid_emit_mat("MAT_OL_FistSkin", (0.98, 0.80, 0.72, 1.0))
    mat_skin_shd = make_solid_emit_mat("MAT_OL_FistSkinShd", (0.76, 0.54, 0.50, 1.0))
    mat_coat_lin = make_solid_emit_mat("MAT_OL_CoatInnerLining", (0.1714, 0.0844, 0.3231, 1.0))
    mat_tights_hip = make_solid_emit_mat("MAT_OL_TightsHipCap", (0.105, 0.058, 0.054, 1.0))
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
            tex_fname = "Head_Side_tex_3d_shy.png" if pname == "Head_Side" else f"{pname}_tex_3d.png"
            tex_p = os.path.join(SIDE_DIR, "parts", vname, tex_fname)
            mat = make_tex_mat(f"MAT_Side_{vname}_{pname}", tex_p, interp="Closest")
            obj = import_part_obj(obj_p, f"OL_Side_{vname}_{pname}", col, [mat])
            obj["part_type"] = pname
            if pname == "HairBack_Side":
                obj.location.y += 0.38
            part_objs[pname] = obj

        sh_n_xz = px_to_xz(605, 385, flip)
        sh_st   = stay_px_to_xz(345, 305, flip)
        wr_st   = stay_px_to_xz(262, 456, flip)
        arm_dx = sh_n_xz[0] - sh_st[0]
        arm_dz = sh_n_xz[1] - sh_st[1]
        wr_v_xz = (wr_st[0] + arm_dx, wr_st[1] + arm_dz)

        mat_v_arm = make_tex_mat(f"MAT_VCarryArm_{vname}", os.path.join(BASE_DIR, "parts", vname, "Arm_Near_tex_3d_band.png"), interp="Closest")
        arm_vcarry_obj = import_part_obj(
            os.path.join(BASE_DIR, "meshes", vname, "OL_43Head_Arm_Near.obj"),
            f"OL_Side_{vname}_Arm_Near_VCarry", col, [mat_v_arm]
        )
        for v in arm_vcarry_obj.data.vertices:
            v.co.x += arm_dx
            v.co.y += 0.015
            v.co.z += arm_dz
        arm_vcarry_obj.data.update()
        arm_vcarry_obj["part_type"] = "Arm_Near_VCarry"

        # 3D Reversed Palm-Outward Grip Hand locked directly to scissor_pivot middle bar!
        fist_vcarry_obj = create_reversed_middle_grip_hand(
            f"OL_Side_{vname}_Fist_VCarry", col, sign, mat_skin, mat_skin_shd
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

        # Seamless purple inner-lining bridge sealing the thigh-cutout gap between Coat_Outer and Coat_Under!
        coat_bridge_obj = create_coat_lining_bridge(
            f"OL_Side_{vname}_Coat_Lining_Bridge", col, sign, mat_coat_lin
        )
        coat_bridge_obj["part_type"] = "Coat_Under_Side"

        # Seamless rounded hip-socket caps on both thighs (eliminates cutout bite during wide rear kick!)
        hip_xz_cap = px_to_xz(555, 565, flip)
        hip_cap_near = create_thigh_hip_cap(
            f"OL_Side_{vname}_HipCap_Near", col, hip_xz_cap, -0.025, sign, mat_tights_hip
        )
        hip_cap_near["part_type"] = "Leg_Near_Side"
        hip_cap_far = create_thigh_hip_cap(
            f"OL_Side_{vname}_HipCap_Far", col, hip_xz_cap, +0.025, sign, mat_tights_hip
        )
        hip_cap_far["part_type"] = "Leg_Far_Side"

        arm_obj, act_a, act_u = build_side_rig_userpose(
            vname, col, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs, coat_bridge_obj, hip_cap_near, hip_cap_far
        )
        view_data[vname] = (
            col, arm_obj, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs,
            coat_bridge_obj, hip_cap_near, hip_cap_far, act_a, act_u
        )

    blend_path = os.path.join(SIDE_DIR, "CH_OL_43Head_RunSide_v3_userpose.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("BLENDER_RUNSIDE_USERPOSE_SAVED:", blend_path)

    # 1) Render 4-angle 3D Multi-View Model Verification on RIGHT Armed f01!
    for other_v, (ocol, *_) in view_data.items():
        ocol.hide_viewport = (other_v != "right")
        ocol.hide_render   = (other_v != "right")
    col_r, arm_r, parts_r, av_r, fv_r, sc_r, _, _, _, act_ar, _ = view_data["right"]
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
    render_3d_multiview_verification(scene, cam_ortho, (0.12, 0.05, 0.90))
    print("VERIFY_3D_V10_OK")

    if verify_only:
        return

    # 2) Render 4x Supersampled (960x960 -> 240x240) Color + Part-ID Passes (8f, Right & Left)
    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    render_root = os.path.join(SIDE_DIR, "renders_4x")
    for vname in ("right", "left"):
        col, arm_obj, part_objs, arm_vcarry_obj, fist_vcarry_obj, sc_objs, coat_bridge_obj, hip_cap_near, hip_cap_far, act_a, act_u = view_data[vname]
        for other_v, (ocol, *_) in view_data.items():
            ocol.hide_viewport = (other_v != vname)
            ocol.hide_render   = (other_v != vname)

        all_mesh_objs = list(part_objs.values()) + [arm_vcarry_obj, fist_vcarry_obj, coat_bridge_obj, hip_cap_near, hip_cap_far] + list(sc_objs.values())
        orig_mats = {o: list(o.data.materials) for o in all_mesh_objs}

        for mode_name, act, show_weapon in [
            ("run_es_armed",   act_a, True),
            ("run_es_unarmed", act_u, False),
        ]:
            arm_obj.animation_data.action = act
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

            print(f"RENDER_4X_USERPOSE_OK: {mode_name}_{vname} ({N_FRAMES}f Color + PartID)")


if __name__ == "__main__":
    main()
