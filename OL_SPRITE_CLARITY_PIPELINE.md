# OL 4.3 頭身 — 三轉二序列圖清晰化流程（給 Agent 的作業規範）

> 適用專案：`F:\gemini\akiba-25d-prototype`
> 角色資料夾：`art-source\characters\ol_43head`（以下簡稱 `OL\`）
> 最後驗證：2026-12-10，四組 STAY（armed／unarmed × right／left）已依本流程產出並經使用者確認。

本文件記錄了「3D 渲染轉 240px 像素序列圖」之後的**清晰化後處理**做法、每條規則的原因，以及使用者明確否決過的做法。其他 Agent 請照本文件執行，**不要自行改變第 7 節列出的禁止事項**。

---

## 1. 問題與根因（先理解再動手）

現有管線：Blender 4 倍渲染（`renders_4x_*\<序列>\color` + `partid`）→ `ol_step3b` / `ol_step5e` 縮成 240px → `ol_step6b` 產出 `*_240px_clean.png`。

`_clean` 動態好，但結構不清楚，原因有三：

1. **貼圖是像素風原畫，而且和輸出幾乎 1:1 但格子沒對齊。** 原畫（`master_*_840.png`）的角色約 128px 高，輸出約 124px。1:1 又錯開半格是最糟的重取樣情況：1px 的細線（領子、領帶邊、髮絲、脖子陰影）會變成忽粗忽細或斷線。上半身細線最多，所以最糊。**這是 3D 端的問題，後處理只能繞過去，無法修好。**
2. **部件交界缺少分隔。** 近腳／遠腳同色，交叉時分不出前後。
3. **白外套逐像素挑色會產生雜點**，而且每幀不同，會閃。

---

## 2. 流程總覽

```
_clean.png（既有）
   │
   ├─(STAY 才做) Step A：ol_step6e_upperbody_stamp.py
   │     原畫上半身貼回 + 3D 光流驅動變形（含胸部彈性）+ 裙擺下修正
   │
   └─ Step B：ol_step6d_structure_pass.py
         選擇性內輪廓 + 遠側壓暗 + 外套量化 + 孤立點清理
   │
   ▼
OL_43Head_<序列>_240px_stamp.png（STAY）／ *_structure.png（RUN）
```

| 序列類型 | Step A | Step B |
|---|---|---|
| STAY（正面、小幅呼吸） | ✅ 要做 | ✅ 要做 |
| MOVE 走路（`move_*`） | ✅ 要做，但**只貼腰線以上**（`KEEP_3D_SKIRT`，檔名含 move 自動開啟，見 4.8） | ✅ 要做 |
| RUN 側跑（`run_es_*`） | ❌ 不做（原畫是正面，側面沒有可貼的原畫） | ✅ 加 `--run` |

腳本位置：`OL\scripts\ol_step6e_upperbody_stamp.py`、`OL\scripts\ol_step6d_structure_pass.py`（兩檔需放在同一資料夾，6e 會載入 6d 的部件表）。

需要的套件：`numpy pillow scipy scikit-learn opencv-python`

---

## 3. 執行指令（PowerShell）

```powershell
$OL = "F:\gemini\akiba-25d-prototype\art-source\characters\ol_43head"
cd "$OL\scripts"

# --- STAY（四組都一樣，換 $v 即可）---
foreach ($v in "stay_armed_right","stay_armed_left","stay_unarmed_right","stay_unarmed_left") {
  python ol_step6e_upperbody_stamp.py $OL `
    "$OL\sprites_240px\OL_43Head_${v}_240px_clean.png" `
    "$OL\renders_4x_stay240\$v\partid" `
    "$env:TEMP\${v}_stamp_raw.png"
  python ol_step6d_structure_pass.py --strength 0.6 `
    "$env:TEMP\${v}_stamp_raw.png" `
    "$OL\renders_4x_stay240\$v\partid" `
    "$OL\sprites_240px\OL_43Head_${v}_240px_stamp.png"
}

