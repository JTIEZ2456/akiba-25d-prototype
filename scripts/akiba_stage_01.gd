extends Node3D

## Akihabara Stage 1 — 2.5D/3D Hybrid Side-Scrolling Action Combat Prototype (Godot 4.7.2)
## Architecture:
##   - True 3D World (Node3D + CharacterBody3D + Perspective Camera3D + Real 3D Props) so future 3D bosses,
##     destructible 3D props, and 3D VFX plug straight in natively.
##   - Crisp Pixel-Art Characters (Sprite3D, NEAREST filter, 2-direction Left/Right) using Fina (巨斧兔女 v19)
##     as the playable combat sprite across all 3 swappable character slots (OL / JK / 陰沉妹).
##   - Separate Toggleable Multi-Layer Akihabara Pixel Background:
##       [1] Blue Sky (藍天) -> [2] Drifting Clouds (雲朵) -> [3] High-Rise Towers (高樓)
##       -> [4] 2-3F Akihabara Shops (建物 2-3F) -> [5] Real 3D Street Props (自動販賣機/路燈/護欄/前景柱)
##       [6] Toggle 3D Perspective <-> Orthographic Camera

const Roster = preload("res://scripts/character_roster.gd")

const FINA_DIR := "res://assets/sprites/fina/"
const OL_DIR   := "res://assets/sprites/ol_43head/"
const BG_DIR   := "res://assets/bg/"
const TEX_DIR  := "res://assets/textures_3d/"

const FINA_FRAME_PX := 200
const FINA_FOOT_OFFSET_PX := 56.0
const OL_FRAME_PX := 240
const OL_FOOT_OFFSET_PX := 88.0  # floor y=208 - center y=120 -> heels flush at Y=0.0

const LANE_MIN_X := -14.0
const LANE_MAX_X :=  36.0
const LANE_MIN_Z :=  -2.1
const LANE_MAX_Z :=   2.8

const WALK_SPEED_X := 4.4
const RUN_SPEED_X  := 7.6
const WALK_SPEED_Z := 3.1
const RUN_SPEED_Z  := 4.8
const JUMP_VEL     := 7.4
const GRAVITY      := 21.0

# Exact 18-frame combat hitstop durations (Hit 1: 0..5 | Hit 2: 6..9 | Hit 3 Heavy Cleave: 10..17)
const COMBO_DURS := [
	0.090, 0.062, 0.130, 0.080, 0.075, 0.090,
	0.062, 0.130, 0.080, 0.090,
	0.100, 0.115, 0.058, 0.175, 0.105, 0.090, 0.100, 0.130
]

# Textures
var fina_sheets: Dictionary = {}
var ol_sheets: Dictionary = {}
var enemy_sheets: Dictionary = {}
var portrait_tex: Dictionary = {}

# Layer Roots (independently toggleable via keys 1..5!)
var layer_sky: Node3D
var layer_clouds: Node3D
var layer_highrise: Node3D
var layer_buildings: Node3D
var layer_props_3d: Node3D
var sky_sprite: Sprite3D
var cloud_nodes: Array[Dictionary] = []

# Camera & World
var camera: Camera3D
var cam_is_ortho: bool = false
var cam_x: float = 0.0
var cam_shake: float = 0.0
var hitstop_timer: float = 0.0

# Playable Hero (CharacterBody3D + Sprite3D)
var player_body: CharacterBody3D
var player_sprite: Sprite3D
var player_shadow: MeshInstance3D
var player_aura: MeshInstance3D
var facing: String = "right"
var anim_state: String = "armed_stay"
var anim_timer: float = 0.0
var cur_frame: int = 0
var ol_armed: bool = true
var player_vy: float = 0.0
var player_on_ground: bool = true

# 3-Character Party, Switch Assist, Excitement & Fever Buff
var party: Array[Dictionary] = []
var active_idx: int = 0
var switch_cd: float = 0.0
var fever_timer: float = 0.0

# 3-Hit Combo State
var atk_active: bool = false
var atk_stage: int = 0
var atk_queued: bool = false
var atk_frame_timer: float = 0.0
var last_atk_hit_frame: int = -1

# Enemies, Projectiles, 3D VFX & Floating Popups
var enemies: Array[Dictionary] = []
var projectiles: Array[Dictionary] = []
var vfx_particles: Array[Dictionary] = []
var vfx_rings: Array[Dictionary] = []
var popups: Array[Dictionary] = []

# HUD Nodes
var hud_layer: CanvasLayer
var hud_portrait_bg: Panel
var hud_portrait: TextureRect
var hud_bottom_panel: PanelContainer
var hud_right_panel: PanelContainer
var hud_name_lbl: Label
var hud_hp_bar: ProgressBar
var hud_hp_val_lbl: Label
var hud_ex_bar: ProgressBar
var hud_ex_val_lbl: Label
var hud_status_lbl: Label
var hud_party_lbl: Label
var hud_debug_lbl: Label
var hud_fever_banner: Label
var popup_root: Control


func _load_tex(res_path: String) -> Texture2D:
	var abs_p := ProjectSettings.globalize_path(res_path)
	var img := Image.new()
	if img.load(abs_p) != OK:
		push_error("Failed to load image: " + abs_p)
		return null
	return ImageTexture.create_from_image(img)


func _ready() -> void:
	party = Roster.create_default_party()
	_load_all_assets()
	_setup_environment_and_camera()
	_build_akiba_layered_world()
	_build_player()
	_spawn_stage_enemies()
	_build_hud()
	_update_hud()
	print("[Akiba25D] Prototype Ready! 2.5D/3D Hybrid Street + OL 4.3-Head 16f (STAY v15 / RUN v21) + 3-Char Tag Switch.")


func _load_all_assets() -> void:
	for k in [
		"armed_stay_right", "armed_stay_left",
		"armed_move_right", "armed_move_left",
		"armed_run_right", "armed_run_left",
		"atk_combo_right", "atk_combo_left",
	]:
		fina_sheets[k] = _load_tex(FINA_DIR + k + "_200px.png")

	_reload_ol_sheets()


func _reload_ol_sheets() -> void:
	for ok in [
		"stay_armed_right", "stay_armed_left",
		"stay_unarmed_right", "stay_unarmed_left",
		"move_armed_right", "move_armed_left",
		"move_unarmed_right", "move_unarmed_left",
		"run_armed_right", "run_armed_left",
		"run_unarmed_right", "run_unarmed_left",
	]:
		ol_sheets[ok] = _load_tex(OL_DIR + "ol_" + ok + "_240px.png")

	for ek in ["camera", "bruiser", "trapper"]:
		enemy_sheets[ek] = _load_tex("res://assets/sprites/enemy_%s.png" % ek)

	for ch in party:
		portrait_tex[ch["id"] + "_normal"] = _load_tex(ch["portrait_normal"])
		portrait_tex[ch["id"] + "_broken"] = _load_tex(ch["portrait_broken"])


