extends Node3D
class_name StageEnemies

## 三屬性測試敵人（生成、AI、頭頂標籤）與閃光彈投射物 — 自 akiba_stage_01.gd 拆出。

const Roster = preload("res://scripts/character_roster.gd")
const ENEMY_PIXEL_SIZE := AkibaStage.WORLD_PX * 2.0  # 0.024 (2x integer multiple of WORLD_PX -> crisp pixel-perfect)
const MELEE_WINDUP_DUR := 0.36
const RANGED_WINDUP_DUR := 0.28

var stage: AkibaStage
var enemies: Array[Dictionary] = []
var projectiles: Array[Dictionary] = []
var _proj_mesh: SphereMesh
var _proj_mat: StandardMaterial3D


func _ready() -> void:
	_proj_mesh = SphereMesh.new()
	_proj_mesh.radius = 0.18
	_proj_mesh.height = 0.36
	_proj_mat = StandardMaterial3D.new()
	_proj_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_proj_mat.albedo_color = Color(1.0, 0.95, 0.45)


func spawn_stage_enemies() -> void:
	for e in enemies:
		if is_instance_valid(e["root"]):
			e["root"].queue_free()
	enemies.clear()

	var spawns := [
		{"type": "camera",  "name": "閃光機兵",     "attr": Roster.Attr.EXPOSURE,  "pos": Vector3(3.2, 0.0, -0.4),  "hp": 110.0, "range": 4.8},
		{"type": "bruiser", "name": "街頭鐵棒兵",   "attr": Roster.Attr.MASOCHISM, "pos": Vector3(10.5, 0.0, 0.8),  "hp": 130.0, "range": 1.7},
		{"type": "trapper", "name": "覆面力場兵",   "attr": Roster.Attr.ISOLATION, "pos": Vector3(17.5, 0.0, -0.2), "hp": 120.0, "range": 2.2},
		{"type": "camera",  "name": "遠程干擾機兵", "attr": Roster.Attr.EXPOSURE,  "pos": Vector3(24.5, 0.0, 1.1),  "hp": 115.0, "range": 5.0},
		{"type": "bruiser", "name": "秋葉原重裝兵", "attr": Roster.Attr.MASOCHISM, "pos": Vector3(29.0, 0.0, -0.6), "hp": 140.0, "range": 1.7},
	]
	for sp_info in spawns:
		var root := Node3D.new()
		root.position = sp_info["pos"]
		add_child(root)

		var spr := Sprite3D.new()
		spr.texture = stage.enemy_sheets[sp_info["type"]]
		spr.pixel_size = ENEMY_PIXEL_SIZE
		spr.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		spr.shaded = false
		spr.transparent = true
		spr.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		spr.double_sided = true
		spr.centered = true
		spr.region_enabled = true
		spr.region_rect = Rect2(0, 0, 64, 64)
		spr.position = Vector3(0.0, 30.0 * ENEMY_PIXEL_SIZE, 0.0)
		spr.flip_h = true
		root.add_child(spr)

		var sh := StageWorld.make_ground_disc(0.46, Color(0.03, 0.04, 0.08, 0.50))
		sh.position = Vector3(0.0, 0.02, 0.0)
		root.add_child(sh)

		var attr_col := Roster.attr_color(sp_info["attr"])
		var ring := StageWorld.make_ground_ring(0.55, attr_col)
		ring.position = Vector3(0.0, 0.025, 0.0)
		root.add_child(ring)

		# 3D Overhead Attribute + HP Label3D
		var lbl := Label3D.new()
		lbl.pixel_size = 0.008
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.position = Vector3(0.0, 2.05, 0.0)
		lbl.font_size = 24
		lbl.outline_size = 6
		lbl.modulate = attr_col
		root.add_child(lbl)

		var e_dict := {
			"root": root, "sprite": spr, "label": lbl,
			"type": sp_info["type"], "name": sp_info["name"], "attr": sp_info["attr"],
			"hp": sp_info["hp"], "max_hp": sp_info["hp"], "range": sp_info["range"],
			"atk_cd": randf_range(1.2, 2.2), "hurt_t": 0.0, "windup_t": 0.0, "atk_anim_t": 0.0,
			"anim_t": randf_range(0.0, 3.0), "vel_x": 0.0, "alive": true,
		}
		refresh_enemy_label(e_dict)
		enemies.append(e_dict)


func refresh_enemy_label(e: Dictionary) -> void:
	var weak_char := "OL" if e["attr"] == Roster.Attr.EXPOSURE else ("JK" if e["attr"] == Roster.Attr.MASOCHISM else "陰沉妹")
	e["label"].text = "[%s · 弱:%s]\n%s  %d/%d" % [
		Roster.attr_label(e["attr"]), weak_char, e["name"], int(ceil(e["hp"])), int(e["max_hp"])
	]


