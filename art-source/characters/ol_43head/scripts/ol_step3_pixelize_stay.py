"""
OL 4.3-Head Mode B — Step 3 (4x -> 1x Ink-Preserving Pixelization + GIF & QA Sheet):
1. Converts 640x640 (4x supersampled) Color + Part-ID renders into razor-sharp 160x160 native
   pixel sprites (where OL = exact 104px tall, S1 Giant Scissors = exact 99px long!).
2. Uses ink-preserving 4x4 -> 1x1 block downsampling + 1px dark exterior outline + selective
   interior Part-ID contours (excluding Head <-> HairBack crown seam!).
3. Outputs:
   - Godot-ready 12-frame transparent RGBA sprite sheets (1920x160)
   - Crisp 3x Nearest-Neighbor Animated GIFs (Armed STAY Right + Unarmed STAY Right)
   - Comprehensive QA & Banana-vs-3D2D Comparison Sheet (ol_43head_stay_qa_v1.jpg)
"""
import os
import json
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
RENDER_ROOT = WORK_DIR / "renders_4x"
OUT_SPRITES = WORK_DIR / "sprites_160px"
OUT_DESK = Path(r"E:\codex\prompt-desk\output")
OUT_SPRITES.mkdir(parents=True, exist_ok=True)

NATIVE = 160
SS = 4
OUTLINE_COL = np.array([24, 21, 34, 255], dtype=np.uint8)
SEAM_COL    = np.array([34, 30, 48, 255], dtype=np.uint8)

# Convert Blender linear emission Part-ID colors cleanly to exact sRGB [0..255] so classification is 100.0% exact!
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
PID_MAT = np.stack([lin_to_srgb_255(PID_LIN_TABLE[k]) for k in PID_NAMES], axis=0)  # (14, 3) exact sRGB!

# Pairs that get clean subtle 1px interior contour separation (Head <-> HairBack STRICTLY EXCLUDED!)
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
    frozenset(("Leg_Near", "Torso")),
    frozenset(("Leg_Far", "Torso")),
}
PAIR_IDX_SET = {
    frozenset((PID_NAMES.index(a), PID_NAMES.index(b)))
    for (a, b) in [tuple(p) for p in CONTOUR_PAIRS]
}