# --- MOVE（Step A 會因檔名含 move 自動只貼腰線以上）---
foreach ($v in "move_armed_right","move_armed_left","move_unarmed_right","move_unarmed_left") {
  python ol_step6e_upperbody_stamp.py $OL `
    "$OL\sprites_240px\OL_43Head_${v}_240px_clean.png" `
    "$OL\renders_4x_move240\$v\partid" `
    "$env:TEMP\${v}_stamp_raw.png"
  python ol_step6d_structure_pass.py --strength 0.6 `
    "$env:TEMP\${v}_stamp_raw.png" `
    "$OL\renders_4x_move240\$v\partid" `
    "$OL\sprites_240px\OL_43Head_${v}_240px_stamp.png"
}

# --- RUN 側跑（只做 Step B）---
python ol_step6d_structure_pass.py --run --strength 0.6 `
  "$OL\sprites_240px\OL_43Head_run_es_armed_right_240px_clean.png" `
  "$OL\run_side\renders_4x\run_es_armed_right\partid" `
  "$OL\sprites_240px\OL_43Head_run_es_armed_right_240px_structure.png"
```

- Step A 的 color 資料夾預設取 `partid` 旁邊的 `color`，也可用第 5 個參數指定。
- 胸部彈性倍率用環境變數 `BOUNCE_GAIN`，**預設 2.0（使用者選定）**。
- **永遠不要覆蓋 `_clean.png` 原檔**，輸出一律用新檔名。

---

## 4. Step A — 上半身原畫貼回（`ol_step6e`）

### 4.1 取原畫
- 依輸入檔名含 `left` / `right` 自動選 `master_left_840.png` / `master_right_840.png`。
- 縮到 240 畫布時，每個輸出像素對應原畫約 6×6 的區塊，**取「最接近區塊中位數的那個原色」**，不做平均、不混色，以維持像素風銳利度。

### 4.2 自動對齊（不要手填數字）
- 用第 1 幀，分別替 **Head** 和 **Torso** 搜尋縮放 `k ∈ [0.150, 0.175]` 與位移 `(oy, ox)`，讓原畫 BOX 縮圖和 `_clean` 在該部件範圍的平均色差最小。
- 已知結果（用來檢查是否正常）：
  - right：head `k=0.163 oy=77 ox=50`、torso `k=0.159 oy=79 ox=53`
  - left：head `k=0.163 oy=77 ox=52`、torso `k=0.157 oy=80 ox=54`
  - 誤差值約 15～23 屬正常；明顯變大代表鏡頭或原畫換了，要人工確認。

### 4.3 只蓋可見部件
- 只覆蓋該幀 partid 判定為 **Head / Torso** 的像素。手臂、拳頭、剪刀在前方的地方由 partid 自然排除，不會被原畫蓋掉。

### 4.4 動態：用 3D 光流，不要整塊平移
- 對 4x color 渲染做 Farneback 光流（第 i 幀 → 第 1 幀），高斯平滑 `FLOW_SMOOTH=10`（4x 像素），再平均到 240 尺度。
- 用光流「搬動」原畫像素（取整數位置的原色，不內插），所以 3D 的局部變形（胸部彈跳、胸口比脖子慢半拍）會保留，線條仍然銳利。
- **胸部彈性放大**：只對 Torso 區，`flow' = median + BOUNCE_GAIN × (flow − median)`，只放大局部變形，整體上下起伏不放大。
- 實測參考（armed_right）：胸口最大約 1.6px、腰 1.1px、裙子 0.7px。240px 下原樣只差約 1px，所以使用者選 2 倍。

### 4.5 裙擺以下一律交給 3D（`HEM_Y = 148`）
- Torso patch 在 `y ≥ HEM_Y` 且偏暖色（`R > B`，即絲襪／膚色）的像素不貼。
- 原因：原畫在裙擺正下方剛好有**設計上的絲襪破洞**；3D 的 Torso 範圍在部分影格會往下延伸，若照貼，破洞的膚色會在某些幀跑到裙子下面。

### 4.6 清除 step3b 的假接縫
- step3b 在 Torso 長方形底邊畫了暗線，會橫切大腿。在 `y ≥ HEM_Y`、Torso 像素、正下方 1～2 格是腿、且原畫沒有蓋到的暗色（亮度 < 60）像素 → 換成下方絲襪色。

