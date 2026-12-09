"""
OL 4.3-Head — Step 5A: BlazBlue Es-Style High-Speed Two-Handed Dash/Run Stick-Figure Blocking (8f)
Strictly calibrated to OL's EXACT measured 4.3-head limb proportions (from ol_stay_A_43head.jpg / 732px standing):
  - Standing Height H = 180.0 px (100.0%)
  - Head H   = 43.2 px (24.0% H -> 4.17-4.30 heads)
  - Neck     =  4.5 px ( 2.5% H)
  - Torso    = 59.8 px (33.2% H; Shoulder-to-Hip = 51.6 px)
  - Thigh    = 36.4 px (20.2% H)
  - Shin     = 31.7 px (17.6% H)
  - Foot H   =  8.8 px ( 4.9% H -> Total Leg = 76.9 px = 42.7% H!)
  - UpperArm = 25.4 px (14.1% H)
  - Forearm  = 27.2 px (15.1% H)
  - CoatTail = 66.0 px (36.7% H)
  - S1 Giant Scissors = 171.0 px (95.0% H — exact locked S1 scale!)

Key BlazBlue Es Dash/Run Mechanics Mapped to OL:
  1. Deep Aerodynamic Forward Lean (~60..64 deg from vertical — nearly horizontal arrowhead!)
  2. Two-Handed Low-Angle Spear Carry (~16..18 deg above horizontal, pointing BACK-UP at -163 deg):
     - Far/Front Hand (Amber) grips lower handle end (D-loop) tucked forward under chest/chin!
     - Near/Back Hand (Cyan) grips pivot neck / upper handle beside waist!
     - Both arms solved cleanly via exact 2-bone analytical IK onto the moving weapon!
  3. Explosive 136 deg Long-Legged Scissor Stride (8f, 65ms/f = 15.4fps, exact 4f+4f mirror symmetry):
     - f01/f05 MAX EXTENSION (Es Reference Pose!): Front leg +54 deg reach, Rear leg -82 deg horizontal kick!
     - f02/f06 CONTACT LOAD: Front flat/ball strike + absorb, Rear heel curls high under coat!
     - f03/f07 PASSING COIL: Grounded hip pass + compact high forward knee drive!
     - f04/f08 PUSH-OFF LAUNCH: Straight -62 deg tip-toe triple extension + rapid front shin whip!
  4. Flowing Cool-White / Violet-Lined Trench Coat & Shoulder-Length Hair streaming horizontally back!
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
REF_IMG = ART / ".user_uploaded" / "media_1796838755859_cca0785c.png"

STUDIO_BG = (234, 236, 239)
CW, CH = 400, 268
GROUND_Y = 236.0
CX = 216.0   # Shifted right slightly so 171px trailing Giant Scissors have generous left margin!

# ==============================================================================
# EXACT 1:1 OL 4.3-HEAD PROPORTIONS (H = 180.0 px standing height)
# ==============================================================================
H_STAND  = 180.0
HEAD_H   = 43.2   # 24.0% H (Rx=18.5, Ry=21.6)
HEAD_RX  = 18.5
HEAD_RY  = 21.6
NECK_L   =  6.5   # Neck stem
TORSO_L  = 53.3   # Hip -> Shoulder (Neck+Torso = 59.8px = 33.2% H)
THIGH_L  = 36.4   # 20.2% H
SHIN_L   = 31.7   # 17.6% H
FOOT_H   =  8.8   # 4.9% H (Total Leg = 76.9px = 42.7% H!)
FOOT_L   = 17.0   # Stiletto heel-to-toe length
UARM_L   = 25.4   # 14.1% H
FARM_L   = 27.2   # 15.1% H
COAT_L   = 66.0   # 36.7% H
SC_LEN   = 171.0  # 95.0% H (Locked S1 scale!)

# ==============================================================================
# 8-FRAME ES-STYLE HIGH-SPEED DASH/RUN TABLE (65ms/f = 15.4 FPS)
# Tuple:
#   (label, air_px, lean_deg, head_tilt_deg,
#    th_n_fwd, kn_n_flex, fm_n, th_f_fwd, kn_f_flex, fm_f,
#    sc_pitch_above_horiz, sc_dx, sc_dy, coat_wave, hair_wave, fx)
# Note:
#   - lean_deg: torso angle forward from vertical (+62 deg = deep Es arrowhead lunge!)
#   - th_*_fwd: + = thigh forward (+X), - = thigh backward (-X) from straight down
#   - kn_*_flex: + = knee bent backward (heel curls behind knee)
#   - sc_pitch_above_horiz: +16.5 deg -> Giant Scissors spear BACK-UP at 16.5 deg above horizontal!
# ==============================================================================
OL_ES_RUN_8F = [
    # ---- HALF-STRIDE 1 (f01..f04): Near Leg Forward Lunge / Far Leg Horizontal Rear Kick ----
    ("f01 MAX EXTENSION (Es Pose!)\nNear +54d Reach | Far -82d Kick",
     3.0, 62.0, +10.0,   +54.0, 12.0, "toe_reach",  -82.0,  6.0, "point_back",  16.5,  +2.0, -1.5,  +4.0,  +4.0, None),

    ("f02 CONTACT & ABSORB\nNear Strike | Far High Curl",
     0.0, 64.0, +12.0,   +34.0, 44.0, "flat",       -54.0, 86.0, "point_back",  15.0,   0.0, +2.0,  +8.0,  +7.0, ("stomp_n",)),

    ("f03 PASSING COIL\nNear Support | Far High Knee",
     0.0, 65.0, +12.0,   -18.0, 26.0, "flat",       +36.0, 96.0, "lift",        14.5,  -2.0, +3.0,  +2.0,  +3.0, None),

    ("f04 PUSH-OFF LAUNCH\nNear -64d Push! | Far Shin Whip",
     0.5, 61.0,  +9.0,   -64.0,  4.0, "tiptoe",     +58.0, 34.0, "lift",        17.5,  +1.5, -1.0,  -4.0,  -2.0, ("push_n",)),

    # ---- HALF-STRIDE 2 (f05..f08): EXACT 100% SYMMETRIC MIRROR (Far Forward / Near Kick!) ----
    ("f05 MAX EXTENSION (Es Pose!)\nFar +54d Reach | Near -82d Kick",
     3.0, 62.0, +10.0,   -82.0,  6.0, "point_back", +54.0, 12.0, "toe_reach",   16.5,  +2.0, -1.5,  +4.0,  +4.0, None),

    ("f06 CONTACT & ABSORB\nFar Strike | Near High Curl",
     0.0, 64.0, +12.0,   -54.0, 86.0, "point_back", +34.0, 44.0, "flat",        15.0,   0.0, +2.0,  +8.0,  +7.0, ("stomp_f",)),

    ("f07 PASSING COIL\nFar Support | Near High Knee",
     0.0, 65.0, +12.0,   +36.0, 96.0, "lift",       -18.0, 26.0, "flat",        14.5,  -2.0, +3.0,  +2.0,  +3.0, None),

    ("f08 PUSH-OFF LAUNCH\nFar -64d Push! | Near Shin Whip",
     0.5, 61.0,  +9.0,   +58.0, 34.0, "lift",       -64.0,  4.0, "tiptoe",      17.5,  +1.5, -1.0,  -4.0,  -2.0, ("push_f",)),
]


def rad(d):
    return math.radians(d)


def down_vec(p0, length, fwd_deg):
    a = rad(fwd_deg)
    return (p0[0] + length * math.sin(a), p0[1] + length * math.cos(a))


def up_vec(p0, length, fwd_deg):
    a = rad(fwd_deg)
    return (p0[0] + length * math.sin(a), p0[1] - length * math.cos(a))


def solve_ik_2bone(p0, target, l1, l2, bend_sign=1.0):
    """Exact 2-bone analytical IK in 2D screen coords (+X right, +Y down).
    bend_sign=+1 bends elbow DOWN/BACK naturally below shoulder->hand line."""
    dx = target[0] - p0[0]
    dy = target[1] - p0[1]
    d = math.hypot(dx, dy)
    d_clamped = max(abs(l1 - l2) + 0.5, min(l1 + l2 - 0.5, d))
    ux, uy = (dx / d, dy / d) if d > 1e-6 else (1.0, 0.0)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    px, py = -uy * bend_sign, ux * bend_sign
    elbow = (p0[0] + (ux * cos_a + px * sin_a) * l1, p0[1] + (uy * cos_a + py * sin_a) * l1)
    wrist = (p0[0] + ux * d_clamped, p0[1] + uy * d_clamped)
    return elbow, wrist


def thick_line(draw, p0, p1, col, w=5):
    draw.line([p0, p1], fill=col, width=w)
    r = w / 2.0
    for p in (p0, p1):
        draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def compute_stiletto(ankle, shin_fwd_deg, fm):
    """Draw OL's sleek high-heel boot/stiletto points (heel_tip, toe_tip, bottom_y)."""
    ax, ay = ankle
    if fm == "flat":
        heel = (ax - 5.0, ay + FOOT_H)
        toe  = (ax + FOOT_L - 4.0, ay + FOOT_H)
    elif fm == "toe_reach":
        # Forward striking foot: toe reaching down-forward just before touch!
        heel = (ax - 6.0, ay + 5.0)
        toe  = (ax + 13.0, ay + FOOT_H + 3.0)
    elif fm == "tiptoe":
        # High-power rear push-off: heel lifted high, toe digging straight into floor!
        heel = (ax - 7.0, ay - 2.0)
        toe  = (ax + 8.5, ay + FOOT_H + 5.5)
    elif fm == "point_back":
        # Sleek pointed trailing stiletto aligned with extended horizontal rear shin!
        a = rad(shin_fwd_deg)
        ux, uy = math.sin(a), math.cos(a)
        heel = (ax - ux * 3.0 + uy * 4.0, ay - uy * 3.0 - ux * 4.0)
        toe  = (ax + ux * 15.0, ay + uy * 15.0)
    else:  # 'lift'
        heel = (ax - 5.0, ay + 3.0)
        toe  = (ax + 12.0, ay + 9.0)
    return heel, toe, max(heel[1], toe[1])