# Extract the EXACT ORIGINAL Banana A-Version Head face at its native 8.0px pixel grid (128x128 -> 116px char height!)
# ZERO hand-redrawn eyes or lips — 100% original Banana face with gentle crispness boost on original lashes & white teeth!
def build_original_face_stamps():
    raw = Image.open(ART / "ol_stay_A_43head.jpg").convert("RGB")
    # Sample exact center of each 8x8 logical pixel cell (offset +4 -> 128x128 crisp native grid!)
    r_arr = np.array(raw)
    nat_left = r_arr[4::8, 4::8, :].copy()   # 128x128 exact native Banana A-version pixels (facing slightly left)
    nat_right = np.fliplr(nat_left).copy()   # 128x128 exact native mirrored right-facing

    def extract_face_patch(nat_rgb):
        # Locate exact face skin + eyes + mouth inside head region (y=12..45, x=40..88 on 128x128 grid)
        # Find warm face skin pixels (R>180, G>135, R-B>=15) inside head band y=18..42
        sub = nat_rgb[18:42, 42:86]
        is_skin = (sub[:, :, 0] > 180) & (sub[:, :, 1] > 135) & ((sub[:, :, 0].astype(int) - sub[:, :, 2].astype(int)) >= 14)
        ys_s, xs_s = np.where(is_skin)
        fy0, fy1 = 18 + int(ys_s.min()) - 2, 18 + int(ys_s.max()) + 1
        fx0, fx1 = 42 + int(xs_s.min()) - 1, 42 + int(xs_s.max()) + 2
        patch = nat_rgb[fy0:fy1, fx0:fx1].copy().astype(np.float32)

        # Gentle clarity boost STRICTLY on ORIGINAL pixels (ZERO shape change!):
        # 1) Deepen original dark eyelashes/brows slightly so eyes pop clearly
        luma = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]
        is_dark_ink = luma < 78
        patch[is_dark_ink] *= 0.72
        # 2) Boost original vivid purple iris saturation slightly
        is_purp = (patch[:, :, 2] - patch[:, :, 1] > 28) & (patch[:, :, 0] > 85) & (luma >= 65) & (luma < 210)
        if np.any(is_purp):
            p_px = patch[is_purp]
            p_px[:, 0] = np.clip(p_px[:, 0] * 1.06, 0, 255)
            p_px[:, 1] = np.clip(p_px[:, 1] * 0.80, 0, 255)
            p_px[:, 2] = np.clip(p_px[:, 2] * 1.15, 0, 255)
            patch[is_purp] = p_px
        # 3) Make original white eye catchlights & original white clenched-teeth smile crisp pure white!
        is_bright_white = (patch[:, :, 0] > 235) & (patch[:, :, 1] > 224) & (patch[:, :, 2] > 218)
        patch[is_bright_white] = [255, 253, 255]
        # 4) Gently sharpen original warm mouth-corner pixels (in lower 4 rows of face patch) so mouth reads cleanly!
        ph, pw, _ = patch.shape
        low = patch[max(0, ph - 5):ph - 1, :]
        is_mouth_line = (low[:, :, 0] > 165) & (low[:, :, 0] < 238) & (low[:, :, 1] < 168) & ((low[:, :, 0] - low[:, :, 1]) > 42)
        if np.any(is_mouth_line):
            low[is_mouth_line, 0] *= 0.88
            low[is_mouth_line, 1] *= 0.78
            low[is_mouth_line, 2] *= 0.78
            patch[max(0, ph - 5):ph - 1, :] = low

        # Mask ONLY inner face pixels (skin + eyes + mouth + lashes between hair sidelocks)
        # Keep patch mask strictly inside the bounding face skin silhouette (binary_fill_holes on skin+eyes+mouth)
        p_u8 = np.clip(patch, 0, 255).astype(np.uint8)
        is_face_core = (
            ((p_u8[:, :, 0] > 175) & (p_u8[:, :, 1] > 125)) |  # skin / blush / white teeth / catchlight
            ((p_u8[:, :, 2].astype(int) - p_u8[:, :, 1].astype(int) > 25) & (p_u8[:, :, 0] > 75))  # purple iris
        )
        # Dilate 1px vertically upward to include exact original 1px dark upper eyelashes above eyes!
        face_mask = ndimage.binary_fill_holes(is_face_core)
        up_shift = np.zeros_like(face_mask)
        up_shift[:-1, :] = face_mask[1:, :]
        face_mask |= (up_shift & (luma < 85))
        return p_u8, face_mask, fy1 - 1  # bottom chin row index inside 128x128

    return {
        "right": extract_face_patch(nat_right),
        "left":  extract_face_patch(nat_left),
    }

ORIG_FACE_STAMPS = build_original_face_stamps()


def lock_crisp_ol_face(out, pid_idx, vname, locked_anchor=None):
    """
    Stamps the 100% ORIGINAL Banana A-Version face welded rigidly to the TOP OF HEAD CROWN (y_top)!
    Because Head is a single rigid piece, locking (x_ctr, dy_from_crown) on Frame 1 guarantees:
    - 0.0 px horizontal twitch
    - 0.0 px vertical drift relative to her hair bangs (face NEVER slides inside her head!)
    """
    head_id = PID_NAMES.index("Head")
    h_mask = (pid_idx == head_id)
    hl, hn = ndimage.label(h_mask)
    if hn == 0:
        return locked_anchor
    if hn > 1:
        hsz = ndimage.sum(h_mask, hl, range(1, hn + 1))
        h_mask = (hl == (int(np.argmax(hsz)) + 1))
    ys_h, xs_h = np.where(h_mask)
    if len(ys_h) < 30:
        return locked_anchor

    patch_rgb, patch_mask, _ = ORIG_FACE_STAMPS[vname]
    ph, pw, _ = patch_rgb.shape

    # Top of hair crown (completely unoccluded by neck/choker/torso -> pure 1:1 head breathing motion!)
    y_crown = int(ys_h.min())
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
            x_ctr = int(round(0.5 * (int(xs_h.min()) + int(xs_h.max()))))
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
    return locked_anchor


