extends Control
class_name Rig2DPlayer

## Rig2D 播放器（GDScript 版，Godot 4.7.2）
## 移植自 E:\claude\rig2d\rig2d\rig2d-player.js，計算順序與 JS 版一致：
##   poseAt → blendPose → worldMatrices（FK＋IK）→ stepPhysics → deformAt → attachSlots → meshWorld → 繪製
## 支援：骨骼階層、旋轉／位移／縮放時間軸、貝茲與內建緩動、動畫混合、then 排隊、
##       網格（蒙皮權重、網格變形時間軸）、替換圖片與逐格切換、造型、IK（1／2 節）、物理擺動、事件。
## 格式說明以 rig2d-player.js 檔頭註解為準。
## 座標：rig2d 為 y 向上、原點在腳底中心；畫在 Control 內時等比縮放，腳底中心對齊 Control 的底部中央。
## 與舊的 spine_2d_player.gd 介面相容：has_animation / set_animation / queue_animation / play_oneshot。

signal rig_event(event: Dictionary)
signal animation_finished(anim_name: String)

const DEG: float = PI / 180.0
const DEFAULT_EASES: Dictionary = {
	"inout": [0.25, 0.0, 0.75, 1.0],
	"out": [0.0, 0.0, 0.3, 1.0],
	"in": [0.42, 0.0, 1.0, 1.0],
	"back": [0.34, 1.4, 0.64, 1.0],
}

# ---- 角色資料（載入後不變）----
var data: Dictionary = {}
var texture: Texture2D
var tex_size: Vector2 = Vector2.ONE
var rig_size: Vector2 = Vector2.ONE
var eases: Dictionary = {}
var bones: Array = []          # [{ name, parent:int, x, y, rotation, scale_x, scale_y, length }]
var bone_index: Dictionary = {}
var ik_list: Array = []        # [{ name, bones:Array, target:int, mix, bend }]
var ik_index: Dictionary = {}
var physics_list: Array = []
var slots: Array = []          # 預設部件，由後往前：[{ name, bone, region:Rect2, x, y, hidden, mesh }]
var slot_index: Dictionary = {}
var slot_images: Array = []    # 每個部件一個 Dictionary：替換圖片名稱 -> 部件資料
var skins: Dictionary = {}     # 造型名稱 -> { 部件索引:int -> 部件資料 }
var animations: Dictionary = {}
var setup_world: Array = []
var inv_bind: Array = []

# ---- 播放狀態（對應 JS 的 Actor）----
var current: Dictionary = {}
var anim_time: float = 0.0
var last_time: float = 0.0
var looping: bool = true
var speed: float = 1.0
var paused: bool = false
var next_anim: String = ""
var next_mix: float = 0.08
var from_pose: Dictionary = {}
var from_deform: Array = []
var mix: float = 0.0
var mix_time: float = 0.0
var world: Array = []
var deform: Array = []
var draw_slots: Array = []
var skin_slots: Array = []     # 空陣列 = 預設造型
var physics_enabled: bool = true
var phys_state: Dictionary = {}
var _loaded: bool = false


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR


# ==============================================================================
# 載入
# ==============================================================================
## 讀入 name.rig2d.json；png_path 留空時用 JSON 裡 atlas.image（與 JSON 同資料夾）。
func load_rig(json_path: String, png_path: String = "") -> bool:
	_loaded = false
	var txt: String = FileAccess.get_file_as_string(json_path)
	if txt.is_empty():
		push_error("[Rig2DPlayer] 讀不到 JSON：" + json_path)
		return false
	var parsed: Variant = JSON.parse_string(txt)
	if not (parsed is Dictionary):
		push_error("[Rig2DPlayer] JSON 格式錯誤：" + json_path)
		return false
	var d: Dictionary = parsed
	if String(d.get("format", "")) != "rig2d":
		push_error("[Rig2DPlayer] 不是 rig2d 檔案：" + json_path)
		return false
	if png_path.is_empty():
		var atlas: Dictionary = d.get("atlas", {})
		png_path = json_path.get_base_dir().path_join(String(atlas.get("image", "")))
	var tex: Texture2D = _load_texture(png_path)
	if tex == null:
		push_error("[Rig2DPlayer] 讀不到貼圖：" + png_path)
		return false
	texture = tex
	tex_size = Vector2(maxf(1.0, float(tex.get_width())), maxf(1.0, float(tex.get_height())))
	var err: String = _build(d)
	if not err.is_empty():
		push_error("[Rig2DPlayer] " + json_path + "：" + err)
		return false
	_reset_actor()
	_loaded = true
	queue_redraw()
	return true


## 與舊 Spine 播放器同名的載入方法，方便直接替換；第二個參數為貼圖路徑（可留空）。
func load_spine(json_path: String, png_path: String = "") -> bool:
	return load_rig(json_path, png_path)


func _load_texture(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		var res: Resource = load(path)
		if res is Texture2D:
			return res
	# 尚未被編輯器匯入時（例如剛複製進專案就跑 headless），直接讀 PNG
	var img: Image = Image.load_from_file(ProjectSettings.globalize_path(path))
	if img == null or img.is_empty():
		return null
	return ImageTexture.create_from_image(img)


func _region(regions: Dictionary, name: String) -> Variant:
	if not regions.has(name):
		return null
	var r: Array = regions[name]
	return Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))


