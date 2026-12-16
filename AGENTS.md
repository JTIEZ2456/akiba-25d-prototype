# Akiba 2.5D Prototype — Agent 作業指引

本專案為 Godot 4.7.2 2.5D/3D 混合動作原型（路徑：`D:\godot\akiba_demo`）。所有參與本專案的 Agent 在動工前請先閱讀以下對應規範文件。

For any game-development task, load the `router` skill first and follow the skill it points to.

## 必讀規範與設定檔

1. **OL 4.3 頭身三轉二序列圖清晰化流程（必讀）**：
   - 請先完整閱讀 [OL_SPRITE_CLARITY_PIPELINE.md](./OL_SPRITE_CLARITY_PIPELINE.md) 再處理任何 OL 序列圖後製。
   - **六條紅線（使用者已明確否決，禁止違反）**：
     1. 不要在所有部件交界描線（僅走 `LINE_PAIRS` 白名單，嚴禁畫 `Torso <-> Coat/Leg/Head` 造成方框）。
     2. 不要量化絲襪／腿／手臂／身體／頭（只量化白外套與內襯 `K=5/4`）。
     3. `STAY` 上半身不要整塊平移（必須用 `ol_step6e` 3D 光流 + `BOUNCE_GAIN=2.0`）。
     4. 不要移除設計上的裙擺下絲襪破洞（保留 `>= 50%` 影格持續膚色，只清瞬時閃爍與接縫）。
     5. 永遠不要覆蓋 `*_240px_clean.png` 或任何 3D 渲染原檔（新產出存 `*_240px_stamp.png` / `*_240px_structure.png`）。
     6. 原畫縮放禁止平均或雙線性內插（只挑最接近中位數的原色）。
   - 每次產出必須逐幀完成該文件第 8 節的 **8 項驗收清單**。

2. **OL 角色視覺設定與立繪鎖臉配方**：
   - 見 [art-source/characters/ol_43head/ol_character_bible.json](./art-source/characters/ol_43head/ol_character_bible.json)。
   - 立繪生成使用本地 ComfyUI（`waiIllustriousSDXL_v170.safetensors` + `(ciloranko:0.35), (ningen mame:0.35)`）與兩段式臉部 inpaint，嚴禁在未確認下改用不同風格模型覆蓋。

3. **角色 3D→2D 通用管線 Skill**：
   - 完整 4 階段流程與防呆清單同步維護於 `F:\gemini\.agents\skills\qchibi-3d2d-pixel-pipeline\SKILL.md`。

4. **像素完美渲染（2026-12-11 起）**：
   - 3D 世界畫到 640x360 的 SubViewport，再用 NEAREST 放大 2 倍；HUD 維持全解析度（見 `akiba_stage_01.gd` 的 `_build_world_view()`）。
   - `WORLD_PX = 0.0120`（角色 `pixel_size`）、`CAMERA_FOV = 26.26`、`CAMERA_ORTHO_SIZE = 4.32` 三者綁定：中間走道（Z=0.2）上 1 圖像素 = 1 低解析度像素。**任何一個改動都會讓像素粗細不均**，要改必須三者一起重算。
   - 前後（Z 軸）移動是遊戲玩法，保留透視相機，不要改成預設正交。
   - 新角色／敵人的 `pixel_size` 請用 `WORLD_PX` 的整數倍；角色大小在序列圖輸出時調整，不要用非整數 `pixel_size` 縮放。
   - F3 可切換像素完美渲染開／關做比較。

## 工具鏈與驗證要求

- **Godot 4.7.2 驗證（每次改動腳本或素材後必跑）**：
  ```powershell
  & "D:\godot\Godot_v4.7.2-stable_win64_console.exe" --headless --path "D:\godot\akiba_demo" --quit-after 30
  ```
  必須 exit code `0` 且無 parse / load 錯誤（注意 GDScript 4.7.2 從無型別 Dictionary 取值不可用 `:=` 推導 `bool`，須顯式標註 `: bool`）。
- **Blender CLI**：執行 Python 腳本一律加上 `--python-exit-code 1`。
- **序列圖後製 Python 套件**：`numpy pillow scipy scikit-learn opencv-python`。