func _setup_environment_and_camera() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.32, 0.62, 0.92, 1.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.86, 0.91, 1.0, 1.0)
	env.ambient_light_energy = 0.85
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42.0, -28.0, 0.0)
	sun.light_color = Color(1.0, 0.97, 0.92)
	sun.light_energy = 1.15
	add_child(sun)

	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.fov = 34.0
	# Exact 2.00x integer pixel scale on 720p viewport: (720 / 2.0) * 0.0155 = 5.58m vertical world height!
	camera.size = 5.58
	camera.near = 0.1
	camera.far = 140.0
	# At player Z=0.2, dist = 9.126m -> 2 * dist * tan(17deg) = 5.58m -> exact 2.00x crisp pixel rendering!
	camera.position = Vector3(0.0, 2.38, 9.326)
	camera.rotation_degrees = Vector3(-6.5, 0.0, 0.0)
	add_child(camera)
	camera.make_current()


func _make_pixel_sprite3d(tex: Texture2D, px_size: float, bottom_aligned: bool = true) -> Sprite3D:
	var sp := Sprite3D.new()
	sp.texture = tex
	sp.pixel_size = px_size
	sp.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sp.shaded = false
	sp.transparent = true
	sp.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	sp.double_sided = true
	sp.centered = true
	if bottom_aligned and tex != null:
		sp.position.y = tex.get_height() * px_size * 0.5
	return sp


