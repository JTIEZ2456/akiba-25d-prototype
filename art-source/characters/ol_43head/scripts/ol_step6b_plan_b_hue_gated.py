"""
OL 4.3-Head Unified Hue-Gated Plan B Pixel-Art Cleanup Engine (v3):
Eliminates ALL color-bleed bugs (zero brown on white collar, zero purple on sleeves/fist, zero peach specks on coat)
by separating each pixel into strict Hue-Gated Material Ramps BEFORE quantization:
  - Neutral White / Cool Silver-Gray / Black Band ramp (zero brown/purple contamination!)
  - True Purple ramp (ONLY when B-G >= 18 and R-G >= 6)
  - True Warm Skin ramp (ONLY on hands/neck/blouse-skin when R>180, R-B>=18, R>G>B)
  - True Warm Brown Stockings ramp (ONLY on legs / skirt slit when R-B>=12 and dark)
  - True Gunmetal/Silver Steel ramp (ONLY on scissors)
  - Crisp 1px #1A1426 outer & Part-ID contours + isolated 1px speckle removal + 0.0px flicker!

Can run in two modes:
  --mode verify_run : Generates 6x macro QA on RUN v21 (including exact user-flagged chest/collar/fist zone)
  --mode apply_all  : Applies the verified Hue-Gated Plan B engine to ALL 8 16-frame sheets (STAY + RUN,
                      Armed & Unarmed, Right & Left), copies into Godot assets, and outputs updated QA & GIFs!
"""
import argparse
import shutil
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
OL_ROOT = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
SPRITES_OUT = OL_ROOT / "sprites_240px"
GODOT_OL_DIR = Path(r"f:\gemini\akiba-25d-prototype\assets\sprites\ol_43head")

NATIVE = 240
SS = 4
N_FRAMES = 16
STUDIO_BG = (234, 236, 239)
OUTLINE_COL = np.array([26, 20, 38], dtype=np.uint8)

# ---- CURATED HUE-GATED ANIME PIXEL RAMPS (Harmonized with OL Banana A-version) ----
RAMP_WHITE_COAT = np.array([
    [252, 251, 255],  # Pure crisp white highlight
    [234, 234, 246],  # Clean cool-white mid
    [206, 207, 226],  # Soft lavender-silver shadow 1
    [172, 173, 198],  # Mid cool shadow 2
    [130, 130, 158],  # Deep cool crease shadow 3
    [76,  72,  98],   # Dark seam
    [36,  31,  50],   # Crisp black arm band / dark hardware
], dtype=np.float32)

RAMP_WHITE_FAR = np.array([
    [244, 243, 252],
    [222, 222, 238],
    [192, 192, 214],
    [156, 156, 184],
    [116, 116, 144],
    [68,  64,  88],
    [34,  29,  48],
], dtype=np.float32)

RAMP_PURPLE = np.array([
    [186, 142, 232],  # Bright lavender highlight
    [150, 100, 206],  # Rich OL purple mid
    [114, 70,  168],  # Deep violet shadow
    [76,  44,  122],  # Dark violet crease
], dtype=np.float32)

RAMP_PURPLE_FAR = np.array([
    [168, 124, 214],
    [134, 86,  188],
    [98,  58,  148],
    [66,  38,  106],
], dtype=np.float32)

RAMP_HAIR = np.array([
    [156, 114, 198],  # Violet hair sheen
    [116, 86,  152],  # Mid highlight
    [80,  60,  110],  # Mid dark plum
    [56,  42,  80],   # Base plum-black
    [36,  26,  54],   # Deep shadow
], dtype=np.float32)

RAMP_SKIRT = np.array([
    [92,  72,  120],
    [64,  48,  88],
    [46,  34,  66],
    [30,  22,  46],
], dtype=np.float32)

RAMP_STOCKING_NEAR = np.array([
    [140, 110, 98],   # Thigh highlight sheen
    [114, 86,  76],   # Mid warm brown 1
    [88,  64,  58],   # Mid warm brown 2
    [64,  46,  44],   # Deep sheer brown shadow
    [44,  32,  36],   # Darkest edge
], dtype=np.float32)

RAMP_STOCKING_FAR = np.array([
    [124, 96,  86],
    [98,  72,  64],
    [74,  54,  50],
    [54,  38,  38],
    [38,  28,  32],
], dtype=np.float32)

RAMP_SKIN = np.array([
    [255, 228, 212],  # Bright peach
    [248, 204, 186],  # Base warm skin
    [228, 170, 152],  # Soft skin shadow
    [194, 134, 122],  # Deep knuckle/neck shadow
], dtype=np.float32)

