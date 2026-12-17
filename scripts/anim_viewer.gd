extends Control

## Akiba 2.5D — Character & Monster Animation Viewer / Editor (Godot 4.7.2)
## Data-driven inspector & parameter editor for all current and future characters & monsters:
##   - Reads & saves `res://data/anim_catalog.json` (FPS, floor_y, head_y, frame_w/h, loop, start_frame, frame_count)
##   - Auto-scans `res://assets/sprites/` to discover newly added character/monster PNG sheets automatically
##   - Crisp NEAREST pixel viewport with integer Zoom (1x..6x), drag-pan, 4 backdrops (Light/Dark/Checker/Green)
##   - Floor Y line, Head Y line, Frame Grid/Centerline, Onion Skin (prev/next frame ghosts), Compare STAY side-by-side
##   - Frame-by-frame scrubber, keyboard transport (Space/Comma/Period/R/F2/ESC), hot-reload PNG from disk
##   - Built-in "+ 新增角色/怪物" modal to register future characters/monsters without editing JSON by hand

const CATALOG_PATH := "res://data/anim_catalog.json"
const GAME_SCENE_PATH := "res://scenes/akiba_stage_01.tscn"
const SPRITES_SCAN_ROOT := "res://assets/sprites"
const PixelAtlasScript = preload("res://scripts/stage/pixel_vfx_atlas.gd")

const OL_ATK1_DURS: Array[float] = [
	0.024, 0.022, 0.022, 0.024, 0.022, 0.020, 0.018, 0.024,
	0.036, 0.036, 0.048, 0.048,
	0.036, 0.110, 0.052,
	0.042, 0.115, 0.055, 0.125,
]
const OL_ATK2_DURS: Array[float] = [
	0.045, 0.055, 0.050, 0.085, 0.065, 0.055,
	0.055, 0.085, 0.105, 0.060, 0.095, 0.095, 0.065, 0.050, 0.055,
	0.065, 0.095, 0.085, 0.060, 0.055, 0.055,
]
const OL_HURT_DURS: Array[float] = [
	0.055, 0.085, 0.105, 0.105, 0.110, 0.100, 0.085, 0.110,
]
const OL_JUMP_DURS: Array[float] = [
	0.055, 0.075, 0.065, 0.080, 0.075, 0.115, 0.075, 0.085, 0.085, 0.065,
]
const OL_STAY2_DURS: Array[float] = [
	0.095, 0.085, 0.075, 0.075, 0.085, 0.105,
	0.125, 0.115,
	0.075, 0.070, 0.075, 0.125,
	0.115, 0.115, 0.110, 0.105,
]
const FINA_COMBO_DURS: Array[float] = [
	0.090, 0.062, 0.130, 0.080, 0.075, 0.090,
	0.062, 0.130, 0.080, 0.090,
	0.100, 0.115, 0.058, 0.175, 0.105, 0.090, 0.100, 0.130,
]
const VFX_WINDUP_DURS: Array[float] = [0.022, 0.024, 0.024, 0.022]
const VFX_SLASH_DURS: Array[float]  = [0.028, 0.038, 0.038, 0.036, 0.034, 0.030]
const VFX_RING_DURS: Array[float]   = [0.032, 0.042, 0.045, 0.042, 0.038]

# Data state
var catalog_data: Dictionary = {}
var entities: Array = []
var tex_cache: Dictionary = {}
var vfx_atlas: PixelAtlasScript

# Selection state
var category_filter: String = "all"  # "all" | "character" | "monster"
var cur_entity_idx: int = 0
var cur_anim_idx: int = 0
var cur_armed: bool = true
var cur_facing: String = "right"
var cur_flip_h: bool = false

# Playback & Viewport state
var is_playing: bool = true
var play_speed: float = 1.0
var anim_accum: float = 0.0
var cur_anim_time: float = 0.0
var cur_local_frame: int = 0
var zoom_level: float = 2.0
var pan_offset: Vector2 = Vector2.ZERO
var is_panning: bool = false
var pan_last_mouse: Vector2 = Vector2.ZERO
var bg_mode: int = 0  # 0=Light Studio #EAECEF, 1=Dark #1C1F2A, 2=Checker, 3=Green Screen

# Overlays
var show_floor_line: bool = true
var show_head_line: bool = true
var show_grid: bool = false
var show_onion: bool = false
var show_compare_stay: bool = false
var show_attack_vfx: bool = true
var use_real_timing: bool = true

# UI Nodes
var canvas_ctrl: Control
var cat_btns: Dictionary = {}
var entity_list_vb: VBoxContainer
var anim_list_vb: VBoxContainer
var armed_btn: Button
var facing_btn: Button
var flip_btn: Button
var play_btn: Button
var frame_slider: HSlider
var frame_readout_lbl: Label
var speed_btns: Dictionary = {}
var zoom_btns: Dictionary = {}
var bg_btns: Dictionary = {}
var overlay_btns: Dictionary = {}

# Inspector Controls
var info_lbl: Label
var status_toast_lbl: Label
var spin_fps: SpinBox
var spin_floor_y: SpinBox
var spin_head_y: SpinBox
var spin_frame_w: SpinBox
var spin_frame_h: SpinBox
var spin_start_f: SpinBox
var spin_count_f: SpinBox
var chk_loop: CheckBox
var suppress_inspector_signals: bool = false

# Add Entity Modal
var add_modal_overlay: ColorRect
var add_cat_opt: OptionButton
var add_id_edit: LineEdit
var add_name_edit: LineEdit
var add_anim_id_edit: LineEdit
var add_path_edit: LineEdit
var add_fw_spin: SpinBox
var add_fh_spin: SpinBox
var add_fps_spin: SpinBox


class _AnimCanvas extends Control:
	var owner_viewer: Control = null

	func _draw() -> void:
		if owner_viewer != null and owner_viewer.has_method("_draw_viewport_canvas"):
			owner_viewer.call("_draw_viewport_canvas", self)

	func _gui_input(event: InputEvent) -> void:
		if owner_viewer != null and owner_viewer.has_method("_on_canvas_gui_input"):
			owner_viewer.call("_on_canvas_gui_input", event)


func _ready() -> void:
	vfx_atlas = PixelAtlasScript.new()
	for th in ["ol_violet", "ol_finisher", "jk_cyan"]:
		vfx_atlas.get_pack(th)
	_load_catalog()
	_build_ui()
	_rebuild_entity_list()
	if entities.size() > 0:
		_select_entity(0)
	print("[AnimViewer] Ready! Entities loaded: %d (Characters & Monsters Editor + Pixel VFX Preview)" % entities.size())


func _load_catalog() -> void:
	var abs_p: String = ProjectSettings.globalize_path(CATALOG_PATH)
	if FileAccess.file_exists(abs_p):
		var raw: String = FileAccess.get_file_as_string(abs_p)
		var parsed: Variant = JSON.parse_string(raw)
		if parsed is Dictionary:
			catalog_data = parsed
			var raw_ents: Variant = catalog_data.get("entities", [])
			if raw_ents is Array:
				entities = raw_ents
				return
	catalog_data = {"version": 1, "entities": []}
	entities = catalog_data["entities"]


func _save_catalog() -> bool:
	catalog_data["entities"] = entities
	var abs_p: String = ProjectSettings.globalize_path(CATALOG_PATH)
	var dir_p: String = abs_p.get_base_dir()
	DirAccess.make_dir_recursive_absolute(dir_p)
	var f: FileAccess = FileAccess.open(abs_p, FileAccess.WRITE)
	if f == null:
		_set_toast("儲存失敗：無法寫入 " + CATALOG_PATH, Color(1.0, 0.42, 0.42))
		return false
	f.store_string(JSON.stringify(catalog_data, "  "))
	f.close()
	_set_toast("已儲存設定至 " + CATALOG_PATH, Color(0.45, 0.98, 0.62))
	return true


func _load_tex_fresh(res_path: String, force_reload: bool = false) -> Texture2D:
	if res_path == "":
		return null
	if not force_reload and tex_cache.has(res_path):
		return tex_cache[res_path]
	var abs_p: String = ProjectSettings.globalize_path(res_path)
	if not FileAccess.file_exists(abs_p):
		return null
	var img: Image = Image.new()
	if img.load(abs_p) != OK:
		return null
	var tex: ImageTexture = ImageTexture.create_from_image(img)
	tex_cache[res_path] = tex
	return tex


func _get_cur_entity() -> Dictionary:
	if cur_entity_idx >= 0 and cur_entity_idx < entities.size():
		return entities[cur_entity_idx]
	return {}


func _get_cur_anim() -> Dictionary:
	var ent: Dictionary = _get_cur_entity()
	var anims: Array = ent.get("animations", [])
	if cur_anim_idx >= 0 and cur_anim_idx < anims.size():
		return anims[cur_anim_idx]
	return {}


