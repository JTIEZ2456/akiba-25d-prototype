extends Control
class_name Spine2DPlayer

## Lightweight Pure-GDScript Spine 4.2 Rigid-Bone 2D Player (Godot 4.7.2)
## Loads standard Spine 4.2 JSON + .atlas + .png directly at runtime.
## Supports hierarchical bones, region attachments, Spine 4.2 Bezier curves,
## looping/one-shot playback, queued transitions, and smooth pose crossfading.

var skel_x: float = 0.0
var skel_y: float = 0.0
var skel_w: float = 1.0
var skel_h: float = 1.0

var bones: Array[Dictionary] = []
var bone_index: Dictionary = {}
var slots: Array[Dictionary] = []
var default_attachments: Dictionary = {}  # slot_name -> { att_name -> Dictionary }
var atlas_regions: Dictionary = {}        # region_name -> { page: Texture2D, rect: Rect2, rotate: bool }
var animations: Dictionary = {}           # anim_name -> { duration: float, bones: Dictionary }

# Current / blended pose per bone (offsets relative to setup pose)
var _cur_pose: Array[Dictionary] = []
var _mix_from_pose: Array[Dictionary] = []
var _world_xform: Array[Dictionary] = []

var cur_anim: String = ""
var cur_time: float = 0.0
var cur_loop: bool = true
var mix_time: float = 0.0
var mix_duration: float = 0.0

var _next_anim: String = ""
var _next_loop: bool = true
var _next_mix: float = 0.12
var _loaded: bool = false


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR


func load_spine(json_path: String, atlas_path: String) -> bool:
	_loaded = false
	bones.clear()
	bone_index.clear()
	slots.clear()
	default_attachments.clear()
	atlas_regions.clear()
	animations.clear()
	_cur_pose.clear()
	_mix_from_pose.clear()
	_world_xform.clear()

	if not _parse_atlas(atlas_path):
		push_error("[Spine2DPlayer] Failed to parse atlas: " + atlas_path)
		return false

	var json_text: String = FileAccess.get_file_as_string(json_path)
	if json_text.is_empty():
		push_error("[Spine2DPlayer] Failed to read json: " + json_path)
		return false

	var parsed: Variant = JSON.parse_string(json_text)
	if not (parsed is Dictionary):
		push_error("[Spine2DPlayer] Invalid Spine JSON root: " + json_path)
		return false
	var root: Dictionary = parsed

	# Skeleton bounds
	var skel: Dictionary = root.get("skeleton", {})
	skel_x = float(skel.get("x", 0.0))
	skel_y = float(skel.get("y", 0.0))
	skel_w = maxf(1.0, float(skel.get("width", 1.0)))
	skel_h = maxf(1.0, float(skel.get("height", 1.0)))

	# Bones (topological order: parents before children)
	var raw_bones: Array = root.get("bones", [])
	for i in range(raw_bones.size()):
		var rb: Dictionary = raw_bones[i]
		var bname: String = String(rb.get("name", ""))
		var pname: String = String(rb.get("parent", ""))
		var pidx: int = int(bone_index.get(pname, -1)) if not pname.is_empty() else -1
		bone_index[bname] = i
		bones.append({
			"name": bname,
			"parent": pidx,
			"x": float(rb.get("x", 0.0)),
			"y": float(rb.get("y", 0.0)),
			"rotation": float(rb.get("rotation", 0.0)),
			"scale_x": float(rb.get("scaleX", 1.0)),
			"scale_y": float(rb.get("scaleY", 1.0)),
		})
		_cur_pose.append(_identity_pose())
		_mix_from_pose.append(_identity_pose())
		_world_xform.append({"a": 1.0, "b": 0.0, "c": 0.0, "d": 1.0, "wx": 0.0, "wy": 0.0})

	# Slots (back-to-front draw order)
	var raw_slots: Array = root.get("slots", [])
	for rs_var in raw_slots:
		var rs: Dictionary = rs_var
		var bname: String = String(rs.get("bone", ""))
		slots.append({
			"name": String(rs.get("name", "")),
			"bone": int(bone_index.get(bname, 0)),
			"attachment": String(rs.get("attachment", "")),
		})

	# Skins (Spine 4.x Array format & Spine 3.8 Dict format)
	var raw_skins: Variant = root.get("skins", [])
	if raw_skins is Array:
		for sk_var in raw_skins:
			var sk: Dictionary = sk_var
			if String(sk.get("name", "")) == "default" or default_attachments.is_empty():
				_load_skin_attachments(sk.get("attachments", {}))
				if String(sk.get("name", "")) == "default":
					break
	elif raw_skins is Dictionary:
		var sk_dict: Dictionary = raw_skins
		if sk_dict.has("default"):
			_load_skin_attachments(sk_dict["default"])

	# Animations
	var raw_anims: Dictionary = root.get("animations", {})
	for aname_var in raw_anims.keys():
		var aname: String = String(aname_var)
		var adata: Dictionary = raw_anims[aname_var]
		animations[aname] = _parse_animation(adata)

	_loaded = true
	_evaluate_pose_and_world()
	queue_redraw()
	return true