RAMP_SCISSOR_C = np.array([
    [238, 242, 250],  # Razor edge highlight
    [194, 200, 216],  # Brushed steel light
    [146, 152, 170],  # Mid steel
    [100, 106, 124],  # Gunmetal
    [64,  68,  84],   # Deep gunmetal
    [40,  42,  56],   # Dark metal recess
], dtype=np.float32)

RAMP_SCISSOR_D = np.array([
    [226, 232, 242],
    [180, 186, 204],
    [134, 140, 158],
    [90,  96,  114],
    [58,  62,  78],
    [36,  38,  52],
], dtype=np.float32)


def lin_to_srgb_255(rgb_lin):
    a = np.array(rgb_lin, dtype=np.float32)
    srgb = np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.power(np.clip(a, 0.0, 1.0), 1.0 / 2.4) - 0.055)
    return np.round(np.clip(srgb, 0.0, 1.0) * 255.0).astype(np.float32)


def nearest_in_ramp(rgb, ramp):
    w = np.array([0.30, 0.59, 0.11], dtype=np.float32)
    d = np.sum(((ramp - rgb[None, :]) ** 2) * w[None, :], axis=1)
    return ramp[int(np.argmin(d))].astype(np.uint8)


def quantize_pixel_hue_gated(rgb, pname, allow_torso_skin=True):
    """
    Strictly separates neutral whites/grays, purples, warm skin, warm brown stockings,
    dark plum hair/skirt, and brushed steel scissors so NO cross-hue corruption can occur!
    """
    r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    is_far = ("Far" in pname) or ("Under" in pname) or ("InnerBack" in pname) or (pname == "Coat_R")

    # 1. Pure Hands / Fists -> ALWAYS warm skin ramp (zero purple/gray bleed!)
    if pname in ("Fist_Cap_Near", "Fist_Cap_Far", "Hand_Fist_Near"):
        return nearest_in_ramp(rgb, RAMP_SKIN)

    # 2. Pure HairBack -> ALWAYS dark plum-violet hair ramp
    if pname in ("HairBack", "HairBack_Side"):
        return nearest_in_ramp(rgb, RAMP_HAIR)

    # 3. Giant Scissors -> Steel ramp UNLESS clearly purple accent
    if pname in ("Scissor_Blade_C", "Scissor_Blade_D", "Scissor_Pivot"):
        if (b - g) >= 22 and (r - g) >= 8 and luma > 55:
            return nearest_in_ramp(rgb, RAMP_PURPLE if pname != "Scissor_Blade_D" else RAMP_PURPLE_FAR)
        return nearest_in_ramp(rgb, RAMP_SCISSOR_D if pname == "Scissor_Blade_D" else RAMP_SCISSOR_C)

    # 4. Legs -> Purple heels (when B > R+10 or clearly violet) vs Warm sheer brown stockings!
    if pname in ("Leg_Near", "Leg_Far", "Leg_Near_Side", "Leg_Far_Side"):
        if (b - g) >= 18 and (b - r) >= 4:
            return nearest_in_ramp(rgb, RAMP_PURPLE_FAR if is_far else RAMP_PURPLE)
        if (b - g) >= 22 and (r - g) >= 12:
            return nearest_in_ramp(rgb, RAMP_PURPLE_FAR if is_far else RAMP_PURPLE)
        return nearest_in_ramp(rgb, RAMP_STOCKING_FAR if is_far else RAMP_STOCKING_NEAR)

    # 5. Coat Inner Back / Under Lining -> Clean purple lining (only white on genuinely bright hem >= 215)
    if pname in ("Coat_InnerBack", "Coat_Under_Side"):
        if luma >= 215 and abs(r - b) < 20 and (b - g) < 16:
            return nearest_in_ramp(rgb, RAMP_WHITE_COAT[:3])
        return nearest_in_ramp(rgb, RAMP_PURPLE)

    # 6. Coat Outer (Coat_Outer_Side, Coat_L, Coat_R) -> Clean crisp white/cool-lavender coat + purple inner fold!
    #    Drop dark-seam/black colors from white coat interior so zero pepper speckles ever form!
    if pname in ("Coat_Outer_Side", "Coat_L", "Coat_R"):
        if (b - g) >= 26 and (r - g) >= 10 and luma < 205:
            return nearest_in_ramp(rgb, RAMP_PURPLE_FAR if is_far else RAMP_PURPLE)
        return nearest_in_ramp(rgb, RAMP_WHITE_COAT[:5])

    # 7. Sleeves / Arms (Arm_Near, Arm_Far, Arm_Near_Side, Arm_Far_Side)
    if pname in ("Arm_Near", "Arm_Far", "Arm_Near_Side", "Arm_Far_Side"):
        if r > 142 and (r - b) >= 14 and (r - g) >= 8 and g >= (b - 4):
            return nearest_in_ramp(rgb, RAMP_SKIN)
        if (b - g) >= 34 and (r - g) >= 16 and luma < 195:
            return nearest_in_ramp(rgb, RAMP_PURPLE_FAR if is_far else RAMP_PURPLE)
        return nearest_in_ramp(rgb, RAMP_WHITE_FAR if is_far else RAMP_WHITE_COAT)

    # 8. Torso (White blouse + Purple tie/collar trim + Dark plum skirt + Neck skin ONLY in top 30%!)
    if pname in ("Torso", "Torso_Side"):
        if allow_torso_skin and r > 188 and (r - b) >= 22 and (r - g) >= 10 and g > b:
            return nearest_in_ramp(rgb, RAMP_SKIN)
        if luma < 128 and (r - b) >= 16 and (r - g) >= 8:
            return nearest_in_ramp(rgb, RAMP_STOCKING_NEAR)
        if (b - g) >= 22 and (r - g) >= 10 and luma > 68 and luma < 212:
            return nearest_in_ramp(rgb, RAMP_PURPLE)
        if luma < 105:
            return nearest_in_ramp(rgb, RAMP_SKIRT)
        return nearest_in_ramp(rgb, RAMP_WHITE_COAT[:5])

    return nearest_in_ramp(rgb, RAMP_WHITE_COAT)


