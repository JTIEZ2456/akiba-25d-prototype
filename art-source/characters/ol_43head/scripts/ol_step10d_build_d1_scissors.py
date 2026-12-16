"""
OL 4.3-Head — Step 10D: Build Permanent Non-Destructive D1 Sci-Fi Industrial Scissor Textures
Generates `art-source/characters/ol_43head/scissors/Scissor_Blade_{C,D}_tex_d1.png`
from original `Scissor_Blade_{C,D}_tex.png` (NEVER overwrites originals!):
  - 60% Matte Gunmetal Titanium chassis & grip skeleton
  - 30% Anodized Slate-Teal (Blade C) / Obsidian-Violet (Blade D) armor + brushed surgical steel edge
  - 10% Focused glowing Electric Cyan / Neon Violet plasma conduits, angled heatsink vents,
    calibration ticks, CNC hex bolts, and stepped capacitor pivot ring!
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
WORK_DIR   = SCRIPT_DIR.parent
SC_DIR     = WORK_DIR / "scissors"


def remap_ramp(t, dark_rgb, mid_rgb, hi_rgb):
    t = np.clip(t, 0.0, 1.0)[..., None]
    d = np.array(dark_rgb, dtype=np.float32)
    m = np.array(mid_rgb,  dtype=np.float32)
    h = np.array(hi_rgb,   dtype=np.float32)
    lo = d + (m - d) * np.clip(t * 2.0, 0.0, 1.0)
    hi = m + (h - m) * np.clip((t - 0.5) * 2.0, 0.0, 1.0)
    return np.where(t < 0.5, lo, hi)


def build_d1_texture(blade_letter: str) -> Path:
    src_path = SC_DIR / f"Scissor_Blade_{blade_letter}_tex.png"
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    H, W = arr.shape[:2]
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    luma = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0

    yy = np.arange(H, dtype=np.float32)[:, None]
    yn = yy / float(H)
    is_handle = (yn >= 0.61)
    is_pivot  = (yn >= 0.53) & (yn < 0.61)
    is_blade  = (yn < 0.53)

    # Smooth 5x5 local luma for silky speckle-free zone blending
    pad_l = np.pad(luma, 2, mode="edge")
    luma_s = sum(pad_l[dy:dy + H, dx:dx + W] for dy in range(5) for dx in range(5)) / 25.0
    shell_w = np.clip((luma_s - 0.40) / 0.18, 0.0, 1.0)[..., None]

    # Strict bright-chroma purple accent gate (prevents dark charcoal noise from exploding!)
    is_purple_accent = (b > 115.0) & ((b - g) > 28.0) & ((r - g) > 5.0)
    is_dark_ink      = (luma < 0.10) & (luma_s < 0.22)

    out = arr.copy()
    luma_clean = 0.45 * luma + 0.55 * luma_s
    norm_hi = np.clip((luma_clean - 0.46) / 0.52, 0.0, 1.0)
    norm_lo = np.clip((luma_clean - 0.12) / 0.40, 0.0, 1.0)
    norm_ac = np.clip((luma_clean - 0.18) / 0.65, 0.0, 1.0)

    rng = np.random.default_rng(42 if blade_letter == "C" else 99)
    brush_x = rng.normal(0.0, 0.020, size=(1, W)).astype(np.float32)
    brush_y = np.sin(yy * 0.22) * 0.012
    brushed = np.clip(norm_hi + brush_x + brush_y, 0.0, 1.0)

    if blade_letter == "C":
        h_armor = ((22, 56, 74),   (40, 102, 128), (78, 158, 184))
        h_frame = ((18, 20, 28),   (30, 34, 46),   (50, 56, 74))
        b_spine = ((22, 26, 38),   (38, 46, 64),   (64, 76, 100))
        b_edge  = ((136, 166, 190),(202, 226, 242),(244, 252, 255))
        emiss   = ((22, 196, 236), (82, 246, 255), (220, 255, 255))
        trim_hi = (88, 244, 255)
    else:
        h_armor = ((32, 28, 52),   (58, 52, 92),   (98, 90, 146))
        h_frame = ((16, 16, 24),   (28, 28, 42),   (46, 46, 68))
        b_spine = ((20, 20, 32),   (36, 36, 56),   (60, 60, 90))
        b_edge  = ((142, 148, 176),(208, 214, 238),(246, 248, 255))
        emiss   = ((132, 48, 236), (198, 112, 255),(242, 208, 255))
        trim_hi = (198, 118, 255)

    handle_rgb = remap_ramp(norm_lo, *h_frame) * (1.0 - shell_w) + remap_ramp(norm_hi, *h_armor) * shell_w
    blade_rgb  = remap_ramp(norm_lo, *b_spine) * (1.0 - shell_w) + remap_ramp(brushed, *b_edge)  * shell_w
    clean_body = (~is_purple_accent) & (~is_dark_ink)
    out[is_handle & clean_body, :3]             = handle_rgb[is_handle & clean_body]
    out[(is_blade | is_pivot) & clean_body, :3] = blade_rgb[(is_blade | is_pivot) & clean_body]
    out[is_purple_accent, :3]                   = remap_ramp(norm_ac, *emiss)[is_purple_accent]

    img_out = Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA")
    dr = ImageDraw.Draw(img_out)

    seam_dk  = (18, 20, 28, 255)
    seam_hi  = (165, 198, 218, 255) if blade_letter == "C" else (172, 165, 212, 255)
    bolt_col = (195, 210, 228, 255)
    glow_col = trim_hi + (255,)

    if blade_letter == "C":
        for vy in range(214, 282, 14):
            dr.line([(397, vy), (411, vy + 5)], fill=seam_dk, width=4)
            dr.line([(399, vy + 1), (409, vy + 4)], fill=glow_col, width=2)
        for ty in range(190, 385, 22):
            tick_w = 8 if (ty % 44 == 0) else 4
            dr.line([(417, ty), (417 + tick_w, ty)], fill=(38, 48, 66, 255), width=2)
        dr.line([(415, 175), (416, 430)], fill=seam_dk, width=3)
        dr.line([(414, 290), (414, 425)], fill=glow_col, width=2)
        for sy in (558, 598, 642):
            dr.line([(412, sy), (438, sy - 6)], fill=seam_dk, width=3)
            dr.line([(412, sy + 3), (438, sy - 3)], fill=seam_hi, width=1)
        dr.rectangle([422, 566, 427, 591], fill=seam_dk)
        dr.rectangle([423, 568, 426, 589], fill=glow_col)
        for bx, by in ((420, 624), (452, 682), (474, 728)):
            dr.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=seam_dk)
            dr.ellipse([bx - 3, by - 3, bx + 3, by + 3], fill=bolt_col)
        dr.ellipse([396, 470, 436, 510], outline=seam_dk, width=4)
        dr.ellipse([400, 474, 432, 506], outline=glow_col, width=3)
        dr.ellipse([407, 481, 425, 499], fill=(32, 38, 52, 255), outline=bolt_col, width=2)
    else:
        for vy in range(214, 282, 14):
            dr.line([(441, vy), (427, vy + 5)], fill=seam_dk, width=4)
            dr.line([(439, vy + 1), (429, vy + 4)], fill=glow_col, width=2)
        for ty in range(190, 385, 22):
            tick_w = 8 if (ty % 44 == 0) else 4
            dr.line([(422 - tick_w, ty), (422, ty)], fill=(38, 42, 64, 255), width=2)
        dr.line([(424, 175), (423, 430)], fill=seam_dk, width=3)
        dr.line([(426, 290), (426, 425)], fill=glow_col, width=2)
        for sy in (558, 598, 642):
            dr.line([(400, sy - 6), (428, sy)], fill=seam_dk, width=3)
            dr.line([(400, sy - 3), (428, sy + 3)], fill=seam_hi, width=1)
        dr.rectangle([411, 566, 416, 591], fill=seam_dk)
        dr.rectangle([412, 568, 415, 589], fill=glow_col)
        for bx, by in ((418, 624), (370, 680), (362, 745)):
            dr.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=seam_dk)
            dr.ellipse([bx - 3, by - 3, bx + 3, by + 3], fill=bolt_col)
        dr.ellipse([403, 470, 443, 510], outline=seam_dk, width=4)
        dr.ellipse([407, 474, 439, 506], outline=glow_col, width=3)
        dr.ellipse([414, 481, 432, 499], fill=(32, 34, 52, 255), outline=bolt_col, width=2)

    out_p = SC_DIR / f"Scissor_Blade_{blade_letter}_tex_d1.png"
    img_out.save(out_p)
    print(f"SAVED {out_p}")
    return out_p


if __name__ == "__main__":
    build_d1_texture("C")
    build_d1_texture("D")