func has_animation(anim_name: String) -> bool:
	return animations.has(anim_name)


func set_animation(anim_name: String, loop: bool = true, mix_dur: float = 0.08) -> void:
	if not _loaded or not animations.has(anim_name):
		return
	if mix_dur > 0.0 and not cur_anim.is_empty():
		for i in range(_cur_pose.size()):
			var p: Dictionary = _cur_pose[i]
			_mix_from_pose[i] = {
				"tx": float(p["tx"]),
				"ty": float(p["ty"]),
				"rot": float(p["rot"]),
				"sx": float(p["sx"]),
				"sy": float(p["sy"]),
			}
		mix_time = 0.0
		mix_duration = mix_dur
	else:
		mix_time = 0.0
		mix_duration = 0.0

	cur_anim = anim_name
	cur_time = 0.0
	cur_loop = loop
	_next_anim = ""
	_evaluate_pose_and_world()
	queue_redraw()


func queue_animation(anim_name: String, loop: bool = true, mix_dur: float = 0.14) -> void:
	if not animations.has(anim_name):
		return
	_next_anim = anim_name
	_next_loop = loop
	_next_mix = mix_dur


func play_oneshot(anim_name: String, return_anim: String = "idle", mix_in: float = 0.06, mix_out: float = 0.14) -> void:
	if not animations.has(anim_name):
		return
	set_animation(anim_name, false, mix_in)
	if animations.has(return_anim):
		queue_animation(return_anim, true, mix_out)


func _process(delta: float) -> void:
	if not _loaded or cur_anim.is_empty() or not animations.has(cur_anim):
		return

	var anim: Dictionary = animations[cur_anim]
	var dur: float = float(anim["duration"])
	cur_time += delta
	if mix_duration > 0.0:
		mix_time += delta
		if mix_time >= mix_duration:
			mix_duration = 0.0
			mix_time = 0.0

	if dur > 0.0:
		if cur_loop:
			cur_time = fposmod(cur_time, dur)
		elif cur_time >= dur:
			if not _next_anim.is_empty() and animations.has(_next_anim):
				var na: String = _next_anim
				var nl: bool = _next_loop
				var nm: float = _next_mix
				_next_anim = ""
				set_animation(na, nl, nm)
				return
			else:
				cur_time = dur

	_evaluate_pose_and_world()
	if visible:
		queue_redraw()


