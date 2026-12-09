"""
OL 4.3-Head Es-Style Side-Profile Run — Step 5B: Clean Airtight Part Segmentation
Extracts 8 native pure side-profile parts from ol_43head_run_side_master_v1_1796839270705.jpg (1024x1024)
for BOTH Right-facing and mirrored Left-facing views:
  - Head_Side, HairBack_Side, Coat_Outer_Side, Coat_Under_Side,
    Torso_Side, Arm_Near_Side, Arm_Far_Side, Leg_Near_Side (+ depth-shaded Leg_Far_Side clone!)
Strictly follows SKILL.md Step 2C discipline:
  - Tight tol=9 flood-fill + keep substantial components >= 120px (preserves thin purple stiletto straps!)
  - Inward-only HairBack extension behind Head/Torso (zero extra hump behind ear!)
  - 18px dilated dark-outline stripping (luma < 96) on Coat_Outer & Coat_Under before EDT padding (zero ghost leg lines!)
  - Straight Leg_Near cloned with subtle 0.88x depth shade for Leg_Far (100% symmetric long slender legs, zero knee-unbend stretch!)
  - Exports ol_run_side_seg_qa.jpg so every single part mask & texture is visually verified before 3D carving!
"""
import json
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
SRC_IMG = ART / "ol_43head_run_side_master_v1_1796839270705.jpg"
WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\run_side")
PARTS_DIR = WORK_DIR / "parts"
for d in (PARTS_DIR / "right", PARTS_DIR / "left"):
    d.mkdir(parents=True, exist_ok=True)

S = 1024
# Exact 1:1 Head Height Scale Lock to STAY (ol_stay_A_43head.jpg):
# STAY standing height = 1.60m -> Head height = 24.0% = 0.384m (= 27.8px at 116px standing scale!)
# Side master measured Head height (y=216..394) = 178px -> PX_TO_M = 0.384 / 178.0 = 0.0021573 m/px
HEAD_H_PX = 178.0
PX_TO_M = 0.384 / HEAD_H_PX


def poly_mask(pts, shape=(S, S)):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    return np.array(im) > 128


def edt_pad(rgb, src_mask, target_mask):
    """Fill pixels inside target_mask that lack clean source pixels via nearest-neighbor EDT."""
    valid = src_mask & target_mask
    if valid.sum() < 20:
        valid = src_mask
    if valid.sum() == 0:
        return rgb.copy()
    _, idx = ndimage.distance_transform_edt(~valid, return_indices=True)
    out = rgb.copy()
    fill = target_mask & (~valid)
    out[fill] = rgb[idx[0][fill], idx[1][fill]]
    return out


def keep_clean_components(mask, min_px=120):
    lbl, n = ndimage.label(mask)
    if n <= 1:
        return mask
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    out = np.zeros_like(mask)
    mx = sizes.max()
    for i, sz in enumerate(sizes, 1):
        if sz >= min_px or sz == mx:
            out |= (lbl == i)
    return out


