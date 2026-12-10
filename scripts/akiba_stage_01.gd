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
const SpinePlayerScript = preload("res://scripts/spine_2d_player.gd")

const FINA_DIR := "res://assets/sprites/fina/"
const OL_DIR   := "res://assets/sprites/ol_43head/"
const BG_DIR   := "res://assets/bg/"
const TEX_DIR  := "res://assets/textures_3d/"
const OL_SPINE_JSON  := "res://assets/spine/ol/OL.json"
const OL_SPINE_ATLAS := "res://assets/spine/ol/OL.atlas"
const ANIM_VIEWER_SCENE := "res://scenes/anim_viewer.tscn"
const DOUBLE_TAP_WINDOW := 0.28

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
var is_dash_running: bool = false
var dash_run_dir: int = 0
var last_tap_dir: String = ""
var last_tap_time: float = -10.0

# 3-Character Party, Switch Assist, Excitement & Fever Buff
var party: Array[Dictionary] = []
var active_idx: int = 0
var switch_cd: float = 0.0
var fever_timer: float = 0.0
var broken_clothes_enabled: bool = false
var esc_menu_open: bool = false
var esc_active_tab: int = 0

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

# ESC Pause / Settings / Controls Modal Nodes
var hud_esc_overlay: ColorRect
var esc_stage_info_lbl: Label
var esc_tab_btns: Array[Button] = []
var esc_tab_pages: Array[Control] = []
var esc_layer_btns: Dictionary = {}
var esc_cam_btn: Button
var esc_armed_btn: Button
var esc_broken_btn: Button
var esc_scale_lbl: Label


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
	print("[Akiba25D] Prototype Ready! 2.5D/3D Hybrid Street + OL 4.3-Head 16f (STAY v19 / MOVE v9 / RUN v23) + Double-Tap RUN + AnimViewer.")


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
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		_set_esc_menu_open(not esc_menu_open)
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F2:
		_open_anim_viewer()
		return
	if esc_menu_open:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_trigger_attack()
		return
	if event is InputEventKey and event.pressed and not event.echo:
		# Double-tap movement key -> enter RUN state until movement stops or reverses!
		var tap_dir: String = ""
		match event.keycode:
			KEY_D, KEY_RIGHT: tap_dir = "right"
			KEY_A, KEY_LEFT:  tap_dir = "left"
			KEY_W, KEY_UP:    tap_dir = "up"
			KEY_S, KEY_DOWN:  tap_dir = "down"
		if tap_dir != "":
			var now_s: float = Time.get_ticks_msec() * 0.001
			if tap_dir == last_tap_dir and (now_s - last_tap_time) <= DOUBLE_TAP_WINDOW:
				is_dash_running = true
				dash_run_dir = 1 if tap_dir == "right" else (-1 if tap_dir == "left" else 0)
				last_tap_dir = ""
				if player_on_ground and player_body != null:
					_spawn_3d_ring(Vector3(player_body.position.x, 0.04, player_body.position.z), 0.18, 0.85, 0.20, Color(0.75, 0.90, 1.0))
			else:
				last_tap_dir = tap_dir
				last_tap_time = now_s
			return
		match event.keycode:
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
				_trigger_test_hit()
			KEY_P:
				_toggle_broken_clothes()
			KEY_V:
				_toggle_ol_armed()
			KEY_B:
				_reload_ol_sheets_action()
			KEY_MINUS:
				_adjust_player_scale(-0.0005)
			KEY_EQUAL:
				_adjust_player_scale(+0.0005)
			KEY_R:
				_reset_stage()
			KEY_1:
				_toggle_world_layer("sky")
			KEY_2:
				_toggle_world_layer("clouds")
			KEY_3:
				_toggle_world_layer("highrise")
			KEY_4:
				_toggle_world_layer("buildings")
			KEY_5:
				_toggle_world_layer("props")
			KEY_6:
				_toggle_camera_projection()
			KEY_H:
				if hud_menu_btn != null:
					hud_menu_btn.visible = not hud_menu_btn.visible
		_update_hud()