# ==============================================================================
# MULTI-LAYER AKIHABARA PIXEL BACKGROUND + REAL 3D STREET OBJECTS!
# ==============================================================================
func _build_akiba_layered_world() -> void:
	# ---- LAYER 1: BLUE SKY (藍天, Z = -48) ----
	layer_sky = Node3D.new()
	layer_sky.name = "Layer1_Sky"
	add_child(layer_sky)
	var tex_sky := _load_tex(BG_DIR + "bg_sky.png")
	sky_sprite = _make_pixel_sprite3d(tex_sky, 0.28, false)
	sky_sprite.position = Vector3(0.0, 12.0, -48.0)
	sky_sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISABLED
	layer_sky.add_child(sky_sprite)

	# ---- LAYER 2: DRIFTING PIXEL CLOUDS (雲朵, Z = -36..-28) ----
	layer_clouds = Node3D.new()
	layer_clouds.name = "Layer2_Clouds"
	add_child(layer_clouds)
	var cloud_texs := [
		_load_tex(BG_DIR + "bg_cloud_1.png"),
		_load_tex(BG_DIR + "bg_cloud_2.png"),
		_load_tex(BG_DIR + "bg_cloud_3.png"),
	]
	for i in range(11):
		var sp := _make_pixel_sprite3d(cloud_texs[i % 3], 0.095 + (i % 2) * 0.015, false)
		var cx := -38.0 + i * 9.5 + randf_range(-2.0, 2.0)
		var cy := 7.8 + (i % 3) * 2.4 + randf_range(-0.6, 0.6)
		var cz := -36.0 + (i % 3) * 3.0
		sp.position = Vector3(cx, cy, cz)
		layer_clouds.add_child(sp)
		cloud_nodes.append({"node": sp, "speed": 0.35 + (i % 3) * 0.18})

	# ---- LAYER 3: DISTANT HIGH-RISE SKYLINE (高樓, Z = -22..-18) ----
	layer_highrise = Node3D.new()
	layer_highrise.name = "Layer3_HighRise"
	add_child(layer_highrise)
	var hr_texs := [
		_load_tex(BG_DIR + "bg_highrise_1.png"),
		_load_tex(BG_DIR + "bg_highrise_2.png"),
		_load_tex(BG_DIR + "bg_highrise_3.png"),
	]
	for i in range(12):
		var sp := _make_pixel_sprite3d(hr_texs[i % 3], 0.068, true)
		sp.position.x = -36.0 + i * 8.6
		sp.position.y -= 1.6
		sp.position.z = -21.5 + (i % 2) * 2.5
		layer_highrise.add_child(sp)

	# ---- LAYER 4: MIDGROUND 2-3F AKIHABARA SHOPS (建物 2-3F, Z = -6.8) ----
	layer_buildings = Node3D.new()
	layer_buildings.name = "Layer4_Buildings_2F_3F"
	add_child(layer_buildings)
	var bld_texs := [
		_load_tex(BG_DIR + "bg_building_3f_arcade.png"),
		_load_tex(BG_DIR + "bg_building_2f_maid.png"),
		_load_tex(BG_DIR + "bg_building_3f_elec.png"),
	]
	for i in range(14):
		var sp := _make_pixel_sprite3d(bld_texs[i % 3], 0.036, true)
		sp.position.x = -25.0 + i * 5.75
		sp.position.z = -6.6 + (i % 2) * 0.25
		layer_buildings.add_child(sp)

	# ---- LAYER 5: REAL 3D STREET FLOOR + 3D AKIHABARA PROPS (保留並展現 3D 物件能力!) ----
	layer_props_3d = Node3D.new()
	layer_props_3d.name = "Layer5_Props3D"
	add_child(layer_props_3d)

	# 5a. Real 3D Ground Street Plane (Sidewalk + Yellow Tactile Strip + Curb + Asphalt!)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(84.0, 11.4)
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_texture = _load_tex(TEX_DIR + "tex_street_floor.png")
	floor_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	floor_mat.uv1_scale = Vector3(18.0, 1.0, 1.0)
	floor_mat.roughness = 0.92
	var floor_mi := MeshInstance3D.new()
	floor_mi.mesh = floor_mesh
	floor_mi.material_override = floor_mat
	floor_mi.position = Vector3(11.0, 0.0, -0.9)
	add_child(floor_mi) # Keep playable floor always visible even if 3D props toggle off!

	# 5b. Real 3D Pixel-Textured Japanese Vending Machines along back sidewalk!
	var vm_front_tex := _load_tex(TEX_DIR + "tex_vending_front.png")
	var vm_side_tex  := _load_tex(TEX_DIR + "tex_vending_side.png")
	var vm_body_mat := StandardMaterial3D.new()
	vm_body_mat.albedo_texture = vm_side_tex
	vm_body_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	vm_body_mat.roughness = 0.65
	var vm_face_mat := StandardMaterial3D.new()
	vm_face_mat.albedo_texture = vm_front_tex
	vm_face_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	vm_face_mat.emission_enabled = true
	vm_face_mat.emission_texture = vm_front_tex
	vm_face_mat.emission_energy_multiplier = 0.35

	for vx in [-8.5, 1.2, 11.8, 22.4, 31.5]:
		var vm_root := Node3D.new()
		vm_root.position = Vector3(vx, 0.0, -4.3)
		var box := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(1.05, 1.95, 0.72)
		box.mesh = bm
		box.material_override = vm_body_mat
		box.position.y = 0.975
		vm_root.add_child(box)
		# Front textured face quad cleanly mapped to front (+Z) of the 3D box!
		var face := MeshInstance3D.new()
		var qm := QuadMesh.new()
		qm.size = Vector2(1.03, 1.93)
		face.mesh = qm
		face.material_override = vm_face_mat
		face.position = Vector3(0.0, 0.975, 0.365)
		vm_root.add_child(face)
		layer_props_3d.add_child(vm_root)

	# 5c. Real 3D Akihabara Streetlights & White Metal Sidewalk Guardrails
	var pole_mat := StandardMaterial3D.new()
	pole_mat.albedo_color = Color(0.24, 0.27, 0.36)
	pole_mat.metallic = 0.4
	pole_mat.roughness = 0.5
	var lamp_mat := StandardMaterial3D.new()
	lamp_mat.albedo_color = Color(1.0, 0.95, 0.78)
	lamp_mat.emission_enabled = true
	lamp_mat.emission = Color(1.0, 0.92, 0.68)
	lamp_mat.emission_energy_multiplier = 1.6
	var rail_mat := StandardMaterial3D.new()
	rail_mat.albedo_color = Color(0.84, 0.87, 0.92)
	rail_mat.roughness = 0.45

	for sx in [-12.0, -2.0, 8.0, 18.0, 28.0, 38.0]:
		var lamp_root := Node3D.new()
		lamp_root.position = Vector3(sx, 0.0, -3.5)
		var pole := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.07; cm.bottom_radius = 0.09; cm.height = 4.6
		pole.mesh = cm; pole.material_override = pole_mat; pole.position.y = 2.3
		lamp_root.add_child(pole)
		var arm := MeshInstance3D.new()
		var am := BoxMesh.new(); am.size = Vector3(0.10, 0.09, 1.25)
		arm.mesh = am; arm.material_override = pole_mat; arm.position = Vector3(0.0, 4.5, 0.55)
		lamp_root.add_child(arm)
		var bulb := MeshInstance3D.new()
		var lm := BoxMesh.new(); lm.size = Vector3(0.28, 0.14, 0.46)
		bulb.mesh = lm; bulb.material_override = lamp_mat; bulb.position = Vector3(0.0, 4.42, 1.05)
		lamp_root.add_child(bulb)
		layer_props_3d.add_child(lamp_root)

	# 3D Sidewalk Guardrail segments along curb edge (Z = -2.75)
	for rx in [-10.0, -4.0, 4.0, 10.0, 16.0, 24.0, 30.0]:
		var rail := MeshInstance3D.new()
		var rm := BoxMesh.new(); rm.size = Vector3(3.6, 0.07, 0.07)
		rail.mesh = rm; rail.material_override = rail_mat; rail.position = Vector3(rx, 0.72, -2.75)
		layer_props_3d.add_child(rail)
		for px_off in [-1.6, 0.0, 1.6]:
			var post := MeshInstance3D.new()
			var pm := CylinderMesh.new(); pm.top_radius = 0.04; pm.bottom_radius = 0.04; pm.height = 0.78
			post.mesh = pm; post.material_override = rail_mat; post.position = Vector3(rx + px_off, 0.39, -2.75)
			layer_props_3d.add_child(post)

	# 5d. Real 3D Foreground Parallax Props (Traffic Cones & Street Sign Posts at Z = +3.65, passing IN FRONT of player!)
	var cone_mat := StandardMaterial3D.new()
	cone_mat.albedo_color = Color(0.96, 0.34, 0.14)
	cone_mat.roughness = 0.55
	for fx in [-6.5, 5.5, 16.5, 27.5]:
		var cone := MeshInstance3D.new()
		var cnm := CylinderMesh.new(); cnm.top_radius = 0.05; cnm.bottom_radius = 0.24; cnm.height = 0.72
		cone.mesh = cnm; cone.material_override = cone_mat
		cone.position = Vector3(fx, 0.36, 3.65)
		layer_props_3d.add_child(cone)
		# Crisp white reflective stripe band
		var band := MeshInstance3D.new()
		var bm := CylinderMesh.new(); bm.top_radius = 0.12; bm.bottom_radius = 0.16; bm.height = 0.16
		band.mesh = bm; band.material_override = rail_mat
		band.position = Vector3(fx, 0.42, 3.65)
		layer_props_3d.add_child(band)


# ==============================================================================
# PLAYABLE HERO (Fina 巨斧兔女 v19 200x200 Sprite3D inside CharacterBody3D)
# ==============================================================================
func _build_player() -> void:
	player_body = CharacterBody3D.new()
	player_body.position = Vector3(-4.0, 0.0, 0.2)
	add_child(player_body)

	player_sprite = Sprite3D.new()
	player_sprite.pixel_size = 0.0120  # OL 116px -> ~1.39m (~71% of 1.95m vending machine); use [-]/[=] to fine-tune live!
	player_sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	player_sprite.shaded = false
	player_sprite.transparent = true
	player_sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	player_sprite.double_sided = true
	player_sprite.centered = true
	player_sprite.region_enabled = true
	player_sprite.position = Vector3(0.0, OL_FOOT_OFFSET_PX * player_sprite.pixel_size, 0.0)
	player_body.add_child(player_sprite)

	# Grounded 3D elliptical contact shadow (scaled to match 0.0120 character size)
	player_shadow = _make_ground_disc(0.43, Color(0.03, 0.04, 0.08, 0.52))
	player_shadow.position = Vector3(0.0, 0.02, 0.0)
	player_body.add_child(player_shadow)

	# Character Slot Accent Ring / Fever Aura on floor!
	player_aura = _make_ground_ring(0.54, party[active_idx]["accent"])
	player_aura.position = Vector3(0.0, 0.03, 0.0)
	player_body.add_child(player_aura)

	_apply_player_frame()