func _resolve_variant_path(anim: Dictionary, armed_val: bool, facing_val: String) -> String:
	var variants: Dictionary = anim.get("variants", {})
	if variants.is_empty():
		return ""
	var arm_key: String = "armed" if armed_val else "unarmed"
	var primary: String = "%s_%s" % [arm_key, facing_val]
	if variants.has(primary):
		return String(variants[primary])
	var fallback_arm: String = "armed_%s" % facing_val
	if variants.has(fallback_arm):
		return String(variants[fallback_arm])
	if variants.has(facing_val):
		return String(variants[facing_val])
	if variants.has("default"):
		return String(variants["default"])
	var keys: Array = variants.keys()
	return String(variants[keys[0]])


func _get_effective_frame_count(ent: Dictionary, anim: Dictionary, tex: Texture2D) -> int:
	var fc: int = int(anim.get("frame_count", 0))
	if fc > 0:
		return fc
	if tex != null:
		var fw: int = maxi(1, int(ent.get("frame_w", tex.get_height())))
		return maxi(1, int(tex.get_width() / fw))
	return 1


# ==============================================================================
# UI CONSTRUCTION (Studio Dark Shell + Crisp Pixel Canvas)
# ==============================================================================
func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.08, 0.09, 0.13, 1.0)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var main_vb := VBoxContainer.new()
	main_vb.set_anchors_preset(Control.PRESET_FULL_RECT)
	main_vb.add_theme_constant_override("separation", 0)
	add_child(main_vb)

	# ---- TOP HEADER BAR (46px) ----
	var top_bar := _make_bar_panel(Color(0.06, 0.07, 0.11, 1.0), Color(0.24, 0.30, 0.42, 1.0))
	top_bar.custom_minimum_size = Vector2(0, 46)
	main_vb.add_child(top_bar)

	var top_hb := HBoxContainer.new()
	top_hb.add_theme_constant_override("separation", 10)
	top_bar.add_child(top_hb)

	var title_lbl := Label.new()
	title_lbl.text = "🎬 角色 / 怪物動畫檢視編輯器  ·  Akiba 2.5D Animation Studio"
	title_lbl.add_theme_font_size_override("font_size", 16)
	title_lbl.add_theme_color_override("font_color", Color(0.96, 0.98, 1.0))
	top_hb.add_child(title_lbl)

	status_toast_lbl = Label.new()
	status_toast_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	status_toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_toast_lbl.clip_text = true
	status_toast_lbl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	status_toast_lbl.add_theme_font_size_override("font_size", 12)
	status_toast_lbl.add_theme_color_override("font_color", Color(0.55, 0.88, 1.0))
	status_toast_lbl.text = "支援熱重載、⚡攻擊特效、0.1x 慢動作、洋蔥皮與 STAY 對比"
	top_hb.add_child(status_toast_lbl)

	var reload_top_btn := _make_btn("🔄 熱重載 (R)", Vector2(114, 30))
	reload_top_btn.pressed.connect(_reload_all_textures)
	top_hb.add_child(reload_top_btn)

	var back_btn := _make_btn("🎮 返回遊戲 (ESC/F2)", Vector2(156, 30))
	_style_btn(back_btn, Color(0.16, 0.36, 0.52, 1.0), Color(0.42, 0.88, 1.0, 1.0), Color(1.0, 1.0, 1.0))
	back_btn.pressed.connect(_return_to_game)
	top_hb.add_child(back_btn)

	# ---- MIDDLE 3-COLUMN WORKSPACE ----
	var mid_hb := HBoxContainer.new()
	mid_hb.size_flags_vertical = Control.SIZE_EXPAND_FILL
	mid_hb.add_theme_constant_override("separation", 0)
	main_vb.add_child(mid_hb)

	# === LEFT SIDEBAR (248px): Category Filter + Entity List + Animation List ===
	var left_panel := _make_bar_panel(Color(0.09, 0.10, 0.15, 1.0), Color(0.22, 0.26, 0.36, 1.0))
	left_panel.custom_minimum_size = Vector2(248, 0)
	mid_hb.add_child(left_panel)

	var left_vb := VBoxContainer.new()
	left_vb.add_theme_constant_override("separation", 6)
	left_panel.add_child(left_vb)

	left_vb.add_child(_make_sec_lbl("1. 角色 / 怪物清單"))
	var cat_hb := HBoxContainer.new()
	cat_hb.add_theme_constant_override("separation", 4)
	left_vb.add_child(cat_hb)
	for cdef in [["all", "全部"], ["character", "角色"], ["monster", "怪物"]]:
		var ck: String = String(cdef[0])
		var cb := _make_btn(String(cdef[1]), Vector2(0, 26))
		cb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cb.pressed.connect(func() -> void: _set_category_filter(ck))
		cat_hb.add_child(cb)
		cat_btns[ck] = cb

	var ent_scroll := ScrollContainer.new()
	ent_scroll.custom_minimum_size = Vector2(0, 120)
	ent_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_vb.add_child(ent_scroll)

	entity_list_vb = VBoxContainer.new()
	entity_list_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	entity_list_vb.add_theme_constant_override("separation", 4)
	ent_scroll.add_child(entity_list_vb)

	var scan_hb := HBoxContainer.new()
	scan_hb.add_theme_constant_override("separation", 6)
	left_vb.add_child(scan_hb)

	var scan_btn := _make_btn("🔍 掃描新圖集", Vector2(0, 28))
	scan_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scan_btn.pressed.connect(_scan_sprites_folder)
	scan_hb.add_child(scan_btn)

	var add_btn := _make_btn("＋ 新增條目", Vector2(0, 28))
	add_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_style_btn(add_btn, Color(0.18, 0.34, 0.24, 1.0), Color(0.40, 0.88, 0.56, 1.0), Color(0.96, 1.0, 0.96))
	add_btn.pressed.connect(func() -> void: _set_add_modal_open(true))
	scan_hb.add_child(add_btn)

	left_vb.add_child(HSeparator.new())
	left_vb.add_child(_make_sec_lbl("2. 動作項目"))

	var anim_scroll := ScrollContainer.new()
	anim_scroll.custom_minimum_size = Vector2(0, 100)
	anim_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_vb.add_child(anim_scroll)

	anim_list_vb = VBoxContainer.new()
	anim_list_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	anim_list_vb.add_theme_constant_override("separation", 4)
	anim_scroll.add_child(anim_list_vb)

	left_vb.add_child(HSeparator.new())
	left_vb.add_child(_make_sec_lbl("3. 變體 / 朝向"))
	var var_hb := HBoxContainer.new()
	var_hb.add_theme_constant_override("separation", 4)
	left_vb.add_child(var_hb)

	armed_btn = _make_btn("持武", Vector2(0, 30))
	armed_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	armed_btn.pressed.connect(func() -> void:
		cur_armed = not cur_armed
		_sync_variant_buttons()
		canvas_ctrl.queue_redraw()
		_refresh_inspector()
	)
	var_hb.add_child(armed_btn)

	facing_btn = _make_btn("朝右", Vector2(0, 30))
	facing_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	facing_btn.pressed.connect(func() -> void:
		cur_facing = "left" if cur_facing == "right" else "right"
		_sync_variant_buttons()
		canvas_ctrl.queue_redraw()
		_refresh_inspector()
	)
	var_hb.add_child(facing_btn)

	flip_btn = _make_btn("鏡像:關", Vector2(0, 30))
	flip_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	flip_btn.pressed.connect(func() -> void:
		cur_flip_h = not cur_flip_h
		_sync_variant_buttons()
		canvas_ctrl.queue_redraw()
	)
	var_hb.add_child(flip_btn)

	# === CENTER VIEWPORT (EXPAND) ===
	var center_vb := VBoxContainer.new()
	center_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	center_vb.size_flags_vertical = Control.SIZE_EXPAND_FILL
	center_vb.add_theme_constant_override("separation", 0)
	mid_hb.add_child(center_vb)

	# Viewport Quick Toolbar (2 compact rows so it NEVER overflows 1280px width!)
	var vbar := _make_bar_panel(Color(0.11, 0.13, 0.18, 1.0), Color(0.22, 0.26, 0.36, 1.0))
	vbar.custom_minimum_size = Vector2(0, 62)
	center_vb.add_child(vbar)

	var vbar_vb := VBoxContainer.new()
	vbar_vb.add_theme_constant_override("separation", 4)
	vbar.add_child(vbar_vb)

	# Row 1: Zoom & Backdrop
	var vhb1 := HBoxContainer.new()
	vhb1.add_theme_constant_override("separation", 5)
	vbar_vb.add_child(vhb1)

	var z_lbl := Label.new()
	z_lbl.text = "縮放:"
	z_lbl.add_theme_font_size_override("font_size", 12)
	vhb1.add_child(z_lbl)
	for zv in [1.0, 2.0, 3.0, 4.0, 6.0]:
		var zf: float = float(zv)
		var zb := _make_btn("%dx" % int(zf), Vector2(32, 22))
		zb.pressed.connect(func() -> void: _set_zoom(zf))
		vhb1.add_child(zb)
		zoom_btns[int(zf)] = zb

	var rst_view := _make_btn("歸零", Vector2(40, 22))
	rst_view.pressed.connect(func() -> void:
		pan_offset = Vector2.ZERO
		canvas_ctrl.queue_redraw()
	)
	vhb1.add_child(rst_view)

	vhb1.add_child(VSeparator.new())
	var bg_lbl := Label.new()
	bg_lbl.text = "背景:"
	bg_lbl.add_theme_font_size_override("font_size", 12)
	vhb1.add_child(bg_lbl)
	for bdef in [[0, "亮灰"], [1, "深色"], [2, "棋盤"], [3, "綠幕"]]:
		var bi: int = int(bdef[0])
		var bb := _make_btn(String(bdef[1]), Vector2(40, 22))
		bb.pressed.connect(func() -> void: _set_bg_mode(bi))
		vhb1.add_child(bb)
		bg_btns[bi] = bb

	# Row 2: Guides, Onion Skin, Compare STAY, Attack VFX & Real Combat Timing
	var vhb2 := HBoxContainer.new()
	vhb2.add_theme_constant_override("separation", 5)
	vbar_vb.add_child(vhb2)

	var ov_lbl := Label.new()
	ov_lbl.text = "檢視:"
	ov_lbl.add_theme_font_size_override("font_size", 12)
	vhb2.add_child(ov_lbl)
	for odef in [
		["floor", "地面線"],
		["head", "頭頂線"],
		["grid", "框線"],
		["onion", "洋蔥皮"],
		["compare", "對比STAY"],
		["vfx", "⚡特效"],
		["timing", "實戰節奏"],
	]:
		var ok: String = String(odef[0])
		var ob := _make_btn(String(odef[1]), Vector2(52, 22))
		ob.pressed.connect(func() -> void: _toggle_overlay(ok))
		vhb2.add_child(ob)
		overlay_btns[ok] = ob

	# Interactive Pixel Canvas
	var c_inst := _AnimCanvas.new()
	c_inst.owner_viewer = self
	c_inst.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c_inst.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c_inst.clip_contents = true
	c_inst.mouse_filter = Control.MOUSE_FILTER_STOP
	c_inst.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	center_vb.add_child(c_inst)
	canvas_ctrl = c_inst

	# === RIGHT INSPECTOR / EDITOR PANEL (256px, scrollable so it NEVER pushes bottom bar off 720p!) ===
	var right_panel := _make_bar_panel(Color(0.09, 0.10, 0.15, 1.0), Color(0.22, 0.26, 0.36, 1.0))
	right_panel.custom_minimum_size = Vector2(256, 0)
	mid_hb.add_child(right_panel)

	var right_scroll := ScrollContainer.new()
	right_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	right_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right_panel.add_child(right_scroll)

	var right_vb := VBoxContainer.new()
	right_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_vb.add_theme_constant_override("separation", 6)
	right_scroll.add_child(right_vb)

	right_vb.add_child(_make_sec_lbl("動畫與圖集資訊"))
	info_lbl = Label.new()
	info_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info_lbl.add_theme_font_size_override("font_size", 12)
	info_lbl.add_theme_color_override("font_color", Color(0.84, 0.88, 0.96))
	right_vb.add_child(info_lbl)

	right_vb.add_child(HSeparator.new())
	right_vb.add_child(_make_sec_lbl("參數編輯（即時生效）"))

	var grid_p := GridContainer.new()
	grid_p.columns = 2
	grid_p.add_theme_constant_override("h_separation", 8)
	grid_p.add_theme_constant_override("v_separation", 6)
	right_vb.add_child(grid_p)

	spin_fps = _add_spin_row(grid_p, "播放 FPS", 1.0, 60.0, 0.5, 15.0)
	spin_floor_y = _add_spin_row(grid_p, "地面線 Y", 0.0, 512.0, 1.0, 208.0)
	spin_head_y = _add_spin_row(grid_p, "頭頂線 Y", 0.0, 512.0, 1.0, 89.0)
	spin_frame_w = _add_spin_row(grid_p, "單幀寬 W", 16.0, 512.0, 1.0, 240.0)
	spin_frame_h = _add_spin_row(grid_p, "單幀高 H", 16.0, 512.0, 1.0, 240.0)
	spin_start_f = _add_spin_row(grid_p, "起始影格", 0.0, 64.0, 1.0, 0.0)
	spin_count_f = _add_spin_row(grid_p, "總影格數", 1.0, 64.0, 1.0, 16.0)

	for sp_ctrl in [spin_fps, spin_floor_y, spin_head_y, spin_frame_w, spin_frame_h, spin_start_f, spin_count_f]:
		sp_ctrl.value_changed.connect(_on_inspector_changed)

	chk_loop = CheckBox.new()
	chk_loop.text = "循環播放 (Loop)"
	chk_loop.button_pressed = true
	chk_loop.focus_mode = Control.FOCUS_NONE
	chk_loop.toggled.connect(func(_v: bool) -> void: _on_inspector_changed(0.0))
	right_vb.add_child(chk_loop)

	var save_btn := _make_btn("💾 儲存參數至 anim_catalog.json", Vector2(0, 36))
	_style_btn(save_btn, Color(0.14, 0.38, 0.28, 1.0), Color(0.38, 0.92, 0.62, 1.0), Color(0.98, 1.0, 0.98))
	save_btn.pressed.connect(func() -> void: _save_catalog())
	right_vb.add_child(save_btn)

	right_vb.add_child(HSeparator.new())
	var tips_lbl := Label.new()
	tips_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tips_lbl.add_theme_font_size_override("font_size", 11)
	tips_lbl.add_theme_color_override("font_color", Color(0.62, 0.70, 0.84))
	tips_lbl.text = "快捷鍵：\n• Space：播放 / 暫停\n• , / . 或 ← / →：逐幀前後\n• 滾輪縮放 / 左鍵拖曳平移\n• R：熱重載 PNG\n• ESC / F2：返回遊戲場景\n\n新增未來角色/怪物：\n將水平序列圖丟入 assets/sprites/ 後點「🔍 掃描新圖集」，或點「＋ 新增角色/怪物」建立並儲存。"
	right_vb.add_child(tips_lbl)

	# ---- BOTTOM TRANSPORT & TIMELINE BAR (62px) ----
	var bot_bar := _make_bar_panel(Color(0.06, 0.07, 0.11, 1.0), Color(0.24, 0.30, 0.42, 1.0))
	bot_bar.custom_minimum_size = Vector2(0, 62)
	main_vb.add_child(bot_bar)

	var bot_hb := HBoxContainer.new()
	bot_hb.add_theme_constant_override("separation", 8)
	bot_bar.add_child(bot_hb)

	var b_first := _make_btn("⏮", Vector2(36, 36))
	b_first.pressed.connect(func() -> void: _step_to_frame(0))
	bot_hb.add_child(b_first)

	var b_prev := _make_btn("◀ 上幀", Vector2(68, 36))
	b_prev.pressed.connect(func() -> void: _step_delta(-1))
	bot_hb.add_child(b_prev)

	play_btn = _make_btn("⏸ 暫停", Vector2(88, 36))
	_style_btn(play_btn, Color(0.16, 0.36, 0.54, 1.0), Color(0.42, 0.88, 1.0, 1.0), Color(1.0, 1.0, 1.0))
	play_btn.pressed.connect(_toggle_play)
	bot_hb.add_child(play_btn)

	var b_next := _make_btn("下幀 ▶", Vector2(68, 36))
	b_next.pressed.connect(func() -> void: _step_delta(+1))
	bot_hb.add_child(b_next)

	var b_last := _make_btn("⏭", Vector2(36, 36))
	b_last.pressed.connect(func() -> void: _step_to_frame(999))
	bot_hb.add_child(b_last)

	frame_slider = HSlider.new()
	frame_slider.min_value = 0
	frame_slider.max_value = 15
	frame_slider.step = 1
	frame_slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	frame_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	frame_slider.focus_mode = Control.FOCUS_NONE
	frame_slider.value_changed.connect(func(v: float) -> void:
		var ent_s: Dictionary = _get_cur_entity()
		var anim_s: Dictionary = _get_cur_anim()
		var tex_s: Texture2D = _load_tex_fresh(_resolve_variant_path(anim_s, cur_armed, cur_facing), false)
		var fc_s: int = _get_effective_frame_count(ent_s, anim_s, tex_s)
		cur_local_frame = clampi(int(v), 0, maxi(0, fc_s - 1))
		anim_accum = float(cur_local_frame)
		cur_anim_time = _frame_to_anim_time(ent_s, anim_s, fc_s, cur_local_frame) + 0.008
		canvas_ctrl.queue_redraw()
		_update_timeline_ui()
	)
	bot_hb.add_child(frame_slider)

	frame_readout_lbl = Label.new()
	frame_readout_lbl.custom_minimum_size = Vector2(96, 0)
	frame_readout_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	frame_readout_lbl.add_theme_font_size_override("font_size", 14)
	frame_readout_lbl.add_theme_color_override("font_color", Color(1.0, 0.90, 0.48))
	bot_hb.add_child(frame_readout_lbl)

	for spv in [[0.1, "0.1x"], [0.25, "0.25x"], [0.5, "0.5x"], [1.0, "1.0x"], [1.5, "1.5x"], [2.0, "2.0x"]]:
		var sf: float = float(spv[0])
		var sk: String = String(spv[1])
		var sb := _make_btn(sk, Vector2(44, 32))
		sb.pressed.connect(func() -> void: _set_speed(sf))
		bot_hb.add_child(sb)
		speed_btns[sf] = sb

	_build_add_entity_modal()
	_sync_toolbar_styles()


