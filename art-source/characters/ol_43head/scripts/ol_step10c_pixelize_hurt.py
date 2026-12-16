"""
OL 4.3-Head — Step 10C: Hurt / Defensive Guard 4x Supersampled Pixelization & Audit Sheet (8f)
Strictly obeys `OL_SPRITE_CLARITY_PIPELINE.md` (all 6 Red Lines):
  - Pure-numpy 4x (960x960) -> 240x240 pixelization with exact sRGB Part-ID classification.
  - Whitelisted `LINE_PAIRS` 1px dark-ink contour (#1C1628): separates 3D Scissors, Arms, Fists, Legs,
    and outer silhouette cleanly while NEVER drawing a box around Torso <-> Coat/Head/Leg!
  - `FAR_DIM = 0.78` depth darkening on far limbs (`Leg_Far`, `Arm_Far`, `Fist_Far`, `Coat_InnerBack`).
  - No quantization on stockings/legs/arms/torso/head; ink-preserving median sampling (zero bilinear blur).
  - Exports:
      * `art-source/characters/ol_43head/sprites_hurt/OL_43Head_hurt_{right,left}_sheet.png` (1920x240)
      * `assets/sprites/ol_43head/ol_hurt_armed_{right,left}_240px.png` (1920x240, in-game asset)
      * Audit contact sheet + 1x / slow-mo 2x-nearest GIFs in artifact dir for visual QA!
"""
import sys
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
WORK_DIR   = SCRIPT_DIR.parent
REPO_ROOT  = WORK_DIR.parent.parent.parent
SPRITES_OUT = REPO_ROOT / "assets" / "sprites" / "ol_43head"
ART_DIR    = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94")

N_FRAMES = 8
NATIVE = 240
SS = 4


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

# Strict Red-Line-1 Whitelist (`LINE_PAIRS`): NEVER outline Torso <-> Coat/Head/Leg!
_WEAPON_SET = {"Scissor_Blade_C", "Scissor_Blade_D", "Scissor_Pivot"}
_ALL_BODY   = {"HairBack", "Coat_InnerBack", "Coat_R", "Coat_L", "Torso", "Head",
               "Leg_Far", "Leg_Near", "Arm_Far", "Fist_Far", "Arm_Near", "Fist_Near"}

LINE_PAIRS = set()
# 1. Weapon vs ALL body parts (so 3D scissor silhouette reads razor-sharp over face/coat/arms!)
for w in _WEAPON_SET:
    for b in _ALL_BODY:
        LINE_PAIRS.add(frozenset((PART_IDX[w], PART_IDX[b])))
# 2. Arms/Fists vs body/legs/coat/other arm (skip Arm_Near<->Fist_Near and Arm_Far<->Fist_Far)
for a in ("Arm_Near", "Fist_Near"):
    for b in ("HairBack", "Coat_InnerBack", "Coat_R", "Coat_L", "Torso", "Head", "Leg_Far", "Leg_Near", "Arm_Far", "Fist_Far"):
        LINE_PAIRS.add(frozenset((PART_IDX[a], PART_IDX[b])))
for a in ("Arm_Far", "Fist_Far"):
    for b in ("HairBack", "Coat_InnerBack", "Coat_R", "Coat_L", "Torso", "Head", "Leg_Far", "Leg_Near"):
        LINE_PAIRS.add(frozenset((PART_IDX[a], PART_IDX[b])))
# 3. Leg_Near <-> Leg_Far and Legs <-> Coat/InnerBack
LINE_PAIRS.add(frozenset((PART_IDX["Leg_Near"], PART_IDX["Leg_Far"])))
for lg in ("Leg_Near", "Leg_Far"):
    for ct in ("Coat_InnerBack", "Coat_R", "Coat_L"):
        LINE_PAIRS.add(frozenset((PART_IDX[lg], PART_IDX[ct])))

# Build fast 2D boolean lookup table for whitelisted internal contour pairs
N_PARTS = len(PART_NAMES)
PAIR_LUT = np.zeros((N_PARTS, N_PARTS), dtype=bool)
for fs in LINE_PAIRS:
    a, b = tuple(fs)
    PAIR_LUT[a, b] = True
    PAIR_LUT[b, a] = True

FAR_LIMB_IDS = {PART_IDX["Leg_Far"], PART_IDX["Arm_Far"], PART_IDX["Fist_Far"]}
INK_COL = np.array([26, 20, 40], dtype=np.uint8)
FAR_DIM = 0.78


def binary_erosion_4(m: np.ndarray) -> np.ndarray:
    p = np.pad(m, 1, mode="constant", constant_values=False)
    return p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


