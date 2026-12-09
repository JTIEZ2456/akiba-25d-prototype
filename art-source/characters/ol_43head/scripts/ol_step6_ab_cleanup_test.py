"""
OL 4.3-Head A/B Sprite Cleanup Benchmark (Plan A: Banana 4x2 Grid vs Plan B: Part-ID Algorithmic Cleanup)
Phases:
  --phase prep    : Extracts 8 full-cycle frames from RUN v21 (idx 0,2,4,6,8,10,12,14),
                    generates 4x2 Banana input grid (1872x936 on flat #58D888 chroma-mint bg),
                    and computes Plan B (Part-ID-aware curated anime palette + 1px outline thinning + despeckle).
  --phase compare : Slices & aligns Plan A (Banana output) back onto 240x240 native grid (foot_y=208),
                    builds static 4x macro QA sheet + synchronized side-by-side 2x animated GIFs (1x & slow)!
"""
import argparse
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
SCRATCH = ART / "scratch"
SCRATCH.mkdir(parents=True, exist_ok=True)

SIDE_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\run_side")
RENDER_ROOT = SIDE_DIR / "renders_4x" / "run_es_armed_right"
RUN_SHEET_PATH = Path(r"f:\gemini\akiba-25d-prototype\assets\sprites\ol_43head\ol_run_armed_right_240px.png")

NATIVE = 240
SS = 4
FRAME_INDICES = [0, 2, 4, 6, 8, 10, 12, 14]  # 8 evenly spaced frames = 1 full stride cycle
# Tight 156x156 crop covering 100% of union bbox (x=58..190, y=92..208) with breathing margin
CROP_X0, CROP_Y0, CROP_SZ = 46, 70, 156  # floor y=208 -> local y=138
GRID_SCALE = 3  # 156 * 3 = 468px per cell -> 4x2 grid = 1872x936 (exact 2:1)
CHROMA_BG = np.array([88, 216, 136], dtype=np.uint8)  # #58D888: zero overlap with any OL color
STUDIO_BG = (234, 236, 239)
OUTLINE_COL = np.array([26, 20, 38], dtype=np.uint8)


def lin_to_srgb_255(rgb_lin):
    a = np.array(rgb_lin, dtype=np.float32)
    srgb = np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.power(np.clip(a, 0.0, 1.0), 1.0 / 2.4) - 0.055)
    return np.round(np.clip(srgb, 0.0, 1.0) * 255.0).astype(np.float32)


