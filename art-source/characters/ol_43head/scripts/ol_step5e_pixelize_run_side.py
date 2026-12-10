"""
OL 4.3-Head Es-Style Side-Profile Run — Step 5E (4x -> 1x Ink-Preserving Pixelization + QA Sheet & GIFs):
Converts 960x960 (4x supersampled) Color + Part-ID passes into crisp 240x240 native pixel sprites
(EXACT 1:1 head-size & body pixel density match to 160x160 STAY!).
Features:
  - Exact lin_to_srgb_255() Part-ID decoding
  - Full Leg/Coat/Torso/Arm/Fist/Scissor 1px interior contour locking (excluding Head <-> HairBack!)
  - Rigid f01-locked side-profile Head stamp welded to (x_front, y_crown) -> 0.0px eye/bangs shimmer!
  - Bright #EAECEF studio backdrop for QA sheet, 4x macro closeups, and 1x (65ms) / 0.4x (160ms) GIFs
  - Transparent RGBA 8-frame sprite sheets (1920x240) ready for Godot 4.7.2!
"""
import argparse
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
SIDE_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\run_side")
RENDER_ROOT = SIDE_DIR / "renders_4x"
OUT_SPRITES = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\sprites_240px")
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


def pixelize_4x_frame(col_path, pid_path, vname="right", head_cache=None):
    col = np.array(Image.open(col_path).convert("RGBA"))
    pid = np.array(Image.open(pid_path).convert("RGBA"))

    c_blk = col.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = pid.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)

    sub_op = c_blk[:, :, :, 3] > 128
    fg = np.sum(sub_op, axis=2) >= 6

    p_rgb_mean = np.zeros((NATIVE, NATIVE, 3), dtype=np.float32)
    ys_fg, xs_fg = np.where(fg)
    for r_i, c_i in zip(ys_fg, xs_fg):
        op_mask = sub_op[r_i, c_i]
        p_rgb_mean[r_i, c_i] = np.median(p_blk[r_i, c_i, op_mask, :3], axis=0)

    dists = np.sum((p_rgb_mean[:, :, None, :] - PID_MAT[None, None, :, :]) ** 2, axis=3)
    pid_idx = np.argmin(dists, axis=2)
    pid_idx[~fg] = -1

    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    head_id = PID_NAMES.index("Head_Side")
    sc_c_id = PID_NAMES.index("Scissor_Blade_C")
    sc_d_id = PID_NAMES.index("Scissor_Blade_D")

    for r_i, c_i in zip(ys_fg, xs_fg):
        op_rgb = c_blk[r_i, c_i, sub_op[r_i, c_i], :3].astype(np.float32)
        luma = 0.299 * op_rgb[:, 0] + 0.587 * op_rgb[:, 1] + 0.114 * op_rgb[:, 2]
        pid_here = pid_idx[r_i, c_i]
        if pid_here == head_id:
            # Preserve vivid purple eye iris, sharp dark upper eyelash, and crisp white highlight!
            is_iris = (op_rgb[:, 2] - op_rgb[:, 1] > 28) & (op_rgb[:, 0] > 75) & (luma > 55) & (luma < 215)
            dark_n = np.sum(luma < 56)
            bright_n = np.sum(luma > 236)
            if np.sum(is_iris) >= 3:
                rgb = np.median(op_rgb[is_iris], axis=0)
            elif dark_n >= 5:
                rgb = np.median(op_rgb[luma < 56], axis=0)
            elif bright_n >= 4:
                rgb = np.median(op_rgb[luma > 236], axis=0)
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

    # Selective 1px interior part-contour separation (0.82 dark lock; excludes Head <-> HairBack!)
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

    # Rigid f01-locked side-profile Head stamp -> 0.0px eye/bangs shimmer across all 8 frames!
    # Keep ONLY the largest connected component of Head_Side so blended Red+Green scissor pixels never pollute y_crown!
    h_mask = (pid_idx == head_id)
    hl, hn = ndimage.label(h_mask)
    if hn > 1:
        hsz = ndimage.sum(h_mask, hl, range(1, hn + 1))
        h_mask = (hl == (int(np.argmax(hsz)) + 1))
    ys_h, xs_h = np.where(h_mask)
    y_crown = int(ys_h.min()) if len(ys_h) > 0 else 0
    x_front = (int(xs_h.max()) if vname == "right" else int(xs_h.min())) if len(xs_h) > 0 else 0
    if len(ys_h) > 20:
        if head_cache is None:
            # Strip white/silver AA rim halo along upper-back crown of Head_Side (strictly above eye level!)
            yy_g, xx_g = np.mgrid[0:NATIVE, 0:NATIVE]
            rgb_f = out[:, :, :3].astype(np.float32)
            luma_h = 0.299 * rgb_f[:, :, 0] + 0.587 * rgb_f[:, :, 1] + 0.114 * rgb_f[:, :, 2]
            chroma_h = rgb_f.max(axis=2) - rgb_f.min(axis=2)
            # Crown hair zone: top 14 rows of Head_Side (well above eyes/skin!)
            crown_halo = h_mask & (yy_g < y_crown + 14) & (luma_h > 105) & (chroma_h < 28)
            valid_dark_hair = h_mask & (yy_g < y_crown + 16) & (luma_h <= 105) & (luma_h > 30)
            if crown_halo.any() and valid_dark_hair.any():
                _, idx_h = ndimage.distance_transform_edt(~valid_dark_hair, return_indices=True)
                out[crown_halo, :3] = out[idx_h[0][crown_halo], idx_h[1][crown_halo], :3]
            y0, y1 = int(ys_h.min()), int(ys_h.max()) + 1
            x0, x1 = int(xs_h.min()), int(xs_h.max()) + 1
            head_cache = (out[y0:y1, x0:x1].copy(), h_mask[y0:y1, x0:x1].copy(), x0 - x_front, y0 - y_crown)
        else:
            h_patch, h_pmask, dx_off, dy_off = head_cache
            ph, pw, _ = h_patch.shape
            dy0 = y_crown + dy_off
            dx0 = x_front + dx_off
            # Erase live head shimmer and stamp exact rigid f01 head cleanly!
            out[h_mask] = 0
            for py in range(ph):
                for px in range(pw):
                    if not h_pmask[py, px]:
                        continue
                    ty, tx = dy0 + py, dx0 + px
                    if 0 <= ty < NATIVE and 0 <= tx < NATIVE:
                        out[ty, tx] = h_patch[py, px]
                        fg[ty, tx] = True

    # Seal tiny enclosed transparent pinholes (<= 6px, e.g. 2px gap inside waving back hair) before outer outline!
    fg_pre = out[:, :, 3] > 128
    holes = ndimage.binary_fill_holes(fg_pre) & (~fg_pre)
    if holes.any():
        hl_p, hn_p = ndimage.label(holes)
        tiny_holes = np.zeros_like(holes)
        for hi in range(1, hn_p + 1):
            hm = (hl_p == hi)
            if hm.sum() <= 6:
                tiny_holes |= hm
        if tiny_holes.any():
            _, idx_p = ndimage.distance_transform_edt(~fg_pre, return_indices=True)
            out[tiny_holes, :3] = out[idx_p[0][tiny_holes], idx_p[1][tiny_holes], :3]
            out[tiny_holes, 3] = 255

    # Crisp 1px 4-connected exterior outline
    fg_final = out[:, :, 3] > 128
    dil = ndimage.binary_dilation(fg_final, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool))
    out[dil & (~fg_final)] = OUTLINE_COL

    # Locate head & shoulder-grip pivot center for QA macro crops
    hc = (int(np.mean(xs_h)), int(np.mean(ys_h))) if len(xs_h) > 0 else (120, 120)
    fn_ys, fn_xs = np.where(pid_idx == PID_NAMES.index("Fist_Cap_Near"))
    pv_ys, pv_xs = np.where(pid_idx == PID_NAMES.index("Scissor_Pivot"))
    if len(fn_xs) > 0 and len(pv_xs) > 0:
        grip_c = (int(0.5 * (np.mean(fn_xs) + np.mean(pv_xs))), int(0.5 * (np.mean(fn_ys) + np.mean(pv_ys))))
    elif len(fn_xs) > 0:
        grip_c = (int(np.mean(fn_xs)), int(np.mean(fn_ys)))
    else:
        grip_c = (135, 140)

    return Image.fromarray(out, mode="RGBA"), head_cache, y_crown, hc, grip_c


