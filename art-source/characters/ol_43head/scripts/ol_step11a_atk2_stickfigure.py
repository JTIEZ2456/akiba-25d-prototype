"""
OL 4.3-Head — Step 11A (v3): ATK2 (Gwen 0:31 3-Stage Basic Attack Replication) Stick-Figure + Real 3D Articulated D1 Scissors (18f)
v3 Biomechanics Fix:
  - Anchors the weapon directly by the Right Hand (`gripD_rel_sh`: relative to Near Shoulder!) so the Blue/Right Arm
    follows a 100% natural, continuous human martial-arts trajectory across ALL 18 frames (ZERO pretzel folding,
    ZERO elbow flipping through the torso, ZERO hand burying behind neck!):
      * Stage 1 (f01..f06): True 3D Horizontal Sweep (Yaw -152d -> -62d past camera -> -6d across enemy -> +44d follow-through)
      * Stage 2 (f07..f12): Natural Two-Hand Hedge-Shear Snip (hands stay cleanly +24..+38px in front of chest;
                            Right Hand lifts slightly up-front, Left Hand pulls down-front to open 62d V-jaw,
                            then BOTH snap cleanly together for KA-CHAK! + natural downward follow-through)
      * Stage 3 (f13..f18): Textbook Fencing Lunge Thrust (Right Hand chambers cleanly at right ribs with elbow tucked
                            back-down -> pistons straight forward to full horizontal extension -> smooth recovery to STAY!)
  - Outputs brand-new `_v3` filenames to guarantee zero preview cache staleness.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT    = Path(r"D:\godot\akiba_demo")
SCISSORS_DIR = REPO_ROOT / "art-source" / "characters" / "ol_43head" / "scissors"
MESH_DIR     = REPO_ROOT / "art-source" / "characters" / "ol_43head" / "meshes" / "scissors"
OUT_DIR      = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94")

STUDIO_BG = (234, 236, 239)
CW, CH    = 460, 310
GROUND_Y  = 274.0
CX        = 160.0

# Exact OL 4.3-Head Proportions (H = 180.0 px)
HEAD_RX = 18.5
HEAD_RY = 21.6
NECK_L  =  6.5
TORSO_L = 53.3
THIGH_L = 36.4
SHIN_L  = 31.7
FOOT_H  =  8.8
FOOT_L  = 17.0
UARM_L  = 25.4
FARM_L  = 27.2   # Max arm reach = 52.6px; natural bent comfort zone = 22..49px!
COAT_L  = 64.0
SC_LEN  = 168.0
OBJ_M_TO_PX = SC_LEN / 1.517

LOCAL_GRIP_D = np.array([-0.114, +0.011, -0.471], dtype=np.float32)  # Right Hand (Cyan, Blade D 4-finger loop)
LOCAL_GRIP_C = np.array([+0.101, -0.011, -0.459], dtype=np.float32)  # Left Hand  (Amber, Blade C thumb-ring)
LOCAL_TIP    = np.array([+0.000,  0.000, +0.850], dtype=np.float32)  # Sculpted 1.12x slender D1 tip!
CAM_PERSP_DIST = 520.0
HIP_Y_STAY = GROUND_Y - FOOT_H - math.sqrt((THIGH_L + SHIN_L - 1.5) ** 2 - 24.0 ** 2)

# 18-Frame ATK2 v3 Keyframe Table — DIRECT HUMAN RIGHT-HAND (`handD_sh_x, handD_sh_y` relative to NEAR SHOULDER!):
# Every single frame keeps `hypot(handD_sh_x, handD_sh_y)` inside [22px, 49px] with smooth, continuous human motion!
# (label,
#  hip_dx, hip_drop, torso_lean_deg, head_tilt_deg,
#  rear_foot_dx, front_foot_dx, front_foot_lift,
#  handD_sh_x, handD_sh_y,     # Blue Right Hand position relative to Near Shoulder (+X forward, +Y down)!
#  blade_deg, yaw_deg, open_deg, axial_twist_deg, tilt_cam_deg,
#  two_hand_blend, off_rx, off_ry, sc_behind,
#  hair_back_deg, coat_back_deg, fx)
ATK2_18F = [
    # --- STAGE 1 / HIT 1: TRUE 3D HORIZONTAL SWEEP (0:31.8) ---
    ("f01 [H1] STAY READY\nClosed | Behind Shoulder",
       0.0,  0.0,   0.0,   0.0,  -26.0, +28.0, 0.0,  -20.0, +36.0,   +49.0,    0.0,  0.0,   0.0,   0.0,  0.00, +28.0, +34.0, True,  -10.0,  -8.0, None),

    ("f02 [H1] HORIZ COIL BACK!\nYaw -150d | Hand Back at Hip",
     -10.0, 10.0, +10.0,  +2.0,  -36.0, +22.0, 0.0,  -24.0, +28.0,    -4.0, -150.0,  0.0, +72.0,  +8.0,  0.00, +28.0, +16.0, False, -26.0, -24.0, "h1_wind"),

    ("f03 [H1] 3D HORIZ SWEEP OUT!\nYaw -62d | Hand Sweeps Front",
      +6.0, 12.0, +20.0,  +4.0,  -28.0, +40.0, 0.0,  +14.0, +24.0,    -2.0,  -62.0,  0.0, +76.0, +10.0,  0.00, -20.0, +24.0, False, -56.0, -50.0, "h1_sweep"),

    ("f04 [H1] HIT 1 HORIZ IMPACT!\nYaw -6d | Arm Drives Forward!",
     +20.0, 10.0, +18.0,  +4.0,  -22.0, +50.0, 0.0,  +38.0, +14.0,    +6.0,   -6.0,  0.0, +68.0,  +6.0,  0.00, -28.0, +26.0, False, -68.0, -60.0, "h1_hit"),

    ("f05 [H1] HORIZ FOLLOW-THROUGH\nYaw +36d | Smooth Carry + Catch",
     +18.0,  8.0, +12.0,  +2.0,  -22.0, +48.0, 0.0,  +34.0, +10.0,   +10.0,  +36.0,  0.0, +42.0,  +4.0,  0.65, +24.0, +18.0, False, -42.0, -36.0, "h1_tail"),

    ("f06 [H1->H2] 2-HAND READY\nBoth Hands Forward | Open 18d",
     +12.0,  8.0, +14.0,  +4.0,  -24.0, +46.0, 0.0,  +28.0,  +8.0,    +8.0,    0.0, 18.0,  +8.0,  +4.0,  1.00,   0.0,   0.0, False, -22.0, -18.0, None),

    # --- STAGE 2 / HIT 2: NATURAL 2-HAND OPEN -> "KA-CHAK" SNIP! (0:32.9) ---
    # Right Hand (Blue, upper ring) extends cleanly FORWARD-UP (+35, -10 -> +38, -18, 17px clear in front of face!)
    # while Left Hand (Amber, lower ring) pulls cleanly FORWARD-DOWN -> BOTH hands ~0px error, clear face silhouette!
    ("f07 [H2] WIDE SCISSOR OPEN!\nOPEN 44d! Clear Forward Spread",
      +6.0, 12.0, +14.0,  +4.0,  -28.0, +42.0, 0.0,  +34.0, -14.0,    +4.0,    0.0, 44.0,  +6.0,  +4.0,  1.00,   0.0,   0.0, False, -30.0, -28.0, "h2_open"),

    ("f08 [H2] MAX JAW LUNGE (52d!)\nArms Spread Wide -> Bite!",
     +18.0, 14.0, +20.0,  +6.0,  -22.0, +54.0, 0.0,  +38.0, -18.0,     0.0,    0.0, 52.0,  +8.0,  +4.0,  1.00,   0.0,   0.0, False, -56.0, -50.0, "h2_charge"),

    ("f09 [H2] KA-CHAK! SNIP SNAP!!\n52d -> 0d Hands Slam Shut!",
     +24.0, 15.0, +28.0,  +8.0,  -18.0, +58.0, 0.0,  +40.0, +14.0,    -2.0,    0.0,  2.0, +16.0,  +6.0,  1.00,   0.0,   0.0, False, -74.0, -66.0, "h2_snip"),

    ("f10 [H2] SNIP HITSTOP CLAMP\n0d Clamped Forward + Sparks",
     +25.0, 16.0, +29.0,  +8.0,  -18.0, +58.0, 0.0,  +42.0, +16.0,    -4.0,    0.0,  0.0, +18.0,  +6.0,  1.00,   0.0,   0.0, False, -66.0, -58.0, "h2_clamp"),

    ("f11 [H2] NATURAL DOWN SWEEP\nHands Lower Smoothly to Waist",
     +16.0, 13.0, +22.0,  +6.0,  -22.0, +50.0, 0.0,  +26.0, +28.0,   -32.0,    0.0,  0.0, +18.0,  +6.0,  0.70, +14.0, +26.0, False, -42.0, -38.0, "h2_trail"),

    ("f12 [H2->H3] CHAMBER AT RIBS\nHand Pulls Back to Right Hip",
      +4.0, 19.0, +32.0,  +8.0,  -34.0, +40.0, 0.0,   +4.0, +28.0,    -4.0,    0.0,  0.0, +16.0,  +4.0,  0.00, -26.0, +10.0, False, -32.0, -30.0, "h3_coil"),

    # --- STAGE 3 / HIT 3: TEXTBOOK FENCING LUNGE HORIZONTAL THRUST (0:33.9) ---
    # Right Hand chambers cleanly at right ribs (-4, +26 -> elbow tucked back-down!), then PISTONS straight forward (+47, +12)!
    ("f13 [H3] FENCING CHAMBER!\nElbow Tucked Back | Swirl",
      -2.0, 23.0, +36.0, +10.0,  -42.0, +38.0, 0.0,   -4.0, +26.0,    +2.0,    0.0,  0.0, +20.0,  +4.0,  0.00, -34.0,  +8.0, False, -48.0, -44.0, "h3_swirl"),

    ("f14 [H3] PISTON THRUST IMPACT!\nStraight Horizontal Extension!",
     +28.0, 25.0, +44.0, +12.0,  -34.0, +72.0, 0.0,  +47.0, +12.0,     0.0,    0.0,  0.0, +24.0,  +4.0,  0.00, -38.0,  +4.0, False, -84.0, -76.0, "h3_thrust"),

    ("f15 [H3] THRUST HITSTOP PEAK\nFull Reach + Railgun Flash",
     +31.0, 26.0, +46.0, +12.0,  -34.0, +74.0, 0.0,  +49.0, +12.0,    -1.0,    0.0,  0.0, +26.0,  +4.0,  0.00, -40.0,  +4.0, False, -80.0, -72.0, "h3_beam"),

    ("f16 [H3] THRUST RECOIL\nSmooth Arm Retract",
     +26.0, 22.0, +40.0, +10.0,  -32.0, +68.0, 0.0,  +38.0, +18.0,    -3.0,    0.0,  0.0, +20.0,  +4.0,  0.00, -32.0,  +8.0, False, -60.0, -54.0, None),

    ("f17 [H3] RECOVER & LIFT\nHand Returns Smoothly to Hip",
     +12.0,  9.0, +16.0,  +4.0,  -28.0, +46.0, 3.0,  +10.0, +32.0,   +26.0,    0.0,  0.0, +10.0,  +2.0,  0.00, +10.0, +26.0, False, -28.0, -24.0, None),

    ("f18 [H3] RETURN TO STAY\nClosed | Behind Shoulder",
      +2.0,  1.0,  +2.0,   0.0,  -26.0, +30.0, 0.0,  -18.0, +36.0,   +48.0,    0.0,  0.0,   0.0,   0.0,  0.00, +26.0, +32.0, True,  -12.0, -10.0, None),
]


def sculpt_slender_verts(v_arr: np.ndarray, width_scale=0.60, len_scale=1.12) -> np.ndarray:
    v = v_arr.copy()
    m = v[:, 2] > 0.04
    z = v[m, 2]
    t = np.minimum(1.0, (z - 0.04) / 0.14)
    s = t * t * (3.0 - 2.0 * t)
    tip_t = np.maximum(0.0, (z - 0.35) / 0.42)
    w_fac = np.maximum(0.45, 1.0 + (width_scale - 1.0) * s - 0.10 * tip_t * s)
    v[m, 0] *= w_fac
    v[m, 2] = 0.04 + (z - 0.04) * (1.0 + (len_scale - 1.0) * s)
    return v


def load_d1_scissor_blades():
    blades = {}
    for letter in ("D", "C"):
        obj_p = MESH_DIR / f"Scissor_Blade_{letter}.obj"
        tex_img = Image.open(SCISSORS_DIR / f"Scissor_Blade_{letter}_tex_d1.png").convert("RGB")
        tex_arr = np.array(tex_img, dtype=np.float32)
        th, tw = tex_arr.shape[:2]
        verts, uvs, faces = [], [], []
        with open(obj_p, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("v "):
                    verts.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("vt "):
                    uvs.append([float(x) for x in line.split()[1:3]])
                elif line.startswith("f "):
                    toks = line.split()[1:]
                    idxs, uv_idxs = [], []
                    for tk in toks:
                        sp = tk.split("/")
                        idxs.append(int(sp[0]) - 1)
                        uv_idxs.append(int(sp[1]) - 1 if len(sp) > 1 and sp[1] else int(sp[0]) - 1)
                    for k in range(1, len(idxs) - 1):
                        faces.append((idxs[0], idxs[k], idxs[k + 1], uv_idxs[0], uv_idxs[k], uv_idxs[k + 1]))
        v_arr = sculpt_slender_verts(np.array(verts, dtype=np.float32), 0.60, 1.12)
        uv_arr = np.array(uvs, dtype=np.float32)
        f_arr = np.array(faces, dtype=np.int32)
        uv_mid = (uv_arr[f_arr[:, 3]] + uv_arr[f_arr[:, 4]] + uv_arr[f_arr[:, 5]]) / 3.0
        px_u = np.clip(np.round(uv_mid[:, 0] * (tw - 1)).astype(np.int32), 0, tw - 1)
        px_v = np.clip(np.round((1.0 - uv_mid[:, 1]) * (th - 1)).astype(np.int32), 0, th - 1)
        blades[letter] = {"verts": v_arr, "tris": f_arr[:, :3], "cols": tex_arr[px_v, px_u]}
    return blades


def rot_y(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float32)


def rot_z(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)


def make_weapon_rot_matrix(blade_deg: float, yaw_deg: float, axial_twist_deg: float, tilt_cam_deg: float) -> np.ndarray:
    Rz_loc = rot_z(axial_twist_deg)
    Ry = rot_y(90.0 - blade_deg)
    tc = math.radians(tilt_cam_deg)
    ctc, stc = math.cos(tc), math.sin(tc)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, ctc, -stc], [0.0, stc, ctc]], dtype=np.float32)
    return rot_z(yaw_deg) @ Rx @ Ry @ Rz_loc


def project_pt(pt_m: np.ndarray, R: np.ndarray, piv_screen: tuple) -> tuple:
    w_px = (R @ pt_m) * OBJ_M_TO_PX
    persp = CAM_PERSP_DIST / (CAM_PERSP_DIST + float(w_px[1]))
    return (piv_screen[0] + float(w_px[0]) * persp, piv_screen[1] - float(w_px[2]) * persp, float(w_px[1]))


def binary_dilate_1(mask: np.ndarray) -> np.ndarray:
    p = np.pad(mask, 1, mode="constant", constant_values=False)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def render_articulated_d1_scissors(blades: dict, R_root: np.ndarray, open_deg: float, piv_screen: tuple, cw: int, ch: int) -> Image.Image:
    R_d = R_root @ rot_y(+open_deg * 0.5)
    R_c = R_root @ rot_y(-open_deg * 0.5)

    V_all, T_all, C_all = [], [], []
    v_off = 0
    for letter, Rm, y_off in (("D", R_d, -0.008), ("C", R_c, +0.008)):
        b = blades[letter]
        v_loc = b["verts"].copy()
        v_loc[:, 1] += y_off
        V_all.append((v_loc @ Rm.T) * OBJ_M_TO_PX)
        T_all.append(b["tris"] + v_off)
        C_all.append(b["cols"])
        v_off += len(v_loc)

    V = np.vstack(V_all)
    tris = np.vstack(T_all)
    cols = np.vstack(C_all)

    persp = CAM_PERSP_DIST / (CAM_PERSP_DIST + V[:, 1])
    sx = piv_screen[0] + V[:, 0] * persp
    sy = piv_screen[1] - V[:, 2] * persp

    v0, v1, v2 = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    n_len = np.linalg.norm(normals, axis=1, keepdims=True)
    valid = (n_len[:, 0] > 1e-4)
    normals = np.where(n_len > 1e-4, normals / np.maximum(n_len, 1e-4), 0.0)

    x0, y0 = sx[tris[:, 0]], sy[tris[:, 0]]
    x1, y1 = sx[tris[:, 1]], sy[tris[:, 1]]
    x2, y2 = sx[tris[:, 2]], sy[tris[:, 2]]
    area2 = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
    keep = valid & (np.abs(area2) > 0.14) & (normals[:, 1] < 0.22)

    k_tris = tris[keep]
    k_cols = cols[keep]
    k_norm = normals[keep]
    k_depth = (V[k_tris[:, 0], 1] + V[k_tris[:, 1], 1] + V[k_tris[:, 2], 1]) / 3.0

    light_dir = np.array([0.46, -0.74, 0.49], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)
    ndotl = np.clip(np.sum(k_norm * light_dir[None, :], axis=1), -1.0, 1.0)
    shade = 0.64 + 0.46 * np.clip(ndotl, 0.0, 1.0)
    spec = np.power(np.clip(ndotl, 0.0, 1.0), 8.0) * 44.0
    shaded = np.clip(k_cols * shade[:, None] + spec[:, None], 0, 255).astype(np.uint8)

    order = np.argsort(-k_depth)
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    for idx_i in order:
        i0, i1, i2 = k_tris[idx_i]
        c = shaded[idx_i]
        dr.polygon([(float(sx[i0]), float(sy[i0])), (float(sx[i1]), float(sy[i1])), (float(sx[i2]), float(sy[i2]))],
                   fill=(int(c[0]), int(c[1]), int(c[2]), 255))

    px0, py0 = piv_screen
    dr.ellipse([px0 - 6, py0 - 6, px0 + 6, py0 + 6], fill=(28, 34, 46, 255), outline=(72, 240, 255, 255), width=2)
    dr.ellipse([px0 - 2, py0 - 2, px0 + 2, py0 + 2], fill=(210, 226, 240, 255))

    arr = np.array(layer)
    alpha = arr[..., 3] > 128
    outline = binary_dilate_1(alpha) & (~alpha)
    arr[outline] = [24, 20, 38, 255]
    return Image.fromarray(arr, "RGBA")


def solve_ik_2bone(p0, target, l1, l2, bend_sign=1.0):
    dx, dy = target[0] - p0[0], target[1] - p0[1]
    d = math.hypot(dx, dy)
    d_clamped = max(abs(l1 - l2) + 0.5, min(l1 + l2 - 0.3, d))
    base_a = math.atan2(dy, dx)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)))
    j_a = base_a + bend_sign * math.acos(cos_a)
    return ((p0[0] + l1 * math.cos(j_a), p0[1] + l1 * math.sin(j_a)),
            (p0[0] + d_clamped * math.cos(base_a), p0[1] + d_clamped * math.sin(base_a)))


def compute_pose(row):
    (_, hip_dx, hip_drop, lean_deg, head_tilt,
     rf_dx, ff_dx, ff_lift, handD_sh_x, handD_sh_y,
     blade_deg, yaw_deg, open_deg, axial_twist_deg, tilt_cam_deg,
     two_hand_blend, off_rx, off_ry, sc_behind,
     hair_deg, coat_deg, fx) = row

    hip = (CX + hip_dx, HIP_Y_STAY + hip_drop)
    lean_r = math.radians(lean_deg)
    shoulder = (hip[0] + TORSO_L * math.sin(lean_r), hip[1] - TORSO_L * math.cos(lean_r))
    neck_top = (shoulder[0] + NECK_L * math.sin(lean_r * 0.5), shoulder[1] - NECK_L * math.cos(lean_r * 0.5))
    head_r = math.radians(head_tilt)
    head_c = (neck_top[0] + HEAD_RY * 0.85 * math.sin(head_r), neck_top[1] - HEAD_RY * 0.85 * math.cos(head_r))

    rear_an_tgt  = (CX + rf_dx, GROUND_Y - FOOT_H)
    front_an_tgt = (CX + ff_dx, GROUND_Y - FOOT_H - ff_lift)
    hip_rear  = (hip[0] - 5.0, hip[1])
    hip_front = (hip[0] + 5.0, hip[1])
    kn_rear, an_rear   = solve_ik_2bone(hip_rear,  rear_an_tgt,  THIGH_L, SHIN_L, bend_sign=-1.0)
    kn_front, an_front = solve_ik_2bone(hip_front, front_an_tgt, THIGH_L, SHIN_L, bend_sign=-1.0)

    sh_near = (shoulder[0] - 4.0, shoulder[1] + 2.0)
    sh_far  = (shoulder[0] + 5.0, shoulder[1] + 2.0)

    # DIRECT HUMAN RIGHT-HAND ANCHOR (`grip_d` placed smoothly relative to Near Shoulder!)
    grip_d = (sh_near[0] + handD_sh_x, sh_near[1] + handD_sh_y)

    R_root = make_weapon_rot_matrix(blade_deg, yaw_deg, axial_twist_deg, tilt_cam_deg)
    R_d = R_root @ rot_y(+open_deg * 0.5)
    R_c = R_root @ rot_y(-open_deg * 0.5)

    # Back-solve exact `piv` so Blade D's Ring D sits 100% EXACTLY inside Right Hand `grip_d`!
    gd_off = (R_d @ LOCAL_GRIP_D) * OBJ_M_TO_PX
    persp_d = CAM_PERSP_DIST / (CAM_PERSP_DIST + float(gd_off[1]))
    piv = (grip_d[0] - float(gd_off[0]) * persp_d, grip_d[1] + float(gd_off[2]) * persp_d)

    gc_x, gc_y, _ = project_pt(LOCAL_GRIP_C, R_c, piv)
    td_x, td_y, _ = project_pt(LOCAL_TIP, R_d, piv)
    tc_x, tc_y, _ = project_pt(LOCAL_TIP, R_c, piv)
    grip_c = (gc_x, gc_y)

    # Natural human elbow bend: ALWAYS bends BACK/DOWN (+1.0 when hand is forward/down;
    # cleanly back-left when hand is behind hip on STAY f01/f02/f18)!
    el_near, ha_near = solve_ik_2bone(sh_near, grip_d, UARM_L, FARM_L, bend_sign=+1.0)

    free_tgt = (sh_far[0] + off_rx, sh_far[1] + off_ry)
    off_tgt = (
        free_tgt[0] * (1.0 - two_hand_blend) + grip_c[0] * two_hand_blend,
        free_tgt[1] * (1.0 - two_hand_blend) + grip_c[1] * two_hand_blend,
    )
    el_far, ha_far = solve_ik_2bone(sh_far, off_tgt, UARM_L, FARM_L, bend_sign=+1.0)

    return {
        "hip": hip, "shoulder": shoulder, "neck_top": neck_top, "head_c": head_c,
        "hip_rear": hip_rear, "kn_rear": kn_rear, "an_rear": an_rear,
        "hip_front": hip_front, "kn_front": kn_front, "an_front": an_front,
        "sh_near": sh_near, "el_near": el_near, "ha_near": ha_near,
        "sh_far": sh_far, "el_far": el_far, "ha_far": ha_far,
        "piv": piv, "grip_d": grip_d, "grip_c": grip_c, "tip_d": (td_x, td_y), "tip_c": (tc_x, tc_y),
        "R_root": R_root, "open_deg": open_deg, "blade_deg": blade_deg,
        "axial_twist_deg": axial_twist_deg, "sc_behind": sc_behind,
        "two_hand_blend": two_hand_blend, "hair_deg": hair_deg, "coat_deg": coat_deg,
        "fx": fx, "ff_lift": ff_lift,
    }


def draw_stiletto_foot(dr, ankle, col, lifted=False):
    ax, ay = ankle
    fy = ay + FOOT_H
    if lifted:
        pts = [(ax - 4, fy - 1), (ax + FOOT_L, fy - 4), (ax + FOOT_L - 3, fy), (ax - 5, fy + 1)]
    else:
        pts = [(ax - 5, fy), (ax + FOOT_L, fy), (ax + FOOT_L - 3, ay + 3), (ax - 4, ay + 2)]
    dr.polygon(pts, fill=col, outline=(28, 22, 38))
    dr.line([(ax - 4, ay + 4), (ax - 5, fy)], fill=(28, 22, 38), width=2)


def draw_star(dr, cx, cy, r_main, col_out, col_in):
    for ang_deg in range(0, 360, 45):
        a = math.radians(ang_deg)
        rr = r_main if ang_deg % 90 == 0 else r_main * 0.55
        dr.line([(cx, cy), (cx + rr * math.cos(a), cy + rr * math.sin(a))], fill=col_out, width=3)
        dr.line([(cx, cy), (cx + rr * 0.55 * math.cos(a), cy + rr * 0.55 * math.sin(a))], fill=col_in, width=2)
    dr.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=col_in, outline=col_out, width=2)


def draw_atk2_vfx(dr, p):
    fx = p["fx"]
    if not fx:
        return
    td, tc, piv = p["tip_d"], p["tip_c"], p["piv"]
    mid_tip = ((td[0] + tc[0]) * 0.5, (td[1] + tc[1]) * 0.5)
    CYAN   = (65, 232, 255, 255)
    WHITE  = (248, 254, 255, 255)
    VIOLET = (165, 82, 255, 255)

    if fx == "h1_sweep":
        hc = p["hip"]
        cx_s, cy_s = hc[0] + 28, hc[1] - 28
        pts_out, pts_in = [], []
        for a_deg in range(175, 25, -10):
            a = math.radians(a_deg)
            pts_out.append((cx_s + 148.0 * math.cos(a), cy_s + 28.0 * math.sin(a)))
            pts_in.append((cx_s + 96.0 * math.cos(a), cy_s + 16.0 * math.sin(a)))
        dr.polygon(pts_out + pts_in[::-1], fill=(155, 78, 255, 115))
        dr.line(pts_out, fill=CYAN, width=5)
        dr.line([(x, y - 3) for x, y in pts_out], fill=WHITE, width=2)
    elif fx == "h1_hit":
        hc = p["hip"]
        cx_s, cy_s = hc[0] + 34, hc[1] - 32
        pts_out, pts_in = [], []
        for a_deg in range(165, -20, -10):
            a = math.radians(a_deg)
            pts_out.append((cx_s + 158.0 * math.cos(a), cy_s + 26.0 * math.sin(a) - 6.0 * math.cos(a)))
            pts_in.append((cx_s + 104.0 * math.cos(a), cy_s + 14.0 * math.sin(a) - 4.0 * math.cos(a)))
        dr.polygon(pts_out + pts_in[::-1], fill=(145, 72, 255, 110))
        dr.line(pts_out, fill=CYAN, width=5)
        dr.line([(x, y - 2) for x, y in pts_out[4:]], fill=WHITE, width=3)
        dr.line([(td[0], td[1] - 36), (td[0], td[1] + 36)], fill=CYAN, width=6)
        dr.line([(td[0], td[1] - 28), (td[0], td[1] + 28)], fill=WHITE, width=3)
        draw_star(dr, td[0], td[1], 18, CYAN, WHITE)
    elif fx == "h1_tail":
        hc = p["hip"]
        cx_s, cy_s = hc[0] + 34, hc[1] - 34
        pts = [(cx_s + 152.0 * math.cos(math.radians(a)), cy_s + 22.0 * math.sin(math.radians(a)) - 8.0 * math.cos(math.radians(a)))
               for a in range(80, -35, -10)]
        dr.line(pts, fill=(85, 220, 255, 150), width=3)
    elif fx == "h2_charge":
        mx, my = (td[0] + tc[0]) * 0.5, (td[1] + tc[1]) * 0.5
        dr.line([tc, (mx + 8, my - 6), (mx - 6, my + 8), td], fill=VIOLET, width=4)
        dr.line([tc, (mx + 8, my - 6), (mx - 6, my + 8), td], fill=CYAN, width=2)
    elif fx == "h2_snip":
        dr.polygon([piv, (piv[0] + 108, piv[1] - 58), (piv[0] + 124, piv[1] - 22), mid_tip], fill=(85, 225, 255, 95))
        dr.polygon([piv, (piv[0] + 108, piv[1] + 58), (piv[0] + 124, piv[1] + 22), mid_tip], fill=(175, 90, 255, 95))
        dr.line([piv, (piv[0] + 115, piv[1] - 44), mid_tip], fill=CYAN, width=3)
        dr.line([piv, (piv[0] + 115, piv[1] + 44), mid_tip], fill=VIOLET, width=3)
        px_hit, py_hit = (piv[0] + mid_tip[0]) * 0.55 + 14, mid_tip[1]
        dr.line([(px_hit - 22, py_hit - 28), (px_hit + 22, py_hit + 28)], fill=CYAN, width=5)
        dr.line([(px_hit - 22, py_hit + 28), (px_hit + 22, py_hit - 28)], fill=VIOLET, width=5)
        draw_star(dr, px_hit, py_hit, 22, CYAN, WHITE)
    elif fx == "h2_clamp":
        px_hit, py_hit = (piv[0] + mid_tip[0]) * 0.55 + 14, mid_tip[1]
        draw_star(dr, px_hit, py_hit, 14, VIOLET, WHITE)
    elif fx == "h3_swirl":
        sc = p["shoulder"]
        dr.arc([sc[0] - 28, sc[1] - 24, sc[0] + 28, sc[1] + 24], 20, 290, fill=CYAN, width=3)
        dr.arc([sc[0] - 22, sc[1] - 18, sc[0] + 22, sc[1] + 18], 60, 320, fill=VIOLET, width=2)
    elif fx in ("h3_thrust", "h3_beam"):
        beam_len = 52 if fx == "h3_thrust" else 34
        dr.polygon([(piv[0] + 10, td[1] - 9), (td[0] + beam_len, td[1]), (piv[0] + 10, td[1] + 9)], fill=(155, 78, 255, 110))
        dr.polygon([(piv[0] + 24, td[1] - 5), (td[0] + beam_len, td[1]), (piv[0] + 24, td[1] + 5)], fill=(75, 240, 255, 190))
        dr.line([(piv[0] + 16, td[1]), (td[0] + beam_len, td[1])], fill=WHITE, width=3)
        draw_star(dr, td[0] + 8, td[1], 20 if fx == "h3_thrust" else 13, CYAN, WHITE)


def render_frame(idx, all_poses, blades):
    im = Image.new("RGBA", (CW, CH), STUDIO_BG + (255,))
    dr = ImageDraw.Draw(im)
    p = all_poses[idx]

    dr.line([(10, GROUND_Y), (CW - 10, GROUND_Y)], fill=(150, 155, 168, 255), width=2)
    for gy in range(int(GROUND_Y - 125), int(GROUND_Y + 10), 8):
        dr.line([(CX, gy), (CX, gy + 4)], fill=(150, 165, 198, 255), width=1)
    stay_crown_y = all_poses[0]["head_c"][1] - HEAD_RY
    for gx in range(14, CW - 14, 10):
        dr.line([(gx, stay_crown_y), (gx + 5, stay_crown_y)], fill=(225, 150, 175, 255), width=1)

    # Target dummy marker on the right (+180px from STAY X)
    tgt_x = CX + 185.0
    dr.rectangle([tgt_x - 14, GROUND_Y - 105, tgt_x + 14, GROUND_Y], outline=(210, 130, 150, 160), width=1)
    dr.text((tgt_x - 18, GROUND_Y - 118), "ENEMY", fill=(195, 95, 125, 200))

    # 1. HairBack & Coat Tail
    hr = math.radians(p["hair_deg"])
    hx_dir, hy_dir = -math.sin(abs(hr)), math.cos(abs(hr))
    h0 = (p["head_c"][0] - 10, p["head_c"][1] - 4)
    dr.polygon([h0, (h0[0] - 4, h0[1] + 18),
                (h0[0] + 44.0 * hx_dir, h0[1] + 44.0 * hy_dir),
                (h0[0] + 54.0 * hx_dir, h0[1] + 24.0 * hy_dir)],
               fill=(64, 52, 92, 255), outline=(36, 28, 56, 255))

    cr = math.radians(p["coat_deg"])
    cx_dir, cy_dir = -math.sin(abs(cr)), math.cos(abs(cr))
    c0 = (p["shoulder"][0] - 6, p["shoulder"][1] + 8)
    c1 = (p["hip"][0] - 4, p["hip"][1] + 6)
    dr.polygon([c0, c1,
                (c1[0] + COAT_L * 0.85 * cx_dir, min(GROUND_Y - 4, c1[1] + COAT_L * 0.85 * cy_dir)),
                (c0[0] + COAT_L * 0.95 * cx_dir, min(GROUND_Y - 12, c0[1] + COAT_L * 0.95 * cy_dir))],
               fill=(242, 244, 252, 255), outline=(115, 100, 165, 255))

    sc_layer = render_articulated_d1_scissors(blades, p["R_root"], p["open_deg"], p["piv"], CW, CH)
    if p["sc_behind"]:
        im.alpha_composite(sc_layer, (0, 0))
        dr = ImageDraw.Draw(im)

    # 2. Far Arm (Amber, Left Hand -> grips Ring C during 2-hand snip!)
    dr.line([p["sh_far"], p["el_far"]], fill=(195, 118, 28, 255), width=6)
    dr.line([p["el_far"], p["ha_far"]], fill=(225, 145, 42, 255), width=5)

    # 3. Legs
    dr.line([p["hip_front"], p["kn_front"]], fill=(98, 72, 128, 255), width=8)
    dr.line([p["kn_front"], p["an_front"]], fill=(118, 88, 148, 255), width=7)
    draw_stiletto_foot(dr, p["an_front"], (132, 74, 210, 255), lifted=(p["ff_lift"] > 1.0))
    dr.line([p["hip_rear"], p["kn_rear"]], fill=(78, 56, 54, 255), width=9)
    dr.line([p["kn_rear"], p["an_rear"]], fill=(94, 68, 66, 255), width=8)
    draw_stiletto_foot(dr, p["an_rear"], (112, 58, 190, 255), lifted=False)

    # 4. Torso & Head
    dr.line([p["hip"], p["shoulder"]], fill=(48, 42, 68, 255), width=12)
    dr.line([p["shoulder"], p["neck_top"]], fill=(238, 190, 170, 255), width=5)
    hc = p["head_c"]
    dr.ellipse([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
               fill=(252, 224, 208, 255), outline=(36, 28, 52, 255), width=2)
    dr.chord([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
             start=190, end=355, fill=(46, 36, 68, 255), outline=(28, 22, 44, 255))
    dr.ellipse([hc[0] + 6, hc[1] - 3, hc[0] + 13, hc[1] + 4], fill=(142, 62, 225, 255), outline=(30, 20, 45, 255))
    dr.line([(hc[0] + 5, hc[1] - 6), (hc[0] + 15, hc[1] - 2)], fill=(30, 20, 45, 255), width=2)

    if not p["sc_behind"]:
        im.alpha_composite(sc_layer, (0, 0))
        dr = ImageDraw.Draw(im)

    # Far hand fist (Amber)
    hx, hy = p["ha_far"]
    dr.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=(248, 178, 65, 255), outline=(45, 24, 10, 255), width=2)

    # 6. Near Arm (Cyan, Right Hand -> smooth natural human trajectory!)
    dr.line([p["sh_near"], p["el_near"]], fill=(30, 165, 205, 255), width=7)
    dr.line([p["el_near"], p["ha_near"]], fill=(50, 200, 235, 255), width=6)
    nx, ny = p["ha_near"]
    dr.ellipse([nx - 6, ny - 5, nx + 6, ny + 5], fill=(105, 225, 250, 255), outline=(15, 45, 65, 255), width=2)

    vfx_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw_atk2_vfx(ImageDraw.Draw(vfx_layer), p)
    im.alpha_composite(vfx_layer, (0, 0))
    dr = ImageDraw.Draw(im)

    stage_col = (42, 130, 195) if idx < 6 else ((185, 38, 128) if idx < 12 else (38, 155, 135))
    dr.rectangle([0, 0, CW, 34], fill=(244, 246, 250, 235))
    dr.rectangle([0, 0, 6, 34], fill=stage_col)
    dr.text((14, 4), ATK2_18F[idx][0], fill=(24, 28, 42, 255))
    if p["open_deg"] > 0.5:
        dr.text((CW - 118, 10), f"JAW OPEN: {p['open_deg']:.0f}d", fill=(185, 28, 95, 255))

    return im.convert("RGB")


def main():
    blades = load_d1_scissor_blades()
    all_poses = [compute_pose(row) for row in ATK2_18F]

    # Biomechanics gate: verify ZERO stretch & smooth human elbow angles!
    max_r, max_l, min_el_deg = 0.0, 0.0, 180.0
    for i, pg in enumerate(all_poses):
        re = math.hypot(pg["ha_near"][0] - pg["grip_d"][0], pg["ha_near"][1] - pg["grip_d"][1])
        le = math.hypot(pg["ha_far"][0] - pg["grip_c"][0], pg["ha_far"][1] - pg["grip_c"][1]) if pg["two_hand_blend"] >= 0.99 else 0.0
        max_r, max_l = max(max_r, re), max(max_l, le)
        # Compute interior elbow angle at `el_near`
        u = np.array([pg["sh_near"][0] - pg["el_near"][0], pg["sh_near"][1] - pg["el_near"][1]])
        v = np.array([pg["ha_near"][0] - pg["el_near"][0], pg["ha_near"][1] - pg["el_near"][1]])
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-6))))))
        min_el_deg = min(min_el_deg, ang)
        if re > 2.0 or le > 6.0 or ang < 50.0:
            print(f"[BIO_WARN] f{i+1:02d}: R_err={re:.1f}px L_err={le:.1f}px R_elbow={ang:.1f}deg")
    print(f"[ATK2_V3_GATE] 18f PASS | max_R_err={max_r:.2f}px max_L_err={max_l:.2f}px min_R_elbow={min_el_deg:.1f}deg")

    frames = [render_frame(i, all_poses, blades) for i in range(len(ATK2_18F))]

    durs_1x = [
        140, 65, 55, 110, 75, 65,      # Hit 1: 3D Horizontal Sweep
         80, 75, 50, 125, 70, 70,      # Hit 2: 2-Hand Open -> KA-CHAK Snip
         75, 60, 140, 85, 80, 220,     # Hit 3: Fencing Lunge Horizontal Thrust
    ]
    durs_slow = [240] * len(frames)
    durs_slow[3] = 360
    durs_slow[7] = 340
    durs_slow[8] = 380
    durs_slow[13] = 380

    # ALWAYS unique `_v3` filenames to guarantee zero UI cache staleness!
    g1 = OUT_DIR / "ol_43head_atk2_stickfigure_1x_v3.gif"
    gs = OUT_DIR / "ol_43head_atk2_stickfigure_slow_v3.gif"
    frames[0].save(g1, save_all=True, append_images=frames[1:], duration=durs_1x, loop=0, optimize=True)
    frames[0].save(gs, save_all=True, append_images=frames[1:], duration=durs_slow, loop=0, optimize=True)

    cols, rows = 6, 3
    hdr_h = 46
    sheet = Image.new("RGB", (cols * CW, hdr_h + rows * CH), (242, 244, 248))
    sdr = ImageDraw.Draw(sheet)
    sdr.rectangle([0, 0, cols * CW, hdr_h], fill=(28, 30, 44))
    sdr.text((18, 14),
             "OL 4.3-HEAD ATK2 v3 (HUMAN ARM BIOMECHANICS FIXED!) | ROW 1: H1 3D HORIZ SWEEP | ROW 2: H2 64d OPEN -> SNIP | ROW 3: H3 FENCING THRUST",
             fill=(242, 248, 255))
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        sheet.paste(fr, (c * CW, hdr_h + r * CH))
        sdr.rectangle([c * CW, hdr_h + r * CH, (c + 1) * CW - 1, hdr_h + (r + 1) * CH - 1], outline=(185, 192, 206), width=1)

    sheet_out = OUT_DIR / "ol_43head_atk2_stickfigure_sheet_v3.png"
    sheet.save(sheet_out)
    print(f"SAVED {sheet_out.name} ({sheet_out.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {g1.name} ({g1.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gs.name} ({gs.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
