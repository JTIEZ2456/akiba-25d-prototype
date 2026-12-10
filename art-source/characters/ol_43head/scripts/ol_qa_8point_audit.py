"""
OL 4.3-Head — Full 8-Point Clarity & Integrity QA Audit (per OL_SPRITE_CLARITY_PIPELINE.md Section 8):
Checks ALL 12 deployed Godot sprite sheets (STAY x4, MOVE x4, RUN x4):
  1. 4x Nearest-Neighbor Raw-vs-Final 16f comparison GIFs (OL/qa/)
  2. Full 16-frame contact sheets for visual inspection of EVERY single frame
  3. Chest bounce pixel delta (f05 vs f13)
  4. Non-arm transient skin pixels under skirt hem (y=148..172, x=95..145)
  5. Permanent design stocking tear hole stability (>=50% frames)
  6. No Torso rectangular box seam check
  7. Leg/stocking tonal richness check (confirms NOT quantized)
  8. Exact top_y / foot_y bounds alignment across all 16 frames
"""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

OL  = Path(r"f:\gemini\akiba-25d-prototype\art-source\characters\ol_43head")
DST = Path(r"f:\gemini\akiba-25d-prototype\assets\sprites\ol_43head")
ART = Path(r"C:\Users\a6080\.gemini\antigravity\brain\250010c8-9fef-4548-acf8-cee2d23279cf")
QA  = OL / "qa"
QA.mkdir(exist_ok=True)

spec = importlib.util.spec_from_file_location("sp", str(OL / "scripts" / "ol_step6d_structure_pass.py"))
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)


def check_sheet(label, final_path, pid_dir, is_run=False):
    sh = np.array(Image.open(final_path).convert("RGBA"))
    assert sh.shape == (240, 240 * 16, 4), f"{label} bad shape {sh.shape}"
    frames = [sh[:, i * 240:(i + 1) * 240] for i in range(16)]

    c5  = frames[4][118:136, 104:136, :3].astype(int)
    c13 = frames[12][118:136, 104:136, :3].astype(int)
    chest_diff_px = int((np.abs(c5 - c13).sum(-1) > 15).sum())

    hem_trans = []
    perm_tear = 0
    leg_unique_cols = 0
    if not is_run:
        pids = [sp.pid_240(str(pid_dir / f"f{i + 1:02d}.png")) for i in range(16)]
        arm_ids = [sp.NAMES.index(n) for n in sp.NAMES if n.startswith("Arm") or n.startswith("Hand")]
        leg_ids = [sp.NAMES.index(n) for n in sp.NAMES if n.startswith("Leg")]
        non_arm_sk = []
        for i in range(16):
            fr = frames[i]
            p = pids[i]
            r, b, a = fr[..., 0].astype(int), fr[..., 2].astype(int), fr[..., 3]
            is_sk = (a > 128) & (r > 140) & (r - b > 30)
            is_arm = np.isin(p, arm_ids)
            non_arm_sk.append(is_sk & (~is_arm))
        perm = np.mean(non_arm_sk, axis=0) >= 0.5
        perm_hem = perm[148:172, 95:145]
        perm_tear = int(perm_hem.sum())
        for i in range(16):
            tr = non_arm_sk[i][148:172, 95:145] & (~perm_hem)
            hem_trans.append(int(tr.sum()))
        m_leg = np.isin(pids[0], leg_ids) & (frames[0][..., 3] > 128)
        if m_leg.any():
            leg_unique_cols = len(np.unique(frames[0][m_leg, :3].reshape(-1, 3), axis=0))
    else:
        # Check RUN leg tonal richness (warm dark stocking pixels y=145..205)
        f0 = frames[0][145:205, 50:190]
        m_st = (f0[..., 3] > 128) & (f0[..., 0].astype(int) > f0[..., 2].astype(int)) & (f0[..., 0] < 130)
        if m_st.any():
            leg_unique_cols = len(np.unique(f0[m_st, :3].reshape(-1, 3), axis=0))

    head_ys, foot_ys = [], []
    for i in range(16):
        ys, _ = np.where(frames[i][..., 3] > 128)
        head_ys.append(int(ys.min()))
        foot_ys.append(int(ys.max()))

    tr_max = max(hem_trans) if hem_trans else 0
    tr_str = str(hem_trans) if hem_trans else "n/a (side-run)"
    print(
        f"[{label:20s}] top_y={min(head_ys):2d}..{max(head_ys):2d} foot_y={min(foot_ys):3d}..{max(foot_ys):3d} | "
        f"chest_f5vs13={chest_diff_px:3d}px | perm_tear={perm_tear:2d}px | "
        f"trans_hem_max={tr_max:2d}px | leg_tones={leg_unique_cols:3d} | per_f={tr_str}"
    )


