extends RefCounted
class_name StageUiKit

## 共用 UI 小工具（按鈕、面板、量表、標籤樣式）— 自 akiba_stage_01.gd 拆出，全部為 static。

static func make_section_label(text: String) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 13)
	lbl.add_theme_color_override("font_color", Color(0.56, 0.88, 1.0))
	return lbl


static func make_keybind_row(key_txt: String, desc_txt: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	var klbl := Label.new()
	klbl.text = key_txt
	klbl.custom_minimum_size = Vector2(118, 0)
	klbl.add_theme_font_size_override("font_size", 13)
	klbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.46))
	row.add_child(klbl)
	var dlbl := Label.new()
	dlbl.text = desc_txt
	dlbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	dlbl.add_theme_font_size_override("font_size", 13)
	dlbl.add_theme_color_override("font_color", Color(0.90, 0.93, 0.98))
	row.add_child(dlbl)
	return row


static func make_menu_btn(text: String, min_sz: Vector2) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.custom_minimum_size = min_sz
	btn.focus_mode = Control.FOCUS_NONE
	btn.mouse_filter = Control.MOUSE_FILTER_STOP
	btn.add_theme_font_size_override("font_size", 13)
	style_menu_button(btn, Color(0.12, 0.16, 0.24, 0.95), Color(0.36, 0.46, 0.62, 0.9), Color(0.90, 0.94, 0.98))
	return btn


static func style_menu_button(btn: Button, bg_col: Color, border_col: Color, text_col: Color) -> void:
	var st_norm := StyleBoxFlat.new()
	st_norm.bg_color = bg_col
	st_norm.border_color = border_col
	st_norm.set_border_width_all(1)
	st_norm.set_corner_radius_all(5)
	st_norm.set_content_margin_all(6)
	var st_hover: StyleBoxFlat = st_norm.duplicate()
	st_hover.bg_color = bg_col.lightened(0.14)
	var st_press: StyleBoxFlat = st_norm.duplicate()
	st_press.bg_color = bg_col.darkened(0.12)
	btn.add_theme_stylebox_override("normal", st_norm)
	btn.add_theme_stylebox_override("hover", st_hover)
	btn.add_theme_stylebox_override("pressed", st_press)
	btn.add_theme_color_override("font_color", text_col)


static func style_toggle_btn(btn: Button, is_on: bool, on_bg: Color, on_border: Color) -> void:
	if is_on:
		style_menu_button(btn, on_bg, on_border, Color(0.98, 0.99, 1.0))
	else:
		style_menu_button(btn, Color(0.12, 0.15, 0.22, 0.94), Color(0.32, 0.38, 0.50, 0.85), Color(0.68, 0.74, 0.84))


static func make_gauge_bar(min_sz: Vector2, fill_col: Color) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.custom_minimum_size = min_sz
	bar.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.10, 0.12, 0.18, 0.95)
	bg.border_color = Color(0.28, 0.32, 0.44, 0.9)
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(3)
	var fg := StyleBoxFlat.new()
	fg.bg_color = fill_col
	fg.set_corner_radius_all(3)
	bar.add_theme_stylebox_override("background", bg)
	bar.add_theme_stylebox_override("fill", fg)
	return bar


static func make_panel(pos: Vector2, min_sz: Vector2, border_col: Color) -> PanelContainer:
	var p := PanelContainer.new()
	p.position = pos
	p.custom_minimum_size = min_sz
	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.06, 0.08, 0.13, 0.84)
	st.border_color = border_col
	st.set_border_width_all(2)
	st.set_corner_radius_all(6)
	st.set_content_margin_all(10)
	p.add_theme_stylebox_override("panel", st)
	return p
