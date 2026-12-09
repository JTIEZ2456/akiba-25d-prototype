"""
OL 4.3-Head Mode B — Step 1:
1. Normalizes approved Banana 4.3-head pixel master (ol_stay_A_43head.jpg) onto 840x840
   (Feet at y=810, Head top at y=78, height=732px -> 1.60m) for BOTH Right & Left views.
2. Segments into 10 airtight, non-overlapping 3D volumetric layers with hidden-joint extensions:
   HairBack -> Coat_InnerBack -> Coat_R -> Arm_Far -> Leg_Far -> Leg_Near -> Coat_L -> Torso -> Arm_Near -> Head
   (Order automatically mirrored for Left view!)
3. Extracts the 2 articulated industrial asymmetrical Giant Scissors halves (Scissor_Blade_C & Scissor_Blade_D)
   directly from ol_scissors_asym_final.jpg's Open view, centered at the exact hex pivot bolt and rotated to 0-deg vertical!
4. Saves QA inspection sheet (qa_step1_ol_parts.png) to verify every part before 3D sculpting.
"""
import os
import json
import math
from collections import deque
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
PARTS_DIR = WORK_DIR / "parts"
SCISSORS_DIR = WORK_DIR / "scissors"
QA_DIR = WORK_DIR / "qa"
for d in (PARTS_DIR / "right", PARTS_DIR / "left", SCISSORS_DIR, QA_DIR):
    d.mkdir(parents=True, exist_ok=True)

S = 840
CHAR_H_PX = 732
FOOT_Y_PX = 810
PX_TO_M = 1.60 / float(CHAR_H_PX)  # 1.60m standing character height

# ------------------------------------------------------------------------------
# 1. NORMALIZE 4.3-HEAD OL PIXEL MASTER (RIGHT-FACING & LEFT-FACING)
# ------------------------------------------------------------------------------
im_raw = Image.open(ART / "ol_stay_A_43head.jpg").convert("RGB")
arr_raw = np.array(im_raw)
RH0, RW0, _ = arr_raw.shape
bg_col = np.median(arr_raw[0:12, 0:12].reshape(-1, 3), axis=0)
dist_bg = np.max(np.abs(arr_raw.astype(float) - bg_col), axis=2)
# Flood-fill ONLY pure uniform flat #1C1E26 background (tol=9) so dark ankle strap & hair outlines NEVER break!
is_bg_cand = dist_bg <= 9
vis0 = np.zeros((RH0, RW0), dtype=bool)
q0 = deque()
for x in range(RW0):
    if is_bg_cand[0, x]: vis0[0, x] = True; q0.append((0, x))
    if is_bg_cand[RH0-1, x]: vis0[RH0-1, x] = True; q0.append((RH0-1, x))
for y in range(RH0):
    if is_bg_cand[y, 0]: vis0[y, 0] = True; q0.append((y, 0))
    if is_bg_cand[y, RW0-1]: vis0[y, RW0-1] = True; q0.append((y, RW0-1))
while q0:
    cy, cx = q0.popleft()
    for ny, nx in ((cy-1, cx), (cy+1, cx), (cy, cx-1), (cy, cx+1)):
        if 0 <= ny < RH0 and 0 <= nx < RW0 and not vis0[ny, nx] and is_bg_cand[ny, nx]:
            vis0[ny, nx] = True
            q0.append((ny, nx))
fg_raw = ~vis0
# Also clear enclosed triangle between coat hem and floor (if pure bg dist <= 12)
fg_raw = ndimage.binary_fill_holes(fg_raw)
# Re-open genuine exterior pockets between legs & under arms (already visited by flood-fill since open to bottom!)
fg_raw &= (~vis0)
lbl, nlbl = ndimage.label(fg_raw)
sizes = ndimage.sum(fg_raw, lbl, range(1, nlbl + 1))
# Keep ALL substantial components >= 120px (prevents dropping shoe if thin dark ankle strap touches bg)
fg_clean = np.zeros_like(fg_raw)
for ci, szi in enumerate(sizes, 1):
    if szi >= 120 or szi == sizes.max():
        fg_clean |= (lbl == ci)
