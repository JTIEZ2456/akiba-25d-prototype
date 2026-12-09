"""
OL 4.3-Head Mode B — Step 4C (4x -> 1x Ink-Preserving Pixelization for 10-Frame RUN + QA Sheet & GIFs):
Converts 960x960 (4x supersampled) Color + Part-ID renders into razor-sharp 240x240 native pixel sprites
(EXACT 1:1 pixel density match to 160x160 STAY where 1.60m OL = 116px!).
Features:
  - Exact lin_to_srgb_255() Part-ID decoding
  - Full Leg <-> Coat/Torso & Leg_Near <-> Leg_Far & Hand_Fist <-> Scissor 1px contour locking
  - Rigid Front-Edge + Crown-Welded 1:1 Original Banana A-Version Face Lock (0.0px drift!)
  - Bright #EAECEF studio backdrop for QA sheet, 4x macro closeups, and 1x / 0.4x GIFs
  - Transparent RGBA 10-frame sprite sheets (2400x240) ready for Godot 4.7.2!
"""
import argparse
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
RENDER_ROOT = WORK_DIR / "renders_4x_run"
OUT_SPRITES = WORK_DIR / "sprites_240px"
OUT_SPRITES.mkdir(parents=True, exist_ok=True)

NATIVE = 240
SS = 4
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