func _draw() -> void:
	if not _loaded or size.x <= 1.0 or size.y <= 1.0:
		return

	var fit_scale: float = minf(size.x / skel_w, size.y / skel_h)
	var ox: float = (size.x - skel_w * fit_scale) * 0.5 - skel_x * fit_scale
	var oy: float = (size.y + skel_h * fit_scale) * 0.5 + skel_y * fit_scale

	for sl in slots:
		var slot_name: String = String(sl["name"])
		var att_name: String = String(sl["attachment"])
		if att_name.is_empty():
			continue
		if not default_attachments.has(slot_name):
			continue
		var slot_atts: Dictionary = default_attachments[slot_name]
		if not slot_atts.has(att_name):
			continue
		var att: Dictionary = slot_atts[att_name]
		var reg_name: String = String(att["region"])
		if not atlas_regions.has(reg_name):
			continue
		var reg: Dictionary = atlas_regions[reg_name]
		var tex: Texture2D = reg["page"]
		if tex == null:
			continue

		var bidx: int = int(sl["bone"])
		var xf: Dictionary = _world_xform[bidx]
		var ba: float = float(xf["a"])
		var bb: float = float(xf["b"])
		var bc: float = float(xf["c"])
		var bd: float = float(xf["d"])
		var bwx: float = float(xf["wx"])
		var bwy: float = float(xf["wy"])

		var ax: float = float(att["x"])
		var ay: float = float(att["y"])
		var aw: float = float(att["width"])
		var ah: float = float(att["height"])
		var arot: float = float(att["rotation"])
		var asx: float = float(att["scale_x"])
		var asy: float = float(att["scale_y"])

		var wx: float = ba * ax + bb * ay + bwx
		var wy: float = bc * ax + bd * ay + bwy
		var ma: float = ba
		var mb: float = bb
		var mc: float = bc
		var md: float = bd
		if arot != 0.0 or asx != 1.0 or asy != 1.0:
			var rad: float = deg_to_rad(arot)
			var cr: float = cos(rad)
			var sr: float = sin(rad)
			var la: float = cr * asx
			var lb: float = -sr * asy
			var lc: float = sr * asx
			var ld: float = cr * asy
			ma = ba * la + bb * lc
			mb = ba * lb + bb * ld
			mc = bc * la + bd * lc
			md = bc * lb + bd * ld

		var x_axis := Vector2(fit_scale * ma, -fit_scale * mc)
		var y_axis := Vector2(-fit_scale * mb, fit_scale * md)
		var origin := Vector2(ox + fit_scale * wx, oy - fit_scale * wy)
		draw_set_transform_matrix(Transform2D(x_axis, y_axis, origin))

		var src_rect: Rect2 = reg["rect"]
		draw_texture_rect_region(tex, Rect2(-aw * 0.5, -ah * 0.5, aw, ah), src_rect)

	draw_set_transform_matrix(Transform2D.IDENTITY)


# ==============================================================================
# INTERNAL: POSE EVALUATION & WORLD MATRIX COMPUTATION
# ==============================================================================
static func _identity_pose() -> Dictionary:
	return {"tx": 0.0, "ty": 0.0, "rot": 0.0, "sx": 1.0, "sy": 1.0}


