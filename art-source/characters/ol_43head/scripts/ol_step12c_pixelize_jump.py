"""
OL 4.3-Head — Step 12C (v1): Pure-Numpy 4x Pixelizer & 10f Stitcher for JUMP
Reuses verified `ol_step10c_pixelize_hurt.pixelize_frame` (obeys ALL 6 Red Lines of `OL_SPRITE_CLARITY_PIPELINE.md`).
Stitches:
  - f01: Exact D1 STAY frame 0 (`ol_stay_armed_{right,left}_240px.png`)
  - f02..f10: `renders_4x_jump_d1/jump_{right,left}` (9 rendered frames -> 10f total = 2400x240!)
Outputs:
  - `art-source/characters/ol_43head/sprites_jump/OL_43Head_jump_d1_{right,left}_10f_sheet.png` (2400x240)
  - `assets/sprites/ol_43head/ol_jump_armed_{right,left}_240px.png` (2400x240, clean in-game sheet!)
  - Artifact 2x 10f audit sheets + 3x Close-Up QA strip + Parabola 1x/slow GIFs (`_v1` uncached).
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
ART_OUT_DIR  = WORK_DIR / "sprites_jump"
ARTIFACT_DIR = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94")
NATIVE       = 240
TOTAL_FRAMES = 10

JUMP_LABELS = [
    "f01 [1f] READY",
    "f02 [6f] SQUASH",
    "f03 [7f] LAUNCH",
    "f04 [11f] RISE",
    "f05 [11->16] DECEL",
    "f06 [16f] APEX",
    "f07 [16->22] TURN",
    "f08 [22f] FALL",
    "f09 [LAND] CUSHION",
    "f10 [REC] STAND",
]
JUMP_DURS_MS = [55, 75, 65, 80, 75, 115, 75, 85, 85, 65]
# Simulated Godot world parabola altitude (in 240px-native px) for the preview GIF ONLY!
# (In-game `akiba_stage_01.gd` drives `player_body.position.y` via JUMP_VEL=7.4, GRAVITY=21.0!)
PARABOLA_LIFT_NATIVE = [0, 0, 4, 28, 48, 56, 46, 20, 0, 0]

PREVIEW_VER = "v2"


def make_audit_and_gifs(vname: str, frames: list[Image.Image]):
    cols, rows = 5, 2
    scale = 2
    cw, ch = NATIVE * scale, NATIVE * scale
    header = 34
    grid = Image.new("RGB", (cols * cw, header + rows * ch), (236, 238, 242))
    dr = ImageDraw.Draw(grid)
    dr.rectangle([0, 0, grid.width, header], fill=(24, 26, 38))
    dr.text((12, 10), f"OL 4.3-HEAD JUMP 3D {PREVIEW_VER} 240px ({vname.upper()}) | 10f | REF 1f->6f->7f->11f->16f->22f->LAND", fill=(235, 242, 255))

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
        tdr.text((8, 6), f"{JUMP_LABELS[i]} ({JUMP_DURS_MS[i]}ms)", fill=(32, 36, 52, 255))
        grid.paste(tile.convert("RGB"), (ox, oy))

    audit_p = ARTIFACT_DIR / f"ol_43head_jump_3d_{vname}_audit_{PREVIEW_VER}.png"
    grid.save(audit_p)
    print(f"SAVED {audit_p.name}")

    # Dedicated 3x Close-Up QA Strip on right view covering ALL key jump beats (f02, f03, f04, f06, f08, f09)
    if vname == "right":
        qa_idxs = [1, 2, 3, 5, 7, 8]
        crop_box = (36, 48, 216, 220)
        zw, zh = (crop_box[2] - crop_box[0]) * 3, (crop_box[3] - crop_box[1]) * 3
        strip = Image.new("RGB", (zw * len(qa_idxs), 30 + zh), (236, 238, 242))
        sdr = ImageDraw.Draw(strip)
        sdr.rectangle([0, 0, strip.width, 30], fill=(24, 26, 38))
        sdr.text((10, 8), f"JUMP 3D {PREVIEW_VER} 3x CLOSE-UP QA (f02 SQUASH | f03 LAUNCH | f04 RISE | f06 APEX | f08 FALL SWITCH | f09 LAND)", fill=(235, 242, 255))
        for k, idx in enumerate(qa_idxs):
            sub = frames[idx].crop(crop_box).resize((zw, zh), Image.NEAREST)
            tile = Image.new("RGBA", (zw, zh), (236, 238, 242, 255))
            tdr = ImageDraw.Draw(tile)
            fy_local = (208 - crop_box[1]) * 3
            tdr.line([(0, fy_local), (zw, fy_local)], fill=(60, 185, 95, 255), width=2)
            tile.alpha_composite(sub)
            tdr.rectangle([0, 0, zw - 1, zh - 1], outline=(185, 192, 204, 255), width=1)
            tdr.text((8, 6), f"{JUMP_LABELS[idx]} ({JUMP_DURS_MS[idx]}ms)", fill=(24, 28, 44, 255))
            strip.paste(tile.convert("RGB"), (k * zw, 30))
        qa_p = ARTIFACT_DIR / f"ol_43head_jump_3d_qa_{PREVIEW_VER}.png"
        strip.save(qa_p)
        print(f"SAVED {qa_p.name}")

    # Animated Parabola Preview GIF (shows exact sprite + simulated Godot world jump arc & shrinking shadow!)
    gw, gh = 480, 560
    ground_y = 496
    gif_frames = []
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", (gw, gh), (236, 238, 242, 255))
        bdr = ImageDraw.Draw(bg)
        bdr.line([(0, ground_y), (gw, ground_y)], fill=(60, 185, 95, 255), width=3)
        bdr.line([(gw // 2, 34), (gw // 2, ground_y)], fill=(205, 210, 220, 180), width=1)

        lift_px = PARABOLA_LIFT_NATIVE[i] * scale
        sh_sc = max(0.38, 1.0 - PARABOLA_LIFT_NATIVE[i] / 90.0)
        sh_rx = 52 * sh_sc
        sh_ry = 9 * sh_sc
        bdr.ellipse([gw // 2 - sh_rx, ground_y - sh_ry * 0.5, gw // 2 + sh_rx, ground_y + sh_ry * 0.7],
                    fill=(75, 78, 96, int(115 * sh_sc)))

        sp_2x = fr.resize((cw, ch), Image.NEAREST)
        # Align sprite baseline y=208*scale onto ground_y - lift_px
        paste_y = ground_y - 208 * scale - lift_px
        bg.alpha_composite(sp_2x, dest=(0, paste_y))
        bdr.rectangle([0, 0, gw, 32], fill=(24, 26, 38, 255))
        bdr.text((10, 9), f"OL JUMP 3D {PREVIEW_VER} ({vname}) | {JUMP_LABELS[i]} ({JUMP_DURS_MS[i]}ms)", fill=(235, 242, 255, 255))
        gif_frames.append(bg.convert("P", palette=Image.ADAPTIVE, colors=255))

    p_1x   = ARTIFACT_DIR / f"ol_43head_jump_3d_{vname}_1x_{PREVIEW_VER}.gif"
    p_slow = ARTIFACT_DIR / f"ol_43head_jump_3d_{vname}_slow_{PREVIEW_VER}.gif"
    gif_frames[0].save(p_1x, save_all=True, append_images=gif_frames[1:], duration=JUMP_DURS_MS, loop=0, disposal=2)
    gif_frames[0].save(p_slow, save_all=True, append_images=gif_frames[1:], duration=[int(d * 3.0) for d in JUMP_DURS_MS], loop=0, disposal=2)
    print(f"SAVED {p_1x.name} & {p_slow.name}")


def process_jump(vname: str):
    ART_OUT_DIR.mkdir(parents=True, exist_ok=True)
    stay_f01 = Image.open(SPRITES_OUT / f"ol_stay_armed_{vname}_240px.png").convert("RGBA").crop((0, 0, NATIVE, NATIVE))
    r_dir = WORK_DIR / "renders_4x_jump_d1" / f"jump_{vname}"

    frames = [stay_f01]
    min_margin_l, min_margin_r, min_margin_t = 999, 999, 999
    for i in range(2, TOTAL_FRAMES + 1):
        im, _ = px.pixelize_frame(r_dir / f"color_{i:02d}.png", r_dir / f"partid_{i:02d}.png")
        a = np.array(im)[..., 3] > 0
        xs = np.where(a.any(axis=0))[0]
        ys = np.where(a.any(axis=1))[0]
        ml, mr, mt, fy = int(xs.min()), int(239 - xs.max()), int(ys.min()), int(ys.max())
        min_margin_l = min(min_margin_l, ml)
        min_margin_r = min(min_margin_r, mr)
        min_margin_t = min(min_margin_t, mt)
        print(f"  [{vname} f{i:02d}] x=[{xs.min()}..{xs.max()}] y=[{ys.min()}..{ys.max()}] mL={ml} mR={mr} mT={mt} floor_y={fy}")
        frames.append(im)

    assert len(frames) == TOTAL_FRAMES, f"Expected {TOTAL_FRAMES} frames, got {len(frames)}"
    sheet = Image.new("RGBA", (NATIVE * TOTAL_FRAMES, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * NATIVE, 0))

    art_out  = ART_OUT_DIR / f"OL_43Head_jump_d1_{vname}_10f_sheet.png"
    game_out = SPRITES_OUT / f"ol_jump_armed_{vname}_240px.png"
    sheet.save(art_out)
    sheet.save(game_out)
    print(f"SAVED {art_out.name} & {game_out.name} (10f = {sheet.width}x{sheet.height}, mL={min_margin_l}, mR={min_margin_r}, mT={min_margin_t})")

    make_audit_and_gifs(vname, frames)


if __name__ == "__main__":
    for v in ("right", "left"):
        process_jump(v)
