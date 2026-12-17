"""
OL 4.3-Head — Step 11C (v6): Pure-Numpy 4x Pixelizer & 21f Stitcher for ATK2 (70-deg Wide Jaw + Hitstop Holds!)
Reuses verified `ol_step10c_pixelize_hurt.pixelize_frame` (obeys ALL 6 Red Lines of `OL_SPRITE_CLARITY_PIPELINE.md`).
Stitches:
  - f01: Exact D1 STAY frame 0 (`ol_stay_armed_{right,left}_240px.png`)
  - f02..f21: `renders_4x_atk2_d1/atk2_{right,left}` (20 rendered frames -> 21f total = 5040x240!)
Outputs:
  - `art-source/characters/ol_43head/sprites_atk2/OL_43Head_atk2_d1_{right,left}_21f_sheet.png` (5040x240)
  - `assets/sprites/ol_43head/ol_atk2_armed_{right,left}_240px.png` (5040x240, clean in-game sheet!)
  - Artifact 2x audit sheets + Stage 2 close-up QA + 1x / slow GIFs (`_v6` uncached filenames).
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
TOTAL_FRAMES = 21

# Real gameplay beat durations (ms) — Stage 2 has dramatic 70d anticipation hold (f08-f09) + meaty hitstop crunch (f10-f13)!
ATK2_DURS_MS = [
    45, 55, 50, 85, 65, 55,                   # H1 (f01..f06): Horizontal sweep
    55, 85, 105, 60, 95, 95, 65, 50, 55,      # H2 (f07..f15): 54d->68d->70d HOLD -> KA-CHAK! + 2-frame CRUNCH HITSTOP!
    65, 95, 85, 60, 55, 55,                   # H3 (f16..f21): Fencing chamber -> Piston thrust
]


def make_audit_and_gifs(vname: str, frames: list[Image.Image]):
    cols, rows = 7, 3
    scale = 2
    cw, ch = NATIVE * scale, NATIVE * scale
    header = 34
    grid = Image.new("RGB", (cols * cw, header + rows * ch), (236, 238, 242))
    dr = ImageDraw.Draw(grid)
    dr.rectangle([0, 0, grid.width, header], fill=(24, 26, 38))
    dr.text((12, 10), f"OL 4.3-HEAD ATK2 v8 POWER-DYNAMICS 240px ({vname.upper()}) | 21f | DEEP LUNGE + HIGH-LOW STOMP + BACK-WING THRUST", fill=(235, 242, 255))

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
        tdr.text((8, 6), f"f{i+1:02d} ({ATK2_DURS_MS[i]}ms)", fill=(32, 36, 52, 255))
        grid.paste(tile.convert("RGB"), (ox, oy))

    audit_p = ARTIFACT_DIR / f"ol_43head_atk2_3d_{vname}_audit_v8.png"
    grid.save(audit_p)
    print(f"SAVED {audit_p.name}")

    # Dedicated 3x Close-Up QA Strip across ALL 3 Power-Dynamics Stages (f04 H1 Lunge, f09 H2 Tall Coil, f10-f11 H2 Vertical Slam, f17 H3 Wing Thrust)!
    if vname == "right":
        qa_idxs = [2, 3, 4, 8, 9, 10, 16]  # f03, f04, f05, f09, f10, f11, f17
        crop_box = (30, 62, 238, 214)
        zw, zh = (crop_box[2] - crop_box[0]) * 3, (crop_box[3] - crop_box[1]) * 3
        strip = Image.new("RGB", (zw * len(qa_idxs), 30 + zh), (236, 238, 242))
        sdr = ImageDraw.Draw(strip)
        sdr.rectangle([0, 0, strip.width, 30], fill=(24, 26, 38))
        sdr.text((10, 8), "ATK2 v8 POWER-DYNAMICS 3x QA (f03-05 H1 DEEP SWEEP+OVERSHOOT | f09 TALL COIL -> f10-11 SLAM STOMP | f17 WING THRUST!)", fill=(235, 242, 255))
        for k, idx in enumerate(qa_idxs):
            sub = frames[idx].crop(crop_box).resize((zw, zh), Image.NEAREST)
            tile = Image.new("RGBA", (zw, zh), (236, 238, 242, 255))
            tdr = ImageDraw.Draw(tile)
            fy_local = (208 - crop_box[1]) * 3
            tdr.line([(0, fy_local), (zw, fy_local)], fill=(60, 185, 95, 255), width=2)
            tile.alpha_composite(sub)
            tdr.rectangle([0, 0, zw - 1, zh - 1], outline=(185, 192, 204, 255), width=1)
            tdr.text((8, 6), f"f{idx+1:02d} ({ATK2_DURS_MS[idx]}ms)", fill=(24, 28, 44, 255))
            strip.paste(tile.convert("RGB"), (k * zw, 30))
        qa_p = ARTIFACT_DIR / "ol_43head_atk2_power_qa_v8.png"
        strip.save(qa_p)
        print(f"SAVED {qa_p.name}")

    gif_frames = []
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", (cw, ch), (236, 238, 242, 255))
        bdr = ImageDraw.Draw(bg)
        bdr.line([(0, 208 * scale), (cw, 208 * scale)], fill=(60, 185, 95, 255), width=2)
        bdr.line([(0, 89 * scale),  (cw, 89 * scale)],  fill=(235, 110, 165, 255), width=1)
        bg.alpha_composite(fr.resize((cw, ch), Image.NEAREST))
        bdr.text((10, 8), f"ATK2 v8 POWER ({vname}) f{i+1:02d}/21 ({ATK2_DURS_MS[i]}ms)", fill=(28, 32, 48, 255))
        gif_frames.append(bg.convert("P", palette=Image.ADAPTIVE, colors=255))

    p_1x   = ARTIFACT_DIR / f"ol_43head_atk2_3d_{vname}_1x_v8.gif"
    p_slow = ARTIFACT_DIR / f"ol_43head_atk2_3d_{vname}_slow_v8.gif"
    gif_frames[0].save(p_1x, save_all=True, append_images=gif_frames[1:], duration=ATK2_DURS_MS, loop=0, disposal=2)
    gif_frames[0].save(p_slow, save_all=True, append_images=gif_frames[1:], duration=[int(d * 3.0) for d in ATK2_DURS_MS], loop=0, disposal=2)
    print(f"SAVED {p_1x.name} & {p_slow.name}")


def process_atk2(vname: str):
    ART_OUT_DIR.mkdir(parents=True, exist_ok=True)
    stay_f01 = Image.open(SPRITES_OUT / f"ol_stay_armed_{vname}_240px.png").convert("RGBA").crop((0, 0, NATIVE, NATIVE))
    r_dir = WORK_DIR / "renders_4x_atk2_d1" / f"atk2_{vname}"

    frames = [stay_f01]
    min_margin_l, min_margin_r = 999, 999
    for i in range(2, TOTAL_FRAMES + 1):
        im, _ = px.pixelize_frame(r_dir / f"color_{i:02d}.png", r_dir / f"partid_{i:02d}.png")
        a = np.array(im)[..., 3] > 0
        xs = np.where(a.any(axis=0))[0]
        ys = np.where(a.any(axis=1))[0]
        ml, mr, fy = int(xs.min()), int(239 - xs.max()), int(ys.max())
        min_margin_l = min(min_margin_l, ml)
        min_margin_r = min(min_margin_r, mr)
        print(f"  [{vname} f{i:02d}] x=[{xs.min()}..{xs.max()}] margin_L={ml} margin_R={mr} floor_y={fy}")
        frames.append(im)

    assert len(frames) == TOTAL_FRAMES, f"Expected {TOTAL_FRAMES} frames, got {len(frames)}"
    sheet = Image.new("RGBA", (NATIVE * TOTAL_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * NATIVE, 0))

    art_out  = ART_OUT_DIR / f"OL_43Head_atk2_d1_{vname}_21f_sheet.png"
    game_out = SPRITES_OUT / f"ol_atk2_armed_{vname}_240px.png"
    sheet.save(art_out)
    sheet.save(game_out)
    print(f"SAVED {art_out.name} & {game_out.name} (21f = {sheet.width}x{sheet.height}, min_margin_L={min_margin_l}, min_margin_R={min_margin_r})")

    make_audit_and_gifs(vname, frames)


if __name__ == "__main__":
    for v in ("right", "left"):
        process_atk2(v)