func _reset_stage() -> void:
	party = Roster.create_default_party()
	for ch in party:
		ch["broken"] = broken_clothes_enabled
	active_idx = 0
	fever_timer = 0.0
	atk_active = false
	is_dash_running = false
	dash_run_dir = 0
	last_tap_dir = ""
	player_body.position = Vector3(-4.0, 0.0, 0.2)
	player_vy = 0.0
	player_on_ground = true
	for pr in projectiles:
		if is_instance_valid(pr["node"]):
			pr["node"].queue_free()
	projectiles.clear()
	_spawn_stage_enemies()
	if hud_portrait_spine != null and hud_portrait_spine.has_animation("idle"):
		hud_portrait_spine.set_animation("idle", true, 0.0)
	_sync_active_visuals()
	_spawn_popup(player_body.position + Vector3(0.0, 2.2, 0.0), "關卡重置!", Color(0.55, 0.96, 1.0))


func _toggle_broken_clothes() -> void:
	broken_clothes_enabled = not broken_clothes_enabled
	for ch in party:
		ch["broken"] = broken_clothes_enabled
	if not broken_clothes_enabled and hud_portrait_spine != null and hud_portrait_spine.has_animation("idle"):
		hud_portrait_spine.set_animation("idle", true, 0.08)
	_sync_active_visuals()
	_sync_esc_menu_controls()
	_update_hud()
	var msg: String = "破衣模式：開啟" if broken_clothes_enabled else "破衣模式：關閉"
	var col: Color = Color(1.0, 0.45, 0.78) if broken_clothes_enabled else Color(0.65, 0.85, 1.0)
	_spawn_popup(player_body.position + Vector3(0.0, 2.35, 0.0), msg, col)


func _set_esc_menu_open(open_state: bool) -> void:
	esc_menu_open = open_state
	if esc_menu_open:
		is_dash_running = false
		dash_run_dir = 0
		last_tap_dir = ""
	if hud_esc_overlay != null:
		hud_esc_overlay.visible = esc_menu_open
	if esc_menu_open:
		_sync_esc_menu_controls()


func _open_anim_viewer() -> void:
	is_dash_running = false
	dash_run_dir = 0
	if ResourceLoader.exists(ANIM_VIEWER_SCENE):
		get_tree().change_scene_to_file(ANIM_VIEWER_SCENE)
	else:
		_spawn_popup(player_body.position + Vector3(0.0, 2.2, 0.0), "找不到動畫編輯器場景!", Color(1.0, 0.4, 0.4))


func _set_esc_tab(tab_idx: int) -> void:
	esc_active_tab = clampi(tab_idx, 0, esc_tab_pages.size() - 1)
	for i in range(esc_tab_pages.size()):
		esc_tab_pages[i].visible = (i == esc_active_tab)
	for i in range(esc_tab_btns.size()):
		var active: bool = (i == esc_active_tab)
		_style_menu_button(
			esc_tab_btns[i],
			Color(0.16, 0.34, 0.48, 0.96) if active else Color(0.10, 0.13, 0.20, 0.92),
			Color(0.38, 0.90, 1.0, 0.98) if active else Color(0.26, 0.32, 0.44, 0.85),
			Color(0.98, 0.99, 1.0) if active else Color(0.72, 0.78, 0.88)
		)


func _toggle_world_layer(layer_key: String) -> void:
	match layer_key:
		"sky": layer_sky.visible = not layer_sky.visible
		"clouds": layer_clouds.visible = not layer_clouds.visible
		"highrise": layer_highrise.visible = not layer_highrise.visible
		"buildings": layer_buildings.visible = not layer_buildings.visible
		"props": layer_props_3d.visible = not layer_props_3d.visible
	_sync_esc_menu_controls()


func _toggle_camera_projection() -> void:
	cam_is_ortho = not cam_is_ortho
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL if cam_is_ortho else Camera3D.PROJECTION_PERSPECTIVE
	_sync_esc_menu_controls()


func _toggle_ol_armed() -> void:
	ol_armed = not ol_armed
	var mode_txt: String = "OL 持巨剪 (Armed)" if ol_armed else "OL 徒手 (Unarmed)"
	_spawn_popup(player_body.position + Vector3(0.0, 2.25, 0.0), mode_txt, Color(0.96, 0.42, 0.76))
	_apply_player_frame()
	_sync_esc_menu_controls()