func _evaluate_pose_and_world() -> void:
	var anim_bones: Dictionary = {}
	if not cur_anim.is_empty() and animations.has(cur_anim):
		anim_bones = animations[cur_anim]["bones"]

	var has_mix: bool = (mix_duration > 0.0)
	var alpha: float = clampf(mix_time / mix_duration, 0.0, 1.0) if has_mix else 1.0
	# Smoothstep mix alpha for gentle transition
	var mix_a: float = alpha * alpha * (3.0 - 2.0 * alpha)

	for i in range(bones.size()):
		var b: Dictionary = bones[i]
		var tx: float = 0.0
		var ty: float = 0.0
		var rot: float = 0.0
		var sx: float = 1.0
		var sy: float = 1.0

		if anim_bones.has(i):
			var tls: Dictionary = anim_bones[i]
			if tls.has("rotate"):
				rot = _sample_1ch(tls["rotate"], cur_time)
			if tls.has("translate"):
				var tv: Vector2 = _sample_2ch(tls["translate"], cur_time)
				tx = tv.x
				ty = tv.y
			if tls.has("scale"):
				var sv: Vector2 = _sample_2ch(tls["scale"], cur_time)
				sx = sv.x
				sy = sv.y

		if has_mix:
			var fp: Dictionary = _mix_from_pose[i]
			tx = lerpf(float(fp["tx"]), tx, mix_a)
			ty = lerpf(float(fp["ty"]), ty, mix_a)
			rot = lerpf(float(fp["rot"]), rot, mix_a)
			sx = lerpf(float(fp["sx"]), sx, mix_a)
			sy = lerpf(float(fp["sy"]), sy, mix_a)

		_cur_pose[i] = {"tx": tx, "ty": ty, "rot": rot, "sx": sx, "sy": sy}

		var lx: float = float(b["x"]) + tx
		var ly: float = float(b["y"]) + ty
		var lrot: float = float(b["rotation"]) + rot
		var lsx: float = float(b["scale_x"]) * sx
		var lsy: float = float(b["scale_y"]) * sy

		var rad: float = deg_to_rad(lrot)
		var cr: float = cos(rad)
		var sr: float = sin(rad)
		var la: float = cr * lsx
		var lb: float = -sr * lsy
		var lc: float = sr * lsx
		var ld: float = cr * lsy

		var pidx: int = int(b["parent"])
		if pidx < 0:
			_world_xform[i] = {"a": la, "b": lb, "c": lc, "d": ld, "wx": lx, "wy": ly}
		else:
			var pf: Dictionary = _world_xform[pidx]
			var pa: float = float(pf["a"])
			var pb: float = float(pf["b"])
			var pc: float = float(pf["c"])
			var pd: float = float(pf["d"])
			var pwx: float = float(pf["wx"])
			var pwy: float = float(pf["wy"])
			_world_xform[i] = {
				"a": pa * la + pb * lc,
				"b": pa * lb + pb * ld,
				"c": pc * la + pd * lc,
				"d": pc * lb + pd * ld,
				"wx": pa * lx + pb * ly + pwx,
				"wy": pc * lx + pd * ly + pwy,
			}


static func _sample_1ch(frames: Array, t: float) -> float:
	if frames.is_empty():
		return 0.0
	var first: Dictionary = frames[0]
	if t <= float(first["time"]) or frames.size() == 1:
		return float(first["v"])
	var last: Dictionary = frames[frames.size() - 1]
	if t >= float(last["time"]):
		return float(last["v"])

	for i in range(frames.size() - 1):
		var k0: Dictionary = frames[i]
		var k1: Dictionary = frames[i + 1]
		var t0: float = float(k0["time"])
		var t1: float = float(k1["time"])
		if t >= t0 and t <= t1:
			var v0: float = float(k0["v"])
			var v1: float = float(k1["v"])
			var curve: Variant = k0["curve"]
			if curve == null:
				return lerpf(v0, v1, (t - t0) / maxf(1e-6, t1 - t0))
			if curve is String and String(curve) == "stepped":
				return v0
			if curve is Array:
				var c: Array = curve
				if c.size() >= 4:
					return _eval_bezier(t, t0, v0, float(c[0]), float(c[1]), float(c[2]), float(c[3]), t1, v1)
			return lerpf(v0, v1, (t - t0) / maxf(1e-6, t1 - t0))
	return float(last["v"])


static func _sample_2ch(frames: Array, t: float) -> Vector2:
	if frames.is_empty():
		return Vector2.ZERO
	var first: Dictionary = frames[0]
	if t <= float(first["time"]) or frames.size() == 1:
		return Vector2(float(first["x"]), float(first["y"]))
	var last: Dictionary = frames[frames.size() - 1]
	if t >= float(last["time"]):
		return Vector2(float(last["x"]), float(last["y"]))

	for i in range(frames.size() - 1):
		var k0: Dictionary = frames[i]
		var k1: Dictionary = frames[i + 1]
		var t0: float = float(k0["time"])
		var t1: float = float(k1["time"])
		if t >= t0 and t <= t1:
			var x0: float = float(k0["x"])
			var y0: float = float(k0["y"])
			var x1: float = float(k1["x"])
			var y1: float = float(k1["y"])
			var curve: Variant = k0["curve"]
			if curve == null:
				var u: float = (t - t0) / maxf(1e-6, t1 - t0)
				return Vector2(lerpf(x0, x1, u), lerpf(y0, y1, u))
			if curve is String and String(curve) == "stepped":
				return Vector2(x0, y0)
			if curve is Array:
				var c: Array = curve
				if c.size() >= 8:
					var vx: float = _eval_bezier(t, t0, x0, float(c[0]), float(c[1]), float(c[2]), float(c[3]), t1, x1)
					var vy: float = _eval_bezier(t, t0, y0, float(c[4]), float(c[5]), float(c[6]), float(c[7]), t1, y1)
					return Vector2(vx, vy)
			var u2: float = (t - t0) / maxf(1e-6, t1 - t0)
			return Vector2(lerpf(x0, x1, u2), lerpf(y0, y1, u2))
	return Vector2(float(last["x"]), float(last["y"]))


