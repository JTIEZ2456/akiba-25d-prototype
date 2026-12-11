extends CanvasLayer
class_name StageHud

## 遊戲 HUD：立繪（含 OL Spine）、HP／能量量表、隊伍資訊、超載橫幅、右上選單鈕、浮動傷害文字 — 自 akiba_stage_01.gd 拆出。
## 本節點本身就是原本的 hud_layer（CanvasLayer）。

const Roster = preload("res://scripts/character_roster.gd")
const SpinePlayerScript = preload("res://scripts/spine_2d_player.gd")

var stage: AkibaStage

var hud_portrait_bg: Panel
var hud_portrait: TextureRect
var hud_portrait_spine: SpinePlayerScript
var hud_bottom_panel: PanelContainer
var hud_menu_btn: Button
var hud_name_lbl: Label
var hud_hp_bar: ProgressBar
var hud_hp_val_lbl: Label
var hud_ex_bar: ProgressBar
var hud_ex_val_lbl: Label
var hud_status_lbl: Label
var hud_party_lbl: Label
var hud_fever_banner: Label
var popup_root: Control
var popups: Array[Dictionary] = []


func build() -> void:

	popup_root = Control.new()
	popup_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(popup_root)

	# Bottom-Left: Sleek Dark Backing Card (lower & narrower so the enlarged portrait dramatically breaks OUT above & beyond!)
	hud_portrait_bg = Panel.new()
	hud_portrait_bg.position = Vector2(12, 316)
	hud_portrait_bg.size = Vector2(264, 390)
	hud_portrait_bg.z_index = 0
	hud_portrait_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pbg_st := StyleBoxFlat.new()
	pbg_st.bg_color = Color(0.06, 0.08, 0.13, 0.84)
	pbg_st.border_color = Color(0.95, 0.35, 0.65, 0.88)
	pbg_st.set_border_width_all(2)
	pbg_st.set_corner_radius_all(8)
	hud_portrait_bg.add_theme_stylebox_override("panel", pbg_st)
	add_child(hud_portrait_bg)

	# Enlarged Pop-Out Standing Portrait (sibling on hud_layer at z_index=5 -> pops ABOVE/BEYOND backing frame, stays BEHIND Info UI!)
	hud_portrait = TextureRect.new()
	hud_portrait.position = Vector2(-24, 148)
	hud_portrait.size = Vector2(360, 620)
	hud_portrait.z_index = 5
	hud_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	hud_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	hud_portrait.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	hud_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hud_portrait)

	# Spine 4.2 Animated Standing Portrait for OL (立繪 1: idle loop + click on hit!)
	hud_portrait_spine = SpinePlayerScript.new()
	hud_portrait_spine.position = Vector2(-24, 148)
	hud_portrait_spine.size = Vector2(360, 620)
	hud_portrait_spine.z_index = 5
	hud_portrait_spine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if hud_portrait_spine.load_spine(AkibaStage.OL_SPINE_JSON, AkibaStage.OL_SPINE_ATLAS):
		hud_portrait_spine.set_animation("idle", true, 0.0)
	else:
		push_warning("[Akiba25D] Falling back to static OL standing portrait.")
	add_child(hud_portrait_spine)

	# Bottom-Left: Info & Gauge Bar Panel rendered IN FRONT OF the lower standing portrait (higher priority!)
	hud_bottom_panel = StageUiKit.make_panel(Vector2(12, 568), Vector2(416, 138), Color(0.95, 0.35, 0.65, 0.94))
	hud_bottom_panel.z_index = 10
	hud_bottom_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hud_bottom_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_bottom_panel.add_child(vb)

	hud_name_lbl = Label.new()
	hud_name_lbl.add_theme_font_size_override("font_size", 16)
	hud_name_lbl.add_theme_color_override("font_color", Color(0.98, 0.98, 1.0))
	hud_name_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(hud_name_lbl)

	# HP Row: Crisp styled emerald bar + numeric readout
	var hp_row := HBoxContainer.new()
	hp_row.add_theme_constant_override("separation", 8)
	vb.add_child(hp_row)
	var hp_tag := Label.new()
	hp_tag.text = "HP"
	hp_tag.custom_minimum_size = Vector2(36, 0)
	hp_tag.add_theme_font_size_override("font_size", 13)
	hp_tag.add_theme_color_override("font_color", Color(0.45, 0.98, 0.66))
	hp_row.add_child(hp_tag)
	hud_hp_bar = StageUiKit.make_gauge_bar(Vector2(246, 20), Color(0.22, 0.88, 0.50))
	hp_row.add_child(hud_hp_bar)
	hud_hp_val_lbl = Label.new()
	hud_hp_val_lbl.custom_minimum_size = Vector2(72, 0)
	hud_hp_val_lbl.add_theme_font_size_override("font_size", 13)
	hp_row.add_child(hud_hp_val_lbl)

	# Energy (SP) Row: Crisp styled magenta-violet bar + percentage readout
	var ex_row := HBoxContainer.new()
	ex_row.add_theme_constant_override("separation", 8)
	vb.add_child(ex_row)
	var ex_tag := Label.new()
	ex_tag.text = "能量"
	ex_tag.custom_minimum_size = Vector2(36, 0)
	ex_tag.add_theme_font_size_override("font_size", 13)
	ex_tag.add_theme_color_override("font_color", Color(1.0, 0.45, 0.78))
	ex_row.add_child(ex_tag)
	hud_ex_bar = StageUiKit.make_gauge_bar(Vector2(246, 16), Color(0.96, 0.28, 0.68))
	ex_row.add_child(hud_ex_bar)
	hud_ex_val_lbl = Label.new()
	hud_ex_val_lbl.custom_minimum_size = Vector2(72, 0)
	hud_ex_val_lbl.add_theme_font_size_override("font_size", 13)
	ex_row.add_child(hud_ex_val_lbl)

	hud_status_lbl = Label.new()
	hud_status_lbl.add_theme_font_size_override("font_size", 12)
	hud_status_lbl.modulate = Color(0.88, 0.92, 1.0)
	vb.add_child(hud_status_lbl)

	hud_party_lbl = Label.new()
	hud_party_lbl.add_theme_font_size_override("font_size", 12)
	hud_party_lbl.modulate = Color(0.76, 0.86, 1.0)
	vb.add_child(hud_party_lbl)

	# Top-Right: Minimal [ESC] Menu Pill Button (replaces cluttered debug text block!)
	hud_menu_btn = Button.new()
	hud_menu_btn.text = "[ESC] 選單 / 設定"
	hud_menu_btn.position = Vector2(1118, 14)
	hud_menu_btn.size = Vector2(148, 34)
	hud_menu_btn.z_index = 12
	hud_menu_btn.focus_mode = Control.FOCUS_NONE
	hud_menu_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	hud_menu_btn.add_theme_font_size_override("font_size", 13)
	StageUiKit.style_menu_button(hud_menu_btn, Color(0.06, 0.09, 0.16, 0.86), Color(0.35, 0.85, 1.0, 0.85), Color(0.92, 0.97, 1.0))
	hud_menu_btn.pressed.connect(func() -> void: stage._set_esc_menu_open(not stage.esc_menu_open))
	add_child(hud_menu_btn)

	# Center-Top Overdrive Banner
	hud_fever_banner = Label.new()
	hud_fever_banner.position = Vector2(280, 24)
	hud_fever_banner.add_theme_font_size_override("font_size", 22)
	hud_fever_banner.modulate = Color(1.0, 0.92, 0.32)
	hud_fever_banner.visible = false
	add_child(hud_fever_banner)


