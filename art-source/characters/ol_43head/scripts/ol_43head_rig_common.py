"""
OL 4.3-Head — Single Source of Truth Rig & Asset Contract Module (`ol_43head_rig_common.py`)
ALL new OL 4.3-Head animations (Attack 1/2/3, Hit, Jump, etc.) MUST import verified coordinates,
real hand-painted meshes, and hard `[ASSET_CONTRACT_GATE]` assertions from this module.

FORBIDDEN:
  - Never create procedural solid-color capsule arms or procedural ribbon hair.
  - Never re-type side-leg or arm joint coordinates manually.
  - Never skip `verify_asset_contract_gate()` before rendering.
"""
import os
import json
import math
import bpy
from mathutils import Vector, Euler, Matrix

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WORK_DIR = os.path.dirname(_SCRIPT_DIR)
SIDE_DIR = os.path.join(WORK_DIR, "run_side")
REPO_ROOT = os.path.abspath(os.path.join(WORK_DIR, "..", "..", ".."))
SPRITES_DIR = os.path.join(REPO_ROOT, "assets", "sprites", "ol_43head")

with open(os.path.join(WORK_DIR, "ol_meta.json"), "r", encoding="utf-8") as _f:
    META = json.load(_f)
with open(os.path.join(SIDE_DIR, "run_side_meta.json"), "r", encoding="utf-8") as _f:
    SIDE_META = json.load(_f)

S = META["char_canvas"]           # 840
PX_TO_M = META["char_px_to_m"]    # 1.60 / 732
FOOT_Y_PX = float(META["char_foot_y_px"])
CENTER_X_PX = S / 2.0

SIDE_S = SIDE_META["canvas"]      # 1024
SIDE_PX_TO_M = SIDE_META["px_to_m"]
SIDE_ORIG_X, SIDE_ORIG_Y = SIDE_META["origin_px"]

# Exact Unified 240x240 Camera (floor locked at y = 208 across STAY / MOVE / RUN / ATK!)
NATIVE_SIZE = 240
SUPERSAMPLE = 4
RENDER_RES = NATIVE_SIZE * SUPERSAMPLE  # 960x960
ORTHO_SCALE = 1.60 * (NATIVE_SIZE / 116.0)
CAM_Z_CENTER = (ORTHO_SCALE * 0.5) - (32.0 / 116.0) * 1.60
M_PER_SPX = 1.60 / 180.0

# Verified Real Asset Joint Coordinates (SINGLE SOURCE OF TRUTH)
STAY_PELVIS_PX = (428, 480)
STAY_NECK_PX   = (425, 272)
STAY_ARM_NEAR_PX = ((345, 305), (295, 395), (235, 488))  # (sh, el, ha)
STAY_ARM_FAR_PX  = ((502, 308), (550, 398), (605, 488))  # (sh, el, ha)

SIDE_PELVIS_PX = (550, 560)
SIDE_NECK_PX   = (700, 385)
SIDE_LEG_PX    = ((555, 565), (655, 650), (762, 804), (828, 842))  # (hip, kn, an, ft)
LEG_SCALE = 0.785
SIDE_UPPER_SCALE = 0.88

# Empirically verified flat stiletto sole angle (both heel peg AND front ball-of-foot flush on Z=0.000m!)
FLAT_FOOT_WORLD_DEG = +45.0

# Exact local coords on Scissor_Blade_C/D.obj (pivot at 0,0,0; pointing +Z):
LOCAL_GRIP_D = (-0.114, -0.471)  # Right Hand: Blade D elongated 4-finger outer bar
LOCAL_GRIP_C = (+0.101, -0.459)  # Left Hand:  Blade C round thumb-ring outer bar


def px_to_xz(x_px, y_px, flip_x=False):
    if flip_x:
        x_px = S - x_px
    return (x_px - CENTER_X_PX) * PX_TO_M, (FOOT_Y_PX - y_px) * PX_TO_M


def side_px_to_xz(x_px, y_px, flip_x=False):
    if flip_x:
        x_m = ((SIDE_S - x_px) - (SIDE_S - SIDE_ORIG_X)) * SIDE_PX_TO_M
    else:
        x_m = (x_px - SIDE_ORIG_X) * SIDE_PX_TO_M
    z_m = (SIDE_ORIG_Y - y_px) * SIDE_PX_TO_M
    return x_m, z_m


def make_tex_mat(name, tex_path, interp="Closest"):
    assert os.path.exists(tex_path), f"[ASSET_CONTRACT_GATE] Missing texture: {tex_path}"
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    tex.interpolation = interp
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_solid_emit_mat(name, rgba):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = rgba
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def import_part_obj(obj_path, obj_name, col, mats, part_type):
    assert os.path.exists(obj_path), f"[ASSET_CONTRACT_GATE] Missing mesh: {obj_path}"
    bpy.ops.wm.obj_import(filepath=obj_path, forward_axis="Y", up_axis="Z")
    obj = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    obj.name = obj_name
    obj.data.name = obj_name + "_Mesh"
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.clear()
    for m in mats:
        obj.data.materials.append(m)
    obj["part_type"] = part_type
    return obj


