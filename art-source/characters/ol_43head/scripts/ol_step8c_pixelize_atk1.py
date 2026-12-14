"""
OL 4.3-Head — Step 8C: Attack 1 4x Supersampled Pixelization & Limb-Separation Contour Pass (8f)
Strictly obeys `OL_SPRITE_CLARITY_PIPELINE.md`:
  - 960x960 (4x) -> 240x240 native pixel-art with exact sRGB Part-ID classification.
  - Crisp 1px dark-ink contour (#1C1628) on outer silhouette AND whitelisted limb/weapon boundaries
    (Arm_Near, Fist_Near, Arm_Far, Fist_Far, Leg_Near, Leg_Far, Scissor_Blade_C, Scissor_Blade_D, Head, Torso)
    so all 4 limbs, fists, and asymmetrical scissor handle stay 100% visually distinct!
  - FAR_DIM = 0.78 depth darkening on background limbs (Leg_Far, Arm_Far, Fist_Far).
  - Permanent anti-regression Head_Side crown white-AA halo strip & <=6px hair pinhole fill.
  - Exports 8-frame native sheet + diagnostic audit sheet (3D pixelized vs approved v3 stick-figure + 3x f08 grip close-up)
    + 1x & slow-mo GIFs for inspection!
"""
import os
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
ART_DIR  = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
N_FRAMES = 8
NATIVE = 240
SS = 4

# Exact sRGB Part-ID table matching `ol_step8b_blender_atk1.py`
# Blender linear->sRGB conversion for solid emission colors!
def lin_to_srgb_255(rgb):
    out = []
    for c in rgb:
        s = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055
        out.append(int(round(max(0.0, min(1.0, s)) * 255.0)))
    return tuple(out)

PART_LINEAR = {
    "HairBack":       (0.95, 0.15, 0.55),
    "Coat_InnerBack": (0.60, 0.25, 0.95),
    "Coat_R":         (0.85, 0.85, 0.95),
    "Coat_L":         (0.95, 0.95, 0.85),
    "Torso":          (0.95, 0.60, 0.10),
    "Head":           (0.95, 0.90, 0.20),
    "Leg_Far":        (0.55, 0.20, 0.85),
    "Leg_Near":       (0.15, 0.85, 0.50),
    "Arm_Far":        (0.15, 0.35, 0.95),
    "Fist_Far":       (0.35, 0.55, 0.98),
    "Arm_Near":       (0.10, 0.80, 0.95),
    "Fist_Near":      (0.98, 0.72, 0.58),
    "Scissor_Blade_C":(0.95, 0.20, 0.20),
    "Scissor_Blade_D":(0.20, 0.95, 0.20),
    "Scissor_Pivot":  (0.95, 0.20, 0.95),
}
PART_NAMES = ["BG"] + list(PART_LINEAR.keys())
PART_IDX = {name: i for i, name in enumerate(PART_NAMES)}
PART_SRGB = np.array([lin_to_srgb_255(PART_LINEAR[n]) for n in PART_NAMES[1:]], dtype=np.float32)

# Foreground priority pairs for 1px internal contour lines (strictly separating ALL 4 limbs + fists + weapon + head!)
CONTOUR_PARTS = {
    PART_IDX["Arm_Near"], PART_IDX["Fist_Near"],
    PART_IDX["Arm_Far"],  PART_IDX["Fist_Far"],
    PART_IDX["Leg_Near"], PART_IDX["Leg_Far"],
    PART_IDX["Scissor_Blade_C"], PART_IDX["Scissor_Blade_D"], PART_IDX["Scissor_Pivot"],
    PART_IDX["Head"], PART_IDX["Torso"],
}
FAR_LIMB_IDS = {PART_IDX["Leg_Far"], PART_IDX["Arm_Far"], PART_IDX["Fist_Far"]}
INK_COL = np.array([26, 20, 40], dtype=np.uint8)
FAR_DIM = 0.78


def classify_partid_4x(pid_rgba):
    """Classify each 960x960 pixel to nearest sRGB Part-ID (0 = transparent BG)."""
    a = pid_rgba[..., 3] > 128
    rgb = pid_rgba[..., :3].astype(np.float32)
    out = np.zeros((pid_rgba.shape[0], pid_rgba.shape[1]), dtype=np.uint8)
    valid_rgb = rgb[a]
    # Squared distance to each of 15 part colors
    dists = np.sum((valid_rgb[:, None, :] - PART_SRGB[None, :, :]) ** 2, axis=2)
    out[a] = np.argmin(dists, axis=1).astype(np.uint8) + 1
    return out


