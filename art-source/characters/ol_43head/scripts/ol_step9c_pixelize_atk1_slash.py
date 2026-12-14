"""
OL 4.3-Head — Step 9C (v1): Attack 1 3-Beat Slash Combo 4x Pixelizer & Full Continuous 19f Preview Builder
Pixelizes all 12 slash frames (`960x960` -> `240x240`) with crisp 1px limb contours + `FAR_DIM=0.78`
and builds:
  - Native 12-frame Slash sheet (`OL_43Head_atk1_slash_{right,left}_sheet.png`)
  - Continuous 19-frame FULL Attack 1 Combo GIF (`Windup v7 f01..f08` + `Slash f02..f12`:
    STAY -> Crouch Windup -> Rising Uppercut -> Ground Cleave -> Low Forward Thrust!)
  - 12-frame Audit Contact Sheet + Reference 3-Panel 1:1 Comparison (`_audit_v1.jpg`)
"""
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
ART_DIR  = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
REF_IMG  = ART_DIR / ".user_uploaded" / "media_1797266934291_0510991c.png"
N_FRAMES = 12
NATIVE   = 240
SS       = 4


def lin_to_srgb_255(rgb):
    out = []
    for c in rgb:
        s = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055
        out.append(int(round(max(0.0, min(1.0, s)) * 255.0)))
    return tuple(out)


