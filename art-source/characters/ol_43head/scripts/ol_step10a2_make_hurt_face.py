"""
OL 4.3-Head — Step 10A2 (v3): Generate Non-Destructive Strained / Wincing Hurt Face Textures
Creates `parts/{right,left}/Head_tex_3d_hurt.png` strictly from `Head_tex_3d.png` without
ever modifying the original `Head_tex_3d.png`:
  - Matches OL's FULL native anime eye scale (~7x5 native 240px pixels) with bold, unbroken 8px-thick
    `> <` wince strokes so the hero right eye (viewer's left) reads BIG, crisp, and expressive at 240px!
  - Preserves warm skin separation under bangs, soft cheek blush, cheek mole, and clenched-teeth grimace.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
WORK_DIR   = SCRIPT_DIR.parent
SCRATCH    = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94\scratch")


def paint_hurt_face_right(arr: np.ndarray) -> np.ndarray:
    """Paint BIG, bold, unbroken `> <` strained eyes + clenched-teeth grimace onto right Head_tex_3d."""
    out = arr.copy()

    # Sample exact native palette from OL's own face (right view)
    skin_base  = tuple(int(c) for c in arr[224, 424, :3])   # Warm bright face skin
    blush_col  = tuple(int(c) for c in arr[232, 392, :3])   # Native soft cheek blush
    ink_dark   = tuple(int(c) for c in arr[200, 392, :3])   # Native dark-plum eyelash ink
    mouth_shd  = tuple(int(c) for c in arr[248, 412, :3])   # Native warm dusty-brown mouth edge
    mouth_deep = (
        max(0, int(mouth_shd[0] * 0.58)),
        max(0, int(mouth_shd[1] * 0.52)),
        max(0, int(mouth_shd[2] * 0.58)),
    )
    teeth_wht  = (252, 249, 253)

    def fill_rect(x0, y0, x1, y1, rgb):
        out[y0:y1, x0:x1, :3] = rgb

    # 1. Cleanly clear BOTH open purple eyes to bright warm skin (keep clean bright strip under bangs
    #    so the enlarged `> <` strokes pop cleanly without merging into bangs; preserve cheek mole!)
    # Left eye (viewer's left = character's RIGHT eye): x=374..422, y=196..234
    fill_rect(374, 196, 422, 234, skin_base)
    # Right eye (viewer's right = character's LEFT eye): x=440..481, y=196..234
    fill_rect(440, 196, 481, 234, skin_base)

    # 2. BIG, BOLD, UNBROKEN `>` wince eye (viewer's left = character's RIGHT eye!)
    #    Matches full native anime eye footprint (45px wide x 33px tall -> ~7x5.2 native 240px px!)
    #    Each diagonal step is 8px thick with generous overlap so 240px downsampling stays 100% solid!
    #    Upper lash: sweeping firmly from outer-top (374, 198) down to squeezed inner apex (419, 215)
    fill_rect(374, 198, 391, 206, ink_dark)   # Outer-top corner
    fill_rect(386, 202, 403, 210, ink_dark)   # Upper-mid sweep
    fill_rect(397, 207, 413, 215, ink_dark)   # Inner-upper sweep
    fill_rect(406, 211, 420, 219, ink_dark)   # Crisp squeezed apex `>`
    #    Lower lash: sweeping cleanly back down-left from apex (418, 215) to outer-bottom (374, 231)
    fill_rect(397, 216, 413, 224, ink_dark)   # Inner-lower sweep
    fill_rect(386, 220, 402, 228, ink_dark)   # Lower-mid sweep
    fill_rect(374, 224, 391, 231, ink_dark)   # Outer-bottom corner

    # 3. Mirrored BIG, BOLD `<` wince eye (viewer's right = character's LEFT eye!)
    #    Spans x=442..481, y=198..231 so both eyes look equally large and expressive!
    fill_rect(466, 198, 481, 206, ink_dark)   # Outer-top corner
    fill_rect(455, 202, 471, 210, ink_dark)   # Upper-mid sweep
    fill_rect(445, 207, 461, 215, ink_dark)   # Inner-upper sweep
    fill_rect(441, 211, 454, 219, ink_dark)   # Crisp squeezed apex `<`
    fill_rect(445, 216, 461, 224, ink_dark)   # Inner-lower sweep
    fill_rect(455, 220, 471, 228, ink_dark)   # Lower-mid sweep
    fill_rect(466, 224, 481, 231, ink_dark)   # Outer-bottom corner

    # 4. Soft cheek blush tucked cleanly below the enlarged eyes (mole at x=378..384 y=238..244 untouched!)
    fill_rect(386, 232, 405, 239, blush_col)
    fill_rect(452, 232, 471, 239, blush_col)

    # 5. Crisp clenched gritting-teeth grimace (`咬牙吃力`) in native warm rose-brown palette
    fill_rect(408, 240, 444, 258, skin_base)
    fill_rect(413, 241, 439, 246, mouth_deep)  # Tense arched upper lip
    fill_rect(409, 245, 415, 254, mouth_deep)  # Pulled-down left corner
    fill_rect(437, 245, 443, 254, mouth_deep)  # Pulled-down right corner
    fill_rect(414, 252, 438, 256, mouth_shd)   # Soft lower lip edge
    fill_rect(415, 246, 437, 252, teeth_wht)   # Clean gritted-teeth bar

    return out


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    p_right = WORK_DIR / "parts" / "right" / "Head_tex_3d.png"
    im_r = Image.open(p_right).convert("RGBA")
    arr_r = np.array(im_r)
    hurt_r = paint_hurt_face_right(arr_r)
    out_r = WORK_DIR / "parts" / "right" / "Head_tex_3d_hurt.png"
    Image.fromarray(hurt_r, "RGBA").save(out_r)
    print(f"SAVED {out_r}")

    p_left = WORK_DIR / "parts" / "left" / "Head_tex_3d.png"
    im_l = Image.open(p_left).convert("RGBA")
    arr_l = np.array(im_l)
    diff_mask_r = np.any(hurt_r != arr_r, axis=2)
    hurt_r_mir = hurt_r[:, ::-1, :]
    diff_mask_l = diff_mask_r[:, ::-1]
    hurt_l = arr_l.copy()
    hurt_l[diff_mask_l] = hurt_r_mir[diff_mask_l]
    out_l = WORK_DIR / "parts" / "left" / "Head_tex_3d_hurt.png"
    Image.fromarray(hurt_l, "RGBA").save(out_l)
    print(f"SAVED {out_l}")

    cmp = Image.new("RGB", (440 * 2 + 20, 400), (235, 238, 244))
    c_orig = im_r.crop((320, 120, 540, 320)).convert("RGB").resize((440, 400), Image.Resampling.NEAREST)
    c_hurt = Image.fromarray(hurt_r, "RGBA").crop((320, 120, 540, 320)).convert("RGB").resize((440, 400), Image.Resampling.NEAREST)
    cmp.paste(c_orig, (0, 0))
    cmp.paste(c_hurt, (460, 0))
    dr = ImageDraw.Draw(cmp)
    dr.text((10, 8), "ORIGINAL STAY FACE", fill=(255, 255, 255))
    dr.text((470, 8), "v3 ENLARGED > < HURT FACE (Full Eye Scale)", fill=(255, 230, 120))
    cmp_path = SCRATCH / "head_hurt_face_compare.png"
    cmp.save(cmp_path)
    print(f"SAVED {cmp_path}")


if __name__ == "__main__":
    main()