def draw_stiletto_shoe(draw, ankle, heel, toe, col_body, col_heel):
    poly = [
        (ankle[0] - 3.5, ankle[1] - 2.0),
        (ankle[0] + 4.0, ankle[1] - 1.5),
        (toe[0] + 1.5,   toe[1] - 2.0),
        (toe[0],         toe[1] + 1.5),
        (heel[0],        heel[1] + 1.5),
    ]
    draw.polygon(poly, fill=col_body, outline=(28, 24, 38))
    draw.line([heel, toe], fill=col_heel, width=3)


def draw_giant_scissors_twohand(draw, grip_front, pitch_above_horiz_deg):
    """
    Draw locked S1 (171px = 0.95x OL!) Industrial Asymmetrical Giant Scissors held TWO-HANDED:
      - grip_front = pommel / D-loop end held by Far/Front Hand tucked near front chest!
      - Shaft runs BACK-UP at `pitch_above_horiz_deg` (~16.5 deg above horizontal, direction (-cos, -sin))!
      - Returns `grip_back` (pivot-neck / upper-handle point for Near/Back Hand IK!)
    """
    a = rad(pitch_above_horiz_deg)
    # Unit vector pointing from FRONT handle -> pivot -> BACK-UP blade tip!
    ux, uy = -math.cos(a), -math.sin(a)
    px, py = -uy, ux  # perpendicular

    def pt(s, n=0.0):
        return (grip_front[0] + ux * s + px * n, grip_front[1] + uy * s + py * n)

    # S1 Total length = 171px:
    #   s = -8 .. +44: Asymmetrical industrial handle section (D-loop front + compact C-ring back)
    #   s = +48:       Hex violet-ring pivot bolt
    #   s = +48..+163: Long tapered closed twin gunmetal/brushed-silver blades with violet fuller!
    # Rear hand grips right at the handle/pivot neck (s = +46) for clear Es two-hand spacing!
    grip_back = pt(46.0, 0.0)

    # Front elongated angular D-loop grip (where Front/Far hand wraps!)
    d_loop = [pt(-10, -5), pt(34, -6), pt(42, -13), pt(32, -16), pt(-6, -13)]
    draw.polygon(d_loop, outline=(40, 44, 58), fill=(124, 90, 196))
    draw.line([pt(-10, -5), pt(48, -5)], fill=(34, 36, 48), width=4)

    # Compact open-C thumb ring on upper side near back hand
    c_ctr = pt(28, +10)
    draw.ellipse([c_ctr[0]-8, c_ctr[1]-8, c_ctr[0]+8, c_ctr[1]+8], outline=(98, 62, 182), width=3)

    # Long tapered closed twin industrial scissor blades (s = +54 .. +173, exact S1 = 171px+!)
    blade_top = [pt(54, -9), pt(173, -1), pt(173, +1), pt(54, +9)]
    draw.polygon(blade_top, fill=(138, 146, 162), outline=(28, 30, 42))
    # Brushed silver upper bevel highlight
    draw.polygon([pt(56, -8), pt(168, -1.5), pt(168, -0.2), pt(56, -3)], fill=(214, 220, 232))
    # Signature violet fuller line along blade center
    draw.line([pt(58, 0), pt(162, 0)], fill=(138, 82, 228), width=3)

    # Exposed hex pivot bolt with violet anodized washer ring at s = +58
    pv = pt(58, 0)
    draw.ellipse([pv[0]-7, pv[1]-7, pv[0]+7, pv[1]+7], fill=(138, 82, 228), outline=(28, 30, 42), width=2)
    draw.ellipse([pv[0]-3.5, pv[1]-3.5, pv[0]+3.5, pv[1]+3.5], fill=(208, 214, 226), outline=(28, 30, 42), width=1)

    return grip_back


