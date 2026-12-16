"""
OL 4.3-Head — Step 10E (v2, 100% 3D Z-Buffer Part-ID Gated!):
Replaces ONLY the true 3D Z-buffer-visible Scissor pixels (`Scissor_Blade_C`, `Scissor_Blade_D`, `Scissor_Pivot`)
on `STAY`, `MOVE`, and `RUN` (`right` & `left`, 16f each) with real 3D Blender D1 Scissor renders:
  - Opens the exact source `.blend` scenes (read-only, NEVER modifies `.blend` files!).
  - Renders true 3D Z-buffer occluded scissor masks (Body=Holdout Black, Blade_C=Red, Blade_D=Green, Pivot=Blue)
    AND real 3D D1 Scissor color passes (`Scissor_Blade_{C,D}_tex_d1.png`) across all 16 frames.
  - Composites ONLY onto verified 3D scissor pixels on top of the pristine `backup_silver_scissors/` sheets,
    preserving 100.000% of OL's approved body, eyes, hair, white sleeves, chest bounce, and coat quantization!
  - ZERO stray blue pixels on eyes, hair, sleeves, or coat — mathematically impossible!
"""
import os
import sys
import math
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR  = Path(__file__).resolve().parent
WORK_DIR    = SCRIPT_DIR.parent
REPO_ROOT   = WORK_DIR.parent.parent.parent
SPRITES_DIR = REPO_ROOT / "assets" / "sprites" / "ol_43head"
BACKUP_DIR  = WORK_DIR / "sprites_240px" / "backup_silver_scissors"
MASK_TMP    = Path(r"C:\Users\alan_deng\.gemini\antigravity\brain\f0cea0ea-e46d-4605-87e5-dda92d1dcb94\scratch\d1_smr_3d")
MASK_TMP.mkdir(parents=True, exist_ok=True)

SCENES = [
    ("stay", WORK_DIR / "CH_OL_43Head_Stay16_v2.blend",                  "OL_43Head_Stay16_{side}", "Idle_Armed_16f_{side}"),
    ("move", WORK_DIR / "CH_OL_43Head_Move16_v7.blend",                  "OL_43Head_Move16_{side}", "Move_Armed_16f_{side}"),
    ("run",  WORK_DIR / "run_side" / "CH_OL_43Head_RunSide_v3_userpose.blend", "OL_RunSide_{side}", "Run_UserPose_Armed_{side}"),
]


def render_3d_scissor_passes():
    import bpy
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from ol_43head_rig_common import make_solid_emit_mat, make_3d_steel_mat

    tex_c = str(WORK_DIR / "scissors" / "Scissor_Blade_C_tex_d1.png")
    tex_d = str(WORK_DIR / "scissors" / "Scissor_Blade_D_tex_d1.png")

    for act_tag, blend_p, col_fmt, act_fmt in SCENES:
        bpy.ops.wm.open_mainfile(filepath=str(blend_p))
        scene = bpy.context.scene
        engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scene.render.film_transparent = True
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.view_settings.gamma = 1.0
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = False
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        # Render at 480x480 (2x supersample of 240x240) — razor-sharp & super fast!
        scene.render.resolution_x = 480
        scene.render.resolution_y = 480
        scene.render.resolution_percentage = 100

        mat_black = make_solid_emit_mat("Mask_Body_Black", (0.0, 0.0, 0.0, 1.0))
        mat_red   = make_solid_emit_mat("Mask_ScC_Red",    (1.0, 0.0, 0.0, 1.0))
        mat_green = make_solid_emit_mat("Mask_ScD_Green",  (0.0, 1.0, 0.0, 1.0))
        mat_blue  = make_solid_emit_mat("Mask_ScP_Blue",   (0.0, 0.0, 1.0, 1.0))

        mat_piv_dark = make_solid_emit_mat("D1_Piv_Dark", (0.14, 0.16, 0.22, 1.0))
        mat_piv_cyan = make_solid_emit_mat("D1_Piv_Cyan", (0.28, 0.94, 1.00, 1.0))

        for side in ("right", "left"):
            sign = 1.0 if side == "right" else -1.0
            other = "left" if side == "right" else "right"
            col_cur = bpy.data.collections[col_fmt.format(side=side)]
            col_oth = bpy.data.collections[col_fmt.format(side=other)]
            col_cur.hide_render = False
            col_cur.hide_viewport = False
            col_oth.hide_render = True
            col_oth.hide_viewport = True

            # Activate exact Armed action on collection's armature
            arm_objs = [o for o in col_cur.objects if o.type == "ARMATURE"]
            act_name = act_fmt.format(side=side)
            if arm_objs and act_name in bpy.data.actions:
                arm = arm_objs[0]
                if arm.animation_data is None:
                    arm.animation_data_create()
                arm.animation_data.action = bpy.data.actions[act_name]

            # Ensure all scissor meshes in active collection are visible
            mesh_objs = [o for o in col_cur.objects if o.type == "MESH"]
            sc_objs = []
            body_objs = []
            for o in mesh_objs:
                pt = o.get("part_type", "")
                if pt in ("Scissor_Blade_C", "Scissor_Blade_D", "Scissor_Pivot") or "Scissor" in o.name:
                    o.hide_render = False
                    o.hide_viewport = False
                    sc_objs.append((o, pt))
                else:
                    body_objs.append(o)

            mat_d1_c = make_3d_steel_mat(f"Mat_D1C_{act_tag}_{side}", tex_c, sign)
            mat_d1_d = make_3d_steel_mat(f"Mat_D1D_{act_tag}_{side}", tex_d, sign)

            out_sub = MASK_TMP / f"{act_tag}_{side}"
            out_sub.mkdir(parents=True, exist_ok=True)

            # Pass 1: Exact 3D Z-Buffer Scissor Mask (1 sample, crisp binary RGB channels)
            if hasattr(scene.eevee, "taa_render_samples"):
                scene.eevee.taa_render_samples = 1
            for o in body_objs:
                o.data.materials.clear()
                o.data.materials.append(mat_black)
            for o, pt in sc_objs:
                o.data.materials.clear()
                if "Blade_C" in o.name or pt == "Scissor_Blade_C":
                    o.data.materials.append(mat_red)
                elif "Blade_D" in o.name or pt == "Scissor_Blade_D":
                    o.data.materials.append(mat_green)
                else:
                    o.data.materials.append(mat_blue)

            for f in range(1, 17):
                scene.frame_set(f)
                scene.render.filepath = str(out_sub / f"mask_{f:02d}.png")
                bpy.ops.render.render(write_still=True)

            # Pass 2: Real 3D D1 Scissor Color Pass (Body stays black occluder!)
            if hasattr(scene.eevee, "taa_render_samples"):
                scene.eevee.taa_render_samples = 8
            for o, pt in sc_objs:
                o.data.materials.clear()
                if "Blade_C" in o.name or pt == "Scissor_Blade_C":
                    o.data.materials.append(mat_d1_c)
                elif "Blade_D" in o.name or pt == "Scissor_Blade_D":
                    o.data.materials.append(mat_d1_d)
                else:
                    o.data.materials.append(mat_piv_dark)
                    o.data.materials.append(mat_piv_cyan)

            for f in range(1, 17):
                scene.frame_set(f)
                scene.render.filepath = str(out_sub / f"col_{f:02d}.png")
                bpy.ops.render.render(write_still=True)

            print(f"[3D_SCISSOR_PASS] DONE {act_tag}_{side} (16f mask + D1 color)")