func _make_ground_disc(radius: float, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = radius; cm.bottom_radius = radius; cm.height = 0.01; cm.radial_segments = 20
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = col
	mi.mesh = cm; mi.material_override = mat
	return mi


func _make_ground_ring(radius: float, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = radius * 0.84; tm.outer_radius = radius; tm.rings = 20; tm.ring_segments = 8
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(col.r, col.g, col.b, 0.72)
	mi.mesh = tm; mi.material_override = mat
	mi.scale = Vector3(1.0, 0.15, 0.65)
	return mi


# ==============================================================================
# 3-ATTRIBUTE TEST ENEMIES (射擊 Ranged / 格鬥 Bruiser / 干擾 Trapper)
# ==============================================================================
func _spawn_stage_enemies() -> void:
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
		spr.texture = enemy_sheets[sp_info["type"]]
		spr.pixel_size = 0.030
		spr.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		spr.shaded = false
		spr.transparent = true
		spr.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		spr.double_sided = true
		spr.centered = true
		spr.region_enabled = true
		spr.region_rect = Rect2(0, 0, 64, 64)
		spr.position = Vector3(0.0, 30.0 * 0.030, 0.0)
		spr.flip_h = true
		root.add_child(spr)

		var sh := _make_ground_disc(0.46, Color(0.03, 0.04, 0.08, 0.50))
		sh.position = Vector3(0.0, 0.02, 0.0)
		root.add_child(sh)

		var attr_col := Roster.attr_color(sp_info["attr"])
		var ring := _make_ground_ring(0.55, attr_col)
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
			"atk_cd": randf_range(1.2, 2.2), "hurt_t": 0.0, "atk_anim_t": 0.0,
			"anim_t": randf_range(0.0, 3.0), "vel_x": 0.0, "alive": true,
		}
		_refresh_enemy_label(e_dict)
		enemies.append(e_dict)


func _refresh_enemy_label(e: Dictionary) -> void:
	var weak_char := "OL" if e["attr"] == Roster.Attr.EXPOSURE else ("JK" if e["attr"] == Roster.Attr.MASOCHISM else "陰沉妹")
	e["label"].text = "[%s · 弱:%s]\n%s  %d/%d" % [
		Roster.attr_label(e["attr"]), weak_char, e["name"], int(ceil(e["hp"])), int(e["max_hp"])
	]


# ==============================================================================
# INPUT & CHARACTER TAG-IN SWITCH WITH ASSIST ENTRY ATTACK (Q / E)
# ==============================================================================
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_trigger_attack()
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE:
				get_tree().quit()
			KEY_J:
				_trigger_attack()
			KEY_Q:
				_switch_character(-1)
			KEY_E:
				_switch_character(+1)
			KEY_SPACE:
				if player_on_ground and not atk_active:
					player_vy = JUMP_VEL
					player_on_ground = false
					_spawn_3d_ring(Vector3(player_body.position.x, 0.04, player_body.position.z), 0.25, 0.95, 0.22, Color(0.95, 0.95, 1.0))
			KEY_T:
				# Quick Debug Test: Take hit to verify HP drop -> Guard Break -> Overdrive!
				var cur_attr: int = party[active_idx]["strong_attr"]
				_damage_player(26.0, cur_attr, "測試傷害")
			KEY_V:
				ol_armed = !ol_armed
				var mode_txt := "OL 持巨剪 (Armed)" if ol_armed else "OL 徒手 (Unarmed)"
				_spawn_popup(player_body.position + Vector3(0.0, 2.25, 0.0), mode_txt, Color(0.96, 0.42, 0.76))
				_apply_player_frame()
			KEY_B:
				_reload_ol_sheets()
				_spawn_popup(player_body.position + Vector3(0.0, 2.35, 0.0), "已熱重載 OL 序列圖!", Color(0.55, 1.0, 0.58))
				_apply_player_frame()
			KEY_MINUS:
				player_sprite.pixel_size = clampf(player_sprite.pixel_size - 0.0005, 0.0075, 0.0200)
				_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "角色比例: %.4f (高 %.2fm)" % [player_sprite.pixel_size, 116.0 * player_sprite.pixel_size], Color(0.55, 0.92, 1.0))
				_apply_player_frame()
			KEY_EQUAL:
				player_sprite.pixel_size = clampf(player_sprite.pixel_size + 0.0005, 0.0075, 0.0200)
				_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "角色比例: %.4f (高 %.2fm)" % [player_sprite.pixel_size, 116.0 * player_sprite.pixel_size], Color(0.55, 0.92, 1.0))
				_apply_player_frame()
			KEY_R:
				_reset_stage()
			KEY_1:
				layer_sky.visible = !layer_sky.visible
			KEY_2:
				layer_clouds.visible = !layer_clouds.visible
			KEY_3:
				layer_highrise.visible = !layer_highrise.visible
			KEY_4:
				layer_buildings.visible = !layer_buildings.visible
			KEY_5:
				layer_props_3d.visible = !layer_props_3d.visible
			KEY_6:
				cam_is_ortho = !cam_is_ortho
				camera.projection = Camera3D.PROJECTION_ORTHOGONAL if cam_is_ortho else Camera3D.PROJECTION_PERSPECTIVE
			KEY_H:
				if hud_right_panel != null:
					hud_right_panel.visible = !hud_right_panel.visible
		_update_hud()


func _reset_stage() -> void:
	party = Roster.create_default_party()
	active_idx = 0
	fever_timer = 0.0
	atk_active = false
	player_body.position = Vector3(-4.0, 0.0, 0.2)
	player_vy = 0.0
	player_on_ground = true
	for pr in projectiles:
		if is_instance_valid(pr["node"]):
			pr["node"].queue_free()
	projectiles.clear()
	_spawn_stage_enemies()
	_sync_active_visuals()
	_spawn_popup(player_body.position + Vector3(0.0, 2.2, 0.0), "關卡重置!", Color(0.55, 0.96, 1.0))


