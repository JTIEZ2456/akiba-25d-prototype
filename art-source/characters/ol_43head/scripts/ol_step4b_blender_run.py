"""
OL 4.3-Head Mode B — Step 4B (Blender 5.3):
Opens approved CH_OL_43Head_v1.blend (leaving STAY actions 100% untouched!) and authors TWO 10-frame
high-speed low-crouch sprint actions matching the approved Bunny-Girl / 2B 10-frame waveform:
  1. Run_Armed_<vname> (10f / 60ms = 16.7fps):
     - Steady low predator crouch (40..44 deg forward lean), Head strictly upright (0.00 deg world pitch,
       inherit_scale='NONE', razor-flat horizontal rail <=3px bob)
     - Exact 2B Double-Peak Knee Wave on BOTH legs with exact rest-pose A-stance angle compensation
       so Half-Stride 1 (f01..f05) and Half-Stride 2 (f06..f10) are 100% symmetric!
     - Back/Near Hand (Arm_Near + 2-layer 3D Hand_Fist_Near) swept back gripping S1 (1.52m) Giant Scissors
       handle with 0.000m world-matrix lock; closed blades trail diagonally BACK-UP (~148..154 deg)!
     - Front/Far Hand (Arm_Far) 100% empty-handed pumping fast & wide out in front!
     - Cool-white/violet trench coat (Coat_L/R/InnerBack) & long HairBack stream dynamically backward in S-wave!
  2. Run_Unarmed_<vname> (10f / 60ms = 16.7fps):
     - Identical 10-frame 2B low-crouch legs, flat upright Head, & streaming coat/hair, with Hand_Open_Near
       visible and BOTH arms pumping in crisp opposite sprint counter-swing!
Renders 4x supersampled (960x960 -> native 240x240 at EXACT 1:1 pixel density match to 160x160 STAY!)
Color + Part-ID passes (in-place material slot swapping!) for Right & Left views.
"""
import os
import json
import math
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion

WORK_DIR = r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head"
IN_BLEND  = os.path.join(WORK_DIR, "CH_OL_43Head_v1.blend")
OUT_BLEND = os.path.join(WORK_DIR, "CH_OL_43Head_v2_run.blend")

# Exact 1:1 Pixel Density Multi-Canvas Scaling (SKILL.md Step 2B/2C):
# STAY = 160x160 where 1.60m OL = 116px -> ORTHO_SCALE_160 = 1.60 * (160/116)
# RUN  = 240x240 where 1.60m OL = 116px -> ORTHO_SCALE_240 = 1.60 * (240/116) (EXACT 1:1 pixel pitch!)
NATIVE_RUN = 240
SUPERSAMPLE = 4
RENDER_RES = NATIVE_RUN * SUPERSAMPLE  # 960x960
ORTHO_SCALE_240 = 1.60 * (NATIVE_RUN / 116.0)
# Place Z=0 ground line cleanly 32px above bottom edge (row 208 of 240)
CAM_Z_CENTER_240 = (ORTHO_SCALE_240 * 0.5) - (32.0 / 116.0) * 1.60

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