func _build_add_entity_modal() -> void:
	add_modal_overlay = ColorRect.new()
	add_modal_overlay.color = Color(0.02, 0.03, 0.06, 0.72)
	add_modal_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_modal_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	add_modal_overlay.visible = false
	add_child(add_modal_overlay)

	var modal := _make_bar_panel(Color(0.08, 0.10, 0.16, 0.98), Color(0.42, 0.90, 0.65, 0.95))
	modal.position = Vector2(360, 130)
	modal.size = Vector2(560, 440)
	add_modal_overlay.add_child(modal)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	modal.add_child(vb)

	var hdr := Label.new()
	hdr.text = "＋ 新增未來角色 / 怪物動畫條目"
	hdr.add_theme_font_size_override("font_size", 17)
	hdr.add_theme_color_override("font_color", Color(0.95, 0.99, 1.0))
	vb.add_child(hdr)

	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 10)
	g.add_theme_constant_override("v_separation", 8)
	vb.add_child(g)

	var l_cat := Label.new(); l_cat.text = "類型 (Category)"
	g.add_child(l_cat)
	add_cat_opt = OptionButton.new()
	add_cat_opt.add_item("角色 (character)", 0)
	add_cat_opt.add_item("怪物 (monster)", 1)
	add_cat_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	g.add_child(add_cat_opt)

	add_id_edit = _add_edit_row(g, "唯一 ID", "monster_new_01")
	add_name_edit = _add_edit_row(g, "顯示名稱", "新怪物 / 新角色")
	add_anim_id_edit = _add_edit_row(g, "動作名稱", "stay")
	add_path_edit = _add_edit_row(g, "圖集路徑 (res://)", "res://assets/sprites/enemy_bruiser.png")
	add_fw_spin = _add_spin_row(g, "單幀寬度 (px)", 16.0, 512.0, 1.0, 240.0)
	add_fh_spin = _add_spin_row(g, "單幀高度 (px)", 16.0, 512.0, 1.0, 240.0)
	add_fps_spin = _add_spin_row(g, "播放 FPS", 1.0, 60.0, 0.5, 12.0)

	var btn_hb := HBoxContainer.new()
	btn_hb.add_theme_constant_override("separation", 10)
	vb.add_child(btn_hb)

	var cancel_b := _make_btn("取消", Vector2(120, 36))
	cancel_b.pressed.connect(func() -> void: _set_add_modal_open(false))
	btn_hb.add_child(cancel_b)

	var spc := Control.new(); spc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn_hb.add_child(spc)

	var ok_b := _make_btn("建立並儲存", Vector2(150, 36))
	_style_btn(ok_b, Color(0.16, 0.42, 0.28, 1.0), Color(0.42, 0.94, 0.62, 1.0), Color(1.0, 1.0, 1.0))
	ok_b.pressed.connect(_confirm_add_entity)
	btn_hb.add_child(ok_b)


