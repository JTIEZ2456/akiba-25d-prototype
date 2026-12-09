"""
OL 4.3-Head Mode B — Step 4A: 10-Frame High-Speed Low-Crouch Sprint Stick-Figure Blocking (2B / Bunny-Girl Style)
Maps the exact approved 10-frame (60ms/f = 16.7 FPS) 2B / Bunny-Girl Double-Peak Knee Wave & Flat-Top Rail
onto 4.3-head OL proportions with:
  - Steady low crouch (40..44 deg forward lean), Head 100% upright on razor-flat horizontal rail (<=3px bob)
  - Double-peak knee wave: Front Fold(96d) -> Shin Whip-Out(32d) -> Wide Flat Strike(16d) -> Absorb(62d) ->
    Passing(18d) -> STRAIGHT Tip-Toe Push-Off(2d) -> Horiz Kick(36d) -> High Curl(58d) -> Heel-to-Butt(80d) -> Tight Tuck(92d)
  - Near/Back Hand (Cyan) swept back gripping S1 (0.95x) Giant Scissors handle, blades trailing back-up (~150 deg)!
  - Far/Front Hand (Amber) 100% empty-handed pumping fast & wide out in front!
  - Flowing cool-white/violet trench coat tails & long dark-purple hair streaming backward in S-wave!
Outputs (bright #EAECEF studio backdrop, pure-ASCII <500KB):
  - ol_43head_run_stick_sheet_v1.jpg (10-frame blocking contact sheet with beat labels & height rails)
  - ol_43head_run_stick_1x_v1.gif (60ms/f real-time 16.7fps)
  - ol_43head_run_stick_slow_v1.gif (150ms/f 0.4x slow-mo)
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
OUT_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\qa_run")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CW, CH = 360, 260
GROUND_Y = 224.0
CX = 178.0

# 4.3-Head OL Proportions (total standing height ~155px: Head=36px, Torso=46px, Thigh=36px, Shin=34px, Heel=6px)
HEAD_R = 17.5
TORSO_L = 44.0
THIGH_L = 37.0
SHIN_L  = 35.0
UARM_L  = 24.0
FARM_L  = 22.0
SCISSOR_LEN = 147.0  # Exact S1 = 0.95x standing height!

# Exact 10-frame 2B / Bunny-Girl Approved Sprint Kinematics Table (60ms/f)
# Tuple: (label, air_px, lean_deg,
#         th_n_fwd, kn_n_flex, fm_n, th_f_fwd, kn_f_flex, fm_f,
#         ua_n_back, el_n_fwd, ua_f_fwd, el_f_fwd,
#         sc_trail_deg, coat_deg, hair_deg, fx)
# Convention:
#   th_*_fwd: + = thigh forward (+X), - = thigh backward (-X) from straight down
#   kn_*_flex: + = knee bent backward (heel curls behind knee)
#   ua_n_back: + = Near arm swept BACKWARD (-X) from straight down; el_n_fwd: elbow forward bend
#   ua_f_fwd: + = Far arm swung FORWARD (+X), - = BACKWARD (-X) from straight down; el_f_fwd: + = elbow bent forward
#   sc_trail_deg: angle of scissor blades in screen coords (+X=0, +Y=down; -152 deg = UP-BACK behind her!)
OL_RUN_10F = [
    ("f01 DRIVE\nFar Push | Near Fold",    1.5, 41.0,  +48, 96, "lift",    -48,  2, "tiptoe",  +48, +18,  +76, +58, -152.0, -64, -74, ("push_f",)),
    ("f02 FLIGHT\nWhip-Out | Max Wide!",   4.5, 40.0,  +46, 32, "lift",    -56, 36, "lift",    +42, +14,  +84, +46, -154.0, -60, -70, None),
    ("f03 CONTACT\nNear Strike | Hi Curl", 0.0, 41.0,  +36, 16, "flat",    -54, 58, "lift",    +46, +18,  +36, +66, -151.5, -62, -72, ("stomp_n",)),
    ("f04 DOWN\nNear Absorb | Heel Peak",  0.0, 44.0,  +28, 62, "flat",    -46, 80, "lift",    +54, +22,  -22, +68, -148.0, -68, -78, None),
    ("f05 PASSING\nTight Coil!",           0.0, 44.0,  -24, 18, "flat",    +16, 92, "lift",    +58, +22,  -56, +54, -147.0, -66, -76, None),

    ("f06 DRIVE\nNear Push | Far Fold",    1.5, 41.0,  -48,  2, "tiptoe",  +48, 96, "lift",    +56, +22,  -72, +44, -147.5, -64, -74, ("push_n",)),
    ("f07 FLIGHT\nFar Whip | Max Wide!",   4.5, 40.0,  -56, 36, "lift",    +46, 32, "lift",    +52, +20,  -78, +38, -149.0, -60, -70, None),
    ("f08 CONTACT\nFar Strike | Hi Curl",  0.0, 41.0,  -54, 58, "lift",    +36, 16, "flat",    +48, +18,  -28, +62, -150.5, -62, -72, ("stomp_f",)),
    ("f09 DOWN\nFar Absorb | Heel Peak",   0.0, 44.0,  -46, 80, "lift",    +28, 62, "flat",    +44, +16,  +30, +66, -152.0, -68, -78, None),
    ("f10 PASSING\nTight Coil!",           0.0, 44.0,  +16, 92, "lift",    -24, 18, "flat",    +42, +16,  +64, +58, -152.5, -66, -76, None),
]


def rad(d):
    return math.radians(d)


def down_vec(p0, length, fwd_deg):
    a = rad(fwd_deg)
    return (p0[0] + length * math.sin(a), p0[1] + length * math.cos(a))


def up_vec(p0, length, fwd_deg):
    a = rad(fwd_deg)
    return (p0[0] + length * math.sin(a), p0[1] - length * math.cos(a))


def thick_line(draw, p0, p1, col, w=5):
    draw.line([p0, p1], fill=col, width=w)
    r = w / 2.0
    for p in (p0, p1):
        draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def foot_pts(ankle, fm):
    ax, ay = ankle
    if fm == "flat":
        return (ax - 5, ay + 5), (ax + 14, ay + 5), ay + 5
    elif fm == "tiptoe":
        return (ax - 4, ay - 2), (ax + 10, ay + 12), ay + 12
    else:
        return (ax - 4, ay + 3), (ax + 11, ay + 8), ay + 8


def draw_scissors(draw, grip_pt, trail_deg):
    # trail_deg ~ -150 deg -> blades point UP-BACK (-X, -Y), handles extend slightly forward-down
    a = rad(trail_deg)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux

    def pt(s, n=0.0):
        return (grip_pt[0] + ux * s + px * n, grip_pt[1] + uy * s + py * n)

    # Asymmetrical handle loops near grip_pt (s = -24 .. +14)
    draw.ellipse([pt(-14, -7)[0]-7, pt(-14, -7)[1]-7, pt(-14, -7)[0]+7, pt(-14, -7)[1]+7], outline=(95, 58, 175), width=3)
    draw.polygon([pt(-18, 2), pt(-10, 14), pt(+10, 12), pt(+14, 2)], outline=(42, 46, 60), fill=(120, 92, 185))
    # Hex pivot bolt at s = +24
    pv = pt(24, 0)
    # Long tapered closed twin gunmetal/silver blades from s=+24 to s=+128 (total 147px = 0.95x OL!)
    blade_poly = [pt(20, -7), pt(126, -1), pt(126, +1), pt(20, +7)]
    draw.polygon(blade_poly, fill=(118, 126, 142), outline=(28, 30, 42))
    draw.line([pt(24, 0), pt(118, 0)], fill=(138, 86, 224), width=2)  # Violet fuller line!
    draw.ellipse([pv[0]-5, pv[1]-5, pv[0]+5, pv[1]+5], fill=(138, 86, 224), outline=(25, 25, 36), width=2)


def render_frame(idx):
    row = OL_RUN_10F[idx]
    (label, air_px, lean, th_n, kn_n, fm_n, th_f, kn_f, fm_f,
     ua_n_back, el_n_fwd, ua_f_fwd, el_f_fwd, sc_deg, coat_deg, hair_deg, fx) = row

    im = Image.new("RGB", (CW, CH), (234, 236, 239))  # Bright #EAECEF studio backdrop!
    draw = ImageDraw.Draw(im)

    # Reference rails: Ground + Head-Top Flat Rail (demonstrates <=3px 2B flat-top bob!)
    draw.line([(10, GROUND_Y), (CW - 10, GROUND_Y)], fill=(150, 156, 168), width=2)
    draw.line([(10, 92), (CW - 10, 92)], fill=(195, 200, 212), width=1)
    draw.text((12, 78), "HEAD FLAT RAIL", fill=(130, 136, 150))

    # Tentative pelvis position -> compute exact grounded foot bottom
    hip0 = (CX + 8.0, 152.0)
    kn_n0 = down_vec(hip0, THIGH_L, th_n)
    an_n0 = down_vec(kn_n0, SHIN_L, th_n - kn_n)
    _, _, bot_n0 = foot_pts(an_n0, fm_n)

    kn_f0 = down_vec(hip0, THIGH_L, th_f)
    an_f0 = down_vec(kn_f0, SHIN_L, th_f - kn_f)
    _, _, bot_f0 = foot_pts(an_f0, fm_f)

    cands = []
    if fm_n != "lift":
        cands.append(bot_n0)
    if fm_f != "lift":
        cands.append(bot_f0)
    if not cands:
        cands = [bot_n0, bot_f0]
    dy = (GROUND_Y - air_px) - max(cands)
    # Clamp pelvis gently into 2B flat corridor (max ~5px total vertical swing!)
    dy = max(-6.0, min(6.0, dy))

    hip = (hip0[0], hip0[1] + dy)
    sh  = up_vec(hip, TORSO_L, lean)
    head_c = (sh[0] + 6.0, sh[1] - HEAD_R - 2.0)

    # Recompute legs from grounded hip
    p_kn_n = down_vec(hip, THIGH_L, th_n)
    p_an_n = down_vec(p_kn_n, SHIN_L, th_n - kn_n)
    hl_n, to_n, _ = foot_pts(p_an_n, fm_n)

    p_kn_f = down_vec(hip, THIGH_L, th_f)
    p_an_f = down_vec(p_kn_f, SHIN_L, th_f - kn_f)
    hl_f, to_f, _ = foot_pts(p_an_f, fm_f)

    # Arms
    el_f = down_vec(sh, UARM_L, ua_f_fwd)
    ha_f = down_vec(el_f, FARM_L, ua_f_fwd + el_f_fwd)

    el_n = down_vec(sh, UARM_L, -ua_n_back)
    ha_n = down_vec(el_n, FARM_L, -ua_n_back + el_n_fwd)

    # 1) Flowing Long Hair & Cool-White / Violet-Lined Trench Coat streaming BACK behind body!
    h_mid = down_vec((head_c[0] - 8, head_c[1] + 2), 28, hair_deg)
    h_tip = down_vec(h_mid, 28, hair_deg - 10)
    thick_line(draw, (head_c[0] - 6, head_c[1] + 2), h_mid, (52, 42, 74), 9)
    thick_line(draw, h_mid, h_tip, (52, 42, 74), 7)

    c_mid = down_vec((hip[0] - 4, hip[1] - 6), 34, coat_deg)
    c_tip = down_vec(c_mid, 34, coat_deg - 8)
    draw.polygon([
        (sh[0] - 6, sh[1] + 6), (hip[0] - 6, hip[1] + 4),
        (c_mid[0], c_mid[1] + 10), (c_tip[0], c_tip[1] + 8),
        (c_tip[0] + 4, c_tip[1] - 8), (c_mid[0] + 4, c_mid[1] - 8)
    ], fill=(138, 92, 198), outline=(225, 228, 238))
    draw.line([(sh[0] - 6, sh[1] + 6), (c_mid[0] + 4, c_mid[1] - 8), (c_tip[0] + 4, c_tip[1] - 8)], fill=(250, 250, 255), width=4)

    # 2) Far Arm (Amber - Empty Front Pumping Hand!) & Far Leg (Dark Amber)
    thick_line(draw, sh, el_f, (215, 130, 30), 6)
    thick_line(draw, el_f, ha_f, (235, 152, 45), 5)
    thick_line(draw, hip, p_kn_f, (175, 96, 36), 7)
    thick_line(draw, p_kn_f, p_an_f, (150, 78, 28), 6)
    draw.line([hl_f, to_f], fill=(120, 56, 18), width=5)

    # 3) Torso + Head (100% upright 0.00 deg!)
    thick_line(draw, hip, sh, (42, 36, 56), 9)
    draw.ellipse([head_c[0]-HEAD_R, head_c[1]-HEAD_R, head_c[0]+HEAD_R, head_c[1]+HEAD_R],
                 fill=(252, 220, 206), outline=(36, 30, 48), width=3)
    # Eyes facing right
    draw.rectangle([head_c[0]+5, head_c[1]-4, head_c[0]+10, head_c[1]+2], fill=(116, 62, 192))

    # 4) Near Leg (Cyan/Teal - Front Layer!)
    thick_line(draw, hip, p_kn_n, (22, 156, 178), 7)
    thick_line(draw, p_kn_n, p_an_n, (16, 126, 148), 6)
    draw.line([hl_n, to_n], fill=(95, 52, 165), width=5)

    # 5) Trailing S1 Giant Scissors (gripped by Back/Near Hand!)
    draw_scissors(draw, ha_n, sc_deg)

    # 6) Near Arm (Cyan - Back Trailing Hand Gripping Scissors Handle!)
    thick_line(draw, sh, el_n, (20, 168, 208), 6)
    thick_line(draw, el_n, ha_n, (24, 192, 228), 5)
    draw.ellipse([ha_n[0]-5, ha_n[1]-5, ha_n[0]+5, ha_n[1]+5], fill=(248, 204, 186), outline=(28, 24, 38), width=2)

    # Ground FX badges
    if fx:
        tag = fx[0]
        if tag == "stomp_n":
            draw.ellipse([to_n[0]-14, GROUND_Y-3, to_n[0]+6, GROUND_Y+3], outline=(215, 130, 20), width=2)
            draw.text((to_n[0]-18, GROUND_Y+6), "STOMP", fill=(190, 100, 10))
        elif tag == "stomp_f":
            draw.ellipse([to_f[0]-14, GROUND_Y-3, to_f[0]+6, GROUND_Y+3], outline=(215, 130, 20), width=2)
            draw.text((to_f[0]-18, GROUND_Y+6), "STOMP", fill=(190, 100, 10))
        elif tag == "push_n":
            draw.text((to_n[0]-16, GROUND_Y+6), "PUSH!", fill=(18, 125, 160))
        elif tag == "push_f":
            draw.text((to_f[0]-16, GROUND_Y+6), "PUSH!", fill=(18, 125, 160))

    draw.text((10, 8), label, fill=(28, 30, 42))
    if air_px > 0:
        draw.text((CW - 92, 8), f"AIR +{air_px:.1f}px", fill=(140, 62, 200))
    return im


def main():
    frames = [render_frame(i) for i in range(10)]
    # 2x5 contact sheet
    sheet = Image.new("RGB", (CW * 5, CH * 2 + 44), (234, 236, 239))
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), "OL 4.3-HEAD ARMED RUN (10f / 60ms = 16.7fps) — BUNNY-GIRL / 2B LOW-CROUCH SPRINT BLOCKING | Cyan=Near(Scissors) Amber=Far(Empty Pump)", fill=(28, 30, 42))
    for i, fr in enumerate(frames):
        r, c = divmod(i, 5)
        sheet.paste(fr, (c * CW, 44 + r * CH))
        d.rectangle([c * CW, 44 + r * CH, (c + 1) * CW - 1, 44 + (r + 1) * CH - 1], outline=(196, 202, 212))

    sheet_out = ART / "ol_43head_run_stick_sheet_v1.jpg"
    sheet.save(sheet_out, quality=92, subsampling=0)
    frames[0].save(ART / "ol_43head_run_stick_1x_v1.gif", save_all=True, append_images=frames[1:], duration=60, loop=0)
    frames[0].save(ART / "ol_43head_run_stick_slow_v1.gif", save_all=True, append_images=frames[1:], duration=150, loop=0)
    print("STICK_BLOCKING_OK:", sheet_out, f"({sheet_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