func spawn_popup(world_pos: Vector3, text: String, col: Color) -> void:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 18)
	lbl.add_theme_color_override("font_color", col)
	lbl.add_theme_color_override("font_outline_color", Color(0.05, 0.03, 0.08, 1.0))
	lbl.add_theme_constant_override("outline_size", 4)
	popup_root.add_child(lbl)
	popups.append({"lbl": lbl, "wpos": world_pos, "t": 0.0, "life": 0.95})


func update_popups(delta: float) -> void:
	for i in range(popups.size() - 1, -1, -1):
		var pop := popups[i]
		pop["t"] += delta
		var lbl: Label = pop["lbl"]
		if pop["t"] >= pop["life"]:
			lbl.queue_free(); popups.remove_at(i); continue
		pop["wpos"].y += 0.95 * delta
		var s_pos := stage.camera.unproject_position(pop["wpos"]) * float(stage.render_scale())
		lbl.position = s_pos - Vector2(lbl.size.x * 0.5, 0.0)
		lbl.modulate.a = clampf(1.0 - pow(pop["t"] / pop["life"], 2.0), 0.0, 1.0)


func update_hud() -> void:
	var ch := stage.party[stage.active_idx]
	var is_ol_port: bool = (String(ch["id"]) == "ol")
	var is_broken: bool = bool(ch["broken"])
	var use_ol_spine: bool = (is_ol_port and not is_broken and hud_portrait_spine != null and hud_portrait_spine.has_animation("idle"))
	if hud_portrait_spine != null:
		hud_portrait_spine.visible = use_ol_spine
	hud_portrait.visible = not use_ol_spine
	if not use_ol_spine:
		var pkey: String = String(ch["id"]) + ("_broken" if is_broken else "_normal")
		hud_portrait.texture = stage.portrait_tex.get(pkey, null)
		hud_portrait.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if is_ol_port else CanvasItem.TEXTURE_FILTER_NEAREST
	if is_ol_port:
		hud_portrait_bg.position = Vector2(12, 316)
		hud_portrait_bg.size = Vector2(264, 390)
		hud_portrait.position = Vector2(-24, 148)
		hud_portrait.size = Vector2(360, 620)
		if hud_portrait_spine != null:
			hud_portrait_spine.position = Vector2(-24, 148)
			hud_portrait_spine.size = Vector2(360, 620)
	else:
		hud_portrait_bg.position = Vector2(12, 412)
		hud_portrait_bg.size = Vector2(152, 152)
		hud_portrait.position = Vector2(20, 420)
		hud_portrait.size = Vector2(136, 136)
	var pbg_st: StyleBoxFlat = hud_portrait_bg.get_theme_stylebox("panel")
	if pbg_st != null:
		pbg_st.border_color = ch["accent"]
	var panel_st: StyleBoxFlat = hud_bottom_panel.get_theme_stylebox("panel")
	if panel_st != null:
		panel_st.border_color = ch["accent"]

	var shield_txt: String = "(破衣)" if is_broken else "(正常)"
	hud_name_lbl.text = "%s  %s" % [ch["name"], shield_txt]
	hud_hp_bar.max_value = ch["max_hp"]
	hud_hp_bar.value = ch["hp"]
	hud_hp_val_lbl.text = "%d/%d" % [int(ch["hp"]), int(ch["max_hp"])]
	hud_ex_bar.max_value = 100.0
	var ex_val: float = 100.0 if stage.fever_timer > 0.0 else float(ch["excitement"])
	hud_ex_bar.value = ex_val
	hud_ex_val_lbl.text = "%d%%" % int(ex_val)
	hud_status_lbl.text = "屬性優勢: %s   |   屬性劣勢: %s" % [
		Roster.attr_label(ch["strong_attr"]), Roster.attr_label(ch["weak_attr"])
	]
	var prev_ch := stage.party[(stage.active_idx + 2) % 3]
	var next_ch := stage.party[(stage.active_idx + 1) % 3]
	hud_party_lbl.text = "[Q] 切 %s(%d%%)  |  [E] 切 %s(%d%%)  |  [T] 測試受擊" % [
		prev_ch["name"], int(prev_ch["hp"]), next_ch["name"], int(next_ch["hp"])
	]

	hud_fever_banner.visible = (stage.fever_timer > 0.0)
	if stage.fever_timer > 0.0:
		hud_fever_banner.text = "★ 超載覺醒：%s (%.1fs) ★" % [ch["virtue_name"], stage.fever_timer]