### 4.7 清除 3D 裙擺縫隙造成的閃爍亮點，但保留設計破洞
- **設計破洞判定**：在原始 `_clean` 的 16 幀中，**≥ 50% 影格都是膚色**的位置（外擴 1px 容許呼吸位移）→ 永遠保留。
- 帶狀區 `HEM_Y ~ HEM_Y+18`、部件為 Torso／腿／Coat_InnerBack／Coat_Under 的像素，若屬於下列「異常色」且不在設計破洞內 → 換成正下方第一個非異常像素的顏色：
  - 膚色：`R > 140 且 R − B > 30`
  - 低彩度灰藍線：`亮度 > 90 且 B ≥ R − 5 且 |B − R| < 30 且 |G − R| < 30`
  - ⚠️ 必須有低彩度條件，否則紫色內襯（如 114,70,168）會被誤判，導致找不到替換色。

### 4.8 MOVE（大幅度動作）裙子保留 3D 版本：`KEEP_3D_SKIRT`
- 走路時腿動得快，光流在裙子／腿交界不準，會把原畫的裙子扯成一條條暗色細絲，裙擺變得破碎（2026-12-11 驗收發現）。
- 做法：身體 patch 只保留原畫**腰線以上**（`WAIST_ROW = 418`，原畫中馬甲與裙子的交界；換算到 240 畫布約 y=142～145），裙子完全使用 3D 版本。裙子是大面積單色，不需要原畫細節，3D 版的形狀反而正確跟著步伐擺動。
- 同時跳過 4.6 的「假接縫清除」迴圈，否則會把 3D 裙擺下緣 5px 吃掉。
- 開關：檔名含 `move` 時自動開啟；環境變數 `KEEP_3D_SKIRT=1/0` 可強制開／關。STAY 預設關閉，產出與修改前逐像素相同（已驗證）。
- 之後若新增其他大動作序列（例如攻擊）要套 Step A，也應開啟此選項。

---

## 5. Step B — 結構處理（`ol_step6d`）

### 5.1 選擇性內輪廓（只畫真正的前後遮擋）
- **白名單制**：只在 `LINE_PAIRS` 列出的部件對之間畫線，例如：手臂↔身體／外套、拳頭↔身體／外套、近腳↔遠腳、腿↔外套內襯、腿↔外套，以及剪刀↔其他部件。
- **Torso 和外套／腿／頭的交界一律不畫**：Torso 在 3D 是長方形切片，它的邊不是真的輪廓，畫了會出現「身體被方框框住」的問題（使用者已否決）。
- **對比閘門**：兩側顏色差（RGB 絕對差總和）> `60×3` 就不畫，因為本來就分得開。
- 線畫在**後方部件**那一側（依部件表順序＝由後到前），讓前方部件輪廓完整。
- 線色用該部件最暗色往冷深紫壓暗（`--strength`，建議 0.6），不用純黑。

### 5.2 遠側壓暗（分前後的主力）
- 名稱含 `Far`、`InnerBack`、`Coat_Under` 的部件，整體乘 `FAR_DIM=0.78` 並偏冷。
- **用乘法**，保留原本的光澤與明暗紋理。

### 5.3 色盤量化：只做白外套
- 只量化 `Coat_L / Coat_R / Coat_InnerBack / Coat_Outer_Side / Coat_Under_Side`（16 幀共用 k-means 色盤，外套 5 色、內襯 4 色），去除雜點與閃爍。
- **絲襪、手臂、身體、頭不量化**（使用者已否決：量化會吃掉絲襪光澤）。
- 量化時保留原色的像素：亮度 < 40（舊描邊）與膚色（`R > 140 且 R − B > 30`，例如手、絲襪破洞落在外套範圍時）。

### 5.4 孤立點清理
- 只在已量化的外套部件內進行：與上下左右四鄰都不同、且鄰居有 ≥ 3 個同色的單點 → 改成鄰居眾數。

### 5.5 RUN 側跑用 `--run`
- 換成 `run_side` 部件表（色碼同 `ol_step5e`），並依側面深度重排順序。這個順序是推估的；手臂甩到身體後方的幾幀，內線偶爾會畫錯邊（見第 9 節）。

---

## 6. 參數速查

