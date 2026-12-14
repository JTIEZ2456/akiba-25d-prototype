"""
OL 4.3-Head — Step 9A: Attack 1 Slash Combo Stick-Figure Blocking (12f, v1)
Seamlessly continues from approved Attack 1 Windup v7 (`f08`: +45d crouch, +202d low-slung blade)
and matches ALL 3 reference key poses & red motion arcs (`media_1797266934291_0510991c.png`) 1:1:
  - f01: Exact Attack 1 Windup v7 f08 (+45d crouch, blade +202d, 2-hand grip on real scissor handle).
  - f02..f04 (POSE A — Rising Uppercut Slash): Sweeps CCW upward into tall upright lunge (+12d lean),
    Right arm high overhead driving real giant scissors at +36 deg up-right, Left arm counter-balanced back-down!
  - f05..f08 (POSE B — Ultra-Low Ground-Skimming Cleave): Sweeps CW straight down into +78d ultra-low crouch,
    rear knee dropped low, front shin 90 deg vertical, arm plunged straight down, blade skimming +2 deg horizontal!
  - f09..f12 (POSE C — Long Diagonal Low Thrust Finish): Rear leg 100% straight diagonal push-off,
    torso +64d long forward lunge, Left arm thrown up-back behind shoulder, blade plunged forward-down at -22 deg!
Uses the REAL 1:1 `Scissor_Blade_C + D` asymmetrical handle sprite on all 12 frames!
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
REF_IMG = ART / ".user_uploaded" / "media_1797266934291_0510991c.png"
SCISSORS_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\scissors")

STUDIO_BG = (234, 236, 239)
CW, CH = 430, 320
GROUND_Y = 282.0
CX = 175.0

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

SRC_SCALE  = SC_LEN / 718.0
SRC_PIVOT  = (420.0, 495.0)
SRC_TIP    = (418.0, 118.0)
SRC_GRIP_D = (366.0, 718.0)  # Right Hand: Blade D elongated 4-finger outer bar
SRC_GRIP_C = (468.0, 712.0)  # Left Hand:  Blade C round thumb-ring outer bar

HIP_Y_STAY = GROUND_Y - FOOT_H - math.sqrt((THIGH_L + SHIN_L - 1.5) ** 2 - 24.0 ** 2)

# 12-Frame Keyframe Table:
# (label,
#  hip_x_off, hip_drop, torso_lean_deg, head_tilt_deg,
#  rear_foot_x_off, front_foot_x_off,
#  gripD_rel_x, gripD_rel_y,   # relative to hip (+X right, +Y down)
#  blade_deg,                  # 0=+X right, +90=up, +180=-X left, -22=+338 down-right
#  off_mode, off_rx, off_ry,   # "ringC" = locked on Blade C ring, "free" = offset from sh_far
#  arc_group)                  # None, "A" (rising red arc), "B" (downward cleave arc), "C" (over-top lunge arc)
SLASH_12F = [
    # f01: Exact Attack 1 Windup f08 (+45d crouch, blade +202d = -22d below -X, 2-hand lock)
    ("f01 WINDUP START (ATK1 f08)\nBlade +202d | Lean +45d | 2-Hand",
      +0.0, 34.0, +45.0,  +5.0,  -46.0, +36.0,   +7.0,  -7.0,  +202.0,  "ringC",   0.0,   0.0, None),

    # f02: Explosive uncoil — blade whips forward-low (-20d, cleanly ABOVE floor!)
    ("f02 LOW SWEEP LAUNCH\nBlade -20d | Lean +26d",
     +10.0, 18.0, +26.0,  +4.0,  -46.0, +40.0,  +22.0,  -6.0,   -20.0,  "free",  -16.0, +24.0, "A"),

    # f03: Rising slash mid-whip — body springs tall, blade whips upward (+8d)
    ("f03 RISING SLASH WHIP\nBlade +8d | Lean +16d",
     +18.0, 10.0, +16.0,  +2.0,  -46.0, +42.0,  +30.0, -34.0,    +8.0,  "free",  -28.0, +30.0, "A"),

    # f04: POSE A LOCK (Ref Panel 1 — Tall Rising Uppercut! Arm STRAIGHT UP overhead, blade +36d, L-arm back-down!)
    ("f04 POSE A: RISING UPPERCUT!\nBlade +36d | Lean +12d (Ref Panel 1)",
     +22.0,  6.0, +12.0,  +0.0,  -46.0, +42.0,  +14.0, -98.0,   +36.0,  "free",  -34.0, +34.0, "A"),

    # f05: Apex coil before heavy downward cleave (+48d high hang)
    ("f05 APEX HANG & COIL\nBlade +48d | Lean +16d",
     +24.0,  8.0, +16.0,  +4.0,  -46.0, +44.0,  +10.0, -96.0,   +48.0,  "free",  -30.0, +30.0, "B"),

    # f06: Heavy downward cleave mid-whip (body plunges +50d, blade whips fast down +14d!)
    ("f06 DOWNWARD CLEAVE WHIP\nBlade +14d | Lean +50d",
     +28.0, 26.0, +50.0, +18.0,  -36.0, +52.0,  +24.0, -24.0,   +14.0,  "ringC",   0.0,   0.0, "B"),

    # f07: POSE B LOCK (Ref Panel 2 — Ultra-Low Ground Cleave! Kneeling rear leg, arm STRAIGHT DOWN, blade +2d skimming floor!)
    ("f07 POSE B: GROUND CLEAVE!\nBlade +2d horiz | Lean +74d (Ref Panel 2)",
     +28.0, 38.0, +74.0, +26.0,  -22.0, +62.0,  +18.0, +16.0,    +2.0,  "ringC",   0.0,   0.0, "B"),

    # f08: Ground cleave impact settle (+76d, blade 0d skimming cleanly above floor)
    ("f08 GROUND CLEAVE SETTLE\nBlade 0d | Lean +76d",
     +29.0, 39.0, +76.0, +28.0,  -22.0, +62.0,  +18.0, +17.0,     0.0,  "ringC",   0.0,   0.0, "B"),

    # f09: Over-the-Top Whip Arc! Body surges forward, blade whips over-the-top (+56d) matching Ref Panel 3 red arrow!
    ("f09 OVER-TOP WHIP ARC\nBlade +56d | Lean +54d",
     +38.0, 24.0, +54.0, +14.0,  -34.0, +78.0,  +12.0, -48.0,   +56.0,  "free",  -28.0, -22.0, "C"),

    # f10: POSE C IMPACT (Ref Panel 3 — Long Straight-Rear-Leg Diagonal Lunge! +62d lean, L-arm up-back, blade -16d!)
    ("f10 POSE C: LOW FORWARD THRUST!\nBlade -16d | Lean +62d (Ref Panel 3)",
     +48.0, 20.0, +62.0, +14.0,  -46.0, +92.0,   +2.0,  +4.0,   -16.0,  "free",  -30.0, -32.0, "C"),

    # f11: Pose C elastic settle
    ("f11 POSE C SETTLE\nBlade -17d | Lean +63d",
     +49.0, 21.0, +63.0, +14.0,  -46.0, +92.0,   +2.0,  +5.0,   -17.0,  "free",  -31.0, -32.0, "C"),

    # f12: Pose C final hold lock (blade tip skims cleanly right at ground level past front foot!)
    ("f12 POSE C LOCK!\nBlade -16d | Lean +62d (Ref Panel 3)",
     +48.0, 20.0, +62.0, +14.0,  -46.0, +92.0,   +2.0,  +4.0,   -16.0,  "free",  -30.0, -32.0, "C"),
]


def load_real_scissors_rgba():
    def load_part(letter):
        tex = Image.open(SCISSORS_DIR / f"Scissor_Blade_{letter}_tex.png").convert("RGBA")
        msk = Image.open(SCISSORS_DIR / f"Scissor_Blade_{letter}_mask.png").convert("L")
        arr = np.array(tex)
        arr[..., 3] = np.where(np.array(msk) > 128, 255, 0).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    comp = Image.alpha_composite(load_part("D"), load_part("C"))
    a = np.array(comp)[..., 3] > 128
    outline = ndimage.binary_dilation(a, iterations=3) & (~a)
    c_arr = np.array(comp)
    c_arr[outline] = [28, 24, 42, 255]
    comp = Image.fromarray(c_arr, "RGBA")

    pad_sz = 1320
    half = pad_sz // 2
    centered = Image.new("RGBA", (pad_sz, pad_sz), (0, 0, 0, 0))
    centered.paste(comp, (int(round(half - SRC_GRIP_D[0])), int(round(half - SRC_GRIP_D[1]))), comp)
    scaled_sz = int(round(pad_sz * SRC_SCALE))
    if scaled_sz % 2 == 1:
        scaled_sz += 1
    return centered.resize((scaled_sz, scaled_sz), Image.Resampling.LANCZOS)


def weapon_local_to_world(src_pt, grip_d_world, blade_deg):
    dx0 = (src_pt[0] - SRC_GRIP_D[0]) * SRC_SCALE
    dy0 = (src_pt[1] - SRC_GRIP_D[1]) * SRC_SCALE
    theta = math.radians(blade_deg - 90.0)
    ct, st = math.cos(theta), math.sin(theta)
    return (grip_d_world[0] + dx0 * ct + dy0 * st,
            grip_d_world[1] - dx0 * st + dy0 * ct)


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
     rf_dx, ff_dx, grip_rx, grip_ry, blade_deg,
     off_mode, off_rx, off_ry, arc_group) = row

    hip = (CX + hip_dx, HIP_Y_STAY + hip_drop)
    lean_r = math.radians(lean_deg)
    shoulder = (hip[0] + TORSO_L * math.sin(lean_r), hip[1] - TORSO_L * math.cos(lean_r))
    neck_top = (shoulder[0] + NECK_L * math.sin(lean_r * 0.6), shoulder[1] - NECK_L * math.cos(lean_r * 0.6))
    head_r = math.radians(head_tilt)
    head_c = (neck_top[0] + HEAD_RY * 0.85 * math.sin(head_r), neck_top[1] - HEAD_RY * 0.85 * math.cos(head_r))

    rear_an_tgt  = (CX + rf_dx, GROUND_Y - FOOT_H)
    front_an_tgt = (CX + ff_dx, GROUND_Y - FOOT_H)
    hip_rear  = (hip[0] - 4.0, hip[1])
    hip_front = (hip[0] + 4.0, hip[1])
    kn_rear, an_rear   = solve_ik_2bone(hip_rear,  rear_an_tgt,  THIGH_L, SHIN_L, bend_sign=-1.0)
    kn_front, an_front = solve_ik_2bone(hip_front, front_an_tgt, THIGH_L, SHIN_L, bend_sign=-1.0)

    grip_d = (hip[0] + grip_rx, hip[1] + grip_ry)
    grip_c = weapon_local_to_world(SRC_GRIP_C, grip_d, blade_deg)
    tip    = weapon_local_to_world(SRC_TIP,    grip_d, blade_deg)

    sh_near = (shoulder[0] - 4.0, shoulder[1] + 2.0)
    sh_far  = (shoulder[0] + 5.0, shoulder[1] + 2.0)
    # Elbow bends naturally back/down
    el_near, ha_near = solve_ik_2bone(sh_near, grip_d, UARM_L, FARM_L, bend_sign=+1.0)
    if off_mode == "ringC":
        el_far, ha_far = solve_ik_2bone(sh_far, grip_c, UARM_L, FARM_L, bend_sign=-1.0)
    else:
        off_tgt = (sh_far[0] + off_rx, sh_far[1] + off_ry)
        el_far, ha_far = solve_ik_2bone(sh_far, off_tgt, UARM_L, FARM_L, bend_sign=+1.0)

    return {
        "hip": hip, "shoulder": shoulder, "neck_top": neck_top, "head_c": head_c,
        "hip_rear": hip_rear, "kn_rear": kn_rear, "an_rear": an_rear,
        "hip_front": hip_front, "kn_front": kn_front, "an_front": an_front,
        "sh_near": sh_near, "el_near": el_near, "ha_near": ha_near,
        "sh_far": sh_far, "el_far": el_far, "ha_far": ha_far,
        "grip_d": grip_d, "grip_c": grip_c, "tip": tip,
        "blade_deg": blade_deg, "lean_deg": lean_deg, "off_mode": off_mode, "arc_group": arc_group,
    }


def draw_flat_stiletto(dr, ankle, col):
    ax, ay = ankle
    fy = GROUND_Y
    pts = [(ax - 5, fy), (ax + FOOT_L, fy), (ax + FOOT_L - 3, ay + 3), (ax - 4, ay + 2)]
    dr.polygon(pts, fill=col, outline=(28, 22, 38))
    dr.line([(ax - 4, ay + 4), (ax - 5, fy)], fill=(28, 22, 38), width=2)


def render_frame(idx, all_poses, scissors_rgba):
    im = Image.new("RGBA", (CW, CH), STUDIO_BG + (255,))
    dr = ImageDraw.Draw(im)
    p = all_poses[idx]

    # Ground line
    dr.line([(12, GROUND_Y), (CW - 12, GROUND_Y)], fill=(150, 155, 168, 255), width=2)

    # Phase Red Slash Arc Trail (matching the red curved motion arrows in user's reference!)
    ag = p["arc_group"]
    if ag is not None:
        pts = [all_poses[k]["tip"] for k in range(idx + 1) if all_poses[k]["arc_group"] == ag]
        if len(pts) >= 2:
            for k in range(len(pts) - 1):
                dr.line([pts[k], pts[k + 1]], fill=(220, 48, 72, 255), width=4)
            for pt in pts[:-1]:
                dr.ellipse([pt[0] - 3, pt[1] - 3, pt[0] + 3, pt[1] + 3], fill=(235, 85, 105, 255))

    # 1. Far/Left Arm (Amber)
    dr.line([p["sh_far"], p["el_far"]], fill=(210, 130, 35, 255), width=6)
    dr.line([p["el_far"], p["ha_far"]], fill=(235, 155, 50, 255), width=5)

    # 2. Front Leg (Leg_Far — Violet)
    dr.line([p["hip_front"], p["kn_front"]], fill=(98, 72, 128, 255), width=8)
    dr.line([p["kn_front"], p["an_front"]], fill=(118, 88, 148, 255), width=7)
    draw_flat_stiletto(dr, p["an_front"], (132, 74, 210, 255))

    # 3. Rear Leg (Leg_Near — Espresso)
    dr.line([p["hip_rear"], p["kn_rear"]], fill=(78, 56, 54, 255), width=9)
    dr.line([p["kn_rear"], p["an_rear"]], fill=(94, 68, 66, 255), width=8)
    draw_flat_stiletto(dr, p["an_rear"], (112, 58, 190, 255))

    # 4. Torso & Head
    dr.line([p["hip"], p["shoulder"]], fill=(48, 42, 68, 255), width=12)
    dr.line([p["shoulder"], p["neck_top"]], fill=(238, 190, 170, 255), width=5)
    hc = p["head_c"]
    dr.ellipse([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
               fill=(252, 224, 208, 255), outline=(36, 28, 52, 255), width=2)
    dr.chord([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
             start=190, end=355, fill=(46, 36, 68, 255), outline=(28, 22, 44, 255))
    dr.ellipse([hc[0] + 6, hc[1] - 3, hc[0] + 13, hc[1] + 4], fill=(142, 62, 225, 255), outline=(30, 20, 45, 255))

    # 5. REAL 1:1 ASYMMETRICAL GIANT SCISSORS (`Scissor_Blade_C + D`!)
    rot_deg = p["blade_deg"] - 90.0
    rot_sc = scissors_rgba.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=False)
    px0 = int(round(p["grip_d"][0] - rot_sc.width / 2.0))
    py0 = int(round(p["grip_d"][1] - rot_sc.height / 2.0))
    im.alpha_composite(rot_sc, (px0, py0))

    dr = ImageDraw.Draw(im)

    # 6. Left Hand Fist (Amber)
    dr.ellipse([p["ha_far"][0] - 5, p["ha_far"][1] - 5, p["ha_far"][0] + 5, p["ha_far"][1] + 5],
               fill=(248, 178, 65, 255), outline=(45, 24, 10, 255), width=2)

    # 7. Right Arm (Cyan) & Fist wrapping Blade D 4-finger loop!
    dr.line([p["sh_near"], p["el_near"]], fill=(30, 165, 205, 255), width=7)
    dr.line([p["el_near"], p["ha_near"]], fill=(50, 200, 235, 255), width=6)
    dr.ellipse([p["ha_near"][0] - 5, p["ha_near"][1] - 5, p["ha_near"][0] + 5, p["ha_near"][1] + 5],
               fill=(105, 225, 250, 255), outline=(15, 45, 65, 255), width=2)

    dr.text((10, 8), SLASH_12F[idx][0], fill=(28, 32, 42, 255))
    return im.convert("RGB")


def main():
    scissors_rgba = load_real_scissors_rgba()
    all_poses = [compute_pose(row) for row in SLASH_12F]
    frames = [render_frame(i, all_poses, scissors_rgba) for i in range(len(SLASH_12F))]

    # 1. Animated GIFs (1x action tempo + slow-mo)
    durs_1x   = [220, 60, 55, 240, 85, 55, 260, 90, 65, 260, 90, 380]
    durs_slow = [300, 190, 190, 420, 220, 190, 420, 220, 200, 420, 220, 500]
    gif_1x = ART / "ol_43head_atk1_slash_stickfigure_1x_v2.gif"
    gif_sl = ART / "ol_43head_atk1_slash_stickfigure_slow_v2.gif"
    frames[0].save(gif_1x, save_all=True, append_images=frames[1:], duration=durs_1x, loop=0, optimize=True)
    frames[0].save(gif_sl, save_all=True, append_images=frames[1:], duration=durs_slow, loop=0, optimize=True)

    # 2. Contact sheet (4x3 grid of all 12 frames + reference strip at bottom!)
    cols, rows = 4, 3
    ref_h = 180
    sheet = Image.new("RGB", (cols * CW, rows * CH + ref_h), (242, 244, 248))
    sdr = ImageDraw.Draw(sheet)
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        sheet.paste(fr, (c * CW, r * CH))
        sdr.rectangle([c * CW, r * CH, (c + 1) * CW - 1, (r + 1) * CH - 1], outline=(188, 194, 208), width=1)

    by0 = rows * CH
    sdr.rectangle([0, by0, cols * CW, by0 + ref_h], fill=(224, 228, 236))
    if REF_IMG.exists():
        ref = Image.open(REF_IMG).convert("RGB")
        sc = min(680 / ref.width, 155 / ref.height)
        ref_r = ref.resize((int(ref.width * sc), int(ref.height * sc)), Image.Resampling.BILINEAR)
        sheet.paste(ref_r, (30, by0 + 18))
        sdr.text((30, by0 + 4), "USER REFERENCE 3-BEAT SLASH TARGET (Pose A / Pose B / Pose C)", fill=(25, 28, 40))

    # Place our 3 Key Poses (f04 Pose A, f07 Pose B, f10 Pose C) side-by-side right next to reference!
    for k, (fi, tag) in enumerate([(3, "OUR POSE A (f04)"), (6, "OUR POSE B (f07)"), (9, "OUR POSE C (f10)")]):
        mini = frames[fi].resize((240, int(CH * 240 / CW)), Image.Resampling.BILINEAR)
        x0 = 760 + k * 290
        sheet.paste(mini, (x0, by0 + 4))
        sdr.rectangle([x0, by0 + 4, x0 + mini.width, by0 + 4 + mini.height], outline=(185, 28, 95), width=2)
        sdr.text((x0 + 6, by0 + 160), tag, fill=(185, 28, 95))

    sheet_out = ART / "ol_43head_atk1_slash_stickfigure_sheet_v2.jpg"
    sheet.save(sheet_out, quality=90)
    print(f"SAVED {sheet_out.name} ({sheet_out.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gif_1x.name} ({gif_1x.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gif_sl.name} ({gif_sl.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