fg_raw = fg_clean
ys, xs = np.where(fg_raw)
x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

tight_rgb = im_raw.crop((x0, y0, x1 + 1, y1 + 1))
tight_m   = Image.fromarray((fg_raw[y0:y1+1, x0:x1+1] * 255).astype(np.uint8), mode="L")

scale = CHAR_H_PX / float(tight_rgb.height)
nw = int(round(tight_rgb.width * scale))
rs_left_rgb = tight_rgb.resize((nw, CHAR_H_PX), Image.Resampling.NEAREST)
rs_left_m   = tight_m.resize((nw, CHAR_H_PX), Image.Resampling.NEAREST)

# Base canvas for RIGHT-facing (flipped from ol_stay_A_43head which leans slightly left)
rs_right_rgb = rs_left_rgb.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
rs_right_m   = rs_left_m.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

def make_canvas(rgb_crop, mask_crop):
    c_rgb = Image.new("RGB", (S, S), (28, 30, 38))
    c_m   = Image.new("L", (S, S), 0)
    ox = (S - rgb_crop.width) // 2
    oy = FOOT_Y_PX - CHAR_H_PX
    c_rgb.paste(rgb_crop, (ox, oy), mask_crop)
    c_m.paste(mask_crop, (ox, oy))
    return c_rgb, np.array(c_m) > 128

right_rgb_im, right_fg = make_canvas(rs_right_rgb, rs_right_m)
left_rgb_im,  left_fg  = make_canvas(rs_left_rgb,  rs_left_m)

right_rgb_im.save(WORK_DIR / "master_right_840.png")
left_rgb_im.save(WORK_DIR / "master_left_840.png")

# ------------------------------------------------------------------------------
# 2. SEGMENT RIGHT-FACING MASTER INTO 10 AIRTIGHT SEMANTIC PARTS
# ------------------------------------------------------------------------------
# Coordinates verified directly on scratch/ol_840_grid.png (Right-Facing)!
arr = np.array(right_rgb_im)
r = arr[:, :, 0].astype(int)
g = arr[:, :, 1].astype(int)
b = arr[:, :, 2].astype(int)
yy, xx = np.indices((S, S))

# Color classifiers for OL D2 palette
# Warm skin / pantyhose brown-gray: R > B - 4 (legs & hands & face)
is_warm_skin = (r > 155) & (g > 110) & (r - b >= 12)
is_pantyhose = (r >= 52) & (r <= 145) & (g >= 38) & (g <= 118) & (b >= 36) & (b <= 115) & ((r - b) >= 0)
is_white_coat = (r >= 175) & (g >= 175) & (b >= 190) & (np.abs(r - g) <= 28)
is_lav_lining = (b >= 130) & (r >= 85) & (b - g >= 28) & (r - g >= 8)
is_dark_hair  = (r <= 95) & (g <= 85) & (b <= 125) & (b >= g)

def poly_mask(pts):
    im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    return np.array(im) > 128

# Precise non-overlapping semantic polygons (Right-Facing: Near=viewer-left, Far=viewer-right)
m_head = right_fg & poly_mask([
    (315, 65), (520, 65), (520, 240), (495, 272), (345, 272), (315, 240)
])
# Also include the two cheek-framing dark hime sidelocks hanging slightly below y=272? Keep chin clean at y=272 so choker sits on Torso!
# HairBack: long dark+purple hair behind shoulders/arms (strictly outside Head & Torso!)
m_hair_back = right_fg & (~m_head) & (
    poly_mask([(225, 215), (365, 215), (355, 385), (225, 385)]) |
    poly_mask([(475, 215), (585, 215), (585, 385), (485, 385)])
) & (is_dark_hair | is_lav_lining)

# Torso: choker, white OL blouse, lavender tie, black double waist belt, deep purple laced micro skirt (y=268..522, x=352..502)
m_torso = right_fg & (~m_head) & (~m_hair_back) & poly_mask([
    (352, 268), (500, 268), (506, 365), (512, 465), (508, 524),
    (348, 524), (346, 455), (348, 360)
])

