"""
OL 4.3-Head Mode B — Step 2A:
Carves true 3D rounded volumetric meshes (OBJ + UV) for:
- All 10 OL 4.3-head body parts (for BOTH Right and Left views) with sub-pixel SDF contour snapping
  and outer-rim outline stripping on rotating limbs.
- Both articulated S1 (0.95x = 1.52m) Industrial Asymmetrical Giant Scissors blades
  (Scissor_Blade_C & Scissor_Blade_D), each centered at exact local pivot (0, 0, 0) with
  separate Front/Back face material (usemtl tex) and metallic gunmetal 3D bevel sidewall (usemtl side)!
"""
import os
import json
import numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage

WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
PARTS_DIR = WORK_DIR / "parts"
SCISSORS_DIR = WORK_DIR / "scissors"
MESH_DIR = WORK_DIR / "meshes"
for d in (MESH_DIR / "right", MESH_DIR / "left", MESH_DIR / "scissors"):
    d.mkdir(parents=True, exist_ok=True)

with open(WORK_DIR / "ol_meta.json", "r", encoding="utf-8") as f:
    META = json.load(f)

S = META["char_canvas"]          # 840
PX_TO_M = META["char_px_to_m"]   # 1.60 / 732
FOOT_Y_PX = float(META["char_foot_y_px"])  # 810.0
CENTER_X_PX = S / 2.0

# Compact true-3D anatomical depth placement (meters; -Y = near camera, +Y = far from camera)
# CRITICAL: BOTH Coat_L (+0.095) and Coat_R (+0.115) sit strictly BEHIND BOTH Leg_Near (-0.010) and Leg_Far (+0.035)
# so swaying coat tails NEVER sweep across or pull the thigh outlines!
PART_DEPTH_SPEC = {
    "HairBack":       ( 0.215, 0.032, 0.55, 34.0, 4),
    "Coat_InnerBack": ( 0.145, 0.026, 0.55, 34.0, 4),
    "Coat_R":         ( 0.115, 0.030, 0.52, 26.0, 4),
    "Coat_L":         ( 0.095, 0.030, 0.52, 26.0, 4),
    "Arm_Far":        ( 0.075, 0.042, 0.50, 22.0, 4),
    "Leg_Far":        ( 0.035, 0.048, 0.50, 24.0, 4),
    "Leg_Near":       (-0.010, 0.048, 0.50, 24.0, 4),
    "Torso":          (-0.055, 0.068, 0.52, 42.0, 4),
    "Arm_Near":       (-0.110, 0.044, 0.50, 22.0, 4),
    "Hand_Open_Near": (-0.108, 0.030, 0.50, 14.0, 4),
    "Head":           (-0.150, 0.078, 0.50, 56.0, 4),
}


def px_to_world(x_px, y_px, y_world):
    wx = (x_px - CENTER_X_PX) * PX_TO_M
    wz = (FOOT_Y_PX - y_px) * PX_TO_M
    return wx, y_world, wz


def clean_outer_outline_from_tex(tex_rgb, mask_bool, pname):
    if pname in ("Head",):
        return tex_rgb
    eroded = ndimage.binary_erosion(mask_bool, iterations=4)
    if eroded.sum() < 120:
        return tex_rgb
    rim = mask_bool & (~eroded)
    luma = 0.299 * tex_rgb[:, :, 0] + 0.587 * tex_rgb[:, :, 1] + 0.114 * tex_rgb[:, :, 2]
    clean_src = eroded
    _, idx = ndimage.distance_transform_edt(~clean_src, return_indices=True)
    padded = tex_rgb[idx[0], idx[1]]
    out = tex_rgb.copy()
    replace_mask = (~clean_src) | (rim & (luma < 56))
    out[replace_mask] = padded[replace_mask]
    return out