func _reload_ol_sheets_action() -> void:
	_reload_ol_sheets()
	_spawn_popup(player_body.position + Vector3(0.0, 2.35, 0.0), "已熱重載 OL 序列圖!", Color(0.55, 1.0, 0.58))
	_apply_player_frame()


func _adjust_player_scale(delta_px: float) -> void:
	player_sprite.pixel_size = clampf(player_sprite.pixel_size + delta_px, 0.0075, 0.0200)
	_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "角色比例: %.4f (高 %.2fm)" % [player_sprite.pixel_size, 116.0 * player_sprite.pixel_size], Color(0.55, 0.92, 1.0))
	_apply_player_frame()
	_sync_esc_menu_controls()


func _reset_player_scale() -> void:
	player_sprite.pixel_size = 0.0120
	_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "角色比例重設: 0.0120 (高 1.39m)", Color(0.55, 0.92, 1.0))
	_apply_player_frame()
	_sync_esc_menu_controls()


func _trigger_test_hit() -> void:
	var cur_attr: int = int(party[active_idx]["strong_attr"])
	_damage_player(26.0, cur_attr, "測試傷害")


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
	if esc_menu_open:
		_update_hud()
		return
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
		if not moving:
			is_dash_running = false
			dash_run_dir = 0
		elif is_dash_running:
			if (dash_run_dir == 1 and dir_x < -0.05) or (dash_run_dir == -1 and dir_x > 0.05):
				is_dash_running = false
				dash_run_dir = 0
		var running := moving and (is_dash_running or Input.is_key_pressed(KEY_SHIFT))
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

	# Play OL Spine CLICK hit reaction when OL Spine standing portrait is active
	var is_ol_active: bool = (String(ch["id"]) == "ol")
	var is_broken: bool = bool(ch["broken"])
	if is_ol_active and not is_broken and hud_portrait_spine != null and hud_portrait_spine.has_animation("click"):
		hud_portrait_spine.play_oneshot("click", "idle", 0.05, 0.14)

	# Favored attribute damage builds Excitement!
	if src_attr == ch["strong_attr"]:
		_add_excitement(ch, 16.0)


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

	# Spine 4.2 Animated Standing Portrait for OL (立繪 1: idle loop + click on hit!)
	hud_portrait_spine = SpinePlayerScript.new()
	hud_portrait_spine.position = Vector2(-24, 148)
	hud_portrait_spine.size = Vector2(360, 620)
	hud_portrait_spine.z_index = 5
	hud_portrait_spine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if hud_portrait_spine.load_spine(OL_SPINE_JSON, OL_SPINE_ATLAS):
		hud_portrait_spine.set_animation("idle", true, 0.0)
	else:
		push_warning("[Akiba25D] Falling back to static OL standing portrait.")
	hud_layer.add_child(hud_portrait_spine)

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

	# Top-Right: Minimal [ESC] Menu Pill Button (replaces cluttered debug text block!)
	hud_menu_btn = Button.new()
	hud_menu_btn.text = "[ESC] 選單 / 設定"
	hud_menu_btn.position = Vector2(1118, 14)
	hud_menu_btn.size = Vector2(148, 34)
	hud_menu_btn.z_index = 12
	hud_menu_btn.focus_mode = Control.FOCUS_NONE
	hud_menu_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	hud_menu_btn.add_theme_font_size_override("font_size", 13)
	_style_menu_button(hud_menu_btn, Color(0.06, 0.09, 0.16, 0.86), Color(0.35, 0.85, 1.0, 0.85), Color(0.92, 0.97, 1.0))
	hud_menu_btn.pressed.connect(func() -> void: _set_esc_menu_open(not esc_menu_open))
	hud_layer.add_child(hud_menu_btn)

	# Center-Top Overdrive Banner
	hud_fever_banner = Label.new()
	hud_fever_banner.position = Vector2(280, 24)
	hud_fever_banner.add_theme_font_size_override("font_size", 22)
	hud_fever_banner.modulate = Color(1.0, 0.92, 0.32)
	hud_fever_banner.visible = false
	hud_layer.add_child(hud_fever_banner)

	_build_esc_menu()