func _switch_character(step: int) -> void:
	if switch_cd > 0.0:
		return
	active_idx = (active_idx + step + party.size()) % party.size()
	switch_cd = 0.45
	var ch := party[active_idx]
	_sync_active_visuals()

	# TAG-IN ASSIST ENTRY ATTACK! Incoming character surges forward with immediate entry slash!
	var fwd := 1.0 if facing == "right" else -1.0
	player_body.position.x = clampf(player_body.position.x + fwd * 0.9, LANE_MIN_X, LANE_MAX_X)
	atk_active = true
	atk_stage = 1
	atk_queued = false
	cur_frame = 1  # Jump straight into active horizontal sweep frame for snappy Assist Entry feel!
	atk_frame_timer = 0.0
	last_atk_hit_frame = -1
	cam_shake = 0.20

	var p := player_body.position
	_spawn_3d_ring(Vector3(p.x, 0.05, p.z), 0.35, 2.35, 0.30, ch["accent"])
	_spawn_3d_sparks(p + Vector3(fwd * 0.7, 0.85, 0.0), Vector3(fwd * 5.0, 2.5, 0.0), 18, ch["accent"])
	_spawn_popup(p + Vector3(0.0, 2.25, 0.0), "援護進場! %s" % ch["name"], ch["accent"])
	# Immediate assist entry strike damage!
	_perform_player_hitbox(24.0, 3.2, 1.35, true)


func _sync_active_visuals() -> void:
	var ch := party[active_idx]
	player_sprite.modulate = ch["tint"] if not ch["broken"] else Color(1.06, 0.90, 0.96, 1.0)
	var mat: StandardMaterial3D = player_aura.material_override
	var col: Color = Color(1.0, 0.88, 0.25) if fever_timer > 0.0 else ch["accent"]
	mat.albedo_color = Color(col.r, col.g, col.b, 0.82)


func _trigger_attack() -> void:
	if not atk_active:
		atk_active = true
		atk_stage = 1
		atk_queued = false
		anim_state = "atk_combo"
		cur_frame = 0
		atk_frame_timer = 0.0
		last_atk_hit_frame = -1
	elif atk_stage < 3:
		atk_queued = true


# ==============================================================================
# MAIN SIMULATION LOOP (2.5D Movement, 3-Hit Combo, Enemies, Parallax Clouds, 3D VFX)
# ==============================================================================
func _process(delta: float) -> void:
	if switch_cd > 0.0:
		switch_cd = maxf(0.0, switch_cd - delta)
	if fever_timer > 0.0:
		fever_timer = maxf(0.0, fever_timer - delta)
		if fever_timer <= 0.0:
			_sync_active_visuals()

	# Drift separate pixel clouds continuously across sky!
	for cn in cloud_nodes:
		var sp: Sprite3D = cn["node"]
		sp.position.x += cn["speed"] * delta
		if sp.position.x > 66.0:
			sp.position.x = -42.0

	if hitstop_timer > 0.0:
		hitstop_timer = maxf(0.0, hitstop_timer - delta)
	else:
		_update_player(delta)
		_update_enemies(delta)
		_update_projectiles(delta)

	_update_3d_vfx(delta)
	_update_camera(delta)
	_update_popups(delta)
	_update_hud()


func _update_player(delta: float) -> void:
	var dir_x := 0.0
	var dir_z := 0.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): dir_x += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):  dir_x -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):  dir_z += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):    dir_z -= 1.0

	# Vertical jump physics (Y axis)
	if not player_on_ground:
		player_vy -= GRAVITY * delta
		player_body.position.y += player_vy * delta
		if player_body.position.y <= 0.0:
			player_body.position.y = 0.0
			player_vy = 0.0
			player_on_ground = true
			_spawn_3d_ring(Vector3(player_body.position.x, 0.03, player_body.position.z), 0.2, 0.8, 0.18, Color(0.85, 0.90, 0.96))

	var fever_spd := 1.22 if fever_timer > 0.0 else 1.0

	if atk_active:
		anim_state = "atk_combo"
		var fwd := 1.0 if facing == "right" else -1.0
		# Active hit frames: f02 (idx 1) Hit 1 | f07 (idx 6) Hit 2 | f14 (idx 13) Hit 3 Heavy Cleave!
		if cur_frame != last_atk_hit_frame:
			last_atk_hit_frame = cur_frame
			if cur_frame == 1:
				_perform_player_hitbox(22.0, 2.75, 1.15, false)
			elif cur_frame == 6:
				_perform_player_hitbox(28.0, 2.65, 1.20, false)
			elif cur_frame == 13:
				_perform_player_hitbox(46.0, 3.35, 1.45, true)
				_spawn_3d_ring(Vector3(player_body.position.x + fwd * 1.15, 0.04, player_body.position.z), 0.25, 2.55, 0.34, Color(0.96, 0.14, 0.54))
				_spawn_3d_ring(Vector3(player_body.position.x + fwd * 1.15, 0.05, player_body.position.z), 0.15, 1.75, 0.22, Color(1.0, 0.92, 0.45))

		# Forward lunge momentum on active step-in frames!
		if cur_frame in [1, 6, 12]:
			player_body.position.x = clampf(player_body.position.x + fwd * 3.8 * delta, LANE_MIN_X, LANE_MAX_X)

		atk_frame_timer += delta * fever_spd
		var dur: float = COMBO_DURS[cur_frame]
		if atk_frame_timer >= dur:
			atk_frame_timer -= dur
			var nf := cur_frame + 1
			if cur_frame == 5:
				if atk_queued:
					atk_stage = 2; atk_queued = false; cur_frame = 6
				else:
					atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
			elif cur_frame == 9:
				if atk_queued:
					atk_stage = 3; atk_queued = false; cur_frame = 10
				else:
					atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
			elif nf >= COMBO_DURS.size():
				atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
			else:
				cur_frame = nf
	else:
		var moving := (absf(dir_x) > 0.05 or absf(dir_z) > 0.05)
		var running := moving and Input.is_key_pressed(KEY_SHIFT)
		if dir_x > 0.05: facing = "right"
		elif dir_x < -0.05: facing = "left"

		if moving:
			var v := Vector2(dir_x, dir_z).normalized()
			var sx := (RUN_SPEED_X if running else WALK_SPEED_X) * fever_spd
			var sz := (RUN_SPEED_Z if running else WALK_SPEED_Z) * fever_spd
			player_body.position.x = clampf(player_body.position.x + v.x * sx * delta, LANE_MIN_X, LANE_MAX_X)
			player_body.position.z = clampf(player_body.position.z + v.y * sz * delta, LANE_MIN_Z, LANE_MAX_Z)

		var next_st := "armed_run" if running else ("armed_move" if moving else "armed_stay")
		if next_st != anim_state:
			anim_state = next_st
			anim_timer = 0.0
		var is_ol: bool = (String(party[active_idx]["id"]) == "ol")
		var fps := 0.0
		var max_f := 16
		if is_ol:
			# OL 4.3-Head unified 16-frame 240x240 timing: STAY=75ms (13.33fps), RUN=48ms (20.83fps), MOVE=15.0fps
			fps = 20.83 if anim_state == "armed_run" else (15.0 if anim_state == "armed_move" else 13.33)
			max_f = 16
		else:
			fps = 16.7 if anim_state == "armed_run" else (9.5 if anim_state == "armed_move" else 5.8)
			max_f = 10 if anim_state == "armed_run" else (8 if anim_state == "armed_move" else 4)
		anim_timer += delta * fps * fever_spd
		cur_frame = int(floor(anim_timer)) % max_f

	# Keep shadow & aura locked to ground Y=0 even while jumping!
	var air_sc := clampf(1.0 - player_body.position.y * 0.22, 0.45, 1.0)
	player_shadow.position.y = -player_body.position.y + 0.02
	player_shadow.scale = Vector3(air_sc, 1.0, air_sc)
	player_aura.position.y = -player_body.position.y + 0.03
	if fever_timer > 0.0:
		var pulse := 1.0 + sin(Time.get_ticks_msec() * 0.015) * 0.14
		player_aura.scale = Vector3(pulse, 0.15, 0.65 * pulse)

	_apply_player_frame()