static func _eval_bezier(t: float, t0: float, v0: float, cx1: float, cy1: float, cx2: float, cy2: float, t1: float, v1: float) -> float:
	if t <= t0:
		return v0
	if t >= t1:
		return v1
	var lo: float = 0.0
	var hi: float = 1.0
	for _i in range(14):
		var mid: float = (lo + hi) * 0.5
		var im: float = 1.0 - mid
		var bx: float = im * im * im * t0 + 3.0 * im * im * mid * cx1 + 3.0 * im * mid * mid * cx2 + mid * mid * mid * t1
		if bx < t:
			lo = mid
		else:
			hi = mid
	var u: float = (lo + hi) * 0.5
	var iu: float = 1.0 - u
	return iu * iu * iu * v0 + 3.0 * iu * iu * u * cy1 + 3.0 * iu * u * u * cy2 + u * u * u * v1


# ==============================================================================
# INTERNAL: PARSING HELPERS
# ==============================================================================
func _load_skin_attachments(raw_atts: Dictionary) -> void:
	for sname_var in raw_atts.keys():
		var sname: String = String(sname_var)
		var att_map: Dictionary = raw_atts[sname_var]
		var out_map: Dictionary = {}
		for aname_var in att_map.keys():
			var aname: String = String(aname_var)
			var ad: Dictionary = att_map[aname_var]
			var region_name: String = String(ad.get("path", ad.get("name", aname)))
			out_map[aname] = {
				"region": region_name,
				"x": float(ad.get("x", 0.0)),
				"y": float(ad.get("y", 0.0)),
				"width": float(ad.get("width", 0.0)),
				"height": float(ad.get("height", 0.0)),
				"rotation": float(ad.get("rotation", 0.0)),
				"scale_x": float(ad.get("scaleX", 1.0)),
				"scale_y": float(ad.get("scaleY", 1.0)),
			}
		default_attachments[sname] = out_map


func _parse_animation(adata: Dictionary) -> Dictionary:
	var max_dur: float = 0.0
	var out_bones: Dictionary = {}
	var raw_bones: Dictionary = adata.get("bones", {})
	for bname_var in raw_bones.keys():
		var bname: String = String(bname_var)
		if not bone_index.has(bname):
			continue
		var bidx: int = int(bone_index[bname])
		var tls: Dictionary = raw_bones[bname_var]
		var parsed_tls: Dictionary = {}

		if tls.has("rotate"):
			var arr: Array = []
			for kf_var in tls["rotate"]:
				var kf: Dictionary = kf_var
				var t: float = float(kf.get("time", 0.0))
				max_dur = maxf(max_dur, t)
				arr.append({
					"time": t,
					"v": float(kf.get("value", kf.get("angle", 0.0))),
					"curve": kf.get("curve", null),
				})
			parsed_tls["rotate"] = arr

		if tls.has("translate"):
			var arr2: Array = []
			for kf_var in tls["translate"]:
				var kf: Dictionary = kf_var
				var t: float = float(kf.get("time", 0.0))
				max_dur = maxf(max_dur, t)
				arr2.append({
					"time": t,
					"x": float(kf.get("x", 0.0)),
					"y": float(kf.get("y", 0.0)),
					"curve": kf.get("curve", null),
				})
			parsed_tls["translate"] = arr2

		if tls.has("scale"):
			var arr3: Array = []
			for kf_var in tls["scale"]:
				var kf: Dictionary = kf_var
				var t: float = float(kf.get("time", 0.0))
				max_dur = maxf(max_dur, t)
				arr3.append({
					"time": t,
					"x": float(kf.get("x", 1.0)),
					"y": float(kf.get("y", 1.0)),
					"curve": kf.get("curve", null),
				})
			parsed_tls["scale"] = arr3

		out_bones[bidx] = parsed_tls

	return {"duration": max_dur, "bones": out_bones}


