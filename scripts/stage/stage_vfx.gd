extends Node3D
class_name StageVfx

## 1:1 像素完美斬擊、分岔雷電與受擊電弧特效系統（Godot 4.7.2）
## 所有特效均使用 WORLD_PX = 0.0120 與 NEAREST 濾波，並對齊低解析度像素格，
## 確保在 640x360 x2 像素完美渲染下與角色 1:1 融合、俐落不廉價。

const PixelAtlasScript = preload("res://scripts/stage/pixel_vfx_atlas.gd")

const WINDUP_FRAME_DURS: Array[float] = [0.022, 0.024, 0.024, 0.022]
const SLASH_FRAME_DURS: Array[float]  = [0.028, 0.038, 0.038, 0.036, 0.034, 0.030]
const HIT_STAR_DURS: Array[float]     = [0.028, 0.036, 0.040, 0.038, 0.032]
const RING_FRAME_DURS: Array[float]   = [0.032, 0.042, 0.045, 0.042, 0.038]

const MAX_SPRITE_POOL := 96

var atlas: PixelAtlasScript
var vfx_anims: Array[Dictionary] = []
var vfx_bolts: Array[Dictionary] = []
var vfx_particles: Array[Dictionary] = []
var _sprite_pool: Array[Sprite3D] = []


func _ready() -> void:
	atlas = PixelAtlasScript.new()
	# Pre-warm primary themes once at startup so first attack has zero frame hitch
	for th in ["ol_violet", "ol_finisher", "jk_cyan", "gloom_volt", "fever_gold"]:
		atlas.get_pack(th)


static func theme_for_char(char_id: String, heavy: bool = false, fever: bool = false) -> String:
	if fever:
		return "fever_gold"
	match char_id:
		"ol":    return "ol_finisher" if heavy else "ol_violet"
		"jk":    return "jk_cyan"
		"gloom": return "gloom_volt"
	return "ol_violet"


func _ensure_atlas() -> void:
	if atlas == null:
		atlas = PixelAtlasScript.new()


func _snap(v: float) -> float:
	return snappedf(v, AkibaStage.WORLD_PX)


func _make_px_sprite(tex: Texture2D, pos: Vector3, flip_h: bool = false, render_prio: int = 2, flat_ground: bool = false) -> Sprite3D:
	var sp: Sprite3D
	if not _sprite_pool.is_empty():
		sp = _sprite_pool.pop_back()
		sp.visible = true
	else:
		sp = Sprite3D.new()
		sp.pixel_size = AkibaStage.WORLD_PX
		sp.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		sp.shaded = false
		sp.transparent = true
		sp.alpha_cut = SpriteBase3D.ALPHA_CUT_DISABLED
		sp.double_sided = true
		sp.centered = true
		add_child(sp)
	sp.texture = tex
	sp.flip_h = flip_h
	sp.render_priority = render_prio
	sp.modulate = Color.WHITE
	sp.scale = Vector3.ONE
	sp.rotation = Vector3.ZERO
	sp.axis = Vector3.AXIS_Y if flat_ground else Vector3.AXIS_Z
	sp.position = Vector3(_snap(pos.x), pos.y if flat_ground else _snap(pos.y), pos.z)
	return sp


func _release_sprite(sp: Sprite3D) -> void:
	if not is_instance_valid(sp):
		return
	if _sprite_pool.size() < MAX_SPRITE_POOL:
		sp.visible = false
		sp.texture = null
		_sprite_pool.append(sp)
	else:
		sp.queue_free()


func clear_all() -> void:
	for a in vfx_anims:
		_release_sprite(a["node"])
	vfx_anims.clear()
	for b in vfx_bolts:
		_release_sprite(b["node"])
	vfx_bolts.clear()
	for p in vfx_particles:
		_release_sprite(p["node"])
	vfx_particles.clear()


# ==============================================================================
# PUBLIC COMBAT VFX CHOREOGRAPHY APIS
# ==============================================================================
func spawn_charge_arc(origin: Vector3, facing: String, theme: String = "ol_violet") -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack(theme)
	var flip: bool = (facing == "left")
	_spawn_bolt_flicker(pack["charge_spark"], origin, flip, 0.065, 22.0, 3)
	spawn_electric_sparks(origin, Vector3((-1.0 if flip else 1.0) * 0.8, 1.0, 0.0), 2, theme, false)