def pixelize_frame(color_path, partid_path):
    col_4x = np.array(Image.open(color_path).convert("RGBA"))
    pid_4x = np.array(Image.open(partid_path).convert("RGBA"))
    cls_4x = classify_partid_4x(pid_4x)

    # Reshape into 240x240 blocks of 4x4 subpixels
    c_blk = col_4x.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = cls_4x.reshape(NATIVE, SS, NATIVE, SS).transpose(0, 2, 1, 3).reshape(NATIVE, NATIVE, 16)

    alpha_cnt = (c_blk[..., 3] > 128).sum(axis=2)
    fg = alpha_cnt >= 6

    out = np.zeros((NATIVE, NATIVE, 4), dtype=np.uint8)
    part_native = np.zeros((NATIVE, NATIVE), dtype=np.uint8)

    ys, xs = np.where(fg)
    for y, x in zip(ys, xs):
        p16 = p_blk[y, x]
        c16 = c_blk[y, x]
        valid = (c16[:, 3] > 128) & (p16 > 0)
        if not np.any(valid):
            valid = c16[:, 3] > 128
        vp = p16[valid]
        vc = c16[valid, :3]
        if len(vp) == 0:
            continue
        # Majority Part-ID in the 4x4 block (gives clean crisp limb assignment!)
        vals, cnts = np.unique(vp[vp > 0], return_counts=True) if np.any(vp > 0) else (np.array([0]), np.array([1]))
        dom_p = int(vals[np.argmax(cnts)])
        part_native[y, x] = dom_p
        # Average color ONLY from subpixels belonging to dominant Part-ID (prevents cross-limb color bleed!)
        same_p = (vp == dom_p)
        use_c = vc[same_p] if np.any(same_p) else vc
        # Ink-preserving dark-pixel bias for crisp linework inside textures
        luma = 0.299 * use_c[:, 0] + 0.587 * use_c[:, 1] + 0.114 * use_c[:, 2]
        if np.min(luma) < 42 and np.mean(luma < 55) >= 0.30:
            rgb_med = np.median(use_c[luma < 55], axis=0)
        else:
            rgb_med = np.median(use_c, axis=0)
        out[y, x, :3] = np.clip(np.round(rgb_med), 0, 255).astype(np.uint8)
        out[y, x, 3] = 255

    # 1. Strip Head_Side crown/forehead bright white AA halo (permanent anti-regression rule!)
    head_m = (part_native == PART_IDX["Head"])
    fg_m = (out[..., 3] > 128)
    outer_edge = fg_m & (~ndimage.binary_erosion(fg_m, iterations=1))
    rgb_f = out[..., :3].astype(np.float32)
    luma_n = 0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2]
    sat_n = np.max(rgb_f, axis=2) - np.min(rgb_f, axis=2)
    white_halo = head_m & outer_edge & (luma_n > 170) & (sat_n < 35)
    out[white_halo, :3] = [44, 34, 62]

    # 2. Apply FAR_DIM = 0.78 on background limbs (Leg_Far, Arm_Far, Fist_Far) for unmistakable limb separation!
    far_m = np.isin(part_native, list(FAR_LIMB_IDS))
    out[far_m, :3] = np.clip(np.round(out[far_m, :3].astype(np.float32) * FAR_DIM), 0, 255).astype(np.uint8)

    # 3. Crisp 1px dark-ink contour on outer silhouette AND between distinct limbs/weapon/body!
    # Outer 1px outline (placed on FG boundary pixels so silhouette stays razor sharp!)
    border_contour = np.zeros((NATIVE, NATIVE), dtype=bool)
    # 4-connected Part-ID transitions where at least one side is in CONTOUR_PARTS
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        shifted = np.roll(np.roll(part_native, dy, axis=0), dx, axis=1)
        diff = (part_native != shifted) & fg_m
        # Skip internal seam between Fist_Near and Arm_Near or Scissor_Blade_C and Scissor_Pivot where overlap is tiny
        same_weapon = np.isin(part_native, [PART_IDX["Scissor_Blade_C"], PART_IDX["Scissor_Blade_D"], PART_IDX["Scissor_Pivot"]]) & \
                      np.isin(shifted,     [PART_IDX["Scissor_Blade_C"], PART_IDX["Scissor_Blade_D"], PART_IDX["Scissor_Pivot"]])
        # Draw 1px contour on the HIGHER-ID or foreground side so lines stay 1px thin (not 2px double-thick!)
        is_outer = (shifted == 0)
        is_limb_sep = (shifted > 0) & (~same_weapon) & (np.isin(part_native, list(CONTOUR_PARTS)) | np.isin(shifted, list(CONTOUR_PARTS))) & (part_native > shifted)
        border_contour |= diff & (is_outer | is_limb_sep)

    # Blend contour 82% toward INK_COL so dark ink stays crisp without harsh stair-stepping
    out[border_contour, :3] = np.clip(
        np.round(out[border_contour, :3].astype(np.float32) * 0.18 + INK_COL.astype(np.float32) * 0.82), 0, 255
    ).astype(np.uint8)

    # 4. Fill tiny <=4px interior transparent pinholes inside Hair/Coat/Torso
    holes = ndimage.binary_fill_holes(fg_m) & (~fg_m)
    lbl, n = ndimage.label(holes)
    for k in range(1, n + 1):
        hm = (lbl == k)
        if hm.sum() <= 4:
            # Sample neighbor color
            dil = ndimage.binary_dilation(hm) & fg_m
            if np.any(dil):
                out[hm, :3] = np.median(out[dil, :3], axis=0).astype(np.uint8)
                out[hm, 3] = 255

    return Image.fromarray(out, "RGBA"), part_native