def draw_ol_head_profile(draw, head_c, tilt_deg, hair_wave):
    """Draw OL's 4.3-head exact-proportion side-profile head + shoulder-length dark-purple hair!"""
    cx, cy = head_c
    # Flowing shoulder-length dark-purple back hair streaming horizontally back!
    h_ang = -78.0 + hair_wave
    h_mid = down_vec((cx - 10, cy + 4), 26.0, h_ang)
    h_tip = down_vec(h_mid, 24.0, h_ang - 6.0)
    draw.polygon([
        (cx - 14, cy - 14), (cx - 4, cy + 16),
        (h_mid[0], h_mid[1] + 10), (h_tip[0], h_tip[1] + 6),
        (h_tip[0] + 4, h_tip[1] - 7), (h_mid[0] + 4, h_mid[1] - 9)
    ], fill=(48, 36, 68), outline=(24, 20, 34))

    # Head oval (exact OL 4.3-head size: 37x43px!)
    draw.ellipse([cx - HEAD_RX, cy - HEAD_RY, cx + HEAD_RX, cy + HEAD_RY],
                 fill=(252, 224, 212), outline=(34, 28, 46), width=3)
    # Dark purple crown & bangs cap
    draw.pieslice([cx - HEAD_RX - 1, cy - HEAD_RY - 1, cx + HEAD_RX + 1, cy + HEAD_RY],
                  start=155, end=355, fill=(48, 36, 68), outline=(24, 20, 34))
    # Focused forward-looking violet eye (Es-style fierce side-profile gaze!)
    draw.rectangle([cx + 7, cy - 2, cx + 13, cy + 5], fill=(126, 66, 212))
    draw.line([(cx + 6, cy - 3), (cx + 14, cy - 2)], fill=(24, 20, 34), width=2)
    # Cheek sidelock framing face
    draw.line([(cx + 2, cy - 8), (cx - 1, cy + 16)], fill=(48, 36, 68), width=4)