def build_watertight_3d_obj(mask_bool, y_center, max_half_thick, dome_pow, rad_norm, step, out_obj_path,
                            canvas_size, to_world_fn, separate_sidewall_mat=False):
    d_in = ndimage.distance_transform_edt(mask_bool)
    d_out = ndimage.distance_transform_edt(~mask_bool)
    sdf = d_in - d_out
    sdf_smooth = ndimage.gaussian_filter(sdf, sigma=0.7)

    ys, xs = np.where(mask_bool)
    x0 = max(0, int(xs.min()) - step)
    x1 = min(canvas_size - 1, int(xs.max()) + step)
    y0 = max(0, int(ys.min()) - step)
    y1 = min(canvas_size - 1, int(ys.max()) + step)

    gx = np.arange(x0, x1 + 1, step, dtype=np.float64)
    gy = np.arange(y0, y1 + 1, step, dtype=np.float64)
    nx, ny = len(gx), len(gy)

    cell_cx = np.clip(np.round(0.5 * (gx[:-1] + gx[1:])).astype(int), 0, canvas_size - 1)
    cell_cy = np.clip(np.round(0.5 * (gy[:-1] + gy[1:])).astype(int), 0, canvas_size - 1)
    cell_in = sdf_smooth[np.ix_(cell_cy, cell_cx)] >= 0.0

    cl, cn = ndimage.label(cell_in)
    if cn > 1:
        csizes = ndimage.sum(cell_in, cl, range(1, cn + 1))
        clean_cell = np.zeros_like(cell_in)
        for i, sz in enumerate(csizes, 1):
            if sz >= 4 or sz == csizes.max():
                clean_cell |= (cl == i)
        cell_in = clean_cell

    node_used = np.zeros((ny, nx), dtype=bool)
    node_interior = np.zeros((ny, nx), dtype=bool)
    for j in range(ny - 1):
        for i in range(nx - 1):
            if cell_in[j, i]:
                node_used[j:j+2, i:i+2] = True
    for j in range(1, ny - 1):
        for i in range(1, nx - 1):
            if cell_in[j-1, i-1] and cell_in[j-1, i] and cell_in[j, i-1] and cell_in[j, i]:
                node_interior[j, i] = True
    node_boundary = node_used & (~node_interior)

    grad_y, grad_x = np.gradient(sdf_smooth)
    node_x = np.broadcast_to(gx[None, :], (ny, nx)).copy()
    node_y = np.broadcast_to(gy[:, None], (ny, nx)).copy()

    def sample_bilin(field, px, py):
        px_c = np.clip(px, 0.0, canvas_size - 1.001)
        py_c = np.clip(py, 0.0, canvas_size - 1.001)
        ix, iy = int(px_c), int(py_c)
        fx, fy = px_c - ix, py_c - iy
        return (
            field[iy, ix] * (1 - fx) * (1 - fy)
            + field[iy, ix + 1] * fx * (1 - fy)
            + field[iy + 1, ix] * (1 - fx) * fy
            + field[iy + 1, ix + 1] * fx * fy
        )

    for j in range(ny):
        for i in range(nx):
            if node_boundary[j, i]:
                px, py = node_x[j, i], node_y[j, i]
                for _ in range(4):
                    val = sample_bilin(sdf_smooth, px, py)
                    gx_v = sample_bilin(grad_x, px, py)
                    gy_v = sample_bilin(grad_y, px, py)
                    gn2 = gx_v * gx_v + gy_v * gy_v
                    if gn2 < 1e-6:
                        break
                    dx, dy = -val * gx_v / gn2, -val * gy_v / gn2
                    mag = (dx * dx + dy * dy) ** 0.5
                    max_s = step * 0.48
                    if mag > max_s:
                        dx *= max_s / mag
                        dy *= max_s / mag
                    px = np.clip(px + dx, 0.0, canvas_size - 1.0)
                    py = np.clip(py + dy, 0.0, canvas_size - 1.0)
                node_x[j, i], node_y[j, i] = px, py

    verts = []
    uvs = []
    front_idx = np.full((ny, nx), -1, dtype=int)
    back_idx = np.full((ny, nx), -1, dtype=int)

    for j in range(ny):
        for i in range(nx):
            if not node_used[j, i]:
                continue
            px, py = float(node_x[j, i]), float(node_y[j, i])
            u = px / float(canvas_size)
            v = 1.0 - (py / float(canvas_size))
            if separate_sidewall_mat:
                # Flat crisp CNC industrial blade/handle slab with subtle bevel at rim!
                half_t = max_half_thick * (0.72 if node_boundary[j, i] else 1.0)
            else:
                d_val = max(0.0, sample_bilin(d_in, px, py))
                t_norm = min(1.0, d_val / rad_norm)
                half_t = max_half_thick * (0.14 + 0.86 * (t_norm ** dome_pow))
                if node_boundary[j, i]:
                    half_t = max_half_thick * 0.12

            wf = to_world_fn(px, py, y_center - half_t)
            wb = to_world_fn(px, py, y_center + half_t)
            front_idx[j, i] = len(verts) + 1
            verts.append(wf)
            uvs.append((u, v))
            back_idx[j, i] = len(verts) + 1
            verts.append(wb)
            uvs.append((u, v))

    faces_main = []
    faces_side = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if not cell_in[j, i]:
                continue
            f00, f10, f11, f01 = front_idx[j, i], front_idx[j, i+1], front_idx[j+1, i+1], front_idx[j+1, i]
            b00, b10, b11, b01 = back_idx[j, i], back_idx[j, i+1], back_idx[j+1, i+1], back_idx[j+1, i]
            faces_main.append((f00, f01, f11, f10))
            faces_main.append((b00, b10, b11, b01))

            # Boundary sidewalls
            edges = [
                (j == 0 or not cell_in[j-1, i], (f00, f10, b10, b00)),
                (j == ny-2 or not cell_in[j+1, i], (f11, f01, b01, b11)),
                (i == 0 or not cell_in[j, i-1], (f01, f00, b00, b01)),
                (i == nx-2 or not cell_in[j, i+1], (f10, f11, b11, b10)),
            ]
            for is_b, quad in edges:
                if is_b:
                    if separate_sidewall_mat:
                        faces_side.append(quad)
                    else:
                        faces_main.append(quad)

    with open(out_obj_path, "w", encoding="utf-8") as f:
        f.write(f"# Watertight 3D Volumetric Part {out_obj_path.name}\n")
        for vx, vy, vz in verts:
            f.write(f"v {vx:.6f} {vy:.6f} {vz:.6f}\n")
        for u, v in uvs:
            f.write(f"vt {u:.6f} {v:.6f}\n")
        f.write("usemtl mat_tex\n")
        for a, b, c, d in faces_main:
            f.write(f"f {a}/{a} {b}/{b} {c}/{c} {d}/{d}\n")
        if faces_side:
            f.write("usemtl mat_side\n")
            for a, b, c, d in faces_side:
                f.write(f"f {a}/{a} {b}/{b} {c}/{c} {d}/{d}\n")