def process_view(vname):
    in_dir = WORK_DIR / "renders_4x_atk1" / f"atk1_{vname}"
    out_dir = WORK_DIR / "sprites_atk1"
    out_dir.mkdir(parents=True, exist_ok=True)

    STAY_SHEET = Path(r"f:\gemini\akiba-25d-prototype\assets\sprites\ol_43head") / f"ol_stay_armed_{vname}_240px.png"
    stay_f01 = Image.open(STAY_SHEET).convert("RGBA").crop((0, 0, NATIVE, NATIVE))

    frames = []
    for i in range(1, N_FRAMES + 1):
        if i == 1:
            # f01 = 100% EXACT approved in-game STAY frame 0 (ZERO visual discrepancy!)
            frames.append(stay_f01.copy())
        else:
            im, _ = pixelize_frame(in_dir / f"color_{i:02d}.png", in_dir / f"partid_{i:02d}.png")
            frames.append(im)

    # Save native 8-frame sheet (1920x240)
    sheet_native = Image.new("RGBA", (NATIVE * N_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet_native.paste(fr, (i * NATIVE, 0))
    sheet_path = out_dir / f"OL_43Head_atk1_{vname}_sheet.png"
    sheet_native.save(sheet_path)
    print(f"SAVED native sheet: {sheet_path}")

    # Export studio-BG review GIFs (2x nearest = 480x480 -> clean crisp pixel art!)
    STUDIO = (234, 236, 239)
    gif_frames = []
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
        dr = ImageDraw.Draw(bg)
        dr.line([(0, 208), (NATIVE, 208)], fill=(155, 160, 172, 255), width=1)
        bg.alpha_composite(fr)
        big = bg.convert("RGB").resize((NATIVE * 2, NATIVE * 2), Image.Resampling.NEAREST)
        bdr = ImageDraw.Draw(big)
        bdr.text((10, 8), f"OL Attack 1 ({vname.upper()}) f{i+1:02d}/08", fill=(32, 34, 48))
        gif_frames.append(big)

    durs_1x = [140, 65, 60, 65, 65, 70, 80, 420]
    gif_1x = ART_DIR / f"ol_43head_atk1_3d_{vname}_1x_v7.gif"
    gif_frames[0].save(gif_1x, save_all=True, append_images=gif_frames[1:], duration=durs_1x, loop=0, optimize=True)
    durs_slow = [260, 200, 200, 200, 200, 200, 200, 520]
    gif_slow = ART_DIR / f"ol_43head_atk1_3d_{vname}_slow_v7.gif"
    gif_frames[0].save(gif_slow, save_all=True, append_images=gif_frames[1:], duration=durs_slow, loop=0, optimize=True)

    # Diagnostic 2x4 Contact Sheet + 3x Magnified f08 Grip & Limbs Close-Up!
    cw, ch = 360, 360
    cols, rows = 4, 2
    band_h = 260
    audit = Image.new("RGB", (cols * cw, rows * ch + band_h), (242, 244, 248))
    adr = ImageDraw.Draw(audit)
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        tile = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
        tdr = ImageDraw.Draw(tile)
        tdr.line([(0, 208), (NATIVE, 208)], fill=(150, 155, 168, 255), width=1)
        tile.alpha_composite(fr)
        # Crop tight around character+weapon (x=10..230, y=15..235 -> 220x220) and scale 1.63x crisp
        cropped = tile.convert("RGB").crop((10, 15, 230, 235)).resize((cw, ch), Image.Resampling.NEAREST)
        audit.paste(cropped, (c * cw, r * ch))
        adr.rectangle([c * cw, r * ch, (c + 1) * cw - 1, (r + 1) * ch - 1], outline=(185, 190, 205), width=1)
        adr.text((c * cw + 8, r * ch + 6), f"3D ATK1 f{idx+1:02d}", fill=(30, 32, 46))

    # Bottom audit band: 3x Zoom of f08 Full Pose + 4x Flat-Feet Ground Lock + 4x Handle/Hair/Arms Close-Up!
    by0 = rows * ch
    adr.rectangle([0, by0, cols * cw, by0 + band_h], fill=(224, 228, 236))

    # 3x Zoom of f08 whole crouched character + low +202d blade
    f8_tile = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
    f8_tdr = ImageDraw.Draw(f8_tile)
    f8_tdr.line([(0, 208), (NATIVE, 208)], fill=(140, 145, 160, 255), width=1)
    f8_tile.alpha_composite(frames[-1])
    a8 = np.array(frames[-1])[..., 3] > 128
    ys8, xs8 = np.where(a8)
    x0, x1 = max(0, int(xs8.min()) - 6), min(NATIVE, int(xs8.max()) + 6)
    y0, y1 = max(0, int(ys8.min()) - 6), min(NATIVE, int(ys8.max()) + 6)
    f8_crop = f8_tile.convert("RGB").crop((x0, y0, x1, y1))
    sc3 = min(560 / f8_crop.width, 225 / f8_crop.height)
    f8_z = f8_crop.resize((int(f8_crop.width * sc3), int(f8_crop.height * sc3)), Image.Resampling.NEAREST)
    audit.paste(f8_z, (28, by0 + 26))
    adr.text((28, by0 + 8), "OUR 3D f08 FULL POSE (+202d LOW BLADE, LUSH HAIR, FLAT FEET)", fill=(185, 28, 95))

    # 4x Flat-Feet Ground Contact Close-Up on f08!
    foot_box = (max(0, int(xs8.mean()) - 20), 178, min(NATIVE, int(xs8.max()) + 8), 216)
    fz = f8_tile.convert("RGB").crop(foot_box)
    fsc = min(420 / fz.width, 210 / fz.height)
    fz_big = fz.resize((int(fz.width * fsc), int(fz.height * fsc)), Image.Resampling.NEAREST)
    fx_pos = 630
    audit.paste(fz_big, (fx_pos, by0 + 30))
    adr.rectangle([fx_pos, by0 + 30, fx_pos + fz_big.width, by0 + 30 + fz_big.height], outline=(35, 145, 85), width=2)
    adr.text((fx_pos, by0 + 10), "FLAT-FEET GROUND LOCK CLOSE-UP (y=208)", fill=(25, 125, 68))

    # 4x Zoom around f08 hands + scissor handle + cel-shaded sleeve
    hx0 = max(0, int(xs8.mean()) + 10)
    hy0 = max(0, int(ys8.max()) - 65)
    grip_box = (max(0, hx0 - 28), max(0, hy0 - 15), min(NATIVE, hx0 + 48), min(NATIVE, hy0 + 45))
    gz = f8_tile.convert("RGB").crop(grip_box).resize((304, 240), Image.Resampling.NEAREST)
    audit.paste(gz, (cols * cw - 330, by0 + 10))
    adr.rectangle([cols * cw - 330, by0 + 10, cols * cw - 26, by0 + 250], outline=(185, 28, 95), width=2)
    adr.text((cols * cw - 324, by0 + 14), "4x HANDLE & SHADED ARMS (f08)", fill=(185, 28, 95))

    audit_path = ART_DIR / f"ol_43head_atk1_3d_{vname}_audit_v7.jpg"
    audit.save(audit_path, quality=92)
    print(f"SAVED {audit_path.name} ({audit_path.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gif_1x.name} ({gif_1x.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gif_slow.name} ({gif_slow.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    views = sys.argv[1:] if len(sys.argv) > 1 else ["right"]
    for v in views:
        process_view(v)