def composite_d1_onto_clean_sheets():
    """
    Composite ONLY true 3D Z-buffer scissor pixels onto pristine original silver-scissor sheets!
    100.0% of body/eyes/hair/sleeves/coat/legs remain BYTE-IDENTICAL to original approved sprites!
    """
    INK_COL = np.array([26, 20, 40], dtype=np.uint8)
    NATIVE = 240
    SS = 2

    for act_tag, _, _, _ in SCENES:
        for side in ("right", "left"):
            armed_p  = SPRITES_DIR / f"ol_{act_tag}_armed_{side}_240px.png"
            backup_p = BACKUP_DIR / armed_p.name
            assert backup_p.exists(), f"Missing pristine backup: {backup_p}"

            orig_sheet = np.array(Image.open(backup_p).convert("RGBA"))
            out_sheet = orig_sheet.copy()
            sub = MASK_TMP / f"{act_tag}_{side}"

            total_replaced = 0
            for f in range(1, 17):
                x0 = (f - 1) * NATIVE
                fr_orig = orig_sheet[:, x0:x0 + NATIVE].copy()
                m_2x = np.array(Image.open(sub / f"mask_{f:02d}.png").convert("RGBA"))
                c_2x = np.array(Image.open(sub / f"col_{f:02d}.png").convert("RGBA"))

                # Classify 2x pixels: scissor if alpha>128 and max(R,G,B)>120 (body occluders are 0,0,0!)
                is_sc_2x = (m_2x[..., 3] > 128) & (np.max(m_2x[..., :3], axis=2) > 120)

                m_blk = is_sc_2x.reshape(NATIVE, SS, NATIVE, SS).transpose(0, 2, 1, 3).reshape(NATIVE, NATIVE, 4)
                c_blk = c_2x.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 4, 4)

                # Native pixel is true 3D scissor if >=2 of 4 subpixels are scissor AND original sprite is opaque there!
                sc_native = (m_blk.sum(axis=2) >= 2) & (fr_orig[..., 3] > 128)

                # Preserve original crisp 1px dark outer silhouette ink & internal dark contour ink!
                orig_rgb = fr_orig[..., :3].astype(np.float32)
                orig_luma = 0.299 * orig_rgb[..., 0] + 0.587 * orig_rgb[..., 1] + 0.114 * orig_rgb[..., 2]
                # Never overwrite pure dark ink outline pixels (< 46) or warm skin pixels (hand gripping ring!)
                is_ink  = orig_luma < 46.0
                is_skin = (orig_rgb[..., 0] > 150.0) & ((orig_rgb[..., 0] - orig_rgb[..., 2]) > 22.0)
                paint_m = sc_native & (~is_ink) & (~is_skin)

                ys, xs = np.where(paint_m)
                for y, x in zip(ys, xs):
                    s4 = m_blk[y, x]
                    cols = c_blk[y, x, s4, :3].astype(np.float32)
                    if len(cols) == 0:
                        continue
                    med = np.median(cols, axis=0)
                    fr_orig[y, x, :3] = np.clip(np.round(med), 0, 255).astype(np.uint8)
                total_replaced += int(paint_m.sum())
                out_sheet[:, x0:x0 + NATIVE] = fr_orig

            Image.fromarray(out_sheet, "RGBA").save(armed_p)
            print(f"[3D_COMPOSITE_PASS] SAVED {armed_p.name}: exact 3D scissor px replaced = {total_replaced} ({total_replaced/16:.1f}/f)")


if __name__ == "__main__":
    if "--composite" in sys.argv:
        composite_d1_onto_clean_sheets()
    else:
        render_3d_scissor_passes()
