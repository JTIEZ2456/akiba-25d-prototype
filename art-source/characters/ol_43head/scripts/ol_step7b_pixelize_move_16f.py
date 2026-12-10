"""
OL 4.3-Head MOVE (Walk) — Step 7B (16-Frame 240x240 Pixelization + 6e/6d Clarity Pass + 8-Point QA):
Strictly enforces ALL rules in OL_SPRITE_CLARITY_PIPELINE.md:
  - Exact lin_to_srgb_255() Part-ID decoding; omits fake Leg<->Torso horizontal seam!
  - Outputs non-destructive OL_43Head_move_*_240px_clean.png (never overwritten!)
  - Chains Step A (ol_step6e_upperbody_stamp.py, BOUNCE_GAIN=2.0) -> Step B (ol_step6d_structure_pass.py --strength 0.6)
    to produce OL_43Head_move_*_240px_stamp.png!
  - Builds bright #EAECEF 16f QA contact sheet (<500KB pure-ASCII JPEG), 2x 1x/slow GIFs,
    and 4x NN _clean vs _stamp side-by-side comparison GIF, plus prints quantitative QA metrics!
"""
import argparse
import os
import subprocess
import sys
import tempfile
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
SCRIPTS_DIR = WORK_DIR / "scripts"
RENDER_ROOT = WORK_DIR / "renders_4x_move240"
OUT_SPRITES = WORK_DIR / "sprites_240px"
QA_DIR = WORK_DIR / "qa"
OUT_SPRITES.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

NATIVE = 240
SS = 4
N_FRAMES = 16
OUTLINE_COL = np.array([24, 21, 34, 255], dtype=np.uint8)
STUDIO_BG = (234, 236, 239)


def lin_to_srgb_255(rgb_lin):
    a = np.array(rgb_lin, dtype=np.float32)
    srgb = np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.power(np.clip(a, 0.0, 1.0), 1.0 / 2.4) - 0.055)
    return np.round(np.clip(srgb, 0.0, 1.0) * 255.0).astype(np.float32)


PID_LIN_TABLE = {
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
PID_NAMES = list(PID_LIN_TABLE.keys())
PID_MAT = np.stack([lin_to_srgb_255(PID_LIN_TABLE[k]) for k in PID_NAMES], axis=0)

# Strictly obey OL_SPRITE_CLARITY_PIPELINE.md: NO Torso<->Leg / Torso<->Coat / Torso<->Head box lines!
CONTOUR_PAIRS = {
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
    frozenset(("Leg_Near", "Leg_Far")),
}
PAIR_IDX_SET = {
    frozenset((PID_NAMES.index(a), PID_NAMES.index(b)))
    for (a, b) in [tuple(p) for p in CONTOUR_PAIRS]
}


def build_original_face_stamps():
    raw = Image.open(ART / "ol_stay_A_43head.jpg").convert("RGB")
    r_arr = np.array(raw)
    nat_left = r_arr[4::8, 4::8, :].copy()
    nat_right = np.fliplr(nat_left).copy()

    def extract_face_patch(nat_rgb):
        sub = nat_rgb[18:42, 42:86]
        is_skin = (sub[:, :, 0] > 180) & (sub[:, :, 1] > 135) & ((sub[:, :, 0].astype(int) - sub[:, :, 2].astype(int)) >= 14)
        ys_s, xs_s = np.where(is_skin)
        fy0, fy1 = 18 + int(ys_s.min()) - 2, 18 + int(ys_s.max()) + 1
        fx0, fx1 = 42 + int(xs_s.min()) - 1, 42 + int(xs_s.max()) + 2
        patch = nat_rgb[fy0:fy1, fx0:fx1].copy().astype(np.float32)

        luma = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]
        patch[luma < 78] *= 0.72
        is_purp = (patch[:, :, 2] - patch[:, :, 1] > 28) & (patch[:, :, 0] > 85) & (luma >= 65) & (luma < 210)
        if np.any(is_purp):
            p_px = patch[is_purp]
            p_px[:, 0] = np.clip(p_px[:, 0] * 1.06, 0, 255)
            p_px[:, 1] = np.clip(p_px[:, 1] * 0.80, 0, 255)
            p_px[:, 2] = np.clip(p_px[:, 2] * 1.15, 0, 255)
            patch[is_purp] = p_px
        is_bright_white = (patch[:, :, 0] > 235) & (patch[:, :, 1] > 224) & (patch[:, :, 2] > 218)
        patch[is_bright_white] = [255, 253, 255]
        ph, pw, _ = patch.shape
        low = patch[max(0, ph - 5):ph - 1, :]
        is_mouth_line = (low[:, :, 0] > 165) & (low[:, :, 0] < 238) & (low[:, :, 1] < 168) & ((low[:, :, 0] - low[:, :, 1]) > 42)
        if np.any(is_mouth_line):
            low[is_mouth_line, 0] *= 0.88
            low[is_mouth_line, 1] *= 0.78
            low[is_mouth_line, 2] *= 0.78
            patch[max(0, ph - 5):ph - 1, :] = low

        p_u8 = np.clip(patch, 0, 255).astype(np.uint8)
        is_face_core = (
            ((p_u8[:, :, 0] > 175) & (p_u8[:, :, 1] > 125)) |
            ((p_u8[:, :, 2].astype(int) - p_u8[:, :, 1].astype(int) > 25) & (p_u8[:, :, 0] > 75))
        )
        face_mask = ndimage.binary_fill_holes(is_face_core)
        up_shift = np.zeros_like(face_mask)
        up_shift[:-1, :] = face_mask[1:, :]
        face_mask |= (up_shift & (luma < 85))
        return p_u8, face_mask

    return {"right": extract_face_patch(nat_right), "left": extract_face_patch(nat_left)}