PART_LINEAR = {
    "HairBack":       (0.95, 0.15, 0.55),
    "Coat_InnerBack": (0.60, 0.25, 0.95),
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
PART_IDX   = {name: i for i, name in enumerate(PART_NAMES)}
PART_SRGB  = np.array([lin_to_srgb_255(PART_LINEAR[n]) for n in PART_NAMES[1:]], dtype=np.float32)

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
    a = pid_rgba[..., 3] > 128
    rgb = pid_rgba[..., :3].astype(np.float32)
    out = np.zeros((pid_rgba.shape[0], pid_rgba.shape[1]), dtype=np.uint8)
    valid_rgb = rgb[a]
    dists = np.sum((valid_rgb[:, None, :] - PART_SRGB[None, :, :]) ** 2, axis=2)
    out[a] = np.argmin(dists, axis=1).astype(np.uint8) + 1
    return out


def pixelize_frame(color_path, partid_path):
    col_4x = np.array(Image.open(color_path).convert("RGBA"))
    pid_4x = np.array(Image.open(partid_path).convert("RGBA"))
    cls_4x = classify_partid_4x(pid_4x)

    c_blk = col_4x.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    p_blk = cls_4x.reshape(NATIVE, SS, NATIVE, SS).transpose(0, 2, 1, 3).reshape(NATIVE, NATIVE, 16)
    fg = (c_blk[..., 3] > 128).sum(axis=2) >= 6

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
        vals, cnts = np.unique(vp[vp > 0], return_counts=True) if np.any(vp > 0) else (np.array([0]), np.array([1]))
        dom_p = int(vals[np.argmax(cnts)])
        part_native[y, x] = dom_p
        same_p = (vp == dom_p)
        use_c = vc[same_p] if np.any(same_p) else vc
        luma = 0.299 * use_c[:, 0] + 0.587 * use_c[:, 1] + 0.114 * use_c[:, 2]
        if np.min(luma) < 42 and np.mean(luma < 55) >= 0.30:
            rgb_med = np.median(use_c[luma < 55], axis=0)
        else:
            rgb_med = np.median(use_c, axis=0)
        out[y, x, :3] = np.clip(np.round(rgb_med), 0, 255).astype(np.uint8)
        out[y, x, 3] = 255

    # Strip Head_Side crown/forehead white AA halo
    head_m = (part_native == PART_IDX["Head"])
    fg_m = (out[..., 3] > 128)
    outer_edge = fg_m & (~ndimage.binary_erosion(fg_m, iterations=1))
    rgb_f = out[..., :3].astype(np.float32)
    luma_n = 0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2]
    sat_n = np.max(rgb_f, axis=2) - np.min(rgb_f, axis=2)
    out[head_m & outer_edge & (luma_n > 170) & (sat_n < 35), :3] = [44, 34, 62]

    # FAR_DIM on background limbs
    far_m = np.isin(part_native, list(FAR_LIMB_IDS))
    out[far_m, :3] = np.clip(np.round(out[far_m, :3].astype(np.float32) * FAR_DIM), 0, 255).astype(np.uint8)

    # Crisp 1px dark contour on outer silhouette + limb/weapon separation
    border_contour = np.zeros((NATIVE, NATIVE), dtype=bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        shifted = np.roll(np.roll(part_native, dy, axis=0), dx, axis=1)
        diff = (part_native != shifted) & fg_m
        same_weapon = np.isin(part_native, [PART_IDX["Scissor_Blade_C"], PART_IDX["Scissor_Blade_D"], PART_IDX["Scissor_Pivot"]]) & \
                      np.isin(shifted,     [PART_IDX["Scissor_Blade_C"], PART_IDX["Scissor_Blade_D"], PART_IDX["Scissor_Pivot"]])
        is_outer = (shifted == 0)
        is_limb_sep = (shifted > 0) & (~same_weapon) & (np.isin(part_native, list(CONTOUR_PARTS)) | np.isin(shifted, list(CONTOUR_PARTS))) & (part_native > shifted)
        border_contour |= diff & (is_outer | is_limb_sep)

    out[border_contour, :3] = np.clip(
        np.round(out[border_contour, :3].astype(np.float32) * 0.18 + INK_COL.astype(np.float32) * 0.82), 0, 255
    ).astype(np.uint8)

    # Fill <=4px pinholes
    holes = ndimage.binary_fill_holes(fg_m) & (~fg_m)
    lbl, n = ndimage.label(holes)
    for k in range(1, n + 1):
        hm = (lbl == k)
        if hm.sum() <= 4:
            dil = ndimage.binary_dilation(hm) & fg_m
            if np.any(dil):
                out[hm, :3] = np.median(out[dil, :3], axis=0).astype(np.uint8)
                out[hm, 3] = 255

    return Image.fromarray(out, "RGBA")


def draw_sleek_crescent_slash(img_rgba, vname, cx, cy, r_out, max_thick, a_start_deg, a_end_deg):
    """
    Draw a sleek, razor-sharp anime pixel-art crescent slash (sharp needle point at BOTH tail & tip,
    curving cleanly along the outer blade-tip arc — ZERO triangular flag shape, ZERO body obstruction!).
    """
    import math
    overlay = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)
    flip = (vname == "left")
    sign = -1.0 if flip else 1.0
    cx_p = (img_rgba.width - cx) if flip else cx

    def sleek_crescent(r_outer, thick_peak, a0, a1, steps=32, skew=0.68):
        """Needle-sharp at t=0 AND t=1; peak thickness near t=skew (leading third of the arc!)."""
        outer_pts, inner_pts = [], []
        for k in range(steps + 1):
            t = k / float(steps)
            ang = math.radians(a0 + (a1 - a0) * t)
            # Smooth asymmetric bell: 0 at both ends, peak near leading edge (skew ~0.68)!
            if t < skew:
                w = math.sin(0.5 * math.pi * (t / skew)) ** 1.35
            else:
                w = math.sin(0.5 * math.pi * ((1.0 - t) / (1.0 - skew))) ** 0.75
            th = thick_peak * w
            ox = cx_p + sign * r_outer * math.cos(ang)
            oy = cy - r_outer * math.sin(ang)
            ix = cx_p + sign * (r_outer - th) * math.cos(ang)
            iy = cy - (r_outer - th) * math.sin(ang)
            outer_pts.append((ox, oy))
            inner_pts.append((ix, iy))
        return outer_pts + list(reversed(inner_pts))

    # 1) Soft outer violet energy aura (sleek, translucent)
    dr.polygon(sleek_crescent(r_out + 2, max_thick * 1.15, a_start_deg, a_end_deg), fill=(115, 48, 215, 115))
    # 2) Crisp vibrant violet-lavender main crescent
    dr.polygon(sleek_crescent(r_out, max_thick * 0.78, a_start_deg + (a_end_deg - a_start_deg) * 0.06, a_end_deg),
               fill=(172, 108, 255, 195))
    # 3) Razor-thin pure-white hot blade-tip flash along outer rim (2-4 px thick!)
    dr.polygon(sleek_crescent(r_out, max(2.5, max_thick * 0.28), a_start_deg + (a_end_deg - a_start_deg) * 0.22, a_end_deg),
               fill=(250, 248, 255, 245))
    # 4) 2 thin inner trailing speed-lines following the arc for crisp anime motion velocity!
    for r_off, a_frac0, a_frac1, alpha in ((max_thick * 0.95, 0.12, 0.72, 155), (max_thick * 1.35, 0.24, 0.64, 110)):
        pts = []
        for k in range(16):
            u = a_frac0 + (a_frac1 - a_frac0) * (k / 15.0)
            ang = math.radians(a_start_deg + (a_end_deg - a_start_deg) * u)
            pts.append((cx_p + sign * (r_out - r_off) * math.cos(ang), cy - (r_out - r_off) * math.sin(ang)))
        dr.line(pts, fill=(220, 185, 255, alpha), width=1)

    return Image.alpha_composite(img_rgba, overlay)