# ==============================================================================
# EXACT 10-FRAME 2B / BUNNY-GIRL LOW-CROUCH SPRINT KINEMATICS TABLE (60ms/f)
# Tuple:
#   (air_z, lean_deg,
#    th_n_fwd, kn_n_flex, fm_n, th_f_fwd, kn_f_flex, fm_f,
#    ua_n_back_armed, el_n_fwd_armed,
#    ua_f_fwd, el_f_fwd,
#    ua_n_fwd_unarmed, el_n_fwd_unarmed,
#    sc_ry_from_up, coat_back_deg, coat_tip_deg, hair_back_deg, hair_tip_deg)
#
# Angle conventions (world screen-plane XZ for Right-facing, auto-mirrored by sign for Left!):
#   th_*_fwd:  + = thigh swung FORWARD (+X), - = BACKWARD (-X) from straight down (-Z)
#   kn_*_flex: + = knee bent BACKWARD (heel curls toward butt)
#   ua_f_fwd:  + = Far arm swung FORWARD (+X), - = BACKWARD (-X) from straight down
#   el_*_fwd:  + = elbow bent FORWARD (+X)
#   sc_ry_from_up: -60 deg = blades rotated 60 deg CCW from +Z -> pointing BACK-UP at 150 deg (30 deg above horiz)!
# ==============================================================================
OL_RUN_10F = [
    # ---- HALF-STRIDE 1 (f01..f05): Leg_Near swings fwd & strikes; Leg_Far pushes straight & kicks high back ----
    (0.008, 40.0,  +48.0, 92.0, "lift",    -48.0,  4.0, "tiptoe",  +44.0, +16.0,  +68.0, +58.0,  -62.0, +46.0,  -60.0, 48.0, 22.0, 18.0, 12.0),  # f01 Drive: Far Push | Near 92d Fold
    (0.022, 39.0,  +46.0, 30.0, "lift",    -56.0, 36.0, "lift",    +38.0, +12.0,  +76.0, +46.0,  -70.0, +38.0,  -62.5, 44.0, 18.0, 15.0, 10.0),  # f02 Flight: Near Whip | Far Horiz Kick
    (0.000, 40.0,  +36.0, 16.0, "flat",    -54.0, 58.0, "lift",    +42.0, +16.0,  +32.0, +64.0,  -28.0, +60.0,  -59.5, 46.0, 20.0, 17.0, 11.0),  # f03 Contact: Near Wide Flat | Far Hi Curl
    (0.000, 43.0,  +28.0, 60.0, "flat",    -46.0, 78.0, "lift",    +50.0, +20.0,  -24.0, +66.0,  +26.0, +64.0,  -56.0, 54.0, 26.0, 22.0, 15.0),  # f04 Down: Near 60d Absorb | Far Heel Peak
    (0.000, 43.0,  -22.0, 18.0, "flat",    +16.0, 88.0, "lift",    +54.0, +20.0,  -54.0, +52.0,  +58.0, +56.0,  -55.0, 52.0, 24.0, 20.0, 13.0),  # f05 Passing: Tight Coil!

    # ---- HALF-STRIDE 2 (f06..f10): Exact symmetric mirror (Leg_Far swings fwd & strikes; Leg_Near pushes!) ----
    (0.008, 40.0,  -48.0,  4.0, "tiptoe",  +48.0, 92.0, "lift",    +52.0, +20.0,  -64.0, +44.0,  +68.0, +56.0,  -55.5, 48.0, 22.0, 18.0, 12.0),  # f06 Drive: Near Push | Far 92d Fold
    (0.022, 39.0,  -56.0, 36.0, "lift",    +46.0, 30.0, "lift",    +48.0, +18.0,  -72.0, +38.0,  +76.0, +46.0,  -57.5, 44.0, 18.0, 15.0, 10.0),  # f07 Flight: Far Whip | Near Horiz Kick
    (0.000, 40.0,  -54.0, 58.0, "lift",    +36.0, 16.0, "flat",    +44.0, +16.0,  -26.0, +60.0,  +32.0, +64.0,  -59.0, 46.0, 20.0, 17.0, 11.0),  # f08 Contact: Far Wide Flat | Near Hi Curl
    (0.000, 43.0,  -46.0, 78.0, "lift",    +28.0, 60.0, "flat",    +42.0, +14.0,  +28.0, +64.0,  -24.0, +66.0,  -60.5, 54.0, 26.0, 22.0, 15.0),  # f09 Down: Far 60d Absorb | Near Heel Peak
    (0.000, 43.0,  +16.0, 88.0, "lift",    -22.0, 18.0, "flat",    +40.0, +14.0,  +60.0, +56.0,  -54.0, +52.0,  -61.0, 52.0, 24.0, 20.0, 13.0),  # f10 Passing: Tight Coil!
]


def measure_rest_fwd_deg(bone, sign):
    """Return a downward bone's rest angle in screen XZ (+ = forward toward +X*sign, - = backward)."""
    v = bone.tail_local - bone.head_local
    return math.degrees(math.atan2(v.x * sign, -v.z))


def reset_pose(pb):
    for b in pb:
        b.location = (0.0, 0.0, 0.0)
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        b.scale = (1.0, 1.0, 1.0)


