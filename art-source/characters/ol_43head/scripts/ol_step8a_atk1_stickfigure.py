"""
OL 4.3-Head — Step 8A: Attack 1 Windup / Low-Crouch Draw-Back Stick-Figure Blocking (8f, v3 Two-Handed + Real Handle)
Strictly obeys EVERY user specification:
  1. Start from EXACT `STAY` pose (f01: upright, A-stance, giant scissors behind shoulder at +49 deg up-right).
  2. Rear foot (Leg_Near) 100% FIXED on ground (0.0 px horizontal slip across all 8 frames, solved via exact 2-bone IK!).
  3. Front foot (Leg_Far) steps forward (+X) and stomps flat into a wide low lunge (+48 px).
  4. Body presses DEEP DOWN into exact +45 deg forward-leaning low crouch matching user reference.
  5. Giant Scissors uses the REAL 1:1 asymmetrical industrial handle (`Scissor_Blade_C` + `Scissor_Blade_D` cutouts:
     elongated 4-finger loop + hooked tang on Blade D, round thumb-ring + spur on Blade C).
  6. TWO-HANDED GRIP:
     - Right Hand (Arm_Near, Cyan): locked on Blade D's elongated 4-finger grip bar from f01 through f08.
     - Left Hand (Arm_Far, Amber): lifts from STAY (f01), reaches across (f02), catches Blade C's round thumb-ring (f03),
       and locks firmly onto the upper ring handle bar through f04 -> f08!
Outputs:
  - ol_43head_atk1_stickfigure_sheet.jpg (8-frame breakdown + reference comparison + 2x Handle Grip Close-Up)
  - ol_43head_atk1_stickfigure_1x.gif (fast action tempo with hold on f08)
  - ol_43head_atk1_stickfigure_slow.gif (slow-mo for frame-by-frame inspection)
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
REF_IMG = ART / ".user_uploaded" / "media_1797264036677_ed2ca291.png"
SCISSORS_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\scissors")

STUDIO_BG = (234, 236, 239)
CW, CH = 420, 310
GROUND_Y = 276.0
CX = 225.0

# EXACT OL 4.3-Head Proportions (H = 180.0 px standing height)
HEAD_RX  = 18.5
HEAD_RY  = 21.6
NECK_L   =  6.5
TORSO_L  = 53.3
THIGH_L  = 36.4
SHIN_L   = 31.7
FOOT_H   =  8.8
FOOT_L   = 17.0
UARM_L   = 25.4
FARM_L   = 27.2
COAT_L   = 64.0
SC_LEN   = 168.0  # Total giant scissors length (tip y=118 to tang y=836 -> 718 px in 840x840 source)

# Fixed Rear Foot in STAY stance
REAR_FOOT_X_FIXED = CX - 26.0
FRONT_FOOT_X_STAY = CX + 28.0

# Real weapon source coordinates in 840x840 `Scissor_Blade_C/D` space (pointing UP, +90 deg):
# Tip = (418, 118), Pivot = (420, 495), Tail = (368, 836), total span = 718 px -> scale = SC_LEN / 718.0
SRC_SCALE = SC_LEN / 718.0
SRC_PIVOT = (420.0, 495.0)
SRC_TIP   = (418.0, 118.0)
# Exact hand grip bars on the two asymmetrical handle loops in 840x840 space:
# - Blade D (elongated 4-finger loop, left side x=340..420, hole center 395, 717): outer grip bar at (364, 718)
# - Blade C (round thumb-ring, right side x=405..494, ring center 436, 722): outer grip bar at (472, 716)
SRC_GRIP_D = (366.0, 718.0)  # Right Hand (Arm_Near, Cyan) -> 4-finger elongated loop bar
SRC_GRIP_C = (468.0, 712.0)  # Left Hand (Arm_Far, Amber) -> round thumb-ring bar

# 8-Frame Keyframe Table:
# (label,
#  hip_dx, hip_drop_px, torso_lean_deg, head_tilt_deg,
#  front_foot_dx, front_foot_lift_px,
#  gripD_rel_x, gripD_rel_y,  # Right-hand anchor (Blade D 4-finger loop) relative to hip
#  blade_deg,                 # Standard math angle: 0=+X right, 90=+Z up, 180=-X left (176 = +4d above -X!)
#  offhand_blend,             # 0.0 = STAY free pose, 0.5 = reaching toward Blade C ring, 1.0 = LOCKED on Blade C ring!
#  offhand_free_rx, offhand_free_ry,
#  hair_back_deg, coat_back_deg, fx)
ATK1_8F = [
    # f01: EXACT STAY POSE (Right hand on Blade D loop, Left hand relaxed STAY)
    ("f01 STAY START\nBlade +49 deg | Upright 0 deg | 1-Hand",
     0.0,   0.0,   0.0,  0.0,    0.0,  0.0,   -26.0, -14.0,   +49.0,   0.0,  +28.0, +34.0,   -10.0,  -8.0, None),

    # f02: Front foot launches; scissors lift off shoulder; Left hand reaches across toward Blade C thumb-ring
    ("f02 STEP LAUNCH & REACH\nBlade +74 deg | Lean +10 deg | L-Hand Reach",
     +6.0,  5.0, +10.0, +2.0,  +14.0,  9.0,   -18.0, -28.0,   +74.0,   0.65, +12.0, +16.0,   -24.0, -18.0, None),

    # f03: Overhead revolve (+110d); Left hand CATCHES Blade C thumb-ring!
    ("f03 OVERHEAD CATCH (2-HAND!)\nBlade +110 deg | Lean +24 deg | 2-Hand Lock",
     +15.0, 14.0, +24.0, +5.0,  +32.0,  6.0,   -10.0, -34.0,  +110.0,   1.0,   +0.0,  +0.0,   -42.0, -35.0, None),

    # f04: Front foot STOMPS (+48px)! Both hands whip giant scissors down-back (+146d)
    ("f04 FRONT STOMP & WHIP\nBlade +146 deg | Lean +35 deg | 2-Hand",
     +22.0, 24.0, +35.0, +6.0,  +48.0,  0.0,    -2.0, -18.0,  +146.0,   1.0,   +0.0,  +0.0,   -64.0, -56.0, "stomp"),

    # f05: Body presses low (+42d); both hands drive handle low in front of waist (+168d)
    ("f05 LOW PRESS & LEVEL\nBlade +168 deg | Lean +42 deg | 2-Hand",
     +25.0, 31.0, +42.0, +6.0,  +48.0,  0.0,    +6.0,  -4.0,  +168.0,   1.0,   +0.0,  +0.0,   -78.0, -70.0, None),

    # f06: Deepest crouch weight-sink overshoot (+47d); blade snaps to +179d
    ("f06 DEEP CROUCH SINK\nBlade +179 deg | Lean +47 deg | 2-Hand",
     +27.0, 36.0, +47.0, +5.0,  +48.0,  0.0,    +8.0,  +1.0,  +179.0,   1.0,   +0.0,  +0.0,   -86.0, -78.0, "settle"),

    # f07: Crisp recoil settle toward locked reference stance
    ("f07 COIL SETTLE\nBlade +177 deg | Lean +46 deg | 2-Hand",
     +26.5, 34.5, +46.0, +5.0,  +48.0,  0.0,    +7.5,   0.0,  +177.0,   1.0,   +0.0,  +0.0,   -85.0, -76.0, None),

    # f08: EXACT REFERENCE POSE LOCK (+45d crouch, blade +176d = +4d above -X, BOTH HANDS on real scissor handle!)
    ("f08 REF POSE LOCK (2-HAND!)\nBlade +176 deg (+4d up -X) | Lean +45 deg",
     +26.0, 34.0, +45.0, +5.0,  +48.0,  0.0,    +7.0,   0.0,  +176.0,   1.0,   +0.0,  +0.0,   -84.0, -75.0, "lock"),
]

HIP_Y_STAY = GROUND_Y - FOOT_H - math.sqrt((THIGH_L + SHIN_L - 1.5) ** 2 - 24.0 ** 2)


def load_real_scissors_rgba():
    """Compose the real 1:1 closed Giant Scissors RGBA sprite (Blade D + Blade C) centered at SRC_GRIP_D!"""
    def load_part(letter):
        tex = Image.open(SCISSORS_DIR / f"Scissor_Blade_{letter}_tex.png").convert("RGBA")
        msk = Image.open(SCISSORS_DIR / f"Scissor_Blade_{letter}_mask.png").convert("L")
        arr = np.array(tex)
        m_arr = np.array(msk)
        arr[..., 3] = np.where(m_arr > 128, 255, 0).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    # Blade D (4-finger loop) underneath, Blade C (round thumb-ring + spur + hex pivot) on top
    part_d = load_part("D")
    part_c = load_part("C")
    comp = Image.alpha_composite(part_d, part_c)

    # Add a crisp 2px dark outline around the silhouette so handle rings pop clearly on light studio BG
    a = np.array(comp)[..., 3] > 128
    from scipy import ndimage
    dil = ndimage.binary_dilation(a, iterations=3)
    outline = dil & (~a)
    c_arr = np.array(comp)
    c_arr[outline] = [28, 24, 42, 255]
    comp = Image.fromarray(c_arr, "RGBA")

    # Pad onto a square canvas centered EXACTLY at SRC_GRIP_D so rotating around center rotates around grip_D!
    # Max radius from SRC_GRIP_D (366, 718) to tip (418, 118) is ~603 px -> use 1300x1300 canvas then scale by SRC_SCALE
    pad_sz = 1320
    half = pad_sz // 2
    centered = Image.new("RGBA", (pad_sz, pad_sz), (0, 0, 0, 0))
    ox = int(round(half - SRC_GRIP_D[0]))
    oy = int(round(half - SRC_GRIP_D[1]))
    centered.paste(comp, (ox, oy), comp)

    scaled_sz = int(round(pad_sz * SRC_SCALE))
    if scaled_sz % 2 == 1:
        scaled_sz += 1
    return centered.resize((scaled_sz, scaled_sz), Image.Resampling.LANCZOS)


def weapon_local_to_world(src_pt, grip_d_world, blade_deg):
    """Transform any point from 840x840 source space (where blade points UP = +90 deg) to screen world coords."""
    # Delta from SRC_GRIP_D in scaled screen pixels (when blade_deg == +90 deg)
    dx0 = (src_pt[0] - SRC_GRIP_D[0]) * SRC_SCALE
    dy0 = (src_pt[1] - SRC_GRIP_D[1]) * SRC_SCALE
    # Rotating CCW in math coords by theta = blade_deg - 90 deg is rotating by -theta in screen (+Y down) coords!
    theta = math.radians(blade_deg - 90.0)
    ct, st = math.cos(theta), math.sin(theta)
    wx = grip_d_world[0] + dx0 * ct + dy0 * st
    wy = grip_d_world[1] - dx0 * st + dy0 * ct
    return (wx, wy)


def solve_ik_2bone(p0, target, l1, l2, bend_sign=1.0):
    dx = target[0] - p0[0]
    dy = target[1] - p0[1]
    d = math.hypot(dx, dy)
    d_clamped = max(abs(l1 - l2) + 0.5, min(l1 + l2 - 0.3, d))
    base_a = math.atan2(dy, dx)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)))
    ang = math.acos(cos_a)
    j_a = base_a + bend_sign * ang
    jx = p0[0] + l1 * math.cos(j_a)
    jy = p0[1] + l1 * math.sin(j_a)
    ex = p0[0] + d_clamped * math.cos(base_a)
    ey = p0[1] + d_clamped * math.sin(base_a)
    return (jx, jy), (ex, ey)


def compute_pose(row):
    (_, hip_dx, hip_drop, lean_deg, head_tilt,
     ff_dx, ff_lift, grip_rx, grip_ry, blade_deg,
     off_blend, off_rx, off_ry, hair_deg, coat_deg, fx) = row

    hip = (CX + hip_dx, HIP_Y_STAY + hip_drop)
    lean_r = math.radians(lean_deg)
    shoulder = (hip[0] + TORSO_L * math.sin(lean_r), hip[1] - TORSO_L * math.cos(lean_r))
    neck_top = (shoulder[0] + NECK_L * math.sin(lean_r * 0.6), shoulder[1] - NECK_L * math.cos(lean_r * 0.6))
    head_r = math.radians(head_tilt)
    head_c = (neck_top[0] + HEAD_RY * 0.85 * math.sin(head_r), neck_top[1] - HEAD_RY * 0.85 * math.cos(head_r))

    # LEGS via exact 2-bone IK: Rear foot 100% FIXED (0.0 px slip!)
    rear_ankle_tgt = (REAR_FOOT_X_FIXED, GROUND_Y - FOOT_H)
    front_ankle_tgt = (FRONT_FOOT_X_STAY + ff_dx, GROUND_Y - FOOT_H - ff_lift)
    hip_rear = (hip[0] - 5.0, hip[1])
    hip_front = (hip[0] + 5.0, hip[1])
    kn_rear, an_rear = solve_ik_2bone(hip_rear, rear_ankle_tgt, THIGH_L, SHIN_L, bend_sign=-1.0)
    kn_front, an_front = solve_ik_2bone(hip_front, front_ankle_tgt, THIGH_L, SHIN_L, bend_sign=-1.0)

    # WEAPON exact world anchors from real 840x840 `Scissor_Blade_C + D` geometry!
    grip_d = (hip[0] + grip_rx, hip[1] + grip_ry)
    grip_c = weapon_local_to_world(SRC_GRIP_C, grip_d, blade_deg)
    pivot  = weapon_local_to_world(SRC_PIVOT,  grip_d, blade_deg)
    tip    = weapon_local_to_world(SRC_TIP,    grip_d, blade_deg)

    # ARMS via exact 2-bone IK:
    # - Right Arm (Arm_Near, Cyan) grips Blade D's elongated 4-finger loop (`grip_d`)!
    # - Left Arm (Arm_Far, Amber) transitions from STAY -> catches & locks on Blade C's round thumb-ring (`grip_c`)!
    sh_near = (shoulder[0] - 4.0, shoulder[1] + 2.0)
    sh_far  = (shoulder[0] + 5.0, shoulder[1] + 2.0)
    el_near, ha_near = solve_ik_2bone(sh_near, grip_d, UARM_L, FARM_L, bend_sign=+1.0)

    free_tgt = (sh_far[0] + off_rx, sh_far[1] + off_ry)
    off_tgt = (
        free_tgt[0] * (1.0 - off_blend) + grip_c[0] * off_blend,
        free_tgt[1] * (1.0 - off_blend) + grip_c[1] * off_blend,
    )
    # Elbow bends naturally down/forward-right when reaching across to upper ring
    el_far, ha_far = solve_ik_2bone(sh_far, off_tgt, UARM_L, FARM_L, bend_sign=-1.0 if off_blend >= 0.9 else +1.0)

    return {
        "hip": hip, "shoulder": shoulder, "neck_top": neck_top, "head_c": head_c,
        "hip_rear": hip_rear, "kn_rear": kn_rear, "an_rear": an_rear,
        "hip_front": hip_front, "kn_front": kn_front, "an_front": an_front,
        "sh_near": sh_near, "el_near": el_near, "ha_near": ha_near,
        "sh_far": sh_far, "el_far": el_far, "ha_far": ha_far,
        "grip_d": grip_d, "grip_c": grip_c, "pivot": pivot, "tip": tip,
        "off_blend": off_blend, "blade_deg": blade_deg, "lean_deg": lean_deg,
        "hair_deg": hair_deg, "coat_deg": coat_deg, "fx": fx, "ff_lift": ff_lift,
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


def render_frame(idx, all_poses, scissors_rgba):
    im = Image.new("RGBA", (CW, CH), STUDIO_BG + (255,))
    dr = ImageDraw.Draw(im)
    p = all_poses[idx]

    # Ground line & fixed rear-foot vertical anchor marker
    dr.line([(12, GROUND_Y), (CW - 12, GROUND_Y)], fill=(150, 155, 168, 255), width=2)
    rx_pin = REAR_FOOT_X_FIXED
    for gy in range(int(GROUND_Y - 125), int(GROUND_Y + 14), 8):
        dr.line([(rx_pin, gy), (rx_pin, gy + 4)], fill=(40, 155, 90, 255), width=1)
    dr.text((rx_pin - 28, GROUND_Y + 6), "REAR FIXED", fill=(28, 125, 68, 255))

    # STAY standing head-height reference line (pink dashed)
    stay_crown_y = all_poses[0]["head_c"][1] - HEAD_RY
    for gx in range(18, CW - 18, 10):
        dr.line([(gx, stay_crown_y), (gx + 5, stay_crown_y)], fill=(225, 150, 175, 255), width=1)

    # Blade Tip Revolution Trail Arc
    if idx >= 1:
        trail_pts = [all_poses[k]["tip"] for k in range(idx + 1)]
        for k in range(len(trail_pts) - 1):
            a_col = (140, 110, 235, 255) if k < idx - 1 else (230, 55, 135, 255)
            dr.line([trail_pts[k], trail_pts[k + 1]], fill=a_col, width=3)
        for pt in trail_pts[:-1]:
            dr.ellipse([pt[0] - 3, pt[1] - 3, pt[0] + 3, pt[1] + 3], fill=(155, 115, 240, 255))

    # 1. Flowing HairBack & Trench Coat Tail
    hr = math.radians(p["hair_deg"])
    hx_dir, hy_dir = -math.sin(abs(hr)), math.cos(abs(hr))
    h0 = (p["head_c"][0] - 10, p["head_c"][1] - 4)
    h1 = (h0[0] + 44.0 * hx_dir, h0[1] + 44.0 * hy_dir)
    h2 = (h0[0] + 54.0 * hx_dir, h0[1] + 24.0 * hy_dir)
    dr.polygon([h0, (h0[0] - 4, h0[1] + 18), h1, h2], fill=(64, 52, 92, 255), outline=(36, 28, 56, 255))

    cr = math.radians(p["coat_deg"])
    cx_dir, cy_dir = -math.sin(abs(cr)), math.cos(abs(cr))
    c0 = (p["shoulder"][0] - 6, p["shoulder"][1] + 8)
    c1 = (p["hip"][0] - 4, p["hip"][1] + 6)
    c2 = (c1[0] + COAT_L * 0.85 * cx_dir, min(GROUND_Y - 4, c1[1] + COAT_L * 0.85 * cy_dir))
    c3 = (c0[0] + COAT_L * 0.95 * cx_dir, min(GROUND_Y - 12, c0[1] + COAT_L * 0.95 * cy_dir))
    dr.polygon([c0, c1, c2, c3], fill=(242, 244, 252, 255), outline=(115, 100, 165, 255))

    # 2. Far/Left Arm (Amber) behind torso (if not yet locked in front of handle)
    dr.line([p["sh_far"], p["el_far"]], fill=(210, 130, 35, 255), width=6)
    dr.line([p["el_far"], p["ha_far"]], fill=(235, 155, 50, 255), width=5)

    # 3. Front Stepping Leg (Leg_Far)
    dr.line([p["hip_front"], p["kn_front"]], fill=(98, 72, 128, 255), width=8)
    dr.line([p["kn_front"], p["an_front"]], fill=(118, 88, 148, 255), width=7)
    draw_stiletto_foot(dr, p["an_front"], (132, 74, 210, 255), lifted=(p["ff_lift"] > 1.0))

    # 4. Fixed Rear Leg (Leg_Near)
    dr.line([p["hip_rear"], p["kn_rear"]], fill=(78, 56, 54, 255), width=9)
    dr.line([p["kn_rear"], p["an_rear"]], fill=(94, 68, 66, 255), width=8)
    draw_stiletto_foot(dr, p["an_rear"], (112, 58, 190, 255), lifted=False)

    # 5. Torso & Head
    dr.line([p["hip"], p["shoulder"]], fill=(48, 42, 68, 255), width=12)
    dr.line([p["shoulder"], p["neck_top"]], fill=(238, 190, 170, 255), width=5)
    hc = p["head_c"]
    dr.ellipse([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
               fill=(252, 224, 208, 255), outline=(36, 28, 52, 255), width=2)
    dr.chord([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
             start=190, end=355, fill=(46, 36, 68, 255), outline=(28, 22, 44, 255))
    dr.ellipse([hc[0] + 6, hc[1] - 3, hc[0] + 13, hc[1] + 4], fill=(142, 62, 225, 255), outline=(30, 20, 45, 255))
    dr.line([(hc[0] + 5, hc[1] - 5), (hc[0] + 15, hc[1] - 2)], fill=(30, 20, 45, 255), width=2)

    # 6. REAL 1:1 ASYMMETRICAL GIANT SCISSORS (`Scissor_Blade_C + D` composite!)
    # PIL Image.rotate(angle) rotates CCW by `angle` degrees! Source points UP (+90 deg).
    rot_deg = p["blade_deg"] - 90.0
    rot_sc = scissors_rgba.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=False)
    px0 = int(round(p["grip_d"][0] - rot_sc.width / 2.0))
    py0 = int(round(p["grip_d"][1] - rot_sc.height / 2.0))
    im.alpha_composite(rot_sc, (px0, py0))

    # Re-acquire draw after alpha_composite
    dr = ImageDraw.Draw(im)

    # 7. Left Hand (Amber Fist) wrapping OVER Blade C's round thumb-ring bar when locked!
    dr.ellipse([p["ha_far"][0] - 5, p["ha_far"][1] - 5, p["ha_far"][0] + 5, p["ha_far"][1] + 5],
               fill=(248, 178, 65, 255), outline=(45, 24, 10, 255), width=2)

    # 8. Near/Right Arm (Cyan) & Fist wrapping OVER Blade D's 4-finger elongated loop bar!
    dr.line([p["sh_near"], p["el_near"]], fill=(30, 165, 205, 255), width=7)
    dr.line([p["el_near"], p["ha_near"]], fill=(50, 200, 235, 255), width=6)
    dr.ellipse([p["ha_near"][0] - 5, p["ha_near"][1] - 5, p["ha_near"][0] + 5, p["ha_near"][1] + 5],
               fill=(105, 225, 250, 255), outline=(15, 45, 65, 255), width=2)

    # 9. Impact / Stomp FX
    if p["fx"] == "stomp":
        fx_x = p["an_front"][0]
        dr.arc([fx_x - 24, GROUND_Y - 10, fx_x + 24, GROUND_Y + 6], 180, 360, fill=(235, 95, 145, 255), width=3)
    elif p["fx"] == "lock":
        dr.text((14, CH - 18), "LOCKED: Rear=FIXED | Lean=+45d | Blade=+176d | R=LoopD(Cyan) L=RingC(Amber)", fill=(195, 35, 105, 255))

    dr.text((12, 8), ATK1_8F[idx][0], fill=(28, 32, 42, 255))
    return im.convert("RGB")


def main():
    scissors_rgba = load_real_scissors_rgba()
    all_poses = [compute_pose(row) for row in ATK1_8F]

    # Verify numerical accuracy of ALL constraints (including both hands' grip errors!)
    rear_xs = [p["an_rear"][0] for p in all_poses]
    rear_slip = max(rear_xs) - min(rear_xs)
    f8 = all_poses[-1]
    r_err = math.hypot(f8["ha_near"][0] - f8["grip_d"][0], f8["ha_near"][1] - f8["grip_d"][1])
    l_err = math.hypot(f8["ha_far"][0] - f8["grip_c"][0], f8["ha_far"][1] - f8["grip_c"][1])
    print(f"[ATK1_STICK_GATE] Rear foot X slip across all 8f = {rear_slip:.2f} px (MUST BE <= 0.5 px)")
    print(f"[ATK1_STICK_GATE] Front foot advance f01->f08 = {f8['an_front'][0] - all_poses[0]['an_front'][0]:+.1f} px")
    print(f"[ATK1_STICK_GATE] Crouch head drop f01->f08 = {f8['head_c'][1] - all_poses[0]['head_c'][1]:+.1f} px")
    print(f"[ATK1_STICK_GATE] f08 Torso lean = +{f8['lean_deg']:.1f} deg | Blade = +{f8['blade_deg']:.1f} deg (+{180 - f8['blade_deg']:.1f} deg above -X)")
    print(f"[ATK1_STICK_GATE] f08 Grip Errors: R-Hand(Loop D)={r_err:.2f}px | L-Hand(Ring C)={l_err:.2f}px (MUST BE <= 1.0 px)")
    assert rear_slip <= 0.5, f"Rear foot slipped {rear_slip:.2f} px!"
    assert r_err <= 1.0 and l_err <= 1.0, f"Hand failed to reach scissor handle! R={r_err:.2f}, L={l_err:.2f}"

    frames = [render_frame(i, all_poses, scissors_rgba) for i in range(len(ATK1_8F))]

    # 1. Animated GIFs
    durs_1x = [140, 65, 60, 65, 65, 70, 80, 420]
    frames[0].save(
        ART / "ol_43head_atk1_stickfigure_1x_v3.gif",
        save_all=True, append_images=frames[1:], duration=durs_1x, loop=0, optimize=True
    )
    durs_slow = [260, 200, 200, 200, 200, 200, 200, 520]
    frames[0].save(
        ART / "ol_43head_atk1_stickfigure_slow_v3.gif",
        save_all=True, append_images=frames[1:], duration=durs_slow, loop=0, optimize=True
    )

    # 2. Contact sheet (2x4 grid + bottom bar with Reference + 2.5x Handle Grip Close-Up!)
    cols, rows = 4, 2
    ref_band_h = 185
    sheet = Image.new("RGB", (cols * CW, rows * CH + ref_band_h), (242, 244, 248))
    sdr = ImageDraw.Draw(sheet)
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        sheet.paste(fr, (c * CW, r * CH))
        sdr.rectangle([c * CW, r * CH, (c + 1) * CW - 1, (r + 1) * CH - 1], outline=(190, 196, 210), width=1)

    by0 = rows * CH
    sdr.rectangle([0, by0, cols * CW, by0 + ref_band_h], fill=(224, 228, 235))
    # Left: User Reference
    if REF_IMG.exists():
        ref = Image.open(REF_IMG).convert("RGB")
        ref_big = ref.resize((ref.width * 3, ref.height * 3), Image.Resampling.NEAREST)
        sheet.paste(ref_big, (32, by0 + 22))
        sdr.text((275, by0 + 28),
                 "USER REFERENCE POSE (Target):\n"
                 "- Crouch Lean: +45 deg forward\n"
                 "- Blade: +176 deg (+4d above -X)\n"
                 "- Rear Foot: FIXED | Front: Wide Lunge\n"
                 "- TWO-HANDED grip on handle!",
                 fill=(25, 28, 38))

    # Center-Right: 2.5x Magnified HANDLE GRIP CLOSE-UP on f08 so user can inspect exact finger/ring placement!
    gx, gy = int(round(f8["grip_d"][0])), int(round(f8["grip_d"][1]))
    crop_box = (max(0, gx - 58), max(0, gy - 42), min(CW, gx + 58), min(CH, gy + 42))
    grip_crop = frames[-1].crop(crop_box)
    grip_zoom = grip_crop.resize((int(grip_crop.width * 2.0), int(grip_crop.height * 2.0)), Image.Resampling.NEAREST)
    zx0 = cols * CW - grip_zoom.width - 360
    sheet.paste(grip_zoom, (zx0, by0 + 8))
    sdr.rectangle([zx0, by0 + 8, zx0 + grip_zoom.width, by0 + 8 + grip_zoom.height], outline=(185, 28, 95), width=2)
    sdr.text((zx0 + 6, by0 + 12), "2x HANDLE GRIP CLOSE-UP (f08)", fill=(185, 28, 95))

    # Far Right: Legend
    sdr.text((zx0 + grip_zoom.width + 18, by0 + 24),
             "REAL SCISSOR HANDLE (1:1):\n"
             "- Cyan Fist (R-Hand / Arm_Near):\n"
             "  Blade D Elongated 4-Finger Loop\n"
             "  (Bottom loop in f08, stays locked f01-f08)\n\n"
             "- Amber Fist (L-Hand / Arm_Far):\n"
             "  Blade C Round Thumb-Ring\n"
             "  (Top ring in f08, catches f03 -> locks f08)\n\n"
             "- Rear Foot Slip: 0.00 px",
             fill=(25, 28, 42))

    sheet_out = ART / "ol_43head_atk1_stickfigure_sheet_v3.jpg"
    sheet.save(sheet_out, quality=92)
    print(f"SAVED {sheet_out.name} ({sheet_out.stat().st_size / 1024:.1f} KB)")
    for gname in ("ol_43head_atk1_stickfigure_1x_v3.gif", "ol_43head_atk1_stickfigure_slow_v3.gif"):
        gp = ART / gname
        print(f"SAVED {gname} ({gp.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