func _build_esc_menu() -> void:
	hud_esc_overlay = ColorRect.new()
	hud_esc_overlay.color = Color(0.03, 0.04, 0.08, 0.64)
	hud_esc_overlay.position = Vector2.ZERO
	hud_esc_overlay.size = Vector2(1280, 720)
	hud_esc_overlay.z_index = 40
	hud_esc_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	hud_esc_overlay.visible = false
	hud_layer.add_child(hud_esc_overlay)

	var modal := _make_panel(Vector2(300, 110), Vector2(680, 500), Color(0.38, 0.88, 1.0, 0.92))
	modal.size = Vector2(680, 500)
	modal.z_index = 45
	modal.mouse_filter = Control.MOUSE_FILTER_STOP
	var m_st: StyleBoxFlat = modal.get_theme_stylebox("panel")
	if m_st != null:
		m_st.bg_color = Color(0.06, 0.08, 0.14, 0.96)
		m_st.set_corner_radius_all(10)
		m_st.set_content_margin_all(18)
	hud_esc_overlay.add_child(modal)

	var root_vb := VBoxContainer.new()
	root_vb.add_theme_constant_override("separation", 12)
	modal.add_child(root_vb)

	# ---- Modal Header ----
	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 10)
	root_vb.add_child(header)

	var title_vb := VBoxContainer.new()
	title_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_vb.add_theme_constant_override("separation", 2)
	header.add_child(title_vb)

	var title_lbl := Label.new()
	title_lbl.text = "系統選單 · 除錯與設定"
	title_lbl.add_theme_font_size_override("font_size", 19)
	title_lbl.add_theme_color_override("font_color", Color(0.96, 0.98, 1.0))
	title_vb.add_child(title_lbl)

	esc_stage_info_lbl = Label.new()
	esc_stage_info_lbl.add_theme_font_size_override("font_size", 12)
	esc_stage_info_lbl.add_theme_color_override("font_color", Color(0.62, 0.78, 0.94))
	title_vb.add_child(esc_stage_info_lbl)

	var close_btn := _make_menu_btn("✕", Vector2(34, 30))
	close_btn.pressed.connect(func() -> void: _set_esc_menu_open(false))
	header.add_child(close_btn)

	# ---- Category Tabs ----
	var tab_row := HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 8)
	root_vb.add_child(tab_row)

	esc_tab_btns.clear()
	esc_tab_pages.clear()
	var tab_titles: Array[String] = ["畫面與圖層", "角色與測試", "操作說明"]
	for i in range(tab_titles.size()):
		var tb := _make_menu_btn(tab_titles[i], Vector2(130, 32))
		tb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var idx: int = i
		tb.pressed.connect(func() -> void: _set_esc_tab(idx))
		tab_row.add_child(tb)
		esc_tab_btns.append(tb)

	var sep1 := HSeparator.new()
	root_vb.add_child(sep1)

	# ---- Tab Content Host ----
	var content_host := Control.new()
	content_host.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content_host.custom_minimum_size = Vector2(0, 290)
	root_vb.add_child(content_host)

	# === TAB 0: 畫面與圖層 ===
	var page_layers := VBoxContainer.new()
	page_layers.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_layers.add_theme_constant_override("separation", 12)
	content_host.add_child(page_layers)
	esc_tab_pages.append(page_layers)

	page_layers.add_child(_make_section_label("背景圖層開關（遊戲中也可直接按 1～5 切換）"))
	var layer_grid := GridContainer.new()
	layer_grid.columns = 2
	layer_grid.add_theme_constant_override("h_separation", 10)
	layer_grid.add_theme_constant_override("v_separation", 10)
	page_layers.add_child(layer_grid)

	esc_layer_btns.clear()
	var layer_defs: Array = [
		{"key": "sky", "label": "[1] 藍天背景"},
		{"key": "clouds", "label": "[2] 飄動雲朵"},
		{"key": "highrise", "label": "[3] 遠景高樓"},
		{"key": "buildings", "label": "[4] 2-3F 商店街"},
		{"key": "props", "label": "[5] 3D 街道物件"},
	]
	for ld_var in layer_defs:
		var ld: Dictionary = ld_var
		var lkey: String = String(ld["key"])
		var btn := _make_menu_btn(String(ld["label"]), Vector2(0, 36))
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.pressed.connect(func() -> void: _toggle_world_layer(lkey))
		layer_grid.add_child(btn)
		esc_layer_btns[lkey] = {"btn": btn, "label": String(ld["label"])}

	page_layers.add_child(_make_section_label("鏡頭投影設定"))
	esc_cam_btn = _make_menu_btn("[6] 鏡頭模式：3D 透視", Vector2(0, 38))
	esc_cam_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_cam_btn.pressed.connect(_toggle_camera_projection)
	page_layers.add_child(esc_cam_btn)

	# === TAB 1: 角色與測試 ===
	var page_char := VBoxContainer.new()
	page_char.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_char.add_theme_constant_override("separation", 12)
	content_host.add_child(page_char)
	esc_tab_pages.append(page_char)

	page_char.add_child(_make_section_label("角色狀態與外觀"))
	var char_row := HBoxContainer.new()
	char_row.add_theme_constant_override("separation", 10)
	page_char.add_child(char_row)

	esc_armed_btn = _make_menu_btn("[V] OL 持武：扛巨剪", Vector2(0, 38))
	esc_armed_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_armed_btn.pressed.connect(_toggle_ol_armed)
	char_row.add_child(esc_armed_btn)

	esc_broken_btn = _make_menu_btn("[P] 破衣模式：關", Vector2(0, 38))
	esc_broken_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_broken_btn.pressed.connect(_toggle_broken_clothes)
	char_row.add_child(esc_broken_btn)

	page_char.add_child(_make_section_label("角色顯示比例微調（快捷鍵 - / =）"))
	var scale_row := HBoxContainer.new()
	scale_row.add_theme_constant_override("separation", 8)
	page_char.add_child(scale_row)

	var scale_dec_btn := _make_menu_btn("－ 縮小", Vector2(96, 34))
	scale_dec_btn.pressed.connect(func() -> void: _adjust_player_scale(-0.0005))
	scale_row.add_child(scale_dec_btn)

	esc_scale_lbl = Label.new()
	esc_scale_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esc_scale_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	esc_scale_lbl.add_theme_font_size_override("font_size", 14)
	esc_scale_lbl.add_theme_color_override("font_color", Color(0.86, 0.94, 1.0))
	scale_row.add_child(esc_scale_lbl)

	var scale_inc_btn := _make_menu_btn("＋ 放大", Vector2(96, 34))
	scale_inc_btn.pressed.connect(func() -> void: _adjust_player_scale(+0.0005))
	scale_row.add_child(scale_inc_btn)

	var scale_rst_btn := _make_menu_btn("預設", Vector2(72, 34))
	scale_rst_btn.pressed.connect(_reset_player_scale)
	scale_row.add_child(scale_rst_btn)

	page_char.add_child(_make_section_label("快速測試功能"))
	var test_row := HBoxContainer.new()
	test_row.add_theme_constant_override("separation", 10)
	page_char.add_child(test_row)

	var hit_btn := _make_menu_btn("[T] 測試受擊（播立繪 CLICK）", Vector2(0, 38))
	hit_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hit_btn.pressed.connect(func() -> void:
		_set_esc_menu_open(false)
		_trigger_test_hit()
		_update_hud()
	)
	test_row.add_child(hit_btn)

	var reload_btn := _make_menu_btn("[B] 熱重載 OL 序列圖", Vector2(0, 38))
	reload_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reload_btn.pressed.connect(_reload_ol_sheets_action)
	test_row.add_child(reload_btn)

	var viewer_btn := _make_menu_btn("[F2] 開啟角色／怪物動畫檢視編輯器", Vector2(0, 38))
	viewer_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_style_menu_button(viewer_btn, Color(0.18, 0.28, 0.48, 0.96), Color(0.45, 0.85, 1.0, 0.96), Color(0.98, 0.99, 1.0))
	viewer_btn.pressed.connect(_open_anim_viewer)
	page_char.add_child(viewer_btn)

	# === TAB 2: 操作說明 ===
	var page_help := HBoxContainer.new()
	page_help.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_help.add_theme_constant_override("separation", 16)
	content_host.add_child(page_help)
	esc_tab_pages.append(page_help)

	var left_col := VBoxContainer.new()
	left_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_col.add_theme_constant_override("separation", 8)
	page_help.add_child(left_col)
	left_col.add_child(_make_section_label("戰鬥與移動"))
	for pair in [
		["WASD / 方向鍵", "走路（MOVE）"],
		["連按兩下移動鍵", "疾跑（RUN，按住持續跑）"],
		["Space", "跳躍"],
		["J / 滑鼠左鍵", "攻擊（三連斬）"],
		["Q / E", "切換角色（援護進場）"],
	]:
		left_col.add_child(_make_keybind_row(pair[0], pair[1]))

	var right_col := VBoxContainer.new()
	right_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_col.add_theme_constant_override("separation", 8)
	page_help.add_child(right_col)
	right_col.add_child(_make_section_label("系統與除錯快捷鍵"))
	for pair2 in [
		["ESC", "開啟 / 關閉系統選單"],
		["F2", "角色／怪物動畫編輯器"],
		["P / V", "破衣切換 / OL 持武切換"],
		["1 ～ 5 / 6", "背景圖層 / 鏡頭切換"],
		["- / =", "調整角色顯示比例"],
		["T / B / R", "測試受擊 / 重載圖 / 重置"],
		["H", "隱藏 / 顯示右上選單鈕"],
	]:
		right_col.add_child(_make_keybind_row(pair2[0], pair2[1]))

	var sep2 := HSeparator.new()
	root_vb.add_child(sep2)

	# ---- Modal Footer ----
	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 10)
	root_vb.add_child(footer)

	var reset_btn := _make_menu_btn("[R] 重置關卡", Vector2(126, 36))
	reset_btn.pressed.connect(func() -> void:
		_reset_stage()
		_set_esc_menu_open(false)
		_update_hud()
	)
	footer.add_child(reset_btn)

	var footer_viewer_btn := _make_menu_btn("[F2] 動畫編輯器", Vector2(138, 36))
	_style_menu_button(footer_viewer_btn, Color(0.18, 0.28, 0.48, 0.96), Color(0.45, 0.85, 1.0, 0.96), Color(0.98, 0.99, 1.0))
	footer_viewer_btn.pressed.connect(_open_anim_viewer)
	footer.add_child(footer_viewer_btn)

	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	footer.add_child(spacer)

	var quit_btn := _make_menu_btn("結束遊戲", Vector2(116, 36))
	_style_menu_button(quit_btn, Color(0.32, 0.10, 0.16, 0.94), Color(0.95, 0.36, 0.45, 0.92), Color(1.0, 0.88, 0.90))
	quit_btn.pressed.connect(func() -> void: get_tree().quit())
	footer.add_child(quit_btn)

	var resume_btn := _make_menu_btn("繼續遊戲 (ESC)", Vector2(150, 36))
	_style_menu_button(resume_btn, Color(0.14, 0.40, 0.56, 0.96), Color(0.42, 0.92, 1.0, 0.98), Color(1.0, 1.0, 1.0))
	resume_btn.pressed.connect(func() -> void: _set_esc_menu_open(false))
	footer.add_child(resume_btn)

	_set_esc_tab(0)
	_sync_esc_menu_controls()