func _apply_player_frame() -> void:
	var use_ol: bool = (party.size() > active_idx and String(party[active_idx]["id"]) == "ol" and not atk_active)
	if use_ol:
		var act := "stay" if anim_state == "armed_stay" else ("move" if anim_state == "armed_move" else "run")
		var arm_tag := "armed" if ol_armed else "unarmed"
		var okey := "%s_%s_%s" % [act, arm_tag, facing]
		var otex: Texture2D = ol_sheets.get(okey, null)
		if otex != null:
			if player_sprite.texture != otex:
				player_sprite.texture = otex
			var f_cnt := maxi(1, int(otex.get_width() / OL_FRAME_PX))
			var f_idx := cur_frame % f_cnt
			player_sprite.position.y = OL_FOOT_OFFSET_PX * player_sprite.pixel_size
			player_sprite.region_rect = Rect2(f_idx * OL_FRAME_PX, 0, OL_FRAME_PX, OL_FRAME_PX)
			return

	var key := anim_state + "_" + facing
	var tex: Texture2D = fina_sheets.get(key, null)
	if tex == null:
		return
	if player_sprite.texture != tex:
		player_sprite.texture = tex
	var ff_cnt := maxi(1, int(tex.get_width() / FINA_FRAME_PX))
	var ff_idx := cur_frame % ff_cnt
	player_sprite.position.y = FINA_FOOT_OFFSET_PX * player_sprite.pixel_size
	player_sprite.region_rect = Rect2(ff_idx * FINA_FRAME_PX, 0, FINA_FRAME_PX, FINA_FRAME_PX)


func _perform_player_hitbox(base_dmg: float, reach_x: float, lane_z_tol: float, heavy: bool) -> void:
	var ch := party[active_idx]
	var fwd := 1.0 if facing == "right" else -1.0
	var p := player_body.position
	var hit_any := false
	var fever_dmg := 1.35 if fever_timer > 0.0 else 1.0

	for e in enemies:
		if not e["alive"]:
			continue
		var ep: Vector3 = e["root"].position
		var dx := (ep.x - p.x) * fwd
		var dz := absf(ep.z - p.z)
		if dx >= -0.45 and dx <= reach_x and dz <= lane_z_tol:
			hit_any = true
			var m := Roster.calc_matchup_mult(ch, e["attr"])
			var dmg: float = base_dmg * float(m["mult"]) * fever_dmg
			e["hp"] = maxf(0.0, e["hp"] - dmg)
			e["hurt_t"] = 0.26
			e["vel_x"] = fwd * (6.2 if heavy else 3.2)
			_add_excitement(ch, m["excite"] * (1.3 if heavy else 1.0))

			var hit_pos := ep + Vector3(0.0, 0.95, 0.0)
			_spawn_3d_sparks(hit_pos, Vector3(fwd * 4.2, 2.4, 0.0), 16 if heavy else 10, m["col"] if m["tag"] != "" else ch["accent"])
			var txt := "%d" % int(round(dmg))
			if m["tag"] != "":
				txt += " " + m["tag"]
			_spawn_popup(ep + Vector3(0.0, 1.9, 0.0), txt, m["col"])

			if e["hp"] <= 0.0:
				e["alive"] = false
				e["root"].visible = false
				_spawn_3d_sparks(hit_pos, Vector3(0.0, 3.6, 0.0), 26, Roster.attr_color(e["attr"]))
				_spawn_popup(ep + Vector3(0.0, 2.2, 0.0), "撃破!", Color(1.0, 0.92, 0.35))
			else:
				_refresh_enemy_label(e)

	if hit_any:
		hitstop_timer = 0.048 if heavy else 0.024
		cam_shake = 0.28 if heavy else 0.12


func _add_excitement(ch: Dictionary, amount: float) -> void:
	ch["excitement"] = clampf(ch["excitement"] + amount, 0.0, 100.0)
	if ch["excitement"] >= 100.0 and fever_timer <= 0.0:
		ch["excitement"] = 0.0
		fever_timer = 8.0
		cam_shake = 0.25
		_sync_active_visuals()
		var p := player_body.position
		_spawn_3d_ring(Vector3(p.x, 0.05, p.z), 0.3, 3.2, 0.40, Color(1.0, 0.90, 0.30))
		_spawn_3d_sparks(p + Vector3(0.0, 1.0, 0.0), Vector3(0.0, 4.5, 0.0), 28, Color(1.0, 0.88, 0.32))
		_spawn_popup(p + Vector3(0.0, 2.45, 0.0), "★ 超載覺醒! %s ★" % ch["virtue_name"], Color(1.0, 0.92, 0.35))


func _damage_player(raw_dmg: float, src_attr: int, src_label: String) -> void:
	var ch := party[active_idx]
	var mult := 1.35 if src_attr == ch["weak_attr"] else (0.75 if src_attr == ch["strong_attr"] else 1.0)
	var dmg := raw_dmg * mult
	ch["hp"] = maxf(1.0, ch["hp"] - dmg)
	cam_shake = 0.18
	_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "-%d (%s)" % [int(round(dmg)), src_label], Color(1.0, 0.36, 0.42))

	# Favored attribute damage builds Excitement!
	if src_attr == ch["strong_attr"]:
		_add_excitement(ch, 16.0)

	# Check Guard Break at <= 50% HP!
	if not ch["broken"] and ch["hp"] <= ch["max_hp"] * 0.50:
		ch["broken"] = true
		var delta_ex: float = ch["break_excite_delta"]
		_add_excitement(ch, delta_ex)
		_sync_active_visuals()
		var sign_txt := "+%d%% 能量" % int(delta_ex) if delta_ex >= 0 else "%d%% 能量" % int(delta_ex)
		_spawn_popup(player_body.position + Vector3(0.0, 2.45, 0.0), "護盾破損! (%s)" % sign_txt, Color(1.0, 0.42, 0.78))
		_spawn_3d_sparks(player_body.position + Vector3(0.0, 0.9, 0.0), Vector3(0.0, 3.0, 0.0), 20, Color(1.0, 0.55, 0.82))


