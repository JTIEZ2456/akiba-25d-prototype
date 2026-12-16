extends CanvasLayer
class_name StageHud

## 遊戲 HUD：立繪（含 OL rig2d 骨骼立繪）、HP／能量量表、隊伍資訊、超載橫幅、右上選單鈕、浮動傷害文字 — 自 akiba_stage_01.gd 拆出。
## 本節點本身就是原本的 hud_layer（CanvasLayer）。

const Roster = preload("res://scripts/character_roster.gd")
const Rig2DPlayerScript = preload("res://scripts/rig2d_player.gd")

var stage: AkibaStage

var hud_portrait_bg: Panel
var hud_portrait: TextureRect
var hud_portrait_rig: Rig2DPlayerScript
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
var _last_portrait_key: String = ""
var _last_accent_id: String = ""

# Fighting-Game Style Combo HUD Widget (Top-Right under ESC button)
var combo_panel: PanelContainer
var combo_rank_lbl: Label
var combo_max_lbl: Label
var combo_num_lbl: Label
var combo_hits_tag: Label
var combo_timer_bar: ProgressBar
var combo_dmg_lbl: Label
var combo_callout_lbl: Label
var combo_hint_lbl: Label
var _combo_pop_tween: Tween
var _combo_panel_tween: Tween
var _combo_hide_timer: float = 0.0
var _combo_accent_col: Color = Color(0.76, 0.94, 1.0)
var _combo_is_broken_state: bool = false


func build() -> void:

	popup_root = Control.new()
	popup_root.set_anchors_preset(Control.PRESET_FULL_RECT)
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

	# OL rig2d 骨骼立繪（idle 循環；受擊時播 click 並換成受擊臉）
	hud_portrait_rig = Rig2DPlayerScript.new()
	hud_portrait_rig.position = Vector2(-24, 148)
	hud_portrait_rig.size = Vector2(360, 620)
	hud_portrait_rig.z_index = 5
	hud_portrait_rig.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if hud_portrait_rig.load_rig(AkibaStage.OL_RIG2D_JSON):
		hud_portrait_rig.set_animation("idle", true, 0.0)
	else:
		push_warning("[Akiba25D] Falling back to static OL standing portrait.")
	add_child(hud_portrait_rig)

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

	# Top-Right: Minimal [ESC] Menu Pill Button (anchored top-right for any viewport aspect ratio)
	hud_menu_btn = Button.new()
	hud_menu_btn.text = "[ESC] 選單 / 設定"
	hud_menu_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	hud_menu_btn.offset_left = -162.0
	hud_menu_btn.offset_top = 14.0
	hud_menu_btn.offset_right = -14.0
	hud_menu_btn.offset_bottom = 48.0
	hud_menu_btn.z_index = 12
	hud_menu_btn.focus_mode = Control.FOCUS_NONE
	hud_menu_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	hud_menu_btn.add_theme_font_size_override("font_size", 13)
	StageUiKit.style_menu_button(hud_menu_btn, Color(0.06, 0.09, 0.16, 0.86), Color(0.35, 0.85, 1.0, 0.85), Color(0.92, 0.97, 1.0))
	hud_menu_btn.pressed.connect(func() -> void: stage._set_esc_menu_open(not stage.esc_menu_open))
	add_child(hud_menu_btn)

	# Center-Top Overdrive Banner (anchored top-wide centered)
	hud_fever_banner = Label.new()
	hud_fever_banner.set_anchors_preset(Control.PRESET_TOP_WIDE)
	hud_fever_banner.offset_top = 20.0
	hud_fever_banner.offset_bottom = 52.0
	hud_fever_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hud_fever_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_fever_banner.add_theme_font_size_override("font_size", 22)
	hud_fever_banner.modulate = Color(1.0, 0.92, 0.32)
	hud_fever_banner.visible = false
	add_child(hud_fever_banner)

	_build_combo_widget()


