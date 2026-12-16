"""
OL 4.3-Head — Step 11C: Pure-Numpy 4x Pixelizer & 18f Stitcher for ATK2 (Gwen 0:31 3-Stage Combo, D1 Slender Scissors)
Reuses verified `ol_step10c_pixelize_hurt.pixelize_frame` (obeys ALL 6 Red Lines of `OL_SPRITE_CLARITY_PIPELINE.md`).
Stitches:
  - f01: Exact D1 STAY frame 0 (`ol_stay_armed_{right,left}_240px.png`) for 100% seamless STAY->ATK2 transition!
  - f02..f18: `renders_4x_atk2_d1/atk2_{right,left}` (17 rendered frames -> 18f total = 4320x240!)
Outputs:
  - `art-source/characters/ol_43head/sprites_atk2/OL_43Head_atk2_d1_{right,left}_18f_sheet.png` (4320x240)
  - `assets/sprites/ol_43head/ol_atk2_armed_{right,left}_240px.png` (4320x240, clean in-game sheet!)
  - Artifact 2x audit sheets + 1x / slow GIFs for visual review.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ol_step10c_pixelize_hurt as px

WORK_DIR    = SCRIPT_DIR.parent
REPO_ROOT   = WORK_DIR.parent.parent.parent
SPRITES_OUT = REPO_ROOT / "assets" / "sprites" / "ol_43head"
ART_OUT_DIR = WORK_DIR / "sprites_atk2"
ARTIFACT_DIR = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94")
NATIVE      = 240

# Real gameplay beat durations (ms) for 1x GIF preview (snappy Gwen 3-stage combo!)
ATK2_DURS_MS = [
    45, 55, 50, 85, 65, 55,   # H1: Horizontal sweep (impact hold on f04)
    55, 65, 95, 75, 55, 60,   # H2: Wide open -> KA-CHAK! snip (hitstop on f09-f10)
    65, 95, 85, 60, 55, 55,   # H3: Fencing chamber -> Piston thrust (hitstop on f14-f15)
]


def make_audit_and_gifs(vname: str, frames: list[Image.Image]):
    # 1. 6x3 2x-zoomed audit grid on studio light-grey with ground (y=208) & head (y=89) reference lines!
    cols, rows = 6, 3
    scale = 2
    cw, ch = NATIVE * scale, NATIVE * scale
    header = 34
    grid = Image.new("RGB", (cols * cw, header + rows * ch), (236, 238, 242))
    dr = ImageDraw.Draw(grid)
    dr.rectangle([0, 0, grid.width, header], fill=(24, 26, 38))
    dr.text((12, 10), f"OL 4.3-HEAD ATK2 3D PIXELIZED 240px ({vname.upper()}) | 18f D1 SLENDER SCISSORS | GREEN=Y208 PINK=Y89", fill=(235, 242, 255))

    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        ox, oy = c * cw, header + r * ch
        tile = Image.new("RGBA", (cw, ch), (236, 238, 242, 255))
        tdr = ImageDraw.Draw(tile)
        tdr.line([(0, 208 * scale), (cw, 208 * scale)], fill=(60, 185, 95, 255), width=2)
        tdr.line([(0, 89 * scale),  (cw, 89 * scale)],  fill=(235, 110, 165, 255), width=1)
        tdr.line([(120 * scale, 0), (120 * scale, ch)], fill=(205, 210, 220, 255), width=1)
        up = fr.resize((cw, ch), Image.NEAREST)
        tile.alpha_composite(up)
        tdr.rectangle([0, 0, cw - 1, ch - 1], outline=(190, 196, 208, 255), width=1)
        tdr.text((8, 6), f"f{i+1:02d}", fill=(32, 36, 52, 255))
        grid.paste(tile.convert("RGB"), (ox, oy))

    audit_p = ARTIFACT_DIR / f"ol_43head_atk2_3d_{vname}_audit_v5.png"
    grid.save(audit_p)
    print(f"SAVED {audit_p.name}")

    # 1b. 4x Close-up QA Strip of key combat poses (f04, f06, f08, f09, f11, f13, f14) on RIGHT view!
    if vname == "right":
        qa_idxs = [3, 5, 7, 8, 10, 12, 13]  # 0-based -> f04, f06, f08, f09, f11, f13, f14
        crop_box = (40, 82, 236, 214)       # 196x132 tight character+handle+legs crop
        zw, zh = (crop_box[2] - crop_box[0]) * 3, (crop_box[3] - crop_box[1]) * 3
        strip = Image.new("RGB", (zw * len(qa_idxs), 30 + zh), (236, 238, 242))
        sdr = ImageDraw.Draw(strip)
        sdr.rectangle([0, 0, strip.width, 30], fill=(24, 26, 38))
        sdr.text((10, 8), "ATK2 v3 3x CLOSE-UP QA (ARMS / CHIN / LUSH HAIR / DEDICATED COMBAT LEGS & FLAT STILETTOS)", fill=(235, 242, 255))
        for k, idx in enumerate(qa_idxs):
            sub = frames[idx].crop(crop_box).resize((zw, zh), Image.NEAREST)
            tile = Image.new("RGBA", (zw, zh), (236, 238, 242, 255))
            tdr = ImageDraw.Draw(tile)
            fy_local = (208 - crop_box[1]) * 3
            tdr.line([(0, fy_local), (zw, fy_local)], fill=(60, 185, 95, 255), width=2)
            tile.alpha_composite(sub)
            tdr.rectangle([0, 0, zw - 1, zh - 1], outline=(185, 192, 204, 255), width=1)
            tdr.text((8, 6), f"f{idx+1:02d}", fill=(24, 28, 44, 255))
            strip.paste(tile.convert("RGB"), (k * zw, 30))
        qa_p = ARTIFACT_DIR / "ol_43head_atk2_3d_closeup_qa_v5.png"
        strip.save(qa_p)
        print(f"SAVED {qa_p.name}")

        # 1c. 6x Extreme Leg & Purple Stiletto Close-Up QA (matches user zoom level!)
        leg_idxs = [3, 5, 8, 13, 16]  # f04, f06, f09, f14, f17
        lbox = (58, 146, 164, 214)    # 106x68 tight leg+stiletto crop
        lw, lh = (lbox[2] - lbox[0]) * 5, (lbox[3] - lbox[1]) * 5
        lstrip = Image.new("RGB", (lw * len(leg_idxs), 30 + lh), (236, 238, 242))
        lsdr = ImageDraw.Draw(lstrip)
        lsdr.rectangle([0, 0, lstrip.width, 30], fill=(24, 26, 38))
        lsdr.text((10, 8), "ATK2 v5 5x EXTREME LEG & PURPLE STILETTO QA (REAL HAND-PAINTED OL_43Head_Leg_Far)", fill=(235, 242, 255))
        for k, idx in enumerate(leg_idxs):
            sub = frames[idx].crop(lbox).resize((lw, lh), Image.NEAREST)
            tile = Image.new("RGBA", (lw, lh), (236, 238, 242, 255))
            tdr = ImageDraw.Draw(tile)
            fy_l = (208 - lbox[1]) * 5
            tdr.line([(0, fy_l), (lw, fy_l)], fill=(60, 185, 95, 255), width=2)
            tile.alpha_composite(sub)
            tdr.rectangle([0, 0, lw - 1, lh - 1], outline=(185, 192, 204, 255), width=1)
            tdr.text((10, 8), f"f{idx+1:02d}", fill=(24, 28, 44, 255))
            lstrip.paste(tile.convert("RGB"), (k * lw, 30))
        lqa_p = ARTIFACT_DIR / "ol_43head_atk2_3d_legs_qa_v5.png"
        lstrip.save(lqa_p)
        print(f"SAVED {lqa_p.name}")

    # 2. 2x-zoomed 1x & Slow GIFs
    gif_frames = []
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", (cw, ch), (236, 238, 242, 255))
        bdr = ImageDraw.Draw(bg)
        bdr.line([(0, 208 * scale), (cw, 208 * scale)], fill=(60, 185, 95, 255), width=2)
        bdr.line([(0, 89 * scale),  (cw, 89 * scale)],  fill=(235, 110, 165, 255), width=1)
        bg.alpha_composite(fr.resize((cw, ch), Image.NEAREST))
        bdr.text((10, 8), f"ATK2 ({vname}) f{i+1:02d}/18", fill=(28, 32, 48, 255))
        gif_frames.append(bg.convert("P", palette=Image.ADAPTIVE, colors=255))

    p_1x   = ARTIFACT_DIR / f"ol_43head_atk2_3d_{vname}_1x_v5.gif"
    p_slow = ARTIFACT_DIR / f"ol_43head_atk2_3d_{vname}_slow_v5.gif"
    gif_frames[0].save(p_1x, save_all=True, append_images=gif_frames[1:], duration=ATK2_DURS_MS, loop=0, disposal=2)
    gif_frames[0].save(p_slow, save_all=True, append_images=gif_frames[1:], duration=[int(d * 3.0) for d in ATK2_DURS_MS], loop=0, disposal=2)
    print(f"SAVED {p_1x.name} & {p_slow.name}")


def process_atk2(vname: str):
    ART_OUT_DIR.mkdir(parents=True, exist_ok=True)
    stay_f01 = Image.open(SPRITES_OUT / f"ol_stay_armed_{vname}_240px.png").convert("RGBA").crop((0, 0, NATIVE, NATIVE))
    r_dir = WORK_DIR / "renders_4x_atk2_d1" / f"atk2_{vname}"

    frames = [stay_f01]
    min_margin_l, min_margin_r = 999, 999
    for i in range(2, 19):
        im, _ = px.pixelize_frame(r_dir / f"color_{i:02d}.png", r_dir / f"partid_{i:02d}.png")
        a = np.array(im)[..., 3] > 0
        xs = np.where(a.any(axis=0))[0]
        ys = np.where(a.any(axis=1))[0]
        ml, mr, fy = int(xs.min()), int(239 - xs.max()), int(ys.max())
        min_margin_l = min(min_margin_l, ml)
        min_margin_r = min(min_margin_r, mr)
        print(f"  [{vname} f{i:02d}] x=[{xs.min()}..{xs.max()}] margin_L={ml} margin_R={mr} floor_y={fy}")
        frames.append(im)

    assert len(frames) == 18, f"Expected 18 frames, got {len(frames)}"
    sheet = Image.new("RGBA", (NATIVE * 18, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * NATIVE, 0))

    art_out  = ART_OUT_DIR / f"OL_43Head_atk2_d1_{vname}_18f_sheet.png"
    game_out = SPRITES_OUT / f"ol_atk2_armed_{vname}_240px.png"
    sheet.save(art_out)
    sheet.save(game_out)
    print(f"SAVED {art_out.name} & {game_out.name} (18f = {sheet.width}x{sheet.height}, min_margin_L={min_margin_l}, min_margin_R={min_margin_r})")

    make_audit_and_gifs(vname, frames)


if __name__ == "__main__":
    for v in ("right", "left"):
        process_atk2(v)