# Arm_Near (viewer-left arm = her right arm): tightly follows sleeve underside crease so Coat_L NEVER sticks to sleeve!
m_arm_near = right_fg & (~m_head) & (~m_hair_back) & (~m_torso) & (
    poly_mask([
        (190, 345), (295, 278), (355, 278), (350, 368),
        (308, 430), (274, 488), (190, 520), (190, 440)
    ]) | (is_warm_skin & (xx <= 288) & (yy >= 448) & (yy <= 525))
)

# Arm_Far (viewer-right arm = her left arm): tightly follows sleeve underside crease so Coat_R NEVER sticks to forearm!
m_arm_far = right_fg & (~m_head) & (~m_hair_back) & (~m_torso) & (
    poly_mask([
        (498, 278), (548, 278), (650, 435), (650, 520),
        (572, 518), (548, 455), (512, 395), (498, 368)
    ]) | (is_warm_skin & (xx >= 565) & (yy >= 448) & (yy <= 525))
)

# Split Arm_Near cleanly into Sleeve (up to white cuff) + Open Hand (splayed fingers) so Armed poses swap to a 3D clenched fist!
m_hand_near_open = m_arm_near & (is_warm_skin & (xx <= 286) & (yy >= 448) & (yy <= 526))
m_hand_near_open |= (m_arm_near & ndimage.binary_dilation(m_hand_near_open, iterations=6) & (xx <= 278) & (yy >= 452))
m_arm_near = m_arm_near & (~m_hand_near_open)

# Coat_L (viewer-left coat front/tail below arm — now cleanly owns the vertical white coat lapel below armpit!)
m_coat_l = right_fg & (~m_head) & (~m_hair_back) & (~m_torso) & (~m_arm_near) & (~m_hand_near_open) & poly_mask([
    (190, 420), (355, 362), (378, 520), (310, 665), (260, 710), (190, 710)
]) & (~is_pantyhose)

# Coat_R (viewer-right coat front/tail below arm — now cleanly owns the vertical white coat lapel below far armpit!)
m_coat_r = right_fg & (~m_head) & (~m_hair_back) & (~m_torso) & (~m_arm_far) & poly_mask([
    (498, 365), (562, 435), (650, 620), (650, 705), (570, 705), (508, 555)
]) & (~is_pantyhose)

# Leg_Near (viewer-left leg + thigh tear + full purple heel down to y=820)
m_leg_near = right_fg & (~m_torso) & (~m_coat_l) & poly_mask([
    (320, 505), (428, 505), (428, 575), (345, 710), (335, 825), (235, 825), (235, 700)
]) & (~is_white_coat) & (~(is_lav_lining & (yy < 720)))
m_leg_near |= (right_fg & (xx >= 386) & (xx <= 428) & (yy >= 512) & (yy <= 560) & (~m_torso))

# Leg_Far (viewer-right leg + full purple heel down to y=820)
m_leg_far = right_fg & (~m_torso) & (~m_coat_r) & poly_mask([
    (430, 505), (538, 505), (645, 725), (645, 825), (520, 825), (490, 680), (430, 570)
]) & (~is_white_coat) & (~(is_lav_lining & (yy < 720)))

# Coat_InnerBack (strictly center lavender inner coat lining behind legs y=495..665)
assigned = m_head | m_hair_back | m_torso | m_arm_near | m_hand_near_open | m_arm_far | m_coat_l | m_coat_r | m_leg_near | m_leg_far
m_coat_inner = right_fg & (~assigned) & (yy >= 490) & (yy <= 670) & (xx >= 285) & (xx <= 565)

# Clean any stray unassigned/tiny islands by assigning any remaining foreground pixels to nearest part
PART_LIST = [
    "HairBack", "Coat_InnerBack", "Coat_R", "Arm_Far",
    "Leg_Far", "Leg_Near", "Coat_L", "Torso", "Arm_Near", "Hand_Open_Near", "Head"
]
raw_masks_r = {
    "HairBack": m_hair_back,
    "Coat_InnerBack": m_coat_inner,
    "Coat_R": m_coat_r,
    "Arm_Far": m_arm_far,
    "Leg_Far": m_leg_far,
    "Leg_Near": m_leg_near,
    "Coat_L": m_coat_l,
    "Torso": m_torso,
    "Arm_Near": m_arm_near,
    "Hand_Open_Near": m_hand_near_open,
    "Head": m_head,
}