def main():
    rgb = np.array(Image.open(SRC_IMG).convert("RGB"))
    bg = rgb[8, 8].astype(np.float32)

    # 1) Tight tol=9 edge flood-fill (keeps thin black ankle straps & stiletto heels intact!)
    dist_bg = np.max(np.abs(rgb.astype(np.float32) - bg), axis=2)
    bg_cand = dist_bg <= 9
    lbl, _ = ndimage.label(bg_cand)
    edge_lbls = set(np.unique(lbl[0, :])) | set(np.unique(lbl[-1, :])) | set(np.unique(lbl[:, 0])) | set(np.unique(lbl[:, -1]))
    edge_lbls.discard(0)
    fg = ~np.isin(lbl, list(edge_lbls))
    fg = keep_clean_components(fg, min_px=120)

    # 2) Exact anatomical region polygons measured directly on ol_run_side_grid.jpg (1024x1024)!
    # Head (crown + bangs + side-profile face + ear + black choker, cleanly excluding trailing HairBack!)
    p_head = poly_mask([
        (655, 200), (835, 200), (835, 405), (710, 405), (665, 365), (620, 345), (620, 260)
    ])

    # HairBack (horizontal streaming dark-purple + violet hair behind head!)
    p_hair = poly_mask([
        (390, 250), (665, 250), (665, 365), (620, 365), (560, 360), (495, 390), (470, 435), (390, 435)
    ])

    # Arm_Near (back-side sleeve + clenched fist at 545, 475 — cut cleanly along sleeve seam!)
    p_arm_near = poly_mask([
        (560, 352), (625, 342), (628, 412), (568, 442), (576, 495), (512, 495), (492, 455), (475, 400), (485, 362)
    ])

    # Arm_Far (front-side sleeve + clenched fist at 815, 470!)
    p_arm_far = poly_mask([
        (705, 415), (755, 420), (848, 425), (848, 545), (715, 545), (695, 495)
    ])

    # Leg_Near (clean straight front reaching black-pantyhose leg + purple stiletto heel!)
    # Starts strictly BELOW the purple side-laced miniskirt hem (zero purple skirt pixels on leg!)
    p_leg_near = poly_mask([
        (530, 608), (618, 568), (690, 625), (790, 775), (875, 815), (875, 895), (725, 895), (635, 725), (535, 635)
    ])

    # Raw Leg_Far mask (used strictly to EXCLUDE far-leg pixels from Coat_Outer & Coat_Under!)
    p_leg_far_raw = poly_mask([
        (120, 560), (245, 560), (385, 600), (445, 550), (525, 588), (475, 645), (395, 682), (240, 650), (120, 675)
    ])

    # Coat_Outer (billowing cool-white layered outer trench coat + upper purple lining behind her back!)
    p_coat_outer = poly_mask([
        (165, 395), (485, 395), (512, 490), (455, 545), (385, 610), (265, 585), (165, 565)
    ])

    # Coat_Under (lower purple/white coat flap hanging behind hips between the two legs!)
    p_coat_under = poly_mask([
        (395, 610), (545, 585), (568, 635), (475, 735), (395, 735)
    ])

    # Assign mutually exclusive raw pixel ownership cleanly!
    m_head_raw = fg & p_head
    m_arm_near_raw = fg & p_arm_near & (~m_head_raw)
    m_arm_far_raw  = fg & p_arm_far & (~m_head_raw) & (~m_arm_near_raw)
    m_leg_near_raw = fg & p_leg_near & (~m_arm_near_raw) & (~m_arm_far_raw)
    m_leg_far_excl = fg & p_leg_far_raw & (~m_leg_near_raw)
    m_hair_raw     = fg & p_hair & (~m_head_raw) & (~m_arm_near_raw)
    m_coat_out_raw = fg & p_coat_outer & (~m_arm_near_raw) & (~m_hair_raw) & (~m_leg_far_excl)
    m_coat_und_raw = fg & p_coat_under & (~m_leg_near_raw) & (~m_leg_far_excl)
    # Torso gets everything remaining in the central shirt/tie/belt/skirt core!
    used = m_head_raw | m_hair_raw | m_arm_near_raw | m_arm_far_raw | m_leg_near_raw | m_leg_far_excl | m_coat_out_raw | m_coat_und_raw
    m_torso_raw = fg & (~used)

    # Clean tiny disconnected stray pixels on each part
    m_head_raw     = keep_clean_components(m_head_raw, 300)
    m_hair_raw     = keep_clean_components(m_hair_raw, 400)
    m_arm_near_raw = keep_clean_components(m_arm_near_raw, 300)
    m_arm_far_raw  = keep_clean_components(m_arm_far_raw, 300)
    m_leg_near_raw = keep_clean_components(m_leg_near_raw, 300)
    m_coat_out_raw = keep_clean_components(m_coat_out_raw, 300)
    m_coat_und_raw = keep_clean_components(m_coat_und_raw, 300)
    m_torso_raw    = keep_clean_components(m_torso_raw, 300)

    # 3) Clean hidden-joint extensions & 18px ghost-line stripping (SKILL.md Step 2C!)
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    all_legs_dil18 = ndimage.binary_dilation(m_leg_near_raw | m_leg_far_excl, iterations=18)

    # 3a) Head_Side: exact clean head (no distortion)
    head_mask = m_head_raw
    head_tex = edt_pad(rgb, head_mask, head_mask)

    # 3b) HairBack_Side: extend strictly INWARD behind Head ONLY (zero white shoulder bleed!)
    hair_inward = ndimage.binary_dilation(m_hair_raw, iterations=24) & m_head_raw
    hair_mask = m_hair_raw | hair_inward
    hair_tex = edt_pad(rgb, m_hair_raw, hair_mask)

    # 3c) Torso_Side: extend smoothly behind Arm_Near & Arm_Far shoulder joints + slightly under neck
    torso_ext = (ndimage.binary_dilation(m_torso_raw, iterations=28) & (m_arm_near_raw | m_arm_far_raw | m_head_raw))
    torso_mask = m_torso_raw | torso_ext
    # Exclude skin AND 8px fist-outline rim around Arm_Near so no brown fist shadow bleeds onto Torso!
    is_skin = (rgb[:, :, 0] > 175) & (rgb[:, :, 1] > 125) & ((rgb[:, :, 0].astype(int) - rgb[:, :, 2].astype(int)) >= 14)
    skin_dil = ndimage.binary_dilation(is_skin, iterations=8)
    torso_clean_src = m_torso_raw & (~skin_dil)
    torso_tex = edt_pad(rgb, torso_clean_src, torso_mask)

    # 3d) Coat_Outer_Side: extend slightly inward behind Torso/Arm_Near + STRIP 18px dark leg ghost lines!
    coat_out_ext = ndimage.binary_dilation(m_coat_out_raw, iterations=20) & (m_torso_raw | m_leg_far_excl)
    coat_out_mask = m_coat_out_raw | coat_out_ext
    coat_out_clean_src = m_coat_out_raw & (~(all_legs_dil18 & (luma < 96)))
    coat_out_tex = edt_pad(rgb, coat_out_clean_src, coat_out_mask)

    # 3e) Coat_Under_Side: extend smoothly upward behind skirt/legs + STRIP 18px dark leg ghost lines!
    coat_und_ext = ndimage.binary_dilation(m_coat_und_raw, iterations=28) & (m_torso_raw | m_leg_near_raw | m_leg_far_excl)
    coat_und_mask = m_coat_und_raw | coat_und_ext
    coat_und_clean_src = m_coat_und_raw & (~(all_legs_dil18 & (luma < 96)))
    coat_und_tex = edt_pad(rgb, coat_und_clean_src, coat_und_mask)

    # 3f) Arm_Near_Side & Arm_Far_Side: crisp sleeves + fists with slight shoulder overlap
    arm_near_mask = m_arm_near_raw
    arm_near_tex = edt_pad(rgb, arm_near_mask, arm_near_mask)

    arm_far_ext = ndimage.binary_dilation(m_arm_far_raw, iterations=14) & m_torso_raw
    arm_far_mask = m_arm_far_raw | arm_far_ext
    arm_far_tex = edt_pad(rgb, m_arm_far_raw, arm_far_mask)

    # 3g) Leg_Near_Side: rounded pantyhose hip cap inside miniskirt (100% sheer brown-grey pantyhose, ZERO purple skirt!)
    hip_cap = poly_mask([
        (512, 558), (578, 540), (620, 572), (555, 622), (512, 595)
    ])
    leg_near_mask = m_leg_near_raw | hip_cap
    # Clean pantyhose source: exclude dark/purple skirt rim at top 14px of raw leg so hip cap fills with pure tights!
    is_pantyhose = (rgb[:, :, 0].astype(int) >= rgb[:, :, 2].astype(int)) & (luma >= 42) & (luma <= 155)
    leg_clean_src = m_leg_near_raw & is_pantyhose
    leg_near_tex = edt_pad(rgb, leg_clean_src, leg_near_mask)
    # Restore crisp purple stiletto shoe pixels below y=785 verbatim!
    shoe_zone = m_leg_near_raw & (np.arange(S)[:, None] >= 780)
    leg_near_tex[shoe_zone] = rgb[shoe_zone]

    # 3h) Leg_Far_Side: EXACT straight clone of Leg_Near_Side with subtle 0.88x depth shade (zero knee-unbend warp!)
    leg_far_mask = leg_near_mask.copy()
    leg_far_tex = np.clip(leg_near_tex.astype(np.float32) * 0.88, 0, 255).astype(np.uint8)

    parts = {
        "Head_Side":       (head_mask, head_tex),
        "HairBack_Side":   (hair_mask, hair_tex),
        "Coat_Outer_Side": (coat_out_mask, coat_out_tex),
        "Coat_Under_Side": (coat_und_mask, coat_und_tex),
        "Torso_Side":      (torso_mask, torso_tex),
        "Arm_Near_Side":   (arm_near_mask, arm_near_tex),
        "Arm_Far_Side":    (arm_far_mask, arm_far_tex),
        "Leg_Near_Side":   (leg_near_mask, leg_near_tex),
        "Leg_Far_Side":    (leg_far_mask, leg_far_tex),
    }

    # Save BOTH Right and mirrored Left masks & textures!
    for vname in ("right", "left"):
        flip = (vname == "left")
        for pname, (pmask, ptex) in parts.items():
            m_out = np.fliplr(pmask) if flip else pmask
            t_out = np.fliplr(ptex) if flip else ptex
            Image.fromarray((m_out.astype(np.uint8) * 255), mode="L").save(PARTS_DIR / vname / f"{pname}_mask.png")
            Image.fromarray(t_out, mode="RGB").save(PARTS_DIR / vname / f"{pname}_tex.png")

    # Save metadata JSON for Step 5C (3D carving) & Step 5D (Blender rig)
    meta = {
        "canvas": S,
        "head_h_px": HEAD_H_PX,
        "px_to_m": PX_TO_M,
        "origin_px": [580.0, 860.0],  # Reference center X and floor baseline Y
        "parts": list(parts.keys()),
    }
    with open(WORK_DIR / "run_side_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    # Build bright #EAECEF segmentation QA verification grid (3x3)!
    CW = 320
    qa = Image.new("RGB", (CW * 3, CW * 3 + 36), (234, 236, 239))
    qd = ImageDraw.Draw(qa)
    qd.text((12, 10), "OL SIDE-PROFILE RUN SEGMENTATION QA (9 Airtight Parts | Tight tol=9 + 18px Coat Ghost-Line Strip)", fill=(24, 26, 38))
    for i, (pname, (pmask, ptex)) in enumerate(parts.items()):
        r, c = divmod(i, 3)
        cell_arr = np.full((S, S, 3), [234, 236, 239], dtype=np.uint8)
        cell_arr[pmask] = ptex[pmask]
        cell = Image.fromarray(cell_arr).resize((CW, CW), Image.Resampling.LANCZOS)
        qa.paste(cell, (c * CW, 36 + r * CW))
        qd.rectangle([c * CW, 36 + r * CW, (c + 1) * CW - 1, 36 + (r + 1) * CW - 1], outline=(186, 192, 206))
        qd.text((c * CW + 8, 36 + r * CW + 6), f"{pname} ({int(pmask.sum())} px)", fill=(24, 26, 38))

    qa_out = WORK_DIR / "ol_run_side_seg_qa.jpg"
    qa.save(qa_out, quality=92, subsampling=0)
    print(f"SEG_SIDE_OK: {qa_out} ({qa_out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