func _parse_atlas(atlas_path: String) -> bool:
	var txt: String = FileAccess.get_file_as_string(atlas_path)
	if txt.is_empty():
		return false

	var base_dir: String = atlas_path.get_base_dir()
	var lines: PackedStringArray = txt.replace("\r\n", "\n").split("\n")
	var cur_page_tex: Texture2D = null
	var cur_region: String = ""
	var cur_x: float = 0.0
	var cur_y: float = 0.0
	var cur_w: float = 0.0
	var cur_h: float = 0.0
	var cur_rot: bool = false
	var expect_page: bool = true

	for raw_line in lines:
		var trimmed: String = raw_line.strip_edges()
		if trimmed.is_empty():
			if not cur_region.is_empty() and cur_page_tex != null and cur_w > 0.0 and cur_h > 0.0:
				atlas_regions[cur_region] = {
					"page": cur_page_tex,
					"rect": Rect2(cur_x, cur_y, cur_w, cur_h),
					"rotate": cur_rot,
				}
			cur_region = ""
			cur_x = 0.0; cur_y = 0.0; cur_w = 0.0; cur_h = 0.0; cur_rot = false
			expect_page = true
			continue

		var colon: int = trimmed.find(":")
		if expect_page and colon == -1:
			var tex_path: String = base_dir.path_join(trimmed)
			var abs_p: String = ProjectSettings.globalize_path(tex_path)
			var img := Image.new()
			if img.load(abs_p) != OK:
				push_error("[Spine2DPlayer] Failed to load atlas texture: " + abs_p)
				return false
			cur_page_tex = ImageTexture.create_from_image(img)
			expect_page = false
			continue

		if colon == -1:
			if not cur_region.is_empty() and cur_page_tex != null and cur_w > 0.0 and cur_h > 0.0:
				atlas_regions[cur_region] = {
					"page": cur_page_tex,
					"rect": Rect2(cur_x, cur_y, cur_w, cur_h),
					"rotate": cur_rot,
				}
			cur_region = trimmed
			cur_x = 0.0; cur_y = 0.0; cur_w = 0.0; cur_h = 0.0; cur_rot = false
			continue

		var key: String = trimmed.substr(0, colon).strip_edges()
		var val: String = trimmed.substr(colon + 1).strip_edges()
		if cur_region.is_empty():
			# Page header property (size, format, filter, repeat)
			continue

		match key:
			"bounds":
				var parts: PackedStringArray = val.split(",")
				if parts.size() >= 4:
					cur_x = float(parts[0].strip_edges())
					cur_y = float(parts[1].strip_edges())
					cur_w = float(parts[2].strip_edges())
					cur_h = float(parts[3].strip_edges())
			"xy":
				var parts2: PackedStringArray = val.split(",")
				if parts2.size() >= 2:
					cur_x = float(parts2[0].strip_edges())
					cur_y = float(parts2[1].strip_edges())
			"size":
				var parts3: PackedStringArray = val.split(",")
				if parts3.size() >= 2:
					cur_w = float(parts3[0].strip_edges())
					cur_h = float(parts3[1].strip_edges())
			"rotate":
				cur_rot = (val == "true" or val == "90")

	if not cur_region.is_empty() and cur_page_tex != null and cur_w > 0.0 and cur_h > 0.0:
		atlas_regions[cur_region] = {
			"page": cur_page_tex,
			"rect": Rect2(cur_x, cur_y, cur_w, cur_h),
			"rotate": cur_rot,
		}
	return not atlas_regions.is_empty()