func _build(d: Dictionary) -> String:
	data = d
	var sz: Array = d.get("size", [1.0, 1.0])
	rig_size = Vector2(maxf(1.0, float(sz[0])), maxf(1.0, float(sz[1])))
	eases = DEFAULT_EASES.duplicate(true)
	var custom_eases: Dictionary = d.get("eases", {})
	for k in custom_eases.keys():
		eases[String(k)] = custom_eases[k]

	# 骨頭
	bones = [{"name": "root", "parent": -1, "x": 0.0, "y": 0.0, "rotation": 0.0, "scale_x": 1.0, "scale_y": 1.0, "length": 0.0}]
	bone_index = {"root": 0}
	for b_var in d.get("bones", []):
		var b: Dictionary = b_var
		var bname: String = String(b.get("name", ""))
		if bname == "root":
			continue
		var pname: String = String(b.get("parent", "root"))
		if not bone_index.has(pname):
			return "骨頭 %s 的父骨頭 %s 必須排在前面" % [bname, pname]
		bone_index[bname] = bones.size()
		bones.append({
			"name": bname, "parent": int(bone_index[pname]),
			"x": float(b.get("x", 0.0)), "y": float(b.get("y", 0.0)),
			"rotation": float(b.get("rotation", 0.0)),
			"scale_x": 1.0 if b.get("scaleX") == null else float(b["scaleX"]),
			"scale_y": 1.0 if b.get("scaleY") == null else float(b["scaleY"]),
			"length": float(b.get("length", 0.0)) if b.get("length") != null else 0.0,
		})

	# IK
	ik_list = []
	ik_index = {}
	for c_var in d.get("ik", []):
		var c: Dictionary = c_var
		var chain: Array = []
		for n_var in c.get("bones", []):
			var n: String = String(n_var)
			if not bone_index.has(n):
				return "IK %s：沒有骨頭 %s" % [String(c.get("name", "")), n]
			chain.append(int(bone_index[n]))
		if chain.size() < 1 or chain.size() > 2:
			return "IK %s：需要 1 或 2 根骨頭" % String(c.get("name", ""))
		if chain.size() == 2 and int(bones[chain[1]]["parent"]) != int(chain[0]):
			return "IK %s：第二根骨頭必須是第一根的子骨頭" % String(c.get("name", ""))
		var tname: String = String(c.get("target", ""))
		if not bone_index.has(tname):
			return "IK %s：沒有目標 %s" % [String(c.get("name", "")), tname]
		var target: int = int(bone_index[tname])
		var p: int = target
		while p >= 0:
			if chain.has(p):
				return "IK %s：目標不能在骨頭鏈裡" % String(c.get("name", ""))
			p = int(bones[p]["parent"])
		var bend_v: float = float(c.get("bend", 1.0)) if c.get("bend") != null else 1.0
		ik_index[String(c.get("name", ""))] = ik_list.size()
		ik_list.append({
			"name": String(c.get("name", "")), "bones": chain, "target": target,
			"mix": 1.0 if c.get("mix") == null else float(c["mix"]),
			"bend": -1.0 if bend_v < 0.0 else 1.0,
		})

	# 物理
	physics_list = []
	for c_var in d.get("physics", []):
		var c: Dictionary = c_var
		var pb: String = String(c.get("bone", ""))
		if not bone_index.has(pb) or pb == "root":
			return "物理 %s：沒有骨頭 %s" % [String(c.get("name", "")), pb]
		physics_list.append({
			"name": String(c.get("name", "")), "bone": int(bone_index[pb]),
			"inertia": _num(c, "inertia", 0.5), "strength": _num(c, "strength", 120.0),
			"damping": _num(c, "damping", 0.1), "mass": maxf(0.01, _num(c, "mass", 1.0)),
			"gravity": _num(c, "gravity", 0.0), "wind": _num(c, "wind", 0.0),
			"limit": _num(c, "limit", 45.0), "mix": _num(c, "mix", 1.0),
		})
	physics_list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a["bone"]) < int(b["bone"]))

	# 部件
	var regions: Dictionary = (d.get("atlas", {}) as Dictionary).get("regions", {})
	var raw_slots: Array = d.get("slots", [])
	slots = []
	slot_index = {}
	for s_var in raw_slots:
		var s: Dictionary = s_var
		var sname: String = String(s.get("name", ""))
		var sb: String = String(s.get("bone", ""))
		if not bone_index.has(sb):
			return "部件 %s：沒有骨頭 %s" % [sname, sb]
		var r: Variant = _region(regions, String(s.get("region", "")))
		if r == null:
			return "部件 %s：圖集裡沒有 %s" % [sname, String(s.get("region", ""))]
		var slot: Dictionary = {
			"name": sname, "bone": int(bone_index[sb]), "region": r,
			"x": float(s.get("x", 0.0)), "y": float(s.get("y", 0.0)),
			"hidden": bool(s.get("hidden", false)), "mesh": {},
		}
		if s.get("mesh") is Dictionary:
			var m: Variant = _build_mesh(s["mesh"], r)
			if m is String:
				return "部件 %s：%s" % [sname, m]
			slot["mesh"] = m
		slot_index[sname] = slots.size()
		slots.append(slot)

	# 替換圖片
	slot_images = []
	for si in range(raw_slots.size()):
		var s: Dictionary = raw_slots[si]
		var imgs: Dictionary = {}
		var raw_imgs: Dictionary = s.get("images", {}) if s.get("images") is Dictionary else {}
		for n_var in raw_imgs.keys():
			var att: Variant = _make_att(si, raw_imgs[n_var], regions, raw_slots)
			if att is String:
				return "部件 %s 的替換圖片 %s：%s" % [String(s.get("name", "")), String(n_var), att]
			imgs[String(n_var)] = att
		slot_images.append(imgs)

	# 造型
	skins = {}
	var raw_skins: Dictionary = d.get("skins", {}) if d.get("skins") is Dictionary else {}
	for sk_var in raw_skins.keys():
		var sk: Dictionary = raw_skins[sk_var] if raw_skins[sk_var] is Dictionary else {}
		var smap: Dictionary = {}
		for sn_var in sk.keys():
			var sn: String = String(sn_var)
			if not slot_index.has(sn):
				return "造型 %s：沒有部件 %s" % [String(sk_var), sn]
			var si: int = int(slot_index[sn])
			if sk[sn_var] == null:
				var hid: Dictionary = (slots[si] as Dictionary).duplicate()
				hid["hidden"] = true
				smap[si] = hid
				continue
			var att: Variant = _make_att(si, sk[sn_var], regions, raw_slots)
			if att is String:
				return "造型 %s/%s：%s" % [String(sk_var), sn, att]
			smap[si] = att
		skins[String(sk_var)] = smap

	# 動畫
	animations = {}
	var raw_events: Dictionary = d.get("events", {}) if d.get("events") is Dictionary else {}
	var raw_anims: Dictionary = d.get("animations", {}) if d.get("animations") is Dictionary else {}
	for an_var in raw_anims.keys():
		var aname: String = String(an_var)
		var a: Dictionary = raw_anims[an_var]
		var tls: Array = []
		var dur: float = float(a.get("duration", 0.0)) if a.get("duration") != null else 0.0
		var abones: Dictionary = a.get("bones", {}) if a.get("bones") is Dictionary else {}
		for bn_var in abones.keys():
			var bn: String = String(bn_var)
			if not bone_index.has(bn):
				return "動畫 %s：沒有骨頭 %s" % [aname, bn]
			var kinds: Dictionary = abones[bn_var]
			for kind_var in kinds.keys():
				var kind: String = String(kind_var)
				if not (kind in ["rotate", "translate", "scale"]):
					return "動畫 %s：不認得的時間軸 %s" % [aname, kind]
				var keys: Array = _sorted_keys(kinds[kind_var])
				if keys.is_empty():
					continue
				dur = maxf(dur, float(keys[keys.size() - 1][0]))
				tls.append({"kind": kind, "bone": int(bone_index[bn]), "n": 1 if kind == "rotate" else 2, "keys": keys})
		var aik: Dictionary = a.get("ik", {}) if a.get("ik") is Dictionary else {}
		for ikn_var in aik.keys():
			var ikn: String = String(ikn_var)
			if not ik_index.has(ikn):
				return "動畫 %s：沒有 IK %s" % [aname, ikn]
			var keys: Array = _sorted_keys(aik[ikn_var])
			if keys.is_empty():
				continue
			dur = maxf(dur, float(keys[keys.size() - 1][0]))
			tls.append({"kind": "ik", "ik": int(ik_index[ikn]), "keys": keys})
		var aslots: Dictionary = a.get("slots", {}) if a.get("slots") is Dictionary else {}
		for sn_var in aslots.keys():
			var sn: String = String(sn_var)
			if not slot_index.has(sn):
				return "動畫 %s：沒有部件 %s" % [aname, sn]
			var si: int = int(slot_index[sn])
			var skinds: Dictionary = aslots[sn_var]
			for kind_var in skinds.keys():
				var kind: String = String(kind_var)
				var keys: Array = _sorted_keys(skinds[kind_var])
				if kind == "attachment":
					for k_var in keys:
						var k: Array = k_var
						var v: Variant = k[1] if k.size() > 1 else null
						if v is String and not (slot_images[si] as Dictionary).has(v):
							return "動畫 %s：部件 %s 沒有替換圖片 %s" % [aname, sn, String(v)]
					if keys.is_empty():
						continue
					dur = maxf(dur, float(keys[keys.size() - 1][0]))
					tls.append({"kind": "attachment", "slot": si, "keys": keys})
					continue
				if kind != "deform":
					return "動畫 %s：不認得的部件時間軸 %s" % [aname, kind]
				var mesh: Dictionary = slots[si]["mesh"]
				if mesh.is_empty():
					return "動畫 %s：部件 %s 沒有網格，不能做網格變形" % [aname, sn]
				var nv: int = (mesh["verts"] as PackedFloat64Array).size()
				var dkeys: Array = []
				for k_var in keys:
					var k: Array = k_var
					var offs: Array = k[1]
					if offs.size() != nv:
						return "動畫 %s：部件 %s 的網格變形頂點數不符" % [aname, sn]
					dkeys.append([float(k[0]), PackedFloat64Array(offs), k[2] if k.size() > 2 else null])
				if dkeys.is_empty():
					continue
				dur = maxf(dur, float(dkeys[dkeys.size() - 1][0]))
				tls.append({"kind": "deform", "slot": si, "keys": dkeys})
		var evs: Array = []
		for e_var in a.get("events", []):
			var e: Array = e_var
			var en: String = String(e[1])
			if not raw_events.has(en):
				return "動畫 %s：沒有事件 %s" % [aname, en]
			evs.append({"time": float(e[0]), "name": en, "values": e[2] if e.size() > 2 and e[2] is Dictionary else {}})
		evs.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return float(p["time"]) < float(q["time"]))
		if not evs.is_empty():
			dur = maxf(dur, float(evs[evs.size() - 1]["time"]))
		animations[aname] = {"name": aname, "duration": dur, "timelines": tls, "events": evs}

	# 原始姿勢（含 IK），蒙皮用
	setup_world = world_matrices(pose_at({}, 0.0))
	inv_bind = []
	for m_var in setup_world:
		inv_bind.append(_inv(m_var))
	return ""