ORIG_FACE_STAMPS = build_original_face_stamps()


def lock_crisp_ol_face(out, pid_idx, vname, locked_anchor=None):
    head_id = PID_NAMES.index("Head")
    h_mask = (pid_idx == head_id)
    hl, hn = ndimage.label(h_mask)
    if hn == 0:
        return locked_anchor, 0, (NATIVE // 2, 110)
    if hn > 1:
        hsz = ndimage.sum(h_mask, hl, range(1, hn + 1))
        h_mask = (hl == (int(np.argmax(hsz)) + 1))
    ys_h, xs_h = np.where(h_mask)
    if len(ys_h) < 30:
        return locked_anchor, 0, (NATIVE // 2, 110)

    patch_rgb, patch_mask = ORIG_FACE_STAMPS[vname]
    ph, pw, _ = patch_rgb.shape
    y_crown = int(ys_h.min())
    hc = (int(round(0.5 * (int(xs_h.min()) + int(xs_h.max())))), int(round(0.5 * (int(ys_h.min()) + int(ys_h.max())))))

    if locked_anchor is None:
        cur_r = out[:, :, 0].astype(int)
        cur_g = out[:, :, 1].astype(int)
        cur_b = out[:, :, 2].astype(int)
        live_skin = h_mask & (cur_r > 180) & (cur_g > 135) & ((cur_r - cur_b) >= 14)
        ys_ls, xs_ls = np.where(live_skin)
        if len(xs_ls) >= 10:
            x_ctr = int(round(0.5 * (int(xs_ls.min()) + int(xs_ls.max()))))
            dy_from_crown = (int(ys_ls.max()) + 1 - ph) - y_crown
        else:
            x_ctr = hc[0]
            dy_from_crown = (int(ys_h.max()) - ph) - y_crown
        locked_anchor = (x_ctr, dy_from_crown)

    x_ctr, dy_from_crown = locked_anchor
    dst_y0 = y_crown + dy_from_crown
    dst_x0 = x_ctr - (pw // 2)

    for py in range(ph):
        for px in range(pw):
            if not patch_mask[py, px]:
                continue
            ty, tx = dst_y0 + py, dst_x0 + px
            if 0 <= ty < NATIVE and 0 <= tx < NATIVE and h_mask[ty, tx]:
                out[ty, tx, :3] = patch_rgb[py, px]
                out[ty, tx, 3] = 255
    return locked_anchor, y_crown, hc


def pixelize_4x_frame(col_path, pid_path, vname="right", locked_anchor=None):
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

    dists = np.sum((p_rgb_mean[:, :, None, :] - PID_MAT[None, None, :, :]) ** 2, axis=3)
    pid_idx = np.argmin(dists, axis=2)
    pid_idx[~fg] = -1

    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    head_id = PID_NAMES.index("Head")
    sc_c_id = PID_NAMES.index("Scissor_Blade_C")
    sc_d_id = PID_NAMES.index("Scissor_Blade_D")

    for r_i, c_i in zip(ys_fg, xs_fg):
        op_rgb = c_blk[r_i, c_i, sub_op[r_i, c_i], :3].astype(np.float32)
        luma = 0.299 * op_rgb[:, 0] + 0.587 * op_rgb[:, 1] + 0.114 * op_rgb[:, 2]
        pid_here = pid_idx[r_i, c_i]
        if pid_here == head_id:
            dark_n = np.sum(luma < 58)
            bright_n = np.sum(luma > 235)
            if dark_n >= 5:
                rgb = np.median(op_rgb[luma < 58], axis=0)
            elif bright_n >= 4:
                rgb = np.median(op_rgb[luma > 235], axis=0)
            else:
                med = np.median(op_rgb, axis=0)
                rgb = op_rgb[np.argmin(np.sum((op_rgb - med) ** 2, axis=1))]
        else:
            dark_n = np.sum(luma < 55)
            is_vio = (op_rgb[:, 2] - op_rgb[:, 1] > 28) & (op_rgb[:, 0] - op_rgb[:, 1] > 12)
            if pid_here in (sc_c_id, sc_d_id) and np.sum(is_vio) >= 3:
                rgb = np.median(op_rgb[is_vio], axis=0)
            elif dark_n >= 5:
                rgb = np.median(op_rgb[luma < 55], axis=0)
            else:
                med = np.median(op_rgb, axis=0)
                rgb = op_rgb[np.argmin(np.sum((op_rgb - med) ** 2, axis=1))]
        out[r_i, c_i, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        out[r_i, c_i, 3] = 255

    seam_mask = np.zeros((NATIVE, NATIVE), dtype=bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = pid_idx[:NATIVE - dy, :NATIVE - dx]
        b = pid_idx[dy:, dx:]
        diff = (a >= 0) & (b >= 0) & (a != b)
        ys_d, xs_d = np.where(diff)
        for y0, x0 in zip(ys_d, xs_d):
            if frozenset((int(a[y0, x0]), int(b[y0, x0]))) in PAIR_IDX_SET:
                seam_mask[y0, x0] = True
    if seam_mask.any():
        cur_rgb = out[seam_mask, :3].astype(np.float32)
        out[seam_mask, :3] = np.clip(cur_rgb * 0.18 + OUTLINE_COL[:3] * 0.82, 0, 255).astype(np.uint8)

    dil = ndimage.binary_dilation(fg, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool))
    out[dil & (~fg)] = OUTLINE_COL

    locked_anchor, y_crown, hc = lock_crisp_ol_face(out, pid_idx, vname, locked_anchor=locked_anchor)
    return Image.fromarray(out, mode="RGBA"), locked_anchor, y_crown, hc


def composite_on_bg(rgba_im, bg_rgb=STUDIO_BG, scale=1):
    bg = Image.new("RGB", rgba_im.size, bg_rgb)
    bg.paste(rgba_im, (0, 0), rgba_im)
    if scale > 1:
        bg = bg.resize((rgba_im.width * scale, rgba_im.height * scale), Image.Resampling.NEAREST)
    return bg


def slice_strip(path: Path):
    im = Image.open(path).convert("RGBA")
    return [im.crop((i * NATIVE, 0, (i + 1) * NATIVE, NATIVE)) for i in range(N_FRAMES)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v1")
    args = ap.parse_args()
    tag = args.tag

    # 1. Pixelize all 4 variants -> *_240px_clean.png (non-destructive!)
    clean_paths = {}
    stats = {}
    for mode_name in ("move_armed", "move_unarmed"):
        for vname in ("right", "left"):
            key = f"{mode_name}_{vname}"
            col_dir = RENDER_ROOT / key / "color"
            pid_dir = RENDER_ROOT / key / "partid"
            frames, crowns, hcs, feet = [], [], [], []
            anc = None
            for f_i in range(1, N_FRAMES + 1):
                im, anc, y_c, hc = pixelize_4x_frame(
                    col_dir / f"f{f_i:02d}.png",
                    pid_dir / f"f{f_i:02d}.png",
                    vname=vname,
                    locked_anchor=anc,
                )
                frames.append(im)
                crowns.append(y_c)
                hcs.append(hc)
                ys_op = np.where(np.array(im)[:, :, 3] > 128)[0]
                feet.append(int(ys_op.max()) if len(ys_op) else -1)
            stats[key] = (crowns, hcs, feet)

            sheet = Image.new("RGBA", (NATIVE * N_FRAMES, NATIVE), (0, 0, 0, 0))
            for idx, fr in enumerate(frames):
                sheet.paste(fr, (idx * NATIVE, 0))
            out_clean = OUT_SPRITES / f"OL_43Head_{key}_240px_clean.png"
            sheet.save(out_clean)
            clean_paths[key] = out_clean
            print(f"MOVE16_CLEAN_OK: {out_clean.name} | head_y={min(crowns)}..{max(crowns)} (bob={max(crowns)-min(crowns)}px) | foot_y={min(feet)}..{max(feet)}")

    # 2. Run OL_SPRITE_CLARITY_PIPELINE.md (Step A: 6e BOUNCE_GAIN=2.0 -> Step B: 6d --strength 0.6)!
    env = os.environ.copy()
    env["BOUNCE_GAIN"] = "2.0"
    stamp_paths = {}
    for key, clean_p in clean_paths.items():
        pid_dir = RENDER_ROOT / key / "partid"
        raw_tmp = Path(tempfile.gettempdir()) / f"{key}_stamp_raw.png"
        out_stamp = OUT_SPRITES / f"OL_43Head_{key}_240px_stamp.png"
        print(f"--- Clarity Pass (6e -> 6d): {key} ---")
        subprocess.run([
            sys.executable, str(SCRIPTS_DIR / "ol_step6e_upperbody_stamp.py"),
            str(WORK_DIR), str(clean_p), str(pid_dir), str(raw_tmp)
        ], check=True, env=env)
        subprocess.run([
            sys.executable, str(SCRIPTS_DIR / "ol_step6d_structure_pass.py"),
            "--strength", "0.6", str(raw_tmp), str(pid_dir), str(out_stamp)
        ], check=True, env=env)
        stamp_paths[key] = out_stamp

    # 3. Quantitative QA check #4 (skirt-hem transient skin pixel count on y=148..172, x=95..145, excluding Arm_*!)
    arm_ids = {PID_NAMES.index("Arm_Near"), PID_NAMES.index("Arm_Far"), PID_NAMES.index("Hand_Fist_Near")}
    for key in ("move_armed_right", "move_unarmed_right"):
        frs_st = [np.array(im) for im in slice_strip(stamp_paths[key])]
        frs_cl = [np.array(im) for im in slice_strip(clean_paths[key])]
        pid_dir = RENDER_ROOT / key / "partid"
        non_arm_masks = []
        for fi in range(1, N_FRAMES + 1):
            p_arr = np.array(Image.open(pid_dir / f"f{fi:02d}.png").convert("RGBA"))
            pb = p_arr.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
            sub_op = pb[:, :, :, 3] > 128
            fg = np.sum(sub_op, axis=2) >= 6
            pm = np.zeros((NATIVE, NATIVE, 3), dtype=np.float32)
            ys_f, xs_f = np.where(fg)
            for ri, ci in zip(ys_f, xs_f):
                pm[ri, ci] = np.median(pb[ri, ci, sub_op[ri, ci], :3], axis=0)
            pidx = np.argmin(np.sum((pm[:, :, None, :] - PID_MAT[None, None, :, :]) ** 2, axis=3), axis=2)
            pidx[~fg] = -1
            non_arm_masks.append(~np.isin(pidx[148:172, 95:145], list(arm_ids)))

        skin_stack = np.stack([
            non_arm_masks[i] & (a[148:172, 95:145, 3] > 128) & (a[148:172, 95:145, 0].astype(int) > 140) &
            ((a[148:172, 95:145, 0].astype(int) - a[148:172, 95:145, 2].astype(int)) > 30)
            for i, a in enumerate(frs_cl)
        ], axis=0)
        perm = ndimage.binary_dilation(skin_stack.mean(0) >= 0.5, iterations=1)
        trans_counts = []
        for i, a in enumerate(frs_st):
            sk = non_arm_masks[i] & (a[148:172, 95:145, 3] > 128) & (a[148:172, 95:145, 0].astype(int) > 140) & ((a[148:172, 95:145, 0].astype(int) - a[148:172, 95:145, 2].astype(int)) > 30)
            trans_counts.append(int((sk & (~perm)).sum()))
        print(f"QA_HEMSKIN_NON_ARM [{key}]: perm_tear_px={int(perm.sum())}, transient_skin_per_frame={trans_counts} (max={max(trans_counts)})")

    # 4. Build GIFs & Bright #EAECEF QA Contact Sheet (<500KB pure-ASCII JPEG)!
    ms_1x = 67   # 15.0 fps matching akiba_stage_01.gd MOVE timing!
    ms_slow = 150
    armed_r_stamp = slice_strip(stamp_paths["move_armed_right"])
    armed_r_clean = slice_strip(clean_paths["move_armed_right"])
    unarmed_r_stamp = slice_strip(stamp_paths["move_unarmed_right"])
    armed_l_stamp = slice_strip(stamp_paths["move_armed_left"])

    # 2x 1x & slow GIFs in artifact dir
    for label, frs_rgba in [("move_armed_right", armed_r_stamp), ("move_unarmed_right", unarmed_r_stamp)]:
        frs = [composite_on_bg(f, STUDIO_BG, scale=2) for f in frs_rgba]
        for im in frs:
            d = ImageDraw.Draw(im)
            d.line([(16, 208 * 2), (im.width - 16, 208 * 2)], fill=(192, 198, 210), width=2)
        frs[0].save(ART / f"ol_43head_{label}_1x_{tag}.gif", save_all=True, append_images=frs[1:], duration=ms_1x, loop=0)
        frs[0].save(ART / f"ol_43head_{label}_slow_{tag}.gif", save_all=True, append_images=frs[1:], duration=ms_slow, loop=0)

    # 4x NN Side-by-Side Comparison GIF (_clean vs _stamp, cropped around char x=45..195, y=75..220)
    cmp_frames = []
    for i in range(N_FRAMES):
        c1 = composite_on_bg(armed_r_clean[i], STUDIO_BG, 1).crop((45, 75, 195, 220)).resize((150 * 4, 145 * 4), Image.Resampling.NEAREST)
        c2 = composite_on_bg(armed_r_stamp[i], STUDIO_BG, 1).crop((45, 75, 195, 220)).resize((150 * 4, 145 * 4), Image.Resampling.NEAREST)
        pan = Image.new("RGB", (150 * 8 + 16, 145 * 4 + 32), STUDIO_BG)
        d = ImageDraw.Draw(pan)
        d.text((12, 8), f"CLEAN (3D Raw) f{i+1:02d}/16", fill=(28, 30, 44))
        d.text((150 * 4 + 20, 8), f"CLARITY (6e+6d Stamp) f{i+1:02d}/16", fill=(28, 30, 44))
        pan.paste(c1, (4, 28))
        pan.paste(c2, (150 * 4 + 12, 28))
        cmp_frames.append(pan)
    cmp_gif = QA_DIR / f"move_armed_right_clean_vs_stamp_4x_{tag}.gif"
    cmp_frames[0].save(cmp_gif, save_all=True, append_images=cmp_frames[1:], duration=75, loop=0)
    print(f"QA_COMPARE_GIF: {cmp_gif}")

    # Bright #EAECEF QA Contact Sheet: 4 cols x 4 rows (8 odd Armed Right + 4 Unarmed Right + 2 Armed Left + 2 4x Macros!)
    W_QA = NATIVE * 4
    H_QA = 44 + NATIVE * 4
    qa = Image.new("RGB", (W_QA, H_QA), STUDIO_BG)
    qd = ImageDraw.Draw(qa)

    a_crowns, a_hcs, a_feet = stats["move_armed_right"]
    qd.text(
        (12, 12),
        f"OL 4.3-HEAD MOVE ({tag.upper()} | Fina-Concept 16f / 15fps | 6e+6d Clarity | 240x240 Floor y=208) | "
        f"HeadBob={max(a_crowns)-min(a_crowns)}px FootY={min(a_feet)}..{max(a_feet)}",
        fill=(24, 26, 38),
    )

    beat_names = ["F01 ContactN", "F03 DownN", "F05 PassN", "F07 UpN", "F09 ContactF", "F11 DownF", "F13 PassF", "F15 UpF"]
    for idx_i, f_idx in enumerate([0, 2, 4, 6, 8, 10, 12, 14]):
        r, c = divmod(idx_i, 4)
        ox, oy = c * NATIVE, 44 + r * NATIVE
        qa.paste(composite_on_bg(armed_r_stamp[f_idx], STUDIO_BG, scale=1), (ox, oy))
        qd.line([(ox, oy + 208), (ox + NATIVE, oy + 208)], fill=(180, 186, 198), width=1)
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(198, 204, 216))
        qd.text((ox + 6, oy + 6), f"ARMED R {beat_names[idx_i]}", fill=(28, 30, 44))

    for idx_i, f_idx in enumerate([0, 4, 8, 12]):
        ox, oy = idx_i * NATIVE, 44 + NATIVE * 2
        qa.paste(composite_on_bg(unarmed_r_stamp[f_idx], STUDIO_BG, scale=1), (ox, oy))
        qd.line([(ox, oy + 208), (ox + NATIVE, oy + 208)], fill=(180, 186, 198), width=1)
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(198, 204, 216))
        qd.text((ox + 6, oy + 6), f"UNARMED R f{f_idx+1:02d}/16", fill=(28, 30, 44))

    # Row 3: 2 Armed Left checks + 2 4x Macro zooms (Upper Body & Legs/Skirt)
    for idx_i, f_idx in enumerate([0, 8]):
        ox, oy = idx_i * NATIVE, 44 + NATIVE * 3
        qa.paste(composite_on_bg(armed_l_stamp[f_idx], STUDIO_BG, scale=1), (ox, oy))
        qd.line([(ox, oy + 208), (ox + NATIVE, oy + 208)], fill=(180, 186, 198), width=1)
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(198, 204, 216))
        qd.text((ox + 6, oy + 6), f"ARMED LEFT f{f_idx+1:02d}/16", fill=(28, 30, 44))

    def paste_macro(col_idx, fr_rgba, cx, cy, title):
        ox, oy = col_idx * NATIVE, 44 + NATIVE * 3
        x0 = max(0, min(NATIVE - 60, cx - 30))
        y0 = max(0, min(NATIVE - 60, cy - 30))
        crop = composite_on_bg(fr_rgba, STUDIO_BG, scale=1).crop((x0, y0, x0 + 60, y0 + 60))
        qa.paste(crop.resize((NATIVE, NATIVE), Image.Resampling.NEAREST), (ox, oy))
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(156, 164, 178))
        qd.rectangle([ox + 2, oy + 2, ox + 230, oy + 20], fill=(246, 248, 250))
        qd.text((ox + 6, oy + 5), title, fill=(24, 26, 38))

    paste_macro(2, armed_r_stamp[0], a_hcs[0][0], a_hcs[0][1] + 14, "4x UPPER BODY & FACE (f01)")
    paste_macro(3, armed_r_stamp[0], 120, 176, "4x LEGS & SKIRT HEM (f01)")

    qa_out = ART / f"ol_43head_move_qa_{tag}.jpg"
    qa.save(qa_out, quality=88, subsampling=0)
    print(f"MOVE16_QA_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