# Reassign any stray tiny (<30px) disconnected fragments into the nearest valid part
part_id_map = np.full((S, S), -1, dtype=int)
for idx, pname in enumerate(PART_LIST):
    m = raw_masks_r[pname].copy()
    # Keep components >= 40px
    ll, nn = ndimage.label(m)
    if nn > 1:
        sz = ndimage.sum(m, ll, range(1, nn + 1))
        keep = np.zeros_like(m)
        for ci, szi in enumerate(sz, 1):
            if szi >= 40 or szi == sz.max():
                keep |= (ll == ci)
        m = keep
    part_id_map[m] = idx

# Fill any unassigned right_fg pixel from nearest assigned part!
unassigned = right_fg & (part_id_map < 0)
if unassigned.any():
    _, nearest_idx = ndimage.distance_transform_edt(part_id_map < 0, return_indices=True)
    part_id_map[unassigned] = part_id_map[nearest_idx[0][unassigned], nearest_idx[1][unassigned]]

# Rebuild clean exclusive masks + hidden-joint overlaps so NO gaps appear when joints rotate!
def pad_tex_edt(rgb_arr, src_mask):
    """EDT bleed strictly from src_mask pixels to avoid foreign part color bleed."""
    _, idx = ndimage.distance_transform_edt(~src_mask, return_indices=True)
    return rgb_arr[idx[0], idx[1]]

def build_and_save_view(view_name, rgb_im, id_map):
    out_dir = PARTS_DIR / view_name
    rgb_arr = np.array(rgb_im)
    saved_masks = {}
    for idx, pname in enumerate(PART_LIST):
        base_m = (id_map == idx)
        # Add smart hidden-joint extensions (strictly behind front parts!) so moving joints never gap
        ext_m = base_m.copy()
        if pname == "Arm_Near":
            # Extend shoulder ball cleanly into Torso socket (+18px right/up)
            ext_m |= (ndimage.binary_dilation(base_m, iterations=14) & (id_map == PART_LIST.index("Torso")) & (yy <= 365))
        elif pname == "Arm_Far":
            ext_m |= (ndimage.binary_dilation(base_m, iterations=14) & (id_map == PART_LIST.index("Torso")) & (yy <= 365))
        elif pname in ("Leg_Near", "Leg_Far"):
            # Extend upper thigh cleanly under purple skirt (+24px up!)
            shifted = np.zeros_like(base_m)
            shifted[:-24, :] = base_m[24:, :]
            ext_m |= (shifted & (id_map == PART_LIST.index("Torso")) & (yy >= 465))
        elif pname == "Coat_InnerBack":
            # Extend smoothly behind legs & under skirt so legs swinging never show a void in inner coat!
            ext_m |= poly_mask([(310, 495), (545, 495), (565, 648), (285, 648)]) if view_name == "right" else poly_mask([(295, 495), (530, 495), (555, 648), (275, 648)])
        elif pname == "Coat_L":
            # Extend upper edge slightly up behind Arm_Near sleeve so lifting arm leaves ZERO gap!
            ext_m |= (ndimage.binary_dilation(base_m, iterations=12) & (id_map == PART_LIST.index("Arm_Near")) & (yy >= 340))
        elif pname == "Coat_R":
            ext_m |= (ndimage.binary_dilation(base_m, iterations=12) & (id_map == PART_LIST.index("Arm_Far")) & (yy >= 340))
        elif pname == "HairBack":
            # Extend ONLY strictly INWARD behind Head/Torso (NEVER dilate outward into empty air behind ear/shoulder!)
            inward_zone = (id_map == PART_LIST.index("Head")) | (id_map == PART_LIST.index("Torso"))
            ext_m |= (ndimage.binary_dilation(base_m, iterations=14) & inward_zone & (yy >= 200) & (yy <= 345))

        # For Coat_L, Coat_R, Coat_InnerBack: strip any baked-on 8px dark thigh outline pixels along Leg boundaries
        # so swaying coat lining NEVER carries a ghost black leg outline!
        tex_src = base_m.copy()
        if pname in ("Coat_L", "Coat_R", "Coat_InnerBack"):
            legs_m = (id_map == PART_LIST.index("Leg_Near")) | (id_map == PART_LIST.index("Leg_Far"))
            near_leg_rim = ndimage.binary_dilation(legs_m, iterations=18)
            # Strip dark outline pixels near legs (luma < 96) strictly from texture source before EDT pad!
            luma_arr = 0.299 * rgb_arr[:, :, 0] + 0.587 * rgb_arr[:, :, 1] + 0.114 * rgb_arr[:, :, 2]
            cleaned = tex_src & (~(near_leg_rim & (luma_arr < 96)))
            if cleaned.sum() > 200:
                tex_src = cleaned
        tex_pad = pad_tex_edt(rgb_arr, tex_src)
        Image.fromarray((ext_m * 255).astype(np.uint8), mode="L").save(out_dir / f"{pname}_mask.png")
        Image.fromarray(tex_pad, mode="RGB").save(out_dir / f"{pname}_tex.png")
        saved_masks[pname] = ext_m
    return saved_masks