def key_all(pb, frame):
    for b in pb:
        b.keyframe_insert("location", frame=frame)
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("scale", frame=frame)


def set_bone_world_rot(pb, bname, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    p = pb[bname]
    R_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    B = p.bone.matrix_local.to_3x3()
    R_local = B.inverted() @ R_world @ B
    p.rotation_quaternion = R_local.to_quaternion()


def set_bone_world_loc(pb, bname, dx=0.0, dy=0.0, dz=0.0):
    p = pb[bname]
    B = p.bone.matrix_local.to_3x3()
    p.location = B.inverted() @ Vector((dx, dy, dz))


def set_child_bone_exact_world_deform(pb, bname, world_pos, world_rot_mat3):
    """
    Sets pose bone `bname` (even when parented to a leaned/translated parent like `chest`!)
    so its exact skinning deformation matrix (pb.matrix @ m_rest^-1) equals
    M_desired = Translation(world_pos) @ world_rot_mat3!
    NOTE: Caller MUST call bpy.context.view_layer.update() after posing parent bones first!
    """
    p = pb[bname]
    m_rest = p.bone.matrix_local
    m_desired = Matrix.Translation(world_pos) @ world_rot_mat3.to_4x4()
    if p.parent is not None:
        m_p_world = p.parent.matrix
        m_p_rest = p.parent.bone.matrix_local
        m_no_basis = m_p_world @ m_p_rest.inverted() @ m_rest
    else:
        m_no_basis = m_rest
    m_basis = m_no_basis.inverted() @ (m_desired @ m_rest)
    loc, rot, _ = m_basis.decompose()
    p.location = loc
    p.rotation_quaternion = rot
    p.scale = (1.0, 1.0, 1.0)


def fix_torso_upper_weights(col):
    """Ensure hidden Torso vertices above neck (Z > 1.18m) don't poke past head during 42 deg crouch."""
    for obj in col.objects:
        if obj.type == "MESH" and obj.get("part_type") == "Torso":
            vg_head = obj.vertex_groups.get("head") or obj.vertex_groups.new(name="head")
            moved = 0
            for v in obj.data.vertices:
                if v.co.z > 1.185:
                    for vg in obj.vertex_groups:
                        if vg.name != "head":
                            try:
                                vg.remove([v.index])
                            except RuntimeError:
                                pass
                    vg_head.add([v.index], 1.0, "REPLACE")
                    moved += 1
            print(f"[TorsoWeightFix] {obj.name}: re-weighted {moved} upper-neck verts -> head")


def foot_ry_for_mode(th_fwd, kn_flex, rest_ft_fwd, fm, sign):
    """
    Keep high-heel shoe angle biomechanically crisp in screen XZ:
      - shin world fwd angle = th_fwd - kn_flex
      - 'flat': foot horizontal parallel to floor
      - 'tiptoe': heel lifted high, toe digging into floor for triple-extension push-off
      - 'lift': relaxed trailing toe
    """
    shin_fwd = th_fwd - kn_flex
    if fm == "flat":
        target_ft_rel = -shin_fwd
    elif fm == "tiptoe":
        target_ft_rel = max(-45.0, -shin_fwd - 32.0)
    else:  # lift
        target_ft_rel = -0.35 * shin_fwd - 18.0
    # Convert delta forward angle -> world ry_deg (+ry rotates downward bone BACKWARD)
    return -(target_ft_rel - rest_ft_fwd) * sign


def author_run_actions(arm_obj, fist_obj, blade_c_obj, vname):
    sign = -1.0 if vname == "left" else 1.0
    pb = arm_obj.pose.bones

    # Measure exact rest-pose angles of OL's A-stance limbs so L/R half-strides are 100.0% symmetric!
    rest_th_n = measure_rest_fwd_deg(pb["leg_near_th"].bone, sign)
    rest_sh_n = measure_rest_fwd_deg(pb["leg_near_sh"].bone, sign)
    rest_ft_n = measure_rest_fwd_deg(pb["foot_near"].bone, sign)
    rest_th_f = measure_rest_fwd_deg(pb["leg_far_th"].bone, sign)
    rest_sh_f = measure_rest_fwd_deg(pb["leg_far_sh"].bone, sign)
    rest_ft_f = measure_rest_fwd_deg(pb["foot_far"].bone, sign)
    rest_ua_n = measure_rest_fwd_deg(pb["arm_near_up"].bone, sign)
    rest_el_n = measure_rest_fwd_deg(pb["arm_near_lo"].bone, sign)
    rest_ua_f = measure_rest_fwd_deg(pb["arm_far_up"].bone, sign)
    rest_el_f = measure_rest_fwd_deg(pb["arm_far_lo"].bone, sign)
    rest_cl_m = measure_rest_fwd_deg(pb["coat_L_mid"].bone, sign)
    rest_cr_m = measure_rest_fwd_deg(pb["coat_R_mid"].bone, sign)

    # Measure exact rest-pose floor Z & exact gripping fist center in rest coordinates!
    reset_pose(pb)
    bpy.context.view_layer.update()
    REST_FLOOR_Z = min(pb["foot_near"].tail.z, pb["foot_far"].tail.z)

    # Exact center of 2-layer 3D Clenched Gripping Fist slot (midway between fingers -Y and palm +Y)
    f_xs = [v.co.x for v in fist_obj.data.vertices]
    f_ys = [v.co.y for v in fist_obj.data.vertices]
    f_zs = [v.co.z for v in fist_obj.data.vertices]
    FIST_REST_CTR = Vector((
        0.5 * (min(f_xs) + max(f_xs)),
        0.5 * (min(f_ys) + max(f_ys)),
        0.5 * (min(f_zs) + max(f_zs)),
    ))
    # Exact handle grip offset along scissor local -Z (below hex pivot at 0,0,0)
    sc_zs = [v.co.z for v in blade_c_obj.data.vertices]
    GRIP_TO_PIVOT_M = abs(min(sc_zs)) * 0.64   # Grips squarely across the main asymmetrical handle bar!
    print(f"[{vname}] rest_th=({rest_th_n:+.1f},{rest_th_f:+.1f}) rest_ua=({rest_ua_n:+.1f},{rest_ua_f:+.1f}) "
          f"floor_z={REST_FLOOR_Z:.3f} fist_ctr=({FIST_REST_CTR.x:.3f},{FIST_REST_CTR.y:.3f},{FIST_REST_CTR.z:.3f}) "
          f"grip_to_piv={GRIP_TO_PIVOT_M:.3f}m")

    def build_run_action(act_name, armed):
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        if arm_obj.animation_data is None:
            arm_obj.animation_data_create()
        arm_obj.animation_data.action = act

        for f_i in range(1, 11):  # 10 frames (f01..f10)
            row = OL_RUN_10F[f_i - 1]
            (air_z, lean,
             th_n, kn_n, fm_n, th_f, kn_f, fm_f,
             ua_n_back_a, el_n_fwd_a,
             ua_f_fwd, el_f_fwd,
             ua_n_fwd_u, el_n_fwd_u,
             sc_ry_from_up, coat_back, coat_tip, hair_back, hair_tip) = row

            reset_pose(pb)

            # 1) Steady low predator crouch (40..43 deg distributed across pelvis/spine/chest)
            # Positive ry_deg tilts upward spine FORWARD (+X) in Right-facing view!
            p_lean = lean * 0.40
            s_lean = lean * 0.30
            c_lean = lean * 0.30
            set_bone_world_rot(pb, "pelvis", ry_deg=p_lean * sign)
            set_bone_world_rot(pb, "spine",  ry_deg=s_lean * sign)
            set_bone_world_rot(pb, "chest",  ry_deg=c_lean * sign)

            # 2) Head strictly counter-leveled 100% upright (0.00 deg world pitch -> exact Banana face lock!)
            # Shift slightly forward (+0.035m) to lean into the sprint aggressively like 2B / bunny girl!
            set_bone_world_rot(pb, "head", ry_deg=-lean * sign)
            set_bone_world_loc(pb, "head", dx=0.032 * sign, dy=0.0, dz=-0.015)

            # 3) Exact 2B 10-Frame Double-Peak Knee Wave with Rest-Angle Compensation!
            # Remember: leg_near_th is parented to pelvis (which rotated +p_lean CW -> backward for downward bone!).
            # World thigh fwd angle = rest_th - p_lean - ry_th_world -> want th_n
            # => ry_th = (rest_th - p_lean - th_target) * sign
            ry_th_n = (rest_th_n - p_lean - th_n) * sign
            # Shin relative knee bend: rest knee angle is (rest_sh - rest_th); want -kn_n (backward curl -> +ry!)
            ry_sh_n = ((rest_sh_n - rest_th_n) + kn_n) * sign
            ry_ft_n = foot_ry_for_mode(th_n, kn_n, (rest_ft_n - rest_sh_n), fm_n, sign)

            ry_th_f = (rest_th_f - p_lean - th_f) * sign
            ry_sh_f = ((rest_sh_f - rest_th_f) + kn_f) * sign
            ry_ft_f = foot_ry_for_mode(th_f, kn_f, (rest_ft_f - rest_sh_f), fm_f, sign)

            set_bone_world_rot(pb, "leg_near_th", ry_deg=ry_th_n)
            set_bone_world_loc(pb, "leg_near_th", dx=+0.068 * sign, dy=0.0, dz=0.0)
            set_bone_world_rot(pb, "leg_near_sh", ry_deg=ry_sh_n)
            set_bone_world_rot(pb, "foot_near",   ry_deg=ry_ft_n)

            set_bone_world_rot(pb, "leg_far_th",  ry_deg=ry_th_f)
            set_bone_world_loc(pb, "leg_far_th",  dx=-0.068 * sign, dy=0.0, dz=0.0)
            set_bone_world_rot(pb, "leg_far_sh",  ry_deg=ry_sh_f)
            set_bone_world_rot(pb, "foot_far",    ry_deg=ry_ft_f)

            # 4) Exact 3D Auto-Grounding + 2B Flat-Top Vertical Corridor!
            # Shift OL forward +0.26m (+19px) in frame so long trailing 1.52m Giant Scissors have full margin behind her!
            x_shift = 0.26 * sign
            set_bone_world_loc(pb, "pelvis", dx=x_shift, dy=0.0, dz=0.0)
            bpy.context.view_layer.update()

            cand_zs = []
            if fm_n != "lift":
                cand_zs.append(min(pb["foot_near"].tail.z, pb["foot_near"].head.z - 0.03))
            if fm_f != "lift":
                cand_zs.append(min(pb["foot_far"].tail.z, pb["foot_far"].head.z - 0.03))
            if not cand_zs:
                cand_zs = [pb["foot_near"].tail.z, pb["foot_far"].tail.z]
            dz_g = (REST_FLOOR_Z + air_z) - min(cand_zs)
            # Keep Head/Pelvis cleanly inside 2B's razor-flat vertical corridor (~3px total Head bob!)
            dz_g = max(-0.145, min(-0.095, dz_g))
            set_bone_world_loc(pb, "pelvis", dx=x_shift, dy=0.0, dz=dz_g)

            # 5) Arms:
            #    - Armed: Near/Back Hand swept back gripping Giant Scissors; Far/Front Hand empty pumping fast!
            #    - Unarmed: BOTH hands pumping fast in crisp opposite counter-swing!
            # Note: upper arms are parented to chest (total torso lean = +lean CW -> backward for downward bone!).
            # World arm fwd angle = rest_ua - lean - ry_ua -> want ua_target => ry_ua = (rest_ua - lean - ua_target) * sign
            if armed:
                ua_n_target = -ua_n_back_a   # Swept BACKWARD behind hip/back!
                el_n_target = el_n_fwd_a     # Subtle natural grip bend forward
            else:
                ua_n_target = ua_n_fwd_u
                el_n_target = el_n_fwd_u

            ry_ua_n = (rest_ua_n - lean - ua_n_target) * sign
            ry_el_n = ((rest_el_n - rest_ua_n) - el_n_target) * sign
            set_bone_world_rot(pb, "arm_near_up", ry_deg=ry_ua_n)
            set_bone_world_rot(pb, "arm_near_lo", ry_deg=ry_el_n)

            ry_ua_f = (rest_ua_f - lean - ua_f_fwd) * sign
            ry_el_f = ((rest_el_f - rest_ua_f) - el_f_fwd) * sign
            set_bone_world_rot(pb, "arm_far_up", ry_deg=ry_ua_f)
            set_bone_world_rot(pb, "arm_far_lo", ry_deg=ry_el_f)

            # 6) Wind-Whipped Flowing Coat Tails (Coat_L/R/InnerBack) & Long HairBack streaming BACK in S-wave!
            # Pull Coat_R cleanly backward behind her waist so its flared upper hip never pokes forward!
            ph = 2.0 * math.pi * (f_i - 1) / 10.0
            ripple = 5.0 * math.sin(ph)
            set_bone_world_rot(pb, "coat_L_mid", ry_deg=(rest_cl_m - p_lean + coat_back + ripple) * sign)
            set_bone_world_rot(pb, "coat_L_tip", ry_deg=(coat_tip + 4.0 * math.sin(ph - 0.9)) * sign)
            set_bone_world_loc(pb, "coat_R_mid", dx=-0.16 * sign, dy=0.0, dz=-0.02)
            set_bone_world_rot(pb, "coat_R_mid", ry_deg=(rest_cr_m - p_lean + coat_back + 12.0 - ripple) * sign)
            set_bone_world_rot(pb, "coat_R_tip", ry_deg=(coat_tip + 6.0 - 4.0 * math.sin(ph - 0.9)) * sign)
            set_bone_world_rot(pb, "coat_inner", ry_deg=(coat_back - p_lean + 6.0) * sign)

            # HairBack is shoulder-length -> sleek wind-blown curve behind collar (no detached wing!)
            set_bone_world_rot(pb, "hair_mid", ry_deg=hair_back * sign)
            set_bone_world_rot(pb, "hair_tip", ry_deg=hair_tip * sign)

            # 7) Articulated S1 Giant Scissors: locked algebraically to 2-layer 3D Clenched Gripping Fist!
            bpy.context.view_layer.update()
            if armed:
                # Compute exact live world position of Hand_Fist_Near's 3D grip slot!
                m_arm_def = pb["arm_near_lo"].matrix @ pb["arm_near_lo"].bone.matrix_local.inverted()
                fist_world = m_arm_def @ FIST_REST_CTR
                # Orientation: closed blades trailing diagonally BACK-UP (~150 deg, sc_ry_from_up ~ -60 deg)
                # + rx=+18 deg tilts long blades cleanly BEHIND shoulder/coat (+Y) while handle sits INSIDE fist (-Y)!
                R_sc = Euler((
                    math.radians(18.0),
                    math.radians(sc_ry_from_up * sign),
                    math.radians(-10.0 * sign),
                ), "XYZ").to_matrix()
                u_blade = R_sc @ Vector((0.0, 0.0, 1.0))  # Unit vector from handle -> pivot -> tip
                # Place hex pivot at fist_world + u_blade * GRIP_TO_PIVOT_M so handle bar sits DEAD-CENTER in fist!
                pivot_world = fist_world + u_blade * GRIP_TO_PIVOT_M
                set_child_bone_exact_world_deform(pb, "scissor_pivot", pivot_world, R_sc)
                # Blades strictly closed (jaw = 0 deg) during sprint
                pb["scissor_blade_C"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb["scissor_blade_D"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            else:
                set_bone_world_loc(pb, "scissor_pivot", 0.0, 2.0, -5.0)

            key_all(pb, f_i)

        return act

    act_armed   = build_run_action(f"Run_Armed_{vname}",   armed=True)
    act_unarmed = build_run_action(f"Run_Unarmed_{vname}", armed=False)
    return act_armed, act_unarmed


def setup_run_camera(scene):
    cam_data = bpy.data.cameras.new("Cam_Ortho_240_Run")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO_SCALE_240
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("Cam_Ortho_240_Run", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.5, CAM_Z_CENTER_240)
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    scene.camera = cam_obj
    return cam_obj


def make_solid_emit_mat(name, rgba):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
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


def main():
    bpy.ops.wm.open_mainfile(filepath=IN_BLEND)
    scene = bpy.context.scene
    setup_run_camera(scene)

    pid_mats = {k: make_solid_emit_mat(f"PID_{k}", rgba) for k, rgba in PART_ID_COLORS.items()}

    view_info = {}
    for vname in ("right", "left"):
        col = bpy.data.collections[f"OL_43Head_{vname}"]
        arm_obj = bpy.data.objects[f"ARM_OL_{vname}"]
        fist_obj = bpy.data.objects[f"OL_{vname}_Hand_Fist_Near"]
        hand_open_obj = bpy.data.objects[f"OL_{vname}_Hand_Open_Near"]
        blade_c_obj = bpy.data.objects[f"OL_{vname}_Scissor_Blade_C"]
        sc_objs = [
            bpy.data.objects[f"OL_{vname}_Scissor_Blade_C"],
            bpy.data.objects[f"OL_{vname}_Scissor_Blade_D"],
            bpy.data.objects[f"OL_{vname}_Scissor_Pivot"],
        ]
        fix_torso_upper_weights(col)
        act_a, act_u = author_run_actions(arm_obj, fist_obj, blade_c_obj, vname)
        view_info[vname] = (col, arm_obj, hand_open_obj, fist_obj, sc_objs, act_a, act_u)

    # Restore Idle_Armed as default active action before saving so v2_run.blend stays neat
    for vname, (_, arm_obj, *_) in view_info.items():
        if f"Idle_Armed_{vname}" in bpy.data.actions:
            arm_obj.animation_data.action = bpy.data.actions[f"Idle_Armed_{vname}"]

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("BLENDER_RUN_RIG_SAVED:", OUT_BLEND)

    # --------------------------------------------------------------------------
    # RENDER 4x SUPERSAMPLED (960x960 -> 240x240) COLOR + PART-ID PASSES (10f)
    # --------------------------------------------------------------------------
    scene.render.resolution_x = RENDER_RES
    scene.render.resolution_y = RENDER_RES
    scene.render.resolution_percentage = 100

    render_root = os.path.join(WORK_DIR, "renders_4x_run")
    for vname in ("right", "left"):
        col, arm_obj, hand_open_obj, fist_obj, sc_objs, act_a, act_u = view_info[vname]
        for other_v, (ocol, *_) in view_info.items():
            ocol.hide_viewport = (other_v != vname)
            ocol.hide_render   = (other_v != vname)

        all_mesh_objs = [o for o in col.objects if o.type == "MESH"]
        orig_mats = {o: list(o.data.materials) for o in all_mesh_objs}

        for mode_name, act, show_weapon in [
            ("run_armed",   act_a, True),
            ("run_unarmed", act_u, False),
        ]:
            arm_obj.animation_data.action = act
            hand_open_obj.hide_viewport = show_weapon
            hand_open_obj.hide_render   = show_weapon
            fist_obj.hide_viewport = not show_weapon
            fist_obj.hide_render   = not show_weapon
            for sobj in sc_objs:
                sobj.hide_viewport = not show_weapon
                sobj.hide_render   = not show_weapon

            out_col_dir = os.path.join(render_root, f"{mode_name}_{vname}", "color")
            out_pid_dir = os.path.join(render_root, f"{mode_name}_{vname}", "partid")
            os.makedirs(out_col_dir, exist_ok=True)
            os.makedirs(out_pid_dir, exist_ok=True)

            # Pass 1: Color
            for f_i in range(1, 11):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_col_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Pass 2: Part-ID (IN-PLACE slot swap — NEVER .materials.clear()!)
            for o in all_mesh_objs:
                pm = pid_mats[o["part_type"]]
                for slot_i in range(len(o.data.materials)):
                    o.data.materials[slot_i] = pm

            for f_i in range(1, 11):
                scene.frame_set(f_i)
                scene.render.filepath = os.path.join(out_pid_dir, f"f{f_i:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Restore original materials IN-PLACE
            for o, mlist in orig_mats.items():
                for slot_i, m in enumerate(mlist):
                    o.data.materials[slot_i] = m

            print(f"RENDER_4X_RUN_OK: {mode_name}_{vname} (10f Color + PartID)")


if __name__ == "__main__":
    main()