func _num(c: Dictionary, key: String, fallback: float) -> float:
	return fallback if c.get(key) == null else float(c[key])


func _sorted_keys(raw: Variant) -> Array:
	var keys: Array = (raw as Array).duplicate() if raw is Array else []
	keys.sort_custom(func(p: Array, q: Array) -> bool: return float(p[0]) < float(q[0]))
	return keys


func _build_mesh(md: Dictionary, r: Rect2) -> Variant:
	var v: Array = md.get("vertices", [])
	var n: int = v.size() >> 1
	var verts := PackedFloat64Array()
	verts.resize(v.size())
	var uvs := PackedVector2Array()
	uvs.resize(n)
	for i in range(n):
		var vx: float = float(v[2 * i])
		var vy: float = float(v[2 * i + 1])
		verts[2 * i] = vx
		verts[2 * i + 1] = vy
		uvs[i] = Vector2((r.position.x + r.size.x * 0.5 + vx) / tex_size.x, (r.position.y + r.size.y * 0.5 - vy) / tex_size.y)
	var raw_tris: Array = md.get("triangles", [])
	if raw_tris.size() % 3 != 0:
		return "三角形數量錯誤"
	var tris := PackedInt32Array()
	for t_var in raw_tris:
		var ti: int = int(t_var)
		if ti < 0 or ti >= n:
			return "三角形索引超出範圍"
		tris.append(ti)
	var weights: Array = []
	if md.get("weights") is Array:
		var rw: Array = md["weights"]
		if rw.size() != n:
			return "每個頂點需要一組權重"
		for list_var in rw:
			var lst: Array = []
			for pair_var in list_var:
				var pair: Array = pair_var
				var bn: String = String(pair[0])
				if not bone_index.has(bn):
					return "權重用到不存在的骨頭 " + bn
				lst.append([int(bone_index[bn]), float(pair[1])])
			weights.append(lst)
	return {"verts": verts, "uvs": uvs, "tris": tris, "weights": weights}