func _make_section_label(text: String) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 13)
	lbl.add_theme_color_override("font_color", Color(0.56, 0.88, 1.0))
	return lbl


func _make_keybind_row(key_txt: String, desc_txt: String) -> HBoxContainer:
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


func _make_menu_btn(text: String, min_sz: Vector2) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.custom_minimum_size = min_sz
	btn.focus_mode = Control.FOCUS_NONE
	btn.mouse_filter = Control.MOUSE_FILTER_STOP
	btn.add_theme_font_size_override("font_size", 13)
	_style_menu_button(btn, Color(0.12, 0.16, 0.24, 0.95), Color(0.36, 0.46, 0.62, 0.9), Color(0.90, 0.94, 0.98))
	return btn


func _style_menu_button(btn: Button, bg_col: Color, border_col: Color, text_col: Color) -> void:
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


func _style_toggle_btn(btn: Button, is_on: bool, on_bg: Color, on_border: Color) -> void:
	if is_on:
		_style_menu_button(btn, on_bg, on_border, Color(0.98, 0.99, 1.0))
	else:
		_style_menu_button(btn, Color(0.12, 0.15, 0.22, 0.94), Color(0.32, 0.38, 0.50, 0.85), Color(0.68, 0.74, 0.84))


func _sync_esc_menu_controls() -> void:
	if hud_esc_overlay == null:
		return
	var vis_map: Dictionary = {
		"sky": layer_sky.visible,
		"clouds": layer_clouds.visible,
		"highrise": layer_highrise.visible,
		"buildings": layer_buildings.visible,
		"props": layer_props_3d.visible,
	}
	for lkey_var in esc_layer_btns.keys():
		var lkey: String = String(lkey_var)
		var entry: Dictionary = esc_layer_btns[lkey]
		var btn: Button = entry["btn"]
		var is_on: bool = bool(vis_map.get(lkey, true))
		btn.text = "%s：%s" % [String(entry["label"]), "開" if is_on else "關"]
		_style_toggle_btn(btn, is_on, Color(0.12, 0.34, 0.38, 0.95), Color(0.32, 0.88, 0.92, 0.95))

	if esc_cam_btn != null:
		esc_cam_btn.text = "[6] 鏡頭投影：%s" % ("正交 (Orthographic)" if cam_is_ortho else "3D 透視 (Perspective)")
		_style_toggle_btn(esc_cam_btn, not cam_is_ortho, Color(0.14, 0.28, 0.46, 0.95), Color(0.42, 0.78, 1.0, 0.95))

	if esc_armed_btn != null:
		esc_armed_btn.text = "[V] OL 持武：%s" % ("扛巨剪" if ol_armed else "徒手")
		_style_toggle_btn(esc_armed_btn, ol_armed, Color(0.36, 0.18, 0.36, 0.95), Color(0.96, 0.45, 0.78, 0.95))

	if esc_broken_btn != null:
		esc_broken_btn.text = "[P] 破衣模式：%s" % ("開" if broken_clothes_enabled else "關")
		_style_toggle_btn(esc_broken_btn, broken_clothes_enabled, Color(0.56, 0.14, 0.34, 0.95), Color(1.0, 0.48, 0.78, 0.95))

	if esc_scale_lbl != null and player_sprite != null:
		esc_scale_lbl.text = "%.4f（高約 %.2fm）" % [player_sprite.pixel_size, 116.0 * player_sprite.pixel_size]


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
	var is_ol_port: bool = (String(ch["id"]) == "ol")
	var is_broken: bool = bool(ch["broken"])
	var use_ol_spine: bool = (is_ol_port and not is_broken and hud_portrait_spine != null and hud_portrait_spine.has_animation("idle"))
	if hud_portrait_spine != null:
		hud_portrait_spine.visible = use_ol_spine
	hud_portrait.visible = not use_ol_spine
	if not use_ol_spine:
		var pkey: String = String(ch["id"]) + ("_broken" if is_broken else "_normal")
		hud_portrait.texture = portrait_tex.get(pkey, null)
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
	var ex_val: float = 100.0 if fever_timer > 0.0 else float(ch["excitement"])
	hud_ex_bar.value = ex_val
	hud_ex_val_lbl.text = "%d%%" % int(ex_val)
	hud_status_lbl.text = "屬性優勢: %s   |   屬性劣勢: %s" % [
		Roster.attr_label(ch["strong_attr"]), Roster.attr_label(ch["weak_attr"])
	]
	var prev_ch := party[(active_idx + 2) % 3]
	var next_ch := party[(active_idx + 1) % 3]
	hud_party_lbl.text = "[Q] 切 %s(%d%%)  |  [E] 切 %s(%d%%)  |  [T] 測試受擊" % [
		prev_ch["name"], int(prev_ch["hp"]), next_ch["name"], int(next_ch["hp"])
	]

	hud_fever_banner.visible = (fever_timer > 0.0)
	if fever_timer > 0.0:
		hud_fever_banner.text = "★ 超載覺醒：%s (%.1fs) ★" % [ch["virtue_name"], fever_timer]

	if esc_menu_open and esc_stage_info_lbl != null:
		esc_stage_info_lbl.text = "第一大關：秋葉原街道 (2.5D/3D 混合架構 · 座標 X=%.1f Z=%.1f)" % [
			player_body.position.x, player_body.position.z
		]