def draw_ol_coat_stream(draw, sh, hip, coat_wave):
    """Draw OL's layered cool-white trench coat with purple inner lining billowing straight back like Es!"""
    c_ang = -76.0 + coat_wave
    c_mid = down_vec(hip, COAT_L * 0.52, c_ang)
    c_tip = down_vec(c_mid, COAT_L * 0.50, c_ang - 6.0)
    # Purple inner lining cone bridging torso & rear leg
    inner_poly = [
        (sh[0] - 8, sh[1] + 8),
        (hip[0] + 4, hip[1] + 8),
        (c_mid[0] + 4, c_mid[1] + 18),
        (c_tip[0] - 2, c_tip[1] + 12),
        (c_tip[0] + 4, c_tip[1] - 10),
        (c_mid[0] + 4, c_mid[1] - 10),
    ]
    draw.polygon(inner_poly, fill=(134, 90, 198), outline=(38, 30, 56))
    # Cool-white layered outer trench coat cape/panel on top
    outer_poly = [
        (sh[0] - 6, sh[1] + 2),
        (hip[0] - 4, hip[1] + 2),
        (c_mid[0], c_mid[1] + 6),
        (c_tip[0], c_tip[1] + 2),
        (c_tip[0] + 6, c_tip[1] - 11),
        (c_mid[0] + 4, c_mid[1] - 11),
    ]
    draw.polygon(outer_poly, fill=(244, 246, 252), outline=(42, 44, 58))