# 放在部件 si 上的圖片；沒有自己的網格時沿用部件的網格（依圖片大小拉伸）
func _make_att(si: int, a_var: Variant, regions: Dictionary, raw_slots: Array) -> Variant:
	if not (a_var is Dictionary):
		return "格式錯誤"
	var a: Dictionary = a_var
	var base: Dictionary = slots[si]
	var r: Variant = _region(regions, String(a.get("region", "")))
	if r == null:
		return "圖集裡沒有 " + String(a.get("region", ""))
	var rr: Rect2 = r
	var mesh: Dictionary = {}
	if a.get("mesh") is Dictionary:
		var m: Variant = _build_mesh(a["mesh"], rr)
		if m is String:
			return m
		mesh = m
	elif (raw_slots[si] as Dictionary).get("mesh") is Dictionary:
		var md: Dictionary = raw_slots[si]["mesh"]
		var br: Rect2 = base["region"]
		var kx: float = rr.size.x / br.size.x
		var ky: float = rr.size.y / br.size.y
		var src_v: Array = md.get("vertices", [])
		var sv: Array = []
		for k in range(src_v.size()):
			sv.append(float(src_v[k]) * (ky if k % 2 == 1 else kx))
		var m2: Variant = _build_mesh({"vertices": sv, "triangles": md.get("triangles", []), "weights": md.get("weights")}, rr)
		if m2 is String:
			return m2
		mesh = m2
	return {
		"name": String(base["name"]), "bone": int(base["bone"]), "region": rr,
		"x": float(base["x"]) if a.get("x") == null else float(a["x"]),
		"y": float(base["y"]) if a.get("y") == null else float(a["y"]),
		"hidden": false, "mesh": mesh,
	}


# ==============================================================================
# 計算（對應 JS 的同名函式）
# ==============================================================================
func _bezier_ease(c: Array, u: float) -> float:
	if u <= 0.0:
		return 0.0
	if u >= 1.0:
		return 1.0
	var x1: float = float(c[0])
	var y1: float = float(c[1])
	var x2: float = float(c[2])
	var y2: float = float(c[3])
	var lo: float = 0.0
	var hi: float = 1.0
	var s: float = u
	for _i in range(40):
		s = (lo + hi) * 0.5
		var bx: float = 3.0 * (1.0 - s) * (1.0 - s) * s * x1 + 3.0 * (1.0 - s) * s * s * x2 + s * s * s
		if bx < u:
			lo = s
		else:
			hi = s
	s = (lo + hi) * 0.5
	return 3.0 * (1.0 - s) * (1.0 - s) * s * y1 + 3.0 * (1.0 - s) * s * s * y2 + s * s * s


func _ease_u(ease_v: Variant, u: float) -> float:
	if ease_v == null:
		return u
	if ease_v is String:
		var es: String = ease_v
		if es == "linear" or es.is_empty():
			return u
		if es == "stepped":
			return 0.0
		if not eases.has(es):
			push_warning("[Rig2DPlayer] 不認得的緩動 " + es)
			return u
		return _bezier_ease(eases[es], u)
	if ease_v is Array:
		return _bezier_ease(ease_v, u)
	return u


# keys: [[t, v1, (v2), ease], ...]；n = 每格的數值個數
func _sample(keys: Array, n: int, t: float) -> PackedFloat64Array:
	var out := PackedFloat64Array()
	out.resize(n)
	var first: Array = keys[0]
	var last: Array = keys[keys.size() - 1]
	if t <= float(first[0]):
		for k in range(n):
			out[k] = float(first[1 + k])
		return out
	if t >= float(last[0]):
		for k in range(n):
			out[k] = float(last[1 + k])
		return out
	var i: int = 0
	while float(keys[i + 1][0]) <= t:
		i += 1
	var a: Array = keys[i]
	var b: Array = keys[i + 1]
	var ease_v: Variant = b[1 + n] if b.size() > 1 + n else null
	var u: float = _ease_u(ease_v, (t - float(a[0])) / (float(b[0]) - float(a[0])))
	for k in range(n):
		var av: float = float(a[1 + k])
		out[k] = av + (float(b[1 + k]) - av) * u
	return out


# 2x3 仿射矩陣 [a, b, c, d, tx, ty]：x' = a x + c y + tx, y' = b x + d y + ty
func _local(x: float, y: float, rot_deg: float, sx: float, sy: float) -> PackedFloat64Array:
	var cs: float = cos(rot_deg * DEG)
	var sn: float = sin(rot_deg * DEG)
	return PackedFloat64Array([cs * sx, sn * sx, -sn * sy, cs * sy, x, y])


func _inv(m: PackedFloat64Array) -> PackedFloat64Array:
	var det: float = m[0] * m[3] - m[1] * m[2]
	return PackedFloat64Array([m[3] / det, -m[1] / det, -m[2] / det, m[0] / det,
		(m[2] * m[5] - m[3] * m[4]) / det, (m[1] * m[4] - m[0] * m[5]) / det])


func _mul(p: PackedFloat64Array, m: PackedFloat64Array) -> PackedFloat64Array:
	return PackedFloat64Array([
		p[0] * m[0] + p[2] * m[1], p[1] * m[0] + p[3] * m[1],
		p[0] * m[2] + p[2] * m[3], p[1] * m[2] + p[3] * m[3],
		p[0] * m[4] + p[2] * m[5] + p[4], p[1] * m[4] + p[3] * m[5] + p[5]])


