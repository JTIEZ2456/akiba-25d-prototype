"""
OL 4.3-Head — Step 12A (v1): Jump Animation Action Analysis & Stick-Figure + Real 3D D1 Scissors (10f)
Directly translates the 6-keyframe jump mechanics reference (`1帧 -> 6帧 -> 7帧 -> 11帧 -> 16帧 -> 22帧`)
into Akiba 2.5D 3/4 side-scrolling view for OL 4.3-Head (plus crisp 2-frame Landing Squash & Recover):
  - f01 [Ref 1帧]  READY STANCE:     Grounded neutral STAY posture
  - f02 [Ref 6帧]  ANTICIPATION:     Deep squash crouch, torso forward +24d, L-arm swung wide back, D1 scissors coiled low
  - f03 [Ref 7帧]  PUSH-OFF LAUNCH:  Asymmetric takeoff! Rear leg straight on tiptoe pushing floor, Front lead knee drives HIGH UP!
  - f04 [Ref 11帧] RISING STRETCH:   Airborne ascent! Lead knee high-tucked, trailing push-off leg straight down (pointed toe), hair/coat stream DOWN
  - f05 [11->16帧] RISING DECEL:     Trailing leg bends up to catch lead knee, L-arm rising wide, hair starting to float
  - f06 [Ref 16帧] APEX HANG-TIME:   Zero-G peak! Both knees tucked (staggered), L-arm lifted high-wide, hair & white coat float buoyantly!
  - f07 [16->22帧] TURNOVER FALL:    Peak -> descent! Lead leg begins extending down, hair & coat whip UPWARD
  - f08 [Ref 22帧] DESCENT REACH:    EXACT 22帧 leg switch! Front landing leg straight down reaching for ground, rear leg softly bent behind, arms wide-up, hair/coat billow UP!
  - f09 [LAND]     TOUCHDOWN SQUASH: Cushioned landing impact on flat stilettos + floor dust ring, coat/hair settle down
  - f10 [RECOVER]  RISE TO STAY:     Elastic recovery back upright to STAY!

Outputs brand-new `_v1` uncached sheet + 1x & slow parabola GIFs (with shrinking ground shadow matching Akiba 2.5D physics!).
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
CW, CH    = 360, 400
GROUND_Y  = 362.0
CX        = 175.0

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
FARM_L  = 27.2
COAT_L  = 64.0
SC_LEN  = 168.0
OBJ_M_TO_PX = SC_LEN / 1.517

LOCAL_GRIP_D = np.array([-0.114, +0.011, -0.471], dtype=np.float32)  # Right Hand (Cyan)
LOCAL_TIP    = np.array([+0.000,  0.000, +0.850], dtype=np.float32)
CAM_PERSP_DIST = 520.0
HIP_Y_STAY = GROUND_Y - FOOT_H - math.sqrt((THIGH_L + SHIN_L - 1.5) ** 2 - 24.0 ** 2)

# 10-Frame OL Jump Keyframe Table (direct hip-relative ankle targets when airborne so asymmetric leg poses are 100% explicit!)
# (label,
#  world_jump_lift,           # Visual jump parabola height above ground (px) for sheet/GIF preview!
#  hip_dx, hip_drop, torso_lean_deg, head_tilt_deg,
#  airborne,                  # False=feet relative to ground, True=ankles relative to HIP!
#  rear_an_x, rear_an_y, rear_toe_mode,    # mode: "flat" | "tiptoe" | "point_down"
#  front_an_x, front_an_y, front_toe_mode, # mode: "flat" | "tiptoe" | "point_down"
#  handD_sh_x, handD_sh_y,    # Blue Right Hand (weapon hand) relative to Near Shoulder
#  blade_deg, yaw_deg, axial_twist_deg,
#  off_rx, off_ry,            # Amber Left Hand (free balance arm) relative to Far Shoulder
#  sc_behind, hair_deg, coat_deg, fx)
JUMP_10F = [
    ("f01 [Ref 1f] READY STANCE\nGrounded STAY | Balanced",
       0.0,   0.0,  0.0,   0.0,   0.0,  False,
     -24.0,   0.0, "flat",   +26.0,   0.0, "flat",
     -20.0, +36.0,  +49.0,    0.0,   0.0,   +26.0, +34.0,  True,  -10.0,  -8.0, None),

    ("f02 [Ref 6f] ANTICIPATION!\nDeep Squash | Arms Swing Back",
       0.0,  -4.0, 26.0, +22.0,  +2.0,  False,
     -32.0,   0.0, "flat",   +26.0,   0.0, "flat",
     -32.0, +26.0,  +32.0,  -10.0, +10.0,   -44.0,  -6.0,  True,  -28.0, -34.0, "squash"),

    ("f03 [Ref 7f] PUSH-OFF LAUNCH!\nRear Tiptoe Push | Front Knee UP!",
      10.0,  +4.0, -4.0, +10.0,  -4.0,  True,
     -22.0, +64.0, "tiptoe",  +6.0, +30.0, "point_down",
     -18.0, +34.0,  +26.0,   -8.0, +10.0,   +34.0,  +8.0,  True,  -44.0, -42.0, "launch"),

    ("f04 [Ref 11f] RISING STRETCH!\nLead Knee High | Trail Leg Long!",
      48.0,  +4.0, -6.0,  +6.0,  -4.0,  True,
     -14.0, +65.0, "point_down", +14.0, +24.0, "point_down",
     -20.0, +30.0,  +38.0,   -6.0,  +8.0,   +36.0, -14.0,  True,  -62.0, -56.0, "rise"),

    ("f05 [11->16f] RISING DECEL\nTrail Knee Bends | L-Arm Lifts",
      74.0,  +2.0, -4.0,  +4.0,  -2.0,  True,
     -24.0, +46.0, "point_down", +18.0, +26.0, "point_down",
     -24.0, +22.0,  +48.0,   -4.0,  +6.0,   +36.0, -26.0,  True,  -36.0, -32.0, None),

    ("f06 [Ref 16f] APEX HANG-TIME!\nBoth Knees Tuck | Arms Wide UP!",
      86.0,   0.0, -2.0,  +2.0,   0.0,  True,
     -24.0, +38.0, "point_down", +18.0, +30.0, "point_down",
     -28.0, +16.0,  +54.0,    0.0,  +6.0,   +34.0, -34.0,  True,  +14.0, +12.0, "apex"),

    ("f07 [16->22f] FALL TURNOVER\nFront Leg Reaches | Hair Whips UP",
      72.0,   0.0, -2.0,  +4.0,  +4.0,  True,
     -24.0, +42.0, "point_down", +18.0, +52.0, "point_down",
     -28.0, +18.0,  +46.0,    0.0,  +8.0,   +38.0, -24.0,  True,  +42.0, +38.0, None),

    ("f08 [Ref 22f] DESCENT REACH!\nLeg Switch! Front Straight Down!",
      36.0,   0.0, -2.0,  +6.0,  +6.0,  True,
     -24.0, +46.0, "point_down", +14.0, +65.0, "point_down",
     -28.0, +16.0,  +40.0,    0.0, +10.0,   +40.0, -22.0,  True,  +60.0, +54.0, "fall"),

    ("f09 [LAND] TOUCHDOWN SQUASH!\nDeep Cushion | Coat & Hair Settle",
       0.0,  +2.0, 26.0, +20.0,  +6.0,  False,
     -30.0,   0.0, "flat",   +28.0,   0.0, "flat",
     -28.0, +28.0,  +22.0,   -6.0, +10.0,   +30.0, +22.0,  True,  +10.0,  +6.0, "land"),

    ("f10 [RECOVER] RISE TO STAY\nSmooth Elastic Stand-Up",
       0.0,   0.0,  8.0,  +6.0,  +2.0,  False,
     -25.0,   0.0, "flat",   +27.0,   0.0, "flat",
     -22.0, +34.0,  +44.0,    0.0,  +4.0,   +28.0, +32.0,  True,   -8.0,  -6.0, None),
]

JUMP_DURS_MS = [55, 75, 65, 80, 75, 110, 75, 85, 85, 65]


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


def make_weapon_rot_matrix(blade_deg: float, yaw_deg: float, axial_twist_deg: float) -> np.ndarray:
    return rot_z(yaw_deg) @ rot_y(90.0 - blade_deg) @ rot_z(axial_twist_deg)


def binary_dilate_1(mask: np.ndarray) -> np.ndarray:
    p = np.pad(mask, 1, mode="constant", constant_values=False)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def render_d1_scissors(blades: dict, R_root: np.ndarray, piv_screen: tuple, cw: int, ch: int) -> Image.Image:
    V_all, T_all, C_all = [], [], []
    v_off = 0
    for letter, y_off in (("D", -0.008), ("C", +0.008)):
        b = blades[letter]
        v_loc = b["verts"].copy()
        v_loc[:, 1] += y_off
        V_all.append((v_loc @ R_root.T) * OBJ_M_TO_PX)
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

    k_tris, k_cols, k_norm = tris[keep], cols[keep], normals[keep]
    k_depth = (V[k_tris[:, 0], 1] + V[k_tris[:, 1], 1] + V[k_tris[:, 2], 1]) / 3.0
    light_dir = np.array([0.46, -0.74, 0.49], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)
    ndotl = np.clip(np.sum(k_norm * light_dir[None, :], axis=1), -1.0, 1.0)
    shaded = np.clip(k_cols * (0.64 + 0.46 * np.clip(ndotl, 0.0, 1.0))[:, None] +
                     (np.power(np.clip(ndotl, 0.0, 1.0), 8.0) * 44.0)[:, None], 0, 255).astype(np.uint8)

    order = np.argsort(-k_depth)
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    for idx_i in order:
        i0, i1, i2 = k_tris[idx_i]
        c = shaded[idx_i]
        dr.polygon([(float(sx[i0]), float(sy[i0])), (float(sx[i1]), float(sy[i1])), (float(sx[i2]), float(sy[i2]))],
                   fill=(int(c[0]), int(c[1]), int(c[2]), 255))
    px0, py0 = piv_screen
    dr.ellipse([px0 - 5, py0 - 5, px0 + 5, py0 + 5], fill=(28, 34, 46, 255), outline=(72, 240, 255, 255), width=2)
    arr = np.array(layer)
    alpha = arr[..., 3] > 128
    arr[binary_dilate_1(alpha) & (~alpha)] = [24, 20, 38, 255]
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


def draw_stiletto_foot(dr, ankle, col, mode="flat"):
    ax, ay = ankle
    if mode == "flat":
        fy = ay + FOOT_H
        pts = [(ax - 5, fy), (ax + FOOT_L, fy), (ax + FOOT_L - 3, ay + 3), (ax - 4, ay + 2)]
        dr.polygon(pts, fill=col, outline=(28, 22, 38))
        dr.line([(ax - 4, ay + 4), (ax - 5, fy)], fill=(28, 22, 38), width=2)
    elif mode == "tiptoe":
        # Heel lifted high, toe tip pushing off ground!
        pts = [(ax - 6, ay + 2), (ax + 11, ay + 14), (ax + 14, ay + 12), (ax + 2, ay)]
        dr.polygon(pts, fill=col, outline=(28, 22, 38))
    else:
        # "point_down": graceful airborne pointed stiletto toe!
        pts = [(ax - 4, ay + 1), (ax + 9, ay + 15), (ax + 12, ay + 12), (ax + 3, ay - 1)]
        dr.polygon(pts, fill=col, outline=(28, 22, 38))


def draw_frame(row, blades, idx):
    (label, jump_lift, hip_dx, hip_drop, lean_deg, head_tilt, airborne,
     r_ax, r_ay, r_mode, f_ax, f_ay, f_mode,
     handD_sh_x, handD_sh_y, blade_deg, yaw_deg, twist_deg,
     off_rx, off_ry, sc_behind, hair_deg, coat_deg, fx) = row

    img = Image.new("RGBA", (CW, CH), (*STUDIO_BG, 255))
    dr = ImageDraw.Draw(img, "RGBA")

    # Ground line, stay head-height ref line, and dynamic shrinking jump shadow!
    dr.line([(0, GROUND_Y), (CW, GROUND_Y)], fill=(65, 175, 95, 255), width=2)
    stay_crown_y = HIP_Y_STAY - TORSO_L - NECK_L - HEAD_RY * 1.85
    dr.line([(0, stay_crown_y), (CW, stay_crown_y)], fill=(230, 125, 170, 140), width=1)
    dr.line([(CX, 34), (CX, GROUND_Y)], fill=(195, 200, 210, 160), width=1)

    sh_sc = max(0.38, 1.0 - jump_lift / 160.0)
    sh_rx = 34.0 * sh_sc
    sh_ry = 6.5 * sh_sc
    dr.ellipse([CX + hip_dx - sh_rx, GROUND_Y - sh_ry * 0.5, CX + hip_dx + sh_rx, GROUND_Y + sh_ry * 0.7],
               fill=(90, 95, 112, int(115 * sh_sc)))

    # Motion arc / dust cue
    if fx == "launch":
        dr.ellipse([CX - 34, GROUND_Y - 5, CX + 34, GROUND_Y + 6], outline=(80, 215, 255, 200), width=2)
        for dx_a in (-18, 0, +18):
            dr.line([(CX + dx_a, GROUND_Y - 2), (CX + dx_a, GROUND_Y - 22)], fill=(90, 220, 255, 160), width=2)
    elif fx == "land":
        dr.ellipse([CX - 48, GROUND_Y - 7, CX + 48, GROUND_Y + 8], outline=(180, 120, 255, 220), width=3)
    elif fx == "rise":
        for dx_a in (-24, +24):
            dr.line([(CX + dx_a, GROUND_Y - jump_lift - 40), (CX + dx_a, GROUND_Y - jump_lift + 10)], fill=(90, 210, 255, 120), width=2)
    elif fx == "fall":
        for dx_a in (-26, +26):
            dr.line([(CX + dx_a, GROUND_Y - jump_lift - 135), (CX + dx_a, GROUND_Y - jump_lift - 75)], fill=(175, 120, 255, 130), width=2)
    elif fx == "apex":
        dr.arc([CX - 54, GROUND_Y - jump_lift - 185, CX + 54, GROUND_Y - jump_lift - 120], 200, 340, fill=(90, 220, 255, 175), width=2)

    hip = (CX + hip_dx, HIP_Y_STAY + hip_drop - jump_lift)
    lean_r = math.radians(lean_deg)
    shoulder = (hip[0] + TORSO_L * math.sin(lean_r), hip[1] - TORSO_L * math.cos(lean_r))
    neck_top = (shoulder[0] + NECK_L * math.sin(lean_r * 0.5), shoulder[1] - NECK_L * math.cos(lean_r * 0.5))
    head_r = math.radians(head_tilt)
    head_c = (neck_top[0] + HEAD_RY * 0.85 * math.sin(head_r), neck_top[1] - HEAD_RY * 0.85 * math.cos(head_r))

    hip_rear  = (hip[0] - 5.0, hip[1])
    hip_front = (hip[0] + 5.0, hip[1])
    if airborne:
        rear_tgt  = (hip_rear[0]  + r_ax, hip_rear[1]  + r_ay)
        front_tgt = (hip_front[0] + f_ax, hip_front[1] + f_ay)
    else:
        rear_tgt  = (CX + r_ax, GROUND_Y - FOOT_H)
        front_tgt = (CX + f_ax, GROUND_Y - FOOT_H)

    kn_rear,  an_rear  = solve_ik_2bone(hip_rear,  rear_tgt,  THIGH_L, SHIN_L, bend_sign=-1.0)
    kn_front, an_front = solve_ik_2bone(hip_front, front_tgt, THIGH_L, SHIN_L, bend_sign=-1.0)

    sh_near = (shoulder[0] - 4.0, shoulder[1] + 2.0)
    sh_far  = (shoulder[0] + 5.0, shoulder[1] + 2.0)
    grip_d  = (sh_near[0] + handD_sh_x, sh_near[1] + handD_sh_y)
    R_root  = make_weapon_rot_matrix(blade_deg, yaw_deg, twist_deg)
    gd_off  = (R_root @ LOCAL_GRIP_D) * OBJ_M_TO_PX
    persp_d = CAM_PERSP_DIST / (CAM_PERSP_DIST + float(gd_off[1]))
    piv     = (grip_d[0] - float(gd_off[0]) * persp_d, grip_d[1] + float(gd_off[2]) * persp_d)

    # Natural downward-hanging right elbow when arm holds weapon back behind hip (`bend_sign = -1.0` when handD_sh_x < 0)
    el_near, ha_near = solve_ik_2bone(sh_near, grip_d, UARM_L, FARM_L, bend_sign=(-1.0 if handD_sh_x < -4.0 else +1.0))
    off_tgt = (sh_far[0] + off_rx, sh_far[1] + off_ry)
    el_far,  ha_far  = solve_ik_2bone(sh_far, off_tgt, UARM_L, FARM_L, bend_sign=+1.0)

    # Flowing white lab coat & dark-violet hair indicators (reacting to upward/apex/downward air drag!)
    ca = math.radians(coat_deg)
    coat_tip = (hip[0] - COAT_L * math.cos(ca) * 0.72, hip[1] + COAT_L * math.sin(-ca) * 0.65 + 24.0 * math.cos(ca))
    coat_poly = [
        (shoulder[0] - 6, shoulder[1] + 8),
        (hip[0] - 8, hip[1] + 6),
        coat_tip,
        (coat_tip[0] + 18, coat_tip[1] + 8),
        (hip[0] + 4, hip[1] + 10),
    ]
    dr.polygon(coat_poly, fill=(250, 250, 255, 210), outline=(145, 130, 185, 220))

    ha = math.radians(hair_deg)
    hb_root = (head_c[0] - 8, head_c[1] + 4)
    hb_tip  = (hb_root[0] - 46.0 * math.cos(ha), hb_root[1] - 46.0 * math.sin(ha))
    dr.polygon([hb_root, (hb_root[0] - 6, hb_root[1] + 12), hb_tip, (hb_tip[0] + 6, hb_tip[1] - 10)],
               fill=(48, 34, 72, 235), outline=(138, 86, 215, 220))

    sc_img = render_d1_scissors(blades, R_root, piv, CW, CH)
    if sc_behind:
        img.alpha_composite(sc_img)

    # Far Left Arm (Amber) — clear free balance arm!
    dr.line([sh_far, el_far, ha_far], fill=(242, 165, 38, 255), width=6)
    dr.ellipse([el_far[0] - 4, el_far[1] - 4, el_far[0] + 4, el_far[1] + 4], fill=(255, 210, 95, 255), outline=(35, 25, 45))
    dr.ellipse([ha_far[0] - 5, ha_far[1] - 5, ha_far[0] + 5, ha_far[1] + 5], fill=(255, 196, 60, 255), outline=(35, 25, 45))

    # Rear Leg (Dark Plum) & Front/Lead Leg (Bright Violet-Brown) — distinct colors so asymmetric leg switch is 100% obvious!
    dr.line([hip_rear, kn_rear, an_rear], fill=(82, 58, 92, 255), width=7)
    dr.ellipse([kn_rear[0] - 4, kn_rear[1] - 4, kn_rear[0] + 4, kn_rear[1] + 4], fill=(120, 88, 132, 255))
    draw_stiletto_foot(dr, an_rear, (92, 62, 138, 255), r_mode)

    dr.line([hip_front, kn_front, an_front], fill=(122, 86, 138, 255), width=8)
    dr.ellipse([kn_front[0] - 4, kn_front[1] - 4, kn_front[0] + 4, kn_front[1] + 4], fill=(168, 122, 195, 255))
    draw_stiletto_foot(dr, an_front, (132, 92, 204, 255), f_mode)

    # Spine & Head (with clear facing eye!)
    dr.line([hip, shoulder, neck_top], fill=(38, 34, 58, 255), width=8)
    dr.ellipse([head_c[0] - HEAD_RX, head_c[1] - HEAD_RY, head_c[0] + HEAD_RX, head_c[1] + HEAD_RY],
               fill=(255, 232, 218, 255), outline=(38, 28, 56, 255), width=3)
    dr.pieslice([head_c[0] - HEAD_RX, head_c[1] - HEAD_RY, head_c[0] + HEAD_RX, head_c[1] + HEAD_RY],
                185, 355, fill=(46, 32, 68, 255))
    dr.ellipse([head_c[0] + 6, head_c[1] - 2, head_c[0] + 13, head_c[1] + 6], fill=(142, 76, 224, 255))

    if not sc_behind:
        img.alpha_composite(sc_img)

    # Near Right Arm (Cyan) — weapon hand!
    dr.line([sh_near, el_near, ha_near], fill=(34, 196, 236, 255), width=6)
    dr.ellipse([el_near[0] - 4, el_near[1] - 4, el_near[0] + 4, el_near[1] + 4], fill=(130, 235, 255, 255), outline=(25, 35, 50))
    dr.ellipse([ha_near[0] - 5, ha_near[1] - 5, ha_near[0] + 5, ha_near[1] + 5], fill=(55, 225, 255, 255), outline=(25, 35, 50))

    # Label badge
    dr.rectangle([0, 0, CW, 34], fill=(246, 248, 252, 235))
    dr.line([(0, 34), (CW, 34)], fill=(205, 210, 222, 255), width=1)
    lines = label.split("\n")
    dr.text((10, 4), lines[0], fill=(24, 30, 52, 255))
    if len(lines) > 1:
        dr.text((10, 18), lines[1], fill=(82, 92, 118, 255))
    dr.rectangle([0, 0, CW - 1, CH - 1], outline=(188, 194, 208, 255), width=1)
    return img


def main():
    blades = load_d1_scissor_blades()
    tiles = [draw_frame(row, blades, i) for i, row in enumerate(JUMP_10F)]

    # 5x2 Contact Sheet showing the full jump parabola across all 10 frames!
    cols, rows = 5, 2
    header = 34
    sheet = Image.new("RGB", (cols * CW, header + rows * CH), STUDIO_BG)
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, sheet.width, header], fill=(24, 26, 38))
    dr.text((12, 10), "OL 4.3-HEAD JUMP STICK-FIGURE v1 (REF 1f->6f->7f->11f->16f->22f->LAND) | CYAN=R-ARM AMBER=L-ARM VIOLET=LEAD LEG", fill=(238, 244, 255))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t.convert("RGB"), (c * CW, header + r * CH))

    p_sheet = OUT_DIR / "ol_43head_jump_stickfigure_sheet_v1.png"
    p_1x    = OUT_DIR / "ol_43head_jump_stickfigure_1x_v1.gif"
    p_slow  = OUT_DIR / "ol_43head_jump_stickfigure_slow_v1.gif"
    sheet.save(p_sheet)

    gif_imgs = [t.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=255) for t in tiles]
    gif_imgs[0].save(p_1x, save_all=True, append_images=gif_imgs[1:], duration=JUMP_DURS_MS, loop=0, disposal=2)
    gif_imgs[0].save(p_slow, save_all=True, append_images=gif_imgs[1:], duration=[int(d * 3.0) for d in JUMP_DURS_MS], loop=0, disposal=2)
    print(f"SAVED {p_sheet.name}, {p_1x.name}, {p_slow.name}")


if __name__ == "__main__":
    main()