def composite_on_bg(rgba_im, bg_rgb=STUDIO_BG, scale=1):
    bg = Image.new("RGB", rgba_im.size, bg_rgb)
    bg.paste(rgba_im, (0, 0), rgba_im)
    if scale > 1:
        bg = bg.resize((rgba_im.width * scale, rgba_im.height * scale), Image.Resampling.NEAREST)
    return bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--frames", type=int, default=16)
    ap.add_argument("--ms", type=int, default=48)
    ap.add_argument("--slow-ms", type=int, default=120)
    args = ap.parse_args()
    tag = args.tag
    n_frames = args.frames
    ms_1x = args.ms
    ms_slow = args.slow_ms

    all_frames = {}
    stats = {}

    for mode_name in ("run_es_armed", "run_es_unarmed"):
        for vname in ("right", "left"):
            key = f"{mode_name}_{vname}"
            col_dir = RENDER_ROOT / key / "color"
            pid_dir = RENDER_ROOT / key / "partid"
            frames, crowns, hcs, grips = [], [], [], []
            h_cache = None
            for f_i in range(1, n_frames + 1):
                im, h_cache, y_c, hc, gc = pixelize_4x_frame(
                    col_dir / f"f{f_i:02d}.png",
                    pid_dir / f"f{f_i:02d}.png",
                    vname=vname,
                    head_cache=h_cache,
                )
                frames.append(im)
                crowns.append(y_c)
                hcs.append(hc)
                grips.append(gc)
            all_frames[key] = frames
            stats[key] = (crowns, hcs, grips)

            # Save Godot-ready transparent RGBA N-frame sprite sheet (240*N x 240)
            sheet = Image.new("RGBA", (NATIVE * n_frames, NATIVE), (0, 0, 0, 0))
            for idx, fr in enumerate(frames):
                sheet.paste(fr, (idx * NATIVE, 0))
            out_sp = OUT_SPRITES / f"OL_43Head_{key}_240px.png"
            sheet.save(out_sp)
            print(f"SPRITE_ES_OK: {out_sp.name} ({n_frames}f) | head_y_crown={min(crowns)}..{max(crowns)} (bob={max(crowns)-min(crowns)}px)")

    # Save 2x crisp Nearest-Neighbor GIFs on bright #EAECEF backdrop (1x = 48ms/f = 20.8fps, slow = 120ms/f)
    for mode_name in ("run_es_armed", "run_es_unarmed"):
        frs = [composite_on_bg(f, STUDIO_BG, scale=2) for f in all_frames[f"{mode_name}_right"]]
        ground_row = 208 * 2
        for im in frs:
            d = ImageDraw.Draw(im)
            d.line([(16, ground_row), (im.width - 16, ground_row)], fill=(192, 198, 210), width=2)
        frs[0].save(ART / f"ol_43head_{mode_name}_right_1x_{tag}.gif", save_all=True, append_images=frs[1:], duration=ms_1x, loop=0)
        frs[0].save(ART / f"ol_43head_{mode_name}_right_slow_{tag}.gif", save_all=True, append_images=frs[1:], duration=ms_slow, loop=0)

    # Build bright #EAECEF QA sheet (4 cols x 5 rows for 16f: ALL 16 Armed frames + 4 Macro 4x Zooms!)
    n_armed_rows = (n_frames + 3) // 4
    W_QA = NATIVE * 4
    H_QA = 44 + NATIVE * (n_armed_rows + 1)
    qa = Image.new("RGB", (W_QA, H_QA), STUDIO_BG)
    qd = ImageDraw.Draw(qa)

    a_crowns, a_hcs, a_grips = stats["run_es_armed_right"]
    u_crowns, _, _ = stats["run_es_unarmed_right"]
    qd.text(
        (12, 12),
        f"OL 4.3-HEAD SIDE-PROFILE RUN ({tag.upper()} | {n_frames}f / {ms_1x}ms = {1000.0/ms_1x:.1f}fps | 240x240 Exact 1:1 Pitch) | "
        f"Head Bob: Armed={max(a_crowns)-min(a_crowns)}px, Unarmed={max(u_crowns)-min(u_crowns)}px",
        fill=(24, 26, 38),
    )

    BEATS_16 = [
        "f01 LAUNCH", "f02 TAKEOFF", "f03 FULL-SPLIT", "f04 DESCENT",
        "f05 CONTACT", "f06 ABSORB", "f07 DEEP COIL", "f08 DRIVE",
        "f09 LAUNCH(M)", "f10 TAKEOFF(M)", "f11 SPLIT(M)", "f12 DESCENT(M)",
        "f13 CONTACT(M)", "f14 ABSORB(M)", "f15 COIL(M)", "f16 DRIVE(M)",
    ]
    y_rail = min(a_crowns)

    # Rows 1..4: ALL 16 Armed frames
    for i, fr in enumerate(all_frames["run_es_armed_right"]):
        r, c = divmod(i, 4)
        ox, oy = c * NATIVE, 44 + r * NATIVE
        qa.paste(composite_on_bg(fr, STUDIO_BG, scale=1), (ox, oy))
        qd.line([(ox, oy + 208), (ox + NATIVE, oy + 208)], fill=(180, 186, 198), width=1)
        qd.line([(ox, oy + y_rail), (ox + NATIVE, oy + y_rail)], fill=(208, 198, 224), width=1)
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(198, 204, 216))
        lbl = BEATS_16[i] if i < len(BEATS_16) else f"f{i+1:02d}"
        qd.text((ox + 6, oy + 6), f"ARMED {lbl}", fill=(28, 30, 44))

    # Bottom Row: 4 Macro 4x Zoom Panels (each 240x240 from 60x60 native crop)
    macro_row_y = 44 + NATIVE * n_armed_rows
    def paste_macro(col_idx, fr_rgba, cx, cy, title):
        ox, oy = col_idx * NATIVE, macro_row_y
        x0 = max(0, min(NATIVE - 60, cx - 30))
        y0 = max(0, min(NATIVE - 60, cy - 30))
        crop = composite_on_bg(fr_rgba, STUDIO_BG, scale=1).crop((x0, y0, x0 + 60, y0 + 60))
        qa.paste(crop.resize((NATIVE, NATIVE), Image.Resampling.NEAREST), (ox, oy))
        qd.rectangle([ox, oy, ox + NATIVE - 1, oy + NATIVE - 1], outline=(156, 164, 178))
        qd.rectangle([ox + 2, oy + 2, ox + 230, oy + 20], fill=(246, 248, 250))
        qd.text((ox + 6, oy + 5), title, fill=(24, 26, 38))

    paste_macro(0, all_frames["run_es_armed_right"][0], a_hcs[0][0], a_hcs[0][1], "4x SHY HEAD (Armed f01)")
    paste_macro(1, all_frames["run_es_armed_right"][0], a_grips[0][0], a_grips[0][1], "4x GRIP & BLACK BAND")
    paste_macro(2, all_frames["run_es_armed_right"][2], 145, 175, "4x FULL-SPLIT (f03 Air)")
    paste_macro(3, all_frames["run_es_armed_right"][6], 145, 175, "4x DEEP COIL (f07 Low)")

    qa_out = ART / f"ol_43head_run_es_qa_{tag}.jpg"
    qa.save(qa_out, quality=90, subsampling=0)
    print(f"RUN_ES_QA_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