## 每根骨頭的局部姿勢 [x, y, rotation, scaleX, scaleY]；anim 為空 Dictionary 時回傳原始姿勢。
func pose_at(anim: Dictionary, t: float) -> Dictionary:
	var p: Array = []
	for b_var in bones:
		var b: Dictionary = b_var
		p.append(PackedFloat64Array([b["x"], b["y"], b["rotation"], b["scale_x"], b["scale_y"]]))
	var ikst: Array = []
	for c_var in ik_list:
		var c: Dictionary = c_var
		ikst.append(PackedFloat64Array([c["mix"], c["bend"]]))
	var pose: Dictionary = {"p": p, "ik": ikst}
	if anim.is_empty():
		return pose
	for tl_var in anim["timelines"]:
		var tl: Dictionary = tl_var
		var kind: String = tl["kind"]
		if kind == "deform" or kind == "attachment":
			continue
		var keys: Array = tl["keys"]
		if kind == "ik":
			var i: int = 0
			while i + 1 < keys.size() and float(keys[i + 1][0]) <= t:
				i += 1
			var bend_raw: float = float(keys[i][2]) if (keys[i] as Array).size() > 2 else 1.0
			ikst[int(tl["ik"])] = PackedFloat64Array([_sample(keys, 2, t)[0], -1.0 if bend_raw < 0.0 else 1.0])
			continue
		var v: PackedFloat64Array = _sample(keys, int(tl["n"]), t)
		var bi: int = int(tl["bone"])
		var q: PackedFloat64Array = p[bi]
		var b: Dictionary = bones[bi]
		if kind == "rotate":
			q[2] = float(b["rotation"]) + v[0]
		elif kind == "translate":
			q[0] = float(b["x"]) + v[0]
			q[1] = float(b["y"]) + v[1]
		else:
			q[3] = float(b["scale_x"]) * v[0]
			q[4] = float(b["scale_y"]) * v[1]
		p[bi] = q
	return pose


func blend_pose(a: Dictionary, b: Dictionary, w: float) -> Dictionary:
	var ap: Array = a["p"]
	var bp: Array = b["p"]
	var out_p: Array = []
	for i in range(ap.size()):
		var x: PackedFloat64Array = ap[i]
		var y: PackedFloat64Array = bp[i]
		var o := PackedFloat64Array()
		o.resize(x.size())
		for k in range(x.size()):
			o[k] = x[k] + (y[k] - x[k]) * w
		out_p.append(o)
	var aik: Array = a.get("ik", [])
	var bik: Array = b.get("ik", [])
	var out_ik: Array = []
	for i in range(bik.size()):
		var v: PackedFloat64Array = bik[i]
		if i < aik.size():
			var u: PackedFloat64Array = aik[i]
			out_ik.append(PackedFloat64Array([u[0] + (v[0] - u[0]) * w, v[1]]))
		else:
			out_ik.append(v)
	return {"p": out_p, "ik": out_ik}


func fk(pose_p: Array) -> Array:
	var w: Array = []
	w.resize(bones.size())
	for i in range(bones.size()):
		var q: PackedFloat64Array = pose_p[i]
		var m: PackedFloat64Array = _local(q[0], q[1], q[2], q[3], q[4])
		var par: int = int(bones[i]["parent"])
		w[i] = m if par < 0 else _mul(w[par], m)
	return w


func _wrap(a: float) -> float:
	a = fmod(a, 360.0)
	if a > 180.0:
		return a - 360.0
	if a < -180.0:
		return a + 360.0
	return a


func _x_angle(m: PackedFloat64Array) -> float:
	return atan2(m[1], m[0]) / DEG


# 讓骨頭 bi 的世界 x 軸轉 d 度
func _turn(pose_p: Array, w: Array, bi: int, d: float) -> void:
	var par: int = int(bones[bi]["parent"])
	var flip: bool = false
	if par >= 0:
		var m: PackedFloat64Array = w[par]
		flip = m[0] * m[3] - m[1] * m[2] < 0.0
	var q: PackedFloat64Array = pose_p[bi]
	q[2] += -d if flip else d
	pose_p[bi] = q


## 世界矩陣（套用 IK）。不會改動傳入的 pose。
func world_matrices(pose: Dictionary) -> Array:
	var src_p: Array = pose["p"]
	var w: Array = fk(src_p)
	if ik_list.is_empty():
		return w
	var st: Array = pose.get("ik", [])
	if st.size() != ik_list.size():
		st = []
		for c_var in ik_list:
			st.append(PackedFloat64Array([c_var["mix"], c_var["bend"]]))
	var pp: Array = []
	for q_var in src_p:
		pp.append((q_var as PackedFloat64Array).duplicate())
	for k in range(ik_list.size()):
		var c: Dictionary = ik_list[k]
		var ikv: PackedFloat64Array = st[k]
		var ikmix: float = ikv[0]
		var bend: float = ikv[1]
		if not (ikmix > 0.0):
			continue
		var tm: PackedFloat64Array = w[int(c["target"])]
		var tx: float = tm[4]
		var ty: float = tm[5]
		var chain: Array = c["bones"]
		if chain.size() == 1:
			var bi: int = int(chain[0])
			for it in range(2):
				var B: PackedFloat64Array = w[bi]
				if Vector2(tx - B[4], ty - B[5]).length() < 1e-6:
					break
				var f1: float = 1.0 if it > 0 else ikmix
				var f2: float = (1.0 if ikmix >= 1.0 else 0.0) if it > 0 else 1.0
				_turn(pp, w, bi, _wrap(atan2(ty - B[5], tx - B[4]) / DEG - _x_angle(B)) * f1 * f2)
				w = fk(pp)
			continue
		var ai: int = int(chain[0])
		var bi2: int = int(chain[1])
		var A: PackedFloat64Array = w[ai]
		var Bm: PackedFloat64Array = w[bi2]
		var l1: float = Vector2(Bm[4] - A[4], Bm[5] - A[5]).length()
		var l2: float = float(bones[bi2]["length"]) * Vector2(Bm[0], Bm[1]).length()
		var dd: float = Vector2(tx - A[4], ty - A[5]).length()
		if l1 < 1e-6 or dd < 1e-6:
			continue
		dd = minf(maxf(dd, absf(l1 - l2) + 1e-6), l1 + l2 - 1e-6)
		var cos_a: float = clampf((l1 * l1 + dd * dd - l2 * l2) / (2.0 * l1 * dd), -1.0, 1.0)
		var dir: float = atan2(ty - A[5], tx - A[4]) / DEG - bend * acos(cos_a) / DEG
		_turn(pp, w, ai, _wrap(dir - atan2(Bm[5] - A[5], Bm[4] - A[4]) / DEG) * ikmix)
		w = fk(pp)
		if l2 > 0.0:
			var B2: PackedFloat64Array = w[bi2]
			_turn(pp, w, bi2, _wrap(atan2(ty - B2[5], tx - B2[4]) / DEG - _x_angle(B2)) * ikmix)
			w = fk(pp)
	return w