func _set_add_modal_open(open_state: bool) -> void:
	if add_modal_overlay != null:
		add_modal_overlay.visible = open_state


func _confirm_add_entity() -> void:
	var cat_str: String = "character" if add_cat_opt.selected == 0 else "monster"
	var eid: String = add_id_edit.text.strip_edges()
	var ename: String = add_name_edit.text.strip_edges()
	var aid: String = add_anim_id_edit.text.strip_edges()
	var rpath: String = add_path_edit.text.strip_edges()
	if eid == "" or rpath == "":
		_set_toast("請填寫 ID 與圖集路徑!", Color(1.0, 0.45, 0.45))
		return
	if ename == "":
		ename = eid
	if aid == "":
		aid = "stay"
	var fw: int = int(add_fw_spin.value)
	var fh: int = int(add_fh_spin.value)
	var tex: Texture2D = _load_tex_fresh(rpath, true)
	var fc: int = 1
	if tex != null:
		fc = maxi(1, int(tex.get_width() / maxi(1, fw)))
	var new_anim: Dictionary = {
		"id": aid,
		"label": "%s (%df)" % [aid.to_upper(), fc],
		"fps": float(add_fps_spin.value),
		"loop": true,
		"start_frame": 0,
		"frame_count": fc,
		"variants": {"default": rpath},
	}
	# If entity ID already exists, append animation to it; otherwise create new entity!
	var found_idx: int = -1
	for i in range(entities.size()):
		if String(entities[i].get("id", "")) == eid:
			found_idx = i
			break
	if found_idx >= 0:
		var anims: Array = entities[found_idx].get("animations", [])
		anims.append(new_anim)
		entities[found_idx]["animations"] = anims
		cur_entity_idx = found_idx
		cur_anim_idx = anims.size() - 1
	else:
		var new_ent: Dictionary = {
			"id": eid,
			"name": ename,
			"category": cat_str,
			"frame_w": fw,
			"frame_h": fh,
			"floor_y": int(round(fh * 0.87)),
			"head_y": int(round(fh * 0.35)),
			"animations": [new_anim],
		}
		entities.append(new_ent)
		cur_entity_idx = entities.size() - 1
		cur_anim_idx = 0
	_set_add_modal_open(false)
	_save_catalog()
	_rebuild_entity_list()
	_select_entity(cur_entity_idx)


# ==============================================================================
# AUTO-SCANNER FOR FUTURE CHARACTER & MONSTER SPRITE SHEETS
# ==============================================================================
func _scan_sprites_folder() -> void:
	var known_paths: Dictionary = {}
	for ent_var in entities:
		var ent: Dictionary = ent_var
		for anim_var in ent.get("animations", []):
			var anim: Dictionary = anim_var
			var vars: Dictionary = anim.get("variants", {})
			for vkey in vars.keys():
				known_paths[String(vars[vkey]).to_lower()] = true

	var discovered: Array[String] = []
	_collect_pngs_recursive(SPRITES_SCAN_ROOT, discovered)
	var added_count: int = 0
	for rpath in discovered:
		var low: String = rpath.to_lower()
		var fname: String = rpath.get_file().to_lower()
		if known_paths.has(low):
			continue
		if fname.begins_with("portrait_") or fname.begins_with("stand_"):
			continue
		var tex: Texture2D = _load_tex_fresh(rpath, true)
		if tex == null:
			continue
		var fh: int = tex.get_height()
		var fw: int = fh if tex.get_width() >= fh else tex.get_width()
		var fc: int = maxi(1, int(tex.get_width() / maxi(1, fw)))
		var is_monster: bool = (low.contains("enemy") or low.contains("monster") or low.contains("boss") or low.contains("mob"))
		var cat_s: String = "monster" if is_monster else "character"
		var stem: String = rpath.get_file().get_basename()
		var folder: String = rpath.get_base_dir().get_file()
		var eid: String = folder if (folder != "sprites" and folder != "") else stem
		var anim_entry: Dictionary = {
			"id": stem,
			"label": "%s (%df)" % [stem, fc],
			"fps": 12.0,
			"loop": true,
			"start_frame": 0,
			"frame_count": fc,
			"variants": {"default": rpath},
		}
		var found: int = -1
		for i in range(entities.size()):
			if String(entities[i].get("id", "")) == eid:
				found = i
				break
		if found >= 0:
			var anims: Array = entities[found].get("animations", [])
			anims.append(anim_entry)
			entities[found]["animations"] = anims
		else:
			entities.append({
				"id": eid,
				"name": "%s [自動掃描]" % eid,
				"category": cat_s,
				"frame_w": fw,
				"frame_h": fh,
				"floor_y": int(round(fh * 0.87)),
				"head_y": int(round(fh * 0.35)),
				"animations": [anim_entry],
			})
		added_count += 1

	_rebuild_entity_list()
	if added_count > 0:
		_set_toast("掃描完成！新發現 %d 個圖集（按「儲存參數」即可寫入目錄）" % added_count, Color(0.45, 0.98, 0.62))
	else:
		_set_toast("掃描完成：assets/sprites/ 內所有角色與怪物圖集皆已在清單中", Color(0.70, 0.86, 1.0))