func spawn_ground_impact(player_pos: Vector3, facing: String, theme: String = "ol_violet") -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack(theme)
	var flip: bool = (facing == "left")
	var fwd: float = -1.0 if flip else 1.0
	var impact_g := Vector3(player_pos.x + fwd * 1.28, 0.04, player_pos.z + 0.02)
	_spawn_anim_frames(pack["pixel_ring"], RING_FRAME_DURS, impact_g, flip, 1, true)
	_spawn_bolt_flicker(pack["bolt_ground"], Vector3(player_pos.x + fwd * 1.48, 0.20, player_pos.z + 0.07), flip, 0.17, 18.0, 4)
	spawn_electric_sparks(Vector3(player_pos.x + fwd * 1.22, 0.28, player_pos.z + 0.06), Vector3(fwd * 3.8, 3.2, 0.0), 7, theme, false)


func spawn_slash_combo(player_pos: Vector3, facing: String, style: String, theme: String = "ol_violet") -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack(theme)
	var flip: bool = (facing == "left")
	var fwd: float = -1.0 if flip else 1.0

	match style:
		"windup":
			# Start draw-back -> low crouch anticipation trail tracing exact blade tip (pivot 132,146 R=92)
			var w_pos := player_pos + Vector3(-fwd * 0.432, 0.888, 0.05)
			_spawn_anim_frames(pack["slash_windup"], WINDUP_FRAME_DURS, w_pos, flip, 2)
			spawn_electric_sparks(player_pos + Vector3(-fwd * 0.62, 0.78, 0.06), Vector3(-fwd * 1.1, -0.6, 0.0), 3, theme, false)

		"uppercut":
			# Beat 1: Clean luminous sakuga rising whip-arc + subtle electric sparks (zero visual clutter!)
			var slash_pos := player_pos + Vector3(fwd * 0.816, 1.176, 0.06)
			_spawn_anim_frames(pack["slash_uppercut"], SLASH_FRAME_DURS, slash_pos, flip, 3)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.38, 1.24, 0.08), Vector3(fwd * 3.0, 2.8, 0.0), 4, theme, false)

		"cleave":
			# Beat 2: Clean luminous sakuga downward whip-cleave + restrained sparks
			var slash_pos := player_pos + Vector3(fwd * 0.744, 1.200, 0.06)
			_spawn_anim_frames(pack["slash_cleave"], SLASH_FRAME_DURS, slash_pos, flip, 3)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.32, 0.92, 0.07), Vector3(fwd * 3.0, 1.6, 0.0), 4, theme, false)

		"thrust":
			# Beat 3 Finisher: Blinding white sakuga railgun needle + swirling wind curls!
			var lance_pos := player_pos + Vector3(fwd * 1.632, 0.288, 0.07)
			_spawn_anim_frames(pack["slash_thrust"], SLASH_FRAME_DURS, lance_pos, flip, 3)
			_spawn_anim_frames(pack["pixel_ring"], RING_FRAME_DURS, Vector3(player_pos.x + fwd * 1.48, 0.04, player_pos.z + 0.02), flip, 1, true)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.78, 0.30, 0.08), Vector3(fwd * 4.8, 1.6, 0.0), 6, theme, true)

		"gwen_sweep":
			# ATK2 Hit 1: Sakuga 3D horizontal loop-sweep wrapping around waist -> needle forward!
			var sw_pos := player_pos + Vector3(fwd * 0.34, 0.72, 0.08)
			_spawn_anim_frames(pack["slash_sweep_persp"], SLASH_FRAME_DURS, sw_pos, flip, 3)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.24, 0.74, 0.09), Vector3(fwd * 4.0, 1.4, 0.0), 4, theme, false)

		"gwen_snip":
			# ATK2 Hit 2: Twin luminous sakuga whip-arcs snapping into blinding white cross-burst centered on blade!
			var sn_pos := player_pos + Vector3(fwd * 1.06, 0.62, 0.08)
			_spawn_anim_frames(pack["slash_snip_x"], SLASH_FRAME_DURS, sn_pos, flip, 3)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.32, 0.62, 0.09), Vector3(fwd * 3.4, 2.0, 0.0), 5, theme, true)

		"gwen_thrust":
			# ATK2 Hit 3: Blinding white sakuga needle thrust aligned dead-center on horizontal fencing blade!
			var gt_pos := player_pos + Vector3(fwd * 1.54, 0.54, 0.08)
			_spawn_anim_frames(pack["slash_thrust"], SLASH_FRAME_DURS, gt_pos, flip, 3)
			_spawn_anim_frames(pack["pixel_ring"], RING_FRAME_DURS, Vector3(player_pos.x + fwd * 1.38, 0.04, player_pos.z + 0.02), flip, 1, true)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.78, 0.54, 0.09), Vector3(fwd * 5.2, 1.4, 0.0), 6, theme, true)

		_:
			# "horiz": Wide horizontal crescent + 1 snappy horizontal lightning arc (Fina / Tag-In Assist)
			var h_pos := player_pos + Vector3(fwd * 0.76, 0.86, 0.06)
			_spawn_anim_frames(pack["slash_horiz"], SLASH_FRAME_DURS, h_pos, flip, 2)
			_spawn_bolt_flicker(pack["bolt_horiz"], player_pos + Vector3(fwd * 0.98, 0.88, 0.09), flip, 0.15, 20.0, 4)
			spawn_electric_sparks(player_pos + Vector3(fwd * 1.00, 0.86, 0.08), Vector3(fwd * 4.0, 2.0, 0.0), 6, theme, false)