## 推進物理 dt 秒（會改動 pose 的旋轉），回傳最終姿勢的世界矩陣。
func step_physics(pose: Dictionary, dt: float) -> Array:
	var w: Array = world_matrices(pose)
	if physics_list.is_empty():
		return w
	var pp: Array = pose["p"]
	var steps: int = mini(12, maxi(1, ceili(dt / (1.0 / 120.0))))
	var h: float = dt / float(steps)
	for c_var in physics_list:
		var c: Dictionary = c_var
		var bi: int = int(c["bone"])
		var B: PackedFloat64Array = w[bi]
		var blen: float = float(bones[bi]["length"])
		var L: float = blen if blen != 0.0 else 50.0
		var qx: float = B[4] + L * B[0]
		var qy: float = B[5] + L * B[1]
		var cname: String = c["name"]
		var s: Dictionary = phys_state.get(cname, {})
		if s.is_empty() or Vector2(qx - float(s["qx"]), qy - float(s["qy"])).length() > 1e4:
			s = {"px": qx, "py": qy, "vx": 0.0, "vy": 0.0, "qx": qx, "qy": qy}
		var px: float = float(s["px"]) + (qx - float(s["qx"])) * (1.0 - float(c["inertia"]))
		var py: float = float(s["py"]) + (qy - float(s["qy"])) * (1.0 - float(c["inertia"]))
		var vx: float = float(s["vx"])
		var vy: float = float(s["vy"])
		for _i in range(steps):
			var ex: float = qx - px
			var ey: float = qy - py
			vx += (float(c["strength"]) * ex / float(c["mass"]) + float(c["wind"])) * h
			vy += (float(c["strength"]) * ey / float(c["mass"]) - float(c["gravity"])) * h
			var keep: float = pow(1.0 - clampf(float(c["damping"]), 0.0, 0.999), h * 60.0)
			vx *= keep
			vy *= keep
			px += vx * h
			py += vy * h
		phys_state[cname] = {"px": px, "py": py, "vx": vx, "vy": vy, "qx": qx, "qy": qy}
		var d: float = _wrap(atan2(py - B[5], px - B[4]) / DEG - atan2(qy - B[5], qx - B[4]) / DEG)
		d = clampf(d, -float(c["limit"]), float(c["limit"])) * float(c["mix"])
		if absf(d) > 1e-6:
			_turn(pp, w, bi, d)
			w = world_matrices(pose)
	return w


## 每個部件的網格位移（沒有就是 null）。
func deform_at(anim: Dictionary, t: float) -> Array:
	var out: Array = []
	out.resize(slots.size())
	if anim.is_empty():
		return out
	for tl_var in anim["timelines"]:
		var tl: Dictionary = tl_var
		if String(tl["kind"]) != "deform":
			continue
		var k: Array = tl["keys"]
		var si: int = int(tl["slot"])
		if t <= float(k[0][0]):
			out[si] = (k[0][1] as PackedFloat64Array).duplicate()
			continue
		if t >= float(k[k.size() - 1][0]):
			out[si] = (k[k.size() - 1][1] as PackedFloat64Array).duplicate()
			continue
		var i: int = 0
		while float(k[i + 1][0]) <= t:
			i += 1
		var u: float = _ease_u(k[i + 1][2], (t - float(k[i][0])) / (float(k[i + 1][0]) - float(k[i][0])))
		var a: PackedFloat64Array = k[i][1]
		var b: PackedFloat64Array = k[i + 1][1]
		var o := PackedFloat64Array()
		o.resize(a.size())
		for j in range(a.size()):
			o[j] = a[j] + (b[j] - a[j]) * u
		out[si] = o
	return out


func blend_deform(a: Array, b: Array, w: float) -> Array:
	var out: Array = []
	out.resize(b.size())
	for i in range(b.size()):
		var s: Variant = a[i] if i < a.size() else null
		var d: Variant = b[i]
		if s == null and d == null:
			continue
		var n: int = (d as PackedFloat64Array).size() if d != null else (s as PackedFloat64Array).size()
		var o := PackedFloat64Array()
		o.resize(n)
		for j in range(n):
			var x: float = (s as PackedFloat64Array)[j] if s != null else 0.0
			var y: float = (d as PackedFloat64Array)[j] if d != null else 0.0
			o[j] = x + (y - x) * w
		out[i] = o
	return out


## 動畫在時間 t 的圖片切換（逐格），base = 預設或套用造型後的部件清單。
func attach_slots(base: Array, anim: Dictionary, t: float) -> Array:
	if anim.is_empty():
		return base
	var out: Array = []
	var changed: bool = false
	for tl_var in anim["timelines"]:
		var tl: Dictionary = tl_var
		if String(tl["kind"]) != "attachment":
			continue
		var k: Array = tl["keys"]
		if t < float(k[0][0]):
			continue
		var i: int = 0
		while i + 1 < k.size() and float(k[i + 1][0]) <= t:
			i += 1
		var key: Array = k[i]
		var v: Variant = key[1] if key.size() > 1 else null
		var si: int = int(tl["slot"])
		if not changed:
			out = base.duplicate()
			changed = true
		if v is bool and v == false:
			var hid: Dictionary = (base[si] as Dictionary).duplicate()
			hid["hidden"] = true
			out[si] = hid
		elif v == null:
			out[si] = base[si]
		else:
			out[si] = slot_images[si][String(v)]
	return out if changed else base


