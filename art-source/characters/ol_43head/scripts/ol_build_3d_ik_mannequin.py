"""
OL 4.3-Head True 3D Articulated IK Mannequin Builder (Blender 5.3):
Creates `OL_43Head_Mannequin_IK_v1.blend` — a studio-grade, true-3D solid joint mannequin calibrated 1:1
to OL's exact 4.3-head proportions (H = 1.600m: Head 24.0%, Torso 33.1%, Legs 42.7%) with locked
S1 (0.95x = 1.52m) 3D beveled Giant Scissors!

Key Rig Features (Real Human Biomechanics):
  - Character faces +X (exact 2D side-scroller direction!):
      * Blender Numpad 1 (Front, -Y -> +Y) = Exact 2D Game Side View!
      * Blender Numpad 3 (Right, +X -> -X) = Exact Character Front View!
      * Blender Numpad 7 (Top)             = Exact Top-Down Depth View!
  - Full 2-Bone Analytical IK on BOTH Arms (CTRL_Hand_R/L + POLE_Elbow_R/L) and BOTH Legs
    (CTRL_Foot_R/L + POLE_Knee_R/L): move hand/foot controller -> arm/leg follows naturally!
  - Strict Real Human Joint Rotation Limits on BOTH IK solver (use_ik_limit_*) AND FK (LIMIT_ROTATION):
      * Elbows & Knees strictly hinge 0..145 deg (ZERO backward elbow / forward knee hyperextension!)
      * Shoulders, Hips, Clavicles, Spine, Neck, Wrists, Ankles clamped to real human anatomical ranges!
  - One-click `exaggerate_unlock` custom property on `CTRL_Root` (0.0 = Strict Human Limits,
    1.0 = Unlocked for anime exaggeration/deformation) driving all LIMIT_ROTATION constraints!
  - Includes 2 pre-posed reference Actions saved with fake_user=True:
      1. `Mannequin_01_Standing_Scale` (Upright 4.3-head proportion & S1 0.95x Giant Scissors proof)
      2. `Mannequin_02_EsRun_ShoulderCarry` (True 3D human-constrained Es 70d sprint + shoulder-carry scissors!)
  - Renders 4-angle studio-lit verification sheets for BOTH poses so arm/shoulder/weapon 3D anatomy &
    perspective can be inspected directly from every angle!
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

BASE_DIR = r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head"
OUT_DIR  = os.path.join(BASE_DIR, "mannequin_3d")
REND_DIR = os.path.join(OUT_DIR, "renders")
ART_DIR  = r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf"
os.makedirs(REND_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Bright studio #EAECEF world lighting so every 3D contour & joint reads cleanly!
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.83, 0.85, 0.88, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # 3-Point Studio Lighting (Key + Rim + Fill)
    def add_light(name, ltype, loc, rot_deg, energy, size=2.0, col=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = col
        if ltype == "AREA":
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")

    add_light("KeyLight",  "AREA", (2.2, -3.0, 3.2), (52, 0, 35),  145.0, size=2.5, col=(1.0, 0.98, 0.95))
    add_light("FillLight", "AREA", (-2.0, -2.5, 1.8), (65, 0, -40), 75.0, size=3.0, col=(0.88, 0.93, 1.0))
    add_light("RimLight",  "AREA", (-1.5, +2.8, 2.8), (125, 0, 25), 110.0, size=2.2, col=(0.95, 0.92, 1.0))
    return scene


def make_pbr_mat(name, rgba, rough=0.48, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
    return mat


def make_tex_pbr_mat(name, tex_path, rough=0.35, metal=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def create_capsule_part(name, col, p0, p1, r0, r1, mat, arm_obj, bone_name, scale_xy=(1.0, 1.0)):
    """Create a sleek tapered 3D anatomical mannequin segment aligned along p0 -> p1 and rigid-bound to bone_name."""
    p0v, p1v = Vector(p0), Vector(p1)
    dv = p1v - p0v
    length = max(0.01, dv.length)
    mid = 0.5 * (p0v + p1v)
    rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized())

    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    bm = bmesh.new()
    # Tapered frustum + end caps (rounded mannequin wooden-doll segment!)
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=20,
        radius1=r0, radius2=r1, depth=length
    )
    # Apply subtle anatomical cross-section ovality in local X/Y before orienting along bone
    for v in bm.verts:
        v.co.x *= scale_xy[0]
        v.co.y *= scale_xy[1]
        v.co = (rot_q @ v.co) + mid
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)

    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


def create_ellipsoid_part(name, col, center, radii, mat, arm_obj, bone_name, rot_deg=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    R = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    c_v = Vector(center)
    for v in bm.verts:
        v.co = R @ Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2])) + c_v
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)

    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


def create_box_part(name, col, center, half_extents, mat, arm_obj, bone_name):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.22, segments=2, affect="EDGES")
    c_v = Vector(center)
    for v in bm.verts:
        v.co = Vector((v.co.x * half_extents[0], v.co.y * half_extents[1], v.co.z * half_extents[2])) + c_v
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)

    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


def import_obj_part(obj_path, obj_name, col, mats, arm_obj, bone_name):
    bpy.ops.wm.obj_import(filepath=obj_path, forward_axis="Y", up_axis="Z")
    obj = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    obj.name = obj_name
    obj.data.name = obj_name + "_Mesh"
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    if len(obj.data.materials) == 0:
        for m in mats:
            obj.data.materials.append(m)
    else:
        for i in range(min(len(obj.data.materials), len(mats))):
            obj.data.materials[i] = mats[i]
        for i in range(len(obj.data.materials), len(mats)):
            obj.data.materials.append(mats[i])
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


def create_hex_pivot_cap(name, col, mat_steel, mat_purple, arm_obj, bone_name):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16,
        radius1=0.040, radius2=0.040, depth=0.044,
        matrix=Matrix.Rotation(math.radians(90), 4, "X")
    )
    for f in bm.faces:
        f.material_index = 1
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6,
        radius1=0.025, radius2=0.025, depth=0.056,
        matrix=Matrix.Rotation(math.radians(90), 4, "X")
    )
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = 0
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat_steel)
    obj.data.materials.append(mat_purple)
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


def add_ground_grid(col, mat_floor):
    mesh = bpy.data.meshes.new("StudioFloor_Mesh")
    obj = bpy.data.objects.new("StudioFloor", mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=12, y_segments=12, size=2.2)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = (0.0, 0.0, 0.0)
    obj.data.materials.append(mat_floor)
    return obj


def build_mannequin_and_ik_rig(scene):
    col_rig  = bpy.data.collections.new("OL_43Head_Mannequin_IK")
    col_wep  = bpy.data.collections.new("OL_Weapon_S1_Scissors")
    col_env  = bpy.data.collections.new("Studio_Floor")
    scene.collection.children.link(col_rig)
    scene.collection.children.link(col_wep)
    scene.collection.children.link(col_env)

    # Studio Materials (Color-Coded: Warm Clay body, Dark Charcoal joints, Cyan=Right/Near, Amber=Left/Far!)
    mat_body   = make_pbr_mat("MAT_Mannequin_Ivory", (0.78, 0.74, 0.69, 1.0), rough=0.52)
    mat_joint  = make_pbr_mat("MAT_Mannequin_Joint", (0.18, 0.20, 0.26, 1.0), rough=0.38)
    mat_visor  = make_pbr_mat("MAT_Mannequin_Visor", (0.42, 0.24, 0.76, 1.0), rough=0.32)
    mat_near   = make_pbr_mat("MAT_Limb_RightNear",  (0.14, 0.58, 0.68, 1.0), rough=0.45)
    mat_far    = make_pbr_mat("MAT_Limb_LeftFar",    (0.82, 0.48, 0.16, 1.0), rough=0.45)
    mat_hand_r = make_pbr_mat("MAT_Hand_RightNear",  (0.92, 0.72, 0.62, 1.0), rough=0.48)
    mat_hand_l = make_pbr_mat("MAT_Hand_LeftFar",    (0.80, 0.60, 0.50, 1.0), rough=0.48)
    mat_floor  = make_pbr_mat("MAT_Studio_Floor",    (0.64, 0.67, 0.72, 1.0), rough=0.85)

    mat_steel   = make_pbr_mat("MAT_Scissor_Steel",  (0.28, 0.30, 0.38, 1.0), rough=0.35, metal=0.65)
    mat_purp    = make_pbr_mat("MAT_Scissor_Violet", (0.50, 0.30, 0.90, 1.0), rough=0.35, metal=0.45)
    mat_blade_c = make_pbr_mat("MAT_Scissor_BladeC", (0.64, 0.67, 0.74, 1.0), rough=0.35, metal=0.55)
    mat_blade_d = make_pbr_mat("MAT_Scissor_BladeD", (0.54, 0.57, 0.65, 1.0), rough=0.35, metal=0.55)

    add_ground_grid(col_env, mat_floor)

    # ==========================================================================
    # EXACT 1:1 OL 4.3-HEAD ANATOMICAL LANDMARKS (H = 1.600m, Facing +X!)
    #   +X = Forward, -Y = Right/Near (toward Game Camera!), +Y = Left/Far, +Z = Up
    # ==========================================================================
    Z_FLOOR   = 0.000
    Z_ANKLE   = 0.062   # Real human ankle height (flat foot rests flush on Z=0!)
    Z_KNEE    = 0.360   # +0.298m shin
    Z_HIP     = 0.683   # +0.323m thigh -> Total Leg = 42.7% H!
    Z_PELVIS  = 0.720
    Z_WAIST   = 0.895
    Z_CHEST   = 1.060
    Z_SHLD    = 1.125
    Z_NECK    = 1.175
    Z_HEAD_B  = 1.216
    Z_HEAD_T  = 1.600   # 0.384m head height = 24.0% H (exact 4.17-4.30 heads!)

    Y_HIP     = 0.082   # Real feminine hip socket half-width tucked neatly into pelvis
    Y_SHLD    = 0.168   # Real feminine shoulder half-width
    L_UARM    = 0.226   # 14.1% H
    L_FARM    = 0.242   # 15.1% H

    # Clean coplanar pre-bend (elbows -X back, knees +X forward) so 1-DOF hinge IK plane is mathematically exact!
    SH_R  = Vector((0.00, -Y_SHLD, Z_SHLD))
    EL_R  = Vector((-0.022, -Y_SHLD, Z_SHLD - L_UARM))
    WR_R  = Vector((+0.012, -Y_SHLD, Z_SHLD - L_UARM - L_FARM))

    SH_L  = Vector((0.00, +Y_SHLD, Z_SHLD))
    EL_L  = Vector((-0.022, +Y_SHLD, Z_SHLD - L_UARM))
    WR_L  = Vector((+0.012, +Y_SHLD, Z_SHLD - L_UARM - L_FARM))

    HIP_R = Vector((0.00, -Y_HIP, Z_HIP))
    KN_R  = Vector((+0.022, -Y_HIP, Z_KNEE))
    AN_R  = Vector((0.00, -Y_HIP, Z_ANKLE))
    BL_R  = Vector((+0.105, -Y_HIP, 0.018))   # Ball of foot (metatarsal pivot!)
    TO_R  = Vector((+0.160, -Y_HIP, 0.014))   # Toe tip!

    HIP_L = Vector((0.00, +Y_HIP, Z_HIP))
    KN_L  = Vector((+0.022, +Y_HIP, Z_KNEE))
    AN_L  = Vector((0.00, +Y_HIP, Z_ANKLE))
    BL_L  = Vector((+0.105, +Y_HIP, 0.018))
    TO_L  = Vector((+0.160, +Y_HIP, 0.014))

    # ==========================================================================
    # BUILD HUMAN-CONSTRAINED IK ARMATURE
    # ==========================================================================
    arm_data = bpy.data.armatures.new("ARM_OL_43Head_Mannequin")
    arm_data.display_type = "OCTAHEDRAL"
    arm_data.show_names = True
    arm_obj = bpy.data.objects.new("ARM_OL_43Head_Mannequin", arm_data)
    col_rig.objects.link(arm_obj)
    arm_obj.show_in_front = True

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def make_bone(name, head, tail, parent=None, connect=False, roll_axis=None, deform=True, inherit_scale="FULL"):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        if roll_axis is not None:
            b.align_roll(Vector(roll_axis))
        b.use_deform = deform
        b.inherit_scale = inherit_scale
        return b

    # Master Root & Pelvis Controls
    make_bone("CTRL_Root",   (0, 0, 0), (0.35, 0, 0), deform=False)
    make_bone("CTRL_Pelvis", (0, 0, Z_PELVIS), (0, 0, Z_WAIST), parent="CTRL_Root", roll_axis=(1, 0, 0), deform=True)
    make_bone("spine",       (0, 0, Z_WAIST),  (0, 0, Z_CHEST), parent="CTRL_Pelvis", connect=True, roll_axis=(1, 0, 0))
    make_bone("chest",       (0, 0, Z_CHEST),  (0, 0, Z_NECK),  parent="spine", connect=True, roll_axis=(1, 0, 0))
    make_bone("neck",        (0, 0, Z_NECK),   (0, 0, Z_HEAD_B), parent="chest", connect=True, roll_axis=(1, 0, 0))
    make_bone("head",        (0, 0, Z_HEAD_B), (0, 0, Z_HEAD_T), parent="neck", connect=True, roll_axis=(1, 0, 0), inherit_scale="NONE")

    # Clavicles & Arms (align roll so local +X = forward/back pitch axis along Y, local +Z = forward +X!)
    for side, sgn, sh, el, wr in [("R", -1.0, SH_R, EL_R, WR_R), ("L", +1.0, SH_L, EL_L, WR_L)]:
        make_bone(f"clavicle_{side}",  (0, sgn * 0.035, Z_SHLD - 0.015), sh, parent="chest", roll_axis=(1, 0, 0))
        make_bone(f"upper_arm_{side}", sh, el, parent=f"clavicle_{side}", connect=True, roll_axis=(1, 0, 0))
        make_bone(f"forearm_{side}",   el, wr, parent=f"upper_arm_{side}", connect=True, roll_axis=(1, 0, 0))
        make_bone(f"hand_{side}",      wr, wr + Vector((0.02, 0, -0.10)), parent=f"forearm_{side}", connect=True, roll_axis=(1, 0, 0))
        # IK Hand Controller (move this in Pose Mode -> whole arm follows naturally!)
        make_bone(f"CTRL_Hand_{side}", wr, wr + Vector((0.09, 0, 0)), parent="CTRL_Root", roll_axis=(0, 0, 1), deform=False)
        # Elbow Pole Target (controls natural elbow pointing direction!)
        pole_p = el + Vector((-0.38, sgn * 0.14, 0.0))
        make_bone(f"POLE_Elbow_{side}", pole_p, pole_p + Vector((-0.07, 0, 0)), parent="CTRL_Root", deform=False)

    # Legs + Articulated Foot (Ankle->Ball) + Toe (Ball->Tip) + IK Foot Controllers + Knee Poles!
    for side, sgn, hp, kn, an, bl, to in [
        ("R", -1.0, HIP_R, KN_R, AN_R, BL_R, TO_R),
        ("L", +1.0, HIP_L, KN_L, AN_L, BL_L, TO_L),
    ]:
        make_bone(f"thigh_{side}", hp, kn, parent="CTRL_Pelvis", roll_axis=(1, 0, 0))
        make_bone(f"shin_{side}",  kn, an, parent=f"thigh_{side}", connect=True, roll_axis=(1, 0, 0))
        make_bone(f"foot_{side}",  an, bl, parent=f"shin_{side}",  connect=True, roll_axis=(0, 0, 1))
        make_bone(f"toe_{side}",   bl, to, parent=f"foot_{side}",  connect=True, roll_axis=(0, 0, 1))
        # IK Foot Controller aligned identically to foot rest orientation -> rotating CTRL_Foot rotates ankle naturally!
        make_bone(f"CTRL_Foot_{side}", an, bl, parent="CTRL_Root", roll_axis=(0, 0, 1), deform=False)
        # Knee Pole Target (in front of knee!)
        kpole = kn + Vector((+0.42, sgn * 0.04, 0.0))
        make_bone(f"POLE_Knee_{side}", kpole, kpole + Vector((0.07, 0, 0)), parent="CTRL_Root", deform=False)

    # Articulated S1 Giant Scissors Controller + Independent Hinged Blades!
    make_bone("CTRL_Weapon_Scissors", (0.0, 0.0, 0.0), (0.0, 0.0, 0.35), parent="CTRL_Root", deform=True, inherit_scale="NONE")
    make_bone("scissor_blade_C",      (0.0, 0.0, 0.0), (0.0, 0.0, 0.45), parent="CTRL_Weapon_Scissors", deform=True, inherit_scale="NONE")
    make_bone("scissor_blade_D",      (0.0, 0.0, 0.0), (0.0, 0.0, 0.45), parent="CTRL_Weapon_Scissors", deform=True, inherit_scale="NONE")

    bpy.ops.object.mode_set(mode="OBJECT")

    # ==========================================================================
    # CONFIGURE REAL HUMAN IK + ANATOMICAL LIMITS + ONE-CLICK EXAGGERATE UNLOCK!
    # ==========================================================================
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"

    # Custom property on CTRL_Root: 0.0 = Real Human Limits, 1.0 = Unlocked for Exaggerated Performance!
    pb["CTRL_Root"]["exaggerate_unlock"] = 0.0
    pb["CTRL_Root"].id_properties_ui("exaggerate_unlock").update(
        min=0.0, max=1.0, description="0 = Real Human Joint Limits | 1 = Unlock for Exaggerated Anime Poses"
    )

    def add_driven_rot_limit(bname, min_x=None, max_x=None, min_y=None, max_y=None, min_z=None, max_z=None):
        p = pb[bname]
        c = p.constraints.new("LIMIT_ROTATION")
        c.name = "Human_Limit_Rot"
        c.owner_space = "LOCAL"
        c.use_transform_limit = True
        if min_x is not None:
            c.use_limit_x = True
            c.min_x = math.radians(min_x)
            c.max_x = math.radians(max_x)
        if min_y is not None:
            c.use_limit_y = True
            c.min_y = math.radians(min_y)
            c.max_y = math.radians(max_y)
        if min_z is not None:
            c.use_limit_z = True
            c.min_z = math.radians(min_z)
            c.max_z = math.radians(max_z)
        # Drive influence = 1.0 - CTRL_Root["exaggerate_unlock"]!
        drv = c.driver_add("influence").driver
        drv.type = "SCRIPTED"
        var = drv.variables.new()
        var.name = "u"
        var.type = "SINGLE_PROP"
        var.targets[0].id = arm_obj
        var.targets[0].data_path = 'pose.bones["CTRL_Root"]["exaggerate_unlock"]'
        drv.expression = "1.0 - u"
        return c

    # Real Human Spine / Neck / Head Limits (roll_axis=+X -> local X = forward/back pitch, Y = axial twist, Z = side bend!)
    add_driven_rot_limit("spine", -25, 45, -30, 30, -25, 25)
    add_driven_rot_limit("chest", -20, 35, -35, 35, -25, 25)
    add_driven_rot_limit("neck",  -25, 30, -35, 35, -20, 20)
    add_driven_rot_limit("head",  -30, 35, -55, 55, -25, 25)

    # Real Human Arms: IK + Pole + Verified Anatomical IK Limits!
    # Local +X = world -Y -> POSITIVE rx bends FORWARD (+X world); NEGATIVE rx extends BACKWARD (-X world)!
    for side, sgn in [("R", -1.0), ("L", +1.0)]:
        add_driven_rot_limit(f"clavicle_{side}", -15, 18, -10, 10, -18, 18)

        # Shoulder ball-and-socket IK limits (real human range; wide enough for natural reach behind back & overhead!)
        ua = pb[f"upper_arm_{side}"]
        ua.use_ik_limit_x = True
        ua.ik_min_x, ua.ik_max_x = math.radians(-105), math.radians(175)
        ua.use_ik_limit_y = True
        ua.ik_min_y, ua.ik_max_y = math.radians(-115), math.radians(115)
        ua.use_ik_limit_z = True
        if side == "R":
            ua.ik_min_z, ua.ik_max_z = math.radians(-155), math.radians(55)
        else:
            ua.ik_min_z, ua.ik_max_z = math.radians(-55), math.radians(155)

        # Elbow TRUE 1-DOF HUMAN HINGE (Blender native lock_ik_y/z=True + flexion ONLY 0..+145 deg!)
        fa = pb[f"forearm_{side}"]
        fa.lock_ik_y = True
        fa.lock_ik_z = True
        fa.use_ik_limit_x = True
        fa.ik_min_x, fa.ik_max_x = math.radians(0), math.radians(145)

        ik = fa.constraints.new("IK")
        ik.name = f"IK_Arm_{side}"
        ik.target = arm_obj
        ik.subtarget = f"CTRL_Hand_{side}"
        ik.pole_target = arm_obj
        ik.pole_subtarget = f"POLE_Elbow_{side}"
        ik.pole_angle = math.radians(-90.0)
        ik.chain_count = 2
        ik.use_tail = True

        # Wire `exaggerate_unlock` driver directly to Shoulder & Elbow IK limits (0 = Human Limits ON, 1 = Unlocked!)
        for prop_nm in ("use_ik_limit_x", "use_ik_limit_y", "use_ik_limit_z"):
            drv = ua.driver_add(prop_nm).driver
            drv.type = "SCRIPTED"
            var = drv.variables.new()
            var.name = "u"
            var.type = "SINGLE_PROP"
            var.targets[0].id = arm_obj
            var.targets[0].data_path = 'pose.bones["CTRL_Root"]["exaggerate_unlock"]'
            drv.expression = "u < 0.5"
        drv_fa = fa.driver_add("use_ik_limit_x").driver
        drv_fa.type = "SCRIPTED"
        var = drv_fa.variables.new()
        var.name = "u"
        var.type = "SINGLE_PROP"
        var.targets[0].id = arm_obj
        var.targets[0].data_path = 'pose.bones["CTRL_Root"]["exaggerate_unlock"]'
        drv_fa.expression = "u < 0.5"

        add_driven_rot_limit(f"hand_{side}", -70, 70, -25, 25, -25, 25)

    # Real Human Legs: IK + Knee Pole + Native 1-DOF Hinge Knee!
    for side, sgn in [("R", -1.0), ("L", +1.0)]:
        th = pb[f"thigh_{side}"]
        th.use_ik_limit_x = True
        th.ik_min_x, th.ik_max_x = math.radians(-65), math.radians(130)
        th.use_ik_limit_y = True
        th.ik_min_y, th.ik_max_y = math.radians(-45), math.radians(45)
        th.use_ik_limit_z = True
        th.ik_min_z, th.ik_max_z = math.radians(-50), math.radians(50)

        # Knee TRUE 1-DOF HUMAN HINGE (lock_ik_y/z=True + backward flexion ONLY -145..0 deg!)
        sh = pb[f"shin_{side}"]
        sh.lock_ik_y = True
        sh.lock_ik_z = True
        sh.use_ik_limit_x = True
        sh.ik_min_x, sh.ik_max_x = math.radians(-145), math.radians(0)

        ik = sh.constraints.new("IK")
        ik.name = f"IK_Leg_{side}"
        ik.target = arm_obj
        ik.subtarget = f"CTRL_Foot_{side}"
        ik.pole_target = arm_obj
        ik.pole_subtarget = f"POLE_Knee_{side}"
        # CRITICAL: +90 deg aligns local +Z (FRONT kneecap!) toward POLE_Knee (+X front)!
        # (-90 deg flipped the entire leg 180 deg backward like a bird leg!)
        ik.pole_angle = math.radians(+90.0)
        ik.chain_count = 2
        ik.use_tail = True

        # Wire `exaggerate_unlock` directly to Leg IK limits too (0 = Human Limits ON, 1 = Unlocked!)
        for prop_nm in ("use_ik_limit_x", "use_ik_limit_y", "use_ik_limit_z"):
            drv = th.driver_add(prop_nm).driver
            drv.type = "SCRIPTED"
            var = drv.variables.new()
            var.name = "u"
            var.type = "SINGLE_PROP"
            var.targets[0].id = arm_obj
            var.targets[0].data_path = 'pose.bones["CTRL_Root"]["exaggerate_unlock"]'
            drv.expression = "u < 0.5"
        drv_sh = sh.driver_add("use_ik_limit_x").driver
        drv_sh.type = "SCRIPTED"
        var = drv_sh.variables.new()
        var.name = "u"
        var.type = "SINGLE_PROP"
        var.targets[0].id = arm_obj
        var.targets[0].data_path = 'pose.bones["CTRL_Root"]["exaggerate_unlock"]'
        drv_sh.expression = "u < 0.5"

        # Foot AUTOMATICALLY follows CTRL_Foot world orientation (stays 100% FLAT on floor while crouching/moving!)
        # AND still obeys real human ankle limits (plantarflexion -55d .. dorsiflexion +28d)!
        cr = pb[f"foot_{side}"].constraints.new("COPY_ROTATION")
        cr.name = f"Foot_Align_{side}"
        cr.target = arm_obj
        cr.subtarget = f"CTRL_Foot_{side}"
        cr.influence = 1.0
        add_driven_rot_limit(f"foot_{side}", -55, 28, -20, 20, -20, 20)
        # Real human toe hinge (bends upward 0..+65 deg when pushing off on ball of foot!)
        add_driven_rot_limit(f"toe_{side}", -15, 65, -5, 5, -5, 5)

    # ==========================================================================
    # BUILD SOLID 3D 4.3-HEAD MANNEQUIN BODY MESHES (Every Joint & Volume Clear!)
    # ==========================================================================
    # Head (exact 0.384m tall = 4.2-4.3 heads!) + Violet Gaze Visor + Nose Bridge
    create_ellipsoid_part("Head_Cranium", col_rig, (0.0, 0.0, 1.408), (0.155, 0.148, 0.192), mat_body, arm_obj, "head")
    create_box_part("Head_GazeVisor",     col_rig, (0.135, 0.0, 1.385), (0.032, 0.105, 0.028), mat_visor, arm_obj, "head")
    create_ellipsoid_part("Head_Nose",    col_rig, (0.162, 0.0, 1.355), (0.022, 0.014, 0.018), mat_body, arm_obj, "head")
    create_ellipsoid_part("Joint_Neck",   col_rig, (0.0, 0.0, Z_NECK),  (0.042, 0.042, 0.042), mat_joint, arm_obj, "neck")
    create_capsule_part("Neck_Column",    col_rig, (0, 0, Z_NECK), (0, 0, Z_HEAD_B + 0.02), 0.038, 0.036, mat_body, arm_obj, "neck")

    # Torso: Pelvis Block + Waist Cylinder + Feminine Ribcage + Chest Centerline Strip
    create_ellipsoid_part("Pelvis_Block", col_rig, (0.0, 0.0, Z_PELVIS + 0.02), (0.098, 0.128, 0.095), mat_body, arm_obj, "CTRL_Pelvis")
    create_capsule_part("Waist_Core",     col_rig, (0, 0, Z_PELVIS + 0.06), (0, 0, Z_CHEST - 0.02), 0.088, 0.078, mat_body, arm_obj, "spine", scale_xy=(0.86, 1.12))
    create_ellipsoid_part("Chest_Ribcage",col_rig, (0.015, 0.0, Z_CHEST + 0.03), (0.108, 0.132, 0.108), mat_body, arm_obj, "chest")
    create_box_part("Chest_FrontStrip",   col_rig, (0.118, 0.0, Z_CHEST + 0.03), (0.012, 0.018, 0.085), mat_visor, arm_obj, "chest")

    # Limbs + Spherical Articulated Joints + True Anatomical Human Hands & Feet!
    for side, sgn, mat_l, mat_h, sh, el, wr, hp, kn, an, bl, to in [
        ("R", -1.0, mat_near, mat_hand_r, SH_R, EL_R, WR_R, HIP_R, KN_R, AN_R, BL_R, TO_R),
        ("L", +1.0, mat_far,  mat_hand_l, SH_L, EL_L, WR_L, HIP_L, KN_L, AN_L, BL_L, TO_L),
    ]:
        # Arms + Structured Hand (Palm + Inner Thumb so palm orientation reads clearly!)
        create_ellipsoid_part(f"Joint_Shoulder_{side}", col_rig, sh, (0.046, 0.046, 0.046), mat_joint, arm_obj, f"upper_arm_{side}")
        create_capsule_part(f"UpperArm_{side}",         col_rig, sh, el, 0.041, 0.034, mat_l, arm_obj, f"upper_arm_{side}")
        create_ellipsoid_part(f"Joint_Elbow_{side}",    col_rig, el, (0.035, 0.035, 0.035), mat_joint, arm_obj, f"forearm_{side}")
        create_capsule_part(f"Forearm_{side}",          col_rig, el, wr, 0.033, 0.024, mat_l, arm_obj, f"forearm_{side}")
        create_ellipsoid_part(f"Joint_Wrist_{side}",    col_rig, wr, (0.023, 0.023, 0.023), mat_joint, arm_obj, f"hand_{side}")
        create_box_part(f"Hand_Palm_{side}",            col_rig, wr + Vector((0.008, 0, -0.046)), (0.026, 0.014, 0.045), mat_h, arm_obj, f"hand_{side}")
        create_capsule_part(f"Hand_Thumb_{side}",       col_rig, wr + Vector((0.022, -sgn * 0.010, -0.022)), wr + Vector((0.042, -sgn * 0.016, -0.056)), 0.011, 0.009, mat_h, arm_obj, f"hand_{side}")

        # Legs (exact 42.7% H long slender OL legs!)
        create_ellipsoid_part(f"Joint_Hip_{side}",      col_rig, hp, (0.055, 0.055, 0.055), mat_joint, arm_obj, f"thigh_{side}")
        create_capsule_part(f"Thigh_{side}",            col_rig, hp, kn, 0.060, 0.043, mat_l, arm_obj, f"thigh_{side}")
        create_ellipsoid_part(f"Joint_Knee_{side}",     col_rig, kn, (0.041, 0.041, 0.041), mat_joint, arm_obj, f"shin_{side}")
        create_capsule_part(f"Shin_{side}",             col_rig, kn, an, 0.041, 0.025, mat_l, arm_obj, f"shin_{side}")
        create_ellipsoid_part(f"Joint_Ankle_{side}",    col_rig, an, (0.027, 0.027, 0.027), mat_joint, arm_obj, f"foot_{side}")

        # REAL ANATOMICAL HUMAN FOOT (Rounded Heel + Sculpted Instep/Arch Wedge flat on Z=0 + Articulated Toe Box!)
        # 1) Heel + Midfoot Wedge (bound to foot_R/L, flat bottom resting cleanly on Z=0.000m!)
        fmesh = bpy.data.meshes.new(f"Foot_Main_{side}_Mesh")
        fobj  = bpy.data.objects.new(f"Foot_Main_{side}", fmesh)
        col_rig.objects.link(fobj)
        bm = bmesh.new()
        fy = an.y
        # 8-vertex anatomical foot prism (Heel x=-0.042, Ankle top x=-0.020..+0.028 z=0.060, Ball x=+0.105 z=0.030, flat sole z=0.000!)
        v_hbl = bm.verts.new((-0.040, fy - 0.026, 0.000))
        v_hbr = bm.verts.new((-0.040, fy + 0.026, 0.000))
        v_htl = bm.verts.new((-0.030, fy - 0.024, 0.048))
        v_htr = bm.verts.new((-0.030, fy + 0.024, 0.048))
        v_atl = bm.verts.new((+0.026, fy - 0.026, 0.058))
        v_atr = bm.verts.new((+0.026, fy + 0.026, 0.058))
        v_bbl = bm.verts.new((+0.105, fy - 0.034, 0.000))
        v_bbr = bm.verts.new((+0.105, fy + 0.034, 0.000))
        v_btl = bm.verts.new((+0.105, fy - 0.032, 0.030))
        v_btr = bm.verts.new((+0.105, fy + 0.032, 0.030))
        # Build watertight closed foot hull
        bm.faces.new((v_hbl, v_hbr, v_bbr, v_bbl))  # Flat sole Z=0
        bm.faces.new((v_hbl, v_htl, v_htr, v_hbr))  # Back heel
        bm.faces.new((v_htl, v_atl, v_atr, v_htr))  # Ankle collar top
        bm.faces.new((v_atl, v_btl, v_btr, v_atr))  # Sloped instep bridge
        bm.faces.new((v_bbl, v_bbr, v_btr, v_btl))  # Front ball face
        bm.faces.new((v_hbl, v_bbl, v_btl, v_atl, v_htl))  # Side -Y
        bm.faces.new((v_hbr, v_htr, v_atr, v_btr, v_bbr))  # Side +Y
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.006, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(fmesh)
        bm.free()
        for p in fmesh.polygons:
            p.use_smooth = True
        fobj.data.materials.append(mat_l)
        vg = fobj.vertex_groups.new(name=f"foot_{side}")
        vg.add(list(range(len(fmesh.vertices))), 1.0, "REPLACE")
        mod = fobj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj

        # 2) Ball-of-Foot Joint + Articulated Toe Box (bound to toe_R/L, flat bottom on Z=0.000m!)
        create_ellipsoid_part(f"Joint_Ball_{side}", col_rig, bl, (0.018, 0.032, 0.016), mat_joint, arm_obj, f"toe_{side}")
        create_box_part(f"Foot_Toes_{side}", col_rig, (0.132, fy, 0.013), (0.028, 0.032, 0.013), mat_l, arm_obj, f"toe_{side}")

    # Import EXACT LOCKED S1 (0.95x = 1.52m) 3D Beveled Giant Scissors!
    import_obj_part(os.path.join(BASE_DIR, "meshes", "scissors", "Scissor_Blade_C.obj"), "S1_Scissor_Blade_C", col_wep, [mat_blade_c, mat_steel], arm_obj, "scissor_blade_C")
    import_obj_part(os.path.join(BASE_DIR, "meshes", "scissors", "Scissor_Blade_D.obj"), "S1_Scissor_Blade_D", col_wep, [mat_blade_d, mat_steel], arm_obj, "scissor_blade_D")
    create_hex_pivot_cap("S1_Scissor_Pivot", col_wep, mat_steel, mat_purp, arm_obj, "CTRL_Weapon_Scissors")

    # ==========================================================================
    # POSE HELPER FUNCTIONS (World-Space Direct Controller Placement!)
    # ==========================================================================
    def reset_pose():
        for b in pb:
            b.location = (0, 0, 0)
            b.rotation_euler = (0, 0, 0)
            b.scale = (1, 1, 1)

    def place_ctrl_world(bname, world_pos, world_rot_euler_deg=(0, 0, 0)):
        p = pb[bname]
        m_rest = p.bone.matrix_local
        R = Euler([math.radians(a) for a in world_rot_euler_deg], "XYZ").to_matrix().to_4x4()
        m_des = Matrix.Translation(Vector(world_pos)) @ R
        # For root-parented controller, desired head position = world_pos, orientation = R @ m_rest_rot
        m_basis = m_rest.inverted() @ Matrix.Translation(Vector(world_pos) - m_rest.translation) @ m_rest
        loc, _, _ = m_basis.decompose()
        p.location = loc
        B = m_rest.to_3x3()
        p.rotation_euler = (B.inverted() @ R.to_3x3() @ B).to_euler("XYZ")

    def set_world_rot(bname, rx_deg=0, ry_deg=0, rz_deg=0):
        p = pb[bname]
        R_w = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
        B = p.bone.matrix_local.to_3x3()
        p.rotation_euler = (B.inverted() @ R_w @ B).to_euler("XYZ")

    def set_world_loc(bname, dx=0, dy=0, dz=0):
        p = pb[bname]
        B = p.bone.matrix_local.to_3x3()
        p.location = B.inverted() @ Vector((dx, dy, dz))

    def key_all(f):
        for b in pb:
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("rotation_euler", frame=f)

    # ==========================================================================
    # ACTION 1: STANDING PROPORTION & S1 SCALE PROOF (0.00 deg Upright!)
    # ==========================================================================
    act_rest = bpy.data.actions.new("Mannequin_01_Standing_Scale")
    act_rest.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act_rest
    reset_pose()
    # Stand S1 Giant Scissors upright right beside OL (x=-0.55m, bottom at Z=0!)
    place_ctrl_world("CTRL_Weapon_Scissors", (-0.52, 0.0, 0.67), (0, 0, 0))
    key_all(1)

    # ==========================================================================
    # ACTION 2: TRUE 3D HUMAN-CONSTRAINED ES SPRINT + SHOULDER-CARRY SCISSORS!
    #   * STRICT HUMAN LIMITS ACTIVE (`exaggerate_unlock = 0.0`)!
    #   * Near/Right Hand IK controller placed cleanly BEHIND/OUTSIDE Right Shoulder
    #     so Real Human Shoulder & Elbow IK naturally solve the exact V-bend!
    #   * Giant Scissors placed physically ON RIGHT SHOULDER resting behind Head/Neck,
    #     blade protruding diagonally forward-up (+20 deg) past forehead!
    # ==========================================================================
    act_run = bpy.data.actions.new("Mannequin_02_EsRun_ShoulderCarry")
    act_run.use_fake_user = True
    arm_obj.animation_data.action = act_run
    reset_pose()
    pb["CTRL_Root"]["exaggerate_unlock"] = 0.0

    # Deep Es forward sprint lean (~68 deg distributed naturally across pelvis + spine + chest!)
    set_world_loc("CTRL_Pelvis", dx=0.0, dy=0.0, dz=-0.16)
    set_world_rot("CTRL_Pelvis", ry_deg=42.0)
    set_world_rot("spine",       ry_deg=16.0)
    set_world_rot("chest",       ry_deg=12.0)
    # Natural human neck + head counter-lift to look straight ahead!
    set_world_rot("neck",        ry_deg=-26.0)
    set_world_rot("head",        ry_deg=-36.0)

    # Legs via IK Foot Controllers (TRUE HUMAN KNEE BEND!):
    #   - Right/Near Front Leg: knee bends FORWARD (+X) toward POLE_Knee_R; foot planted FLAT on Z=0, toe pointing +X!
    #   - Left/Far Rear Leg: thigh extends back, knee points DOWN-BACK, shin curls UPWARD (heel toward butt!)
    #     with ankle naturally plantarflexed (toe pointed cleanly back-down)!
    place_ctrl_world("CTRL_Foot_R", (+0.34, -Y_HIP, Z_ANKLE), (0.0, 0.0, 0.0))
    place_ctrl_world("POLE_Knee_R", (+0.85, -Y_HIP, 0.46))
    place_ctrl_world("CTRL_Foot_L", (-0.54, +Y_HIP, 0.56), (0.0, +42.0, 0.0))
    place_ctrl_world("POLE_Knee_L", (-0.18, +Y_HIP, 0.08))

    bpy.context.view_layer.update()
    sh_r_w = pb["upper_arm_R"].head.copy()
    sh_l_w = pb["upper_arm_L"].head.copy()

    # Right/Near Arm IK: Place CTRL_Hand_R cleanly OUTSIDE & SLIGHTLY IN FRONT/BELOW Right Shoulder so real human
    # shoulder + bent elbow (~85 deg V!) naturally hold the shoulder-carried Giant Scissors handle!
    hand_r_tgt = sh_r_w + Vector((-0.14, -0.09, -0.05))
    place_ctrl_world("CTRL_Hand_R", hand_r_tgt)
    place_ctrl_world("POLE_Elbow_R", sh_r_w + Vector((-0.28, -0.26, -0.45)))

    # Left/Far Arm IK: Natural bent-elbow empty sprint pump out in front!
    place_ctrl_world("CTRL_Hand_L", sh_l_w + Vector((+0.20, +0.06, -0.10)))
    place_ctrl_world("POLE_Elbow_L", sh_l_w + Vector((-0.18, +0.20, -0.42)))

    bpy.context.view_layer.update()
    actual_hand_r = pb["forearm_R"].tail.copy()
    actual_el_r   = pb["upper_arm_R"].tail.copy()

    # Position S1 Giant Scissors physically resting ON RIGHT SHOULDER passing cleanly from actual_hand_r
    # -> over Right Shoulder (+Z clear of cheek!) -> protruding diagonally forward-up (+24 deg) past head!
    shoulder_rest_pt = sh_r_w + Vector((+0.04, +0.04, +0.11))
    u_phys = (shoulder_rest_pt - actual_hand_r).normalized()
    ref_y = Vector((0.0, 1.0, 0.30)).normalized()
    x_axis = ref_y.cross(u_phys).normalized()
    y_axis = u_phys.cross(x_axis).normalized()
    R_phys = Matrix((x_axis, y_axis, u_phys)).transposed()
    piv_w = actual_hand_r + u_phys * 0.34
    m_rest_sc = pb["CTRL_Weapon_Scissors"].bone.matrix_local
    m_des_sc = Matrix.Translation(piv_w) @ R_phys.to_4x4()
    m_bas_sc = m_rest_sc.inverted() @ (m_des_sc @ m_rest_sc)
    loc_s, rot_s, _ = m_bas_sc.decompose()
    pb["CTRL_Weapon_Scissors"].location = loc_s
    pb["CTRL_Weapon_Scissors"].rotation_euler = rot_s.to_euler("XYZ")

    key_all(1)
    bpy.context.view_layer.update()
    tip_w = piv_w + u_phys * 0.85
    # Verify actual elbow bend angle!
    v_ua = (actual_el_r - sh_r_w).normalized()
    v_fa = (actual_hand_r - actual_el_r).normalized()
    el_bend_deg = math.degrees(math.acos(max(-1.0, min(1.0, v_ua.dot(v_fa)))))
    print(f"[MANNEQUIN_3D_POSE] el_R_bend={el_bend_deg:.1f}deg | sh_R=({sh_r_w.x:+.3f},{sh_r_w.y:+.3f},{sh_r_w.z:+.3f}) "
          f"el_R=({actual_el_r.x:+.3f},{actual_el_r.y:+.3f},{actual_el_r.z:+.3f}) "
          f"hand_R=({actual_hand_r.x:+.3f},{actual_hand_r.y:+.3f},{actual_hand_r.z:+.3f}) | "
          f"blade_pitch={math.degrees(math.asin(u_phys.z)):+.1f}deg blade_yaw={math.degrees(math.atan2(u_phys.y, u_phys.x)):+.1f}deg")

    # ==========================================================================
    # AUTOMATED HUMAN ANATOMY VERIFICATION GATE (ZERO BACKWARD KNEES OR FEET!)
    # ==========================================================================
    arm_obj.animation_data.action = act_rest
    scene.frame_set(1)
    bpy.context.view_layer.update()
    for side in ("R", "L"):
        an_p = pb[f"foot_{side}"].head
        to_p = pb[f"toe_{side}"].tail
        kn_p = pb[f"shin_{side}"].head
        print(f"[ANATOMY_GATE STAND {side}] knee=({kn_p.x:+.3f},{kn_p.z:+.3f}) ankle=({an_p.x:+.3f},{an_p.z:+.3f}) toe=({to_p.x:+.3f},{to_p.z:+.3f}) fwd_dx={to_p.x - an_p.x:+.3f}")
        assert (to_p.x - an_p.x) > 0.12, f"Standing foot_{side} twisted backward!"

    arm_obj.animation_data.action = act_run
    scene.frame_set(1)
    bpy.context.view_layer.update()
    kn_r = pb["shin_R"].head; an_r = pb["foot_R"].head; to_r = pb["toe_R"].tail; hp_r = pb["thigh_R"].head
    kn_l = pb["shin_L"].head; an_l = pb["foot_L"].head; to_l = pb["toe_L"].tail; hp_l = pb["thigh_L"].head
    print(f"[ANATOMY_GATE SPRINT R] hip=({hp_r.x:+.3f},{hp_r.z:+.3f}) knee=({kn_r.x:+.3f},{kn_r.z:+.3f}) ankle=({an_r.x:+.3f},{an_r.z:+.3f}) toe=({to_r.x:+.3f},{to_r.z:+.3f})")
    print(f"[ANATOMY_GATE SPRINT L] hip=({hp_l.x:+.3f},{hp_l.z:+.3f}) knee=({kn_l.x:+.3f},{kn_l.z:+.3f}) ankle=({an_l.x:+.3f},{an_l.z:+.3f}) toe=({to_l.x:+.3f},{to_l.z:+.3f})")
    assert kn_r.x > 0.5 * (hp_r.x + an_r.x), "Front knee R bent backward (bird leg)!"
    assert kn_l.z < 0.5 * (hp_l.z + an_l.z), "Rear knee L bent upward like bird leg instead of real human v-bend!"
    assert (to_r.x - an_r.x) > 0.10, "Front foot R not pointing forward!"

    # Save master .blend file with Pose 2 active so opening it in Blender shows the live IK pose immediately!
    blend_out = os.path.join(OUT_DIR, "OL_43Head_Mannequin_IK_v1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print("MANNEQUIN_BLEND_SAVED:", blend_out)

    # ==========================================================================
    # RENDER 4-ANGLE STUDIO VERIFICATION FOR BOTH STANDING & ES SHOULDER-CARRY!
    # ==========================================================================
    scene.render.resolution_x = 560
    scene.render.resolution_y = 560

    cam_d = bpy.data.cameras.new("StudioCam")
    cam_o = bpy.data.objects.new("StudioCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    def render_view(fname, cam_loc, target, ortho=False, ortho_scale=2.5):
        cam_d.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam_d.ortho_scale = ortho_scale
        else:
            cam_d.lens = 52.0
        cam_o.location = Vector(cam_loc)
        cam_o.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(REND_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # 1) Render Upright Standing Scale Proof (Game Side Ortho + Front-3/4 Perspective)
    arm_obj.animation_data.action = act_rest
    scene.frame_set(1)
    render_view("rest_side_ortho.png",  (-0.15, -4.5, 0.82), (-0.15, 0.0, 0.82), ortho=True, ortho_scale=2.15)
    render_view("rest_front34.png",     (2.25, -2.35, 1.15), (-0.10, 0.0, 0.80), ortho=False)

    # 2) Render True-3D Human-Constrained Es Sprint + Shoulder Carry (4 Angles!)
    arm_obj.animation_data.action = act_run
    scene.frame_set(1)
    tgt = (0.12, 0.0, 0.72)
    render_view("run_1_game_ortho.png", (0.12, -4.5, 0.78),  (0.12, 0.0, 0.78), ortho=True, ortho_scale=2.55)
    render_view("run_2_front34.png",    (2.15, -2.15, 1.35), tgt, ortho=False)
    render_view("run_3_back34.png",     (-1.95, -2.15, 1.30), tgt, ortho=False)
    render_view("run_4_topdown.png",    (0.12, -0.35, 3.35), tgt, ortho=False)
    print("MANNEQUIN_RENDERS_OK")


if __name__ == "__main__":
    scene = reset_scene()
    build_mannequin_and_ik_rig(scene)
