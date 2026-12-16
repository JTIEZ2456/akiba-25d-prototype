"""
OL 4.3-Head — Step 10A (v2): Hurt / Defensive Guard Recoil Stick-Figure Blocking (8f, TRUE 3D PERSPECTIVE SCISSORS!)
Upgrades v1's flat 2D plane rotation to TRUE 3D perspective projection of the actual `Scissor_Blade_C.obj`
and `Scissor_Blade_D.obj` meshes (with UV-sampled hand-painted steel colors, 3D normal lighting, real blade
thickness, perspective foreshortening, and true near/far hand depth layering):
  - f01 (STAY):         axial_twist =  0 deg (broadside facing camera behind shoulder)
  - f02 (IMPACT SNAP):  axial_twist = +34 deg (3D twist around torso as hands bring handle to face!)
  - f03 (GUARD LOCK):   axial_twist = +60 deg (3/4 oblique shield wall: broad blade faces incoming enemy +X,
                        near ring D closer to camera gripped by Right Hand, far ring C deeper gripped by Left Hand!)
  - f04 (SLIDE PEAK):   axial_twist = +68 deg (hit force compresses guard deeper into 3/4 perspective!)
  - f05 (BRACE STOP):   axial_twist = +64 deg (heel brake absorbs final recoil)
  - f06 (GUARD HOLD):   axial_twist = +56 deg (readable 3D defensive silhouette as hair/coat settle)
  - f07 (RECOVER):      axial_twist = +26 deg (untwists back toward broadside while lowering guard)
  - f08 (RETURN STAY):  axial_twist =  +4 deg (back to upright STAY)
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(r"D:\godot\akiba_demo")
SCISSORS_DIR = REPO_ROOT / "art-source" / "characters" / "ol_43head" / "scissors"
MESH_DIR = REPO_ROOT / "art-source" / "characters" / "ol_43head" / "meshes" / "scissors"
OUT_DIR = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94")

STUDIO_BG = (234, 236, 239)
CW, CH = 420, 310
GROUND_Y = 276.0
CX = 235.0

# EXACT OL 4.3-Head Proportions (H = 180.0 px standing height)
HEAD_RX  = 18.5
HEAD_RY  = 21.6
NECK_L   =  6.5
TORSO_L  = 53.3
THIGH_L  = 36.4
SHIN_L   = 31.7
FOOT_H   =  8.8
FOOT_L   = 17.0
UARM_L   = 25.4
FARM_L   = 27.2
COAT_L   = 64.0
SC_LEN   = 168.0

# Real 3D OBJ mesh scale: Scissor Z spans [-0.752, +0.765] = 1.517 m -> 168.0 px
OBJ_M_TO_PX = SC_LEN / 1.517
# Verified grip coordinates in Scissor_Blade_C/D.obj local space (pivot at 0,0,0; blade tip at +Z)
LOCAL_GRIP_D = np.array([-0.114, +0.011, -0.471], dtype=np.float32)  # Right Hand (Near, Cyan)  -> 4-finger loop
LOCAL_GRIP_C = np.array([+0.101, -0.011, -0.459], dtype=np.float32)  # Left Hand  (Far, Amber)  -> round thumb-ring
LOCAL_TIP    = np.array([+0.000,  0.000, +0.765], dtype=np.float32)
LOCAL_PIVOT  = np.array([+0.000,  0.000,  0.000], dtype=np.float32)

CAM_PERSP_DIST = 480.0  # Virtual perspective camera distance (px) for punchy anime 3D foreshortening
HIP_Y_STAY = GROUND_Y - FOOT_H - math.sqrt((THIGH_L + SHIN_L - 1.5) ** 2 - 24.0 ** 2)

# 8-Frame Hurt-Guard Keyframe Table (with 3D axial_twist_deg & tilt_cam_deg!):
# (label,
#  hip_dx, hip_drop_px, torso_lean_deg, head_tilt_deg,
#  rear_foot_dx, front_foot_dx, front_foot_lift,
#  gripD_rel_x, gripD_rel_y,   # Right-hand world anchor relative to hip (+X right, +Y down)
#  blade_deg,                  # In-plane angle: +90=UP, 0=+X right, -90=STRAIGHT DOWN
#  axial_twist_deg,            # 3D twist around blade axis: 0=broadside, +46..+52=3/4 shield (rings still clearly readable!)
#  tilt_cam_deg,               # 3D pitch: + = handle nearer cam (bigger), blade tip deeper into screen (foreshortened!)
#  off_blend, off_rx, off_ry,
#  hair_back_deg, coat_back_deg, fx)
HURT_8F = [
    ("f01 STAY START (Behind Shoulder)\nTwist 0d (Broadside) | Blade +49d",
       0.0,  0.0,   0.0,   0.0,  -26.0, +28.0, 0.0,  -26.0, -14.0,  +49.0,   0.0,   0.0,  0.00, +28.0, +34.0,  -10.0,  -8.0, None),

    ("f02 IMPACT SNAP -> 3D SWING FRONT\nTwist +30d | Pitch +26d | Whip to Face",
      -8.0,  7.0,  -6.0,  -5.0,  -30.0, +24.0, 3.0,  +14.0, -48.0,  -34.0, +30.0, +26.0,  0.80, +18.0, -24.0,  -38.0, -32.0, "hit_snap"),

    ("f03 GUARD LOCK (3/4 3D SHIELD!)\nTwist +46d | Pitch +20d | Handle at Face",
     -16.0, 12.0,  -9.0,  +6.0,  -38.0, +14.0, 0.0,  +18.0, -68.0,  -72.0, +46.0, +20.0,  1.00,   0.0,   0.0,  -66.0, -58.0, "guard_hit"),

    ("f04 KNOCKBACK SLIDE PEAK (3D!)\nTwist +52d | Pitch +24d | Skid -24px",
     -24.0, 16.0, -12.0,  +8.0,  -48.0,  +6.0, 0.0,  +16.0, -69.0,  -66.0, +52.0, +24.0,  1.00,   0.0,   0.0,  -82.0, -74.0, "skid"),

    ("f05 BRACE & SKID STOP\nTwist +48d | Pitch +22d | Brake -28px",
     -28.0, 15.0, -10.0,  +7.0,  -54.0,  +2.0, 0.0,  +17.0, -68.0,  -68.0, +48.0, +22.0,  1.00,   0.0,   0.0,  -70.0, -62.0, "skid_soft"),

    ("f06 GUARD HOLD SETTLE\nTwist +42d | Pitch +18d | Hold -26px",
     -26.0, 11.0,  -6.0,  +4.0,  -52.0,  +4.0, 0.0,  +20.0, -67.0,  -74.0, +42.0, +18.0,  1.00,   0.0,   0.0,  -42.0, -34.0, "hold"),

    ("f07 RECOVER & UNTWIST\nTwist +22d | Pitch +10d | Swing Back",
     -14.0,  5.0,  -2.0,  +2.0,  -40.0, +16.0, 4.0,   +2.0, -34.0,  -10.0, +22.0, +10.0,  0.30, +24.0, +14.0,  -22.0, -18.0, None),

    ("f08 RETURN TO STAY (Behind Shoulder)\nTwist +4d (Broadside) | Blade +45d",
      -2.0,  1.0,   0.0,   0.0,  -28.0, +26.0, 0.0,  -24.0, -16.0,  +45.0,  +4.0,   0.0,  0.00, +28.0, +34.0,  -12.0, -10.0, None),
]


def load_scissor_3d_meshes():
    """Load real 3D OBJ vertices, triangles, and UV-sampled base RGB colors from Scissor_Blade_C + D."""
    all_verts = []
    all_tris = []
    all_cols = []
    v_offset = 0

    for letter in ("D", "C"):
        obj_p = MESH_DIR / f"Scissor_Blade_{letter}.obj"
        tex_img = Image.open(SCISSORS_DIR / f"Scissor_Blade_{letter}_tex.png").convert("RGB")
        tex_arr = np.array(tex_img, dtype=np.float32)
        th, tw = tex_arr.shape[:2]

        verts = []
        uvs = []
        faces = []
        with open(obj_p, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("v "):
                    verts.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("vt "):
                    uvs.append([float(x) for x in line.split()[1:3]])
                elif line.startswith("f "):
                    toks = line.split()[1:]
                    idxs = []
                    uv_idxs = []
                    for tk in toks:
                        sp = tk.split("/")
                        idxs.append(int(sp[0]) - 1)
                        uv_idxs.append(int(sp[1]) - 1 if len(sp) > 1 and sp[1] else int(sp[0]) - 1)
                    # Fan-triangulate quads / polygons
                    for k in range(1, len(idxs) - 1):
                        faces.append((idxs[0], idxs[k], idxs[k + 1], uv_idxs[0], uv_idxs[k], uv_idxs[k + 1]))

        v_arr = np.array(verts, dtype=np.float32)
        uv_arr = np.array(uvs, dtype=np.float32)
        f_arr = np.array(faces, dtype=np.int32)

        # Sample texture color at each triangle's UV centroid
        uv_mid = (uv_arr[f_arr[:, 3]] + uv_arr[f_arr[:, 4]] + uv_arr[f_arr[:, 5]]) / 3.0
        px_u = np.clip(np.round(uv_mid[:, 0] * (tw - 1)).astype(np.int32), 0, tw - 1)
        px_v = np.clip(np.round((1.0 - uv_mid[:, 1]) * (th - 1)).astype(np.int32), 0, th - 1)
        tri_rgb = tex_arr[px_v, px_u]

        # Shift vertices so LOCAL_GRIP_D is at origin (0,0,0) -> rotating rotates cleanly around Right Hand grip!
        all_verts.append(v_arr - LOCAL_GRIP_D[None, :])
        all_tris.append(f_arr[:, :3] + v_offset)
        all_cols.append(tri_rgb)
        v_offset += len(v_arr)

    return {
        "verts": np.vstack(all_verts),  # (N, 3) meters relative to GRIP_D
        "tris":  np.vstack(all_tris),   # (M, 3) vertex indices
        "cols":  np.vstack(all_cols),   # (M, 3) float32 RGB 0..255
    }


def make_weapon_rot_matrix(blade_deg: float, axial_twist_deg: float, tilt_cam_deg: float) -> np.ndarray:
    """
    Build 3x3 rotation matrix from scissor local space (tip=+Z, cam=-Y, broadside face=±Y)
    to world space (+X right, +Y into screen away from camera, +Z up):
      1. Rz(axial_twist): twists broad blade around its own length axis (+65 deg turns flat face toward +X enemy,
         placing Grip D nearer camera [-Y] and Grip C deeper [+Y]!).
      2. Ry(roll): tilts blade in the XZ screen plane so +Z points along `blade_deg` (+90=UP, -70=DOWN-RIGHT).
      3. Rx(tilt_cam): slight pitch toward/away from camera so handle sits naturally in front of face in 3D!
    """
    # 1. Twist around local Z (longitudinal blade axis)
    tw = math.radians(axial_twist_deg)
    ctw, stw = math.cos(tw), math.sin(tw)
    Rz = np.array([[ctw, -stw, 0.0], [stw, ctw, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)

    # 2. Screen-plane rotation around +Y: +Z (0,0,1) -> (cos(blade_deg), 0, sin(blade_deg))
    # Let phi = 90 - blade_deg -> x' = x*cos(phi) + z*sin(phi), z' = -x*sin(phi) + z*cos(phi)
    phi = math.radians(90.0 - blade_deg)
    cp, sp = math.cos(phi), math.sin(phi)
    Ry = np.array([[cp, 0.0, sp], [0.0, 1.0, 0.0], [-sp, 0.0, cp]], dtype=np.float32)

    # 3. Pitch around world X (+tilt pitches +Z slightly into +Y deeper, -Z handle slightly nearer -Y!)
    tc = math.radians(tilt_cam_deg)
    ctc, stc = math.cos(tc), math.sin(tc)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, ctc, -stc], [0.0, stc, ctc]], dtype=np.float32)

    return Rx @ Ry @ Rz


def project_3d_point(pt_local_rel_gripd: np.ndarray, R: np.ndarray, grip_d_screen: tuple) -> tuple:
    """Project a local 3D point (meters relative to GRIP_D) to (sx, sy, depth_y_px)."""
    w_px = (R @ pt_local_rel_gripd) * OBJ_M_TO_PX  # (wx_right, wy_depth_into_screen, wz_up)
    persp = CAM_PERSP_DIST / (CAM_PERSP_DIST + float(w_px[1]))
    sx = grip_d_screen[0] + float(w_px[0]) * persp
    sy = grip_d_screen[1] - float(w_px[2]) * persp
    return (sx, sy, float(w_px[1]))


def binary_dilate_2(mask: np.ndarray) -> np.ndarray:
    m = mask.copy()
    for _ in range(2):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def render_3d_scissors_layer(mesh: dict, R: np.ndarray, grip_d_screen: tuple, canvas_w: int, canvas_h: int) -> Image.Image:
    """Render true 3D perspective shaded giant scissors (Painter's algorithm + 3D directional lighting + crisp outline)."""
    # Transform all vertices to world px
    V = (mesh["verts"] @ R.T) * OBJ_M_TO_PX  # (N, 3): x=right, y=depth(+into screen), z=up
    persp = CAM_PERSP_DIST / (CAM_PERSP_DIST + V[:, 1])
    sx = grip_d_screen[0] + V[:, 0] * persp
    sy = grip_d_screen[1] - V[:, 2] * persp

    tris = mesh["tris"]
    v0 = V[tris[:, 0]]
    v1 = V[tris[:, 1]]
    v2 = V[tris[:, 2]]

    # 3D face normals & backface culling (camera looks toward +Y, so front-facing normals have n.y < 0)
    e1 = v1 - v0
    e2 = v2 - v0
    normals = np.cross(e1, e2)
    n_len = np.linalg.norm(normals, axis=1, keepdims=True)
    valid = (n_len[:, 0] > 1e-4)
    normals = np.where(n_len > 1e-4, normals / np.maximum(n_len, 1e-4), 0.0)

    # Also check 2D signed area to cull backfaces cleanly regardless of winding
    x0, y0 = sx[tris[:, 0]], sy[tris[:, 0]]
    x1, y1 = sx[tris[:, 1]], sy[tris[:, 1]]
    x2, y2 = sx[tris[:, 2]], sy[tris[:, 2]]
    area2 = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
    keep = valid & (np.abs(area2) > 0.15) & (normals[:, 1] < 0.18)

    k_tris = tris[keep]
    k_cols = mesh["cols"][keep]
    k_norm = normals[keep]
    k_depth = (V[k_tris[:, 0], 1] + V[k_tris[:, 1], 1] + V[k_tris[:, 2], 1]) / 3.0

    # Directional 3D metallic lighting (key light from top-front-right + rim light from camera)
    light_dir = np.array([0.48, -0.72, 0.50], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)
    ndotl = np.clip(np.sum(k_norm * light_dir[None, :], axis=1), -1.0, 1.0)
    # Two-tone crisp anime metal shading + bright specular glint on angled steel spine!
    shade = 0.58 + 0.52 * np.clip(ndotl, 0.0, 1.0)
    spec = np.power(np.clip(ndotl, 0.0, 1.0), 8.0) * 58.0
    # Slight purple-cool ambient in shadow side so 3D steel bevels pop unmistakably!
    shaded = np.empty_like(k_cols)
    shaded[:, 0] = np.clip(k_cols[:, 0] * shade + spec, 0, 255)
    shaded[:, 1] = np.clip(k_cols[:, 1] * shade + spec * 0.96, 0, 255)
    shaded[:, 2] = np.clip(k_cols[:, 2] * shade + (1.0 - np.clip(ndotl, 0.0, 1.0)) * 22.0 + spec, 0, 255)
    shaded_u8 = shaded.astype(np.uint8)

    # Sort back-to-front (largest +Y depth first -> smallest -Y nearest camera last!)
    order = np.argsort(-k_depth)
    layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    for idx_i in order:
        i0, i1, i2 = k_tris[idx_i]
        c = shaded_u8[idx_i]
        dr.polygon([(float(sx[i0]), float(sy[i0])), (float(sx[i1]), float(sy[i1])), (float(sx[i2]), float(sy[i2]))],
                   fill=(int(c[0]), int(c[1]), int(c[2]), 255))

    # Crisp 2px dark silhouette outline so 3D steel reads cleanly against light studio BG
    arr = np.array(layer)
    alpha = arr[..., 3] > 128
    outline = binary_dilate_2(alpha) & (~alpha)
    arr[outline] = [28, 22, 44, 255]
    return Image.fromarray(arr, "RGBA")


def solve_ik_2bone(p0, target, l1, l2, bend_sign=1.0):
    dx, dy = target[0] - p0[0], target[1] - p0[1]
    d = math.hypot(dx, dy)
    d_clamped = max(abs(l1 - l2) + 0.5, min(l1 + l2 - 0.3, d))
    base_a = math.atan2(dy, dx)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)))
    j_a = base_a + bend_sign * math.acos(cos_a)
    return ((p0[0] + l1 * math.cos(j_a), p0[1] + l1 * math.sin(j_a)),
            (p0[0] + d_clamped * math.cos(base_a), p0[1] + d_clamped * math.sin(base_a)))