## 網格部件頂點的骨架空間座標（y 向上）。
func mesh_world(slot: Dictionary, w: Array, offsets: Variant) -> PackedFloat64Array:
	var m: Dictionary = slot["mesh"]
	var verts: PackedFloat64Array = m["verts"]
	var offs: PackedFloat64Array = PackedFloat64Array()
	var use_offs: bool = offsets != null and (offsets as PackedFloat64Array).size() == verts.size()
	if use_offs:
		offs = offsets
	var n: int = verts.size() >> 1
	var out := PackedFloat64Array()
	out.resize(n * 2)
	var bi: int = int(slot["bone"])
	var B: PackedFloat64Array = w[bi]
	var S: PackedFloat64Array = setup_world[bi]
	var weights: Array = m["weights"]
	var skin_cache: Dictionary = {}
	var sx: float = float(slot["x"])
	var sy: float = float(slot["y"])
	for i in range(n):
		var lx: float = sx + verts[2 * i] + (offs[2 * i] if use_offs else 0.0)
		var ly: float = sy + verts[2 * i + 1] + (offs[2 * i + 1] if use_offs else 0.0)
		if weights.is_empty() or (weights[i] as Array).is_empty():
			out[2 * i] = B[0] * lx + B[2] * ly + B[4]
			out[2 * i + 1] = B[1] * lx + B[3] * ly + B[5]
			continue
		var px: float = S[0] * lx + S[2] * ly + S[4]
		var py: float = S[1] * lx + S[3] * ly + S[5]
		var x: float = 0.0
		var y: float = 0.0
		for pair_var in weights[i]:
			var pair: Array = pair_var
			var wb: int = int(pair[0])
			var ww: float = float(pair[1])
			var M: PackedFloat64Array
			if skin_cache.has(wb):
				M = skin_cache[wb]
			else:
				M = _mul(w[wb], inv_bind[wb])
				skin_cache[wb] = M
			x += ww * (M[0] * px + M[2] * py + M[4])
			y += ww * (M[1] * px + M[3] * py + M[5])
		out[2 * i] = x
		out[2 * i + 1] = y
	return out


# ==============================================================================
# 播放（對應 JS 的 Actor）
# ==============================================================================
func _reset_actor() -> void:
	current = {}
	anim_time = 0.0
	last_time = 0.0
	next_anim = ""
	from_pose = {}
	from_deform = []
	mix = 0.0
	mix_time = 0.0
	phys_state = {}
	skin_slots = []
	world = world_matrices(pose_at({}, 0.0))
	deform = deform_at({}, 0.0)
	draw_slots = []


func has_animation(anim_name: String) -> bool:
	return animations.has(anim_name)


func animation_names() -> Array:
	return animations.keys()


func skin_names() -> Array:
	return skins.keys()


## 播放動畫。then_anim 非空時為單次播放，結束後以 then_mix 過渡接回 then_anim（循環）。
func play(anim_name: String, loop: bool = true, mix_dur: float = 0.08, then_anim: String = "", then_mix: float = 0.08) -> void:
	if not _loaded or not animations.has(anim_name):
		return
	var had_current: bool = not current.is_empty()
	from_pose = current_pose() if had_current else {}
	from_deform = current_deform() if had_current else []
	mix = mix_dur if had_current else 0.0
	mix_time = 0.0
	current = animations[anim_name]
	anim_time = 0.0
	last_time = -1e-6
	looping = loop and then_anim.is_empty()
	next_anim = then_anim if animations.has(then_anim) else ""
	next_mix = then_mix
	# 與 JS 版相同：play 本身不推進物理，只更新姿勢與顯示的圖片（物理在下一次 update 才計算）
	world = world_matrices(current_pose())
	deform = current_deform()
	draw_slots = attach_slots(_base_slots(), current, _anim_t())
	queue_redraw()


## 舊 Spine 播放器相容：切換動畫。
func set_animation(anim_name: String, loop: bool = true, mix_dur: float = 0.08) -> void:
	play(anim_name, loop, mix_dur)


## 舊 Spine 播放器相容：目前動畫（單次）播完後接這個動畫。
func queue_animation(anim_name: String, loop: bool = true, mix_dur: float = 0.14) -> void:
	if not animations.has(anim_name):
		return
	next_anim = anim_name
	next_mix = mix_dur
	if not loop:
		push_warning("[Rig2DPlayer] queue_animation 排隊的動畫一律循環播放")


## 舊 Spine 播放器相容：播一次 anim_name，再以 mix_out 過渡回 return_anim。
func play_oneshot(anim_name: String, return_anim: String = "idle", mix_in: float = 0.06, mix_out: float = 0.14) -> void:
	play(anim_name, false, mix_in, return_anim, mix_out)


## 套用一個或多個造型（後面的優先）；null 或空陣列 = 預設造型。
func set_skin(names: Variant) -> void:
	var lst: Array = []
	if names is String:
		lst = [names]
	elif names is Array:
		lst = names
	if lst.is_empty():
		skin_slots = []
	else:
		skin_slots = slots.duplicate()
		for n_var in lst:
			var n: String = String(n_var)
			if not skins.has(n):
				push_error("[Rig2DPlayer] 沒有造型 " + n)
				continue
			var smap: Dictionary = skins[n]
			for si_var in smap.keys():
				skin_slots[int(si_var)] = smap[si_var]
	draw_slots = []
	queue_redraw()


func reset_physics() -> void:
	phys_state = {}


func _anim_t() -> float:
	var dur: float = float(current["duration"])
	if looping and dur > 0.0:
		return fposmod(anim_time, dur)
	return minf(anim_time, dur)


func current_pose() -> Dictionary:
	if current.is_empty():
		return pose_at({}, 0.0)
	var pose: Dictionary = pose_at(current, _anim_t())
	if not from_pose.is_empty() and mix_time < mix:
		pose = blend_pose(from_pose, pose, mix_time / mix)
	return pose


func current_deform() -> Array:
	if current.is_empty():
		return deform_at({}, 0.0)
	var dfm: Array = deform_at(current, _anim_t())
	if not from_deform.is_empty() and mix_time < mix:
		dfm = blend_deform(from_deform, dfm, mix_time / mix)
	return dfm


func _solve(pose: Dictionary, dt: float) -> Array:
	if physics_enabled and not physics_list.is_empty():
		return step_physics(pose, dt)
	return world_matrices(pose)


func _base_slots() -> Array:
	return skin_slots if not skin_slots.is_empty() else slots


