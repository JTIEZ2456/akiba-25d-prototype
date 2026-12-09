"""
OL 4.3-Head Es-Style Side-Profile Run — Step 5C: Carve Watertight 3D Volumetric Side-Profile Meshes
Carves all 9 airtight side-profile parts (Right & Left) into smooth rounded 3D meshes with exact
anatomical depth ordering:
  - BOTH Coat_Outer & Coat_Under sit strictly BEHIND BOTH Leg_Near & Leg_Far (zero thigh clipping/drag!)
  - Head_Side sits strictly in front (zero bangs/face occlusion!)
  - Exact 1:1 scale calibration to STAY (Head height = 0.384m = 27.8px at 116px standing scale!)
"""
import json
import numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage

WORK_DIR = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head\run_side")
PARTS_DIR = WORK_DIR / "parts"
MESH_DIR = WORK_DIR / "meshes"
for d in (MESH_DIR / "right", MESH_DIR / "left"):
    d.mkdir(parents=True, exist_ok=True)

with open(WORK_DIR / "run_side_meta.json", "r", encoding="utf-8") as f:
    META = json.load(f)

S = META["canvas"]           # 1024
PX_TO_M = META["px_to_m"]    # 0.384 / 178.0
ORIG_X, ORIG_Y = META["origin_px"]  # 580.0, 860.0

# Anatomical Y depth (-Y = near camera, +Y = far from camera):
#   Head_Side (-0.155) > Fist_Caps (-0.145) > GiantScissors (-0.105) > Arm_Near (-0.088) >
#   Torso (-0.060) > Leg_Near (-0.025) > Leg_Far (+0.025) > Arm_Far (+0.048) >
#   Coat_Outer (+0.085) > Coat_Under (+0.100) > HairBack (+0.125)
PART_DEPTH_SPEC = {
    "HairBack_Side":   ( 0.125, 0.026, 0.55, 34.0, 4),
    "Coat_Under_Side": ( 0.100, 0.024, 0.52, 26.0, 4),
    "Coat_Outer_Side": ( 0.085, 0.028, 0.52, 28.0, 4),
    "Arm_Far_Side":    ( 0.048, 0.036, 0.50, 20.0, 4),
    "Leg_Far_Side":    ( 0.025, 0.042, 0.50, 24.0, 4),
    "Leg_Near_Side":   (-0.025, 0.042, 0.50, 24.0, 4),
    "Torso_Side":      (-0.060, 0.056, 0.52, 38.0, 4),
    "Arm_Near_Side":   (-0.088, 0.034, 0.50, 20.0, 4),
    "Head_Side":       (-0.155, 0.062, 0.50, 48.0, 4),
}


def px_to_world_right(x_px, y_px, y_world):
    return (x_px - ORIG_X) * PX_TO_M, y_world, (ORIG_Y - y_px) * PX_TO_M


def px_to_world_left(x_px, y_px, y_world):
    # Mirrored X around S - ORIG_X so Left-facing world origin is exact mirror of Right-facing!
    ox_l = S - ORIG_X
    return (x_px - ox_l) * PX_TO_M, y_world, (ORIG_Y - y_px) * PX_TO_M


def clean_outer_outline(tex_rgb, mask_bool, pname):
    if pname == "Head_Side":
        return tex_rgb
    eroded = ndimage.binary_erosion(mask_bool, iterations=4)
    if eroded.sum() < 120:
        return tex_rgb
    rim = mask_bool & (~eroded)
    luma = 0.299 * tex_rgb[:, :, 0] + 0.587 * tex_rgb[:, :, 1] + 0.114 * tex_rgb[:, :, 2]
    _, idx = ndimage.distance_transform_edt(~eroded, return_indices=True)
    padded = tex_rgb[idx[0], idx[1]]
    out = tex_rgb.copy()
    replace = (~eroded) | (rim & (luma < 56))
    out[replace] = padded[replace]
    return out