func spawn_hit_lightning(hit_pos: Vector3, fwd: float, heavy: bool, theme: String, target_root: Node3D = null) -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack(theme)
	var flip: bool = (fwd < 0.0)

	# 1) Crisp anime pixel hit-cross star right on contact
	_spawn_anim_frames(pack["hit_star"], HIT_STAR_DURS, hit_pos + Vector3(0.0, 0.0, 0.12), flip, 4)

	# 2) Restrained crackling electric shock arcs wrapping around the struck enemy
	if target_root != null and is_instance_valid(target_root):
		_spawn_bolt_flicker(pack["enemy_wrap"], target_root.position + Vector3(0.0, 0.92, 0.10), flip, 0.26 if heavy else 0.18, 18.0, 4, target_root, Vector3(0.0, 0.92, 0.10))
	else:
		_spawn_bolt_flicker(pack["enemy_wrap"], hit_pos + Vector3(0.0, 0.0, 0.10), flip, 0.20, 18.0, 4)

	# 3) Heavy finisher hits snap a crisp vertical mini-thunderbolt right down through the enemy
	if heavy:
		_spawn_bolt_flicker(pack["bolt_vert"], Vector3(hit_pos.x, 0.95, hit_pos.z + 0.11), flip, 0.16, 20.0, 4)

	# 4) Restrained 1:1 pixel sparks
	spawn_electric_sparks(hit_pos + Vector3(0.0, 0.0, 0.11), Vector3(fwd * (5.2 if heavy else 3.4), 2.4 if heavy else 1.8, 0.0), 12 if heavy else 7, theme, heavy)


func spawn_ko_burst(pos: Vector3, theme: String) -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack(theme)
	_spawn_anim_frames(pack["hit_star"], HIT_STAR_DURS, pos + Vector3(0.0, 0.0, 0.14), false, 4)
	_spawn_bolt_flicker(pack["bolt_vert"], Vector3(pos.x, 1.05, pos.z + 0.12), false, 0.28, 20.0, 4)
	_spawn_bolt_flicker(pack["bolt_ground"], Vector3(pos.x + 0.55, 0.22, pos.z + 0.08), false, 0.26, 18.0, 3)
	_spawn_bolt_flicker(pack["bolt_ground"], Vector3(pos.x - 0.55, 0.22, pos.z + 0.08), true, 0.26, 18.0, 3)
	_spawn_anim_frames(pack["pixel_ring"], RING_FRAME_DURS, Vector3(pos.x, 0.04, pos.z + 0.02), false, 1, true)
	spawn_electric_sparks(pos, Vector3(0.0, 4.0, 0.0), 26, theme, true)


func spawn_fever_burst(pos: Vector3) -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack("fever_gold")
	_spawn_bolt_flicker(pack["bolt_vert"], Vector3(pos.x - 0.35, 1.08, pos.z + 0.10), false, 0.34, 20.0, 4)
	_spawn_bolt_flicker(pack["bolt_vert"], Vector3(pos.x + 0.35, 1.08, pos.z + 0.10), true, 0.34, 20.0, 4)
	_spawn_anim_frames(pack["pixel_ring"], RING_FRAME_DURS, Vector3(pos.x, 0.04, pos.z + 0.02), false, 1, true)
	spawn_electric_sparks(pos + Vector3(0.0, 0.9, 0.0), Vector3(0.0, 4.6, 0.0), 28, "fever_gold", true)