def process_view(vname):
    in_dir = WORK_DIR / "renders_4x_atk1_slash" / f"slash_{vname}"
    out_dir = WORK_DIR / "sprites_atk1"
    out_dir.mkdir(parents=True, exist_ok=True)

    frames_clean = [pixelize_frame(in_dir / f"color_{i:02d}.png", in_dir / f"partid_{i:02d}.png")
                    for i in range(1, N_FRAMES + 1)]

    # Save clean native 12-frame Slash sheet (no VFX baked, for engine flexibility)
    sheet_native = Image.new("RGBA", (NATIVE * N_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames_clean):
        sheet_native.paste(fr, (i * NATIVE, 0))
    sheet_path = out_dir / f"OL_43Head_atk1_slash_{vname}_sheet.png"
    sheet_native.save(sheet_path)
    print(f"SAVED native slash sheet: {sheet_path}")

    # Apply sleek razor-sharp anime crescent slashes (needle-sharp at both ends, ZERO flag shape!)
    frames = [fr.copy() for fr in frames_clean]
    # 1) Rising Uppercut Slash (f03: low-to-high crescent rip; f04: high +72d follow-through flash)
    frames[2] = draw_sleek_crescent_slash(frames[2], vname, cx=132, cy=146, r_out=84, max_thick=14, a_start_deg=-42, a_end_deg=+32)
    frames[3] = draw_sleek_crescent_slash(frames[3], vname, cx=128, cy=118, r_out=86, max_thick=12, a_start_deg=+10, a_end_deg=+78)
    # 2) Giant Fan-Shaped Downward Cleave (f06: sweeping from +106d -> +42d; f07: full +98d -> -2d cleave arc!)
    frames[5] = draw_sleek_crescent_slash(frames[5], vname, cx=132, cy=150, r_out=92, max_thick=16, a_start_deg=+108, a_end_deg=+40)
    frames[6] = draw_sleek_crescent_slash(frames[6], vname, cx=130, cy=188, r_out=96, max_thick=18, a_start_deg=+96,  a_end_deg=-2)
    # 3) Over-the-Top Forward Thrust (f10: crisp downward-forward plunge arc!)
    frames[9] = draw_sleek_crescent_slash(frames[9], vname, cx=124, cy=176, r_out=90, max_thick=13, a_start_deg=+52, a_end_deg=-18)

    # Save VFX-enhanced 12-frame sheet too!
    sheet_vfx = Image.new("RGBA", (NATIVE * N_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet_vfx.paste(fr, (i * NATIVE, 0))
    sheet_vfx.save(out_dir / f"OL_43Head_atk1_slash_vfx_{vname}_sheet.png")

    # Load approved Windup v7 sheet (`f01..f08`) to build the FULL 19-FRAME CONTINUOUS ATTACK 1 COMBO GIF!
    windup_path = out_dir / f"OL_43Head_atk1_{vname}_sheet.png"
    windup_frames = []
    if windup_path.exists():
        ws = Image.open(windup_path).convert("RGBA")
        for k in range(8):
            windup_frames.append(ws.crop((k * NATIVE, 0, (k + 1) * NATIVE, NATIVE)))

    STUDIO = (234, 236, 239)

    def make_studio_big(fr, label):
        bg = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
        dr = ImageDraw.Draw(bg)
        dr.line([(0, 208), (NATIVE, 208)], fill=(155, 160, 172, 255), width=1)
        bg.alpha_composite(fr)
        big = bg.convert("RGB").resize((NATIVE * 2, NATIVE * 2), Image.Resampling.NEAREST)
        ImageDraw.Draw(big).text((10, 8), label, fill=(32, 34, 48))
        return big

    # 1. FULL CONTINUOUS 19-FRAME COMBO GIF (Windup f01..f08 + Slash f02..f12)!
    if windup_frames:
        full_frames = (
            [make_studio_big(fr, f"FULL ATK1 ({vname.upper()}) Windup {i+1:02d}/08") for i, fr in enumerate(windup_frames)] +
            [make_studio_big(fr, f"FULL ATK1 ({vname.upper()}) Slash  {i+2:02d}/12") for i, fr in enumerate(frames[1:])]
        )
        # SNAPPY ACTION-GAME TIMING: Fast explosive rising slash (no sluggish pause!), brief cock-back apex,
        # violent fan cleave + heavy ground hitstop, snappy thrust finish!
        durs_full_1x   = [110, 55, 50, 55, 55, 55, 55,  70,   42, 42, 65, 75, 42, 145, 65, 55, 145, 70, 260]
        durs_full_slow = [220, 170, 170, 170, 170, 170, 170, 220,  160, 160, 260, 240, 160, 340, 180, 180, 340, 180, 420]
        g1 = ART_DIR / f"ol_43head_atk1_full_combo_{vname}_1x_v5.gif"
        gs = ART_DIR / f"ol_43head_atk1_full_combo_{vname}_slow_v5.gif"
        full_frames[0].save(g1, save_all=True, append_images=full_frames[1:], duration=durs_full_1x, loop=0, optimize=True)
        full_frames[0].save(gs, save_all=True, append_images=full_frames[1:], duration=durs_full_slow, loop=0, optimize=True)
        print(f"SAVED {g1.name} ({g1.stat().st_size / 1024:.1f} KB)")
        print(f"SAVED {gs.name} ({gs.stat().st_size / 1024:.1f} KB)")

    # 2. 12-Frame Audit Contact Sheet (4x3 grid + Reference vs Our Pose A/B/C side-by-side!)
    cw, ch = 360, 360
    cols, rows = 4, 3
    band_h = 220
    audit = Image.new("RGB", (cols * cw, rows * ch + band_h), (242, 244, 248))
    adr = ImageDraw.Draw(audit)
    tags = [
        "f01 WINDUP LOCK", "f02 LOW SWEEP", "f03 RISING WHIP", "f04 POSE A: UPPERCUT",
        "f05 APEX COIL",   "f06 CLEAVE WHIP", "f07 POSE B: CLEAVE", "f08 CLEAVE SETTLE",
        "f09 OVER-TOP ARC", "f10 POSE C: THRUST", "f11 SETTLE", "f12 POSE C LOCK",
    ]
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        tile = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
        ImageDraw.Draw(tile).line([(0, 208), (NATIVE, 208)], fill=(150, 155, 168, 255), width=1)
        tile.alpha_composite(fr)
        cropped = tile.convert("RGB").crop((0, 10, 240, 235)).resize((cw, ch), Image.Resampling.NEAREST)
        audit.paste(cropped, (c * cw, r * ch))
        adr.rectangle([c * cw, r * ch, (c + 1) * cw - 1, (r + 1) * ch - 1], outline=(185, 190, 205), width=1)
        adr.text((c * cw + 8, r * ch + 6), tags[idx], fill=(30, 32, 46))

    by0 = rows * ch
    adr.rectangle([0, by0, cols * cw, by0 + band_h], fill=(224, 228, 236))
    if REF_IMG.exists():
        ref = Image.open(REF_IMG).convert("RGB")
        sc = min(560 / ref.width, 185 / ref.height)
        ref_r = ref.resize((int(ref.width * sc), int(ref.height * sc)), Image.Resampling.BILINEAR)
        audit.paste(ref_r, (24, by0 + 24))
        adr.text((24, by0 + 6), "USER REFERENCE 3-BEAT SLASH TARGET", fill=(25, 28, 40))

    for k, (fi, lbl) in enumerate([(3, "3D POSE A (f04)"), (6, "3D POSE B (f07)"), (9, "3D POSE C (f10)")]):
        tile = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
        ImageDraw.Draw(tile).line([(0, 208), (NATIVE, 208)], fill=(150, 155, 168, 255), width=1)
        tile.alpha_composite(frames[fi])
        mini = tile.convert("RGB").crop((10, 15, 235, 225)).resize((250, 200), Image.Resampling.NEAREST)
        x0 = 620 + k * 270
        audit.paste(mini, (x0, by0 + 12))
        adr.rectangle([x0, by0 + 12, x0 + 250, by0 + 212], outline=(185, 28, 95), width=2)
        adr.text((x0 + 6, by0 + 16), lbl, fill=(185, 28, 95))

    audit_path = ART_DIR / f"ol_43head_atk1_slash_3d_{vname}_audit_v5.jpg"
    audit.save(audit_path, quality=92)
    print(f"SAVED {audit_path.name} ({audit_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    views = sys.argv[1:] if len(sys.argv) > 1 else ["right", "left"]
    for v in views:
        process_view(v)
