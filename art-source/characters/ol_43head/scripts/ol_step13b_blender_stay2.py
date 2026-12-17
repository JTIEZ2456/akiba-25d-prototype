"""
OL 4.3-Head — Step 13B (v4): NEW COMBAT STAY2 (16f)
Upgrades from v3 user feedback:
  1. REAL 2-BONE WEIGHTED TORSO SHOULDER HEAVE (`spine_lower` + `spine_upper` smoothstep vertex weights on `Torso_Side`):
     - Upper chest, white jacket collar, shoulder seam, AND both sleeves heave UP & DOWN TOGETHER by ~7cm (~8 native px!)
       as ONE welded anatomical unit -> HUGE, heavy, unmistakable forceful deep-breathing shoulder heave with ZERO sleeve detachment!
     - Shoulders visibly rise UP around the neck/collar on deep inhale (`f03..f06`) and DROP HEAVILY DOWN on exhale (`f09..f12`)!
  2. TRUE 3D WRAP-AROUND GRIPPING HANDS (`Fist_Near` & `Fist_Far`) + WRIST CUFF TRIM:
     - Pulls `Arm_Near` & `Arm_Far` IK wrist target back 3.2cm along the forearm so the old open-palm painted tip on `Arm_Far`
       never pokes awkwardly into thin air above the handle!
     - Sculpted anime C-shaped clenched fingers + thumb wrap CLEANLY OVER the dark cyan-obsidian handle bar so the handle
       visibly passes straight THROUGH both closed fists!
  3. Preserves the user-approved v3 horizontal flat scissor stance (`iso 18..21.5d`, `yaw -20d`, `open 47..60.5d`)
     and natural athletic ~102d / ~125d elbow angles!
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
    M_PER_SPX, STAY_PELVIS_PX, STAY_ARM_NEAR_PX, STAY_ARM_FAR_PX,
    SIDE_PELVIS_PX, SIDE_NECK_PX, SIDE_UPPER_SCALE, LOCAL_GRIP_D, LOCAL_GRIP_C,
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


def create_wrap_grip_fist(name, col, mat_skin, mat_skin_shd, part_type, sign=1.0):
    """
    Sculpted anime clenched fist specifically built to WRAP AROUND a horizontal scissor handle bar:
      - Compact rounded dorsal palm + 4 crisp curled finger knuckles hugging the front/top of the bar
      - Thumb locked underneath/side, NO lumpy fingers poking up into empty air!
      - Local axis: +X along handle forward, +Z up, -Y toward camera.
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()

    # Main clenched fist palm/knuckle block (wraps squarely over the handle bar!)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ret["verts"]:
        v.co = Vector((v.co.x * 0.052, v.co.y * 0.032, v.co.z * 0.044))
        for f in v.link_faces:
            f.material_index = 0

    # 4 tightly curled fingers wrapping OVER the handle along X (bright skin top + subtle shaded crease!)
    for fi, dx in enumerate([-0.030, -0.010, +0.010, +0.030]):
        rf = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in rf["verts"]:
            v.co = Vector((dx * sign + v.co.x * 0.014, -0.016 + v.co.y * 0.020, +0.008 + v.co.z * 0.028))
            for f in v.link_faces:
                f.material_index = 0 if fi in (1, 2) else 1

    # Locking thumb wrapping across the lower/back side of the curled fingers
    rt = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in rt["verts"]:
        v.co = Vector((-0.024 * sign + v.co.x * 0.024, -0.020 + v.co.y * 0.018, -0.018 + v.co.z * 0.016))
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