func _collect_pngs_recursive(res_dir: String, out_list: Array[String]) -> void:
	var abs_dir: String = ProjectSettings.globalize_path(res_dir)
	var da: DirAccess = DirAccess.open(abs_dir)
	if da == null:
		return
	da.list_dir_begin()
	var name: String = da.get_next()
	while name != "":
		if not name.begins_with("."):
			var child_res: String = res_dir.path_join(name)
			if da.current_is_dir():
				_collect_pngs_recursive(child_res, out_list)
			elif name.to_lower().ends_with(".png"):
				out_list.append(child_res)
		name = da.get_next()
	da.list_dir_end()


# ==============================================================================
# SELECTION, PLAYBACK & INPUT LOOP
# ==============================================================================
func _set_category_filter(cat: String) -> void:
	category_filter = cat
	_sync_toolbar_styles()
	_rebuild_entity_list()


func _rebuild_entity_list() -> void:
	for c in entity_list_vb.get_children():
		c.queue_free()
	for i in range(entities.size()):
		var ent: Dictionary = entities[i]
		var cat: String = String(ent.get("category", "character"))
		if category_filter != "all" and cat != category_filter:
			continue
		var badge: String = "[角]" if cat == "character" else "[怪]"
		var btn := _make_btn("%s %s" % [badge, String(ent.get("name", ent.get("id", "?")))], Vector2(0, 30))
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var is_sel: bool = (i == cur_entity_idx)
		if is_sel:
			_style_btn(btn, Color(0.18, 0.36, 0.54, 1.0), Color(0.42, 0.88, 1.0, 1.0), Color(1.0, 1.0, 1.0))
		elif cat == "monster":
			_style_btn(btn, Color(0.17, 0.13, 0.12, 1.0), Color(0.55, 0.38, 0.24, 0.9), Color(0.98, 0.86, 0.72))
		var idx: int = i
		btn.pressed.connect(func() -> void: _select_entity(idx))
		entity_list_vb.add_child(btn)


func _select_entity(idx: int) -> void:
	if idx < 0 or idx >= entities.size():
		return
	cur_entity_idx = idx
	cur_anim_idx = 0
	cur_local_frame = 0
	anim_accum = 0.0
	pan_offset = Vector2.ZERO
	# Pick comfortable default zoom based on frame size
	var fh: int = int(_get_cur_entity().get("frame_h", 240))
	if fh <= 80:
		_set_zoom(4.0)
	elif fh <= 200:
		_set_zoom(2.0)
	else:
		_set_zoom(2.0)
	_rebuild_entity_list()
	_rebuild_anim_list()
	_select_anim(0)


func _rebuild_anim_list() -> void:
	for c in anim_list_vb.get_children():
		c.queue_free()
	var ent: Dictionary = _get_cur_entity()
	var anims: Array = ent.get("animations", [])
	for i in range(anims.size()):
		var anim: Dictionary = anims[i]
		var btn := _make_btn(String(anim.get("label", anim.get("id", "anim"))), Vector2(0, 28))
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		if i == cur_anim_idx:
			_style_btn(btn, Color(0.36, 0.18, 0.36, 1.0), Color(0.96, 0.45, 0.78, 1.0), Color(1.0, 1.0, 1.0))
		var idx: int = i
		btn.pressed.connect(func() -> void: _select_anim(idx))
		anim_list_vb.add_child(btn)


func _select_anim(idx: int) -> void:
	var ent: Dictionary = _get_cur_entity()
	var anims: Array = ent.get("animations", [])
	if anims.is_empty():
		return
	cur_anim_idx = clampi(idx, 0, anims.size() - 1)
	cur_local_frame = 0
	anim_accum = 0.0
	cur_anim_time = 0.0
	_rebuild_anim_list()
	_sync_variant_buttons()
	_refresh_inspector()
	_update_timeline_ui()
	canvas_ctrl.queue_redraw()


func _refresh_inspector() -> void:
	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		info_lbl.text = "無選取項目"
		return
	var rpath: String = _resolve_variant_path(anim, cur_armed, cur_facing)
	var tex: Texture2D = _load_tex_fresh(rpath, false)
	var fc: int = _get_effective_frame_count(ent, anim, tex)
	suppress_inspector_signals = true
	spin_fps.value = float(anim.get("fps", 12.0))
	spin_floor_y.value = float(ent.get("floor_y", 208))
	spin_head_y.value = float(ent.get("head_y", 89))
	spin_frame_w.value = float(ent.get("frame_w", 240))
	spin_frame_h.value = float(ent.get("frame_h", 240))
	spin_start_f.value = float(anim.get("start_frame", 0))
	spin_count_f.value = float(fc)
	chk_loop.button_pressed = bool(anim.get("loop", true))
	suppress_inspector_signals = false

	var sz_str: String = "%dx%d" % [tex.get_width(), tex.get_height()] if tex != null else "讀取失敗!"
	info_lbl.text = "名稱：%s\n分類：%s\n動作：%s\n圖集：%s\n檔案尺寸：%s\n影格範圍：f%d ～ f%d（共 %d 幀）" % [
		String(ent.get("name", "")),
		"角色" if String(ent.get("category", "")) == "character" else "怪物",
		String(anim.get("label", "")),
		rpath.get_file(),
		sz_str,
		int(anim.get("start_frame", 0)) + 1,
		int(anim.get("start_frame", 0)) + fc,
		fc,
	]


func _on_inspector_changed(_val: float) -> void:
	if suppress_inspector_signals:
		return
	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		return
	anim["fps"] = spin_fps.value
	anim["loop"] = chk_loop.button_pressed
	anim["start_frame"] = int(spin_start_f.value)
	anim["frame_count"] = int(spin_count_f.value)
	ent["floor_y"] = int(spin_floor_y.value)
	ent["head_y"] = int(spin_head_y.value)
	ent["frame_w"] = int(spin_frame_w.value)
	ent["frame_h"] = int(spin_frame_h.value)
	cur_local_frame = clampi(cur_local_frame, 0, maxi(0, int(spin_count_f.value) - 1))
	_update_timeline_ui()
	canvas_ctrl.queue_redraw()


func _get_frame_durs(ent: Dictionary, anim: Dictionary, fc: int) -> Array[float]:
	var eid: String = String(ent.get("id", ""))
	var aid: String = String(anim.get("id", ""))
	if use_real_timing:
		if eid == "ol_43head" and aid == "atk1" and fc == OL_ATK1_DURS.size():
			return OL_ATK1_DURS
		if eid == "ol_43head" and aid == "atk2" and fc == OL_ATK2_DURS.size():
			return OL_ATK2_DURS
		if eid == "ol_43head" and aid == "hurt" and fc == OL_HURT_DURS.size():
			return OL_HURT_DURS
		if eid == "ol_43head" and aid == "jump" and fc == OL_JUMP_DURS.size():
			return OL_JUMP_DURS
		if eid == "ol_43head" and aid == "stay2" and fc == OL_STAY2_DURS.size():
			return OL_STAY2_DURS
		if eid == "fina_3head" and aid == "atk_combo" and fc == FINA_COMBO_DURS.size():
			return FINA_COMBO_DURS
	var fps: float = maxf(0.5, float(anim.get("fps", 12.0)))
	var d: float = 1.0 / fps
	var out: Array[float] = []
	for _i in range(maxi(1, fc)):
		out.append(d)
	return out


func _get_anim_total_dur(durs: Array[float]) -> float:
	var tot: float = 0.0
	for d in durs:
		tot += d
	return maxf(0.01, tot)


func _frame_to_anim_time(ent: Dictionary, anim: Dictionary, fc: int, f_idx: int) -> float:
	var durs: Array[float] = _get_frame_durs(ent, anim, fc)
	var t: float = 0.0
	var lim: int = clampi(f_idx, 0, durs.size() - 1)
	for i in range(lim):
		t += durs[i]
	return t


func _time_to_frame(durs: Array[float], t: float) -> int:
	var acc: float = 0.0
	for i in range(durs.size()):
		acc += durs[i]
		if t < acc:
			return i
	return maxi(0, durs.size() - 1)


func _has_attack_vfx(ent: Dictionary, anim: Dictionary) -> bool:
	var eid: String = String(ent.get("id", ""))
	var aid: String = String(anim.get("id", ""))
	return (eid == "ol_43head" and (aid == "atk1" or aid == "atk2")) or (eid == "fina_3head" and aid == "atk_combo")