| 參數 | 位置 | 預設 | 說明 |
|---|---|---|---|
| `BOUNCE_GAIN` | 6e（環境變數） | **2.0** | 胸部局部變形放大倍率，使用者選定 2 倍 |
| `FLOW_SMOOTH` | 6e | 10.0 | 光流平滑；越大越整體、越不撕裂細線 |
| `HEM_Y` | 6e | 148 | 裙擺 y（240 畫布）；鏡頭或角色縮放改變時要重量 |
| `--strength` | 6d | 0.55（建議 0.6） | 內線壓暗強度 |
| `--far-dim` | 6d | 0.78 | 遠側部件亮度倍率，1 = 不壓暗 |
| `CONTRAST_GATE` | 6d | 60 | 兩側差異大於此值（×3）就不畫內線 |
| `K` | 6d | 外套 5／內襯 4 | 只列外套類部件 |

---

## 7. 禁止事項（使用者已明確否決的做法）

1. ❌ **不要在所有部件交界都描線**，否則會出現長方形框（Torso 切片邊）。
2. ❌ **不要量化絲襪／腿**，否則會失去絲襪光澤與明暗。
3. ❌ **STAY 上半身不要只做整塊平移**，否則胸部會失去彈性；必須用 3D 光流驅動。
4. ❌ **不要移除設計上的絲襪破洞**（原設定本來就缺一塊）。只移除「少數影格閃出來」的膚色或接縫線。
5. ❌ 不要覆蓋 `_clean.png` 或任何 3D 渲染原檔。
6. ❌ 不要用平均或雙線性縮小原畫；只能挑原色。

---

## 8. 驗收清單（每次產出都要跑）

1. **逐幀看 16 幀**，不要只看第 1 幀：用最近鄰放大 4～8 倍，把 `_clean` 和新版並排做成 GIF（75ms/幀）。
2. **上半身**：領子、領帶邊、馬甲綁帶、脖子陰影是否清楚。
3. **胸部彈性**：比較第 5 幀（最高）和第 13 幀（最低）的胸口形狀是否不同。
4. **裙擺下閃爍膚色**：在 `y = 148～172`、`x = 95～145` 範圍，計算「不屬於 ≥ 50% 影格持續膚色」的膚色像素數。合格標準：只剩手部（partid 為 `Arm_*`）的像素；原本第 2、8 幀約 15px 的接縫線必須歸零。
5. **設計破洞**：16 幀都要存在且位置穩定。
6. **沒有方框**：Torso 外框不能出現暗線。
7. **絲襪細節**：光澤、膝蓋高光要保留。
8. 自動對齊誤差值在正常範圍（第 4.2 節）。

---

## 9. 已知限制與後續方向

- **深度順序是推估的**：內線畫在哪一側依固定部件順序決定。根治方式是 Blender 多輸出一張 Z pass（深度圖），逐像素判斷前後。
- **RUN 背後大剪刀握把仍偏亂**：那是剪刀貼圖細節過多，後處理救不了。建議做低細節貼圖，或在 partid 把握把內圈獨立成一個部件。
- **原畫本身格子不規則**：貼回後少數位置（如外套翻領與身體交界）仍有不順的點。最佳解是由美術在 Aseprite 修一張乾淨的 240px 上半身圖，讓 6e 改讀那張。
- **3D 端根治方向**（若要重做 3D）：
  1. 貼圖改用以 xBRZ 等像素風演算法放大 4～6 倍的平滑版本，取樣改 Linear，讓縮小時是從清楚的形狀重新產生像素；
  2. 領子、領帶等結構改用獨立模型部件 + partid，讓線條由輪廓產生，而不是畫在貼圖上。

---

## 10. 產出檔案位置

| 檔案 | 位置 |
|---|---|
| MOVE 最終序列圖 | `OL\sprites_240px\OL_43Head_move_<armed/unarmed>_<right/left>_240px_stamp.png` |
| STAY 最終序列圖 | `OL\sprites_240px\OL_43Head_stay_<armed/unarmed>_<right/left>_240px_stamp.png` |
| RUN 結構處理試作 | `OL\sprites_240px\OL_43Head_run_es_armed_right_240px_structure.png` |
| 腳本 | `OL\scripts\ol_step6d_structure_pass.py`、`OL\scripts\ol_step6e_upperbody_stamp.py` |
| QA 對比動畫 | `OL\qa\stay_all4_compare.gif` 等 |
