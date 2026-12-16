"""
OL 4.3-Head — Step 10F: Pure-Numpy 4x Pixelizer & 19f Stitcher for ATK1 D1 Slender Sci-Fi Scissors
Stitches:
  - f01: Exact D1 STAY frame 0 (`ol_stay_armed_{right,left}_240px.png`)
  - f02..f08: `renders_4x_atk1_d1/atk1_{right,left}` (7 windup frames)
  - f09..f19: `renders_4x_atk1_slash_d1/slash_{right,left}` f02..f12 (11 slash frames, clean NO baked slivers!)
Outputs:
  - `art-source/characters/ol_43head/sprites_atk1/OL_43Head_atk1_d1_{right,left}_19f_sheet.png` (4560x240)
  - `assets/sprites/ol_43head/ol_atk1_armed_{right,left}_240px.png` (4560x240, clean in-game sheet!)
"""
import sys
from pathlib import Path
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ol_step10c_pixelize_hurt as px

WORK_DIR    = SCRIPT_DIR.parent
REPO_ROOT   = WORK_DIR.parent.parent.parent
SPRITES_OUT = REPO_ROOT / "assets" / "sprites" / "ol_43head"
NATIVE      = 240


def process_atk1_d1(vname: str):
    stay_f01 = Image.open(SPRITES_OUT / f"ol_stay_armed_{vname}_240px.png").convert("RGBA").crop((0, 0, NATIVE, NATIVE))
    w_dir = WORK_DIR / "renders_4x_atk1_d1" / f"atk1_{vname}"
    s_dir = WORK_DIR / "renders_4x_atk1_slash_d1" / f"slash_{vname}"

    frames = [stay_f01]
    # Windup f02..f08 (7 frames)
    for i in range(2, 9):
        im, _ = px.pixelize_frame(w_dir / f"color_{i:02d}.png", w_dir / f"partid_{i:02d}.png")
        frames.append(im)
    # Slash f02..f12 (11 frames -> total 1 + 7 + 11 = 19 frames!)
    for i in range(2, 13):
        im, _ = px.pixelize_frame(s_dir / f"color_{i:02d}.png", s_dir / f"partid_{i:02d}.png")
        frames.append(im)

    assert len(frames) == 19, f"Expected 19 frames, got {len(frames)}"
    sheet = Image.new("RGBA", (NATIVE * 19, NATIVE), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * NATIVE, 0))

    art_out = WORK_DIR / "sprites_atk1" / f"OL_43Head_atk1_d1_{vname}_19f_sheet.png"
    game_out = SPRITES_OUT / f"ol_atk1_armed_{vname}_240px.png"
    sheet.save(art_out)
    sheet.save(game_out)
    print(f"SAVED {art_out.name} & {game_out.name} (19f = {sheet.width}x{sheet.height})")


if __name__ == "__main__":
    for v in ("right", "left"):
        process_atk1_d1(v)