def render_es_frame(idx):
    row = OL_ES_RUN_8F[idx]
    (label, air_px, lean, h_tilt,
     th_n, kn_n, fm_n, th_f, kn_f, fm_f,
     sc_pitch, sc_dx, sc_dy, c_wave, h_wave, fx) = row

    im = Image.new("RGB", (CW, CH), STUDIO_BG)
    draw = ImageDraw.Draw(im)

    # Reference rails: Ground line + Flat Head-Top Rail (shows razor-flat Es sprint rail!)
    draw.line([(12, GROUND_Y), (CW - 12, GROUND_Y)], fill=(142, 148, 162), width=2)
    draw.line([(12, 114), (CW - 12, 114)], fill=(192, 198, 212), width=1)
    draw.text((14, 100), "HEAD FLAT RAIL (Es 62deg Lean)", fill=(120, 126, 142))

    # Tentative hip (low-slung Es dash height!) to solve exact grounded foot placement
    hip0 = (CX + 8.0, 174.0)
    kn_n0 = down_vec(hip0, THIGH_L, th_n)
    an_n0 = down_vec(kn_n0, SHIN_L, th_n - kn_n)
    _, _, bot_n0 = compute_stiletto(an_n0, th_n - kn_n, fm_n)

    kn_f0 = down_vec(hip0, THIGH_L, th_f)
    an_f0 = down_vec(kn_f0, SHIN_L, th_f - kn_f)
    _, _, bot_f0 = compute_stiletto(an_f0, th_f - kn_f, fm_f)

    cands = []
    if fm_n in ("flat", "tiptoe", "toe_reach"):
        cands.append(bot_n0)
    if fm_f in ("flat", "tiptoe", "toe_reach"):
        cands.append(bot_f0)
    if not cands:
        cands = [bot_n0, bot_f0]
    dy = (GROUND_Y - air_px) - max(cands)
    dy = max(-10.0, min(10.0, dy))

    hip = (hip0[0], hip0[1] + dy)
    sh  = up_vec(hip, TORSO_L, lean)
    neck_top = up_vec(sh, NECK_L, lean * 0.7)
    head_c = (neck_top[0] + 15.0, neck_top[1] - 8.0)

    # Final grounded leg joints
    p_kn_n = down_vec(hip, THIGH_L, th_n)
    p_an_n = down_vec(p_kn_n, SHIN_L, th_n - kn_n)
    hl_n, to_n, _ = compute_stiletto(p_an_n, th_n - kn_n, fm_n)

    p_kn_f = down_vec(hip, THIGH_L, th_f)
    p_an_f = down_vec(p_kn_f, SHIN_L, th_f - kn_f)
    hl_f, to_f, _ = compute_stiletto(p_an_f, th_f - kn_f, fm_f)

    # Weapon front grip anchored cleanly forward under chest/chin (exact Es two-hand spacing!)
    grip_front = (sh[0] + 34.0 + sc_dx, sh[1] + 20.0 + sc_dy)
    a_sc = rad(sc_pitch)
    grip_back = (grip_front[0] - math.cos(a_sc) * 46.0, grip_front[1] - math.sin(a_sc) * 46.0)

    # Solve exact 2-bone IK for BOTH hands so BOTH elbows bend naturally DOWN beneath chest/ribs!
    # Far arm reaches FORWARD (ux>0 -> bend_sign=+1 bends DOWN); Near arm reaches BACKWARD (ux<0 -> bend_sign=-1 bends DOWN!)
    sh_far = (sh[0] + 6.0, sh[1] + 2.0)
    el_f, ha_f = solve_ik_2bone(sh_far, grip_front, UARM_L, FARM_L, bend_sign=+1.0)
    sh_near = (sh[0] - 6.0, sh[1] + 3.0)
    el_n, ha_n = solve_ik_2bone(sh_near, grip_back, UARM_L, FARM_L, bend_sign=-1.0)

    # ---- BACK-TO-FRONT LAYER RENDER ----
    # 1) Far Leg (Amber)
    thick_line(draw, hip, p_kn_f, (182, 102, 34), 8)
    thick_line(draw, p_kn_f, p_an_f, (156, 82, 26), 6)
    draw_stiletto_shoe(draw, p_an_f, hl_f, to_f, (124, 60, 18), (85, 36, 12))

    # 2) Far/Front Arm (Amber - gripping front end of Scissors handle!)
    thick_line(draw, sh_far, el_f, (218, 134, 34), 6)
    thick_line(draw, el_f, ha_f, (238, 158, 52), 5)

    # 3) Billowing White/Purple Trench Coat (streams straight back behind legs/torso!)
    draw_ol_coat_stream(draw, sh, hip, c_wave)

    # 4) Near Leg (Cyan/Teal - Front Foreground Leg!)
    thick_line(draw, hip, p_kn_n, (22, 152, 178), 8)
    thick_line(draw, p_kn_n, p_an_n, (16, 122, 148), 6)
    draw_stiletto_shoe(draw, p_an_n, hl_n, to_n, (98, 56, 172), (48, 28, 92))

    # 5) Torso Spine + Purple Skirt Hip Block + Head
    thick_line(draw, hip, sh, (42, 34, 62), 11)
    draw.ellipse([hip[0]-9, hip[1]-9, hip[0]+9, hip[1]+9], fill=(82, 46, 138), outline=(28, 24, 40), width=2)
    draw_ol_head_profile(draw, head_c, h_tilt, h_wave)

    # 6) Locked S1 (171px = 0.95x OL!) Giant Scissors held Two-Handed across flank!
    draw_giant_scissors_twohand(draw, grip_front, sc_pitch)

    # 7) Near/Back Arm (Cyan) + Both Gripping Fists cleanly wrapping the handle!
    thick_line(draw, sh_near, el_n, (20, 168, 210), 6)
    thick_line(draw, el_n, ha_n, (26, 194, 232), 5)
    for hp, col in [(ha_f, (248, 206, 188)), (ha_n, (248, 206, 188))]:
        draw.ellipse([hp[0]-5, hp[1]-5, hp[0]+5, hp[1]+5], fill=col, outline=(28, 24, 38), width=2)

    # Ground FX badges
    if fx:
        tag = fx[0]
        if tag == "stomp_n":
            draw.ellipse([to_n[0]-15, GROUND_Y-3, to_n[0]+6, GROUND_Y+3], outline=(210, 124, 18), width=2)
            draw.text((to_n[0]-18, GROUND_Y+6), "STOMP", fill=(185, 96, 10))
        elif tag == "stomp_f":
            draw.ellipse([to_f[0]-15, GROUND_Y-3, to_f[0]+6, GROUND_Y+3], outline=(210, 124, 18), width=2)
            draw.text((to_f[0]-18, GROUND_Y+6), "STOMP", fill=(185, 96, 10))
        elif tag == "push_n":
            draw.text((to_n[0]-16, GROUND_Y+6), "PUSH!", fill=(18, 122, 158))
        elif tag == "push_f":
            draw.text((to_f[0]-16, GROUND_Y+6), "PUSH!", fill=(18, 122, 158))

    draw.text((12, 8), label, fill=(24, 26, 38))
    if air_px > 0:
        draw.text((CW - 92, 8), f"AIR +{air_px:.1f}px", fill=(134, 58, 198))
    return im


