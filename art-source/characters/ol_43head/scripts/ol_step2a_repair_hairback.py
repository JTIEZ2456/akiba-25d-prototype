"""
OL 4.3-Head — Step 2A HairBack Mask & Mesh Cleanup:
Fixes the weird jagged protrusions & lumps seen when HairBack flares in MOVE/STAY:
  - Original `HairBack_mask.png` had 12 fragmented pieces (10 floating stray specks/shards +
    sawtooth edges + an inward-pointing dark coat-shadow hook under the left strand + a vertical
    split crack in the right strand).
  - Keeps ONLY the 2 main left/right back-hair curtains, removes the leaked inner coat-shadow
    hook under the left curtain, closes internal cracks, applies smooth SDF contour rounding so
    both hair curtains taper cleanly like silky anime hair, mirrors right -> left, and re-carves
    `OL_43Head_HairBack.obj` for both views!
"""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

WORK = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")

spec = importlib.util.spec_from_file_location("carve", str(WORK / "scripts" / "ol_step2a_carve_meshes.py"))
carve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(carve)


def clean_hairback_mask_and_tex(mask_bool, tex_rgb):
    h, w = mask_bool.shape
    yy, xx = np.mgrid[0:h, 0:w]

    # 1. Drop ALL stray fragments (< 2000 px), keeping only the 2 main left & right hair curtains
    lbl, n = ndimage.label(mask_bool)
    main_m = np.zeros_like(mask_bool)
    for i in range(1, n + 1):
        c = (lbl == i)
        if c.sum() >= 2000:
            main_m |= c

    # 2. Trim the leaked dark inner coat-shadow hook jutting inward at bottom-right of the left strand
    #    (In 840px canvas: left strand runs diagonally down-left from (310,245) to (255,380);
    #     the weird inward hook juts horizontally right into x=300..360, y=335..390!)
    hook_kill = (xx >= 298) & (xx <= 380) & (yy >= 332) & (yy <= 400)
    main_m &= (~hook_kill)

    # 3. Also trim any isolated skinny trailing vertical whisker on far right edge (x > 556, y > 350)
    main_m &= ~((xx >= 554) & (yy >= 348))

    # 4. Morphological closing (closes internal cracks/splits inside right curtain) + opening (shaves sharp pixel teeth)
    struct5 = ndimage.generate_binary_structure(2, 2)
    m = ndimage.binary_closing(main_m, structure=struct5, iterations=5)
    m = ndimage.binary_opening(m, structure=struct5, iterations=3)

    # 5. Smooth signed-distance contour rounding (turns staircase teeth into smooth tapered anime curves!)
    d_in = ndimage.distance_transform_edt(m)
    d_out = ndimage.distance_transform_edt(~m)
    sdf = ndimage.gaussian_filter(d_in - d_out, sigma=3.2)
    m_smooth = sdf >= 0.0

    # Keep only the 2 clean main curtains
    lbl2, n2 = ndimage.label(m_smooth)
    final_m = np.zeros_like(m_smooth)
    kept = 0
    for i in range(1, n2 + 1):
        c = (lbl2 == i)
        if c.sum() >= 1500:
            final_m |= c
            kept += 1

    # 6. Cleanly bleed-pad HairBack texture from interior pixels inside final_m
    new_t = tex_rgb.copy()
    valid_tex = mask_bool & final_m
    if valid_tex.sum() > 200:
        _, idx = ndimage.distance_transform_edt(~valid_tex, return_indices=True)
        fill = ~valid_tex
        new_t[fill] = tex_rgb[idx[0][fill], idx[1][fill]]

    return final_m, new_t, kept


def main():
    p_r = WORK / "parts" / "right"
    p_l = WORK / "parts" / "left"

    old_m = np.array(Image.open(p_r / "HairBack_mask.png").convert("L")) > 128
    old_t = np.array(Image.open(p_r / "HairBack_tex_3d.png").convert("RGB"))

    new_m, new_t, kept = clean_hairback_mask_and_tex(old_m, old_t)
    print(f"CLEANED HairBack_mask: old_px={old_m.sum()} -> new_px={new_m.sum()}, clean_curtains={kept}")
    assert kept == 2, f"Expected 2 clean hair curtains, got {kept}"

    Image.fromarray(new_m.astype(np.uint8) * 255).save(p_r / "HairBack_mask.png")
    Image.fromarray(new_t).save(p_r / "HairBack_tex_3d.png")
    Image.fromarray(np.fliplr(new_m).astype(np.uint8) * 255).save(p_l / "HairBack_mask.png")
    Image.fromarray(np.fliplr(new_t)).save(p_l / "HairBack_tex_3d.png")

    y_c, half_t, d_pow, r_norm, step = carve.PART_DEPTH_SPEC["HairBack"]
    for vname, m_use in [("right", new_m), ("left", np.fliplr(new_m))]:
        out_obj = WORK / "meshes" / vname / "OL_43Head_HairBack.obj"
        carve.build_watertight_3d_obj(
            m_use, y_c, half_t, d_pow, r_norm, step, out_obj,
            carve.S, carve.px_to_world, separate_sidewall_mat=False,
        )
        print(f"RECARVED {vname}/HairBack -> {out_obj}")

    # Before vs After visual comparison of HairBack mask!
    out = Image.new("RGB", (760, 284), (234, 236, 239))
    dr = ImageDraw.Draw(out)
    for idx, (m_i, t_i, lbl) in enumerate([
        (old_m, old_t, "BEFORE: HairBack_mask (12 shards + hook)"),
        (new_m, new_t, "AFTER: Clean Smooth HairBack (2 curtains)"),
    ]):
        mc = m_i[180:440, 220:600]
        tc = t_i[180:440, 220:600]
        vis = np.where(mc[..., None], tc, (tc.astype(float) * 0.2 + np.array([234, 236, 239]) * 0.8).astype(np.uint8))
        out.paste(Image.fromarray(vis), (idx * 380, 24))
        dr.text((idx * 380 + 8, 6), lbl, fill=(25, 28, 36))
    out.save(ART / "diag_hairback_repaired.jpg", quality=92)
    print("SAVED diag_hairback_repaired.jpg")


if __name__ == "__main__":
    main()