# Save RIGHT view
masks_r = build_and_save_view("right", right_rgb_im, part_id_map)
# Save LEFT view (exact horizontal flip of part_id_map, swapping L/R arm & leg & coat semantic roles cleanly!)
id_map_l = np.fliplr(part_id_map).copy()
# On left view, viewer-right is Arm_Near/Leg_Near/Coat_L (still same semantic Near/Far since it's flipped!)
masks_l = build_and_save_view("left", left_rgb_im, id_map_l)

# ------------------------------------------------------------------------------
# 3. EXTRACT THE 2 ARTICULATED INDUSTRIAL ASYMMETRICAL GIANT SCISSORS BLADES
# ------------------------------------------------------------------------------
# Use Left third (Open ~40 deg) of ol_scissors_asym_final.jpg so the 2 blades only cross at the central pivot!
sc_im = Image.open(ART / "ol_scissors_asym_final.jpg").convert("RGB")
SW, SH = sc_im.size
open_crop = sc_im.crop((0, 0, int(SW * 0.36), SH))
o_arr = np.array(open_crop)
OH, OW, _ = o_arr.shape

# Flood-fill light studio background cleanly
bg_s = np.median(np.vstack([o_arr[0:8, 0:8].reshape(-1, 3), o_arr[-8:, -8:].reshape(-1, 3)]), axis=0)
dist_s = np.max(np.abs(o_arr.astype(float) - bg_s), axis=2)
is_bg_s = dist_s <= 18
vis = np.zeros((OH, OW), dtype=bool)
q = deque()
for x in range(OW):
    if is_bg_s[0, x]: vis[0, x] = True; q.append((0, x))
    if is_bg_s[OH-1, x]: vis[OH-1, x] = True; q.append((OH-1, x))
for y in range(OH):
    if is_bg_s[y, 0]: vis[y, 0] = True; q.append((y, 0))
    if is_bg_s[y, OW-1]: vis[y, OW-1] = True; q.append((y, OW-1))
while q:
    cy, cx = q.popleft()
    for ny, nx in ((cy-1, cx), (cy+1, cx), (cy, cx-1), (cy, cx+1)):
        if 0 <= ny < OH and 0 <= nx < OW and not vis[ny, nx] and is_bg_s[ny, nx]:
            vis[ny, nx] = True
            q.append((ny, nx))
sc_fg = (~vis) & (~(dist_s <= 7))