def draw_standing_proportion_card():
    """Draw side-by-side OL Upright 4.3-Head Proportion Ruler vs Es Reference Overlay!"""
    W_CARD, H_CARD = CW * 4, 240
    card = Image.new("RGB", (W_CARD, H_CARD), STUDIO_BG)
    d = ImageDraw.Draw(card)

    # Left half: OL Upright 4.3-Head Stick-Figure Proportion Proof (Exact H = 180px!)
    gy = 216.0
    cx = 160.0
    d.line([(20, gy), (760, gy)], fill=(142, 148, 162), width=2)
    d.text((18, 8), "EXACT 1:1 OL 4.3-HEAD STICK PROPORTIONS (H = 180px)", fill=(24, 26, 38))

    # Build upright OL from exact same constants!
    an_l = (cx - 16, gy - FOOT_H)
    kn_l = (cx - 12, an_l[1] - SHIN_L)
    hip  = (cx,      kn_l[1] - THIGH_L)
    an_r = (cx + 16, gy - FOOT_H)
    kn_r = (cx + 12, an_r[1] - SHIN_L)
    sh   = (cx,      hip[1] - TORSO_L)
    head_c = (cx,    sh[1] - NECK_L - HEAD_RY)
    top_y = head_c[1] - HEAD_RY

    # Horizontal proportion ruler ticks
    for y_val, txt in [
        (top_y,          "0.0% Crown"),
        (top_y + HEAD_H, "24.0% Chin (1 Head -> 4.2-4.3H)"),
        (hip[1],         "57.3% Hip Socket"),
        (kn_l[1],        "77.5% Knee (Thigh 20.2%)"),
        (gy,             "100.0% Floor (Total Leg 42.7%!)"),
    ]:
        d.line([(cx + 50, y_val), (330, y_val)], fill=(182, 188, 202), width=1)
        d.text((336, y_val - 6), txt, fill=(46, 50, 66))

    # Upright OL stick figure
    thick_line(d, hip, kn_r, (182, 102, 34), 8)
    thick_line(d, kn_r, an_r, (156, 82, 26), 6)
    thick_line(d, hip, kn_l, (22, 152, 178), 8)
    thick_line(d, kn_l, an_l, (16, 122, 148), 6)
    thick_line(d, hip, sh, (42, 34, 62), 11)
    # Upright arms
    el_l = down_vec((sh[0]-10, sh[1]+2), UARM_L, -22)
    ha_l = down_vec(el_l, FARM_L, -26)
    el_r = down_vec((sh[0]+10, sh[1]+2), UARM_L, +22)
    ha_r = down_vec(el_r, FARM_L, +26)
    thick_line(d, (sh[0]-10, sh[1]+2), el_l, (20, 168, 210), 6)
    thick_line(d, el_l, ha_l, (26, 194, 232), 5)
    thick_line(d, (sh[0]+10, sh[1]+2), el_r, (218, 134, 34), 6)
    thick_line(d, el_r, ha_r, (238, 158, 52), 5)
    d.ellipse([head_c[0]-HEAD_RX, head_c[1]-HEAD_RY, head_c[0]+HEAD_RX, head_c[1]+HEAD_RY],
              fill=(252, 224, 212), outline=(34, 28, 46), width=3)

    # S1 Giant Scissors vertical ruler beside OL (171px = 95% H!)
    sx = 78.0
    d.line([(sx, gy), (sx, gy - SC_LEN)], fill=(138, 82, 228), width=5)
    d.ellipse([sx-6, gy - 48 - 6, sx+6, gy - 48 + 6], fill=(138, 82, 228), outline=(28, 30, 42), width=2)
    d.text((24, gy - SC_LEN - 16), "S1 0.95x (171px)", fill=(116, 62, 196))

    # Right half: Reference Es GIF Frame with Key Mechanical Callouts!
    if REF_IMG.exists():
        ref = Image.open(REF_IMG).convert("RGBA")
        # Fit inside 440x200 box on #EAECEF
        scale = min(430.0 / ref.width, 196.0 / ref.height)
        rw, rh = int(ref.width * scale), int(ref.height * scale)
        ref_r = ref.resize((rw, rh), Image.Resampling.LANCZOS)
        ox, oy = 800, 32
        card.paste(ref_r, (ox, oy), ref_r)
        d.text((ox, 8), "TARGET REFERENCE (BlazBlue Es Dash/Run Analysis)", fill=(24, 26, 38))
        # Annotate Es reference mechanics cleanly on the right!
        tx = ox + rw + 18
        notes = [
            "1. Torso Lean: ~62 deg (Horizontal Arrow!)",
            "2. Weapon: TWO-HANDED low-angle spear",
            "   (~16.5 deg above horiz, parallel to torso)",
            "   - Front hand: Pommel under chest",
            "   - Back hand: Pivot/Guard beside waist",
            "3. Legs: True Side-Profile 136 deg split",
            "   - Rear leg kicks STRAIGHT HORIZONTAL!",
            "   - Front leg reaches far forward (+54d)",
            "4. Coat/Skirt: Huge horizontal drag cone",
            "   bridging torso & flying back leg!",
        ]
        for ni, line in enumerate(notes):
            d.text((tx, 34 + ni * 19), line, fill=(36, 40, 56))
    return card