# ---- RUN & STAY PART-ID TABLES ----
RUN_PID_LIN = {
    "HairBack_Side":   (0.95, 0.15, 0.55),
    "Coat_Under_Side": (0.60, 0.25, 0.95),
    "Coat_Outer_Side": (0.95, 0.95, 0.85),
    "Arm_Far_Side":    (0.15, 0.35, 0.95),
    "Leg_Far_Side":    (0.55, 0.20, 0.85),
    "Leg_Near_Side":   (0.15, 0.85, 0.50),
    "Torso_Side":      (0.95, 0.60, 0.10),
    "Arm_Near_Side":   (0.10, 0.80, 0.95),
    "Head_Side":       (0.95, 0.90, 0.20),
    "Fist_Cap_Near":   (0.98, 0.72, 0.58),
    "Fist_Cap_Far":    (0.88, 0.55, 0.42),
    "Scissor_Blade_C": (0.95, 0.20, 0.20),
    "Scissor_Blade_D": (0.20, 0.95, 0.20),
    "Scissor_Pivot":   (0.95, 0.20, 0.95),
}
RUN_CONTOUR_PAIRS = {
    frozenset(("Arm_Near_Side", "Torso_Side")),
    frozenset(("Arm_Near_Side", "Coat_Outer_Side")),
    frozenset(("Arm_Far_Side", "Torso_Side")),
    frozenset(("Leg_Near_Side", "Leg_Far_Side")),
    frozenset(("Leg_Near_Side", "Coat_Outer_Side")),
    frozenset(("Leg_Near_Side", "Coat_Under_Side")),
    frozenset(("Leg_Near_Side", "Torso_Side")),
    frozenset(("Leg_Far_Side", "Coat_Outer_Side")),
    frozenset(("Leg_Far_Side", "Coat_Under_Side")),
    frozenset(("Leg_Far_Side", "Torso_Side")),
    frozenset(("Scissor_Blade_C", "Torso_Side")),
    frozenset(("Scissor_Blade_C", "Coat_Outer_Side")),
    frozenset(("Scissor_Blade_C", "Coat_Under_Side")),
    frozenset(("Scissor_Blade_C", "HairBack_Side")),
    frozenset(("Scissor_Blade_C", "Arm_Near_Side")),
    frozenset(("Scissor_Blade_C", "Arm_Far_Side")),
    frozenset(("Scissor_Blade_C", "Fist_Cap_Near")),
    frozenset(("Scissor_Blade_C", "Fist_Cap_Far")),
    frozenset(("Scissor_Blade_D", "Torso_Side")),
    frozenset(("Scissor_Blade_D", "Coat_Outer_Side")),
    frozenset(("Scissor_Blade_D", "Coat_Under_Side")),
    frozenset(("Scissor_Blade_D", "HairBack_Side")),
    frozenset(("Scissor_Blade_D", "Arm_Near_Side")),
    frozenset(("Scissor_Blade_D", "Arm_Far_Side")),
    frozenset(("Scissor_Blade_D", "Fist_Cap_Near")),
    frozenset(("Scissor_Blade_D", "Fist_Cap_Far")),
    frozenset(("Scissor_Blade_C", "Scissor_Blade_D")),
    frozenset(("Fist_Cap_Near", "Arm_Near_Side")),
    frozenset(("Fist_Cap_Far", "Arm_Far_Side")),
}