def main():
    # 1) Carve all 10 OL body parts for BOTH Right and Left views
    for vname in ("right", "left"):
        for pname, (yc, ht, dp, rn, st) in PART_DEPTH_SPEC.items():
            m_im = Image.open(PARTS_DIR / vname / f"{pname}_mask.png").convert("L")
            t_im = Image.open(PARTS_DIR / vname / f"{pname}_tex.png").convert("RGB")
            m_bool = np.array(m_im) > 128
            # Clean outer rim on rotating limbs
            t_clean = clean_outer_outline_from_tex(np.array(t_im), m_bool, pname)
            Image.fromarray(t_clean, mode="RGB").save(PARTS_DIR / vname / f"{pname}_tex_3d.png")
            out_obj = MESH_DIR / vname / f"OL_43Head_{pname}.obj"
            build_watertight_3d_obj(m_bool, yc, ht, dp, rn, st, out_obj, S, px_to_world, separate_sidewall_mat=False)
        print(f"MESHES_OK {vname} (10 parts)")

    # 2) Carve BOTH articulated S1 (0.95x = 1.52m) Giant Scissors blades centered at local origin (0,0,0) = hex pivot!
    sc_s = META["scissor_canvas"]
    piv_x, piv_y = META["scissor_pivot_px"]
    sc_px_to_m = META["scissor_px_to_m"]

    def sc_to_local(x_px, y_px, y_local):
        lx = (x_px - piv_x) * sc_px_to_m
        lz = (piv_y - y_px) * sc_px_to_m  # Blade tip points along +Z, handle along -Z!
        return lx, y_local, lz

    for bname, y_off in [("Scissor_Blade_C", -0.011), ("Scissor_Blade_D", +0.011)]:
        m_im = Image.open(SCISSORS_DIR / f"{bname}_mask.png").convert("L")
        m_bool = np.array(m_im) > 128
        out_obj = MESH_DIR / "scissors" / f"{bname}.obj"
        build_watertight_3d_obj(
            m_bool, y_off, 0.012, 0.3, 18.0, 3, out_obj,
            sc_s, sc_to_local, separate_sidewall_mat=True
        )
        print(f"SCISSOR_MESH_OK {bname} (S1 len={META['weapon_length_m']:.2f}m)")


if __name__ == "__main__":
    main()