func _refresh(dt: float) -> void:
	world = _solve(current_pose(), dt)
	deform = current_deform()
	draw_slots = attach_slots(_base_slots(), current, _anim_t()) if not current.is_empty() else []


func update(dt: float) -> void:
	if not _loaded:
		return
	if paused or current.is_empty():
		world = _solve(current_pose(), 0.0 if paused else dt * speed)
		deform = current_deform()
		return
	dt *= speed
	var r0: float = last_time
	anim_time += dt
	mix_time += dt
	_fire_events(current, r0, anim_time)
	last_time = anim_time
	if not looping and anim_time >= float(current["duration"]):
		var ended: String = String(current["name"])
		if not next_anim.is_empty():
			var na: String = next_anim
			var nm: float = next_mix
			anim_time = float(current["duration"])
			play(na, true, nm)
		animation_finished.emit(ended)
	_refresh(dt)


func _fire_events(anim: Dictionary, r0: float, r1: float) -> void:
	var evs: Array = anim["events"]
	if evs.is_empty():
		return
	var dur: float = float(anim["duration"])
	var defs: Dictionary = data.get("events", {}) if data.get("events") is Dictionary else {}
	var hits: Array = []
	if looping and dur > 0.0:
		var k: int = floori(maxf(r0, 0.0) / dur)
		while float(k) * dur <= r1:
			for e_var in evs:
				var e: Dictionary = e_var
				var et: float = float(e["time"]) + float(k) * dur
				if et > r0 and et <= r1:
					hits.append(e)
			k += 1
	else:
		for e_var in evs:
			var e: Dictionary = e_var
			var et: float = float(e["time"])
			if et > r0 and et <= r1:
				hits.append(e)
	for e_var in hits:
		var e: Dictionary = e_var
		var out: Dictionary = {"int": 0, "float": 0.0, "string": ""}
		var dv: Dictionary = defs.get(String(e["name"]), {}) if defs.get(String(e["name"])) is Dictionary else {}
		out.merge(dv, true)
		out.merge(e["values"], true)
		out["name"] = e["name"]
		out["time"] = e["time"]
		out["animation"] = anim["name"]
		rig_event.emit(out)


func _process(delta: float) -> void:
	if not _loaded:
		return
	update(delta)
	if visible:
		queue_redraw()


# ==============================================================================
# 繪製
# ==============================================================================
func _fit() -> Vector3:
	var fs: float = minf(size.x / rig_size.x, size.y / rig_size.y)
	return Vector3(fs, size.x * 0.5, (size.y + rig_size.y * fs) * 0.5)


func _draw() -> void:
	if not _loaded or texture == null or size.x <= 1.0 or size.y <= 1.0:
		return
	var f: Vector3 = _fit()
	var sc: float = f.x
	var ox: float = f.y
	var oy: float = f.z
	var list: Array = draw_slots if not draw_slots.is_empty() else _base_slots()
	for si in range(list.size()):
		var s: Dictionary = list[si]
		if bool(s["hidden"]):
			continue
		var mesh: Dictionary = s["mesh"]
		if not mesh.is_empty():
			draw_set_transform_matrix(Transform2D.IDENTITY)
			var v: PackedFloat64Array = mesh_world(s, world, deform[si] if si < deform.size() else null)
			var n: int = v.size() >> 1
			var pts := PackedVector2Array()
			pts.resize(n)
			for i in range(n):
				pts[i] = Vector2(ox + sc * v[2 * i], oy - sc * v[2 * i + 1])
			var cols := PackedColorArray()
			cols.resize(n)
			cols.fill(Color.WHITE)
			RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), mesh["tris"], pts, cols,
				mesh["uvs"], PackedInt32Array(), PackedFloat32Array(), texture.get_rid())
			continue
		var m: PackedFloat64Array = world[int(s["bone"])]
		var r: Rect2 = s["region"]
		# y 向上的骨架空間 → y 向下的畫面：繞原點翻轉 y
		var xf := Transform2D(Vector2(sc * m[0], -sc * m[1]), Vector2(sc * m[2], -sc * m[3]), Vector2(ox + sc * m[4], oy - sc * m[5]))
		var att := Transform2D(Vector2(1, 0), Vector2(0, -1), Vector2(float(s["x"]), float(s["y"])))
		draw_set_transform_matrix(xf * att)
		draw_texture_rect_region(texture, Rect2(-r.size.x * 0.5, -r.size.y * 0.5, r.size.x, r.size.y), r)
	draw_set_transform_matrix(Transform2D.IDENTITY)


## 目前姿勢的外框（Control 內的座標），可用來判斷點擊。
func get_bounds() -> Rect2:
	if not _loaded:
		return Rect2()
	var f: Vector3 = _fit()
	var list: Array = draw_slots if not draw_slots.is_empty() else _base_slots()
	var x0: float = INF
	var y0: float = INF
	var x1: float = -INF
	var y1: float = -INF
	for si in range(list.size()):
		var s: Dictionary = list[si]
		if bool(s["hidden"]):
			continue
		var pts: Array = []
		var mesh: Dictionary = s["mesh"]
		if not mesh.is_empty():
			var v: PackedFloat64Array = mesh_world(s, world, deform[si] if si < deform.size() else null)
			for i in range(v.size() >> 1):
				pts.append(Vector2(v[2 * i], v[2 * i + 1]))
		else:
			var m: PackedFloat64Array = world[int(s["bone"])]
			var r: Rect2 = s["region"]
			var hw: float = r.size.x * 0.5
			var hh: float = r.size.y * 0.5
			for c in [Vector2(-hw, -hh), Vector2(hw, -hh), Vector2(hw, hh), Vector2(-hw, hh)]:
				var x: float = float(s["x"]) + c.x
				var y: float = float(s["y"]) + c.y
				pts.append(Vector2(m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]))
		for p_var in pts:
			var p: Vector2 = p_var
			x0 = minf(x0, p.x)
			x1 = maxf(x1, p.x)
			y0 = minf(y0, p.y)
			y1 = maxf(y1, p.y)
	if x0 == INF:
		return Rect2()
	return Rect2(f.y + f.x * x0, f.z - f.x * y1, f.x * (x1 - x0), f.x * (y1 - y0))