def compute_pose(row):
    (_, hip_dx, hip_drop, lean_deg, head_tilt,
     rf_dx, ff_dx, ff_lift, grip_rx, grip_ry,
     blade_deg, axial_twist_deg, tilt_cam_deg,
     off_blend, off_rx, off_ry, hair_deg, coat_deg, fx) = row

    hip = (CX + hip_dx, HIP_Y_STAY + hip_drop)
    lean_r = math.radians(lean_deg)
    shoulder = (hip[0] + TORSO_L * math.sin(lean_r), hip[1] - TORSO_L * math.cos(lean_r))
    neck_top = (shoulder[0] + NECK_L * math.sin(lean_r * 0.6), shoulder[1] - NECK_L * math.cos(lean_r * 0.6))
    head_r = math.radians(head_tilt)
    head_c = (neck_top[0] + HEAD_RY * 0.85 * math.sin(head_r), neck_top[1] - HEAD_RY * 0.85 * math.cos(head_r))

    rear_an_tgt  = (CX + rf_dx, GROUND_Y - FOOT_H)
    front_an_tgt = (CX + ff_dx, GROUND_Y - FOOT_H - ff_lift)
    hip_rear  = (hip[0] - 5.0, hip[1])
    hip_front = (hip[0] + 5.0, hip[1])
    kn_rear, an_rear   = solve_ik_2bone(hip_rear,  rear_an_tgt,  THIGH_L, SHIN_L, bend_sign=-1.0)
    kn_front, an_front = solve_ik_2bone(hip_front, front_an_tgt, THIGH_L, SHIN_L, bend_sign=-1.0)

    # Exact 3D projected weapon anchors!
    R = make_weapon_rot_matrix(blade_deg, axial_twist_deg, tilt_cam_deg)
    grip_d = (hip[0] + grip_rx, hip[1] + grip_ry)
    gc_x, gc_y, gc_z = project_3d_point(LOCAL_GRIP_C - LOCAL_GRIP_D, R, grip_d)
    tp_x, tp_y, tp_z = project_3d_point(LOCAL_TIP    - LOCAL_GRIP_D, R, grip_d)
    pv_x, pv_y, pv_z = project_3d_point(LOCAL_PIVOT  - LOCAL_GRIP_D, R, grip_d)
    grip_c = (gc_x, gc_y)
    tip = (tp_x, tp_y)

    # Shoulders foreshorten naturally in 3/4 defensive turn!
    sh_near = (shoulder[0] - 4.0, shoulder[1] + 2.0)
    sh_far  = (shoulder[0] + 5.0, shoulder[1] + 2.0)
    el_near, ha_near = solve_ik_2bone(sh_near, grip_d, UARM_L, FARM_L, bend_sign=+1.0)
    free_tgt = (sh_far[0] + off_rx, sh_far[1] + off_ry)
    off_tgt = (
        free_tgt[0] * (1.0 - off_blend) + grip_c[0] * off_blend,
        free_tgt[1] * (1.0 - off_blend) + grip_c[1] * off_blend,
    )
    el_far, ha_far = solve_ik_2bone(sh_far, off_tgt, UARM_L, FARM_L, bend_sign=+1.0)

    return {
        "hip": hip, "shoulder": shoulder, "neck_top": neck_top, "head_c": head_c,
        "hip_rear": hip_rear, "kn_rear": kn_rear, "an_rear": an_rear,
        "hip_front": hip_front, "kn_front": kn_front, "an_front": an_front,
        "sh_near": sh_near, "el_near": el_near, "ha_near": ha_near,
        "sh_far": sh_far, "el_far": el_far, "ha_far": ha_far,
        "grip_d": grip_d, "grip_c": grip_c, "grip_c_depth": gc_z,
        "tip": tip, "pivot": (pv_x, pv_y), "R": R,
        "off_blend": off_blend, "blade_deg": blade_deg, "axial_twist_deg": axial_twist_deg,
        "tilt_cam_deg": tilt_cam_deg, "lean_deg": lean_deg,
        "hair_deg": hair_deg, "coat_deg": coat_deg, "fx": fx, "ff_lift": ff_lift,
    }


