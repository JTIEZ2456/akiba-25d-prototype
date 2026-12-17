"""
OL 4.3-Head — Step 13C (v1): Pure-Numpy 4x Pixelizer & 16f Stitcher for NEW COMBAT STAY2
Reuses verified `ol_step10c_pixelize_hurt.pixelize_frame` (obeys ALL 6 Red Lines of `OL_SPRITE_CLARITY_PIPELINE.md`).
Outputs:
  - `art-source/characters/ol_43head/sprites_stay2/OL_43Head_stay2_d1_{right,left}_16f_sheet.png` (3840x240)
  - `assets/sprites/ol_43head/ol_stay2_armed_{right,left}_240px.png` (3840x240, clean in-game sheet!)
  - Artifact 2x 16f audit sheets + 3x Close-Up Breathing Contrast QA + 1x / slow GIFs (`_v1` uncached).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ol_step10c_pixelize_hurt as px

WORK_DIR     = SCRIPT_DIR.parent
REPO_ROOT    = WORK_DIR.parent.parent.parent
SPRITES_OUT  = REPO_ROOT / "assets" / "sprites" / "ol_43head"
ART_OUT_DIR  = WORK_DIR / "sprites_stay2"
ARTIFACT_DIR = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94")
NATIVE       = 240
TOTAL_FRAMES = 16

# Non-uniform heavy deep-breathing cadence (~1.62s total loop):
#   f01..f06: Powerful deep inhale (faster surge through f03-05, slows into crest f06)
#   f07..f08: Tense full-lung hold (125ms + 115ms)
#   f09..f12: Heavy weighted exhale drop (fast heavy drop f09-11 -> deep cushioned overshoot f12 125ms!)
#   f13..f16: Coiled predator poise hold (115ms..105ms) before next forceful breath!
STAY2_DURS_MS = [
    95, 85, 75, 75, 85, 105,     # Inhale (f01..f06)
    125, 115,                     # Full-lung tension hold (f07..f08)
    75, 70, 75, 125,              # Heavy weighted exhale drop -> bottom overshoot (f09..f12)
    115, 115, 110, 105,           # Grounded predator poise (f13..f16)
]

PREVIEW_VER = "v4"


def make_audit_and_gifs(vname: str, frames: list[Image.Image]):
    cols, rows = 4, 4
    scale = 2
    cw, ch = NATIVE * scale, NATIVE * scale
    header = 34
    grid = Image.new("RGB", (cols * cw, header + rows * ch), (236, 238, 242))
    dr = ImageDraw.Draw(grid)
    dr.rectangle([0, 0, grid.width, header], fill=(24, 26, 38))
    dr.text((12, 10), f"OL 4.3-HEAD COMBAT STAY2 {PREVIEW_VER} 240px ({vname.upper()}) | 16f | HORIZONTAL FLAT SCISSORS + INDEPENDENT SHOULDER/HEAD BREATHING", fill=(235, 242, 255))

    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        ox, oy = c * cw, header + r * ch
        tile = Image.new("RGBA", (cw, ch), (236, 238, 242, 255))
        tdr = ImageDraw.Draw(tile)
        tdr.line([(0, 208 * scale), (cw, 208 * scale)], fill=(60, 185, 95, 255), width=2)
        tdr.line([(0, 89 * scale),  (cw, 89 * scale)],  fill=(235, 110, 165, 255), width=1)
        tdr.line([(120 * scale, 0), (120 * scale, ch)], fill=(205, 210, 220, 255), width=1)
        tile.alpha_composite(fr.resize((cw, ch), Image.NEAREST))
        tdr.rectangle([0, 0, cw - 1, ch - 1], outline=(190, 196, 208, 255), width=1)
        tdr.text((8, 6), f"f{i+1:02d} ({STAY2_DURS_MS[i]}ms)", fill=(32, 36, 52, 255))
        grid.paste(tile.convert("RGB"), (ox, oy))

    audit_p = ARTIFACT_DIR / f"ol_43head_stay2_3d_{vname}_audit_{PREVIEW_VER}.png"
    grid.save(audit_p)
    print(f"SAVED {audit_p.name}")

    # Dedicated 3x Close-Up Breathing Contrast QA (f01 Coiled -> f04 Inhale -> f06 Peak Full Lung -> f09 Exhale Drop -> f11 Deep Weighted Bottom -> f14 Poise)
    if vname == "right":
        qa_idxs = [0, 3, 5, 8, 10, 13]
        crop_box = (36, 80, 236, 214)
        zw, zh = (crop_box[2] - crop_box[0]) * 3, (crop_box[3] - crop_box[1]) * 3
        strip = Image.new("RGB", (zw * len(qa_idxs), 30 + zh), (236, 238, 242))
        sdr = ImageDraw.Draw(strip)
        sdr.rectangle([0, 0, strip.width, 30], fill=(24, 26, 38))
        sdr.text((10, 8), f"COMBAT STAY2 {PREVIEW_VER} 3x QA (f01 COIL -> f04 INHALE -> f07 PEAK FULL LUNG -> f10 DROP -> f12 HEAVY BOTTOM -> f14 POISE)", fill=(235, 242, 255))
        for k, idx in enumerate(qa_idxs):
            sub = frames[idx].crop(crop_box).resize((zw, zh), Image.NEAREST)
            tile = Image.new("RGBA", (zw, zh), (236, 238, 242, 255))
            tdr = ImageDraw.Draw(tile)
            fy_local = (208 - crop_box[1]) * 3
            hy_local = (104 - crop_box[1]) * 3
            tdr.line([(0, fy_local), (zw, fy_local)], fill=(60, 185, 95, 255), width=2)
            tdr.line([(0, hy_local), (zw, hy_local)], fill=(235, 110, 165, 180), width=1)
            tile.alpha_composite(sub)
            tdr.rectangle([0, 0, zw - 1, zh - 1], outline=(185, 192, 204, 255), width=1)
            tdr.text((8, 6), f"f{idx+1:02d} ({STAY2_DURS_MS[idx]}ms)", fill=(24, 28, 44, 255))
            strip.paste(tile.convert("RGB"), (k * zw, 30))
        qa_p = ARTIFACT_DIR / f"ol_43head_stay2_3d_qa_{PREVIEW_VER}.png"
        strip.save(qa_p)
        print(f"SAVED {qa_p.name}")

        # Dedicated 6x SUPER-ZOOM Hand-Grip & Shoulder-Heave Inspection Strip (f01 Bottom -> f06 Peak Shoulder Heave -> f11 Heavy Drop!)
        hc_box = (82, 114, 168, 174)
        hw, hh = (hc_box[2] - hc_box[0]) * 6, (hc_box[3] - hc_box[1]) * 6
        h_idxs = [0, 5, 10]
        hstrip = Image.new("RGB", (hw * len(h_idxs), 30 + hh), (236, 238, 242))
        hdr = ImageDraw.Draw(hstrip)
        hdr.rectangle([0, 0, hstrip.width, 30], fill=(24, 26, 38))
        hdr.text((10, 8), f"STAY2 {PREVIEW_VER} 6x HAND-GRIP & SHOULDER-HEAVE QA (f01 COIL -> f06 PEAK SHOULDER HEAVE -> f11 HEAVY DROP)", fill=(235, 242, 255))
        for k, idx in enumerate(h_idxs):
            sub = frames[idx].crop(hc_box).resize((hw, hh), Image.NEAREST)
            tile = Image.new("RGBA", (hw, hh), (236, 238, 242, 255))
            tdr = ImageDraw.Draw(tile)
            # Horizontal pink guide line right across shoulder baseline so shoulder heave amplitude is 100% measurable!
            sy_loc = (138 - hc_box[1]) * 6
            tdr.line([(0, sy_loc), (hw, sy_loc)], fill=(235, 110, 165, 210), width=2)
            tile.alpha_composite(sub)
            tdr.rectangle([0, 0, hw - 1, hh - 1], outline=(185, 192, 204, 255), width=1)
            tdr.text((8, 6), f"f{idx+1:02d} ({STAY2_DURS_MS[idx]}ms)", fill=(24, 28, 44, 255))
            hstrip.paste(tile.convert("RGB"), (k * hw, 30))
        hp = ARTIFACT_DIR / f"ol_43head_stay2_3d_hand_qa_{PREVIEW_VER}.png"
        hstrip.save(hp)
        print(f"SAVED {hp.name}")

    gif_frames = []
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", (cw, ch), (236, 238, 242, 255))
        bdr = ImageDraw.Draw(bg)
        bdr.line([(0, 208 * scale), (cw, 208 * scale)], fill=(60, 185, 95, 255), width=2)
        bdr.line([(0, 89 * scale),  (cw, 89 * scale)],  fill=(235, 110, 165, 255), width=1)
        bdr.line([(120 * scale, 0), (120 * scale, ch)], fill=(205, 210, 220, 180), width=1)
        bg.alpha_composite(fr.resize((cw, ch), Image.NEAREST))
        bdr.text((10, 8), f"COMBAT STAY2 {PREVIEW_VER} ({vname}) f{i+1:02d}/16 ({STAY2_DURS_MS[i]}ms)", fill=(28, 32, 48, 255))
        gif_frames.append(bg.convert("P", palette=Image.ADAPTIVE, colors=255))

    p_1x   = ARTIFACT_DIR / f"ol_43head_stay2_3d_{vname}_1x_{PREVIEW_VER}.gif"
    p_slow = ARTIFACT_DIR / f"ol_43head_stay2_3d_{vname}_slow_{PREVIEW_VER}.gif"
    gif_frames[0].save(p_1x, save_all=True, append_images=gif_frames[1:], duration=STAY2_DURS_MS, loop=0, disposal=2)
    gif_frames[0].save(p_slow, save_all=True, append_images=gif_frames[1:], duration=[int(d * 2.5) for d in STAY2_DURS_MS], loop=0, disposal=2)
    print(f"SAVED {p_1x.name} & {p_slow.name}")


def process_stay2(vname: str):
    ART_OUT_DIR.mkdir(parents=True, exist_ok=True)
    r_dir = WORK_DIR / "renders_4x_stay2_d1" / f"stay2_{vname}"

    frames = []
    min_margin_l, min_margin_r = 999, 999
    for i in range(1, TOTAL_FRAMES + 1):
        im, _ = px.pixelize_frame(r_dir / f"color_{i:02d}.png", r_dir / f"partid_{i:02d}.png")
        a = np.array(im)[..., 3] > 0
        xs = np.where(a.any(axis=0))[0]
        ys = np.where(a.any(axis=1))[0]
        ml, mr, fy = int(xs.min()), int(239 - xs.max()), int(ys.max())
        min_margin_l = min(min_margin_l, ml)
        min_margin_r = min(min_margin_r, mr)
        print(f"  [{vname} f{i:02d}] x=[{xs.min()}..{xs.max()}] y=[{ys.min()}..{ys.max()}] mL={ml} mR={mr} floor_y={fy}")
        frames.append(im)

    assert len(frames) == TOTAL_FRAMES
    sheet = Image.new("RGBA", (NATIVE * TOTAL_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * NATIVE, 0))

    art_out  = ART_OUT_DIR / f"OL_43Head_stay2_d1_{vname}_16f_sheet.png"
    game_out = SPRITES_OUT / f"ol_stay2_armed_{vname}_240px.png"
    sheet.save(art_out)
    sheet.save(game_out)
    print(f"SAVED {art_out.name} & {game_out.name} (16f = {sheet.width}x{sheet.height}, mL={min_margin_l}, mR={min_margin_r})")

    make_audit_and_gifs(vname, frames)


if __name__ == "__main__":
    for v in ("right", "left"):
        process_stay2(v)