func spawn_electric_sparks(origin: Vector3, base_vel: Vector3, count: int, theme: String, heavy: bool = false) -> void:
	_ensure_atlas()
	var pack: Dictionary = atlas.get_pack(theme)
	var pal: Dictionary = PixelAtlasScript.get_palette(theme)
	var tex_cross: Texture2D = pack["spark_cross"]
	var tex_diamond: Texture2D = pack["spark_diamond"]
	var tex_streak: Texture2D = pack["spark_streak"]
	var tex_ember: Texture2D = pack["spark_ember"]

	for i in range(count):
		var roll: float = randf()
		var kind: String = "streak" if roll < 0.34 else ("cross" if roll < 0.58 else ("diamond" if roll < 0.80 else "ember"))
		var tex: Texture2D = tex_streak if kind == "streak" else (tex_cross if kind == "cross" else (tex_diamond if kind == "diamond" else tex_ember))
		var spawn_pos: Vector3 = origin + Vector3(randf_range(-0.24, 0.24), randf_range(-0.22, 0.24), randf_range(-0.10, 0.14))
		var vel: Vector3 = base_vel * randf_range(0.42, 1.35) + Vector3(
			randf_range(-3.2, 3.2),
			randf_range(-0.7, 3.6 if heavy else 2.8),
			randf_range(-1.2, 1.2)
		)
		var sp: Sprite3D = _make_px_sprite(tex, spawn_pos, false, 4, false)
		if kind == "streak":
			sp.rotation.z = atan2(vel.y, vel.x)
		vfx_particles.append({
			"node": sp,
			"kind": kind,
			"pos": spawn_pos,
			"vel": vel,
			"t": 0.0,
			"life": randf_range(0.16, 0.38 if heavy else 0.30),
			"gravity": 7.5 if kind == "streak" else 12.5,
			"hot_col": pal["hot"],
			"mid_col": pal["mid"],
			"flicker_phase": randf_range(0.0, TAU),
		})


# Backward-compatible APIs (upgraded to crisp 1:1 pixel VFX!)
func spawn_sparks(origin: Vector3, base_vel: Vector3, count: int, col: Color) -> void:
	var theme: String = _theme_from_color(col)
	spawn_electric_sparks(origin, base_vel, count, theme, count >= 18)


func spawn_ring(pos: Vector3, _r0: float, r1: float, _life: float, col: Color) -> void:
	_ensure_atlas()
	var theme: String = _theme_from_color(col)
	var pack: Dictionary = atlas.get_pack(theme)
	var scale_f: float = clampf(r1 / 1.85, 0.65, 1.65)
	_spawn_anim_frames(pack["pixel_ring"], RING_FRAME_DURS, Vector3(pos.x, 0.04, pos.z), false, 1, true, scale_f)


func _theme_from_color(col: Color) -> String:
	if col.r > 0.85 and col.g > 0.78 and col.b < 0.55:
		return "fever_gold"
	if col.g > 0.80 and col.r < 0.65 and col.b < 0.65:
		return "gloom_volt"
	if col.b > 0.85 and col.g > 0.75 and col.r < 0.65:
		return "jk_cyan"
	if col.r > 0.85 and col.b > 0.45 and col.g < 0.40:
		return "ol_finisher"
	return "ol_violet"


# ==============================================================================
# INTERNAL SPAWNERS & FRAME-STEPPED UPDATE LOOP
# ==============================================================================
func _spawn_anim_frames(
	frames: Array[Texture2D], durs: Array[float], pos: Vector3, flip_h: bool,
	render_prio: int = 2, flat_ground: bool = false, scale_mult: float = 1.0
) -> void:
	if frames.is_empty():
		return
	var sp: Sprite3D = _make_px_sprite(frames[0], pos, flip_h, render_prio, flat_ground)
	if scale_mult != 1.0:
		sp.scale = Vector3(scale_mult, scale_mult, scale_mult)
	vfx_anims.append({
		"node": sp,
		"frames": frames,
		"durs": durs,
		"idx": 0,
		"t": 0.0,
	})


func _spawn_bolt_flicker(
	variants: Array[Texture2D], pos: Vector3, flip_h: bool, life: float,
	fps: float = 20.0, render_prio: int = 3, follow_node: Node3D = null, follow_offset: Vector3 = Vector3.ZERO
) -> void:
	if variants.is_empty():
		return
	var start_idx: int = randi() % variants.size()
	var sp: Sprite3D = _make_px_sprite(variants[start_idx], pos, flip_h, render_prio, false)
	vfx_bolts.append({
		"node": sp,
		"variants": variants,
		"idx": start_idx,
		"t": 0.0,
		"life": life,
		"step_t": 0.0,
		"step_dur": 1.0 / maxf(1.0, fps),
		"follow": follow_node,
		"offset": follow_offset,
	})