# Find exact center of the central purple-ring hexagonal pivot bolt!
# Pivot sits near the vertical middle (y ~ 40%..55% of OH) where purple ring exists around the waist of the X!
oy_i, ox_i = np.indices((OH, OW))
# Purple anodized pivot ring: B > G + 25 and R > G + 10 in central band y=0.38..0.55
is_purp_piv = sc_fg & (oy_i > OH * 0.38) & (oy_i < OH * 0.56) & (o_arr[:,:,2].astype(int) - o_arr[:,:,1].astype(int) > 25) & (o_arr[:,:,0].astype(int) - o_arr[:,:,1].astype(int) > 10)
pys, pxs = np.where(is_purp_piv)
piv_x, piv_y = float(np.median(pxs)), float(np.median(pys))
print(f"SCISSORS PIVOT DETECTED: ({piv_x:.1f}, {piv_y:.1f}) in {OW}x{OH}")

# Separate Blade_C (Upper-Left C-thumb handle + Lower-Right blade) vs Blade_D (Upper-Right D-loop handle + Lower-Left blade)!
# For every pixel relative to pivot (dx, dy):
# - Above pivot (dy < -12): dx < 0 belongs to Blade_C, dx >= 0 belongs to Blade_D
# - Below pivot (dy > +12): dx >= 0 belongs to Blade_C, dx < 0 belongs to Blade_D
# - Inside central pivot circle (r <= 24): shared pivot hub (belongs to both for watertight overlap!)
dx = ox_i - piv_x
dy = oy_i - piv_y
r_piv = np.hypot(dx, dy)
blade_c_raw = sc_fg & ((r_piv <= 22) | ((dy <= 0) & (dx <= 2)) | ((dy > 0) & (dx >= -2)))
blade_d_raw = sc_fg & ((r_piv <= 22) | ((dy <= 0) & (dx >= -2)) | ((dy > 0) & (dx <= 2)))

# Measure exact opening half-angle of each blade from its lower blade axis (dy > 60)
def blade_angle_deg(m_bool):
    ys_b, xs_b = np.where(m_bool & (dy > 50))
    # Median line from pivot to lower blade centroid
    vx = float(np.mean(xs_b) - piv_x)
    vy = float(np.mean(ys_b) - piv_y)
    # Angle from straight down (+Y): atan2(vx, vy)
    return math.degrees(math.atan2(vx, vy))

ang_c = blade_angle_deg(blade_c_raw)  # positive (~ +19 deg right of down)
ang_d = blade_angle_deg(blade_d_raw)  # negative (~ -19 deg left of down)
print(f"BLADE ANGLES FROM DOWN: C={ang_c:.2f} deg, D={ang_d:.2f} deg")

# Rotate each blade around pivot to EXACT straight vertical (blade tip pointing UP along -Y in image -> +Z in Blender!)
# Canvas 840x840 with pivot placed at (420, 480) -> ZERO tip clipping for needle blades OR handles!
SC_CANVAS = 840
PIV_CX, PIV_CY = 420, 480
def align_blade_vertical(m_bool, ang_from_down, closed_bias_deg, name):
    pad_rgb = pad_tex_edt(o_arr, m_bool)
    rgba = np.dstack([pad_rgb, (m_bool * 255).astype(np.uint8)])
    src_im = Image.fromarray(rgba, mode="RGBA")
    big = Image.new("RGBA", (SC_CANVAS, SC_CANVAS), (0, 0, 0, 0))
    big.paste(src_im, (int(round(PIV_CX - piv_x)), int(round(PIV_CY - piv_y))))
    rot_deg = 180.0 - ang_from_down + closed_bias_deg
    rot_im = big.rotate(rot_deg, resample=Image.Resampling.BICUBIC, center=(PIV_CX, PIV_CY))
    ra = np.array(rot_im)
    m_rot = ra[:, :, 3] > 128
    tex_rot = pad_tex_edt(ra[:, :, :3], m_rot)
    Image.fromarray((m_rot * 255).astype(np.uint8), mode="L").save(SCISSORS_DIR / f"{name}_mask.png")
    Image.fromarray(tex_rot, mode="RGB").save(SCISSORS_DIR / f"{name}_tex.png")
    ys_r, xs_r = np.where(m_rot)
    print(f"  {name}: vertical bbox y={ys_r.min()}..{ys_r.max()} (len={ys_r.max()-ys_r.min()+1}px), pivot=({PIV_CX},{PIV_CY})")
    return rot_im, m_rot, int(ys_r.min()), int(ys_r.max())

