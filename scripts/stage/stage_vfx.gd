extends Node3D
class_name StageVfx

## 3D 像素火花粒子與地面衝擊波圈 — 自 akiba_stage_01.gd 拆出。

var vfx_particles: Array[Dictionary] = []
var vfx_rings: Array[Dictionary] = []


func spawn_sparks(origin: Vector3, base_vel: Vector3, count: int, col: Color) -> void:
	var bm := BoxMesh.new(); bm.size = Vector3(0.11, 0.11, 0.11)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = col
	for _i in range(count):
		var mi := MeshInstance3D.new()
		mi.mesh = bm; mi.material_override = mat
		mi.position = origin + Vector3(randf_range(-0.2, 0.2), randf_range(-0.2, 0.2), randf_range(-0.15, 0.15))
		add_child(mi)
		vfx_particles.append({
			"node": mi,
			"vel": base_vel * randf_range(0.4, 1.3) + Vector3(randf_range(-2.8, 2.8), randf_range(-0.8, 3.2), randf_range(-1.8, 1.8)),
			"t": 0.0, "life": randf_range(0.22, 0.45),
		})


func spawn_ring(pos: Vector3, r0: float, r1: float, life: float, col: Color) -> void:
	var mi := StageWorld.make_ground_ring(1.0, col)
	mi.position = pos
	mi.scale = Vector3(r0, 0.15, r0 * 0.7)
	add_child(mi)
	vfx_rings.append({"node": mi, "r0": r0, "r1": r1, "t": 0.0, "life": life, "col": col})


func update_vfx(delta: float) -> void:
	for i in range(vfx_particles.size() - 1, -1, -1):
		var p := vfx_particles[i]
		p["t"] += delta
		var n: Node3D = p["node"]
		if p["t"] >= p["life"]:
			n.queue_free(); vfx_particles.remove_at(i); continue
		p["vel"].y -= 14.0 * delta
		n.position += p["vel"] * delta
		if n.position.y < 0.05:
			n.position.y = 0.05
			p["vel"].y = absf(p["vel"].y) * 0.42
		var s := maxf(0.1, 1.0 - p["t"] / p["life"])
		n.scale = Vector3(s, s, s)

	for i in range(vfx_rings.size() - 1, -1, -1):
		var r := vfx_rings[i]
		r["t"] += delta
		var n: MeshInstance3D = r["node"]
		if r["t"] >= r["life"]:
			n.queue_free(); vfx_rings.remove_at(i); continue
		var u: float = float(r["t"]) / float(r["life"])
		var rad: float = lerpf(float(r["r0"]), float(r["r1"]), 1.0 - pow(1.0 - u, 2.2))
		n.scale = Vector3(rad, 0.15, rad * 0.7)
		var mat: StandardMaterial3D = n.material_override
		var c: Color = r["col"]
		mat.albedo_color = Color(c.r, c.g, c.b, (1.0 - u) * 0.85)