# ==============================================================================
# ENEMY AI & PROJECTILES
# ==============================================================================
func _update_enemies(delta: float) -> void:
	var pp := player_body.position
	for e in enemies:
		if not e["alive"]:
			continue
		var root: Node3D = e["root"]
		var spr: Sprite3D = e["sprite"]
		var ep := root.position

		if e["hurt_t"] > 0.0:
			e["hurt_t"] -= delta
			ep.x = clampf(ep.x + e["vel_x"] * delta, LANE_MIN_X, LANE_MAX_X)
			e["vel_x"] = lerpf(e["vel_x"], 0.0, minf(1.0, delta * 9.0))
			root.position = ep
			spr.region_rect = Rect2(5 * 64, 0, 64, 64)
			spr.modulate = Color(1.6, 1.4, 1.5, 1.0)
			continue
		spr.modulate = Color.WHITE

		var dx := pp.x - ep.x
		var dz := pp.z - ep.z
		var dist := Vector2(dx, dz).length()
		spr.flip_h = (dx < 0.0)

		if e["atk_anim_t"] > 0.0:
			e["atk_anim_t"] -= delta
			spr.region_rect = Rect2(4 * 64, 0, 64, 64)
			continue

		# Activate enemies within 11m horizontally
		if absf(dx) < 11.5:
			e["atk_cd"] -= delta
			var desired_x: float = e["range"] * 0.82
			if absf(dx) > desired_x or absf(dz) > 0.55:
				var mv := Vector2(dx - signf(dx) * desired_x * 0.5, dz).normalized()
				ep.x = clampf(ep.x + mv.x * 2.1 * delta, LANE_MIN_X, LANE_MAX_X)
				ep.z = clampf(ep.z + mv.y * 1.6 * delta, LANE_MIN_Z, LANE_MAX_Z)
				root.position = ep
				e["anim_t"] += delta * 6.5
				spr.region_rect = Rect2((2 + (int(floor(e["anim_t"])) % 2)) * 64, 0, 64, 64)
			else:
				e["anim_t"] += delta * 3.5
				spr.region_rect = Rect2((int(floor(e["anim_t"])) % 2) * 64, 0, 64, 64)

			if e["atk_cd"] <= 0.0 and dist <= e["range"] + 0.6 and absf(dz) < 0.9:
				e["atk_cd"] = randf_range(2.2, 3.2)
				e["atk_anim_t"] = 0.36
				if e["type"] == "camera":
					_spawn_camera_flash_projectile(ep + Vector3(signf(dx) * 0.5, 0.95, 0.0), signf(dx))
				else:
					if absf(dx) <= e["range"] + 0.4 and absf(dz) < 0.85 and player_body.position.y < 0.7:
						_damage_player(12.0, e["attr"], Roster.attr_label(e["attr"]))
		else:
			e["anim_t"] += delta * 3.0
			spr.region_rect = Rect2((int(floor(e["anim_t"])) % 2) * 64, 0, 64, 64)


func _spawn_camera_flash_projectile(pos: Vector3, dir_x: float) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 0.18; sm.height = 0.36
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1.0, 0.95, 0.45)
	mi.mesh = sm; mi.material_override = mat; mi.position = pos
	add_child(mi)
	projectiles.append({"node": mi, "vx": dir_x * 7.2, "life": 1.6})


func _update_projectiles(delta: float) -> void:
	var pp := player_body.position + Vector3(0.0, 0.85, 0.0)
	for i in range(projectiles.size() - 1, -1, -1):
		var pr := projectiles[i]
		pr["life"] -= delta
		var n: Node3D = pr["node"]
		n.position.x += pr["vx"] * delta
		if n.position.distance_to(pp) < 0.78:
			_damage_player(10.0, Roster.Attr.EXPOSURE, "高能閃光彈")
			n.queue_free()
			projectiles.remove_at(i)
		elif pr["life"] <= 0.0:
			n.queue_free()
			projectiles.remove_at(i)


# ==============================================================================
# 3D PIXEL SPARK PARTICLES & SHOCKWAVE RINGS
# ==============================================================================
func _spawn_3d_sparks(origin: Vector3, base_vel: Vector3, count: int, col: Color) -> void:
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


func _spawn_3d_ring(pos: Vector3, r0: float, r1: float, life: float, col: Color) -> void:
	var mi := _make_ground_ring(1.0, col)
	mi.position = pos
	mi.scale = Vector3(r0, 0.15, r0 * 0.7)
	add_child(mi)
	vfx_rings.append({"node": mi, "r0": r0, "r1": r1, "t": 0.0, "life": life, "col": col})


func _update_3d_vfx(delta: float) -> void:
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


func _update_camera(delta: float) -> void:
	var target_x := clampf(player_body.position.x + (1.1 if facing == "right" else -1.1), LANE_MIN_X + 4.5, LANE_MAX_X - 4.5)
	cam_x = lerpf(cam_x, target_x, minf(1.0, delta * 6.5))
	cam_shake = maxf(0.0, cam_shake - delta * 1.45)
	var sh := Vector3(randf_range(-cam_shake, cam_shake), randf_range(-cam_shake, cam_shake), 0.0)
	camera.position = Vector3(cam_x, 2.38, 9.326) + sh
	sky_sprite.position.x = cam_x


