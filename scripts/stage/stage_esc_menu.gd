extends ColorRect
class_name StageEscMenu

## ESC 系統選單（畫面與圖層／角色與測試／操作說明 三個分頁）— 自 akiba_stage_01.gd 拆出。
## 本節點本身就是原本的半透明遮罩 hud_esc_overlay。

var stage: AkibaStage

var esc_active_tab: int = 0
var esc_stage_info_lbl: Label
var esc_tab_btns: Array[Button] = []
var esc_tab_pages: Array[Control] = []
var esc_layer_btns: Dictionary = {}
var esc_cam_btn: Button
var esc_sfx_btn: Button
var esc_armed_btn: Button
var esc_broken_btn: Button
var esc_scale_lbl: Label


## 需在加入場景樹（加到 StageHud 之下）之後呼叫
func build() -> void:
	color = Color(0.03, 0.04, 0.08, 0.64)
	set_anchors_preset(Control.PRESET_FULL_RECT)
	z_index = 40
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)

	var modal := StageUiKit.make_panel(Vector2.ZERO, Vector2(680, 500), Color(0.38, 0.88, 1.0, 0.92))
	modal.z_index = 45
	modal.mouse_filter = Control.MOUSE_FILTER_STOP
	var m_st: StyleBoxFlat = modal.get_theme_stylebox("panel")
	if m_st != null:
		m_st.bg_color = Color(0.06, 0.08, 0.14, 0.96)
		m_st.set_corner_radius_all(10)
		m_st.set_content_margin_all(18)
	center.add_child(modal)

	var root_vb := VBoxContainer.new()
	root_vb.add_theme_constant_override("separation", 12)
	modal.add_child(root_vb)

	# ---- Modal Header ----
	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 10)
	root_vb.add_child(header)

	var title_vb := VBoxContainer.new()
	title_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_vb.add_theme_constant_override("separation", 2)
	header.add_child(title_vb)

	var title_lbl := Label.new()
	title_lbl.text = "系統選單 · 除錯與設定"
	title_lbl.add_theme_font_size_override("font_size", 19)
	title_lbl.add_theme_color_override("font_color", Color(0.96, 0.98, 1.0))
	title_vb.add_child(title_lbl)

	esc_stage_info_lbl = Label.new()
	esc_stage_info_lbl.add_theme_font_size_override("font_size", 12)
	esc_stage_info_lbl.add_theme_color_override("font_color", Color(0.62, 0.78, 0.94))
	title_vb.add_child(esc_stage_info_lbl)

	var close_btn := StageUiKit.make_menu_btn("✕", Vector2(34, 30))
	close_btn.pressed.connect(func() -> void: stage._set_esc_menu_open(false))
	header.add_child(close_btn)

	# ---- Category Tabs ----
	var tab_row := HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 8)
	root_vb.add_child(tab_row)

	esc_tab_btns.clear()
	esc_tab_pages.clear()
	var tab_titles: Array[String] = ["畫面與圖層", "角色與測試", "操作說明"]
	for i in range(tab_titles.size()):
		var tb := StageUiKit.make_menu_btn(tab_titles[i], Vector2(130, 32))
		tb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var idx: int = i
		tb.pressed.connect(func() -> void: set_tab(idx))
		tab_row.add_child(tb)
		esc_tab_btns.append(tb)

	var sep1 := HSeparator.new()
	root_vb.add_child(sep1)

	# ---- Tab Content Host ----
	var content_host := Control.new()
	content_host.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content_host.custom_minimum_size = Vector2(0, 290)
	root_vb.add_child(content_host)

	# === TAB 0: 畫面與圖層 ===
	var page_layers := VBoxContainer.new()
	page_layers.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_layers.add_theme_constant_override("separation", 12)
	content_host.add_child(page_layers)
	esc_tab_pages.append(page_layers)

	page_layers.add_child(StageUiKit.make_section_label("背景圖層開關（遊戲中也可直接按 1～5 切換）"))
	var layer_grid := GridContainer.new()
	layer_grid.columns = 2
	layer_grid.add_theme_constant_override("h_separation", 10)
	layer_grid.add_theme_constant_override("v_separation", 10)
	page_layers.add_child(layer_grid)

	esc_layer_btns.clear()
	var layer_defs: Array = [
		{"key": "sky", "label": "[1] 藍天背景"},
		{"key": "clouds", "label": "[2] 飄動雲朵"},
		{"key": "highrise", "label": "[3] 遠景高樓"},
		{"key": "buildings", "label": "[4] 2-3F 商店街"},
		{"key": "props", "label": "[5] 3D 街道物件"},
	]
	for ld_var in layer_defs:
		var ld: Dictionary = ld_var
		var lkey: String = String(ld["key"])
		var btn := StageUiKit.make_menu_btn(String(ld["label"]), Vector2(0, 36))
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.pressed.connect(func() -> void: stage._toggle_world_layer(lkey))
		layer_grid.add_child(btn)
		esc_layer_btns[lkey] = {"btn": btn, "label": String(ld["label"])}

	page_layers.add_child(StageUiKit.make_section_label("鏡頭投影與音效設定"))
	var cam_sfx_row := HBoxContainer.new()
	cam_sfx_row.add_theme_constant_override("separation", 10)
	page_layers.add_child(cam_sfx_row)

	esc_cam_btn = StageUiKit.make_menu_btn("[6] 鏡頭模式：3D 透視", Vector2(0, 38))
	esc_cam_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_cam_btn.pressed.connect(stage._toggle_camera_projection)
	cam_sfx_row.add_child(esc_cam_btn)

	esc_sfx_btn = StageUiKit.make_menu_btn("[M] 戰鬥音效：開", Vector2(0, 38))
	esc_sfx_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_sfx_btn.pressed.connect(stage._toggle_sfx)
	cam_sfx_row.add_child(esc_sfx_btn)

	# === TAB 1: 角色與測試 ===
	var page_char := VBoxContainer.new()
	page_char.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_char.add_theme_constant_override("separation", 12)
	content_host.add_child(page_char)
	esc_tab_pages.append(page_char)

	page_char.add_child(StageUiKit.make_section_label("角色狀態與外觀"))
	var char_row := HBoxContainer.new()
	char_row.add_theme_constant_override("separation", 10)
	page_char.add_child(char_row)

	esc_armed_btn = StageUiKit.make_menu_btn("[V] OL 持武：扛巨剪", Vector2(0, 38))
	esc_armed_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_armed_btn.pressed.connect(stage._toggle_ol_armed)
	char_row.add_child(esc_armed_btn)

	esc_broken_btn = StageUiKit.make_menu_btn("[P] 破衣模式：關", Vector2(0, 38))
	esc_broken_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_broken_btn.pressed.connect(stage._toggle_broken_clothes)
	char_row.add_child(esc_broken_btn)

	page_char.add_child(StageUiKit.make_section_label("角色顯示比例微調（快捷鍵 - / =）"))
	var scale_row := HBoxContainer.new()
	scale_row.add_theme_constant_override("separation", 8)
	page_char.add_child(scale_row)

	var scale_dec_btn := StageUiKit.make_menu_btn("－ 縮小", Vector2(96, 34))
	scale_dec_btn.pressed.connect(func() -> void: stage._adjust_player_scale(-0.0005))
	scale_row.add_child(scale_dec_btn)

	esc_scale_lbl = Label.new()
	esc_scale_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_scale_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	esc_scale_lbl.add_theme_font_size_override("font_size", 14)
	esc_scale_lbl.add_theme_color_override("font_color", Color(0.86, 0.94, 1.0))
	scale_row.add_child(esc_scale_lbl)

	var scale_inc_btn := StageUiKit.make_menu_btn("＋ 放大", Vector2(96, 34))
	scale_inc_btn.pressed.connect(func() -> void: stage._adjust_player_scale(+0.0005))
	scale_row.add_child(scale_inc_btn)

	var scale_rst_btn := StageUiKit.make_menu_btn("預設", Vector2(72, 34))
	scale_rst_btn.pressed.connect(stage._reset_player_scale)
	scale_row.add_child(scale_rst_btn)

	page_char.add_child(StageUiKit.make_section_label("快速測試功能"))
	var test_row := HBoxContainer.new()
	test_row.add_theme_constant_override("separation", 10)
	page_char.add_child(test_row)

	var hit_btn := StageUiKit.make_menu_btn("[T] 測試受擊（播立繪 CLICK）", Vector2(0, 38))
	hit_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hit_btn.pressed.connect(func() -> void:
		stage._set_esc_menu_open(false)
		stage._trigger_test_hit()
		stage._update_hud()
	)
	test_row.add_child(hit_btn)

	var reload_btn := StageUiKit.make_menu_btn("[B] 熱重載 OL 序列圖", Vector2(0, 38))
	reload_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reload_btn.pressed.connect(stage._reload_ol_sheets_action)
	test_row.add_child(reload_btn)

	var viewer_btn := StageUiKit.make_menu_btn("[F2] 開啟角色／怪物動畫檢視編輯器", Vector2(0, 38))
	viewer_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	StageUiKit.style_menu_button(viewer_btn, Color(0.18, 0.28, 0.48, 0.96), Color(0.45, 0.85, 1.0, 0.96), Color(0.98, 0.99, 1.0))
	viewer_btn.pressed.connect(stage._open_anim_viewer)
	page_char.add_child(viewer_btn)

	# === TAB 2: 操作說明 ===
	var page_help := HBoxContainer.new()
	page_help.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_help.add_theme_constant_override("separation", 16)
	content_host.add_child(page_help)
	esc_tab_pages.append(page_help)

	var left_col := VBoxContainer.new()
	left_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_col.add_theme_constant_override("separation", 8)
	page_help.add_child(left_col)
	left_col.add_child(StageUiKit.make_section_label("戰鬥與移動"))
	for pair in [
		["WASD / 方向鍵", "走路（MOVE）"],
		["連按兩下移動鍵", "疾跑（RUN，按住持續跑）"],
		["Space", "跳躍"],
		["J / 滑鼠左鍵", "攻擊（三連斬 / 疊加連段）"],
		["Q / E", "切換角色（援護進場續連）"],
		["受擊取消", "受擊時按任意移動/跳/攻擊/切角可立即取消"],
	]:
		left_col.add_child(StageUiKit.make_keybind_row(pair[0], pair[1]))

	var right_col := VBoxContainer.new()
	right_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_col.add_theme_constant_override("separation", 8)
	page_help.add_child(right_col)
	right_col.add_child(StageUiKit.make_section_label("系統與除錯快捷鍵"))
	for pair2 in [
		["ESC", "開啟 / 關閉系統選單"],
		["F2", "角色／怪物動畫編輯器"],
		["F3", "像素完美渲染 開 / 關（比較用）"],
		["P / V", "破衣切換 / OL 持武切換"],
		["1 ～ 5 / 6", "背景圖層 / 鏡頭切換"],
		["- / =", "調整角色顯示比例（像素完美模式下停用）"],
		["T / B / R", "測試受擊 / 重載圖 / 重置"],
		["M / H", "戰鬥音效開關 / 隱藏右上鈕"],
	]:
		right_col.add_child(StageUiKit.make_keybind_row(pair2[0], pair2[1]))

	var sep2 := HSeparator.new()
	root_vb.add_child(sep2)

	# ---- Modal Footer ----
	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 10)
	root_vb.add_child(footer)

	var reset_btn := StageUiKit.make_menu_btn("[R] 重置關卡", Vector2(126, 36))
	reset_btn.pressed.connect(func() -> void:
		stage._reset_stage()
		stage._set_esc_menu_open(false)
		stage._update_hud()
	)
	footer.add_child(reset_btn)

	var footer_viewer_btn := StageUiKit.make_menu_btn("[F2] 動畫編輯器", Vector2(138, 36))
	StageUiKit.style_menu_button(footer_viewer_btn, Color(0.18, 0.28, 0.48, 0.96), Color(0.45, 0.85, 1.0, 0.96), Color(0.98, 0.99, 1.0))
	footer_viewer_btn.pressed.connect(stage._open_anim_viewer)
	footer.add_child(footer_viewer_btn)

	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	footer.add_child(spacer)

	var quit_btn := StageUiKit.make_menu_btn("結束遊戲", Vector2(116, 36))
	StageUiKit.style_menu_button(quit_btn, Color(0.32, 0.10, 0.16, 0.94), Color(0.95, 0.36, 0.45, 0.92), Color(1.0, 0.88, 0.90))
	quit_btn.pressed.connect(func() -> void: get_tree().quit())
	footer.add_child(quit_btn)

	var resume_btn := StageUiKit.make_menu_btn("繼續遊戲 (ESC)", Vector2(150, 36))
	StageUiKit.style_menu_button(resume_btn, Color(0.14, 0.40, 0.56, 0.96), Color(0.42, 0.92, 1.0, 0.98), Color(1.0, 1.0, 1.0))
	resume_btn.pressed.connect(func() -> void: stage._set_esc_menu_open(false))
	footer.add_child(resume_btn)

	set_tab(0)
	sync_controls()