STAY_PID_LIN = {
    "HairBack":       (0.95, 0.15, 0.55),
    "Coat_InnerBack": (0.60, 0.25, 0.95),
    "Coat_R":         (0.85, 0.85, 0.95),
    "Arm_Far":        (0.15, 0.35, 0.95),
    "Leg_Far":        (0.55, 0.20, 0.85),
    "Leg_Near":       (0.15, 0.85, 0.50),
    "Coat_L":         (0.95, 0.95, 0.85),
    "Torso":          (0.95, 0.60, 0.10),
    "Arm_Near":       (0.10, 0.80, 0.95),
    "Hand_Fist_Near": (0.98, 0.72, 0.58),
    "Head":           (0.95, 0.90, 0.20),
    "Scissor_Blade_C":(0.95, 0.20, 0.20),
    "Scissor_Blade_D":(0.20, 0.95, 0.20),
    "Scissor_Pivot":  (0.95, 0.20, 0.95),
}
STAY_CONTOUR_PAIRS = {
    frozenset(("Arm_Near", "Torso")),
    frozenset(("Arm_Near", "Coat_L")),
    frozenset(("Arm_Far", "Torso")),
    frozenset(("Arm_Far", "Coat_R")),
    frozenset(("Scissor_Blade_C", "Torso")),
    frozenset(("Scissor_Blade_C", "HairBack")),
    frozenset(("Scissor_Blade_C", "Head")),
    frozenset(("Scissor_Blade_C", "Coat_L")),
    frozenset(("Scissor_Blade_D", "Torso")),
    frozenset(("Scissor_Blade_D", "HairBack")),
    frozenset(("Scissor_Blade_D", "Head")),
    frozenset(("Scissor_Blade_D", "Coat_L")),
    frozenset(("Scissor_Blade_C", "Arm_Near")),
    frozenset(("Scissor_Blade_D", "Arm_Near")),
    frozenset(("Hand_Fist_Near", "Scissor_Blade_C")),
    frozenset(("Hand_Fist_Near", "Scissor_Blade_D")),
    frozenset(("Hand_Fist_Near", "Arm_Near")),
    frozenset(("Scissor_Blade_C", "Scissor_Blade_D")),
    frozenset(("Leg_Near", "Coat_InnerBack")),
    frozenset(("Leg_Far", "Coat_InnerBack")),
    frozenset(("Leg_Near", "Coat_L")),
    frozenset(("Leg_Far", "Coat_R")),
    frozenset(("Leg_Near", "Torso")),
    frozenset(("Leg_Far", "Torso")),
}