def fill_tiny_pinholes(out: np.ndarray, max_area: int = 4):
    """Fill tiny <=max_area interior transparent pinholes using pure-Python BFS (no scipy)."""
    fg = out[..., 3] > 128
    h, w = fg.shape
    # Flood-fill exterior BG from border
    ext = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if not fg[0, x]:
            ext[0, x] = True; q.append((0, x))
        if not fg[h - 1, x]:
            ext[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if not fg[y, 0] and not ext[y, 0]:
            ext[y, 0] = True; q.append((y, 0))
        if not fg[y, w - 1] and not ext[y, w - 1]:
            ext[y, w - 1] = True; q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not fg[ny, nx] and not ext[ny, nx]:
                ext[ny, nx] = True
                q.append((ny, nx))

    holes = (~fg) & (~ext)
    visited = np.zeros((h, w), dtype=bool)
    hy, hx = np.where(holes)
    for sy, sx in zip(hy, hx):
        if visited[sy, sx]:
            continue
        comp = []
        cq = deque([(sy, sx)])
        visited[sy, sx] = True
        while cq:
            cy, cx = cq.popleft()
            comp.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and holes[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    cq.append((ny, nx))
        if len(comp) <= max_area:
            nbrs = []
            for cy, cx in comp:
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and fg[ny, nx]:
                        nbrs.append(out[ny, nx, :3])
            if nbrs:
                med = np.median(np.array(nbrs, dtype=np.float32), axis=0).astype(np.uint8)
                for cy, cx in comp:
                    out[cy, cx, :3] = med
                    out[cy, cx, 3] = 255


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

    # 1. Strip Head outer white-AA halo
    head_m = (part_native == PART_IDX["Head"])
    fg_m = (out[..., 3] > 128)
    outer_edge = fg_m & (~binary_erosion_4(fg_m))
    rgb_f = out[..., :3].astype(np.float32)
    luma_n = 0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2]
    sat_n = np.max(rgb_f, axis=2) - np.min(rgb_f, axis=2)
    white_halo = head_m & outer_edge & (luma_n > 170) & (sat_n < 35)
    out[white_halo, :3] = [44, 34, 62]

    # 2. Apply FAR_DIM = 0.78 on far limbs (Leg_Far, Arm_Far, Fist_Far)
    far_m = np.isin(part_native, list(FAR_LIMB_IDS))
    out[far_m, :3] = np.clip(np.round(out[far_m, :3].astype(np.float32) * FAR_DIM), 0, 255).astype(np.uint8)

    # 3. Crisp 1px dark-ink contour ONLY on outer silhouette + whitelisted LINE_PAIRS (NO Torso box!)
    border_contour = np.zeros((NATIVE, NATIVE), dtype=bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        shifted = np.roll(np.roll(part_native, dy, axis=0), dx, axis=1)
        diff = (part_native != shifted) & fg_m
        is_outer = (shifted == 0)
        is_whitelisted = PAIR_LUT[part_native, shifted] & (part_native > shifted)
        border_contour |= diff & (is_outer | is_whitelisted)

    out[border_contour, :3] = np.clip(
        np.round(out[border_contour, :3].astype(np.float32) * 0.20 + INK_COL.astype(np.float32) * 0.80), 0, 255
    ).astype(np.uint8)

    # 4. Fill tiny <=4px interior transparent pinholes
    fill_tiny_pinholes(out, max_area=4)

    return Image.fromarray(out, "RGBA"), part_native


def process_view(vname):
    in_dir = WORK_DIR / "renders_4x_hurt" / f"hurt_{vname}"
    out_dir = WORK_DIR / "sprites_hurt"
    out_dir.mkdir(parents=True, exist_ok=True)

    frames = []
    for i in range(1, N_FRAMES + 1):
        im, _ = pixelize_frame(in_dir / f"color_{i:02d}.png", in_dir / f"partid_{i:02d}.png")
        frames.append(im)

    # Save native 8-frame sheet (1920x240) to art-source AND in-game assets/sprites/ol_43head/
    sheet_native = Image.new("RGBA", (NATIVE * N_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet_native.paste(fr, (i * NATIVE, 0))

    art_sheet_path = out_dir / f"OL_43Head_hurt_{vname}_sheet.png"
    game_sheet_path = SPRITES_OUT / f"ol_hurt_armed_{vname}_240px.png"
    sheet_native.save(art_sheet_path)
    sheet_native.save(game_sheet_path)
    print(f"SAVED {art_sheet_path}")
    print(f"SAVED {game_sheet_path}")

    # Export studio-BG review GIFs (2x nearest = 480x480) + 2x4 Audit Contact Sheet
    STUDIO = (234, 236, 239)
    gif_frames = []
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
        dr = ImageDraw.Draw(bg)
        dr.line([(0, 208), (NATIVE, 208)], fill=(155, 160, 172, 255), width=1)
        dr.line([(0, 89), (NATIVE, 89)], fill=(225, 165, 185, 255), width=1)
        bg.alpha_composite(fr)
        big = bg.convert("RGB").resize((NATIVE * 2, NATIVE * 2), Image.Resampling.NEAREST)
        bdr = ImageDraw.Draw(big)
        bdr.text((10, 8), f"OL Hurt-Guard ({vname.upper()}) f{i+1:02d}/08", fill=(32, 34, 48))
        gif_frames.append(big)

    durs_1x   = [55, 85, 105, 105, 110, 100, 85, 110]
    durs_slow = [220, 280, 320, 300, 300, 280, 240, 260]
    gif_1x = ART_DIR / f"ol_43head_hurt_3d_{vname}_1x.gif"
    gif_slow = ART_DIR / f"ol_43head_hurt_3d_{vname}_slow.gif"
    gif_frames[0].save(gif_1x, save_all=True, append_images=gif_frames[1:], duration=durs_1x, loop=0, optimize=True)
    gif_frames[0].save(gif_slow, save_all=True, append_images=gif_frames[1:], duration=durs_slow, loop=0, optimize=True)

    # Diagnostic 2x4 Contact Sheet + 4x Magnified Close-Ups on f03 (Peak 3D Shield Guard)!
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
        tdr.line([(0, 89), (NATIVE, 89)], fill=(225, 165, 185, 255), width=1)
        tile.alpha_composite(fr)
        cropped = tile.convert("RGB").crop((20, 35, 220, 235)).resize((cw, ch), Image.Resampling.NEAREST)
        audit.paste(cropped, (c * cw, r * ch))
        adr.rectangle([c * cw, r * ch, (c + 1) * cw - 1, (r + 1) * ch - 1], outline=(185, 190, 205), width=1)
        adr.text((c * cw + 8, r * ch + 6), f"3D HURT f{idx+1:02d}", fill=(30, 32, 46))

    by0 = rows * ch
    adr.rectangle([0, by0, cols * cw, by0 + band_h], fill=(224, 228, 236))

    # 3x Full-Pose Zoom of f03 (Knockback Slide Peak)
    f3_tile = Image.new("RGBA", (NATIVE, NATIVE), STUDIO + (255,))
    f3_tdr = ImageDraw.Draw(f3_tile)
    f3_tdr.line([(0, 208), (NATIVE, 208)], fill=(140, 145, 160, 255), width=1)
    f3_tdr.line([(0, 89), (NATIVE, 89)], fill=(225, 165, 185, 255), width=1)
    f3_tile.alpha_composite(frames[2])
    a3 = np.array(frames[2])[..., 3] > 128
    ys3, xs3 = np.where(a3)
    x0, x1 = max(0, int(xs3.min()) - 6), min(NATIVE, int(xs3.max()) + 6)
    y0, y1 = max(0, int(ys3.min()) - 6), min(NATIVE, int(ys3.max()) + 6)
    f3_crop = f3_tile.convert("RGB").crop((x0, y0, x1, y1))
    sc3 = min(420 / f3_crop.width, 220 / f3_crop.height)
    f3_z = f3_crop.resize((int(f3_crop.width * sc3), int(f3_crop.height * sc3)), Image.Resampling.NEAREST)
    audit.paste(f3_z, (28, by0 + 28))
    adr.text((28, by0 + 8), f"f03 FULL POSE ({vname.upper()}) | y_floor={int(ys3.max())} (target 208)", fill=(185, 28, 95))

    # 4x Close-up of Face + 3D Scissor Handle + Both Hands (f03)
    cx_h = int(xs3.mean())
    cy_h = int(ys3.min()) + 34
    hb = (max(0, cx_h - 38), max(0, cy_h - 30), min(NATIVE, cx_h + 44), min(NATIVE, cy_h + 36))
    hz = f3_tile.convert("RGB").crop(hb)
    hsc = min(380 / hz.width, 220 / hz.height)
    hz_big = hz.resize((int(hz.width * hsc), int(hz.height * hsc)), Image.Resampling.NEAREST)
    hx_pos = 490
    audit.paste(hz_big, (hx_pos, by0 + 28))
    adr.rectangle([hx_pos, by0 + 28, hx_pos + hz_big.width, by0 + 28 + hz_big.height], outline=(185, 28, 95), width=2)
    adr.text((hx_pos, by0 + 8), "4x CLOSE-UP: 3D HANDLE GUARDING FACE + HANDS (f03)", fill=(185, 28, 95))

    # 4x Close-up of Blade Tip + Flat Feet Ground Lock (f03)
    fb = (max(0, int(xs3.min()) - 4), 162, min(NATIVE, int(xs3.max()) + 4), 218)
    fz = f3_tile.convert("RGB").crop(fb)
    fsc = min(440 / fz.width, 220 / fz.height)
    fz_big = fz.resize((int(fz.width * fsc), int(fz.height * fsc)), Image.Resampling.NEAREST)
    fx_pos = 920
    audit.paste(fz_big, (fx_pos, by0 + 28))
    adr.rectangle([fx_pos, by0 + 28, fx_pos + fz_big.width, by0 + 28 + fz_big.height], outline=(35, 145, 85), width=2)
    adr.text((fx_pos, by0 + 8), "4x FLOOR LOCK & BLADE TIP CLEARANCE (y=208)", fill=(25, 125, 68))

    audit_path = ART_DIR / f"ol_43head_hurt_3d_{vname}_audit.png"
    audit.save(audit_path)
    print(f"SAVED {audit_path.name} ({audit_path.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gif_1x.name} ({gif_1x.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gif_slow.name} ({gif_slow.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    views = sys.argv[1:] if len(sys.argv) > 1 else ["right", "left"]
    for v in views:
        process_view(v)