func set_tab(tab_idx: int) -> void:
	esc_active_tab = clampi(tab_idx, 0, esc_tab_pages.size() - 1)
	for i in range(esc_tab_pages.size()):
		esc_tab_pages[i].visible = (i == esc_active_tab)
	for i in range(esc_tab_btns.size()):
		var active: bool = (i == esc_active_tab)
		StageUiKit.style_menu_button(
			esc_tab_btns[i],
			Color(0.16, 0.34, 0.48, 0.96) if active else Color(0.10, 0.13, 0.20, 0.92),
			Color(0.38, 0.90, 1.0, 0.98) if active else Color(0.26, 0.32, 0.44, 0.85),
			Color(0.98, 0.99, 1.0) if active else Color(0.72, 0.78, 0.88)
		)


func sync_controls() -> void:
	var vis_map: Dictionary = {
		"sky": stage.layer_sky.visible,
		"clouds": stage.layer_clouds.visible,
		"highrise": stage.layer_highrise.visible,
		"buildings": stage.layer_buildings.visible,
		"props": stage.layer_props_3d.visible,
	}
	for lkey_var in esc_layer_btns.keys():
		var lkey: String = String(lkey_var)
		var entry: Dictionary = esc_layer_btns[lkey]
		var btn: Button = entry["btn"]
		var is_on: bool = bool(vis_map.get(lkey, true))
		btn.text = "%s：%s" % [String(entry["label"]), "開" if is_on else "關"]
		StageUiKit.style_toggle_btn(btn, is_on, Color(0.12, 0.34, 0.38, 0.95), Color(0.32, 0.88, 0.92, 0.95))

	if esc_cam_btn != null:
		esc_cam_btn.text = "[6] 鏡頭投影：%s" % ("正交 (Orthographic)" if stage.cam_is_ortho else "3D 透視 (Perspective)")
		StageUiKit.style_toggle_btn(esc_cam_btn, not stage.cam_is_ortho, Color(0.14, 0.28, 0.46, 0.95), Color(0.42, 0.78, 1.0, 0.95))

	if esc_sfx_btn != null and stage.sfx != null:
		esc_sfx_btn.text = "[M] 戰鬥音效：%s" % ("開" if stage.sfx.enabled else "關")
		StageUiKit.style_toggle_btn(esc_sfx_btn, stage.sfx.enabled, Color(0.14, 0.36, 0.32, 0.95), Color(0.38, 0.92, 0.76, 0.95))

	if esc_armed_btn != null:
		esc_armed_btn.text = "[V] OL 持武：%s" % ("扛巨剪" if stage.ol_armed else "徒手")
		StageUiKit.style_toggle_btn(esc_armed_btn, stage.ol_armed, Color(0.36, 0.18, 0.36, 0.95), Color(0.96, 0.45, 0.78, 0.95))

	if esc_broken_btn != null:
		esc_broken_btn.text = "[P] 破衣模式：%s" % ("開" if stage.broken_clothes_enabled else "關")
		StageUiKit.style_toggle_btn(esc_broken_btn, stage.broken_clothes_enabled, Color(0.56, 0.14, 0.34, 0.95), Color(1.0, 0.48, 0.78, 0.95))

	if esc_scale_lbl != null and stage.player_sprite != null:
		esc_scale_lbl.text = "%.4f（高約 %.2fm）" % [stage.player_sprite.pixel_size, 116.0 * stage.player_sprite.pixel_size]


func update_stage_info() -> void:
	if esc_stage_info_lbl == null:
		return
	esc_stage_info_lbl.text = "第一大關：秋葉原街道 (2.5D/3D 混合架構 · 座標 X=%.1f Z=%.1f)" % [
		stage.player_body.position.x, stage.player_body.position.z
	]