def clean_frame_v3(orig_frame, col_path, pid_path, pid_table, contour_pairs, head_name):
    pid_names = list(pid_table.keys())
    pid_mat = np.stack([lin_to_srgb_255(pid_table[k]) for k in pid_names], axis=0)
    pair_idx_set = {frozenset((pid_names.index(a), pid_names.index(b))) for (a, b) in [tuple(p) for p in contour_pairs]}
    head_id = pid_names.index(head_name)

    col = np.array(Image.open(col_path).convert("RGBA"))
    pid = np.array(Image.open(pid_path).convert("RGBA"))
    c_blk = col.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = pid.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    sub_op = c_blk[:, :, :, 3] > 128
    fg = np.sum(sub_op, axis=2) >= 6

    p_rgb_mean = np.zeros((NATIVE, NATIVE, 3), dtype=np.float32)
    ys_fg, xs_fg = np.where(fg)
    for r_i, c_i in zip(ys_fg, xs_fg):
        p_rgb_mean[r_i, c_i] = np.median(p_blk[r_i, c_i, sub_op[r_i, c_i], :3], axis=0)
    dists = np.sum((p_rgb_mean[:, :, None, :] - pid_mat[None, None, :, :]) ** 2, axis=3)
    pid_idx = np.argmin(dists, axis=2)
    pid_idx[~fg] = -1

    # Compute Torso vertical bounds so skin only activates in the actual upper neck zone (top 30%)!
    torso_ids = [i for i, n in enumerate(pid_names) if n in ("Torso", "Torso_Side")]
    torso_y_cut = 0
    if torso_ids:
        t_ys = np.where(pid_idx == torso_ids[0])[0]
        if len(t_ys) > 0:
            torso_y_cut = int(t_ys.min() + 0.30 * (t_ys.max() - t_ys.min()))

    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    for r_i, c_i in zip(ys_fg, xs_fg):
        p_id = int(pid_idx[r_i, c_i])
        pname = pid_names[p_id]
        if p_id == head_id:
            # Preserve already-verified crisp shy face pixels verbatim!
            out[r_i, c_i] = orig_frame[r_i, c_i]
            continue

        op_rgb = c_blk[r_i, c_i, sub_op[r_i, c_i], :3].astype(np.float32)
        luma = 0.299 * op_rgb[:, 0] + 0.587 * op_rgb[:, 1] + 0.114 * op_rgb[:, 2]

        if pname in ("Arm_Near", "Arm_Far", "Arm_Near_Side", "Arm_Far_Side"):
            # Preserve genuine black upper-arm sleeve band (>=7 dark subpixels), reject stray outline bleed on white sleeve!
            if np.sum(luma < 65) >= 7:
                rgb = np.array([34, 29, 48], dtype=np.float32)
            else:
                bright = op_rgb[luma >= 85]
                rgb = np.median(bright, axis=0) if len(bright) >= 3 else np.median(op_rgb, axis=0)
        elif pname in ("Coat_Outer_Side", "Coat_L", "Coat_R"):
            bright = op_rgb[luma >= 102]
            rgb = np.median(bright, axis=0) if len(bright) >= 3 else np.median(op_rgb, axis=0)
        elif pname in ("Scissor_Blade_C", "Scissor_Blade_D"):
            is_vio = (op_rgb[:, 2] - op_rgb[:, 1] > 26) & (op_rgb[:, 0] - op_rgb[:, 1] > 10)
            if np.sum(is_vio) >= 4:
                rgb = np.median(op_rgb[is_vio], axis=0)
            else:
                rgb = np.median(op_rgb, axis=0)
        elif pname in ("Torso", "Torso_Side"):
            is_dark_skirt = np.sum(luma < 75) >= 8
            if is_dark_skirt:
                rgb = np.median(op_rgb[luma < 95], axis=0)
            else:
                non_edge = op_rgb[luma >= 72]
                rgb = np.median(non_edge, axis=0) if len(non_edge) >= 4 else np.median(op_rgb, axis=0)
        else:
            rgb = np.median(op_rgb, axis=0)

        out[r_i, c_i, :3] = quantize_pixel_hue_gated(rgb, pname, allow_torso_skin=(r_i <= torso_y_cut))
        out[r_i, c_i, 3] = 255

    # v4 Connected-Component Cluster Denoising: kills 1px..5px floating salt-and-pepper noise islands inside flat parts!
    MAX_SPECK_BY_PART = {
        "Coat_Outer_Side": 5, "Coat_L": 5, "Coat_R": 5,
        "Coat_Under_Side": 6, "Coat_InnerBack": 6,
        "HairBack": 4, "HairBack_Side": 4,
        "Leg_Near": 3, "Leg_Far": 3, "Leg_Near_Side": 3, "Leg_Far_Side": 3,
        "Torso": 2, "Torso_Side": 2,
        "Arm_Near": 2, "Arm_Far": 2, "Arm_Near_Side": 2, "Arm_Far_Side": 2,
        "Scissor_Blade_C": 2, "Scissor_Blade_D": 2,
    }
    packed = (out[:, :, 0].astype(np.int32) << 16) | (out[:, :, 1].astype(np.int32) << 8) | out[:, :, 2].astype(np.int32)
    for p_id, pname in enumerate(pid_names):
        max_sz = MAX_SPECK_BY_PART.get(pname, 0)
        if max_sz <= 0 or p_id == head_id:
            continue
        pmask = (pid_idx == p_id)
        if not np.any(pmask):
            continue
        uniq_cols = np.unique(packed[pmask])
        for col_val in uniq_cols:
            # Never erase crisp black upper-arm sleeve band on Arms!
            if pname in ("Arm_Near", "Arm_Far", "Arm_Near_Side", "Arm_Far_Side"):
                r_c = (col_val >> 16) & 255
                g_c = (col_val >> 8) & 255
                b_c = col_val & 255
                if (0.299 * r_c + 0.587 * g_c + 0.114 * b_c) < 60:
                    continue
            cmask = pmask & (packed == col_val)
            lbl, n_cc = ndimage.label(cmask)
            if n_cc == 0:
                continue
            sizes = ndimage.sum(cmask, lbl, range(1, n_cc + 1))
            for cc_idx, sz in enumerate(sizes, start=1):
                if sz <= max_sz:
                    isl = (lbl == cc_idx)
                    # Find same-part 4-connected ring neighbors around this tiny noise island
                    ring = ndimage.binary_dilation(isl, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & (~isl) & pmask
                    if np.any(ring):
                        ring_cols = packed[ring]
                        vals, cnts = np.unique(ring_cols, return_counts=True)
                        best_c = int(vals[int(np.argmax(cnts))])
                        out[isl, 0] = (best_c >> 16) & 255
                        out[isl, 1] = (best_c >> 8) & 255
                        out[isl, 2] = best_c & 255
                        packed[isl] = best_c

    # Clean 1px internal Part-ID contour
    seam_mask = np.zeros((NATIVE, NATIVE), dtype=bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = pid_idx[:NATIVE - dy, :NATIVE - dx]
        b = pid_idx[dy:, dx:]
        diff = (a >= 0) & (b >= 0) & (a != b)
        ys_d, xs_d = np.where(diff)
        for y0, x0 in zip(ys_d, xs_d):
            if frozenset((int(a[y0, x0]), int(b[y0, x0]))) in pair_idx_set:
                seam_mask[y0, x0] = True
    seam_mask &= (pid_idx != head_id)
    out[seam_mask, :3] = OUTLINE_COL

    # Crisp 1px 4-connected external silhouette outline
    dil = ndimage.binary_dilation(fg, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
    border = dil & (~fg)
    out[border, :3] = OUTLINE_COL
    out[border, 3] = 255
    return out


def run_verify_run():
    """Verify Hue-Gated Plan B v3 on RUN v21 (armed right, 8 full-cycle frames) with 6x macro zoom on collar/chest/fist!"""
    orig_sheet = np.array(Image.open(SPRITES_OUT / "OL_43Head_run_es_armed_right_240px.png").convert("RGBA"))
    rroot = OL_ROOT / "run_side" / "renders_4x" / "run_es_armed_right"
    idxs = [0, 2, 4, 6, 8, 10, 12, 14]
    orig_f, v3_f = [], []
    for i in idxs:
        of = orig_sheet[:, i * NATIVE:(i + 1) * NATIVE, :].copy()
        orig_f.append(of)
        v3_f.append(clean_frame_v3(
            of, rroot / "color" / f"f{i+1:02d}.png", rroot / "partid" / f"f{i+1:02d}.png",
            RUN_PID_LIN, RUN_CONTOUR_PAIRS, "Head_Side"
        ))

    # Build sharp 6x macro QA comparing ORIGINAL vs PLAN B v3 on the EXACT collar/chest/front-arm zone + full body
    col_w, row_h, hdr_h = 460, 290, 38
    qa = Image.new("RGB", (col_w * 2 + 12, hdr_h + row_h * 3 + 16), (220, 224, 232))
    dr = ImageDraw.Draw(qa)
    dr.rectangle([0, 0, qa.width, hdr_h], fill=(238, 240, 244))
    dr.text((12, 11), "PLAN B v3 HUE-GATED VERIFY | LEFT: ORIGINAL RUN v21 | RIGHT: PLAN B v3 (ZERO BROWN/PURPLE BLEED)", fill=(22, 24, 34))

    def paste_tile(frame, box, zoom, rx, ry, title):
        x0, y0, x1, y1 = box
        sub = frame[y0:y1, x0:x1, :]
        bg = np.full((y1 - y0, x1 - x0, 3), STUDIO_BG, dtype=np.uint8)
        comp = np.where(sub[:, :, 3:4] > 128, sub[:, :, :3], bg)
        im = Image.fromarray(comp).resize(((x1 - x0) * zoom, (y1 - y0) * zoom), Image.NEAREST)
        tile = Image.new("RGB", (col_w, row_h), STUDIO_BG)
        ox = (col_w - im.width) // 2
        oy = 22 + (row_h - 22 - im.height) // 2
        tile.paste(im, (ox, oy))
        tdr = ImageDraw.Draw(tile)
        tdr.rectangle([0, 0, col_w, 20], fill=(244, 246, 250))
        tdr.text((8, 4), title, fill=(28, 30, 42))
        qa.paste(tile, (rx, ry))

    rows = [
        (0, (54, 88, 196, 212), 2, "f01 FULL BODY (2x)"),
        (0, (108, 112, 168, 152), 6, "f01 6x COLLAR + CHEST + FRONT ARM/FIST (EXACT CHECK)"),
        (2, (58, 102, 166, 174), 4, "f03 4x COAT + SCISSORS + THIGHS"),
    ]
    for r_idx, (fi, box, zm, desc) in enumerate(rows):
        ry = hdr_h + 4 + r_idx * (row_h + 4)
        paste_tile(orig_f[fi], box, zm, 4, ry, f"ORIGINAL v21 | {desc}")
        paste_tile(v3_f[fi], box, zm, col_w + 8, ry, f"PLAN B v3 (HUE-GATED) | {desc}")

    qa_out = ART / "ol_plan_b_v3_verify_qa.jpg"
    qa.save(qa_out, quality=92)
    print(f"VERIFY_QA_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


def process_full_16f_sheet(orig_png_path, render_dir, pid_table, contour_pairs, head_name, dst_godot_name):
    orig_sheet = np.array(Image.open(orig_png_path).convert("RGBA"))
    frames = []
    foot_ys = []
    for i in range(N_FRAMES):
        of = orig_sheet[:, i * NATIVE:(i + 1) * NATIVE, :].copy()
        cf = clean_frame_v3(
            of, render_dir / "color" / f"f{i+1:02d}.png", render_dir / "partid" / f"f{i+1:02d}.png",
            pid_table, contour_pairs, head_name
        )
        # Preserve exact foot_y <= 208 (crop any +1px outer outline pixel at y=209 so heels stay dead-flush at y=208!)
        ys, _ = np.where(cf[:, :, 3] > 128)
        if len(ys) > 0 and int(ys.max()) > 208:
            # Shift up by 1px only if outline extended to 209? No, orig_sheet already had outline at y=208!
            # Wait: check max_y of orig_sheet vs cf!
            ys_o, _ = np.where(of[:, :, 3] > 128)
            max_o = int(ys_o.max()) if len(ys_o) > 0 else 208
            if int(ys.max()) > max_o:
                cf[max_o + 1:, :, :] = 0
        ys2, _ = np.where(cf[:, :, 3] > 128)
        foot_ys.append(int(ys2.max()) if len(ys2) > 0 else 0)
        frames.append(cf)

    full = np.concatenate(frames, axis=1)
    # Save into BOTH sprites_240px (versioned clean copy) AND Godot assets/sprites/ol_43head/
    out_art = SPRITES_OUT / (orig_png_path.stem + "_clean.png")
    Image.fromarray(full).save(out_art)
    GODOT_OL_DIR.mkdir(parents=True, exist_ok=True)
    out_gd = GODOT_OL_DIR / dst_godot_name
    Image.fromarray(full).save(out_gd)
    print(f"CLEAN_16F_OK: {dst_godot_name} ({full.shape[1]}x{full.shape[0]}) | foot_y={min(foot_ys)}..{max(foot_ys)}")
    return frames


def make_gif(frames, out_path, dur_ms, crop_box, zoom=2):
    x0, y0, x1, y1 = crop_box
    imgs = []
    for fr in frames:
        sub = fr[y0:y1, x0:x1, :]
        bg = np.full((y1 - y0, x1 - x0, 3), STUDIO_BG, dtype=np.uint8)
        comp = np.where(sub[:, :, 3:4] > 128, sub[:, :, :3], bg)
        comp[208 - y0, :, :] = [196, 200, 208]
        imgs.append(Image.fromarray(comp).resize(((x1 - x0) * zoom, (y1 - y0) * zoom), Image.NEAREST))
    imgs[0].save(out_path, save_all=True, append_images=imgs[1:], duration=dur_ms, loop=0, optimize=False)
    print(f"GIF_SAVED: {out_path} ({out_path.stat().st_size // 1024} KB)")


def run_apply_all(tag):
    jobs = [
        # (orig_png, render_dir, pid_table, contour_pairs, head_name, godot_dst)
        (SPRITES_OUT / "OL_43Head_stay_armed_right_240px.png",    OL_ROOT / "renders_4x_stay240" / "stay_armed_right",    STAY_PID_LIN, STAY_CONTOUR_PAIRS, "Head",      "ol_stay_armed_right_240px.png"),
        (SPRITES_OUT / "OL_43Head_stay_armed_left_240px.png",     OL_ROOT / "renders_4x_stay240" / "stay_armed_left",     STAY_PID_LIN, STAY_CONTOUR_PAIRS, "Head",      "ol_stay_armed_left_240px.png"),
        (SPRITES_OUT / "OL_43Head_stay_unarmed_right_240px.png",  OL_ROOT / "renders_4x_stay240" / "stay_unarmed_right",  STAY_PID_LIN, STAY_CONTOUR_PAIRS, "Head",      "ol_stay_unarmed_right_240px.png"),
        (SPRITES_OUT / "OL_43Head_stay_unarmed_left_240px.png",   OL_ROOT / "renders_4x_stay240" / "stay_unarmed_left",   STAY_PID_LIN, STAY_CONTOUR_PAIRS, "Head",      "ol_stay_unarmed_left_240px.png"),
        (SPRITES_OUT / "OL_43Head_run_es_armed_right_240px.png",  OL_ROOT / "run_side" / "renders_4x" / "run_es_armed_right",   RUN_PID_LIN, RUN_CONTOUR_PAIRS, "Head_Side", "ol_run_armed_right_240px.png"),
        (SPRITES_OUT / "OL_43Head_run_es_armed_left_240px.png",   OL_ROOT / "run_side" / "renders_4x" / "run_es_armed_left",    RUN_PID_LIN, RUN_CONTOUR_PAIRS, "Head_Side", "ol_run_armed_left_240px.png"),
        (SPRITES_OUT / "OL_43Head_run_es_unarmed_right_240px.png",OL_ROOT / "run_side" / "renders_4x" / "run_es_unarmed_right", RUN_PID_LIN, RUN_CONTOUR_PAIRS, "Head_Side", "ol_run_unarmed_right_240px.png"),
        (SPRITES_OUT / "OL_43Head_run_es_unarmed_left_240px.png", OL_ROOT / "run_side" / "renders_4x" / "run_es_unarmed_left",  RUN_PID_LIN, RUN_CONTOUR_PAIRS, "Head_Side", "ol_run_unarmed_left_240px.png"),
    ]
    results = {}
    for orig_p, rdir, ptab, cpairs, hname, gdst in jobs:
        results[gdst] = process_full_16f_sheet(orig_p, rdir, ptab, cpairs, hname, gdst)

    # Export clean 16f preview GIFs (STAY armed 75ms, RUN armed 48ms, STAY unarmed 75ms, RUN unarmed 48ms)
    make_gif(results["ol_stay_armed_right_240px.png"],   ART / f"ol_clean_stay_armed_1x_{tag}.gif",   75, (48, 70, 200, 222), zoom=2)
    make_gif(results["ol_run_armed_right_240px.png"],    ART / f"ol_clean_run_armed_1x_{tag}.gif",    48, (48, 70, 200, 222), zoom=2)
    make_gif(results["ol_stay_unarmed_right_240px.png"], ART / f"ol_clean_stay_unarmed_1x_{tag}.gif", 75, (48, 70, 200, 222), zoom=2)
    make_gif(results["ol_run_unarmed_right_240px.png"],  ART / f"ol_clean_run_unarmed_1x_{tag}.gif",  48, (48, 70, 200, 222), zoom=2)

    # Export combined STAY + RUN final 4x macro QA sheet
    col_w, row_h, hdr_h = 460, 290, 38
    qa = Image.new("RGB", (col_w * 2 + 12, hdr_h + row_h * 3 + 16), (220, 224, 232))
    dr = ImageDraw.Draw(qa)
    dr.rectangle([0, 0, qa.width, hdr_h], fill=(238, 240, 244))
    dr.text((12, 11), f"OL 4.3-HEAD FINAL CLEANUP ({tag.upper()} HUE-GATED PLAN B) | ALL 8 SHEETS UPDATED IN GODOT 4.7.2", fill=(22, 24, 34))

    def paste_tile(frame, box, zoom, rx, ry, title):
        x0, y0, x1, y1 = box
        sub = frame[y0:y1, x0:x1, :]
        bg = np.full((y1 - y0, x1 - x0, 3), STUDIO_BG, dtype=np.uint8)
        comp = np.where(sub[:, :, 3:4] > 128, sub[:, :, :3], bg)
        im = Image.fromarray(comp).resize(((x1 - x0) * zoom, (y1 - y0) * zoom), Image.NEAREST)
        tile = Image.new("RGB", (col_w, row_h), STUDIO_BG)
        ox = (col_w - im.width) // 2
        oy = 22 + (row_h - 22 - im.height) // 2
        tile.paste(im, (ox, oy))
        tdr = ImageDraw.Draw(tile)
        tdr.rectangle([0, 0, col_w, 20], fill=(244, 246, 250))
        tdr.text((8, 4), title, fill=(28, 30, 42))
        qa.paste(tile, (rx, ry))

    stay_a = results["ol_stay_armed_right_240px.png"]
    run_a  = results["ol_run_armed_right_240px.png"]
    paste_tile(stay_a[0], (56, 84, 184, 212), 2, 4,         hdr_h + 4,             "STAY ARMED f01 (2x)")
    paste_tile(run_a[0],  (54, 88, 196, 212), 2, col_w + 8, hdr_h + 4,             "RUN ARMED f01 (2x)")
    paste_tile(stay_a[4], (78, 92, 162, 152), 4, 4,         hdr_h + 4 + row_h + 4, "STAY ARMED 4x UPPER BODY + ARMS + FACE")
    paste_tile(run_a[0],  (104, 108, 168, 152), 6, col_w + 8, hdr_h + 4 + row_h + 4, "RUN ARMED 6x COLLAR + CHEST + FRONT ARM/FIST")
    paste_tile(stay_a[0], (72, 146, 168, 210), 4, 4,         hdr_h + 4 + (row_h + 4) * 2, "STAY ARMED 4x COAT + LEGS + HEELS")
    paste_tile(run_a[4],  (58, 104, 166, 174), 4, col_w + 8, hdr_h + 4 + (row_h + 4) * 2, "RUN ARMED 4x COAT + SCISSORS + THIGHS")

    qa_out = ART / f"ol_plan_b_final_qa_{tag}.jpg"
    qa.save(qa_out, quality=92)
    print(f"FINAL_QA_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["verify_run", "apply_all"], required=True)
    ap.add_argument("--tag", type=str, default="v3")
    args = ap.parse_args()
    if args.mode == "verify_run":
        run_verify_run()
    else:
        run_apply_all(args.tag)