def pixelize_4x_frame(col_path, pid_path, vname="right", locked_anchor=None):
    col = np.array(Image.open(col_path).convert("RGBA"))  # 640x640x4
    pid = np.array(Image.open(pid_path).convert("RGBA"))  # 640x640x4

    # Reshape into 160x160 blocks of 4x4 pixels
    c_blk = col.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = pid.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)

    # Coverage mask: opaque if >= 6 of 16 subpixels have alpha > 128
    sub_op = c_blk[:, :, :, 3] > 128
    cov = np.sum(sub_op, axis=2)
    fg = cov >= 6

    # Classify dominant Part-ID per native pixel (nearest PID color among opaque subpixels)
    p_rgb_mean = np.zeros((NATIVE, NATIVE, 3), dtype=np.float32)
    # Use center subpixel (index 5 = row 1, col 1) if opaque, else mean of opaque subpixels
    for r_i in range(NATIVE):
        for c_i in range(NATIVE):
            if not fg[r_i, c_i]:
                continue
            op_mask = sub_op[r_i, c_i]
            p_rgb_mean[r_i, c_i] = np.median(p_blk[r_i, c_i, op_mask, :3], axis=0)

    # Vectorized nearest Part-ID classification
    dists = np.sum((p_rgb_mean[:, :, None, :] - PID_MAT[None, None, :, :]) ** 2, axis=3)
    pid_idx = np.argmin(dists, axis=2)
    pid_idx[~fg] = -1

    # Ink-preserving 4x4 -> 1x1 color selection:
    # For each opaque 4x4 block:
    # - Inside Head: preserve sharp dark eye/mouth ink & bright eye white catchlights!
    # - Everywhere else: if >= 4 subpixels are dark ink (luma < 62), preserve the dark ink; else take crisp median of opaque subpixels!
    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    head_id = PID_NAMES.index("Head")

    for r_i in range(NATIVE):
        for c_i in range(NATIVE):
            if not fg[r_i, c_i]:
                continue
            op_rgb = c_blk[r_i, c_i, sub_op[r_i, c_i], :3].astype(np.float32)
            luma = 0.299 * op_rgb[:, 0] + 0.587 * op_rgb[:, 1] + 0.114 * op_rgb[:, 2]
            if pid_idx[r_i, c_i] == head_id:
                # Head: center-weighted / sharp feature lock (preserves purple irises, white sparkle, smile!)
                dark_n = np.sum(luma < 58)
                bright_n = np.sum(luma > 235)
                if dark_n >= 5:
                    rgb = np.median(op_rgb[luma < 58], axis=0)
                elif bright_n >= 4:
                    rgb = np.median(op_rgb[luma > 235], axis=0)
                else:
                    # Pick the subpixel closest to the block's median (avoids muddy color averaging!)
                    med = np.median(op_rgb, axis=0)
                    best = np.argmin(np.sum((op_rgb - med) ** 2, axis=1))
                    rgb = op_rgb[best]
            else:
                # Body & Scissors: preserve thin crisp lines (violet blade fuller, black arm bands, skirt lacing!)
                dark_n = np.sum(luma < 55)
                # Detect vivid violet-purple fuller line on scissors (B > G + 25 & R > G + 10)
                is_vio = (op_rgb[:, 2] - op_rgb[:, 1] > 28) & (op_rgb[:, 0] - op_rgb[:, 1] > 12)
                if pid_idx[r_i, c_i] in (PID_NAMES.index("Scissor_Blade_C"), PID_NAMES.index("Scissor_Blade_D")) and np.sum(is_vio) >= 3:
                    rgb = np.median(op_rgb[is_vio], axis=0)
                elif dark_n >= 5:
                    rgb = np.median(op_rgb[luma < 55], axis=0)
                else:
                    med = np.median(op_rgb, axis=0)
                    best = np.argmin(np.sum((op_rgb - med) ** 2, axis=1))
                    rgb = op_rgb[best]
            out[r_i, c_i, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
            out[r_i, c_i, 3] = 255

    # Selective 1px interior part-contour separation (subtle darkened seam where weapon/arms overlap body!)
    seam_mask = np.zeros((NATIVE, NATIVE), dtype=bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = pid_idx[:NATIVE-dy, :NATIVE-dx]
        b = pid_idx[dy:, dx:]
        diff = (a >= 0) & (b >= 0) & (a != b)
        ys_d, xs_d = np.where(diff)
        for y0, x0 in zip(ys_d, xs_d):
            if frozenset((int(a[y0, x0]), int(b[y0, x0]))) in PAIR_IDX_SET:
                # Draw subtle 1px contour on the background/deeper pixel or darker edge
                seam_mask[y0, x0] = True
    # Lock crisp 1px dark contour on interior part boundaries (prevents thigh/leg outer line flickering during breathing!)
    if seam_mask.any():
        cur_rgb = out[seam_mask, :3].astype(np.float32)
        out[seam_mask, :3] = np.clip(cur_rgb * 0.18 + OUTLINE_COL[:3] * 0.82, 0, 255).astype(np.uint8)

    # Crisp 1px exterior dark charcoal-indigo outline (4-connected)
    dil = ndimage.binary_dilation(fg, structure=np.array([[0,1,0],[1,1,1],[0,1,0]], dtype=bool))
    ext_outline = dil & (~fg)
    out[ext_outline] = OUTLINE_COL

    # Dynamically weld original Banana face rigidly to Head crown (0.0px drift vs bangs & 0.0px horizontal twitch!)
    locked_anchor = lock_crisp_ol_face(out, pid_idx, vname, locked_anchor=locked_anchor)

    return Image.fromarray(out, mode="RGBA"), locked_anchor


def build_sequence(mode_name, vname):
    c_dir = RENDER_ROOT / f"{mode_name}_{vname}" / "color"
    p_dir = RENDER_ROOT / f"{mode_name}_{vname}" / "partid"
    frames = []
    locked_anchor = None
    for f_i in range(1, 13):
        fr, locked_anchor = pixelize_4x_frame(c_dir / f"f{f_i:02d}.png", p_dir / f"f{f_i:02d}.png", vname=vname, locked_anchor=locked_anchor)
        frames.append(fr)

    # Save 12-frame transparent horizontal sprite sheet (1920x160)
    sheet = Image.new("RGBA", (NATIVE * 12, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * NATIVE, 0))
    sh_name = f"OL_43Head_{mode_name}_{vname}_160px.png"
    sheet.save(OUT_SPRITES / sh_name)
    sheet.save(OUT_DESK / sh_name)
    return frames, sheet


PREVIEW_BG = (234, 236, 240)  # Clean bright neutral studio backdrop (dark hair/stockings & white coat both pop!)


def save_preview_gif(frames, out_path, scale=3, duration_ms=95):
    gif_frames = []
    for fr in frames:
        bg = Image.new("RGBA", (NATIVE, NATIVE), (*PREVIEW_BG, 255))
        bg.alpha_composite(fr)
        big = bg.convert("RGB").resize((NATIVE * scale, NATIVE * scale), Image.Resampling.NEAREST)
        gif_frames.append(big)
    gif_frames[0].save(
        out_path, save_all=True, append_images=gif_frames[1:],
        duration=duration_ms, loop=0, optimize=False
    )


def main():
    seqs = {}
    for mode in ("stay_unarmed", "stay_armed"):
        for vname in ("right", "left"):
            frames, sheet = build_sequence(mode, vname)
            seqs[(mode, vname)] = frames
            print(f"PIXELIZED_OK {mode}_{vname} (12f x 160x160)")

    # Save crisp 3x animated GIFs in Artifact Dir (pure ASCII!) & Output Dir
    for mode, fname in [
        ("stay_armed",   "ol_43head_stay_armed_right_v14_3x.gif"),
        ("stay_unarmed", "ol_43head_stay_unarmed_right_v14_3x.gif"),
    ]:
        save_preview_gif(seqs[(mode, "right")], ART / fname, scale=3, duration_ms=95)
        save_preview_gif(seqs[(mode, "right")], OUT_DESK / fname, scale=3, duration_ms=95)

    try:
        font_h = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 20)
        font_s = ImageFont.truetype(r"C:\Windows\Fonts\msjh.ttc", 15)
    except Exception:
        font_h = font_s = ImageFont.load_default()

    # Extract Banana A-version on matching bright light studio background for 100% fair comparison!
    master_raw = np.array(Image.open(WORK_DIR / "master_right_840.png").convert("RGB"))
    m_bg = np.median(master_raw[0:10, 0:10].reshape(-1, 3), axis=0)
    m_fg = np.max(np.abs(master_raw.astype(float) - m_bg), axis=2) > 12
    # Fill interior dark belt/eyes holes cleanly using flood-fill from borders
    from collections import deque
    m_bg_cand = ~m_fg
    vis_m = np.zeros(m_fg.shape, dtype=bool)
    qm = deque()
    for x in range(840):
        if m_bg_cand[0, x]: vis_m[0, x] = True; qm.append((0, x))
        if m_bg_cand[839, x]: vis_m[839, x] = True; qm.append((839, x))
    for y in range(840):
        if m_bg_cand[y, 0]: vis_m[y, 0] = True; qm.append((y, 0))
        if m_bg_cand[y, 839]: vis_m[y, 839] = True; qm.append((y, 839))
    while qm:
        cy, cx = qm.popleft()
        for ny, nx in ((cy-1, cx), (cy+1, cx), (cy, cx-1), (cy, cx+1)):
            if 0 <= ny < 840 and 0 <= nx < 840 and not vis_m[ny, nx] and m_bg_cand[ny, nx]:
                vis_m[ny, nx] = True
                qm.append((ny, nx))
    master_light = master_raw.copy()
    master_light[vis_m] = PREVIEW_BG
    master_a = Image.fromarray(master_light, mode="RGB")

    def render_on_bg(fr_rgba, size=320):
        bg = Image.new("RGBA", (NATIVE, NATIVE), (*PREVIEW_BG, 255))
        bg.alpha_composite(fr_rgba)
        return bg.convert("RGB").resize((size, size), Image.Resampling.NEAREST)

    W_T, H_T = 320, 320
    HDR, GAP = 40, 14
    CW = W_T * 4 + GAP * 5
    CH = GAP + HDR + H_T + GAP + HDR + 210 + GAP
    qa = Image.new("RGB", (CW, CH), (212, 216, 224))
    qd = ImageDraw.Draw(qa)

    ma_s = master_a.resize((int(round(840 * (116.0 / 732.0))), int(round(840 * (116.0 / 732.0)))), Image.Resampling.NEAREST)
    ma_160 = Image.new("RGB", (160, 160), PREVIEW_BG)
    ma_160.paste(ma_s, ((160 - ma_s.width) // 2, 148 - int(round(810 * (116.0 / 732.0)))))
    ma_320 = ma_160.resize((320, 320), Image.Resampling.NEAREST)

    armed_r_320 = render_on_bg(seqs[("stay_armed", "right")][0], 320)
    # Add BOTH 5x Macro Grip Inset (top-left) AND 5x Macro Face Inset (top-right) on Panel 3!
    bg_a0 = Image.new("RGBA", (NATIVE, NATIVE), (*PREVIEW_BG, 255))
    bg_a0.alpha_composite(seqs[("stay_armed", "right")][0])
    grip_crop = bg_a0.convert("RGB").crop((22, 66, 62, 106)).resize((104, 104), Image.Resampling.NEAREST)
    face_crop = bg_a0.convert("RGB").crop((66, 36, 94, 64)).resize((104, 104), Image.Resampling.NEAREST)
    ad = ImageDraw.Draw(armed_r_320)
    ad.rectangle([6, 6, 114, 114], fill=PREVIEW_BG, outline=(90, 65, 165), width=2)
    armed_r_320.paste(grip_crop, (8, 8))
    ad.rectangle([320 - 114, 6, 320 - 6, 114], fill=PREVIEW_BG, outline=(185, 65, 130), width=2)
    armed_r_320.paste(face_crop, (320 - 112, 8))

    top_items = [
        ("Banana A 版原生 (116px)", ma_320, (54, 42, 74)),
        ("3D→2D 無武 STAY (f01)", render_on_bg(seqs[("stay_unarmed", "right")][0], 320), (38, 56, 80)),
        ("3D→2D 持 S1 巨剪（原臉鎖定特寫）", armed_r_320, (50, 40, 84)),
        ("3D→2D 持 S1 巨剪 STAY 左向", render_on_bg(seqs[("stay_armed", "left")][0], 320), (50, 40, 84)),
    ]
    for i, (lbl, im_t, hcol) in enumerate(top_items):
        x0 = GAP + i * (W_T + GAP)
        qd.rectangle([x0, GAP, x0 + W_T, GAP + HDR], fill=hcol)
        qd.text((x0 + 10, GAP + 8), lbl, fill=(248, 246, 255), font=font_h)
        qa.paste(im_t, (x0, GAP + HDR))

    # Bottom row: 6 evenly spaced keyframes of Armed STAY Right (f01, f03, f05, f07, f09, f11) + 1x true scale!
    y1 = GAP + HDR + H_T + GAP
    qd.rectangle([GAP, y1, CW - GAP, y1 + HDR], fill=(42, 46, 62))
    qd.text((GAP + 12, y1 + 8), "持 S1 巨剪 STAY（12 幀無縫循環 — 抽檢奇數幀 f01~f11 ＋ 右側 1× 實機大小）", fill=(248, 246, 255), font=font_h)
    bot = Image.new("RGB", (CW - GAP * 2, 210), PREVIEW_BG)
    bd = ImageDraw.Draw(bot)
    bd.line([(0, 178), (bot.width, 178)], fill=(182, 186, 198), width=2)
    for k, fi in enumerate([0, 2, 4, 6, 8, 10]):
        tile = render_on_bg(seqs[("stay_armed", "right")][fi], 160)
        bx = 16 + k * 172
        bot.paste(tile, (bx, 18))
        bd.text((bx + 62, 184), f"f{fi+1:02d}", fill=(42, 46, 60), font=font_s)
    bx1 = 16 + 6 * 172 + 24
    bd.line([(bx1 - 16, 12), (bx1 - 16, 198)], fill=(175, 180, 194), width=2)
    bot.paste(render_on_bg(seqs[("stay_armed", "right")][0], 160), (bx1, 18))
    bd.text((bx1 + 36, 184), "1× 實機大小", fill=(42, 46, 60), font=font_s)

    qa.paste(bot, (GAP, y1 + HDR))

    qa_jpg = ART / "ol_43head_stay_qa_v14.jpg"
    qa.save(qa_jpg, quality=94, subsampling=0)
    qa.save(OUT_DESK / "OL_43Head_STAY_QA_v14.png")
    print("STEP3_QA_OK ->", qa_jpg, qa_jpg.stat().st_size)


if __name__ == "__main__":
    main()