def main():
    frames = [render_es_frame(i) for i in range(8)]
    card = draw_standing_proportion_card()

    # Contact Sheet: Top Proportion+Ref Card + 2x4 8-Frame Blocking Grid
    W_SHEET = CW * 4
    H_SHEET = card.height + CH * 2 + 36
    sheet = Image.new("RGB", (W_SHEET, H_SHEET), STUDIO_BG)
    sd = ImageDraw.Draw(sheet)
    sheet.paste(card, (0, 0))
    sd.line([(0, card.height), (W_SHEET, card.height)], fill=(170, 176, 190), width=2)
    sd.text(
        (14, card.height + 10),
        "OL 4.3-HEAD ES-STYLE ARMED RUN STICK-FIGURE BLOCKING (8f / 65ms = 15.4fps) | Cyan=Near Limb, Amber=Far Limb | Exact OL 4.3H Proportions",
        fill=(24, 26, 38),
    )

    y0 = card.height + 36
    for i, fr in enumerate(frames):
        r, c = divmod(i, 4)
        sheet.paste(fr, (c * CW, y0 + r * CH))
        sd.rectangle([c * CW, y0 + r * CH, (c + 1) * CW - 1, y0 + (r + 1) * CH - 1], outline=(194, 200, 212))

    sheet_out = ART / "ol_43head_run_es_stick_sheet_v3.jpg"
    sheet.save(sheet_out, quality=92, subsampling=0)
    frames[0].save(ART / "ol_43head_run_es_stick_1x_v3.gif", save_all=True, append_images=frames[1:], duration=65, loop=0)
    frames[0].save(ART / "ol_43head_run_es_stick_slow_v3.gif", save_all=True, append_images=frames[1:], duration=160, loop=0)
    print(f"ES_STICK_OK: {sheet_out} ({sheet_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