# ==============================================================================
# ANIME ACTION-RPG HUD & FLOATING DAMAGE/STATUS POPUPS
# ==============================================================================
func _build_hud() -> void:
	hud_layer = CanvasLayer.new()
	add_child(hud_layer)

	popup_root = Control.new()
	popup_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(popup_root)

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
	hud_layer.add_child(hud_portrait_bg)

	# Enlarged Pop-Out Standing Portrait (sibling on hud_layer at z_index=5 -> pops ABOVE/BEYOND backing frame, stays BEHIND Info UI!)
	hud_portrait = TextureRect.new()
	hud_portrait.position = Vector2(-24, 148)
	hud_portrait.size = Vector2(360, 620)
	hud_portrait.z_index = 5
	hud_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	hud_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	hud_portrait.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	hud_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(hud_portrait)

	# Bottom-Left: Info & Gauge Bar Panel rendered IN FRONT OF the lower standing portrait (higher priority!)
	hud_bottom_panel = _make_panel(Vector2(12, 568), Vector2(416, 138), Color(0.95, 0.35, 0.65, 0.94))
	hud_bottom_panel.z_index = 10
	hud_bottom_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(hud_bottom_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_bottom_panel.add_child(vb)

	hud_name_lbl = Label.new()
	hud_name_lbl.add_theme_font_size_override("font_size", 16)
	hud_name_lbl.add_theme_color_override("font_color", Color(0.98, 0.98, 1.0))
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
	hud_hp_bar = _make_gauge_bar(Vector2(246, 20), Color(0.22, 0.88, 0.50))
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
	hud_ex_bar = _make_gauge_bar(Vector2(246, 16), Color(0.96, 0.28, 0.68))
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

	# Top-Right: Background Layer & 3D Debug + Controls Panel (toggleable with [H])
	hud_right_panel = _make_panel(Vector2(760, 14), Vector2(506, 152), Color(0.35, 0.85, 1.0, 0.78))
	hud_right_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(hud_right_panel)
	hud_debug_lbl = Label.new()
	hud_debug_lbl.add_theme_font_size_override("font_size", 13)
	hud_right_panel.add_child(hud_debug_lbl)

	# Center-Top Overdrive Banner
	hud_fever_banner = Label.new()
	hud_fever_banner.position = Vector2(280, 24)
	hud_fever_banner.add_theme_font_size_override("font_size", 22)
	hud_fever_banner.modulate = Color(1.0, 0.92, 0.32)
	hud_fever_banner.visible = false
	hud_layer.add_child(hud_fever_banner)


func _make_gauge_bar(min_sz: Vector2, fill_col: Color) -> ProgressBar:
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


func _make_panel(pos: Vector2, min_sz: Vector2, border_col: Color) -> PanelContainer:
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


func _spawn_popup(world_pos: Vector3, text: String, col: Color) -> void:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 18)
	lbl.add_theme_color_override("font_color", col)
	lbl.add_theme_color_override("font_outline_color", Color(0.05, 0.03, 0.08, 1.0))
	lbl.add_theme_constant_override("outline_size", 4)
	popup_root.add_child(lbl)
	popups.append({"lbl": lbl, "wpos": world_pos, "t": 0.0, "life": 0.95})


func _update_popups(delta: float) -> void:
	for i in range(popups.size() - 1, -1, -1):
		var pop := popups[i]
		pop["t"] += delta
		var lbl: Label = pop["lbl"]
		if pop["t"] >= pop["life"]:
			lbl.queue_free(); popups.remove_at(i); continue
		pop["wpos"].y += 0.95 * delta
		var s_pos := camera.unproject_position(pop["wpos"])
		lbl.position = s_pos - Vector2(lbl.size.x * 0.5, 0.0)
		lbl.modulate.a = clampf(1.0 - pow(pop["t"] / pop["life"], 2.0), 0.0, 1.0)


func _update_hud() -> void:
	var ch := party[active_idx]
	var pkey: String = String(ch["id"]) + ("_broken" if ch["broken"] else "_normal")
	hud_portrait.texture = portrait_tex.get(pkey, null)
	var is_ol_port: bool = (String(ch["id"]) == "ol")
	hud_portrait.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if is_ol_port else CanvasItem.TEXTURE_FILTER_NEAREST
	if is_ol_port:
		hud_portrait_bg.position = Vector2(12, 316)
		hud_portrait_bg.size = Vector2(264, 390)
		hud_portrait.position = Vector2(-24, 148)
		hud_portrait.size = Vector2(360, 620)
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

	var shield_txt := "(護盾破損)" if ch["broken"] else "(護盾正常)"
	hud_name_lbl.text = "%s  %s" % [ch["name"], shield_txt]
	hud_hp_bar.max_value = ch["max_hp"]
	hud_hp_bar.value = ch["hp"]
	hud_hp_val_lbl.text = "%d/%d" % [int(ch["hp"]), int(ch["max_hp"])]
	hud_ex_bar.max_value = 100.0
	var ex_val: float = 100.0 if fever_timer > 0.0 else float(ch["excitement"])
	hud_ex_bar.value = ex_val
	hud_ex_val_lbl.text = "%d%%" % int(ex_val)
	hud_status_lbl.text = "屬性優勢: %s   |   屬性劣勢: %s" % [
		Roster.attr_label(ch["strong_attr"]), Roster.attr_label(ch["weak_attr"])
	]
	var prev_ch := party[(active_idx + 2) % 3]
	var next_ch := party[(active_idx + 1) % 3]
	hud_party_lbl.text = "[Q] 切 %s(%d%%)  |  [E] 切 %s(%d%%)  |  [T] 測試扣血" % [
		prev_ch["name"], int(prev_ch["hp"]), next_ch["name"], int(next_ch["hp"])
	]

	hud_fever_banner.visible = (fever_timer > 0.0)
	if fever_timer > 0.0:
		hud_fever_banner.text = "★ 超載覺醒：%s (%.1fs) ★" % [ch["virtue_name"], fever_timer]

	hud_debug_lbl.text = (
		"第一大關：秋葉原街道 (2.5D/3D 混合架構 · 座標 X=%.1f Z=%.1f)\n" % [player_body.position.x, player_body.position.z]
		+ "圖層開關: [1]藍天:%s [2]雲朵:%s [3]高樓:%s [4]2-3F建物:%s [5]3D物件:%s\n" % [
			"開" if layer_sky.visible else "關",
			"開" if layer_clouds.visible else "關",
			"開" if layer_highrise.visible else "關",
			"開" if layer_buildings.visible else "關",
			"開" if layer_props_3d.visible else "關",
		]
		+ "[6] 鏡頭:%s | [V] OL持武:%s | [-/+] 角色比例:%.4f\n" % [
			"正交" if cam_is_ortho else "3D透視",
			"扛巨剪" if ol_armed else "徒手",
			player_sprite.pixel_size,
		]
		+ "[WASD] 2.5D移動  [Shift] 疾跑  [Space] 跳躍  [J/左鍵] 攻擊(暫用三連斬)\n"
		+ "[Q/E] 切換角色  [V] 持武/徒手  [H] 隱藏此提示  [T] 受擊  [R] 重置"
	)