func _process(delta: float) -> void:
	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		return
	var rpath: String = _resolve_variant_path(anim, cur_armed, cur_facing)
	var tex: Texture2D = _load_tex_fresh(rpath, false)
	var fc: int = _get_effective_frame_count(ent, anim, tex)
	if is_playing and fc > 1:
		var durs: Array[float] = _get_frame_durs(ent, anim, fc)
		var total_dur: float = _get_anim_total_dur(durs)
		cur_anim_time += delta * play_speed
		var do_loop: bool = bool(anim.get("loop", true))
		if do_loop:
			cur_anim_time = fposmod(cur_anim_time, total_dur)
		elif cur_anim_time >= total_dur:
			cur_anim_time = maxf(0.0, total_dur - 0.001)
			is_playing = false
			_sync_play_button()

		var nf: int = _time_to_frame(durs, cur_anim_time)
		var vfx_live: bool = show_attack_vfx and _has_attack_vfx(ent, anim)
		if nf != cur_local_frame:
			cur_local_frame = nf
			anim_accum = float(cur_local_frame)
			_update_timeline_ui()
			canvas_ctrl.queue_redraw()
		elif vfx_live:
			# Keep slash / lightning / spark slow-motion silky smooth even inside a single character frame!
			canvas_ctrl.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if add_modal_overlay != null and add_modal_overlay.visible:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
			_set_add_modal_open(false)
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE, KEY_F2:
				_return_to_game()
			KEY_SPACE:
				_toggle_play()
			KEY_COMMA, KEY_LEFT:
				_step_delta(-1)
			KEY_PERIOD, KEY_RIGHT:
				_step_delta(+1)
			KEY_R:
				_reload_all_textures()


func _on_canvas_gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_set_zoom(clampf(zoom_level + 1.0, 1.0, 8.0))
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_set_zoom(clampf(zoom_level - 1.0, 1.0, 8.0))
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			is_panning = mb.pressed
			pan_last_mouse = mb.position
	elif event is InputEventMouseMotion and is_panning:
		var mm: InputEventMouseMotion = event
		pan_offset += mm.position - pan_last_mouse
		pan_last_mouse = mm.position
		canvas_ctrl.queue_redraw()


# ==============================================================================
# CRISP PIXEL CANVAS RENDERER (Backdrop + Compare STAY + Onion Skin + Overlays)
# ==============================================================================
func _draw_viewport_canvas(c: Control) -> void:
	var sz: Vector2 = c.size
	# 1) Backdrop
	if bg_mode == 0:
		c.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.918, 0.925, 0.937, 1.0))  # #EAECEF studio standard!
	elif bg_mode == 1:
		c.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.11, 0.12, 0.16, 1.0))
	elif bg_mode == 2:
		c.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.78, 0.80, 0.84, 1.0))
		var tile: float = 20.0
		var cols: int = int(ceil(sz.x / tile))
		var rows: int = int(ceil(sz.y / tile))
		for r in range(rows):
			for col_i in range(cols):
				if (r + col_i) % 2 == 0:
					c.draw_rect(Rect2(col_i * tile, r * tile, tile, tile), Color(0.66, 0.68, 0.72, 1.0))
	else:
		c.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.0, 0.69, 0.25, 1.0))

	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		return

	var rpath: String = _resolve_variant_path(anim, cur_armed, cur_facing)
	var tex: Texture2D = _load_tex_fresh(rpath, false)
	if tex == null:
		return

	var fw: int = maxi(1, int(ent.get("frame_w", tex.get_height())))
	var fh: int = maxi(1, int(ent.get("frame_h", tex.get_height())))
	var start_f: int = int(anim.get("start_frame", 0))
	var fc: int = _get_effective_frame_count(ent, anim, tex)
	var floor_y: float = float(ent.get("floor_y", fh))
	var head_y: float = float(ent.get("head_y", 0))

	var draw_w: float = float(fw) * zoom_level
	var draw_h: float = float(fh) * zoom_level
	var center_pt: Vector2 = sz * 0.5 + pan_offset
	var main_x: float = center_pt.x - draw_w * 0.5 + (draw_w * 0.42 if show_compare_stay else 0.0)
	var main_y: float = center_pt.y - draw_h * 0.5

	# 2) Optional side-by-side STAY f01 reference comparison!
	if show_compare_stay:
		var stay_tex: Texture2D = _find_entity_stay_tex(ent)
		if stay_tex != null:
			var ref_x: float = center_pt.x - draw_w * 0.92
			var ref_rect := Rect2(ref_x, main_y, draw_w, draw_h)
			var ref_src := Rect2(0, 0, fw, fh)
			_draw_frame_region(c, stay_tex, ref_rect, ref_src, cur_flip_h, Color(1.0, 1.0, 1.0, 0.92))
			if show_grid:
				c.draw_rect(ref_rect, Color(0.2, 0.6, 0.9, 0.5), false, 1.0)

	# 3) Optional Onion Skin (prev frame blue, next frame pink)
	var main_rect := Rect2(main_x, main_y, draw_w, draw_h)
	if show_onion and fc > 1:
		var prev_f: int = start_f + ((cur_local_frame - 1 + fc) % fc)
		var next_f: int = start_f + ((cur_local_frame + 1) % fc)
		_draw_frame_region(c, tex, main_rect, Rect2(prev_f * fw, 0, fw, fh), cur_flip_h, Color(0.35, 0.65, 1.0, 0.34))
		_draw_frame_region(c, tex, main_rect, Rect2(next_f * fw, 0, fw, fh), cur_flip_h, Color(1.0, 0.35, 0.68, 0.28))

	# 4) Main Active Frame
	var abs_f: int = start_f + (cur_local_frame % fc)
	_draw_frame_region(c, tex, main_rect, Rect2(abs_f * fw, 0, fw, fh), cur_flip_h, Color.WHITE)

	# 4b) Live 1:1 Pixel-Art Attack Slash + Lightning + Spark VFX Overlay (supports 0.1x slow-mo & frame scrubbing!)
	if show_attack_vfx and _has_attack_vfx(ent, anim):
		_draw_attack_vfx_2d(c, main_rect, ent, anim, fw, fc, floor_y)

	# 5) Reference Guide Lines (Floor Y, Head Y, Frame Box & Center Axis)
	if show_floor_line:
		var fy_scr: float = main_y + floor_y * zoom_level
		c.draw_line(Vector2(0.0, fy_scr), Vector2(sz.x, fy_scr), Color(0.18, 0.62, 0.32, 0.85), 2.0)
	if show_head_line:
		var hy_scr: float = main_y + head_y * zoom_level
		c.draw_line(Vector2(0.0, hy_scr), Vector2(sz.x, hy_scr), Color(0.92, 0.32, 0.56, 0.80), 1.5)
	if show_grid:
		c.draw_rect(main_rect, Color(0.25, 0.55, 0.95, 0.72), false, 1.5)
		var cx: float = main_x + draw_w * 0.5
		c.draw_line(Vector2(cx, main_y), Vector2(cx, main_y + draw_h), Color(0.25, 0.55, 0.95, 0.45), 1.0)


func _draw_frame_region(c: Control, tex: Texture2D, dst: Rect2, src: Rect2, flip_h: bool, mod: Color) -> void:
	var use_dst: Rect2 = dst
	if flip_h:
		use_dst = Rect2(dst.position.x + dst.size.x, dst.position.y, -dst.size.x, dst.size.y)
	c.draw_texture_rect_region(tex, use_dst, src, mod, false)


# ==============================================================================
# 2D PIXEL-ART ATTACK VFX PREVIEW (EXACT 1:1 MATCH WITH STAGE_VFX, SLOW-MO READY)
# ==============================================================================
func _draw_attack_vfx_2d(c: Control, main_rect: Rect2, ent: Dictionary, anim: Dictionary, fw: int, fc: int, floor_y: float) -> void:
	if vfx_atlas == null:
		return
	var durs: Array[float] = _get_frame_durs(ent, anim, fc)
	var total_dur: float = _get_anim_total_dur(durs)
	var do_loop: bool = bool(anim.get("loop", true))
	var eff_flip: bool = (cur_facing == "left") != cur_flip_h
	var eid: String = String(ent.get("id", ""))
	var aid: String = String(anim.get("id", ""))

	var events: Array = []
	if eid == "ol_43head" and aid == "atk2":
		events = [
			{"frame": 2,  "kind": "gwen_sweep",  "theme": "ol_violet"},
			{"frame": 9,  "kind": "gwen_snip",   "theme": "ol_violet"},
			{"frame": 16, "kind": "gwen_thrust", "theme": "ol_finisher"},
		]
	elif eid == "ol_43head":
		events = [
			{"frame": 2,  "kind": "windup",        "theme": "ol_violet"},
			{"frame": 5,  "kind": "charge",        "theme": "ol_violet"},
			{"frame": 8,  "kind": "uppercut",      "theme": "ol_violet"},
			{"frame": 12, "kind": "cleave",        "theme": "ol_violet"},
			{"frame": 13, "kind": "ground_impact", "theme": "ol_violet"},
			{"frame": 16, "kind": "thrust",        "theme": "ol_finisher"},
		]
	elif eid == "fina_3head":
		events = [
			{"frame": 1,  "kind": "horiz",         "theme": "jk_cyan"},
			{"frame": 6,  "kind": "uppercut",      "theme": "jk_cyan"},
			{"frame": 13, "kind": "cleave",        "theme": "jk_cyan"},
			{"frame": 13, "kind": "ground_impact", "theme": "jk_cyan"},
		]

	for ev_var in events:
		var ev: Dictionary = ev_var
		var f_trig: int = int(ev["frame"])
		if f_trig >= fc:
			continue
		var trig_t: float = _frame_to_anim_time(ent, anim, fc, f_trig)
		var age: float = cur_anim_time - trig_t
		if age < 0.0 and do_loop:
			age += total_dur
		if age < 0.0 or age > 0.42:
			continue
		_render_vfx_beat_2d(c, main_rect, float(fw), floor_y, eff_flip, String(ev["kind"]), String(ev["theme"]), age, f_trig * 37 + 19)


