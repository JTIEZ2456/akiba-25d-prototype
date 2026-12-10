"""
OL 4.3-Head — Step 2A Arm Mesh Repair (`Arm_Near` & `Arm_Far`):
Fixes the root cause of broken/detached arms across MOVE, STAY, and RUN:
  1. `Arm_Near_mask.png` had 3 disconnected components (a cutout gap across the black coat armband
     plus a floating stray speck) -> caused the red scissor blade to poke through the arm gap when bent!
  2. `Arm_Far_mask.png` had its upper shoulder/bicep bitten out by hair occlusion -> caused `Arm_Far`
     to detach from the shoulder whenever swinging backward/downward in MOVE!
Bridges both masks into solid, continuous 1-component sleeves, paints crisp matching white-coat shading
+ black armband strap across the bridge, mirrors cleanly right -> left, and re-carves watertight 3D OBJs.
"""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

WORK = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")

spec = importlib.util.spec_from_file_location("carve", str(WORK / "scripts" / "ol_step2a_carve_meshes.py"))
carve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(carve)


def draw_thick_capsule(mask_bool, p0, p1, r0, r1):
    h, w = mask_bool.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    l2 = dx * dx + dy * dy
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / max(1e-6, l2), 0.0, 1.0)
    px = x0 + t * dx
    py = y0 + t * dy
    r = r0 + t * (r1 - r0)
    return mask_bool | (((xx - px) ** 2 + (yy - py) ** 2) <= (r * r))


def keep_largest(m):
    lbl, n = ndimage.label(m)
    if n <= 1:
        return m
    sizes = ndimage.sum(m, lbl, range(1, n + 1))
    return lbl == (int(np.argmax(sizes)) + 1)


def paint_sleeve_bridge_and_band(tex_rgb, old_mask, new_mask, p_sh, p_el, band_t=0.46, band_half_w=10.5):
    out = tex_rgb.copy()
    added = new_mask & (~old_mask)
    h, w = new_mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x0, y0 = p_sh
    x1, y1 = p_el
    dx, dy = x1 - x0, y1 - y0
    length = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    if ny < 0:
        nx, ny = -nx, -ny

    s = (xx - x0) * ux + (yy - y0) * uy
    d_perp = (xx - x0) * nx + (yy - y0) * ny

    lit_t = np.clip((d_perp + 18.0) / 36.0, 0.0, 1.0)
    base_r = np.where(lit_t < 0.48, 240, np.where(lit_t < 0.78, 212, 168))
    base_g = np.where(lit_t < 0.48, 242, np.where(lit_t < 0.78, 214, 168))
    base_b = np.where(lit_t < 0.48, 250, np.where(lit_t < 0.78, 232, 198))
    out[added, 0] = base_r[added]
    out[added, 1] = base_g[added]
    out[added, 2] = base_b[added]

    s_band = band_t * length
    in_band = new_mask & (np.abs(s - s_band) <= band_half_w)
    b_lit = lit_t < 0.35
    out[in_band & b_lit] = [66, 58, 86]
    out[in_band & (~b_lit)] = [34, 30, 48]

    _, idx = ndimage.distance_transform_edt(~new_mask, return_indices=True)
    out[~new_mask] = out[idx[0][~new_mask], idx[1][~new_mask]]
    return out


def count_obj_components(obj_path):
    vs = []
    adj = {}
    with open(obj_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                idx = len(vs)
                vs.append(1)
                adj[idx] = []
            elif line.startswith("f "):
                fvs = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:]]
                for i in range(len(fvs)):
                    a, b = fvs[i], fvs[(i + 1) % len(fvs)]
                    adj[a].append(b)
                    adj[b].append(a)
    vis = set()
    nc = 0
    for i in range(len(vs)):
        if i in vis:
            continue
        nc += 1
        q = [i]
        vis.add(i)
        while q:
            u = q.pop()
            for w in adj[u]:
                if w not in vis:
                    vis.add(w)
                    q.append(w)
    return len(vs), nc


def main():
    p_r = WORK / "parts" / "right"
    p_l = WORK / "parts" / "left"

    specs = [
        ("Arm_Near", (346.0, 308.0), (294.0, 396.0), 25.0, 24.0, 0.46),
        ("Arm_Far",  (496.0, 310.0), (548.0, 396.0), 25.0, 24.0, 0.46),
    ]

    for name, p_sh, p_el, r_sh, r_el, band_t in specs:
        m_path_r = p_r / f"{name}_mask.png"
        t_path_r = p_r / f"{name}_tex_3d_band.png"
        old_m = np.array(Image.open(m_path_r).convert("L")) > 128
        old_t = np.array(Image.open(t_path_r).convert("RGB"))

        lbl, n = ndimage.label(old_m)
        clean_m = np.zeros_like(old_m)
        for i in range(1, n + 1):
            c = (lbl == i)
            if c.sum() >= 400:
                clean_m |= c

        new_m = draw_thick_capsule(clean_m, p_sh, p_el, r_sh, r_el)
        new_m = ndimage.binary_closing(new_m, iterations=4)
        new_m = keep_largest(new_m)

        new_t = paint_sleeve_bridge_and_band(old_t, clean_m, new_m, p_sh, p_el, band_t=band_t)

        Image.fromarray(new_m.astype(np.uint8) * 255).save(m_path_r)
        Image.fromarray(new_t).save(t_path_r)
        Image.fromarray(np.fliplr(new_m).astype(np.uint8) * 255).save(p_l / f"{name}_mask.png")
        Image.fromarray(np.fliplr(new_t)).save(p_l / f"{name}_tex_3d_band.png")

        y_c, half_t, d_pow, r_norm, step = carve.PART_DEPTH_SPEC[name]
        for vname, m_use in [("right", new_m), ("left", np.fliplr(new_m))]:
            out_obj = WORK / "meshes" / vname / f"OL_43Head_{name}.obj"
            carve.build_watertight_3d_obj(
                m_use, y_c, half_t, d_pow, r_norm, step, out_obj,
                carve.S, carve.px_to_world, separate_sidewall_mat=False,
            )
            nv, nc = count_obj_components(out_obj)
            print(f"RECARVED {vname}/{name}: verts={nv}, connected_components={nc}")
            assert nc == 1, f"{vname}/{name} still has {nc} components!"

    out = Image.new("RGB", (480, 260), (234, 236, 239))
    for idx, (name, x0, y0) in enumerate([("Arm_Near", 210, 270), ("Arm_Far", 460, 270)]):
        m = np.array(Image.open(p_r / f"{name}_mask.png").convert("L"))[y0:y0 + 260, x0:x0 + 240]
        t = np.array(Image.open(p_r / f"{name}_tex_3d_band.png").convert("RGB"))[y0:y0 + 260, x0:x0 + 240]
        vis = np.where(m[..., None] > 128, t, (t.astype(float) * 0.25 + np.array([234, 236, 239]) * 0.75).astype(np.uint8))
        out.paste(Image.fromarray(vis), (idx * 240, 0))
    out.save(ART / "diag_arm_masks_repaired.jpg", quality=92)
    print("SAVED diag_arm_masks_repaired.jpg")


if __name__ == "__main__":
    main()