func _build_combo_widget() -> void:
	combo_panel = PanelContainer.new()
	combo_panel.name = "ComboWidget"
	combo_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	combo_panel.offset_left = -292.0
	combo_panel.offset_top = 60.0
	combo_panel.offset_right = -14.0
	combo_panel.offset_bottom = 250.0
	combo_panel.z_index = 11
	combo_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	combo_panel.visible = false

	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.05, 0.07, 0.13, 0.86)
	st.border_color = Color(0.42, 0.90, 1.0, 0.95)
	st.border_width_left = 4
	st.border_width_top = 1
	st.border_width_right = 2
	st.border_width_bottom = 2
	st.set_corner_radius_all(8)
	st.set_content_margin_all(10)
	combo_panel.add_theme_stylebox_override("panel", st)
	add_child(combo_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	combo_panel.add_child(vb)

	# Row 1: Max Combo badge (left) + Fighting Rank Title (right)
	var top_row := HBoxContainer.new()
	top_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(top_row)

	combo_max_lbl = Label.new()
	combo_max_lbl.text = "MAX 0"
	combo_max_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	combo_max_lbl.add_theme_font_size_override("font_size", 11)
	combo_max_lbl.add_theme_color_override("font_color", Color(0.66, 0.78, 0.94))
	combo_max_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_row.add_child(combo_max_lbl)

	combo_rank_lbl = Label.new()
	combo_rank_lbl.text = "C · GOOD"
	combo_rank_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	combo_rank_lbl.add_theme_font_size_override("font_size", 15)
	combo_rank_lbl.add_theme_color_override("font_color", Color(0.76, 0.94, 1.0))
	combo_rank_lbl.add_theme_color_override("font_outline_color", Color(0.04, 0.02, 0.08, 1.0))
	combo_rank_lbl.add_theme_constant_override("outline_size", 4)
	combo_rank_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_row.add_child(combo_rank_lbl)

	# Row 2: Giant Pop-Out Hit Counter + "HITS"
	var num_row := HBoxContainer.new()
	num_row.alignment = BoxContainer.ALIGNMENT_END
	num_row.add_theme_constant_override("separation", 8)
	num_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(num_row)

	combo_num_lbl = Label.new()
	combo_num_lbl.text = "0"
	combo_num_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	combo_num_lbl.add_theme_font_size_override("font_size", 44)
	combo_num_lbl.add_theme_color_override("font_color", Color(1.0, 0.96, 0.78))
	combo_num_lbl.add_theme_color_override("font_outline_color", Color(0.05, 0.02, 0.10, 1.0))
	combo_num_lbl.add_theme_constant_override("outline_size", 6)
	combo_num_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	num_row.add_child(combo_num_lbl)

	combo_hits_tag = Label.new()
	combo_hits_tag.text = "HITS!"
	combo_hits_tag.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	combo_hits_tag.add_theme_font_size_override("font_size", 17)
	combo_hits_tag.add_theme_color_override("font_color", Color(0.95, 0.98, 1.0))
	combo_hits_tag.add_theme_color_override("font_outline_color", Color(0.04, 0.02, 0.08, 1.0))
	combo_hits_tag.add_theme_constant_override("outline_size", 4)
	combo_hits_tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	num_row.add_child(combo_hits_tag)

	# Row 3: Combo Decay Gauge Bar
	combo_timer_bar = StageUiKit.make_gauge_bar(Vector2(0, 8), Color(0.32, 0.92, 1.0))
	combo_timer_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	combo_timer_bar.max_value = 100.0
	combo_timer_bar.value = 100.0
	combo_timer_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(combo_timer_bar)

	# Row 4: Total Damage + Combo Multiplier
	combo_dmg_lbl = Label.new()
	combo_dmg_lbl.text = "DMG 0  ·  ATK ×1.00"
	combo_dmg_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	combo_dmg_lbl.add_theme_font_size_override("font_size", 12)
	combo_dmg_lbl.add_theme_color_override("font_color", Color(0.92, 0.95, 1.0))
	combo_dmg_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(combo_dmg_lbl)

	# Row 5: Action Callout Badge (COUNTER / TAG ASSIST / REVERSAL / FINISHER / BROKEN)
	combo_callout_lbl = Label.new()
	combo_callout_lbl.text = ""
	combo_callout_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	combo_callout_lbl.add_theme_font_size_override("font_size", 13)
	combo_callout_lbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.34))
	combo_callout_lbl.add_theme_color_override("font_outline_color", Color(0.06, 0.02, 0.08, 1.0))
	combo_callout_lbl.add_theme_constant_override("outline_size", 3)
	combo_callout_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(combo_callout_lbl)

	# Row 6: Compact Combo Route Hint
	combo_hint_lbl = Label.new()
	combo_hint_lbl.text = "J/左鍵 連斬  ·  Q/E 援護續連"
	combo_hint_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	combo_hint_lbl.add_theme_font_size_override("font_size", 11)
	combo_hint_lbl.add_theme_color_override("font_color", Color(0.62, 0.74, 0.88))
	combo_hint_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(combo_hint_lbl)