func _render_vfx_beat_2d(
	c: Control, main_rect: Rect2, fw: float, floor_y: float,
	eff_flip: bool, kind: String, theme: String, age: float, seed_val: int
) -> void:
	var pack: Dictionary = vfx_atlas.get_pack(theme)
	var px_per_m: float = 1.0 / 0.0120  # exact match to AkibaStage.WORLD_PX = 0.0120
	var cx: float = fw * 0.5

	match kind:
		"windup":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_windup"], VFX_WINDUP_DURS, Vector2(cx - 0.432 * px_per_m, floor_y - 0.888 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx - 0.62 * px_per_m, floor_y - 0.78 * px_per_m), Vector2(-1.1, -0.6), 3, age, seed_val + 3, false)

		"charge":
			_draw_vfx_bolt_2d(c, main_rect, fw, eff_flip, pack["charge_spark"], Vector2(cx - 0.58 * px_per_m, floor_y - 0.18 * px_per_m), age, 0.065, 22.0, seed_val)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx - 0.58 * px_per_m, floor_y - 0.18 * px_per_m), Vector2(0.8, 1.0), 2, age, seed_val + 5, false)

		"uppercut":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_uppercut"], VFX_SLASH_DURS, Vector2(cx + 0.816 * px_per_m, floor_y - 1.176 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.38 * px_per_m, floor_y - 1.24 * px_per_m), Vector2(3.0, 2.8), 4, age, seed_val + 17, false)

		"cleave":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_cleave"], VFX_SLASH_DURS, Vector2(cx + 0.744 * px_per_m, floor_y - 1.200 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.32 * px_per_m, floor_y - 0.92 * px_per_m), Vector2(3.0, 1.6), 4, age, seed_val + 23, false)

		"ground_impact":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["pixel_ring"], VFX_RING_DURS, Vector2(cx + 1.28 * px_per_m, floor_y - 0.04 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.22 * px_per_m, floor_y - 0.28 * px_per_m), Vector2(3.4, 2.8), 5, age, seed_val + 53, false)

		"thrust":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["pixel_ring"], VFX_RING_DURS, Vector2(cx + 1.48 * px_per_m, floor_y - 0.04 * px_per_m), age)
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_thrust"], VFX_SLASH_DURS, Vector2(cx + 1.632 * px_per_m, floor_y - 0.288 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.78 * px_per_m, floor_y - 0.30 * px_per_m), Vector2(4.8, 1.6), 6, age, seed_val + 97, true)

		"horiz":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_horiz"], VFX_SLASH_DURS, Vector2(cx + 0.76 * px_per_m, floor_y - 0.86 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.00 * px_per_m, floor_y - 0.86 * px_per_m), Vector2(3.6, 1.8), 4, age, seed_val + 113, false)

		"gwen_sweep":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_sweep_persp"], VFX_SLASH_DURS, Vector2(cx + 0.34 * px_per_m, floor_y - 0.72 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.24 * px_per_m, floor_y - 0.74 * px_per_m), Vector2(4.0, 1.4), 4, age, seed_val + 131, false)

		"gwen_snip":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_snip_x"], VFX_SLASH_DURS, Vector2(cx + 1.06 * px_per_m, floor_y - 0.62 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.32 * px_per_m, floor_y - 0.62 * px_per_m), Vector2(3.4, 2.0), 5, age, seed_val + 139, true)

		"gwen_thrust":
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["pixel_ring"], VFX_RING_DURS, Vector2(cx + 1.38 * px_per_m, floor_y - 0.04 * px_per_m), age)
			_draw_vfx_anim_2d(c, main_rect, fw, eff_flip, pack["slash_thrust"], VFX_SLASH_DURS, Vector2(cx + 1.54 * px_per_m, floor_y - 0.54 * px_per_m), age)
			_draw_vfx_sparks_2d(c, main_rect, fw, floor_y, eff_flip, pack, theme, Vector2(cx + 1.78 * px_per_m, floor_y - 0.54 * px_per_m), Vector2(5.2, 1.4), 6, age, seed_val + 157, true)