def bind_2bone_torso(obj, arm_obj, b_lo, b_up, z_lo, z_hi):
    """Smoothstep vertex weights splitting `Torso_Side` into anchored waist (`b_lo`) + heaving chest/shoulders (`b_up`)!"""
    vg_lo = obj.vertex_groups.new(name=b_lo)
    vg_up = obj.vertex_groups.new(name=b_up)
    span = max(1e-4, z_hi - z_lo)
    for v in obj.data.vertices:
        t = max(0.0, min(1.0, (v.co.z - z_lo) / span))
        w_up = t * t * (3.0 - 2.0 * t)
        vg_lo.add([v.index], 1.0 - w_up, "REPLACE")
        vg_up.add([v.index], w_up, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mod.use_deform_preserve_volume = True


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


def make_horizontal_scissor_matrix(blade_deg, yaw_deg, iso_deg, sign):
    m_flat = Matrix.Rotation(math.radians(90.0 * sign), 3, "Z")
    m_fwd  = Matrix.Rotation(math.radians((90.0 - blade_deg) * sign), 3, "Y")
    m_yaw  = Matrix.Rotation(math.radians(yaw_deg * sign), 3, "Z")
    m_iso  = Matrix.Rotation(math.radians(+iso_deg), 3, "X")
    return m_iso @ m_yaw @ m_fwd @ m_flat


# 16-Frame Heavy Deep-Breathing Combat Crouch (v4 — 2-Bone Welded Big Shoulder Heave + Crisp Clenched Wrap-Grip!)
# Columns:
#  (hip_dx, hip_drop, lean_deg,
#   sh_heave_z_m, sh_heave_x_m,      # REAL 2-bone welded upper-chest/shoulder heave (-2.2cm drop <-> +4.8cm HIGH HEAVE!)
#   head_dx_m, head_dz_m, head_nod,  # Independent 2-3f delayed head bob relative to rising shoulders!
#   handD_x, handD_y,                # Near Right Hand holding horizontal Ring D (+y=down relative to BASE shoulder)
#   blade_deg, yaw_deg, iso_deg, open_deg,
#   hair_pitch_deg, coat_pitch_deg)
STAY2_16F = [
    # f01: Deep grounded crouch bottom — forceful inhale starts!
    (-27.0, 17.8, +29.5,  -0.014, +0.010,  +0.006, -0.010,  +7.5,  +24.0, +31.0,  -4.5, -20.0, 18.5, 49.0,   +2.5,  +1.5),
    # f02: Chest & shoulders begin heaving UP around the neck while head still stays low (classic heavy inhale overlap!)
    (-27.4, 16.4, +27.0,  +0.008, +0.002,  +0.005, -0.016,  +6.5,  +23.5, +32.0,  -5.5, -20.0, 18.0, 48.5,   -3.0,  -2.0),
    # f03: Strong inhale heave! Upper chest + shoulders visibly surging UP (+3.0cm!), hair drags DOWN!
    (-28.0, 14.2, +23.0,  +0.030, -0.008,  +0.000, -0.012,  +2.0,  +24.0, +30.5,  -3.5, -20.5, 19.0, 51.5,   -9.5,  -6.0),
    # f04: Deep forceful inhale! Shoulders & collar heave HIGH (+4.5cm!), head lifts smoothly out of collar, jaws widen!
    (-28.5, 12.2, +19.5,  +0.045, -0.014,  -0.004, +0.002,  -3.5,  +24.8, +28.5,  -1.0, -21.0, 20.0, 55.5,  -14.0,  -9.0),
    # f05: Upper inhale crest! Shoulders reach MAX welded heave (+5.0cm!!), chin tilts up slightly with full lungs!
    (-28.8, 11.2, +17.8,  +0.050, -0.016,  -0.008, +0.012,  -6.5,  +25.4, +27.2,  +1.0, -21.0, 21.0, 59.0,  -10.0,  -6.5),
    # f06: Full-lung peak hold A! Shoulders held high & taut (+4.8cm), head at peak crest, horizontal jaws wide at 60.5d!
    (-28.8, 11.0, +17.5,  +0.048, -0.015,  -0.009, +0.016,  -7.0,  +25.6, +26.8,  +1.8, -21.0, 21.5, 60.5,   -2.0,  -1.0),
    # f07: Full-lung tension pause B (taut expanded shoulders, hair & coat float lightly upward!)
    (-28.7, 11.3, +18.0,  +0.042, -0.012,  -0.008, +0.015,  -6.0,  +25.6, +27.0,  +1.5, -21.0, 21.5, 60.0,   +4.0,  +2.8),
    # f08: Heavy exhale release! Shoulders & upper chest drop FIRST (+1.8cm) while head lingers briefly high!
    (-28.0, 12.8, +20.8,  +0.018, -0.002,  -0.004, +0.014,  -3.5,  +25.2, +28.0,  +0.5, -20.5, 20.5, 58.0,   +8.5,  +5.5),
    # f09: Forceful exhale drop! Entire shoulder line plunges DOWN (-0.6cm), knees bend deep, hair whips UP!
    (-27.2, 15.2, +25.2,  -0.006, +0.008,  +0.002, +0.004,  +1.5,  +24.6, +29.8,  -2.0, -20.0, 19.5, 54.0,  +13.5,  +9.5),
    # f10: Heavy exhale crash! Shoulders slump low (-2.0cm!), weight presses into thighs & elbows, head dips into glare!
    (-26.5, 17.4, +29.0,  -0.020, +0.014,  +0.008, -0.008,  +7.0,  +24.0, +31.5,  -4.8, -19.8, 18.5, 50.0,  +16.0, +11.5),
    # f11: Exhale bottom overshoot! Lowest heavy shoulder slump (-2.5cm -> 7.5cm TOTAL SHOULDER TRAVEL!!), fierce glare (+10d)!
    (-26.1, 18.8, +31.2,  -0.025, +0.016,  +0.012, -0.014, +10.0,  +23.6, +32.5,  -6.5, -19.5, 18.0, 47.5,  +14.0, +10.0),
    # f12: Heavy bottom settle (horizontal shears absorb downward weight -> tightest 47d poise!)
    (-26.2, 18.6, +31.0,  -0.023, +0.015,  +0.011, -0.013,  +9.6,  +23.6, +32.8,  -6.8, -19.5, 17.8, 47.0,   +9.5,  +7.0),
    # f13: Micro elastic knee & shoulder catch
    (-26.5, 18.2, +30.4,  -0.019, +0.013,  +0.009, -0.012,  +8.8,  +23.8, +32.2,  -5.8, -19.8, 18.0, 47.5,   +6.5,  +4.8),
    # f14: Predator crouch hold A
    (-26.7, 18.0, +30.0,  -0.017, +0.012,  +0.008, -0.011,  +8.2,  +23.9, +31.7,  -5.2, -20.0, 18.2, 48.0,   +4.5,  +3.2),
    # f15: Predator crouch hold B
    (-26.9, 17.9, +29.8,  -0.015, +0.011,  +0.007, -0.010,  +7.8,  +24.0, +31.4,  -4.8, -20.0, 18.4, 48.5,   +3.5,  +2.4),
    # f16: Seamless wrap back to f01!
    (-27.0, 17.8, +29.6,  -0.014, +0.010,  +0.006, -0.010,  +7.6,  +24.0, +31.2,  -4.6, -20.0, 18.5, 48.8,   +2.8,  +1.9),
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


def build_and_render_view(vname):
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0
    scene = reset_scene()

    col = bpy.data.collections.new(f"OL_Stay2_{vname}")
    scene.collection.children.link(col)

    stay_parts_dir = os.path.join(WORK_DIR, "parts", vname)
    side_parts_dir = os.path.join(SIDE_DIR, "parts", vname)
    stay_mesh_dir  = os.path.join(WORK_DIR, "meshes", vname)
    side_mesh_dir  = os.path.join(SIDE_DIR, "meshes", vname)

    mat_sc_c = make_3d_steel_mat(f"Mat_ScissorD1_C_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_C_tex_d1.png"), sign)
    mat_sc_d = make_3d_steel_mat(f"Mat_ScissorD1_D_{vname}", os.path.join(WORK_DIR, "scissors", "Scissor_Blade_D_tex_d1.png"), sign)

    # Clean anime warm skin tones for BOTH gripping fists (matches OL's face/hands, NO muddy dark brown!)
    mat_skin_near  = make_solid_emit_mat("Mat_Skin_Near", (0.98, 0.80, 0.71, 1.0))
    mat_skin_shd   = make_solid_emit_mat("Mat_Skin_Shd",  (0.84, 0.62, 0.55, 1.0))
    mat_skin_far   = make_solid_emit_mat("Mat_Skin_Far",  (0.93, 0.74, 0.65, 1.0))
    mat_skin_fshd  = make_solid_emit_mat("Mat_Skin_FShd", (0.78, 0.56, 0.50, 1.0))
    mat_lining     = make_solid_emit_mat("Mat_Lining",    (0.32, 0.18, 0.52, 1.0))

    # 1. Load Side-Profile Combat Upper Body + Lush 4-Layer Hair + Articulated Coat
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

    # 2. Load REAL Hand-Painted Straight Side-Facing OL Stiletto Legs (`OL_43Head_Leg_Far.obj`)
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

    # 4. Load REAL Hand-Painted OL Arms + TRIM OPEN-PALM TIPS (`Arm_Near` & `Arm_Far`) so crisp 3D wrap-fists replace open hands!
    m_arm_n = make_tex_mat(f"Mat_Real_ArmN_{vname}", os.path.join(stay_parts_dir, "Arm_Near_tex_3d_band.png"))
    m_arm_f = make_tex_mat(f"Mat_Real_ArmF_{vname}", os.path.join(stay_parts_dir, "Arm_Far_tex_3d_band.png"))
    arm_near_obj = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Arm_Near.obj"),
                                   "Arm_Near", col, [m_arm_n], "Arm_Near")
    cur_yan = sum(v.co.y for v in arm_near_obj.data.vertices) / max(1, len(arm_near_obj.data.vertices))
    for v in arm_near_obj.data.vertices:
        v.co.y += (-0.185 - cur_yan)
    arm_near_obj.data.update()

    arm_far_obj = import_part_obj(os.path.join(stay_mesh_dir, "OL_43Head_Arm_Far.obj"),
                                  "Arm_Far", col, [m_arm_f], "Arm_Far")
    cur_yaf = sum(v.co.y for v in arm_far_obj.data.vertices) / max(1, len(arm_far_obj.data.vertices))
    for v in arm_far_obj.data.vertices:
        v.co.y += (+0.048 - cur_yaf)
    arm_far_obj.data.update()

    sh_n_rest, el_n_rest, ha_n_rest = [px_to_xz(*pt, flip) for pt in STAY_ARM_NEAR_PX]
    sh_f_rest, el_f_rest, ha_f_rest = [px_to_xz(*pt, flip) for pt in STAY_ARM_FAR_PX]

    # Cleanly remove the open-mitten hand vertices beyond the white cuff on BOTH arms
    # so our sculpted 3D wrap-around clenched fists connect flush to the white sleeve cuff with ZERO open-hand residue!
    def trim_open_hand_tip(aobj, p_el, p_ha, keep_ratio=0.80):
        v_el = Vector((p_el[0], p_el[1]))
        v_ha = Vector((p_ha[0], p_ha[1]))
        axis = v_ha - v_el
        L = max(1e-4, axis.length)
        u = axis / L
        bm = bmesh.new()
        bm.from_mesh(aobj.data)
        to_del = [v for v in bm.verts if (Vector((v.co.x, v.co.z)) - v_el).dot(u) > L * keep_ratio]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        bm.to_mesh(aobj.data)
        bm.free()
        aobj.data.update()

    trim_open_hand_tip(arm_near_obj, el_n_rest, ha_n_rest, keep_ratio=0.76)
    trim_open_hand_tip(arm_far_obj,  el_f_rest, ha_f_rest, keep_ratio=0.72)

    UARM_N_M = math.hypot(el_n_rest[0] - sh_n_rest[0], el_n_rest[1] - sh_n_rest[1])
    FARM_N_M = math.hypot(ha_n_rest[0] - el_n_rest[0], ha_n_rest[1] - el_n_rest[1])
    UARM_F_M = math.hypot(el_f_rest[0] - sh_f_rest[0], el_f_rest[1] - sh_f_rest[1])
    FARM_F_M = math.hypot(ha_f_rest[0] - el_f_rest[0], ha_f_rest[1] - el_f_rest[1])

    fist_near_obj = create_wrap_grip_fist("Fist_Near", col, mat_skin_near, mat_skin_shd,  "Fist_Near", sign)
    fist_far_obj  = create_wrap_grip_fist("Fist_Far",  col, mat_skin_far,  mat_skin_fshd, "Fist_Far",  sign)
    fist_near_obj.rotation_mode = "QUATERNION"
    fist_far_obj.rotation_mode  = "QUATERNION"

    verify_asset_contract_gate(arm_near_obj, arm_far_obj, hair_side_objs)

    # 5. Build Armature with 2-Bone Weighted Torso (`spine_lower` + `spine_upper` for HUGE welded shoulder heave!)
    arm_data = bpy.data.armatures.new(f"ARM_Stay2_{vname}")
    arm_obj = bpy.data.objects.new(f"ARM_Stay2_{vname}", arm_data)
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

    mid_chest_xz = (
        (stay_pelv_raw[0] + side_neck_rel[0]) * 0.5,
        (stay_pelv_raw[1] + side_neck_rel[1]) * 0.5,
    )
    add_bone("root",        (0.0, 0.0), (0.0, 0.25), 0.0)
    add_bone("pelvis",      stay_pelv_raw, (stay_pelv_raw[0], stay_pelv_raw[1] + 0.12), 0.0, "root")
    add_bone("side_upper",  stay_pelv_raw, side_neck_rel, 0.0, "pelvis")
    add_bone("spine_lower", stay_pelv_raw, mid_chest_xz, -0.010, "side_upper")
    add_bone("spine_upper", mid_chest_xz,  side_neck_rel, -0.010, "side_upper")
    add_bone("side_coat",   stay_pelv_raw, (stay_pelv_raw[0] - 0.35 * sign, stay_pelv_raw[1] - 0.15), +0.095, "side_upper")
    add_bone("side_head",   side_neck_rel, (side_neck_rel[0], side_neck_rel[1] + 0.35), -0.045, "side_upper")
    add_bone("side_hair",   hair_nape_rel, (hair_nape_rel[0] - 0.35 * sign, hair_nape_rel[1]), +0.145, "side_head")

    add_bone("leg_near_th", hip_near_rest, kn_near_rest, -0.048, "pelvis")
    add_bone("leg_near_sh", kn_near_rest,  an_near_rest, -0.048, "leg_near_th")
    add_bone("foot_near",   an_near_rest,  ft_near_rest, -0.048, "leg_near_sh")

    add_bone("leg_far_th",  hip_far_rest,  kn_far_rest,  +0.052, "pelvis")
    add_bone("leg_far_sh",  kn_far_rest,   an_far_rest,  +0.052, "leg_far_th")
    add_bone("foot_far",    an_far_rest,   ft_far_rest,  +0.052, "leg_far_sh")

    add_bone("arm_near_up", sh_n_rest, el_n_rest, -0.185, None)
    add_bone("arm_near_lo", el_n_rest, ha_n_rest, -0.185, "arm_near_up")
    add_bone("arm_far_up",  sh_f_rest, el_f_rest, +0.048, None)
    add_bone("arm_far_lo",  el_f_rest, ha_f_rest, +0.048, "arm_far_up")

    bpy.ops.object.mode_set(mode="OBJECT")

    def bind_single(obj, bname):
        vg = obj.vertex_groups.new(name=bname)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    torso_z_min = min(v.co.z for v in side_objs["Torso_Side"].data.vertices)
    torso_z_max = max(v.co.z for v in side_objs["Torso_Side"].data.vertices)
    # Smoothly transition from waist corset (0% heave) to upper chest & jacket shoulders (100% heave)!
    z_split_lo = torso_z_min + (torso_z_max - torso_z_min) * 0.30
    z_split_hi = torso_z_min + (torso_z_max - torso_z_min) * 0.68

    for pname, obj in side_objs.items():
        if pname == "Head_Side":
            bind_single(obj, "side_head")
        elif pname.startswith("HairBack_"):
            bind_single(obj, "side_hair")
        elif pname.startswith("Coat_"):
            bind_single(obj, "side_coat")
        elif pname == "Torso_Side":
            bind_2bone_torso(obj, arm_obj, "spine_lower", "spine_upper", z_split_lo, z_split_hi)
        else:
            bind_single(obj, "spine_lower")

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

    cam_data = bpy.data.cameras.new("Cam_Stay2")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE
    cam_obj = bpy.data.objects.new("Cam_Stay2", cam_data)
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

    out_dir = os.path.join(WORK_DIR, "renders_4x_stay2_d1", f"stay2_{vname}")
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
    RF_DX_SPX = -68.0
    FF_DX_SPX = +14.0
    SIDE_SH_LOCAL_X = +0.165
    SIDE_SH_LOCAL_Z = +0.255
    local_grip_d_3d = Vector((LOCAL_GRIP_D[0] * sign, 0.0, LOCAL_GRIP_D[1]))
    local_grip_c_3d = Vector((LOCAL_GRIP_C[0] * sign, 0.0, LOCAL_GRIP_C[1]))
    local_tip_3d    = Vector((0.0, 0.0, +0.852))

    def pose_frame(f_idx):
        (hip_dx_spx, hip_drop_spx, lean_deg,
         sh_heave_z_m, sh_heave_x_m,
         head_dx_m, head_dz_m, head_nod_deg,
         handD_x_spx, handD_y_spx,
         blade_deg, yaw_deg, iso_deg, open_deg,
         hair_pitch_deg, coat_pitch_deg) = STAY2_16F[f_idx]

        hip_x = hip_dx_spx * M_PER_SPX * sign
        hip_z = 0.630 - hip_drop_spx * M_PER_SPX
        root_dx = hip_x - stay_pelv_raw[0]
        root_dz = hip_z - hip_z_stay
        set_world_loc("root", dx=root_dx, dz=root_dz)
        pb["root"].rotation_quaternion = (1, 0, 0, 0)
        pb["pelvis"].location = Vector((0.0, 0.0, 0.0))
        pb["pelvis"].rotation_quaternion = (1, 0, 0, 0)

        delta_side = lean_deg - 40.6
        set_world_y_rot("side_upper", delta_side)
        # WELDED 2-BONE UPPER-CHEST & SHOULDER HEAVE!
        # Move `spine_upper` in world XZ (un-rotating parent `side_upper` delta_side so world displacement is exact!)
        d_rad = math.radians(delta_side)
        cd, sd = math.cos(d_rad), math.sin(d_rad)
        # Inverse rotate world (sh_heave_x_m * sign, sh_heave_z_m) into `side_upper`'s rotated frame
        # World = R_y(delta_side * sign) * Local => Local = R_y(-delta_side * sign) * World
        hx_w = sh_heave_x_m * sign
        hz_w = sh_heave_z_m
        hx_loc = hx_w * cd - hz_w * sd * sign
        hz_loc = hx_w * sd * sign + hz_w * cd
        set_world_loc("spine_upper", dx=hx_loc, dz=hz_loc)
        # Subtle ribcage chest swell synchronized with shoulder heave!
        swell = 1.0 + sh_heave_z_m * 0.90
        pb["spine_upper"].scale = Vector((swell, 1.0 + sh_heave_z_m * 0.60, 1.0))

        set_world_y_rot("side_coat", coat_pitch_deg)

        # Head rides partially with upper-chest breathing (+55% of shoulder heave) PLUS independent 2-3f delayed bob/nod!
        head_total_dx = (sh_heave_x_m * 0.55 + head_dx_m) * sign
        head_total_dz = (sh_heave_z_m * 0.55 + head_dz_m)
        hdx_loc = head_total_dx * cd - head_total_dz * sd * sign
        hdz_loc = head_total_dx * sd * sign + head_total_dz * cd
        set_world_y_rot("side_head", -delta_side + head_nod_deg)
        set_world_loc("side_head", dx=hdx_loc, dz=hdz_loc)
        set_world_y_rot("side_hair", hair_pitch_deg)

        # Wide spring-loaded half-squat — BOTH purple stilettos locked 100% FLAT on Z=0.000m!
        hip_near_w = (hip_x - 0.048 * sign, hip_z)
        hip_far_w  = (hip_x + 0.048 * sign, hip_z)
        rear_an_w  = (RF_DX_SPX * M_PER_SPX * sign, ANKLE_Z_FLAT)
        front_an_w = (FF_DX_SPX * M_PER_SPX * sign, ANKLE_Z_FLAT)

        kn_n_w, an_n_w = solve_ik_2bone_xz(hip_near_w, rear_an_w,  THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)
        kn_f_w, an_f_w = solve_ik_2bone_xz(hip_far_w,  front_an_w, THIGH_LEN_M, SHIN_LEN_M, sign, bend_dir=+1.0)

        def apply_real_leg_ik(b_th, b_sh, b_ft, r_th, r_sh, p_h, p_k, p_a):
            th_fwd = math.degrees(math.atan2((p_k[0] - p_h[0]) * sign, -(p_k[1] - p_h[1])))
            sh_fwd = math.degrees(math.atan2((p_a[0] - p_k[0]) * sign, -(p_a[1] - p_k[1])))
            set_world_y_rot(b_th, r_th - th_fwd)
            set_world_y_rot(b_sh, (r_sh - r_th) + (th_fwd - sh_fwd))
            set_world_y_rot(b_ft, (sh_fwd - r_sh))

        apply_real_leg_ik("leg_near_th", "leg_near_sh", "foot_near", rest_th_n, rest_sh_n, hip_near_w, kn_n_w, an_n_w)
        apply_real_leg_ik("leg_far_th",  "leg_far_sh",  "foot_far",  rest_th_f, rest_sh_f, hip_far_w,  kn_f_w, an_f_w)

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

        # Base shoulder socket on `Side_Torso` PLUS exact 100% welded `spine_upper` heave -> ZERO jacket detachment!!
        sx_rot = SIDE_SH_LOCAL_X * cd + SIDE_SH_LOCAL_Z * sd
        sz_rot = -SIDE_SH_LOCAL_X * sd + SIDE_SH_LOCAL_Z * cd
        base_sh_n = (hip_x + (sx_rot - 0.025) * sign, hip_z_locked + sz_rot)
        sh_near_w = (base_sh_n[0] + sh_heave_x_m * sign, base_sh_n[1] + sh_heave_z_m)
        sh_far_w  = (hip_x + (sx_rot + 0.020 + sh_heave_x_m) * sign, hip_z_locked + sz_rot - 0.012 + sh_heave_z_m)

        # TRUE HORIZONTAL FLAT D1 GIANT SCISSORS (`橫著拿`) — anchored to base shoulder + gentle weapon inertia
        # so when shoulders heave UP +5cm, the arms visibly pull taut against the heavy horizontal shears!
        grip_d_y = -0.145
        grip_d_3d = Vector((
            base_sh_n[0] + handD_x_spx * M_PER_SPX * sign,
            grip_d_y,
            base_sh_n[1] - handD_y_spx * M_PER_SPX,
        ))
        R_root  = make_horizontal_scissor_matrix(blade_deg, yaw_deg, iso_deg, sign)
        R_d_loc = Matrix.Rotation(math.radians(+open_deg * 0.5 * sign), 3, "Y")
        R_c_loc = Matrix.Rotation(math.radians(-open_deg * 0.5 * sign), 3, "Y")
        sc_d.rotation_euler = (0.0, math.radians(+open_deg * 0.5 * sign), 0.0)
        sc_c.rotation_euler = (0.0, math.radians(-open_deg * 0.5 * sign), 0.0)

        local_d_in_root = Vector((0.0, -0.008, 0.0)) + (R_d_loc @ local_grip_d_3d)
        local_c_in_root = Vector((0.0, +0.008, 0.0)) + (R_c_loc @ local_grip_c_3d)
        sc_root.rotation_quaternion = R_root.to_quaternion()
        sc_root.location = grip_d_3d - (R_root @ local_d_in_root)

        # Compute exact gripping center RIGHT ON THE HANDLE BAR (slightly inward from outer ring edge so bar passes THROUGH fist!)
        local_bar_d = Vector(((LOCAL_GRIP_D[0] + 0.012) * sign, -0.008, LOCAL_GRIP_D[1] + 0.010))
        local_bar_c = Vector(((LOCAL_GRIP_C[0] - 0.018) * sign, +0.008, LOCAL_GRIP_C[1] + 0.016))
        bar_d_3d = sc_root.location + (R_root @ (R_d_loc @ local_bar_d))
        bar_c_3d = sc_root.location + (R_root @ (R_c_loc @ local_bar_c))
        tip_d_3d = sc_root.location + (R_root @ (Vector((0.0, -0.008, 0.0)) + (R_d_loc @ local_tip_3d)))
        tip_c_3d = sc_root.location + (R_root @ (Vector((0.0, +0.008, 0.0)) + (R_c_loc @ local_tip_3d)))

        grip_d_w = (bar_d_3d.x, bar_d_3d.z)
        grip_c_w = (bar_c_3d.x, bar_c_3d.z)

        def apply_real_arm_ik(b_up, b_lo, sh_rest, r_up, r_lo, p_sh, p_el, p_ha, y_shift=0.0):
            set_world_loc(b_up, dx=(p_sh[0] - sh_rest[0]), dy=y_shift, dz=(p_sh[1] - sh_rest[1]))
            up_fwd = math.degrees(math.atan2((p_el[0] - p_sh[0]) * sign, -(p_el[1] - p_sh[1])))
            lo_fwd = math.degrees(math.atan2((p_ha[0] - p_el[0]) * sign, -(p_ha[1] - p_el[1])))
            set_world_y_rot(b_up, r_up - up_fwd)
            set_world_y_rot(b_lo, (r_lo - r_up) - (lo_fwd - up_fwd))

        # Near Right Arm + Sculpted Clenched Wrap-Fist directly around Near Handle Bar D!
        # Slightly shorten effective reach target by 0.015m so trimmed white cuff meets fist wrist cleanly!
        el_near_w, ha_near_w = solve_ik_2bone_xz(sh_near_w, grip_d_w, UARM_N_M, FARM_N_M * 0.88, sign, bend_dir=-1.0)
        apply_real_arm_ik("arm_near_up", "arm_near_lo", sh_n_rest, rest_au_n, rest_al_n,
                          sh_near_w, el_near_w, ha_near_w, y_shift=0.0)
        ang_n_fore = math.atan2(grip_d_w[1] - el_near_w[1], (grip_d_w[0] - el_near_w[0]) * sign)
        fist_near_obj.location = Vector((grip_d_w[0], -0.195, grip_d_w[1]))
        fist_near_obj.rotation_quaternion = Euler((0.0, -ang_n_fore * sign, 0.0), "XYZ").to_quaternion()

        # Far Left Arm + Sculpted Clenched Wrap-Fist directly around Far Handle Bar C!
        # Arm stays strictly at Y=+0.048m behind torso; Fist sits at Y=+0.040m wrapping cleanly OVER the dark Ring C bar!
        el_far_w, ha_far_w = solve_ik_2bone_xz(sh_far_w, grip_c_w, UARM_F_M, FARM_F_M * 0.86, sign, bend_dir=-1.0)
        apply_real_arm_ik("arm_far_up", "arm_far_lo", sh_f_rest, rest_au_f, rest_al_f,
                          sh_far_w, el_far_w, ha_far_w, y_shift=0.0)
        ang_f_fore = math.atan2(grip_c_w[1] - el_far_w[1], (grip_c_w[0] - el_far_w[0]) * sign)
        fist_far_obj.location = Vector((grip_c_w[0], +0.038, grip_c_w[1]))
        fist_far_obj.rotation_quaternion = Euler((0.0, -ang_f_fore * sign, 0.0), "XYZ").to_quaternion()

        bpy.context.view_layer.update()
        r_err = math.hypot(ha_near_w[0] - grip_d_w[0], ha_near_w[1] - grip_d_w[1])
        l_err = math.hypot(ha_far_w[0] - grip_c_w[0], ha_far_w[1] - grip_c_w[1])
        max_tip_x = max(abs(tip_d_3d.x), abs(tip_c_3d.x))
        min_tip_z = min(tip_d_3d.z, tip_c_3d.z)
        assert r_err <= 0.025, f"[STAY2_3D_GATE] f{f_idx+1:02d} Right grip error: {r_err:.4f}m"
        assert l_err <= 0.055, f"[STAY2_3D_GATE] f{f_idx+1:02d} Left grip error: {l_err:.4f}m"
        assert max_tip_x <= 1.635, f"[STAY2_3D_GATE] f{f_idx+1:02d} Tip clipped X! max_x={max_tip_x:.3f}m"
        assert min_tip_z >= +0.040, f"[STAY2_3D_GATE] f{f_idx+1:02d} Tip too low! min_z={min_tip_z:.3f}m"
        return min_z, r_err, l_err, max_tip_x, min_tip_z

    for fi in range(len(STAY2_16F)):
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

    print(f"DONE {vname}: 16f STAY2 v4 (2-BONE SHOULDER HEAVE + WRAP GRIP) rendered to {out_dir}")


if __name__ == "__main__":
    argv = sys.argv
    views = ["right", "left"]
    if "--views" in argv:
        idx = argv.index("--views")
        views = argv[idx + 1:]
    for v in views:
        build_and_render_view(v)