func reset_combo_ui() -> void:
	_combo_hide_timer = 0.0
	_combo_is_broken_state = false
	if _combo_pop_tween != null and _combo_pop_tween.is_valid():
		_combo_pop_tween.kill()
	if _combo_panel_tween != null and _combo_panel_tween.is_valid():
		_combo_panel_tween.kill()
	if combo_panel != null:
		combo_panel.visible = false
		combo_panel.modulate = Color.WHITE


func on_combo_hit(hits: int, total_dmg: float, max_hits: int, rank: Dictionary, callout: String, ranked_up: bool) -> void:
	if combo_panel == null:
		return
	_combo_hide_timer = 0.0
	_combo_is_broken_state = false
	var rcol: Color = rank["col"]
	_combo_accent_col = rcol

	var was_hidden: bool = not combo_panel.visible
	combo_panel.visible = true
	combo_panel.modulate = Color.WHITE

	combo_num_lbl.text = "%d" % hits
	combo_hits_tag.text = "HIT!" if hits == 1 else "HITS!"
	combo_rank_lbl.text = "%s · %s" % [String(rank["code"]), String(rank["name"])]
	combo_rank_lbl.add_theme_color_override("font_color", rcol)
	combo_num_lbl.add_theme_color_override("font_color", rcol.lightened(0.35))
	combo_max_lbl.text = "MAX %d" % max_hits
	combo_dmg_lbl.text = "TOTAL DMG %d  ·  ATK ×%.2f" % [int(round(total_dmg)), float(rank["mult"])]
	combo_callout_lbl.text = ("★ " + callout) if callout != "" else ""
	combo_callout_lbl.add_theme_color_override("font_color", Color(1.0, 0.92, 0.35) if callout.begins_with("COUNTER") else rcol.lightened(0.25))
	combo_hint_lbl.text = "J/左鍵 連斬  ·  Q/E 援護續連"

	var pst: StyleBoxFlat = combo_panel.get_theme_stylebox("panel")
	if pst != null:
		pst.border_color = rcol
	var fst: StyleBoxFlat = combo_timer_bar.get_theme_stylebox("fill")
	if fst != null:
		fst.bg_color = rcol
	combo_timer_bar.value = 100.0

	# Overshoot pop tween on hit counter (runs cleanly on real frames even during hit-stop)
	combo_num_lbl.pivot_offset = combo_num_lbl.size * 0.5
	if _combo_pop_tween != null and _combo_pop_tween.is_valid():
		_combo_pop_tween.kill()
	var peak_sc: float = 1.52 if ranked_up else 1.34
	combo_num_lbl.scale = Vector2(peak_sc, peak_sc)
	_combo_pop_tween = create_tween()
	_combo_pop_tween.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_combo_pop_tween.tween_property(combo_num_lbl, "scale", Vector2.ONE, 0.16)

	if was_hidden or ranked_up:
		if _combo_panel_tween != null and _combo_panel_tween.is_valid():
			_combo_panel_tween.kill()
		combo_panel.pivot_offset = combo_panel.size * 0.5
		combo_panel.scale = Vector2(1.10, 1.10) if ranked_up else Vector2(1.06, 0.94)
		_combo_panel_tween = create_tween()
		_combo_panel_tween.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		_combo_panel_tween.tween_property(combo_panel, "scale", Vector2.ONE, 0.18)