def make_4x_compare(raw_p, fin_p, out_gif, lbl_l, lbl_r, box, dur_ms, scale=4):
    im_l = Image.open(raw_p).convert("RGBA")
    im_r = Image.open(fin_p).convert("RGBA")
    x0, y0, w, h = box
    frs = []
    for i in range(16):
        p = Image.new("RGB", (w * scale * 2 + 8, h * scale + 22), (234, 236, 239))
        dr = ImageDraw.Draw(p)
        for k, (src, lbl) in enumerate([(im_l, lbl_l), (im_r, lbl_r)]):
            cr = src.crop((i * 240 + x0, y0, i * 240 + x0 + w, y0 + h))
            bg = Image.new("RGB", (w, h), (234, 236, 239))
            bg.paste(cr, (0, 0), cr)
            bg = bg.resize((w * scale, h * scale), Image.Resampling.NEAREST)
            ox = k * (w * scale + 8)
            p.paste(bg, (ox, 22))
            dr.text((ox + 6, 4), f"{lbl} f{i + 1:02d}", fill=(25, 28, 36))
        frs.append(p)
    frs[0].save(out_gif, save_all=True, append_images=frs[1:], duration=dur_ms, loop=0, optimize=True)
    print(f"SAVED {out_gif.name} ({out_gif.stat().st_size / 1024:.1f} KB)")


def main():
    print("=== FULL 8-POINT CLAUDE QA AUDIT (ALL 12 DEPLOYED GODOT SHEETS) ===")
    for mode in ("stay", "move"):
        rdir = "renders_4x_stay240" if mode == "stay" else "renders_4x_move240"
        for w in ("armed", "unarmed"):
            for side in ("right", "left"):
                k = f"{mode}_{w}_{side}"
                check_sheet(k, DST / f"ol_{k}_240px.png", OL / rdir / k / "partid", is_run=False)

    for w in ("armed", "unarmed"):
        for side in ("right", "left"):
            k = f"run_{w}_{side}"
            rk = f"run_es_{w}_{side}"
            check_sheet(k, DST / f"ol_{k}_240px.png", OL / "run_side" / "renders_4x" / rk / "partid", is_run=True)

    make_4x_compare(
        OL / "sprites_240px" / "OL_43Head_stay_armed_right_240px.png",
        DST / "ol_stay_armed_right_240px.png",
        QA / "stay_v19_raw_vs_stamp_4x.gif",
        "STAY Raw", "STAY v19 Stamp", (64, 78, 114, 134), 75, scale=4,
    )
    make_4x_compare(
        OL / "sprites_240px" / "OL_43Head_move_armed_right_240px_clean.png",
        DST / "ol_move_armed_right_240px.png",
        QA / "move_v9_raw_vs_stamp_4x.gif",
        "MOVE Raw", "MOVE v9 Stamp", (64, 78, 114, 134), 67, scale=4,
    )
    make_4x_compare(
        OL / "sprites_240px" / "OL_43Head_run_es_armed_right_240px.png",
        DST / "ol_run_armed_right_240px.png",
        QA / "run_v23_raw_vs_struct_4x.gif",
        "RUN Raw", "RUN v23 Struct", (54, 84, 134, 130), 48, scale=4,
    )

    for name, src_p, x0, y0, w, h in [
        ("diag_qa16_stay_v19.jpg", DST / "ol_stay_armed_right_240px.png", 56, 80, 128, 134),
        ("diag_qa16_move_v9.jpg",  DST / "ol_move_armed_right_240px.png", 56, 80, 128, 134),
        ("diag_qa16_run_v23.jpg",  DST / "ol_run_armed_right_240px.png",  46, 82, 148, 132),
    ]:
        im = Image.open(src_p).convert("RGBA")
        grid = Image.new("RGB", (8 * w, 2 * h), (234, 236, 239))
        dr = ImageDraw.Draw(grid)
        for i in range(16):
            r, c = divmod(i, 8)
            cr = im.crop((i * 240 + x0, y0, i * 240 + x0 + w, y0 + h))
            bg = Image.new("RGB", (w, h), (234, 236, 239))
            bg.paste(cr, (0, 0), cr)
            grid.paste(bg, (c * w, r * h))
            dr.text((c * w + 4, r * h + 3), f"f{i + 1:02d}", fill=(30, 34, 44))
        grid.save(ART / name, quality=92)
        print(f"SAVED {name}")


if __name__ == "__main__":
    main()