def scale_and_shift_mesh(obj, pivot_xz, cur_y, scale_factor, tgt_xz, tgt_y):
    px, pz = pivot_xz
    tx, tz = tgt_xz
    for v in obj.data.vertices:
        v.co.x = tx + (v.co.x - px) * scale_factor
        v.co.y = tgt_y + (v.co.y - cur_y) * scale_factor
        v.co.z = tz + (v.co.z - pz) * scale_factor
    obj.data.update()


def solve_ik_2bone_xz(p0, target, l1, l2, sign, bend_dir=+1.0):
    dx = (target[0] - p0[0]) * sign
    dz = target[1] - p0[1]
    d = math.hypot(dx, dz)
    d_clamped = max(abs(l1 - l2) + 0.004, min(l1 + l2 - 0.002, d))
    base_a = math.atan2(dz, dx)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)))
    ang = math.acos(cos_a)
    j_a = base_a + bend_dir * ang
    jx = p0[0] + sign * l1 * math.cos(j_a)
    jz = p0[1] + l1 * math.sin(j_a)
    ex = p0[0] + sign * d_clamped * math.cos(base_a)
    ez = p0[1] + d_clamped * math.sin(base_a)
    return (jx, jz), (ex, ez)


def bind_2bone_arm(obj, arm_obj, b_up, b_lo, sh_xz, el_xz):
    vg_u = obj.vertex_groups.new(name=b_up)
    vg_l = obj.vertex_groups.new(name=b_lo)
    p_sh = Vector((sh_xz[0], sh_xz[1]))
    p_el = Vector((el_xz[0], el_xz[1]))
    axis = p_el - p_sh
    L = max(1e-4, axis.length)
    u_dir = axis / L
    band = 0.055
    for v in obj.data.vertices:
        d = (Vector((v.co.x, v.co.z)) - p_sh).dot(u_dir)
        t = max(0.0, min(1.0, (d - (L - band)) / (2.0 * band)))
        w_l = t * t * (3.0 - 2.0 * t)
        vg_u.add([v.index], 1.0 - w_l, "REPLACE")
        vg_l.add([v.index], w_l, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mod.use_deform_preserve_volume = True


def bind_leg(obj, arm_obj, b_th, b_sh, b_ft, p_h, p_k, p_a):
    vg_th = obj.vertex_groups.new(name=b_th)
    vg_sh = obj.vertex_groups.new(name=b_sh)
    vg_ft = obj.vertex_groups.new(name=b_ft)
    vh, vk, va = Vector(p_h), Vector(p_k), Vector(p_a)
    u = (va - vh).normalized()
    sk = (vk - vh).dot(u)
    sa = (va - vh).dot(u)
    for v in obj.data.vertices:
        s = (Vector((v.co.x, v.co.z)) - vh).dot(u)
        if s <= sk - 0.05:
            vg_th.add([v.index], 1.0, "REPLACE")
        elif s <= sk + 0.05:
            t = (s - (sk - 0.05)) / 0.10
            w = t * t * (3.0 - 2.0 * t)
            vg_th.add([v.index], 1.0 - w, "REPLACE")
            vg_sh.add([v.index], w, "REPLACE")
        elif s <= sa - 0.025:
            vg_sh.add([v.index], 1.0, "REPLACE")
        elif s <= sa + 0.025:
            t = (s - (sa - 0.025)) / 0.05
            w = t * t * (3.0 - 2.0 * t)
            vg_sh.add([v.index], 1.0 - w, "REPLACE")
            vg_ft.add([v.index], w, "REPLACE")
        else:
            vg_ft.add([v.index], 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mod.use_deform_preserve_volume = True


def verify_asset_contract_gate(arm_near_obj, arm_far_obj, hair_side_objs):
    """
    HARD PRE-RENDER ASSERTION GATE:
    Fails immediately with AssertionError if any arm or side-hair uses procedural solid colors
    instead of the real hand-painted `*_tex_3d_band.png` / `HairBack_Side_tex_3d.png` textures!
    """
    def _check_tex(obj, expected_substr):
        assert len(obj.data.materials) >= 1, f"[ASSET_CONTRACT_GATE] {obj.name} has no materials!"
        mat = obj.data.materials[0]
        tex_nodes = [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None]
        assert len(tex_nodes) >= 1, (
            f"[ASSET_CONTRACT_GATE] FORBIDDEN procedural/solid material on {obj.name}! "
            f"MUST use real hand-painted texture containing '{expected_substr}'!"
        )
        fpath = tex_nodes[0].image.filepath.replace("\\", "/")
        assert expected_substr in fpath, (
            f"[ASSET_CONTRACT_GATE] {obj.name} texture '{fpath}' does not contain '{expected_substr}'!"
        )

    _check_tex(arm_near_obj, "Arm_Near_tex_3d_band.png")
    _check_tex(arm_far_obj,  "Arm_Far_tex_3d_band.png")
    for hobj in hair_side_objs:
        _check_tex(hobj, "HairBack_Side_tex_3d.png")
    print("[ASSET_CONTRACT_GATE] PASS: Real hand-painted Arms (tex_3d_band) & Side Hair (HairBack_Side_tex_3d) verified!")


def sculpt_slender_scissor_blade(obj, width_scale=0.60, len_scale=1.12):
    """
    D1 Slender Sci-Fi Blade Sculpt: smoothly narrows blade width (0.60x) and elongates blade (1.12x)
    with a crisp tip taper ONLY above pivot (z > 0.04m). Pivot and handle rings (z <= 0.04m) remain
    100% untouched so LOCAL_GRIP_D and LOCAL_GRIP_C stay exact to 0.0000m!
    """
    for v in obj.data.vertices:
        if v.co.z > 0.04:
            t = min(1.0, (v.co.z - 0.04) / 0.14)
            s_smooth = t * t * (3.0 - 2.0 * t)
            tip_t = max(0.0, (v.co.z - 0.35) / 0.42)
            w_fac = 1.0 + (width_scale - 1.0) * s_smooth - 0.10 * tip_t * s_smooth
            v.co.x *= max(0.45, w_fac)
            v.co.z = 0.04 + (v.co.z - 0.04) * (1.0 + (len_scale - 1.0) * s_smooth)
    obj.data.update()


def make_3d_steel_mat(name, tex_path, sign=1.0):
    """
    Hand-painted D1 sci-fi steel texture + subtle 3D directional normal shading so
    bevels, blade spine thickness, and 3/4 perspective pop cleanly at 240px!
    """
    assert os.path.exists(tex_path), f"[ASSET_CONTRACT_GATE] Missing texture: {tex_path}"
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    tex.interpolation = "Closest"
    tex.extension = "EXTEND"

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    lvec = Vector((0.46 * sign, -0.74, 0.49)).normalized()
    dot.inputs[1].default_value = (lvec.x, lvec.y, lvec.z)
    nt.links.new(geom.outputs["Normal"], dot.inputs[0])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = -0.25
    map_r.inputs["From Max"].default_value = 1.0
    map_r.inputs["To Min"].default_value = 0.64
    map_r.inputs["To Max"].default_value = 1.12
    nt.links.new(dot.outputs["Value"], map_r.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(tex.outputs["Color"], mul.inputs[0])
    nt.links.new(map_r.outputs["Result"], mul.inputs["Scale"])

    nt.links.new(mul.outputs["Vector"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def create_scifi_pivot_hub(name, col):
    """D1 stepped dark-titanium CNC rotary capacitor pivot hub (dark flange + cyan core + hex nut + silver pin)."""
    import bmesh
    mat_dark_ti = make_solid_emit_mat(f"{name}_DarkTi", (0.11, 0.13, 0.18, 1.0))
    mat_gunmet  = make_solid_emit_mat(f"{name}_Gunmet", (0.24, 0.28, 0.36, 1.0))
    mat_cyan    = make_solid_emit_mat(f"{name}_Cyan",   (0.28, 0.94, 1.00, 1.0))
    mat_silver  = make_solid_emit_mat(f"{name}_Silver", (0.78, 0.86, 0.94, 1.0))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    rot_x = Matrix.Rotation(math.radians(90), 4, "X")
    r0 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.050, radius2=0.048, depth=0.040, matrix=rot_x)
    for v in r0["verts"]:
        for f in v.link_faces: f.material_index = 0
    r1 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.039, radius2=0.039, depth=0.046, matrix=rot_x)
    for v in r1["verts"]:
        for f in v.link_faces: f.material_index = 2
    r2 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.030, radius2=0.028, depth=0.054, matrix=rot_x)
    for v in r2["verts"]:
        for f in v.link_faces: f.material_index = 1
    r3 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.012, radius2=0.012, depth=0.060, matrix=rot_x)
    for v in r3["verts"]:
        for f in v.link_faces: f.material_index = 3
    bm.to_mesh(mesh)
    bm.free()
    for m in (mat_dark_ti, mat_gunmet, mat_cyan, mat_silver):
        obj.data.materials.append(m)
    obj["part_type"] = "Scissor_Pivot"
    return obj