# Tight ±1.8 deg bias closes blade tips cleanly together while keeping C-ring & D-loop readable!
rot_c, mc_rot, c_y0, c_y1 = align_blade_vertical(blade_c_raw, ang_c, +1.8, "Scissor_Blade_C")
rot_d, md_rot, d_y0, d_y1 = align_blade_vertical(blade_d_raw, ang_d, -1.8, "Scissor_Blade_D")

# Compute exact pixel-to-meter scale for Giant Scissors so total closed length = EXACT S1 (0.95 * 1.60m = 1.52m)!
sc_len_px = max(c_y1, d_y1) - min(c_y0, d_y0) + 1
S1_LEN_M = 0.95 * 1.60  # 1.52 meters (EXACT S1!)
SC_PX_TO_M = S1_LEN_M / float(sc_len_px)
meta = {
    "char_canvas": S,
    "char_height_px": CHAR_H_PX,
    "char_height_m": 1.60,
    "char_foot_y_px": FOOT_Y_PX,
    "char_px_to_m": PX_TO_M,
    "weapon_scale_preset": "S1 (0.95x)",
    "weapon_length_m": S1_LEN_M,
    "scissor_canvas": SC_CANVAS,
    "scissor_pivot_px": [PIV_CX, PIV_CY],
    "scissor_len_px": int(sc_len_px),
    "scissor_px_to_m": SC_PX_TO_M,
    "parts": PART_LIST,
}
with open(WORK_DIR / "ol_meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2)

# ------------------------------------------------------------------------------
# 4. BUILD QA VISUAL SHEET (10 BODY PARTS + HINGED SCISSORS CLOSED & OPEN 45 DEG)
# ------------------------------------------------------------------------------
PAL = [
    (220, 80, 160), (140, 110, 230), (180, 210, 240), (70, 130, 235),
    (160, 90, 220), (60, 210, 140), (230, 240, 255), (245, 165, 50),
    (50, 215, 240), (255, 140, 120), (255, 225, 70)
]
vis_seg = np.full((S, S, 3), 24, dtype=np.uint8)
for idx, pname in enumerate(PART_LIST):
    vis_seg[part_id_map == idx] = PAL[idx]

# Test closed + 45-deg open re-assembly of our 2 extracted hinged blades!
sc_closed_test = Image.new("RGBA", (SC_CANVAS, SC_CANVAS), (28, 30, 38, 255))
sc_closed_test.alpha_composite(rot_d)
sc_closed_test.alpha_composite(rot_c)

sc_open_test = Image.new("RGBA", (SC_CANVAS, SC_CANVAS), (28, 30, 38, 255))
sc_open_test.alpha_composite(rot_d.rotate(22.5, resample=Image.Resampling.BICUBIC, center=(PIV_CX, PIV_CY)))
sc_open_test.alpha_composite(rot_c.rotate(-22.5, resample=Image.Resampling.BICUBIC, center=(PIV_CX, PIV_CY)))

qa = Image.new("RGB", (440 * 4, 480), (18, 20, 26))
qd = ImageDraw.Draw(qa)
tiles = [
    ("Right Master 840", right_rgb_im),
    ("10-Part Segmentation", Image.fromarray(vis_seg)),
    ("Hinged Scissors (0 deg Closed)", sc_closed_test.convert("RGB")),
    ("Hinged Scissors (45 deg Open)", sc_open_test.convert("RGB")),
]
for i, (lbl, im_t) in enumerate(tiles):
    im_s = im_t.resize((420, 420), Image.Resampling.NEAREST if i < 2 else Image.Resampling.LANCZOS)
    qa.paste(im_s, (i * 440 + 10, 44))
    qd.text((i * 440 + 14, 14), lbl, fill=(235, 235, 245))

qa_path = QA_DIR / "qa_step1_ol_parts.png"
qa.save(qa_path)
print("STEP1_OK ->", qa_path)