func on_combo_end(broken: bool, final_hits: int, final_dmg: float, max_hits: int) -> void:
	if combo_panel == null or not combo_panel.visible:
		return
	_combo_is_broken_state = broken
	_combo_hide_timer = 1.05 if broken else 0.85
	combo_timer_bar.value = 0.0
	combo_max_lbl.text = "MAX %d" % max_hits
	combo_dmg_lbl.text = "FINAL %d HITS  ·  DMG %d" % [final_hits, int(round(final_dmg))]
	if broken:
		var break_col := Color(1.0, 0.34, 0.42)
		combo_callout_lbl.text = "✕ COMBO BROKEN!"
		combo_callout_lbl.add_theme_color_override("font_color", break_col)
		combo_hint_lbl.text = "受擊可按任意移動 / 跳 / 攻擊取消反打!"
		var pst: StyleBoxFlat = combo_panel.get_theme_stylebox("panel")
		if pst != null:
			pst.border_color = break_col
	else:
		combo_callout_lbl.text = "COMBO FINISH!"
		combo_callout_lbl.add_theme_color_override("font_color", Color(0.75, 0.92, 1.0))


func update_combo_bar(delta: float, active_hits: int, cur_timer: float, max_timer: float) -> void:
	if combo_panel == null or not combo_panel.visible:
		return
	if active_hits > 0:
		var ratio: float = clampf(cur_timer / maxf(0.01, max_timer), 0.0, 1.0)
		combo_timer_bar.value = ratio * 100.0
		var fst: StyleBoxFlat = combo_timer_bar.get_theme_stylebox("fill")
		if fst != null:
			if ratio < 0.30:
				var pulse_warn: bool = (int(floor(cur_timer * 14.0)) % 2) == 0
				fst.bg_color = Color(1.0, 0.32, 0.34) if pulse_warn else Color(1.0, 0.68, 0.24)
			else:
				fst.bg_color = _combo_accent_col
	elif _combo_hide_timer > 0.0:
		_combo_hide_timer = maxf(0.0, _combo_hide_timer - delta)
		if _combo_hide_timer <= 0.35:
			combo_panel.modulate.a = clampf(_combo_hide_timer / 0.35, 0.0, 1.0)
		if _combo_hide_timer <= 0.0:
			combo_panel.visible = false
			combo_panel.modulate = Color.WHITE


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
		if stage.camera.is_position_behind(pop["wpos"]):
			lbl.visible = false
			continue
		lbl.visible = true
		var s_pos := stage.camera.unproject_position(pop["wpos"]) * float(stage.render_scale())
		lbl.position = s_pos - Vector2(lbl.size.x * 0.5, 0.0)
		lbl.modulate.a = clampf(1.0 - pow(pop["t"] / pop["life"], 2.0), 0.0, 1.0)


func update_hud() -> void:
	var ch := stage.party[stage.active_idx]
	var cid: String = String(ch["id"])
	var is_ol_port: bool = (cid == "ol")
	var is_broken: bool = bool(ch["broken"])
	var use_ol_rig: bool = (is_ol_port and not is_broken and hud_portrait_rig != null and hud_portrait_rig.has_animation("idle"))
	var portrait_sig: String = "%s|%s|%s" % [cid, str(is_broken), str(use_ol_rig)]
	if portrait_sig != _last_portrait_key:
		_last_portrait_key = portrait_sig
		if hud_portrait_rig != null:
			hud_portrait_rig.visible = use_ol_rig
		hud_portrait.visible = not use_ol_rig
		if not use_ol_rig:
			var pkey: String = cid + ("_broken" if is_broken else "_normal")
			hud_portrait.texture = stage.portrait_tex.get(pkey, null)
			hud_portrait.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if is_ol_port else CanvasItem.TEXTURE_FILTER_NEAREST
		if is_ol_port:
			hud_portrait_bg.position = Vector2(12, 316)
			hud_portrait_bg.size = Vector2(264, 390)
			hud_portrait.position = Vector2(-24, 148)
			hud_portrait.size = Vector2(360, 620)
			if hud_portrait_rig != null:
				hud_portrait_rig.position = Vector2(-24, 148)
				hud_portrait_rig.size = Vector2(360, 620)
		else:
			hud_portrait_bg.position = Vector2(12, 412)
			hud_portrait_bg.size = Vector2(152, 152)
			hud_portrait.position = Vector2(20, 420)
			hud_portrait.size = Vector2(136, 136)

	if cid != _last_accent_id:
		_last_accent_id = cid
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
