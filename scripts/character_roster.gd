extends RefCounted
class_name CharacterRoster

## Data-driven 3-Character Roster & 3-Attribute Counter Matrix:
##   1) OL 大姊姊 (Industrial Giant Scissors): 優=射擊   劣=格鬥
##   2) JK 妹     (Odachi 大太刀):              優=格鬥   劣=干擾
##   3) 陰沉妹    (Dragon Mecha Claws):         優=干擾   劣=射擊

enum Attr {
	EXPOSURE,   # 射擊屬性 — 遠程閃光機兵
	MASOCHISM,  # 格鬥屬性 — 近戰武裝敵人
	ISOLATION,  # 干擾屬性 — 力場干擾敵人
}

static func attr_label(a: int) -> String:
	match a:
		Attr.EXPOSURE:  return "射擊"
		Attr.MASOCHISM: return "格鬥"
		Attr.ISOLATION: return "干擾"
	return "?"

static func attr_color(a: int) -> Color:
	match a:
		Attr.EXPOSURE:  return Color(1.00, 0.35, 0.72, 1.0)
		Attr.MASOCHISM: return Color(1.00, 0.56, 0.24, 1.0)
		Attr.ISOLATION: return Color(0.62, 0.42, 1.00, 1.0)
	return Color.WHITE

static func create_default_party() -> Array[Dictionary]:
	return [
		{
			"id": "ol",
			"name": "OL 大姊姊",
			"weapon": "不對稱工業巨剪 (4.3頭身 16f)",
			"strong_attr": Attr.EXPOSURE,
			"weak_attr": Attr.MASOCHISM,
			"accent": Color(0.96, 0.24, 0.58, 1.0),
			"tint": Color(1.0, 1.0, 1.0, 1.0),
			"hp": 100.0,
			"max_hp": 100.0,
			"excitement": 0.0,
			"broken": false,
			"break_excite_delta": +35.0,  # 低血量觸發危機加速充能
			"virtue_name": "雙刃解放 · 暴走連斬",
			"portrait_normal": "res://assets/sprites/stand_ol.png",
			"portrait_broken": "res://assets/sprites/stand_ol_broken.png",
		},
		{
			"id": "jk",
			"name": "JK 妹",
			"weapon": "大太刀 (暫用巨斧兔女)",
			"strong_attr": Attr.MASOCHISM,
			"weak_attr": Attr.ISOLATION,
			"accent": Color(0.28, 0.88, 1.00, 1.0),
			"tint": Color(0.92, 0.98, 1.06, 1.0),
			"hp": 100.0,
			"max_hp": 100.0,
			"excitement": 0.0,
			"broken": false,
			"break_excite_delta": +25.0,  # 受創反擊充能
			"virtue_name": "迅影一閃 · 狂刃連舞",
			"portrait_normal": "res://assets/sprites/portrait_jk.png",
			"portrait_broken": "res://assets/sprites/portrait_jk_broken.png",
		},
		{
			"id": "gloom",
			"name": "陰沉妹",
			"weapon": "龍形機甲龍爪 (暫用巨斧兔女)",
			"strong_attr": Attr.ISOLATION,
			"weak_attr": Attr.EXPOSURE,
			"accent": Color(0.56, 0.98, 0.46, 1.0),
			"tint": Color(0.94, 0.90, 1.06, 1.0),
			"hp": 115.0,
			"max_hp": 115.0,
			"excitement": 0.0,
			"broken": false,
			"break_excite_delta": -15.0,  # 裝甲受損能量回落
			"virtue_name": "領域展開 · 龍爪超載",
			"portrait_normal": "res://assets/sprites/portrait_gloom.png",
			"portrait_broken": "res://assets/sprites/portrait_gloom_broken.png",
		},
	]

static func calc_matchup_mult(char_data: Dictionary, enemy_attr: int) -> Dictionary:
	if enemy_attr == char_data["strong_attr"]:
		return {"mult": 1.55, "tag": "克制 1.55×", "col": Color(1.0, 0.92, 0.35), "excite": 18.0}
	elif enemy_attr == char_data["weak_attr"]:
		return {"mult": 0.65, "tag": "劣勢 0.65×", "col": Color(0.68, 0.72, 0.86), "excite": 4.0}
	return {"mult": 1.0, "tag": "", "col": Color.WHITE, "excite": 10.0}