def build_watertight_3d_obj(mask_bool, y_center, max_half_thick, dome_pow, rad_norm, step, out_obj_path, to_world_fn):
    d_in = ndimage.distance_transform_edt(mask_bool)
    d_out = ndimage.distance_transform_edt(~mask_bool)
    sdf_smooth = ndimage.gaussian_filter(d_in - d_out, sigma=0.7)

    ys, xs = np.where(mask_bool)
    x0 = max(0, int(xs.min()) - step)
    x1 = min(S - 1, int(xs.max()) + step)
    y0 = max(0, int(ys.min()) - step)
    y1 = min(S - 1, int(ys.max()) + step)

    gx = np.arange(x0, x1 + 1, step, dtype=np.float64)
    gy = np.arange(y0, y1 + 1, step, dtype=np.float64)
    nx, ny = len(gx), len(gy)

    cell_cx = np.clip(np.round(0.5 * (gx[:-1] + gx[1:])).astype(int), 0, S - 1)
    cell_cy = np.clip(np.round(0.5 * (gy[:-1] + gy[1:])).astype(int), 0, S - 1)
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
                node_used[j:j + 2, i:i + 2] = True
    for j in range(1, ny - 1):
        for i in range(1, nx - 1):
            if cell_in[j - 1, i - 1] and cell_in[j - 1, i] and cell_in[j, i - 1] and cell_in[j, i]:
                node_interior[j, i] = True
    node_boundary = node_used & (~node_interior)

    grad_y, grad_x = np.gradient(sdf_smooth)
    node_x = np.broadcast_to(gx[None, :], (ny, nx)).copy()
    node_y = np.broadcast_to(gy[:, None], (ny, nx)).copy()

    def sample_bilin(field, px, py):
        px_c = np.clip(px, 0.0, S - 1.001)
        py_c = np.clip(py, 0.0, S - 1.001)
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
                    px = np.clip(px + dx, 0.0, S - 1.0)
                    py = np.clip(py + dy, 0.0, S - 1.0)
                node_x[j, i], node_y[j, i] = px, py

    verts, uvs = [], []
    front_idx = np.full((ny, nx), -1, dtype=int)
    back_idx = np.full((ny, nx), -1, dtype=int)

    for j in range(ny):
        for i in range(nx):
            if not node_used[j, i]:
                continue
            px, py = float(node_x[j, i]), float(node_y[j, i])
            u = px / float(S)
            v = 1.0 - (py / float(S))
            d_val = max(0.0, sample_bilin(d_in, px, py))
            t_norm = min(1.0, d_val / rad_norm)
            half_t = max_half_thick * (0.14 + 0.86 * (t_norm ** dome_pow))
            if node_boundary[j, i]:
                half_t = max_half_thick * 0.12
            front_idx[j, i] = len(verts) + 1
            verts.append(to_world_fn(px, py, y_center - half_t))
            uvs.append((u, v))
            back_idx[j, i] = len(verts) + 1
            verts.append(to_world_fn(px, py, y_center + half_t))
            uvs.append((u, v))

    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if not cell_in[j, i]:
                continue
            f00, f10, f11, f01 = front_idx[j, i], front_idx[j, i + 1], front_idx[j + 1, i + 1], front_idx[j + 1, i]
            b00, b10, b11, b01 = back_idx[j, i], back_idx[j, i + 1], back_idx[j + 1, i + 1], back_idx[j + 1, i]
            faces.append((f00, f01, f11, f10))
            faces.append((b00, b10, b11, b01))
            for is_b, quad in [
                (j == 0 or not cell_in[j - 1, i], (f00, f10, b10, b00)),
                (j == ny - 2 or not cell_in[j + 1, i], (f11, f01, b01, b11)),
                (i == 0 or not cell_in[j, i - 1], (f01, f00, b00, b01)),
                (i == nx - 2 or not cell_in[j, i + 1], (f10, f11, b11, b10)),
            ]:
                if is_b:
                    faces.append(quad)

    with open(out_obj_path, "w", encoding="utf-8") as f:
        f.write(f"# Watertight 3D Side-Profile Part {out_obj_path.name}\n")
        for vx, vy, vz in verts:
            f.write(f"v {vx:.6f} {vy:.6f} {vz:.6f}\n")
        for u, v in uvs:
            f.write(f"vt {u:.6f} {v:.6f}\n")
        f.write("usemtl mat_tex\n")
        for a, b, c, d in faces:
            f.write(f"f {a}/{a} {b}/{b} {c}/{c} {d}/{d}\n")


def main():
    for vname, fn in [("right", px_to_world_right), ("left", px_to_world_left)]:
        for pname, (yc, ht, dp, rn, st) in PART_DEPTH_SPEC.items():
            m_bool = np.array(Image.open(PARTS_DIR / vname / f"{pname}_mask.png").convert("L")) > 128
            t_rgb = np.array(Image.open(PARTS_DIR / vname / f"{pname}_tex.png").convert("RGB"))
            t_clean = clean_outer_outline(t_rgb, m_bool, pname)
            Image.fromarray(t_clean, mode="RGB").save(PARTS_DIR / vname / f"{pname}_tex_3d.png")
            out_obj = MESH_DIR / vname / f"OL_RunSide_{pname}.obj"
            build_watertight_3d_obj(m_bool, yc, ht, dp, rn, st, out_obj, fn)
        print(f"SIDE_MESHES_OK: {vname} (9 parts)")


if __name__ == "__main__":
    main()