def draw_stiletto_foot(dr, ankle, col, lifted=False):
    ax, ay = ankle
    fy = ay + FOOT_H
    if lifted:
        pts = [(ax - 4, fy - 1), (ax + FOOT_L, fy - 4), (ax + FOOT_L - 3, fy), (ax - 5, fy + 1)]
    else:
        pts = [(ax - 5, fy), (ax + FOOT_L, fy), (ax + FOOT_L - 3, ay + 3), (ax - 4, ay + 2)]
    dr.polygon(pts, fill=col, outline=(28, 22, 38))
    dr.line([(ax - 4, ay + 4), (ax - 5, fy)], fill=(28, 22, 38), width=2)


def draw_impact_star(dr, cx, cy, r_main, col_outer, col_core):
    for ang_deg in range(0, 360, 45):
        a = math.radians(ang_deg)
        rr = r_main if ang_deg % 90 == 0 else r_main * 0.62
        dr.line([(cx, cy), (cx + rr * math.cos(a), cy + rr * math.sin(a))], fill=col_outer, width=3)
        dr.line([(cx, cy), (cx + rr * 0.55 * math.cos(a), cy + rr * 0.55 * math.sin(a))], fill=col_core, width=2)
    dr.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=col_core, outline=col_outer, width=2)


def render_frame(idx, all_poses, mesh_3d):
    im = Image.new("RGBA", (CW, CH), STUDIO_BG + (255,))
    dr = ImageDraw.Draw(im)
    p = all_poses[idx]

    # Ground line & STAY reference origin
    dr.line([(12, GROUND_Y), (CW - 12, GROUND_Y)], fill=(150, 155, 168, 255), width=2)
    for gy in range(int(GROUND_Y - 125), int(GROUND_Y + 12), 8):
        dr.line([(CX, gy), (CX, gy + 4)], fill=(145, 160, 195, 255), width=1)
    dr.text((CX - 16, GROUND_Y + 6), "STAY X", fill=(105, 120, 158, 255))

    stay_crown_y = all_poses[0]["head_c"][1] - HEAD_RY
    for gx in range(18, CW - 18, 10):
        dr.line([(gx, stay_crown_y), (gx + 5, stay_crown_y)], fill=(225, 150, 175, 255), width=1)

    if idx in (1, 2):
        ax0, ay0 = CW - 36, p["head_c"][1] + 6
        ax1 = p["grip_d"][0] + 24
        dr.line([(ax0, ay0), (ax1, ay0)], fill=(235, 60, 95, 255), width=4)
        dr.polygon([(ax1, ay0), (ax1 + 12, ay0 - 7), (ax1 + 12, ay0 + 7)], fill=(235, 60, 95, 255))
        dr.text((ax1 + 16, ay0 - 18), "HIT IN!", fill=(215, 38, 78, 255))

    # 1. HairBack & Coat Tail
    hr = math.radians(p["hair_deg"])
    hx_dir, hy_dir = -math.sin(abs(hr)), math.cos(abs(hr))
    h0 = (p["head_c"][0] - 10, p["head_c"][1] - 4)
    h1 = (h0[0] + 44.0 * hx_dir, h0[1] + 44.0 * hy_dir)
    h2 = (h0[0] + 54.0 * hx_dir, h0[1] + 24.0 * hy_dir)
    dr.polygon([h0, (h0[0] - 4, h0[1] + 18), h1, h2], fill=(64, 52, 92, 255), outline=(36, 28, 56, 255))

    cr = math.radians(p["coat_deg"])
    cx_dir, cy_dir = -math.sin(abs(cr)), math.cos(abs(cr))
    c0 = (p["shoulder"][0] - 6, p["shoulder"][1] + 8)
    c1 = (p["hip"][0] - 4, p["hip"][1] + 6)
    c2 = (c1[0] + COAT_L * 0.85 * cx_dir, min(GROUND_Y - 4, c1[1] + COAT_L * 0.85 * cy_dir))
    c3 = (c0[0] + COAT_L * 0.95 * cx_dir, min(GROUND_Y - 12, c0[1] + COAT_L * 0.95 * cy_dir))
    dr.polygon([c0, c1, c2, c3], fill=(242, 244, 252, 255), outline=(115, 100, 165, 255))

    # In STAY (f01, f08), the giant scissors rest BEHIND the torso/head over the shoulder!
    # In Guard (f02..f07), she whips them AROUND in front of her face & chest!
    sc_behind_body = idx in (0, 7)
    sc_layer = render_3d_scissors_layer(mesh_3d, p["R"], p["grip_d"], CW, CH)

    if sc_behind_body:
        im.alpha_composite(sc_layer, (0, 0))
        dr = ImageDraw.Draw(im)

    # 2. Far/Left Arm (Amber) + Fist BEHIND the 3D scissor handle when Grip C is on the far side (depth > 0)!
    dr.line([p["sh_far"], p["el_far"]], fill=(195, 118, 28, 255), width=6)
    dr.line([p["el_far"], p["ha_far"]], fill=(225, 145, 42, 255), width=5)
    far_hand_behind = (not sc_behind_body) and (p["off_blend"] > 0.5 and p["grip_c_depth"] > 2.0)
    if far_hand_behind:
        hx, hy = p["ha_far"]
        dr.ellipse([hx - 6, hy - 5, hx + 6, hy + 5],
                   fill=(235, 162, 52, 255), outline=(45, 24, 10, 255), width=2)

    # 3. Front Leg (Leg_Far)
    dr.line([p["hip_front"], p["kn_front"]], fill=(98, 72, 128, 255), width=8)
    dr.line([p["kn_front"], p["an_front"]], fill=(118, 88, 148, 255), width=7)
    draw_stiletto_foot(dr, p["an_front"], (132, 74, 210, 255), lifted=(p["ff_lift"] > 1.0))

    # 4. Rear Leg (Leg_Near)
    dr.line([p["hip_rear"], p["kn_rear"]], fill=(78, 56, 54, 255), width=9)
    dr.line([p["kn_rear"], p["an_rear"]], fill=(94, 68, 66, 255), width=8)
    draw_stiletto_foot(dr, p["an_rear"], (112, 58, 190, 255), lifted=False)

    # 5. Torso & Head
    dr.line([p["hip"], p["shoulder"]], fill=(48, 42, 68, 255), width=12)
    dr.line([p["shoulder"], p["neck_top"]], fill=(238, 190, 170, 255), width=5)
    hc = p["head_c"]
    dr.ellipse([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
               fill=(252, 224, 208, 255), outline=(36, 28, 52, 255), width=2)
    dr.chord([hc[0] - HEAD_RX, hc[1] - HEAD_RY, hc[0] + HEAD_RX, hc[1] + HEAD_RY],
             start=190, end=355, fill=(46, 36, 68, 255), outline=(28, 22, 44, 255))
    if idx in (1, 2, 3, 4):
        dr.line([(hc[0] + 6, hc[1] - 4), (hc[0] + 13, hc[1]), (hc[0] + 6, hc[1] + 4)], fill=(36, 24, 52, 255), width=2)
    else:
        dr.ellipse([hc[0] + 6, hc[1] - 3, hc[0] + 13, hc[1] + 4], fill=(142, 62, 225, 255), outline=(30, 20, 45, 255))
        dr.line([(hc[0] + 5, hc[1] - 5), (hc[0] + 15, hc[1] - 2)], fill=(30, 20, 45, 255), width=2)

    # 6. TRUE 3D PERSPECTIVE-PROJECTED GIANT SCISSORS IN FRONT OF BODY (f02..f07)
    if not sc_behind_body:
        im.alpha_composite(sc_layer, (0, 0))
        dr = ImageDraw.Draw(im)

    # If Left Hand is NOT behind the handle (e.g., STAY or broadside), draw its fist in front
    if not far_hand_behind:
        hx, hy = p["ha_far"]
        dr.ellipse([hx - 5, hy - 5, hx + 5, hy + 5],
                   fill=(248, 178, 65, 255), outline=(45, 24, 10, 255), width=2)

    # 7. Near/Right Arm (Cyan) & Wrapping Fist OVER the NEAR 3D handle loop (Grip D)!
    dr.line([p["sh_near"], p["el_near"]], fill=(30, 165, 205, 255), width=7)
    dr.line([p["el_near"], p["ha_near"]], fill=(50, 200, 235, 255), width=6)
    nx, ny = p["ha_near"]
    dr.ellipse([nx - 6, ny - 5, nx + 6, ny + 5],
               fill=(105, 225, 250, 255), outline=(15, 45, 65, 255), width=2)
    # Tiny knuckle grip crease so the hand visibly clenches the metal ring
    dr.line([(nx - 3, ny), (nx + 3, ny)], fill=(18, 85, 115, 255), width=2)

    # 8. Impact & Skid FX
    if p["fx"] == "hit_snap":
        draw_impact_star(dr, p["grip_d"][0] + 18, p["grip_d"][1] - 4, 15, (240, 65, 110, 255), (255, 250, 240, 255))
    elif p["fx"] == "guard_hit":
        draw_impact_star(dr, p["grip_d"][0] + 16, p["grip_d"][1] + 12, 22, (245, 55, 130, 255), (255, 255, 255, 255))
        dr.arc([p["grip_d"][0] - 4, p["grip_d"][1] - 24, p["grip_d"][0] + 34, p["grip_d"][1] + 46],
               -70, 70, fill=(115, 220, 255, 255), width=3)
    elif p["fx"] in ("skid", "skid_soft"):
        for foot_pt in (p["an_rear"], p["an_front"]):
            fx_x = foot_pt[0] + 16
            dr.line([(fx_x, GROUND_Y - 2), (fx_x + 18, GROUND_Y - 2)], fill=(180, 110, 220, 255), width=2)
            dr.line([(fx_x + 4, GROUND_Y - 6), (fx_x + 15, GROUND_Y - 8)], fill=(235, 95, 155, 255), width=2)

    if idx in (2, 3, 4, 5):
        dr.text((14, CH - 18),
                f"3D TWIST={p['axial_twist_deg']:+.0f}d | PITCH={p['tilt_cam_deg']:+.0f}d | L-Ring Depth={p['grip_c_depth']:+.0f}px | TIP Y={p['tip'][1]:.0f}",
                fill=(185, 30, 95, 255))

    dr.text((12, 8), HURT_8F[idx][0], fill=(28, 32, 42, 255))
    return im.convert("RGB")


def main():
    mesh_3d = load_scissor_3d_meshes()
    print(f"[HURT_3D] Loaded real 3D scissor OBJ: {len(mesh_3d['verts'])} verts, {len(mesh_3d['tris'])} tris")
    all_poses = [compute_pose(row) for row in HURT_8F]

    for gi in (2, 3, 4, 5):
        pg = all_poses[gi]
        r_err = math.hypot(pg["ha_near"][0] - pg["grip_d"][0], pg["ha_near"][1] - pg["grip_d"][1])
        l_err = math.hypot(pg["ha_far"][0] - pg["grip_c"][0], pg["ha_far"][1] - pg["grip_c"][1])
        floor_clr = GROUND_Y - pg["tip"][1]
        print(f"[HURT_3D_GATE] f{gi+1:02d} | twist={pg['axial_twist_deg']:+.0f}d | gripC_depth={pg['grip_c_depth']:+.1f}px | tip_clr={floor_clr:+.1f}px | R_err={r_err:.2f}px L_err={l_err:.2f}px")
        assert r_err <= 2.0 and l_err <= 2.5, f"f{gi+1:02d} hand IK error too large: R={r_err:.2f}, L={l_err:.2f}"
        assert floor_clr >= -3.0, f"f{gi+1:02d} blade tip clipped below ground! clr={floor_clr:.1f}px"

    frames = [render_frame(i, all_poses, mesh_3d) for i in range(len(HURT_8F))]

    # 1. Animated GIFs (v2)
    durs_1x   = [260, 55, 95, 110, 120, 150, 95, 220]
    durs_slow = [360, 220, 280, 300, 280, 320, 240, 320]
    g1 = OUT_DIR / "ol_43head_hurt_stickfigure_1x_v2.gif"
    gs = OUT_DIR / "ol_43head_hurt_stickfigure_slow_v2.gif"
    frames[0].save(g1, save_all=True, append_images=frames[1:], duration=durs_1x, loop=0, optimize=True)
    frames[0].save(gs, save_all=True, append_images=frames[1:], duration=durs_slow, loop=0, optimize=True)

    # 2. Contact sheet (2x4 grid + bottom bar with 2x 3D Guard Close-Up + 3D Twist Progression Proof!)
    cols, rows = 4, 2
    band_h = 210
    sheet = Image.new("RGB", (cols * CW, rows * CH + band_h), (242, 244, 248))
    sdr = ImageDraw.Draw(sheet)
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        sheet.paste(fr, (c * CW, r * CH))
        sdr.rectangle([c * CW, r * CH, (c + 1) * CW - 1, (r + 1) * CH - 1], outline=(190, 196, 210), width=1)

    by0 = rows * CH
    sdr.rectangle([0, by0, cols * CW, by0 + band_h], fill=(224, 228, 235))

    # Left: 2x Magnified 3D Guard Close-Up (f04) with clean header bar
    f4 = all_poses[3]
    gx, gy = int(round((f4["head_c"][0] + f4["grip_d"][0]) * 0.5)), int(round(f4["head_c"][1] + 16))
    crop_box = (max(0, gx - 78), max(0, gy - 62), min(CW, gx + 78), min(CH, gy + 70))
    z_img = frames[3].crop(crop_box)
    sc_z = min(310.0 / z_img.width, 168.0 / z_img.height)
    z_big = z_img.resize((int(z_img.width * sc_z), int(z_img.height * sc_z)), Image.Resampling.NEAREST)
    sdr.rectangle([24, by0 + 10, 24 + z_big.width, by0 + 30], fill=(185, 28, 95))
    sdr.text((30, by0 + 14), "3D GUARD CLOSE-UP (f04, +52d)", fill=(255, 255, 255))
    sheet.paste(z_big, (24, by0 + 30))
    sdr.rectangle([24, by0 + 10, 24 + z_big.width, by0 + 30 + z_big.height], outline=(185, 28, 95), width=2)

    # Middle: 3-step 3D Twist Comparison (0d Flat vs +28d Turning vs +52d 3/4 Shield)
    cmp_x0 = 24 + z_big.width + 24
    for ci, (tw_lbl, tw_deg, pt_deg) in enumerate([
        ("0d Flat (Old v1)", 0.0, 0.0),
        ("+30d Turning", 30.0, 18.0),
        ("+52d 3/4 Shield", 52.0, 24.0),
    ]):
        tile = Image.new("RGBA", (150, 190), (234, 236, 239, 255))
        R_demo = make_weapon_rot_matrix(-76.0, tw_deg, pt_deg)
        sc_demo = render_3d_scissors_layer(mesh_3d, R_demo, (68.0, 48.0), 150, 190)
        tile.alpha_composite(sc_demo, (0, 0))
        tdr = ImageDraw.Draw(tile)
        tdr.rectangle([0, 0, 149, 189], outline=(120, 130, 160), width=1)
        tdr.text((8, 6), tw_lbl, fill=(28, 32, 48))
        sheet.paste(tile.convert("RGB"), (cmp_x0 + ci * 158, by0 + 10))

    # Right: Legend & Depth Layering Notes
    tx0 = cmp_x0 + 3 * 158 + 18
    sdr.text((tx0, by0 + 18),
             "TRUE 3D PERSPECTIVE SCISSORS (v2):\n"
             "  - Uses REAL 3D Scissor_Blade_C + D .obj meshes\n"
             "    with perspective projection & 3D metal lighting!\n"
             "  - f01 (behind shoulder, 0d) -> f02 (+30d swing front)\n"
             "    -> f03..f06 (+42d..+52d 3/4 shield + Pitch +24d!)\n"
             "  - Handle rings stay readable in 3/4 perspective\n"
             "    right in front of face; blade foreshortens down!\n\n"
             "TRUE 3D HAND DEPTH LAYERING:\n"
             "  - Far Hand (Amber, L) grips Far Ring C BEHIND blade\n"
             "  - 3D Scissors sit IN FRONT of face & chest\n"
             "  - Near Hand (Cyan, R) grips Near Ring D IN FRONT!",
             fill=(25, 28, 42))

    sheet_out = OUT_DIR / "ol_43head_hurt_stickfigure_sheet_v2.png"
    sheet.save(sheet_out)
    print(f"SAVED {sheet_out.name} ({sheet_out.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {g1.name} ({g1.stat().st_size / 1024:.1f} KB)")
    print(f"SAVED {gs.name} ({gs.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