func _draw_vfx_tex_2d(c: Control, main_rect: Rect2, fw: float, eff_flip: bool, tex: Texture2D, local_center: Vector2, mod: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var px: float = (fw - local_center.x) if eff_flip else local_center.x
	var py: float = local_center.y
	var tw: float = float(tex.get_width())
	var th: float = float(tex.get_height())
	var dst := Rect2(
		main_rect.position.x + (px - tw * 0.5) * zoom_level,
		main_rect.position.y + (py - th * 0.5) * zoom_level,
		tw * zoom_level,
		th * zoom_level
	)
	_draw_frame_region(c, tex, dst, Rect2(0, 0, tw, th), eff_flip, mod)


func _draw_vfx_anim_2d(c: Control, main_rect: Rect2, fw: float, eff_flip: bool, frames: Array, durs: Array[float], local_center: Vector2, age: float) -> void:
	if frames.is_empty():
		return
	var acc: float = 0.0
	for i in range(frames.size()):
		var d: float = durs[mini(i, durs.size() - 1)]
		acc += d
		if age < acc:
			_draw_vfx_tex_2d(c, main_rect, fw, eff_flip, frames[i], local_center, Color.WHITE)
			return


func _draw_vfx_bolt_2d(c: Control, main_rect: Rect2, fw: float, eff_flip: bool, variants: Array, local_center: Vector2, age: float, life: float, fps: float, seed_val: int) -> void:
	if variants.is_empty() or age >= life:
		return
	var step_idx: int = int(floor(age * fps))
	var v_idx: int = abs(step_idx * 5 + seed_val) % variants.size()
	var u: float = age / life
	var alpha: float = 1.0 if u <= 0.72 else (0.75 if u < 0.86 else 0.42)
	_draw_vfx_tex_2d(c, main_rect, fw, eff_flip, variants[v_idx], local_center, Color(1.0, 1.0, 1.0, alpha))


func _draw_vfx_sparks_2d(
	c: Control, main_rect: Rect2, fw: float, floor_y: float, eff_flip: bool,
	pack: Dictionary, theme: String, local_origin: Vector2, base_vel_m: Vector2,
	count: int, age: float, seed_val: int, heavy: bool
) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var px_per_m: float = 1.0 / 0.0120
	var pal: Dictionary = PixelAtlasScript.get_palette(theme)
	var mid_col: Color = pal["mid"]

	for _i in range(count):
		var roll: float = rng.randf()
		var kind: String = "streak" if roll < 0.34 else ("cross" if roll < 0.58 else ("diamond" if roll < 0.80 else "ember"))
		var tex: Texture2D = pack["spark_" + kind]
		var off_x: float = rng.randf_range(-20.0, 20.0)
		var off_y: float = rng.randf_range(-18.0, 18.0)
		var vx: float = (base_vel_m.x * rng.randf_range(0.42, 1.35) + rng.randf_range(-3.2, 3.2)) * px_per_m
		var vy_up: float = (base_vel_m.y * rng.randf_range(0.42, 1.35) + rng.randf_range(-0.7, 3.6 if heavy else 2.8)) * px_per_m
		var life: float = rng.randf_range(0.16, 0.38 if heavy else 0.30)
		var phase: float = rng.randf_range(0.0, TAU)
		if age >= life:
			continue

		var g_px: float = (7.5 if kind == "streak" else 12.5) * px_per_m
		var px_x: float = local_origin.x + off_x + vx * age * (1.0 - minf(0.45, age * 1.1))
		var px_y: float = local_origin.y + off_y - (vy_up * age - 0.5 * g_px * age * age)
		if px_y > floor_y - 3.0:
			px_y = floor_y - 3.0 - absf(px_y - (floor_y - 3.0)) * 0.40

		var u: float = age / life
		var alpha: float = 1.0 if u < 0.65 else (0.72 if u < 0.85 else 0.38)
		var pulse: bool = sin(age * 48.0 + phase) > 0.15
		var mod: Color = Color(1.0, 1.0, 1.0, alpha) if (u < 0.30 or pulse) else Color(mid_col.r, mid_col.g, mid_col.b, alpha)
		_draw_vfx_tex_2d(c, main_rect, fw, eff_flip, tex, Vector2(px_x, px_y), mod)


func _find_entity_stay_tex(ent: Dictionary) -> Texture2D:
	for anim_var in ent.get("animations", []):
		var a: Dictionary = anim_var
		var aid: String = String(a.get("id", "")).to_lower()
		if aid == "stay" or aid.contains("stay"):
			var p: String = _resolve_variant_path(a, cur_armed, cur_facing)
			return _load_tex_fresh(p, false)
	return null


# ==============================================================================
# TRANSPORT & TOOLBAR HELPERS
# ==============================================================================
func _toggle_play() -> void:
	is_playing = not is_playing
	_sync_play_button()


func _sync_play_button() -> void:
	if play_btn != null:
		play_btn.text = "⏸ 暫停" if is_playing else "▶ 播放"


func _step_delta(d: int) -> void:
	is_playing = false
	_sync_play_button()
	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		return
	var tex: Texture2D = _load_tex_fresh(_resolve_variant_path(anim, cur_armed, cur_facing), false)
	var fc: int = _get_effective_frame_count(ent, anim, tex)
	cur_local_frame = (cur_local_frame + d + fc) % fc
	anim_accum = float(cur_local_frame)
	cur_anim_time = _frame_to_anim_time(ent, anim, fc, cur_local_frame) + 0.008
	_update_timeline_ui()
	canvas_ctrl.queue_redraw()


func _step_to_frame(idx: int) -> void:
	is_playing = false
	_sync_play_button()
	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		return
	var tex: Texture2D = _load_tex_fresh(_resolve_variant_path(anim, cur_armed, cur_facing), false)
	var fc: int = _get_effective_frame_count(ent, anim, tex)
	cur_local_frame = clampi(idx, 0, fc - 1)
	anim_accum = float(cur_local_frame)
	cur_anim_time = _frame_to_anim_time(ent, anim, fc, cur_local_frame) + 0.008
	_update_timeline_ui()
	canvas_ctrl.queue_redraw()


func _update_timeline_ui() -> void:
	var ent: Dictionary = _get_cur_entity()
	var anim: Dictionary = _get_cur_anim()
	if ent.is_empty() or anim.is_empty():
		return
	var tex: Texture2D = _load_tex_fresh(_resolve_variant_path(anim, cur_armed, cur_facing), false)
	var fc: int = _get_effective_frame_count(ent, anim, tex)
	frame_slider.max_value = maxi(0, fc - 1)
	frame_slider.set_value_no_signal(cur_local_frame)
	frame_readout_lbl.text = "F%02d / %02d" % [cur_local_frame + 1, fc]


func _set_zoom(z: float) -> void:
	zoom_level = z
	_sync_toolbar_styles()
	if canvas_ctrl != null:
		canvas_ctrl.queue_redraw()


func _set_bg_mode(m: int) -> void:
	bg_mode = m
	_sync_toolbar_styles()
	if canvas_ctrl != null:
		canvas_ctrl.queue_redraw()


func _set_speed(sp: float) -> void:
	play_speed = sp
	_sync_toolbar_styles()


func _toggle_overlay(okey: String) -> void:
	match okey:
		"floor": show_floor_line = not show_floor_line
		"head": show_head_line = not show_head_line
		"grid": show_grid = not show_grid
		"onion": show_onion = not show_onion
		"compare": show_compare_stay = not show_compare_stay
		"vfx": show_attack_vfx = not show_attack_vfx
		"timing":
			use_real_timing = not use_real_timing
			cur_anim_time = _frame_to_anim_time(_get_cur_entity(), _get_cur_anim(), maxi(1, int(spin_count_f.value)), cur_local_frame) + 0.008
	_sync_toolbar_styles()
	canvas_ctrl.queue_redraw()


func _reload_all_textures() -> void:
	tex_cache.clear()
	_refresh_inspector()
	canvas_ctrl.queue_redraw()
	_set_toast("已從硬碟熱重載所有貼圖!", Color(0.50, 0.98, 0.62))


func _return_to_game() -> void:
	if ResourceLoader.exists(GAME_SCENE_PATH):
		get_tree().change_scene_to_file(GAME_SCENE_PATH)


func _set_toast(msg: String, col: Color) -> void:
	if status_toast_lbl != null:
		status_toast_lbl.text = msg
		status_toast_lbl.add_theme_color_override("font_color", col)


func _sync_variant_buttons() -> void:
	var anim: Dictionary = _get_cur_anim()
	var vars: Dictionary = anim.get("variants", {})
	var has_unarmed: bool = vars.has("unarmed_right") or vars.has("unarmed_left")
	var has_lr: bool = vars.has("armed_left") or vars.has("left") or vars.has("unarmed_left")
	armed_btn.disabled = not has_unarmed
	armed_btn.text = "持武" if cur_armed else "徒手"
	_style_toggle(armed_btn, cur_armed and has_unarmed)
	facing_btn.disabled = not has_lr
	facing_btn.text = "朝右" if cur_facing == "right" else "朝左"
	_style_toggle(facing_btn, has_lr)
	flip_btn.text = "鏡像:開" if cur_flip_h else "鏡像:關"
	_style_toggle(flip_btn, cur_flip_h)


func _sync_toolbar_styles() -> void:
	for ck in cat_btns.keys():
		_style_toggle(cat_btns[ck], String(ck) == category_filter)
	for zk in zoom_btns.keys():
		_style_toggle(zoom_btns[zk], absf(float(zk) - zoom_level) < 0.01)
	for bk in bg_btns.keys():
		_style_toggle(bg_btns[bk], int(bk) == bg_mode)
	for sk in speed_btns.keys():
		_style_toggle(speed_btns[sk], absf(float(sk) - play_speed) < 0.01)
	var ov_map: Dictionary = {
		"floor": show_floor_line,
		"head": show_head_line,
		"grid": show_grid,
		"onion": show_onion,
		"compare": show_compare_stay,
		"vfx": show_attack_vfx,
		"timing": use_real_timing,
	}
	for ok in overlay_btns.keys():
		_style_toggle(overlay_btns[ok], bool(ov_map.get(ok, false)))


# ==============================================================================
# UI FACTORY HELPERS
# ==============================================================================
func _make_bar_panel(bg_col: Color, border_col: Color) -> PanelContainer:
	var p := PanelContainer.new()
	var st := StyleBoxFlat.new()
	st.bg_color = bg_col
	st.border_color = border_col
	st.set_border_width_all(1)
	st.set_content_margin_all(8)
	p.add_theme_stylebox_override("panel", st)
	return p


func _make_sec_lbl(text: String) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 13)
	lbl.add_theme_color_override("font_color", Color(0.55, 0.86, 1.0))
	return lbl


func _make_btn(text: String, min_sz: Vector2) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = min_sz
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 12)
	_style_btn(b, Color(0.14, 0.17, 0.24, 1.0), Color(0.30, 0.36, 0.48, 1.0), Color(0.90, 0.94, 0.98))
	return b


func _style_btn(b: Button, bg: Color, bd: Color, tc: Color) -> void:
	var sn := StyleBoxFlat.new()
	sn.bg_color = bg
	sn.border_color = bd
	sn.set_border_width_all(1)
	sn.set_corner_radius_all(4)
	sn.set_content_margin_all(4)
	var sh: StyleBoxFlat = sn.duplicate()
	sh.bg_color = bg.lightened(0.14)
	var sp: StyleBoxFlat = sn.duplicate()
	sp.bg_color = bg.darkened(0.12)
	b.add_theme_stylebox_override("normal", sn)
	b.add_theme_stylebox_override("hover", sh)
	b.add_theme_stylebox_override("pressed", sp)
	b.add_theme_color_override("font_color", tc)


func _style_toggle(b: Button, active: bool) -> void:
	if active:
		_style_btn(b, Color(0.16, 0.36, 0.52, 1.0), Color(0.42, 0.88, 1.0, 1.0), Color(1.0, 1.0, 1.0))
	else:
		_style_btn(b, Color(0.13, 0.16, 0.22, 1.0), Color(0.28, 0.34, 0.46, 0.9), Color(0.76, 0.82, 0.90))


func _add_spin_row(grid: GridContainer, label_txt: String, mn: float, mx: float, stp: float, val: float) -> SpinBox:
	var l := Label.new()
	l.text = label_txt
	l.add_theme_font_size_override("font_size", 12)
	grid.add_child(l)
	var s := SpinBox.new()
	s.min_value = mn
	s.max_value = mx
	s.step = stp
	s.value = val
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_child(s)
	return s


func _add_edit_row(grid: GridContainer, label_txt: String, default_txt: String) -> LineEdit:
	var l := Label.new()
	l.text = label_txt
	l.add_theme_font_size_override("font_size", 12)
	grid.add_child(l)
	var e := LineEdit.new()
	e.text = default_txt
	e.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_child(e)
	return e