func update_enemies(delta: float) -> void:
	var pp := stage.player_body.position
	for e in enemies:
		if not e["alive"]:
			continue
		var root: Node3D = e["root"]
		var spr: Sprite3D = e["sprite"]
		var ep := root.position

		if float(e["hurt_t"]) > 0.0:
			e["hurt_t"] = float(e["hurt_t"]) - delta
			e["windup_t"] = 0.0  # Getting hit interrupts attack telegraph!
			ep.x = clampf(ep.x + float(e["vel_x"]) * delta, AkibaStage.LANE_MIN_X, AkibaStage.LANE_MAX_X)
			e["vel_x"] = lerpf(float(e["vel_x"]), 0.0, minf(1.0, delta * 9.0))
			root.position = ep
			spr.position.x = snappedf(ep.x, AkibaStage.WORLD_PX) - ep.x
			spr.region_rect = Rect2(5 * 64, 0, 64, 64)
			var shock_tick: bool = (int(floor(float(e["hurt_t"]) * 24.0)) % 2) == 0
			spr.modulate = Color(1.45, 1.85, 2.10, 1.0) if shock_tick else Color(1.75, 1.25, 1.95, 1.0)
			continue

		var dx := pp.x - ep.x
		var dz := pp.z - ep.z
		var dist := Vector2(dx, dz).length()
		spr.flip_h = (dx < 0.0)
		spr.position.x = snappedf(ep.x, AkibaStage.WORLD_PX) - ep.x

		# Attack telegraph windup: flash warning amber so player can jump / dash / interrupt!
		if float(e["windup_t"]) > 0.0:
			e["windup_t"] = float(e["windup_t"]) - delta
			var warn_blink: bool = (int(floor(float(e["windup_t"]) * 20.0)) % 2) == 0
			spr.modulate = Color(1.85, 0.72, 0.36, 1.0) if warn_blink else Color(1.35, 1.15, 0.65, 1.0)
			spr.region_rect = Rect2(0, 0, 64, 64)
			if float(e["windup_t"]) <= 0.0:
				spr.modulate = Color.WHITE
				e["atk_anim_t"] = 0.34
				if String(e["type"]) == "camera":
					spawn_camera_flash_projectile(ep + Vector3(signf(dx) * 0.5, 0.95, 0.0), signf(dx))
				else:
					if absf(dx) <= float(e["range"]) + 0.45 and absf(dz) < 0.85 and stage.player_body.position.y < 0.7:
						stage._damage_player(12.0, int(e["attr"]), Roster.attr_label(int(e["attr"])))
			continue

		spr.modulate = Color.WHITE

		if float(e["atk_anim_t"]) > 0.0:
			e["atk_anim_t"] = float(e["atk_anim_t"]) - delta
			spr.region_rect = Rect2(4 * 64, 0, 64, 64)
			continue

		# Activate enemies within 11.5m horizontally
		if absf(dx) < 11.5:
			e["atk_cd"] = float(e["atk_cd"]) - delta
			var desired_x: float = float(e["range"]) * 0.82
			if absf(dx) > desired_x or absf(dz) > 0.55:
				var mv := Vector2(dx - signf(dx) * desired_x * 0.5, dz).normalized()
				ep.x = clampf(ep.x + mv.x * 2.1 * delta, AkibaStage.LANE_MIN_X, AkibaStage.LANE_MAX_X)
				ep.z = clampf(ep.z + mv.y * 1.6 * delta, AkibaStage.LANE_MIN_Z, AkibaStage.LANE_MAX_Z)
				root.position = ep
				spr.position.x = snappedf(ep.x, AkibaStage.WORLD_PX) - ep.x
				e["anim_t"] = float(e["anim_t"]) + delta * 6.5
				spr.region_rect = Rect2((2 + (int(floor(float(e["anim_t"]))) % 2)) * 64, 0, 64, 64)
			else:
				e["anim_t"] = float(e["anim_t"]) + delta * 3.5
				spr.region_rect = Rect2((int(floor(float(e["anim_t"]))) % 2) * 64, 0, 64, 64)

			if float(e["atk_cd"]) <= 0.0 and dist <= float(e["range"]) + 0.6 and absf(dz) < 0.9:
				e["atk_cd"] = randf_range(2.2, 3.2)
				e["windup_t"] = RANGED_WINDUP_DUR if String(e["type"]) == "camera" else MELEE_WINDUP_DUR
				stage._spawn_popup(ep + Vector3(0.0, 1.75, 0.0), "!", Color(1.0, 0.82, 0.25))
				if stage.sfx != null:
					stage.sfx.play("warn", 0.05, -13.0)
		else:
			e["anim_t"] = float(e["anim_t"]) + delta * 3.0
			spr.region_rect = Rect2((int(floor(float(e["anim_t"]))) % 2) * 64, 0, 64, 64)


func count_alive() -> int:
	var n: int = 0
	for e in enemies:
		if bool(e["alive"]):
			n += 1
	return n


func spawn_camera_flash_projectile(pos: Vector3, dir_x: float) -> void:
	if _proj_mesh == null:
		_ready()
	var mi := MeshInstance3D.new()
	mi.mesh = _proj_mesh
	mi.material_override = _proj_mat
	mi.position = pos
	add_child(mi)
	projectiles.append({"node": mi, "vx": dir_x * 7.2, "life": 1.6})


func update_projectiles(delta: float) -> void:
	var pp := stage.player_body.position + Vector3(0.0, 0.85, 0.0)
	for i in range(projectiles.size() - 1, -1, -1):
		var pr := projectiles[i]
		pr["life"] -= delta
		var n: Node3D = pr["node"]
		n.position.x += pr["vx"] * delta
		if n.position.distance_to(pp) < 0.78:
			stage._damage_player(10.0, Roster.Attr.EXPOSURE, "高能閃光彈")
			n.queue_free()
			projectiles.remove_at(i)
		elif pr["life"] <= 0.0:
			n.queue_free()
			projectiles.remove_at(i)


func clear_projectiles() -> void:
	for pr in projectiles:
		if is_instance_valid(pr["node"]):
			pr["node"].queue_free()
	projectiles.clear()