CONTOUR_PAIRS = {
    frozenset(("Arm_Near", "Torso")),
    frozenset(("Arm_Near", "Coat_L")),
    frozenset(("Arm_Far", "Torso")),
    frozenset(("Arm_Far", "Coat_R")),
    frozenset(("Scissor_Blade_C", "Torso")),
    frozenset(("Scissor_Blade_C", "HairBack")),
    frozenset(("Scissor_Blade_C", "Head")),
    frozenset(("Scissor_Blade_C", "Coat_L")),
    frozenset(("Scissor_Blade_C", "Coat_R")),
    frozenset(("Scissor_Blade_C", "Coat_InnerBack")),
    frozenset(("Scissor_Blade_D", "Torso")),
    frozenset(("Scissor_Blade_D", "HairBack")),
    frozenset(("Scissor_Blade_D", "Head")),
    frozenset(("Scissor_Blade_D", "Coat_L")),
    frozenset(("Scissor_Blade_D", "Coat_R")),
    frozenset(("Scissor_Blade_D", "Coat_InnerBack")),
    frozenset(("Scissor_Blade_C", "Arm_Near")),
    frozenset(("Scissor_Blade_D", "Arm_Near")),
    frozenset(("Hand_Fist_Near", "Scissor_Blade_C")),
    frozenset(("Hand_Fist_Near", "Scissor_Blade_D")),
    frozenset(("Hand_Fist_Near", "Arm_Near")),
    frozenset(("Scissor_Blade_C", "Scissor_Blade_D")),
    frozenset(("Leg_Near", "Leg_Far")),
    frozenset(("Leg_Near", "Coat_InnerBack")),
    frozenset(("Leg_Far", "Coat_InnerBack")),
    frozenset(("Leg_Near", "Coat_L")),
    frozenset(("Leg_Far", "Coat_R")),
    frozenset(("Leg_Near", "Coat_R")),
    frozenset(("Leg_Far", "Coat_L")),
    frozenset(("Leg_Near", "Torso")),
    frozenset(("Leg_Far", "Torso")),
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

    return {
        "right": extract_face_patch(nat_right),
        "left":  extract_face_patch(nat_left),
    }


ORIG_FACE_STAMPS = build_original_face_stamps()


def lock_crisp_ol_face_run(out, pid_idx, vname, locked_offset=None):
    """
    Welds the 100% ORIGINAL Banana A-Version face rigidly to (x_front_edge, y_crown) of the rigid
    0.00 deg upright Head component -> 0.0px jitter relative to hair crown & bangs during sprint!
    Returns (locked_offset, y_crown, (dst_x0, dst_y0, pw, ph)).
    """
    head_id = PID_NAMES.index("Head")
    h_mask = (pid_idx == head_id)
    hl, hn = ndimage.label(h_mask)
    if hn == 0:
        return locked_offset, 0, (0, 0, 0, 0)
    if hn > 1:
        hsz = ndimage.sum(h_mask, hl, range(1, hn + 1))
        h_mask = (hl == (int(np.argmax(hsz)) + 1))
    ys_h, xs_h = np.where(h_mask)
    if len(ys_h) < 30:
        return locked_offset, 0, (0, 0, 0, 0)

    patch_rgb, patch_mask = ORIG_FACE_STAMPS[vname]
    ph, pw, _ = patch_rgb.shape

    y_crown = int(ys_h.min())
    # Front-facing hair/brow edge is 100% unoccluded during forward sprint!
    x_front = int(xs_h.max()) if vname == "right" else int(xs_h.min())

    if locked_offset is None:
        cur_r = out[:, :, 0].astype(int)
        cur_g = out[:, :, 1].astype(int)
        cur_b = out[:, :, 2].astype(int)
        live_skin = h_mask & (cur_r > 180) & (cur_g > 135) & ((cur_r - cur_b) >= 14)
        ys_ls, xs_ls = np.where(live_skin)
        if len(xs_ls) >= 10:
            x_ctr = int(round(0.5 * (int(xs_ls.min()) + int(xs_ls.max()))))
            dy_from_crown = (int(ys_ls.max()) + 1 - ph) - y_crown
        else:
            x_ctr = int(round(0.5 * (int(xs_h.min()) + int(xs_h.max()))))
            dy_from_crown = (int(ys_h.max()) - ph) - y_crown
        dx_from_front = x_ctr - x_front
        locked_offset = (dx_from_front, dy_from_crown)

    dx_from_front, dy_from_crown = locked_offset
    dst_y0 = y_crown + dy_from_crown
    dst_x0 = (x_front + dx_from_front) - (pw // 2)

    for py in range(ph):
        for px in range(pw):
            if not patch_mask[py, px]:
                continue
            ty, tx = dst_y0 + py, dst_x0 + px
            if 0 <= ty < NATIVE and 0 <= tx < NATIVE and h_mask[ty, tx]:
                out[ty, tx, :3] = patch_rgb[py, px]
                out[ty, tx, 3] = 255
    return locked_offset, y_crown, (dst_x0, dst_y0, pw, ph)


def pixelize_4x_frame(col_path, pid_path, vname="right", locked_offset=None):
    col = np.array(Image.open(col_path).convert("RGBA"))
    pid = np.array(Image.open(pid_path).convert("RGBA"))

    c_blk = col.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = pid.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)

    sub_op = c_blk[:, :, :, 3] > 128
    cov = np.sum(sub_op, axis=2)
    fg = cov >= 6

    p_rgb_mean = np.zeros((NATIVE, NATIVE, 3), dtype=np.float32)
    ys_fg, xs_fg = np.where(fg)
    for r_i, c_i in zip(ys_fg, xs_fg):
        op_mask = sub_op[r_i, c_i]
        p_rgb_mean[r_i, c_i] = np.median(p_blk[r_i, c_i, op_mask, :3], axis=0)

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

    # Selective 1px interior part-contour separation (0.82 dark lock)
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

    # Crisp 1px 4-connected exterior outline
    dil = ndimage.binary_dilation(fg, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool))
    out[dil & (~fg)] = OUTLINE_COL

    # Weld original Banana face rigidly to Head front-edge + crown!
    locked_offset, y_crown, fbox = lock_crisp_ol_face_run(out, pid_idx, vname, locked_offset)

    # Locate fist bbox for QA macro crop
    fist_id = PID_NAMES.index("Hand_Fist_Near")
    f_ys, f_xs = np.where(pid_idx == fist_id)
    fist_ctr = (int(np.mean(f_xs)), int(np.mean(f_ys))) if len(f_xs) > 0 else (NATIVE // 2, NATIVE // 2)
    return Image.fromarray(out, mode="RGBA"), locked_offset, y_crown, fbox, fist_ctr


def composite_on_bg(rgba_im, bg_rgb=STUDIO_BG, scale=1):
    bg = Image.new("RGB", rgba_im.size, bg_rgb)
    bg.paste(rgba_im, (0, 0), rgba_im)
    if scale > 1:
        bg = bg.resize((rgba_im.width * scale, rgba_im.height * scale), Image.Resampling.NEAREST)
    return bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v1")
    args = ap.parse_args()
    tag = args.tag

    all_frames = {}
    meta_stats = {}

    for mode_name in ("run_armed", "run_unarmed"):
        for vname in ("right", "left"):
            key = f"{mode_name}_{vname}"
            col_dir = RENDER_ROOT / key / "color"
            pid_dir = RENDER_ROOT / key / "partid"
            frames = []
            locked_off = None
            crowns = []
            fboxes = []
            fists = []
            for f_i in range(1, 11):
                im, locked_off, y_c, fbox, fctr = pixelize_4x_frame(
                    col_dir / f"f{f_i:02d}.png",
                    pid_dir / f"f{f_i:02d}.png",
                    vname=vname,
                    locked_offset=locked_off,
                )
                frames.append(im)
                crowns.append(y_c)
                fboxes.append(fbox)
                fists.append(fctr)
            all_frames[key] = frames
            meta_stats[key] = (crowns, fboxes, fists)

            # Save Godot-ready transparent RGBA 10-frame sprite sheet (2400x240)
            sheet = Image.new("RGBA", (NATIVE * 10, NATIVE), (0, 0, 0, 0))
            for idx, fr in enumerate(frames):
                sheet.paste(fr, (idx * NATIVE, 0))
            out_sp = OUT_SPRITES / f"OL_43Head_{key}_240px.png"
            sheet.save(out_sp)
            print(f"SPRITE_SHEET_OK: {out_sp.name} | head_y_crown={min(crowns)}..{max(crowns)} (bob={max(crowns)-min(crowns)}px)")

    # Save 2x crisp Nearest-Neighbor GIFs on bright #EAECEF backdrop (1x = 60ms/f, 0.4x slow = 150ms/f)
    for mode_name in ("run_armed", "run_unarmed"):
        frs = [composite_on_bg(f, STUDIO_BG, scale=2) for f in all_frames[f"{mode_name}_right"]]
        # Add subtle ground line on GIF frames so foot contact reads immediately!
        ground_row = 208 * 2
        for im in frs:
            d = ImageDraw.Draw(im)
            d.line([(16, ground_row), (im.width - 16, ground_row)], fill=(196, 202, 212), width=2)
        frs[0].save(ART / f"ol_43head_{mode_name}_right_1x_{tag}.gif", save_all=True, append_images=frs[1:], duration=60, loop=0)
        frs[0].save(ART / f"ol_43head_{mode_name}_right_slow_{tag}.gif", save_all=True, append_images=frs[1:], duration=150, loop=0)

    # --------------------------------------------------------------------------
    # BUILD COMPREHENSIVE BRIGHT #EAECEF QA SHEET (< 500KB pure-ASCII JPEG!)
    # --------------------------------------------------------------------------
    # Layout:
    # - Header (40px)
    # - Row 1 & 2: Armed Run Right f01..f10 (5 cols x 2 rows, each 240x240) -> 1200 x 480
    # - Row 3: Unarmed Run Right f01..f05 (5 cols x 1 row, each 240x240) -> 1200 x 240
    # - Row 4: 4x Macro Closeups (Face f02, Grip Fist f02, Grip Fist f05, Legs/Coat f02, Legs/Coat f05) -> 1200 x 240
    W_QA = NATIVE * 5
    H_QA = 44 + NATIVE * 4
    qa = Image.new("RGB", (W_QA, H_QA), STUDIO_BG)
    qd = ImageDraw.Draw(qa)

    a_crowns, a_fboxes, a_fists = meta_stats["run_armed_right"]
    u_crowns, _, _ = meta_stats["run_unarmed_right"]
    qd.text(
        (14, 12),
        f"OL 4.3-HEAD RUN ({tag.upper()} | 10f / 60ms = 16.7fps | 240x240 Exact 1:1 Pitch = 116px) | "
        f"Head Bob: Armed={max(a_crowns)-min(a_crowns)}px, Unarmed={max(u_crowns)-min(u_crowns)}px | Bright #EAECEF QA",
        fill=(26, 28, 40),
    )

    BEAT_LABELS = [
        "f01 DRIVE (Far Push)", "f02 FLIGHT (Max Wide)", "f03 CONTACT (Near Flat)",
        "f04 DOWN (Heel Peak)", "f05 PASSING (Tight Coil)",
        "f06 DRIVE (Near Push)", "f07 FLIGHT (Max Wide)", "f08 CONTACT (Far Flat)",
        "f09 DOWN (Heel Peak)", "f10 PASSING (Tight Coil)",
    ]

    # Row 1 & 2: Armed Run f01..f10
    y_head_rail = min(a_crowns)
    for i, fr in enumerate(all_frames["run_armed_right"]):
        r, c = divmod(i, 5)
        ox, oy = c * NATIVE, 44 + r * NATIVE
        cell = composite_on_bg(fr, STUDIO_BG, scale=1)
        qa.paste(cell, (ox, oy))
        qd.line([(ox, oy + 208), (ox + NATIVE, oy + 208)], fill=(182, 188, 200), width=1)
        qd.line([(ox, oy + y_head_rail), (ox + NATIVE, oy + y_head_rail)], fill=(208, 198, 224), width=1)
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(200, 206, 216))
        qd.text((ox + 6, oy + 6), f"ARMED {BEAT_LABELS[i]}", fill=(32, 34, 48))

    # Row 3: Unarmed Run f01..f05
    for i in range(5):
        ox, oy = i * NATIVE, 44 + NATIVE * 2
        cell = composite_on_bg(all_frames["run_unarmed_right"][i], STUDIO_BG, scale=1)
        qa.paste(cell, (ox, oy))
        qd.line([(ox, oy + 208), (ox + NATIVE, oy + 208)], fill=(182, 188, 200), width=1)
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(200, 206, 216))
        qd.text((ox + 6, oy + 6), f"UNARMED {BEAT_LABELS[i]}", fill=(32, 34, 48))

    # Row 4: 5 Macro 4x Zoom Panels (each 240x240 from a 60x60 native crop!)
    def paste_macro(col_idx, fr_rgba, cx, cy, title):
        ox, oy = col_idx * NATIVE, 44 + NATIVE * 3
        x0 = max(0, min(NATIVE - 60, cx - 30))
        y0 = max(0, min(NATIVE - 60, cy - 30))
        crop = composite_on_bg(fr_rgba, STUDIO_BG, scale=1).crop((x0, y0, x0 + 60, y0 + 60))
        zoom = crop.resize((NATIVE, NATIVE), Image.Resampling.NEAREST)
        qa.paste(zoom, (ox, oy))
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(160, 168, 182))
        qd.rectangle([ox + 2, oy + 2, ox + 228, oy + 20], fill=(246, 248, 250))
        qd.text((ox + 6, oy + 5), title, fill=(24, 26, 38))

    f2_box = a_fboxes[1]
    paste_macro(0, all_frames["run_armed_right"][1], f2_box[0] + f2_box[2] // 2, f2_box[1] + f2_box[3] // 2, "4x FACE (Armed f02 Flight)")
    paste_macro(1, all_frames["run_armed_right"][1], a_fists[1][0], a_fists[1][1], "4x FIST GRIP (Armed f02)")
    paste_macro(2, all_frames["run_armed_right"][4], a_fists[4][0], a_fists[4][1], "4x FIST GRIP (Armed f05)")
    paste_macro(3, all_frames["run_armed_right"][1], 138, 168, "4x LEGS + COAT (f02 Wide)")
    paste_macro(4, all_frames["run_armed_right"][4], 138, 168, "4x LEGS + COAT (f05 Coil)")

    qa_out = ART / f"ol_43head_run_qa_{tag}.jpg"
    qa.save(qa_out, quality=92, subsampling=0)
    print(f"RUN_QA_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