func update_vfx(delta: float) -> void:
	# 1) Multi-frame pixel slashes, hit-stars, ground rings
	for i in range(vfx_anims.size() - 1, -1, -1):
		var a: Dictionary = vfx_anims[i]
		var sp: Sprite3D = a["node"]
		if not is_instance_valid(sp):
			vfx_anims.remove_at(i)
			continue
		var frames: Array = a["frames"]
		var durs: Array = a["durs"]
		var idx: int = int(a["idx"])
		a["t"] = float(a["t"]) + delta
		var cur_dur: float = float(durs[mini(idx, durs.size() - 1)])
		while float(a["t"]) >= cur_dur:
			a["t"] = float(a["t"]) - cur_dur
			idx += 1
			if idx >= frames.size():
				_release_sprite(sp)
				vfx_anims.remove_at(i)
				idx = -1
				break
			sp.texture = frames[idx]
			cur_dur = float(durs[mini(idx, durs.size() - 1)])
		if idx >= 0:
			a["idx"] = idx

	# 2) Stepped-frame crackling pixel lightning bolts
	for i in range(vfx_bolts.size() - 1, -1, -1):
		var b: Dictionary = vfx_bolts[i]
		var sp: Sprite3D = b["node"]
		if not is_instance_valid(sp):
			vfx_bolts.remove_at(i)
			continue
		b["t"] = float(b["t"]) + delta
		var life: float = float(b["life"])
		if float(b["t"]) >= life:
			_release_sprite(sp)
			vfx_bolts.remove_at(i)
			continue

		var follow_n: Node3D = b["follow"]
		if follow_n != null:
			if not is_instance_valid(follow_n) or not follow_n.visible:
				_release_sprite(sp)
				vfx_bolts.remove_at(i)
				continue
			var off: Vector3 = b["offset"]
			var wp: Vector3 = follow_n.position + off
			sp.position = Vector3(_snap(wp.x), _snap(wp.y), wp.z)

		b["step_t"] = float(b["step_t"]) + delta
		var step_dur: float = float(b["step_dur"])
		if float(b["step_t"]) >= step_dur:
			b["step_t"] = float(b["step_t"]) - step_dur
			var vars: Array = b["variants"]
			if vars.size() > 1:
				var next_i: int = (int(b["idx"]) + 1 + (randi() % (vars.size() - 1))) % vars.size()
				b["idx"] = next_i
				sp.texture = vars[next_i]

		# Crisp stepped-alpha flicker near end of life (authentic pixel lightning fade!)
		var u: float = float(b["t"]) / life
		if u > 0.72:
			var step_a: float = 0.75 if u < 0.86 else 0.42
			sp.modulate = Color(1.0, 1.0, 1.0, step_a)
		else:
			sp.modulate = Color(1.0, 1.0, 1.0, 1.0)

	# 3) 1:1 Pixel-art electric sparks (cross / diamond / velocity streak / ember)
	for i in range(vfx_particles.size() - 1, -1, -1):
		var p: Dictionary = vfx_particles[i]
		var sp: Sprite3D = p["node"]
		if not is_instance_valid(sp):
			vfx_particles.remove_at(i)
			continue
		p["t"] = float(p["t"]) + delta
		var life: float = float(p["life"])
		if float(p["t"]) >= life:
			_release_sprite(sp)
			vfx_particles.remove_at(i)
			continue

		var vel: Vector3 = p["vel"]
		vel.y -= float(p["gravity"]) * delta
		vel.x *= maxf(0.0, 1.0 - delta * 2.2)
		var pos: Vector3 = p["pos"] + vel * delta
		if pos.y < 0.05:
			pos.y = 0.05
			vel.y = absf(vel.y) * 0.42
			vel.x *= 0.75
		p["pos"] = pos
		p["vel"] = vel
		sp.position = Vector3(_snap(pos.x), _snap(pos.y), pos.z)

		var kind: String = String(p["kind"])
		if kind == "streak" and vel.length() > 0.2:
			sp.rotation.z = atan2(vel.y, vel.x)

		# Stepped electric flicker + crisp cooling tint
		var u: float = float(p["t"]) / life
		var alpha: float = 1.0 if u < 0.65 else (0.72 if u < 0.85 else 0.38)
		var pulse: bool = sin(float(p["t"]) * 48.0 + float(p["flicker_phase"])) > 0.15
		if u < 0.30 or pulse:
			sp.modulate = Color(1.0, 1.0, 1.0, alpha)
		else:
			var mc: Color = p["mid_col"]
			sp.modulate = Color(mc.r, mc.g, mc.b, alpha)