PID_LIN_TABLE = {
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
PID_NAMES = list(PID_LIN_TABLE.keys())
PID_MAT = np.stack([lin_to_srgb_255(PID_LIN_TABLE[k]) for k in PID_NAMES], axis=0)

CONTOUR_PAIRS = {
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
PAIR_IDX_SET = {
    frozenset((PID_NAMES.index(a), PID_NAMES.index(b)))
    for (a, b) in [tuple(p) for p in CONTOUR_PAIRS]
}

# Material-locked crisp cel-shaded anime pixel ramps (directly harmonized with OL Banana A-version)
MATERIAL_PALETTES = {
    "HairBack_Side": np.array([
        [38, 28, 56], [58, 44, 82], [84, 62, 114], [122, 92, 158], [164, 118, 206]
    ], dtype=np.float32),
    "Coat_Outer_Side": np.array([
        [252, 250, 255], [234, 232, 246], [198, 196, 222], [156, 152, 186],
        [142, 96, 198], [98, 60, 148], [52, 42, 68]
    ], dtype=np.float32),
    "Coat_Under_Side": np.array([
        [178, 134, 224], [142, 94, 198], [98, 58, 148], [62, 38, 98],
        [248, 246, 255], [216, 214, 234]
    ], dtype=np.float32),
    "Arm_Near_Side": np.array([
        [252, 250, 255], [232, 230, 246], [194, 190, 218], [148, 142, 178],
        [142, 94, 198], [44, 36, 58], [26, 20, 38], [248, 206, 188]
    ], dtype=np.float32),
    "Arm_Far_Side": np.array([
        [244, 242, 252], [218, 216, 236], [176, 172, 204],
        [136, 90, 190], [42, 34, 56], [26, 20, 38], [244, 196, 178]
    ], dtype=np.float32),
    "Torso_Side": np.array([
        [252, 250, 255], [230, 228, 244], [188, 184, 214],
        [176, 132, 224], [140, 92, 196], [96, 58, 146],
        [72, 54, 96], [48, 36, 68], [32, 24, 46],
        [124, 96, 86], [92, 68, 62], [248, 204, 186]
    ], dtype=np.float32),
    "Leg_Near_Side": np.array([
        [136, 106, 96], [104, 78, 70], [74, 54, 52], [50, 36, 40],
        [172, 124, 218], [134, 84, 190], [92, 52, 142], [44, 30, 62]
    ], dtype=np.float32),
    "Leg_Far_Side": np.array([
        [120, 92, 84], [92, 68, 62], [66, 48, 46], [44, 32, 36],
        [156, 110, 204], [120, 74, 176], [82, 46, 128], [40, 28, 56]
    ], dtype=np.float32),
    "Fist_Cap_Near": np.array([
        [255, 226, 210], [248, 202, 184], [224, 166, 148], [182, 122, 112]
    ], dtype=np.float32),
    "Fist_Cap_Far": np.array([
        [252, 218, 200], [242, 192, 174], [214, 156, 138], [174, 114, 106]
    ], dtype=np.float32),
    "Scissor_Blade_C": np.array([
        [238, 242, 250], [186, 192, 208], [128, 134, 152], [78, 82, 98], [46, 48, 64],
        [156, 108, 210], [110, 68, 164]
    ], dtype=np.float32),
    "Scissor_Blade_D": np.array([
        [230, 234, 244], [174, 180, 196], [116, 122, 140], [70, 74, 90], [42, 44, 58],
        [148, 100, 202], [102, 62, 154]
    ], dtype=np.float32),
    "Scissor_Pivot": np.array([
        [216, 220, 234], [136, 142, 160], [72, 76, 94], [148, 100, 202]
    ], dtype=np.float32),
}


def decode_pid_1x(f_idx_1based):
    """Decode exact 1x Part-ID mask from 4x render."""
    col = np.array(Image.open(RENDER_ROOT / "color" / f"f{f_idx_1based:02d}.png").convert("RGBA"))
    pid = np.array(Image.open(RENDER_ROOT / "partid" / f"f{f_idx_1based:02d}.png").convert("RGBA"))
    c_blk = col.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = pid.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    sub_op = c_blk[:, :, :, 3] > 128
    fg = np.sum(sub_op, axis=2) >= 6
    p_rgb_mean = np.zeros((NATIVE, NATIVE, 3), dtype=np.float32)
    ys_fg, xs_fg = np.where(fg)
    for r_i, c_i in zip(ys_fg, xs_fg):
        p_rgb_mean[r_i, c_i] = np.median(p_blk[r_i, c_i, sub_op[r_i, c_i], :3], axis=0)
    dists = np.sum((p_rgb_mean[:, :, None, :] - PID_MAT[None, None, :, :]) ** 2, axis=3)
    pid_idx = np.argmin(dists, axis=2)
    pid_idx[~fg] = -1
    return c_blk, sub_op, fg, pid_idx


def clean_plan_b_frame(orig_frame, f_idx_1based):
    """
    Plan B: Pure Algorithmic Zero-Flicker Pixel-Art Cleanup using exact 4x Part-ID masks!
    1) Clean median interior color sampling (drops dark_n>=5 muddy interior blotches!)
    2) Per-part curated cel-shaded anime palette quantization (eliminates 3D bilinear mud)
    3) Same-part majority despeckle (removes isolated 1px speckles)
    4) Crisp 1px silhouette outline + clean 1px Part-ID contour (zero double-thick black clumps)
    5) Preserves the crisp shy Head_Side pixels from orig_frame verbatim!
    """
    c_blk, sub_op, fg, pid_idx = decode_pid_1x(f_idx_1based)
    head_id = PID_NAMES.index("Head_Side")
    coat_out_id = PID_NAMES.index("Coat_Outer_Side")
    arm_n_id = PID_NAMES.index("Arm_Near_Side")
    arm_f_id = PID_NAMES.index("Arm_Far_Side")
    sc_c_id = PID_NAMES.index("Scissor_Blade_C")
    sc_d_id = PID_NAMES.index("Scissor_Blade_D")

    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    ys_fg, xs_fg = np.where(fg)

    # Step 1: Clean non-outline-biased median sampling + material palette snap
    for r_i, c_i in zip(ys_fg, xs_fg):
        pid_here = int(pid_idx[r_i, c_i])
        if pid_here == head_id:
            # Keep already-verified shy face pixels verbatim
            out[r_i, c_i] = orig_frame[r_i, c_i]
            continue

        op_rgb = c_blk[r_i, c_i, sub_op[r_i, c_i], :3].astype(np.float32)
        luma = 0.299 * op_rgb[:, 0] + 0.587 * op_rgb[:, 1] + 0.114 * op_rgb[:, 2]

        # Only pick dark pixel if MAJORITY (>=10/16) of subpixels are dark (e.g. genuine black arm band/skirt),
        # NOT thin blurry texture outlines (which previously triggered at dark_n >= 5 and created ugly blobs!)
        if pid_here in (arm_n_id, arm_f_id):
            if np.sum(luma < 68) >= 7:
                rgb = np.array([38, 30, 52], dtype=np.float32)
            else:
                # Filter out stray dark border subpixels so white sleeve stays crystal clean!
                bright = op_rgb[luma >= 80]
                rgb = np.median(bright, axis=0) if len(bright) >= 3 else np.median(op_rgb, axis=0)
        elif pid_here == coat_out_id:
            # White coat: reject dark edge bleed subpixels completely!
            bright = op_rgb[luma >= 95]
            rgb = np.median(bright, axis=0) if len(bright) >= 3 else np.median(op_rgb, axis=0)
        elif pid_here in (sc_c_id, sc_d_id):
            is_vio = (op_rgb[:, 2] - op_rgb[:, 1] > 28) & (op_rgb[:, 0] - op_rgb[:, 1] > 12)
            if np.sum(is_vio) >= 4:
                rgb = np.median(op_rgb[is_vio], axis=0)
            else:
                rgb = np.median(op_rgb, axis=0)
        else:
            rgb = np.median(op_rgb, axis=0)

        # Snap to exact material palette (weighted perceptual RGB distance)
        pal = MATERIAL_PALETTES[PID_NAMES[pid_here]]
        w = np.array([0.30, 0.59, 0.11], dtype=np.float32)
        d = np.sum(((pal - rgb[None, :]) ** 2) * w[None, :], axis=1)
        out[r_i, c_i, :3] = pal[int(np.argmin(d))].astype(np.uint8)
        out[r_i, c_i, 3] = 255

    # Step 2: Same-part isolated 1px speckle cleanup (keeps crisp clusters, kills stray noise pixels)
    cleaned = out.copy()
    for r_i in range(1, NATIVE - 1):
        for c_i in range(1, NATIVE - 1):
            p0 = int(pid_idx[r_i, c_i])
            if p0 < 0 or p0 == head_id:
                continue
            cur = out[r_i, c_i, :3]
            nbs = []
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if int(pid_idx[r_i + dy, c_i + dx]) == p0:
                    nbs.append(tuple(int(v) for v in out[r_i + dy, c_i + dx, :3]))
            if len(nbs) >= 3:
                cur_t = tuple(int(v) for v in cur)
                if cur_t not in nbs:
                    # Isolated 1px pixel with 0 matching cardinal neighbors -> replace with majority neighbor
                    vals, counts = np.unique(np.array(nbs), axis=0, return_counts=True)
                    if counts.max() >= 2:
                        cleaned[r_i, c_i, :3] = vals[int(np.argmax(counts))].astype(np.uint8)
    out = cleaned

    # Step 3: Clean 1px internal Part-ID contour (single-pixel thick, never L-doubled blobs!)
    seam_mask = np.zeros((NATIVE, NATIVE), dtype=bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = pid_idx[:NATIVE - dy, :NATIVE - dx]
        b = pid_idx[dy:, dx:]
        diff = (a >= 0) & (b >= 0) & (a != b)
        ys_d, xs_d = np.where(diff)
        for y0, x0 in zip(ys_d, xs_d):
            if frozenset((int(a[y0, x0]), int(b[y0, x0]))) in PAIR_IDX_SET:
                seam_mask[y0, x0] = True
    # Don't overwrite crisp Head_Side face pixels
    seam_mask &= (pid_idx != head_id)
    out[seam_mask, :3] = OUTLINE_COL

    # Step 4: Razor-sharp 1px external silhouette outline (exact 4-connected border, no jagged double corners)
    dil = ndimage.binary_dilation(fg, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
    border = dil & (~fg)
    # Apply 1px dark plum-black outer contour cleanly
    out[border, :3] = OUTLINE_COL
    out[border, 3] = 255
    return out


def run_prep():
    sheet = np.array(Image.open(RUN_SHEET_PATH).convert("RGBA"))
    orig_frames = [sheet[:, i * NATIVE:(i + 1) * NATIVE, :].copy() for i in FRAME_INDICES]

    # 1. Build 4x2 high-res Banana input grid (1872x936, flat #58D888 chroma-mint bg, ZERO lines/text)
    cell_px = CROP_SZ * GRID_SCALE
    grid = np.zeros((2 * cell_px, 4 * cell_px, 3), dtype=np.uint8)
    grid[:, :] = CHROMA_BG
    for k, fr in enumerate(orig_frames):
        crop = fr[CROP_Y0:CROP_Y0 + CROP_SZ, CROP_X0:CROP_X0 + CROP_SZ, :]
        # Composite onto solid chroma-mint bg at 1x, then upscale 3x Nearest-Neighbor
        rgb = np.where(crop[:, :, 3:4] > 128, crop[:, :, :3], CHROMA_BG[None, None, :])
        up = np.array(Image.fromarray(rgb).resize((cell_px, cell_px), Image.NEAREST))
        row, col = k // 4, k % 4
        grid[row * cell_px:(row + 1) * cell_px, col * cell_px:(col + 1) * cell_px] = up

    grid_path = SCRATCH / "ol_run_v21_grid4x2_input.png"
    Image.fromarray(grid).save(grid_path)
    print(f"GRID_INPUT_SAVED: {grid_path} ({grid.shape[1]}x{grid.shape[0]})")

    # 2. Compute Plan B (Algorithmic Part-ID Cleanup) on the exact same 8 frames
    plan_b_frames = []
    for fr, fi in zip(orig_frames, FRAME_INDICES):
        plan_b_frames.append(clean_plan_b_frame(fr, fi + 1))

    # Save Plan B 8-frame strip to scratch
    b_strip = np.concatenate(plan_b_frames, axis=1)
    b_path = SCRATCH / "ol_run_v21_plan_b_8f.png"
    Image.fromarray(b_strip).save(b_path)
    print(f"PLAN_B_SAVED: {b_path} ({b_strip.shape[1]}x{b_strip.shape[0]})")


def remove_chroma_bg(cell_rgb):
    """Flood-fill chroma-mint green background from cell borders + despill edge fringe."""
    r = cell_rgb[:, :, 0].astype(np.float32)
    g = cell_rgb[:, :, 1].astype(np.float32)
    b = cell_rgb[:, :, 2].astype(np.float32)
    # Detect green-dominant background pixels (generous tolerance because OL has ZERO green)
    is_green = (g > 110) & ((g - r) > 22) & ((g - b) > 15)
    # Flood-fill connected to outer border so interior pixels are never accidentally punched out
    h, w = is_green.shape
    seed = np.zeros_like(is_green)
    seed[0, :] = is_green[0, :]
    seed[-1, :] = is_green[-1, :]
    seed[:, 0] = is_green[:, 0]
    seed[:, -1] = is_green[:, -1]
    labeled, n = ndimage.label(is_green)
    border_labels = set(np.unique(labeled[seed])) - {0}
    bg_mask = np.isin(labeled, list(border_labels))
    # Also catch enclosed green loops (e.g. inside scissor finger-ring holes!)
    enclosed_green = (g > 145) & ((g - r) > 45) & ((g - b) > 35)
    bg_mask |= enclosed_green

    fg_mask = ~bg_mask
    # Keep largest connected component(s) >= 20px to remove any stray specks
    fl, fn = ndimage.label(fg_mask)
    if fn > 1:
        sizes = ndimage.sum(fg_mask, fl, range(1, fn + 1))
        keep = [i + 1 for i, sz in enumerate(sizes) if sz >= 20]
        fg_mask = np.isin(fl, keep)

    # Despill subtle green halo on 2px outer foreground rim (handles JPEG chroma-bleed cleanly!)
    rim = fg_mask & ndimage.binary_dilation(~fg_mask, iterations=2)
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, :3] = cell_rgb
    out[:, :, 3] = np.where(fg_mask, 255, 0)
    if np.any(rim):
        rr = out[rim, 0].astype(np.float32)
        gg = out[rim, 1].astype(np.float32)
        bb = out[rim, 2].astype(np.float32)
        g_excess = gg - np.maximum(rr, bb)
        bad_rim = g_excess > 4
        if np.any(bad_rim):
            ys_r, xs_r = np.where(rim)
            ys_b, xs_b = ys_r[bad_rim], xs_r[bad_rim]
            luma_b = 0.3 * rr[bad_rim] + 0.6 * gg[bad_rim] + 0.1 * bb[bad_rim]
            drop = (luma_b > 130) & (g_excess[bad_rim] > 18)
            out[ys_b[drop], xs_b[drop], 3] = 0
            # Clamp green channel down to max(R, B) on remaining dark outline rim pixels
            keep_m = ~drop
            ys_k, xs_k = ys_b[keep_m], xs_b[keep_m]
            if len(ys_k) > 0:
                is_dark = luma_b[keep_m] < 85
                out[ys_k[is_dark], xs_k[is_dark], :3] = OUTLINE_COL
                rk = out[ys_k[~is_dark], xs_k[~is_dark], 0]
                bk = out[ys_k[~is_dark], xs_k[~is_dark], 2]
                out[ys_k[~is_dark], xs_k[~is_dark], 1] = np.minimum(
                    out[ys_k[~is_dark], xs_k[~is_dark], 1], np.maximum(rk, bk)
                )
    return out


def align_banana_cell_to_orig(cell_rgba, orig_240):
    """
    Downsample cleaned Banana cell back to native 1x pixel grid, scaling & aligning
    its bounding height + bottom foot_y & horizontal centroid to match orig_240 exactly!
    """
    ys_o, xs_o = np.where(orig_240[:, :, 3] > 128)
    oy0, oy1 = int(ys_o.min()), int(ys_o.max())
    ox0, ox1 = int(xs_o.min()), int(xs_o.max())
    oh = oy1 - oy0 + 1
    ow = ox1 - ox0 + 1
    ox_ctr = 0.5 * (ox0 + ox1)

    ys_b, xs_b = np.where(cell_rgba[:, :, 3] > 128)
    if len(ys_b) < 20:
        return np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    by0, by1 = int(ys_b.min()), int(ys_b.max())
    bx0, bx1 = int(xs_b.min()), int(xs_b.max())
    bh = by1 - by0 + 1
    bw = bx1 - bx0 + 1

    tight = Image.fromarray(cell_rgba[by0:by1 + 1, bx0:bx1 + 1])
    # Scale isotropically by height to match exact native pixel height of orig_240 (preserves exact foot_y!)
    scale = oh / float(bh)
    tw = max(1, int(round(bw * scale)))
    th = oh

    # Resize RGB with BOX/LANCZOS? Better: NEAREST on center-sampled pixel grid to stay razor crisp!
    # Wait: if Banana didn't paint on an exact 3x grid, BOX downsample + hard alpha threshold > 128 gives clean 1x pixel art!
    # Let's use NEAREST if sharp or BOX with crisp alpha threshold + un-premultiplied RGB!
    small_a = np.array(tight.split()[3].resize((tw, th), Image.BILINEAR))
    fg_s = small_a >= 128
    # Use nearest-center sampling for RGB so colors stay razor sharp (zero bilinear color mud!)
    small_rgb = np.array(tight.convert("RGB").resize((tw, th), Image.NEAREST))

    # Place onto 240x240 canvas locked to exact bottom oy1 and horizontal center ox_ctr
    dst_y0 = oy1 - th + 1
    dst_x0 = int(round(ox_ctr - tw * 0.5))

    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    for y in range(th):
        ty = dst_y0 + y
        if not (0 <= ty < NATIVE):
            continue
        for x in range(tw):
            tx = dst_x0 + x
            if 0 <= tx < NATIVE and fg_s[y, x]:
                out[ty, tx, :3] = small_rgb[y, x]
                out[ty, tx, 3] = 255
    return out


def make_studio_tile(frame_240, zoom=2, label=None):
    crop = frame_240[CROP_Y0:CROP_Y0 + CROP_SZ, CROP_X0:CROP_X0 + CROP_SZ, :]
    bg = np.full((CROP_SZ, CROP_SZ, 3), STUDIO_BG, dtype=np.uint8)
    a = crop[:, :, 3:4] > 128
    comp = np.where(a, crop[:, :, :3], bg)
    # Subtle floor line at y=208 -> local y=138
    comp[208 - CROP_Y0, :, :] = [196, 200, 208]
    im = Image.fromarray(comp).resize((CROP_SZ * zoom, CROP_SZ * zoom), Image.NEAREST)
    if label:
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, im.width, 18], fill=(242, 244, 248))
        dr.text((6, 3), label, fill=(28, 30, 42))
    return im


def run_compare(banana_path, tag):
    sheet = np.array(Image.open(RUN_SHEET_PATH).convert("RGBA"))
    orig_frames = [sheet[:, i * NATIVE:(i + 1) * NATIVE, :].copy() for i in FRAME_INDICES]

    b_sheet = np.array(Image.open(SCRATCH / "ol_run_v21_plan_b_8f.png").convert("RGBA"))
    plan_b_frames = [b_sheet[:, k * NATIVE:(k + 1) * NATIVE, :].copy() for k in range(8)]

    # Slice Banana 4x2 output cleanly
    ban_im = np.array(Image.open(banana_path).convert("RGB"))
    bh, bw, _ = ban_im.shape
    cw, ch = bw / 4.0, bh / 2.0
    plan_a_frames = []
    for k in range(8):
        row, col = k // 4, k % 4
        x0, x1 = int(round(col * cw)), int(round((col + 1) * cw))
        y0, y1 = int(round(row * ch)), int(round((row + 1) * ch))
        # Trim 2% cell edge margin just in case
        mx, my = max(2, int((x1 - x0) * 0.02)), max(2, int((y1 - y0) * 0.02))
        cell = ban_im[y0 + my:y1 - my, x0 + mx:x1 - mx]
        cell_rgba = remove_chroma_bg(cell)
        aligned = align_banana_cell_to_orig(cell_rgba, orig_frames[k])
        plan_a_frames.append(aligned)

    a_strip = np.concatenate(plan_a_frames, axis=1)
    Image.fromarray(a_strip).save(SCRATCH / f"ol_run_v21_plan_a_8f_{tag}.png")

    # 1. Build synchronized Side-by-Side 2x Animated GIF (Original | Plan A Banana | Plan B Algorithmic)
    for speed_name, dur_ms in [("1x", 95), ("slow", 190)]:
        gif_frames = []
        for k in range(8):
            t0 = make_studio_tile(orig_frames[k], zoom=2, label=f"ORIGINAL (RUN v21) f{k+1}/8")
            t1 = make_studio_tile(plan_a_frames[k], zoom=2, label=f"PLAN A: BANANA 4x2 f{k+1}/8")
            t2 = make_studio_tile(plan_b_frames[k], zoom=2, label=f"PLAN B: ALGO PALETTE f{k+1}/8")
            W = t0.width * 3 + 8
            H = t0.height
            canvas = Image.new("RGB", (W, H), (210, 214, 222))
            canvas.paste(t0, (0, 0))
            canvas.paste(t1, (t0.width + 4, 0))
            canvas.paste(t2, (t0.width * 2 + 8, 0))
            gif_frames.append(canvas)
        g_out = ART / f"ol_ab_cleanup_compare_{speed_name}_{tag}.gif"
        gif_frames[0].save(
            g_out, save_all=True, append_images=gif_frames[1:],
            duration=dur_ms, loop=0, optimize=False
        )
        print(f"GIF_OK: {g_out} ({g_out.stat().st_size // 1024} KB)")

    # 2. Build Static 4x Macro Pixel-Zoom QA Sheet comparing key frames (f01, f03, f05, f07)
    # 3 columns (ORIGINAL | PLAN A: BANANA | PLAN B: ALGO) x 4 rows (f01 full 2x, f01 4x upper body, f05 4x upper body, f05 4x legs/coat)
    col_w = 340
    row_h = 260
    hdr_h = 40
    qa = Image.new("RGB", (col_w * 3 + 16, hdr_h + row_h * 4 + 16), (220, 224, 232))
    dr = ImageDraw.Draw(qa)
    dr.rectangle([0, 0, qa.width, hdr_h], fill=(238, 240, 244))
    dr.text((12, 12), f"OL 4.3-HEAD SPRITE CLEANUP A/B TEST ({tag.upper()}) | LEFT: ORIGINAL v21 | MID: PLAN A (BANANA) | RIGHT: PLAN B (ALGO 1PX)", fill=(22, 24, 34))

    def paste_zoom(frame_240, box, zoom, rx, ry, title):
        x0, y0, x1, y1 = box
        sub = frame_240[y0:y1, x0:x1, :]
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

    rows_spec = [
        (0, (52, 88, 196, 212), 2, "f01 FULL BODY (2x)"),
        (0, (74, 92, 158, 150), 4, "f01 4x FACE + COAT + ARM + SCISSORS"),
        (4, (74, 92, 158, 150), 4, "f05 4x FACE + COAT + ARM + SCISSORS"),
        (2, (58, 134, 142, 192), 4, "f03 4x COAT HEM + LEGS + HEELS"),
    ]
    sets = [
        ("ORIGINAL v21", orig_frames),
        ("PLAN A: BANANA", plan_a_frames),
        ("PLAN B: ALGO 1px", plan_b_frames),
    ]
    for r_idx, (fi, box, zm, desc) in enumerate(rows_spec):
        ry = hdr_h + 4 + r_idx * (row_h + 4)
        for c_idx, (sname, frs) in enumerate(sets):
            rx = 4 + c_idx * (col_w + 4)
            paste_zoom(frs[fi], box, zm, rx, ry, f"{sname} | {desc}")

    qa_out = ART / f"ol_ab_cleanup_qa_{tag}.jpg"
    qa.save(qa_out, quality=92)
    print(f"QA_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["prep", "compare"], required=True)
    ap.add_argument("--banana-out", type=str, default="")
    ap.add_argument("--tag", type=str, default="v1")
    args = ap.parse_args()
    if args.phase == "prep":
        run_prep()
    else:
        run_compare(args.banana_out, args.tag)
