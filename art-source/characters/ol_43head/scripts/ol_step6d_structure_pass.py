"""
結構清晰化後處理 (Structure Pass) — 接在 ol_step3b / step6b 之後
輸入：既有 240px 序列圖 + renders_4x 的 partid 圖
做三件事：
  1. 依深度順序畫「選擇性內輪廓」(sel-out)：所有相鄰部件交界都畫，線畫在「後方部件」那一側，
     顏色用該部件自己的最暗色再壓暗 → 前方部件輪廓完整、又不會像全黑描邊那麼重
  2. 每個部件用跨 16 幀共用的小色盤量化（k-means）→ 去除 3D 貼圖縮小造成的雜訊，幀間不閃爍
  3. 孤立像素清理（同部件內，跟四鄰都不同的單點 → 改成鄰居眾數）
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from sklearn.cluster import KMeans

NATIVE, SS = 240, 4


def lin_to_srgb_255(a):
    a = np.array(a, dtype=np.float32)
    s = np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)
    return np.round(np.clip(s, 0, 1) * 255).astype(np.float32)


# 與 ol_step3b 相同；列表順序 = 由後到前的繪製深度
PID_LIN_TABLE = {
    "HairBack": (0.95, 0.15, 0.55), "Coat_InnerBack": (0.60, 0.25, 0.95),
    "Coat_R": (0.85, 0.85, 0.95), "Arm_Far": (0.15, 0.35, 0.95),
    "Leg_Far": (0.55, 0.20, 0.85), "Leg_Near": (0.15, 0.85, 0.50),
    "Coat_L": (0.95, 0.95, 0.85), "Torso": (0.95, 0.60, 0.10),
    "Arm_Near": (0.10, 0.80, 0.95), "Hand_Fist_Near": (0.98, 0.72, 0.58),
    "Head": (0.95, 0.90, 0.20), "Scissor_Blade_C": (0.95, 0.20, 0.20),
    "Scissor_Blade_D": (0.20, 0.95, 0.20), "Scissor_Pivot": (0.95, 0.20, 0.95),
}
# 側跑表（ol_step5e 相同色碼），依側面深度重新排序（後→前）
RUN_TABLE = {
    "HairBack_Side": (0.95, 0.15, 0.55), "Arm_Far_Side": (0.15, 0.35, 0.95),
    "Fist_Cap_Far": (0.88, 0.55, 0.42), "Coat_Under_Side": (0.60, 0.25, 0.95),
    "Coat_Outer_Side": (0.95, 0.95, 0.85), "Leg_Far_Side": (0.55, 0.20, 0.85),
    "Leg_Near_Side": (0.15, 0.85, 0.50), "Torso_Side": (0.95, 0.60, 0.10),
    "Head_Side": (0.95, 0.90, 0.20), "Arm_Near_Side": (0.10, 0.80, 0.95),
    "Fist_Cap_Near": (0.98, 0.72, 0.58), "Scissor_Blade_C": (0.95, 0.20, 0.20),
    "Scissor_Blade_D": (0.20, 0.95, 0.20), "Scissor_Pivot": (0.95, 0.20, 0.95),
}
NAMES = list(PID_LIN_TABLE)
PID_MAT = np.stack([lin_to_srgb_255(PID_LIN_TABLE[k]) for k in NAMES])
DEPTH = {n: i for i, n in enumerate(NAMES)}

# 每個部件色盤大小；Head 不量化（保留臉部鎖定的原畫）
# 只量化「雜點來源」的白外套；絲襪、手臂、身體保留原本的光澤與明暗細節
K = {"Coat_R": 5, "Coat_L": 5, "Coat_InnerBack": 4, "Coat_Outer_Side": 5, "Coat_Under_Side": 4}
# 只在「真的有前後遮擋」的部件之間畫內線（Torso 是 3D 切出的長方形，和外套/腿/頭的交界不是真輪廓，不畫）
LINE_PAIRS = [
    ("Arm_Near", "Torso"), ("Arm_Near", "Coat_L"), ("Arm_Near", "Coat_R"), ("Arm_Far", "Torso"),
    ("Arm_Far", "Coat_R"), ("Hand_Fist_Near", "Coat_L"), ("Hand_Fist_Near", "Torso"),
    ("Leg_Near", "Leg_Far"), ("Leg_Near", "Coat_InnerBack"), ("Leg_Far", "Coat_InnerBack"),
    ("Leg_Near", "Coat_L"), ("Leg_Far", "Coat_R"),
    ("Arm_Near_Side", "Torso_Side"), ("Arm_Near_Side", "Coat_Outer_Side"), ("Arm_Far_Side", "Torso_Side"),
    ("Arm_Far_Side", "Coat_Outer_Side"), ("Fist_Cap_Near", "Torso_Side"), ("Fist_Cap_Near", "Coat_Outer_Side"),
    ("Leg_Near_Side", "Leg_Far_Side"), ("Leg_Near_Side", "Coat_Under_Side"), ("Leg_Far_Side", "Coat_Under_Side"),
    ("Leg_Near_Side", "Coat_Outer_Side"), ("Leg_Far_Side", "Coat_Outer_Side"),
]
SC = ("Scissor_Blade_C", "Scissor_Blade_D")
LINE_SET = {frozenset(p) for p in LINE_PAIRS}
CONTRAST_GATE = 60.0   # 兩側顏色差距大於此值就不畫（本來就分得開）
# 不畫內線的交界（同材質連續面）
SOFT = {frozenset(("Head_Side", "HairBack_Side")), frozenset(("Arm_Near_Side", "Fist_Cap_Near")),
        frozenset(("Arm_Far_Side", "Fist_Cap_Far")),
        frozenset(("Head", "HairBack")), frozenset(("Arm_Near", "Hand_Fist_Near")),
        frozenset(("Scissor_Blade_C", "Scissor_Pivot")), frozenset(("Scissor_Blade_D", "Scissor_Pivot"))}


def pid_240(pid_path):
    p = np.array(Image.open(pid_path).convert("RGBA")).astype(np.float32)
    blk = p.reshape(NATIVE, SS, NATIVE, SS, 4).transpose(0, 2, 1, 3, 4).reshape(NATIVE, NATIVE, 16, 4)
    d = ((blk[..., None, :3] - PID_MAT[None, None, None]) ** 2).sum(-1)   # (240,240,16,P)
    idx = d.argmin(-1)
    idx[blk[..., 3] < 128] = -1
    out = np.full((NATIVE, NATIVE), -1, int)
    for k in range(len(NAMES)):
        cnt = (idx == k).sum(-1)
        better = cnt > np.where(out >= 0, ((idx == out[..., None]).sum(-1)), 0)
        out[better & (cnt > 0)] = k
    return out


FAR_DIM = 0.78


def darker(c, f=0.55):
    c = np.asarray(c, np.float32)
    # 往深藍紫偏移的壓暗（像素畫常見的冷色陰影）
    tgt = np.array([24, 18, 40], np.float32)
    return np.clip(c * (1 - f) + tgt * f, 0, 255)


def use_table(t):
    global NAMES, PID_MAT, DEPTH
    NAMES = list(t)
    PID_MAT = np.stack([lin_to_srgb_255(t[k]) for k in NAMES])
    DEPTH = {n: i for i, n in enumerate(NAMES)}


def run(sheet, pid_dir, out_path, outline_strength=0.55):
    sh = np.array(Image.open(sheet).convert("RGBA"))
    n = sh.shape[1] // NATIVE
    frames = [sh[:, i * NATIVE:(i + 1) * NATIVE].copy() for i in range(n)]
    pids = [pid_240(Path(pid_dir) / f"f{i + 1:02d}.png") for i in range(n)]
    for fr, p in zip(frames, pids):
        p[fr[..., 3] < 128] = -1
        # 原本的外框 / 舊 seam 線是黑色，不算進部件色盤
    # ---- 1. 跨幀共用色盤 ----
    palettes = {}
    for k, name in enumerate(NAMES):
        if name not in K:
            continue
        px = np.concatenate([fr[p == k, :3] for fr, p in zip(frames, pids)]).astype(np.float32)
        if len(px) < K[name] * 4:
            continue
        lum = px @ [0.299, 0.587, 0.114]
        px = px[lum > 40]                              # 排除舊黑線
        km = KMeans(K[name], n_init=4, random_state=0).fit(px[:: max(1, len(px) // 20000)])
        palettes[k] = km.cluster_centers_
    res = []
    for fr, p in zip(frames, pids):
        o = fr.copy()
        for k, pal in palettes.items():
            m = p == k
            if not m.any():
                continue
            c = o[m, :3].astype(np.float32)
            lum = c @ [0.299, 0.587, 0.114]
            lab = ((c[:, None] - pal[None]) ** 2).sum(-1).argmin(1)
            newc = pal[lab]
            keep_dark = (lum < 40) | ((c[:, 0] > 140) & (c[:, 0] - c[:, 2] > 30))   # 舊描邊、膚色（手／絲襪破洞）保持原色
            newc[keep_dark] = c[keep_dark]
            o[m, :3] = np.clip(newc, 0, 255).astype(np.uint8)
        # 遠側部件整體壓暗＋偏冷一階（乘法，保留原本細節）
        for k, name in enumerate(NAMES):
            if not ("Far" in name or "InnerBack" in name or "Coat_Under" in name):
                continue
            m = (p == k)
            if not m.any():
                continue
            c = o[m, :3].astype(np.float32)
            lum = c @ [0.299, 0.587, 0.114]
            d = c * FAR_DIM + np.array([10, 6, 30]) * (1 - FAR_DIM)
            d[lum < 40] = c[lum < 40]
            o[m, :3] = np.clip(d, 0, 255).astype(np.uint8)
        # ---- 3. 孤立點清理 ----
        rgb = o[..., :3].astype(np.int32)
        key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
        for y in range(1, NATIVE - 1):
            for x in range(1, NATIVE - 1):
                if p[y, x] < 0 or p[y, x] not in palettes:   # 只清量化過的外套
                    continue
                nb = [(y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)]
                if all(p[a, b] == p[y, x] and key[a, b] != key[y, x] for a, b in nb):
                    vals, cnt = np.unique([key[a, b] for a, b in nb], return_counts=True)
                    if cnt.max() >= 3:
                        v = vals[cnt.argmax()]
                        o[y, x, :3] = [(v >> 16) & 255, (v >> 8) & 255, v & 255]
        # ---- 2. 深度排序選擇性內輪廓 ----
        line = np.zeros((NATIVE, NATIVE), bool)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            q = np.roll(np.roll(p, dy, 0), dx, 1)
            diff = (p >= 0) & (q >= 0) & (p != q)
            ys, xs = np.where(diff)
            for y, x in zip(ys, xs):
                a, b = p[y, x], q[y, x]
                na, nb_ = NAMES[a], NAMES[b]
                pair = frozenset((na, nb_))
                is_sc = (na in SC) != (nb_ in SC) and not (na == "Scissor_Pivot" or nb_ == "Scissor_Pivot")
                if pair not in LINE_SET and not is_sc:
                    continue
                if DEPTH[na] >= DEPTH[nb_]:
                    continue
                yy, xx = (y - dy) % NATIVE, (x - dx) % NATIVE   # 前方鄰居
                cd = np.abs(o[y, x, :3].astype(int) - o[yy, xx, :3].astype(int)).sum()
                if cd > CONTRAST_GATE * 3:
                    continue
                line[y, x] = True
        for k in range(len(NAMES)):
            m = line & (p == k)
            if not m.any():
                continue
            if k in palettes:
                pal = palettes[k]
                base = pal[(pal @ [0.299, 0.587, 0.114]).argmin()]
                col = darker(base, outline_strength)
            else:
                col = darker(o[m, :3].mean(0), outline_strength + 0.15)
            o[m, :3] = col.astype(np.uint8)
        res.append(o)
    out = np.concatenate(res, axis=1)
    Image.fromarray(out, "RGBA").save(out_path)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet"); ap.add_argument("pid_dir"); ap.add_argument("out")
    ap.add_argument("--strength", type=float, default=0.55)
    ap.add_argument("--far-dim", type=float, default=0.78, help="遠側部件亮度倍率，1=不壓暗")
    ap.add_argument("--run", action="store_true", help="側跑序列用 run_side 部件表")
    a = ap.parse_args()
    FAR_DIM = a.far_dim
    if a.run:
        use_table(RUN_TABLE)
    run(a.sheet, a.pid_dir, a.out, a.strength)
