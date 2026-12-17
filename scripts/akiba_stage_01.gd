extends Node3D
class_name AkibaStage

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
##   - Module split (2026-12-11), this script keeps game state, input, player, combat & camera:
##       stage/stage_world.gd   環境／相機／五層背景與 3D 街道物件 (static)
##       stage/stage_enemies.gd 三屬性敵人 AI、頭頂標籤、閃光彈
##       stage/stage_vfx.gd     3D 火花粒子與衝擊波圈
##       stage/stage_hud.gd     HUD 立繪／量表／浮動文字 (CanvasLayer)
##       stage/stage_esc_menu.gd ESC 系統選單 (StageHud 的子節點)
##       stage/stage_ui_kit.gd  共用按鈕／面板／量表樣式 (static)

const Roster = preload("res://scripts/character_roster.gd")

const FINA_DIR := "res://assets/sprites/fina/"
const OL_DIR   := "res://assets/sprites/ol_43head/"
const OL_RIG2D_JSON := "res://assets/rig2d/ol/OL.rig2d.json"  # rig2d 骨骼立繪（E:\claude\rig2d 製作）
const ANIM_VIEWER_SCENE := "res://scenes/anim_viewer.tscn"
const DOUBLE_TAP_WINDOW := 0.28

const FINA_FRAME_PX := 200
const FINA_FOOT_OFFSET_PX := 56.0
const OL_FRAME_PX := 240
const OL_FOOT_OFFSET_PX := 88.0  # floor y=208 - center y=120 -> heels flush at Y=0.0

# Pixel-perfect rendering: 3D world -> 640x360 SubViewport -> NEAREST 2x upscale (HUD stays full-res)
const RENDER_SCALE := 2
const WORLD_PX := 0.0120           # world meters per low-res pixel at the player lane == OL/Fina pixel_size
const CAMERA_FOV := 26.26          # see StageWorld.setup_environment_and_camera for the derivation
const CAMERA_ORTHO_SIZE := 4.32    # 360 px * 0.012 m
const ALLOW_SCALE_TWEAK := false   # [-]/[=] scale tweak breaks the 1:1 texel mapping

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
var world_view_layer: CanvasLayer
var world_view: SubViewportContainer
var world_viewport: SubViewport
var cam_is_ortho: bool = false
var cam_x: float = 0.0
var cam_trauma: float = 0.0
var cam_kick_x: float = 0.0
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
var ol_combat_stay: bool = true
var stay2_frame_timer: float = 0.0
var player_vy: float = 0.0
var player_on_ground: bool = true
var jump_air_time: float = 0.0
var land_squash_timer: float = 0.0
var is_dash_running: bool = false
var dash_run_dir: int = 0
var last_tap_dir: String = ""
var last_tap_time: float = -10.0
const COMBO_WINDOW := 2.65
const COMBO_ASSIST_WINDOW := 3.20
const HURT_MOVE_CANCEL_MIN_T := 0.05  # Brief 50ms flash before held movement cancels hurt; new key/action cancels immediately

var invuln_timer: float = 0.0
var jump_buffer_timer: float = 0.0
var atk_buffer_timer: float = 0.0
var hurt_elapsed: float = 0.0
var reversal_window_timer: float = 0.0
var stage_cleared: bool = false
var _hud_dirty: bool = true
var _fever_hud_tick: float = 0.0
var _esc_info_tick: float = 0.0

# Fighting-Game Style Combo System
var combo_count: int = 0
var combo_max: int = 0
var combo_total_dmg: float = 0.0
var combo_timer: float = 0.0
var combo_max_timer: float = COMBO_WINDOW
var combo_rank_idx: int = -1
var combo_last_callout: String = ""
var combo_broken_flash: bool = false

# 3-Character Party, Switch Assist, Excitement & Fever Buff
var party: Array[Dictionary] = []
var active_idx: int = 0
var switch_cd: float = 0.0
var fever_timer: float = 0.0
var broken_clothes_enabled: bool = false
var esc_menu_open: bool = false

# 3-Hit Combo & Hurt-Guard State
var atk_active: bool = false
var atk_style: String = "atk1"
var atk_stage: int = 0
var atk_queued: bool = false
var atk_frame_timer: float = 0.0
var last_atk_hit_frame: int = -1
var hurt_active: bool = false
var hurt_frame_timer: float = 0.0
var hurt_knockback_dir: float = -1.0

# Stage Modules (enemies & projectiles / 3D VFX / SFX / HUD & popups / ESC menu)
var enemy_mgr: StageEnemies
var vfx: StageVfx
var sfx: StageSfx
var hud: StageHud
var esc_menu: StageEscMenu


func _ready() -> void:
	_ensure_input_actions()
	party = Roster.create_default_party()
	_load_all_assets()
	_build_world_view()
	camera = StageWorld.setup_environment_and_camera(self, world_viewport)
	_build_world_layers()
	_build_player()
	enemy_mgr = StageEnemies.new()
	enemy_mgr.name = "StageEnemies"
	enemy_mgr.stage = self
	add_child(enemy_mgr)
	enemy_mgr.spawn_stage_enemies()
	vfx = StageVfx.new()
	vfx.name = "StageVfx"
	add_child(vfx)
	sfx = StageSfx.new()
	sfx.name = "StageSfx"
	add_child(sfx)
	_build_hud()
	_hud_dirty = true
	_update_hud()
	print("[Akiba25D] Prototype Ready! 2.5D/3D Hybrid Street + InputMap + Fixed Physics + Telegraph/i-frames + SFX.")


func _ensure_input_actions() -> void:
	_bind_action("move_left", [KEY_A, KEY_LEFT], [JOY_BUTTON_DPAD_LEFT], JOY_AXIS_LEFT_X, -1.0)
	_bind_action("move_right", [KEY_D, KEY_RIGHT], [JOY_BUTTON_DPAD_RIGHT], JOY_AXIS_LEFT_X, 1.0)
	_bind_action("move_up", [KEY_W, KEY_UP], [JOY_BUTTON_DPAD_UP], JOY_AXIS_LEFT_Y, -1.0)
	_bind_action("move_down", [KEY_S, KEY_DOWN], [JOY_BUTTON_DPAD_DOWN], JOY_AXIS_LEFT_Y, 1.0)
	_bind_action("run_hold", [KEY_SHIFT], [JOY_BUTTON_LEFT_STICK])
	_bind_action("jump", [KEY_SPACE], [JOY_BUTTON_A])
	_bind_action("attack", [KEY_J], [JOY_BUTTON_X], -1, 0.0, [MOUSE_BUTTON_LEFT])
	_bind_action("attack2", [KEY_K], [JOY_BUTTON_Y], -1, 0.0, [MOUSE_BUTTON_RIGHT])
	_bind_action("switch_prev", [KEY_Q], [JOY_BUTTON_LEFT_SHOULDER])
	_bind_action("switch_next", [KEY_E], [JOY_BUTTON_RIGHT_SHOULDER])
	_bind_action("pause_menu", [KEY_ESCAPE], [JOY_BUTTON_START])


func _bind_action(
	action_name: String, keys: Array, joy_btns: Array = [],
	joy_axis: int = -1, joy_axis_val: float = 0.0, mouse_btns: Array = []
) -> void:
	if InputMap.has_action(action_name):
		return
	InputMap.add_action(action_name, 0.22)
	for kc_var in keys:
		var ev := InputEventKey.new()
		ev.keycode = int(kc_var)
		InputMap.action_add_event(action_name, ev)
	for jb_var in joy_btns:
		var jev := InputEventJoypadButton.new()
		jev.button_index = int(jb_var)
		InputMap.action_add_event(action_name, jev)
	if joy_axis >= 0:
		var jmv := InputEventJoypadMotion.new()
		jmv.axis = joy_axis
		jmv.axis_value = joy_axis_val
		InputMap.action_add_event(action_name, jmv)
	for mb_var in mouse_btns:
		var mev := InputEventMouseButton.new()
		mev.button_index = int(mb_var)
		InputMap.action_add_event(action_name, mev)


func mark_hud_dirty() -> void:
	_hud_dirty = true


func add_cam_trauma(amount: float, kick_x: float = 0.0) -> void:
	cam_trauma = minf(1.0, cam_trauma + amount)
	if absf(kick_x) > 0.001:
		cam_kick_x = clampf(cam_kick_x + kick_x, -0.35, 0.35)


func _load_all_assets() -> void:
	for k in [
		"armed_stay_right", "armed_stay_left",
		"armed_move_right", "armed_move_left",
		"armed_run_right", "armed_run_left",
		"atk_combo_right", "atk_combo_left",
	]:
		fina_sheets[k] = StageWorld.load_tex(FINA_DIR + k + "_200px.png")

	_reload_ol_sheets()


# Snappy action-game timing: Windup 0..7 = 0.175s total (instant crouch -> explosive upward rip!),
# Hit 1 Rising Uppercut (8..11) = 0.165s, Hit 2 Fan Ground Cleave (12..14) = 0.20s, Hit 3 Thrust (15..18) = 0.34s
const OL_ATK1_DURS: Array[float] = [
	0.024, 0.022, 0.022, 0.024, 0.022, 0.020, 0.018, 0.024,
	0.036, 0.036, 0.048, 0.048,
	0.036, 0.110, 0.052,
	0.042, 0.115, 0.055, 0.125,
]
const OL_ATK2_DURS: Array[float] = [
	0.045, 0.055, 0.050, 0.085, 0.065, 0.055,
	0.055, 0.085, 0.105, 0.060, 0.095, 0.095, 0.065, 0.050, 0.055,
	0.065, 0.095, 0.085, 0.060, 0.055, 0.055,
]
const OL_HURT_DURS: Array[float] = [
	0.055, 0.085, 0.105, 0.105, 0.110, 0.100, 0.085, 0.110,
]
const OL_STAY2_DURS: Array[float] = [
	0.095, 0.085, 0.075, 0.075, 0.085, 0.105,
	0.125, 0.115,
	0.075, 0.070, 0.075, 0.125,
	0.115, 0.115, 0.110, 0.105,
]

func _reload_ol_sheets(force_disk: bool = false) -> void:
	for ok in [
		"stay_armed_right", "stay_armed_left",
		"stay2_armed_right", "stay2_armed_left",
		"stay_unarmed_right", "stay_unarmed_left",
		"move_armed_right", "move_armed_left",
		"move_unarmed_right", "move_unarmed_left",
		"run_armed_right", "run_armed_left",
		"run_unarmed_right", "run_unarmed_left",
		"atk1_armed_right", "atk1_armed_left",
		"atk2_armed_right", "atk2_armed_left",
		"hurt_armed_right", "hurt_armed_left",
		"jump_armed_right", "jump_armed_left",
	]:
		ol_sheets[ok] = StageWorld.load_tex(OL_DIR + "ol_" + ok + "_240px.png", force_disk)

	for ek in ["camera", "bruiser", "trapper"]:
		enemy_sheets[ek] = StageWorld.load_tex("res://assets/sprites/enemy_%s.png" % ek, force_disk)

	for ch in party:
		portrait_tex[ch["id"] + "_normal"] = StageWorld.load_tex(ch["portrait_normal"], force_disk)
		portrait_tex[ch["id"] + "_broken"] = StageWorld.load_tex(ch["portrait_broken"], force_disk)


# ==============================================================================
# MULTI-LAYER AKIHABARA PIXEL BACKGROUND + REAL 3D STREET OBJECTS! (built in stage/stage_world.gd)
# ==============================================================================
## 3D 世界改畫到低解析度 SubViewport（640x360），再用 NEAREST 整數放大到 1280x720。
## SubViewport 沿用主場景的 World3D，所以所有 3D 節點不用搬家，只要把相機放進來；HUD 仍是全解析度。
func _build_world_view() -> void:
	world_view_layer = CanvasLayer.new()
	world_view_layer.name = "WorldViewLayer"
	world_view_layer.layer = -1  # always behind StageHud (layer 1)
	add_child(world_view_layer)

	world_view = SubViewportContainer.new()
	world_view.name = "WorldView"
	world_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	world_view.stretch = true
	world_view.stretch_shrink = RENDER_SCALE
	world_view.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	world_view.mouse_filter = Control.MOUSE_FILTER_IGNORE  # keep mouse clicks flowing to _unhandled_input (attack)
	world_view_layer.add_child(world_view)

	world_viewport = SubViewport.new()
	world_viewport.name = "WorldViewport"
	world_viewport.handle_input_locally = false
	world_viewport.msaa_3d = Viewport.MSAA_DISABLED
	world_viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	world_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	world_view.add_child(world_viewport)


func render_scale() -> int:
	return world_view.stretch_shrink if world_view != null else 1


func _toggle_pixel_perfect() -> void:
	if world_view == null:
		return
	world_view.stretch_shrink = 1 if world_view.stretch_shrink == RENDER_SCALE else RENDER_SCALE
	var on: bool = (world_view.stretch_shrink == RENDER_SCALE)
	var msg: String = "像素完美渲染：開（640x360 x2）" if on else "像素完美渲染：關（1280x720 原生）"
	_spawn_popup(player_body.position + Vector3(0.0, 2.3, 0.0), msg, Color(0.55, 0.92, 1.0))


## 讓角色圖的世界座標對齊低解析度像素格（只對齊 X/Y；Z 是景深玩法，不動）
func _px_snap_offset(v: float) -> float:
	return snappedf(v, WORLD_PX) - v


func _build_world_layers() -> void:
	var w: Dictionary = StageWorld.build_layers(self)
	layer_sky = w["sky"]
	layer_clouds = w["clouds"]
	layer_highrise = w["highrise"]
	layer_buildings = w["buildings"]
	layer_props_3d = w["props"]
	sky_sprite = w["sky_sprite"]
	cloud_nodes.assign(w["cloud_nodes"])


# ==============================================================================
# PLAYABLE HERO (Fina 巨斧兔女 v19 200x200 Sprite3D inside CharacterBody3D)
# ==============================================================================
func _build_player() -> void:
	player_body = CharacterBody3D.new()
	player_body.position = Vector3(-4.0, 0.0, 0.2)
	add_child(player_body)

	var col_shape := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.30
	cap.height = 1.35
	col_shape.shape = cap
	col_shape.position = Vector3(0.0, 0.675, 0.0)
	player_body.add_child(col_shape)

	player_sprite = Sprite3D.new()
	player_sprite.pixel_size = WORLD_PX  # OL 116px -> ~1.39m (~71% of 1.95m vending machine); locked 1:1 to the low-res pixel grid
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
	player_shadow = StageWorld.make_ground_disc(0.43, Color(0.03, 0.04, 0.08, 0.52))
	player_shadow.position = Vector3(0.0, 0.02, 0.0)
	player_body.add_child(player_shadow)

	# Character Slot Accent Ring / Fever Aura on floor!
	player_aura = StageWorld.make_ground_ring(0.54, party[active_idx]["accent"])
	player_aura.position = Vector3(0.0, 0.03, 0.0)
	player_body.add_child(player_aura)

	_apply_player_frame()


# ==============================================================================
# 3-ATTRIBUTE TEST ENEMIES (射擊 Ranged / 格鬥 Bruiser / 干擾 Trapper) -> stage/stage_enemies.gd
# ==============================================================================
# ==============================================================================
# INPUT & CHARACTER TAG-IN SWITCH WITH ASSIST ENTRY ATTACK (Q / E)
# ==============================================================================
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause_menu"):
		_set_esc_menu_open(not esc_menu_open)
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F2:
		_open_anim_viewer()
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F3:
		_toggle_pixel_perfect()
		return
	if esc_menu_open:
		return

	# Double-tap movement action -> enter RUN state until movement stops or reverses!
	# Any fresh movement input also cancels hurt animation immediately!
	var tap_dir: String = ""
	if event.is_action_pressed("move_right"): tap_dir = "right"
	elif event.is_action_pressed("move_left"): tap_dir = "left"
	elif event.is_action_pressed("move_up"): tap_dir = "up"
	elif event.is_action_pressed("move_down"): tap_dir = "down"
	if tap_dir != "":
		if hurt_active:
			_cancel_hurt(true)
			if tap_dir == "right": facing = "right"
			elif tap_dir == "left": facing = "left"
		var now_s: float = Time.get_ticks_msec() * 0.001
		if tap_dir == last_tap_dir and (now_s - last_tap_time) <= DOUBLE_TAP_WINDOW:
			is_dash_running = true
			dash_run_dir = 1 if tap_dir == "right" else (-1 if tap_dir == "left" else 0)
			last_tap_dir = ""
			if player_on_ground and player_body != null:
				_spawn_3d_ring(Vector3(player_body.position.x, 0.04, player_body.position.z), 0.18, 0.85, 0.20, Color(0.75, 0.90, 1.0))
				if sfx != null:
					sfx.play("dash", 0.08, -11.0)
		else:
			last_tap_dir = tap_dir
			last_tap_time = now_s
		return

	if event.is_action_pressed("attack"):
		_trigger_attack("atk1")
		mark_hud_dirty()
		return
	if event.is_action_pressed("attack2"):
		_trigger_attack("atk2")
		mark_hud_dirty()
		return
	if event.is_action_pressed("switch_prev"):
		_switch_character(-1)
		mark_hud_dirty()
		return
	if event.is_action_pressed("switch_next"):
		_switch_character(+1)
		mark_hud_dirty()
		return
	if event.is_action_pressed("jump"):
		if hurt_active:
			_cancel_hurt(true)
		jump_buffer_timer = 0.12
		_try_consume_jump_buffer()
		return

	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_T:
				_trigger_test_hit()
			KEY_P:
				_toggle_broken_clothes()
			KEY_V:
				_toggle_ol_armed()
			KEY_B:
				_reload_ol_sheets_action()
			KEY_M:
				_toggle_sfx()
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
				if hud != null and hud.hud_menu_btn != null:
					hud.hud_menu_btn.visible = not hud.hud_menu_btn.visible
		mark_hud_dirty()


func _cancel_hurt(grant_reversal: bool = true) -> void:
	if not hurt_active:
		return
	hurt_active = false
	hurt_frame_timer = 0.0
	hurt_elapsed = 0.0
	anim_state = "armed_stay"
	cur_frame = 0
	anim_timer = 0.0
	if grant_reversal:
		reversal_window_timer = 0.45


func _try_consume_jump_buffer() -> void:
	if jump_buffer_timer > 0.0 and player_on_ground and not atk_active:
		if hurt_active:
			_cancel_hurt(true)
		jump_buffer_timer = 0.0
		player_vy = JUMP_VEL
		player_on_ground = false
		jump_air_time = 0.0
		land_squash_timer = 0.0
		_spawn_3d_ring(Vector3(player_body.position.x, 0.04, player_body.position.z), 0.25, 0.95, 0.22, Color(0.95, 0.95, 1.0))
		if sfx != null:
			sfx.play("jump", 0.06, -10.0)


static func get_combo_rank(hits: int) -> Dictionary:
	if hits >= 25:
		return {"idx": 5, "code": "SSS", "name": "GODLIKE!!!", "mult": 1.50, "col": Color(1.00, 0.90, 0.34)}
	if hits >= 16:
		return {"idx": 4, "code": "SS", "name": "SAVAGE!!!", "mult": 1.35, "col": Color(1.00, 0.30, 0.66)}
	if hits >= 10:
		return {"idx": 3, "code": "S", "name": "BRUTAL!!", "mult": 1.25, "col": Color(1.00, 0.52, 0.22)}
	if hits >= 6:
		return {"idx": 2, "code": "A", "name": "GREAT!!", "mult": 1.15, "col": Color(1.00, 0.86, 0.28)}
	if hits >= 3:
		return {"idx": 1, "code": "B", "name": "NICE!", "mult": 1.08, "col": Color(0.32, 0.92, 1.00)}
	return {"idx": 0, "code": "C", "name": "GOOD", "mult": 1.00, "col": Color(0.76, 0.94, 1.00)}


func _register_combo_hits(hits_added: int, dmg_added: float, callout: String, is_assist: bool) -> void:
	if hits_added <= 0:
		return
	var prev_rank: int = combo_rank_idx
	combo_count += hits_added
	combo_max = maxi(combo_max, combo_count)
	combo_total_dmg += dmg_added
	combo_max_timer = COMBO_ASSIST_WINDOW if is_assist else COMBO_WINDOW
	combo_timer = combo_max_timer
	combo_broken_flash = false
	var rank: Dictionary = get_combo_rank(combo_count)
	combo_rank_idx = int(rank["idx"])
	var final_callout: String = callout
	if final_callout == "" and combo_count == 1:
		final_callout = "FIRST ATTACK!"
	combo_last_callout = final_callout
	if combo_rank_idx > prev_rank and combo_rank_idx >= 1 and sfx != null:
		sfx.play("rank_up", 0.03, -7.5)
	if hud != null:
		hud.on_combo_hit(combo_count, combo_total_dmg, combo_max, rank, final_callout, combo_rank_idx > prev_rank)


func _end_combo(broken: bool) -> void:
	if combo_count <= 0:
		return
	var final_hits: int = combo_count
	var final_dmg: float = combo_total_dmg
	combo_count = 0
	combo_total_dmg = 0.0
	combo_timer = 0.0
	combo_rank_idx = -1
	combo_last_callout = ""
	combo_broken_flash = broken
	if broken and final_hits >= 2 and sfx != null:
		sfx.play("combo_break", 0.04, -8.5)
	if hud != null:
		hud.on_combo_end(broken, final_hits, final_dmg, combo_max)


func _toggle_sfx() -> void:
	if sfx == null:
		return
	sfx.enabled = not sfx.enabled
	var msg: String = "戰鬥音效：開啟" if sfx.enabled else "戰鬥音效：靜音"
	_spawn_popup(player_body.position + Vector3(0.0, 2.25, 0.0), msg, Color(0.65, 0.92, 1.0))
	_sync_esc_menu_controls()


func _reset_stage() -> void:
	party = Roster.create_default_party()
	for ch in party:
		ch["broken"] = broken_clothes_enabled
	active_idx = 0
	fever_timer = 0.0
	invuln_timer = 0.0
	jump_buffer_timer = 0.0
	atk_buffer_timer = 0.0
	hurt_elapsed = 0.0
	reversal_window_timer = 0.0
	stage_cleared = false
	combo_count = 0
	combo_max = 0
	combo_total_dmg = 0.0
	combo_timer = 0.0
	combo_rank_idx = -1
	combo_last_callout = ""
	combo_broken_flash = false
	atk_active = false
	hurt_active = false
	is_dash_running = false
	dash_run_dir = 0
	last_tap_dir = ""
	player_body.position = Vector3(-4.0, 0.0, 0.2)
	player_vy = 0.0
	player_on_ground = true
	jump_air_time = 0.0
	land_squash_timer = 0.0
	enemy_mgr.clear_projectiles()
	enemy_mgr.spawn_stage_enemies()
	if vfx != null:
		vfx.clear_all()
	if hud != null:
		hud.reset_combo_ui()
	if hud.hud_portrait_rig != null and hud.hud_portrait_rig.has_animation("idle"):
		hud.hud_portrait_rig.set_animation("idle", true, 0.0)
	_sync_active_visuals()
	mark_hud_dirty()
	_spawn_popup(player_body.position + Vector3(0.0, 2.2, 0.0), "關卡重置!", Color(0.55, 0.96, 1.0))


func _toggle_broken_clothes() -> void:
	broken_clothes_enabled = not broken_clothes_enabled
	for ch in party:
		ch["broken"] = broken_clothes_enabled
	if not broken_clothes_enabled and hud.hud_portrait_rig != null and hud.hud_portrait_rig.has_animation("idle"):
		hud.hud_portrait_rig.set_animation("idle", true, 0.08)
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
	if esc_menu != null:
		esc_menu.visible = esc_menu_open
	if esc_menu_open:
		_sync_esc_menu_controls()


func _open_anim_viewer() -> void:
	is_dash_running = false
	dash_run_dir = 0
	if ResourceLoader.exists(ANIM_VIEWER_SCENE):
		get_tree().change_scene_to_file(ANIM_VIEWER_SCENE)
	else:
		_spawn_popup(player_body.position + Vector3(0.0, 2.2, 0.0), "找不到動畫編輯器場景!", Color(1.0, 0.4, 0.4))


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
	_reload_ol_sheets(true)
	_spawn_popup(player_body.position + Vector3(0.0, 2.35, 0.0), "已熱重載 OL 序列圖!", Color(0.55, 1.0, 0.58))
	_apply_player_frame()


## 像素完美模式下角色比例固定為 WORLD_PX（1 圖像素 = 1 低解析度像素），微調會破壞整數倍，所以預設停用。
## 要恢復自由微調：把 ALLOW_SCALE_TWEAK 改成 true。
func _adjust_player_scale(delta_px: float) -> void:
	if not ALLOW_SCALE_TWEAK:
		_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "像素完美模式：角色比例固定 %.4f（1 圖像素 = 1 畫面像素）" % WORLD_PX, Color(0.55, 0.92, 1.0))
		return
	player_sprite.pixel_size = clampf(player_sprite.pixel_size + delta_px, 0.0075, 0.0200)
	_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "角色比例: %.4f (高 %.2fm)" % [player_sprite.pixel_size, 116.0 * player_sprite.pixel_size], Color(0.55, 0.92, 1.0))
	_apply_player_frame()
	_sync_esc_menu_controls()


func _reset_player_scale() -> void:
	player_sprite.pixel_size = WORLD_PX
	_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "角色比例重設: 0.0120 (高 1.39m)", Color(0.55, 0.92, 1.0))
	_apply_player_frame()
	_sync_esc_menu_controls()


func _trigger_test_hit() -> void:
	var cur_attr: int = int(party[active_idx]["strong_attr"])
	_damage_player(26.0, cur_attr, "測試傷害", true)


func _switch_character(step: int) -> void:
	if switch_cd > 0.0:
		return
	active_idx = (active_idx + step + party.size()) % party.size()
	switch_cd = 0.45
	var ch := party[active_idx]
	_sync_active_visuals()
	mark_hud_dirty()

	# TAG-IN ASSIST ENTRY ATTACK! Incoming character surges forward with immediate entry slash!
	var fwd := 1.0 if facing == "right" else -1.0
	player_body.position.x = clampf(player_body.position.x + fwd * 0.9, LANE_MIN_X, LANE_MAX_X)
	if hurt_active:
		_cancel_hurt(true)
	invuln_timer = maxf(invuln_timer, 0.30)  # Brief tag-in grace i-frames
	atk_active = true
	atk_stage = 1
	atk_queued = false
	cur_frame = 1  # Jump straight into active horizontal sweep frame for snappy Assist Entry feel!
	atk_frame_timer = 0.0
	last_atk_hit_frame = -1
	add_cam_trauma(0.50, fwd * 0.12)
	if sfx != null:
		sfx.play("switch", 0.04, -7.0)

	var p := player_body.position
	var tag_theme: String = StageVfx.theme_for_char(String(ch["id"]), true, fever_timer > 0.0)
	_spawn_3d_ring(Vector3(p.x, 0.05, p.z), 0.35, 2.35, 0.30, ch["accent"])
	vfx.spawn_slash_combo(p, facing, "horiz", tag_theme)
	_spawn_popup(p + Vector3(0.0, 2.25, 0.0), "援護進場! %s" % ch["name"], ch["accent"])
	# Immediate assist entry strike damage!
	_perform_player_hitbox(24.0, 3.2, 1.35, true, true)


func _sync_active_visuals() -> void:
	var ch := party[active_idx]
	player_sprite.modulate = ch["tint"] if not ch["broken"] else Color(1.06, 0.90, 0.96, 1.0)
	var mat: StandardMaterial3D = player_aura.material_override
	var col: Color = Color(1.0, 0.88, 0.25) if fever_timer > 0.0 else ch["accent"]
	mat.albedo_color = Color(col.r, col.g, col.b, 0.82)


func _trigger_attack(style: String = "atk1") -> void:
	# Hurt animation can be cancelled immediately by attack input (grants brief reversal window!)
	if hurt_active:
		_cancel_hurt(true)
		var move_x: float = Input.get_axis("move_left", "move_right")
		if move_x > 0.1: facing = "right"
		elif move_x < -0.1: facing = "left"
	if not atk_active:
		atk_buffer_timer = 0.0
		atk_active = true
		atk_style = style
		atk_stage = 1
		atk_queued = false
		anim_state = "atk_combo"
		cur_frame = 0
		atk_frame_timer = 0.0
		last_atk_hit_frame = -1
	elif atk_stage < 3:
		atk_queued = true


# ==============================================================================
# MAIN SIMULATION LOOP: Fixed-step Physics (_physics_process) + Visuals (_process)
# ==============================================================================
func _physics_process(delta: float) -> void:
	if esc_menu_open:
		return
	if switch_cd > 0.0:
		switch_cd = maxf(0.0, switch_cd - delta)
	if invuln_timer > 0.0:
		invuln_timer = maxf(0.0, invuln_timer - delta)
	if reversal_window_timer > 0.0:
		reversal_window_timer = maxf(0.0, reversal_window_timer - delta)
	if jump_buffer_timer > 0.0:
		jump_buffer_timer = maxf(0.0, jump_buffer_timer - delta)
	if atk_buffer_timer > 0.0:
		atk_buffer_timer = maxf(0.0, atk_buffer_timer - delta)
		if not hurt_active and not atk_active:
			_trigger_attack()
	if fever_timer > 0.0:
		fever_timer = maxf(0.0, fever_timer - delta)
		_fever_hud_tick += delta
		if _fever_hud_tick >= 0.1:
			_fever_hud_tick = 0.0
			mark_hud_dirty()
		if fever_timer <= 0.0:
			_sync_active_visuals()
			mark_hud_dirty()

	if hitstop_timer > 0.0:
		hitstop_timer = maxf(0.0, hitstop_timer - delta)
	else:
		if combo_count > 0 and combo_timer > 0.0:
			combo_timer = maxf(0.0, combo_timer - delta)
			if combo_timer <= 0.0:
				_end_combo(false)
		_update_player(delta)
		enemy_mgr.update_enemies(delta)
		enemy_mgr.update_projectiles(delta)


func _process(delta: float) -> void:
	if esc_menu_open:
		_esc_info_tick += delta
		if _esc_info_tick >= 0.25 or _hud_dirty:
			_esc_info_tick = 0.0
			_update_hud()
		return

	# Drift separate pixel clouds continuously across sky!
	for cn in cloud_nodes:
		var sp: Sprite3D = cn["node"]
		sp.position.x += cn["speed"] * delta
		if sp.position.x > 66.0:
			sp.position.x = -42.0

	vfx.update_vfx(delta)
	_update_camera(delta)
	hud.update_popups(delta)
	hud.update_combo_bar(delta, combo_count, combo_timer, combo_max_timer)
	if _hud_dirty:
		_update_hud()


func _update_player(delta: float) -> void:
	var move_vec: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var dir_x: float = move_vec.x
	var dir_z: float = move_vec.y

	# Vertical jump physics (Y axis)
	if not player_on_ground:
		jump_air_time += delta
		player_vy -= GRAVITY * delta
		player_body.position.y += player_vy * delta
		if player_body.position.y <= 0.0:
			player_body.position.y = 0.0
			player_vy = 0.0
			player_on_ground = true
			jump_air_time = 0.0
			land_squash_timer = 0.145
			_spawn_3d_ring(Vector3(player_body.position.x, 0.03, player_body.position.z), 0.2, 0.8, 0.18, Color(0.85, 0.90, 0.96))
			_try_consume_jump_buffer()
	elif land_squash_timer > 0.0:
		land_squash_timer = maxf(0.0, land_squash_timer - delta)

	var fever_spd := 1.22 if fever_timer > 0.0 else 1.0

	if hurt_active:
		hurt_elapsed += delta
		# Held directional input cancels hurt after a tiny 50ms visual hit-flash (fresh presses cancel instantly in _unhandled_input)
		if hurt_elapsed >= HURT_MOVE_CANCEL_MIN_T and (absf(dir_x) > 0.15 or absf(dir_z) > 0.15):
			_cancel_hurt(true)

	if hurt_active:
		anim_state = "hurt"
		if cur_frame in [1, 2, 3]:
			player_body.position.x = clampf(player_body.position.x + hurt_knockback_dir * 1.45 * delta, LANE_MIN_X, LANE_MAX_X)
		hurt_frame_timer += delta
		var hdur: float = OL_HURT_DURS[mini(cur_frame, OL_HURT_DURS.size() - 1)]
		if hurt_frame_timer >= hdur:
			hurt_frame_timer -= hdur
			if cur_frame + 1 >= OL_HURT_DURS.size():
				_cancel_hurt(false)
			else:
				cur_frame += 1
	elif atk_active:
		anim_state = "atk_combo"
		var fwd := 1.0 if facing == "right" else -1.0
		var is_ol_atk: bool = (party.size() > active_idx and String(party[active_idx]["id"]) == "ol")
		if is_ol_atk and atk_style == "atk2":
			# OL 4.3-Head 21f Attack 2 (Gwen 0:31 3-Stage Basic Combo):
			#   Stage 1 (0..5):   3D Horizontal Sweep (VFX @ idx 2, hit @ idx 3)
			#   Stage 2 (6..14):  Massive 72d Wide Open + Anticipation Hold (7-8) -> KA-CHAK! Snip (idx 9) + 3-frame Crunch Hitstop (10-12)!
			#   Stage 3 (15..20): Fencing Chamber -> Horizontal Piston Thrust (VFX + finisher @ idx 16)
			if cur_frame != last_atk_hit_frame:
				last_atk_hit_frame = cur_frame
				var g_theme: String = StageVfx.theme_for_char("ol", false, fever_timer > 0.0)
				var g_fin_theme: String = StageVfx.theme_for_char("ol", true, fever_timer > 0.0)
				if cur_frame == 2:
					vfx.spawn_slash_combo(player_body.position, facing, "gwen_sweep", g_theme)
					if sfx != null: sfx.play("slash", 0.08, -9.0)
				elif cur_frame == 3:
					_perform_player_hitbox(24.0, 2.95, 1.25, false)
				elif cur_frame == 9:
					# Explosive 72d -> 0d KA-CHAK! scissor snip with heavy crunch hitstop & camera punch!
					vfx.spawn_slash_combo(player_body.position, facing, "gwen_snip", g_theme)
					if sfx != null: sfx.play("slash_heavy", 0.05, -6.8)
					var prev_hits := combo_count
					_perform_player_hitbox(38.0, 3.20, 1.32, true)
					if combo_count > prev_hits:
						# Extra meaty scissor-bite hitstop (卡肉感!) when clipping an enemy!
						hitstop_timer = maxf(hitstop_timer, 0.115)
						add_cam_trauma(0.45, fwd * 0.16)
				elif cur_frame == 16:
					vfx.spawn_slash_combo(player_body.position, facing, "gwen_thrust", g_fin_theme)
					if sfx != null: sfx.play("slash_heavy", 0.06, -6.5)
					_perform_player_hitbox(48.0, 3.55, 1.45, true)

			if cur_frame in [2, 3, 8, 9, 16]:
				var lunge_spd: float = 4.6 if cur_frame == 16 else (3.6 if cur_frame == 9 else 3.0)
				player_body.position.x = clampf(player_body.position.x + fwd * lunge_spd * delta, LANE_MIN_X, LANE_MAX_X)

			atk_frame_timer += delta * fever_spd
			var odur2: float = OL_ATK2_DURS[mini(cur_frame, OL_ATK2_DURS.size() - 1)]
			if atk_frame_timer >= odur2:
				atk_frame_timer -= odur2
				var onf2 := cur_frame + 1
				if cur_frame == 5:
					if atk_queued:
						atk_stage = 2; atk_queued = false; cur_frame = 6
					else:
						atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
				elif cur_frame == 14:
					if atk_queued:
						atk_stage = 3; atk_queued = false; cur_frame = 15
					else:
						atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
				elif onf2 >= OL_ATK2_DURS.size():
					atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
				else:
					cur_frame = onf2
		elif is_ol_atk:
			# OL 4.3-Head 19f Attack 1 Combo:
			#   Stage 1 (0..10): Windup -> Rising Uppercut Slash (hit @ idx 9)
			#   Stage 2 (11..14): +104d Apex -> 102d Fan Ground Cleave (hit @ idx 13)
			#   Stage 3 (15..18): Over-Top Whip -> Low Forward Thrust Finish (hit @ idx 16)
			if cur_frame != last_atk_hit_frame:
				last_atk_hit_frame = cur_frame
				var ol_theme: String = StageVfx.theme_for_char("ol", false, fever_timer > 0.0)
				var ol_fin_theme: String = StageVfx.theme_for_char("ol", true, fever_timer > 0.0)
				if cur_frame == 2:
					vfx.spawn_slash_combo(player_body.position, facing, "windup", ol_theme)
				elif cur_frame == 5:
					vfx.spawn_charge_arc(player_body.position + Vector3(-fwd * 0.58, 0.18, 0.07), facing, ol_theme)
				elif cur_frame == 8:
					vfx.spawn_slash_combo(player_body.position, facing, "uppercut", ol_theme)
					if sfx != null: sfx.play("slash", 0.08, -9.0)
				elif cur_frame == 9:
					_perform_player_hitbox(24.0, 2.85, 1.20, false)
				elif cur_frame == 12:
					vfx.spawn_slash_combo(player_body.position, facing, "cleave", ol_theme)
					if sfx != null: sfx.play("slash", 0.08, -8.0)
				elif cur_frame == 13:
					vfx.spawn_ground_impact(player_body.position, facing, ol_theme)
					_perform_player_hitbox(34.0, 3.15, 1.30, false)
				elif cur_frame == 16:
					vfx.spawn_slash_combo(player_body.position, facing, "thrust", ol_fin_theme)
					if sfx != null: sfx.play("slash_heavy", 0.06, -6.5)
					_perform_player_hitbox(48.0, 3.45, 1.45, true)

			if cur_frame in [8, 12, 15]:
				player_body.position.x = clampf(player_body.position.x + fwd * 3.6 * delta, LANE_MIN_X, LANE_MAX_X)

			atk_frame_timer += delta * fever_spd
			var odur: float = OL_ATK1_DURS[mini(cur_frame, OL_ATK1_DURS.size() - 1)]
			if atk_frame_timer >= odur:
				atk_frame_timer -= odur
				var onf := cur_frame + 1
				if cur_frame == 10:
					if atk_queued:
						atk_stage = 2; atk_queued = false; cur_frame = 11
					else:
						atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
				elif cur_frame == 14:
					if atk_queued:
						atk_stage = 3; atk_queued = false; cur_frame = 15
					else:
						atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
				elif onf >= OL_ATK1_DURS.size():
					atk_active = false; atk_stage = 0; anim_state = "armed_stay"; cur_frame = 0; anim_timer = 0.0
				else:
					cur_frame = onf
		else:
			# Fina 18f 3-Hit Combo
			if cur_frame != last_atk_hit_frame:
				last_atk_hit_frame = cur_frame
				var cid: String = String(party[active_idx]["id"])
				var c_theme: String = StageVfx.theme_for_char(cid, false, fever_timer > 0.0)
				var c_fin_theme: String = StageVfx.theme_for_char(cid, true, fever_timer > 0.0)
				if cur_frame == 1:
					vfx.spawn_slash_combo(player_body.position, facing, "horiz", c_theme)
					if sfx != null: sfx.play("slash", 0.08, -9.0)
					_perform_player_hitbox(22.0, 2.75, 1.15, false)
				elif cur_frame == 6:
					vfx.spawn_slash_combo(player_body.position, facing, "uppercut", c_theme)
					if sfx != null: sfx.play("slash", 0.08, -8.5)
					_perform_player_hitbox(28.0, 2.65, 1.20, false)
				elif cur_frame == 13:
					vfx.spawn_slash_combo(player_body.position, facing, "cleave", c_fin_theme)
					if sfx != null: sfx.play("slash_heavy", 0.06, -6.5)
					_perform_player_hitbox(46.0, 3.35, 1.45, true)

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
		var running := moving and (is_dash_running or Input.is_action_pressed("run_hold"))
		if dir_x > 0.05: facing = "right"
		elif dir_x < -0.05: facing = "left"

		if moving:
			var v := Vector2(dir_x, dir_z).normalized()
			var sx := (RUN_SPEED_X if running else WALK_SPEED_X) * fever_spd
			var sz := (RUN_SPEED_Z if running else WALK_SPEED_Z) * fever_spd
			player_body.position.x = clampf(player_body.position.x + v.x * sx * delta, LANE_MIN_X, LANE_MAX_X)
			player_body.position.z = clampf(player_body.position.z + v.y * sz * delta, LANE_MIN_Z, LANE_MAX_Z)

		var is_ol: bool = (String(party[active_idx]["id"]) == "ol")
		if is_ol and not player_on_ground:
			# OL 4.3-Head 10f Physics-Driven Jump Pose (Ref 7f -> 11f -> 16f Apex -> 22f Leg Switch!)
			anim_state = "jump"
			if jump_air_time < 0.055:
				cur_frame = 2  # f03 [7f] Asymmetric Launch
			elif player_vy > 4.2:
				cur_frame = 3  # f04 [11f] Rising Stretch (lead knee high, trail leg straight!)
			elif player_vy > 1.6:
				cur_frame = 4  # f05 [11->16f] Rising Decel
			elif player_vy >= -1.6:
				cur_frame = 5  # f06 [16f] Apex Hang-Time Tuck!
			elif player_vy > -4.2:
				cur_frame = 6  # f07 [16->22f] Fall Turnover
			else:
				cur_frame = 7  # f08 [22f] Descent Reach (Leg Switch!)
		elif is_ol and land_squash_timer > 0.0 and (not moving or land_squash_timer > 0.090):
			anim_state = "jump"
			cur_frame = 8 if land_squash_timer > 0.060 else 9  # f09 Touchdown Squash -> f10 Elastic Stand-Up
		else:
			var next_st := "armed_run" if running else ("armed_move" if moving else "armed_stay")
			if next_st != anim_state:
				anim_state = next_st
				anim_timer = 0.0
				stay2_frame_timer = 0.0
				cur_frame = 0
			if is_ol and ol_armed and ol_combat_stay and anim_state == "armed_stay":
				# Weighted non-uniform deep combat breathing cadence for STAY2!
				stay2_frame_timer += delta * fever_spd
				var sdur: float = OL_STAY2_DURS[cur_frame % OL_STAY2_DURS.size()]
				if stay2_frame_timer >= sdur:
					stay2_frame_timer -= sdur
					cur_frame = (cur_frame + 1) % OL_STAY2_DURS.size()
			else:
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

	# Subtle i-frames blink feedback on sprite alpha
	if invuln_timer > 0.0 and not hurt_active:
		var blink_dim: bool = (int(floor(invuln_timer * 20.0)) % 2) == 0
		player_sprite.modulate.a = 0.55 if blink_dim else 1.0
	else:
		player_sprite.modulate.a = 1.0

	_apply_player_frame()


func _apply_player_frame() -> void:
	var use_ol: bool = (party.size() > active_idx and String(party[active_idx]["id"]) == "ol")
	if use_ol:
		var okey := ""
		if hurt_active:
			okey = "hurt_armed_%s" % facing
		elif atk_active:
			okey = "%s_armed_%s" % [atk_style, facing]
		elif anim_state == "jump":
			okey = "jump_armed_%s" % facing
		else:
			var act := ("stay2" if (ol_armed and ol_combat_stay) else "stay") if anim_state == "armed_stay" else ("move" if anim_state == "armed_move" else "run")
			var arm_tag := "armed" if ol_armed else "unarmed"
			okey = "%s_%s_%s" % [act, arm_tag, facing]
		var otex: Texture2D = ol_sheets.get(okey, null)
		if otex != null:
			if player_sprite.texture != otex:
				player_sprite.texture = otex
			var f_cnt := maxi(1, int(otex.get_width() / OL_FRAME_PX))
			var f_idx := cur_frame % f_cnt
			player_sprite.position.y = OL_FOOT_OFFSET_PX * player_sprite.pixel_size + _px_snap_offset(player_body.position.y)
			player_sprite.position.x = _px_snap_offset(player_body.position.x)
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
	player_sprite.position.y = FINA_FOOT_OFFSET_PX * player_sprite.pixel_size + _px_snap_offset(player_body.position.y)
	player_sprite.position.x = _px_snap_offset(player_body.position.x)
	player_sprite.region_rect = Rect2(ff_idx * FINA_FRAME_PX, 0, FINA_FRAME_PX, FINA_FRAME_PX)


func _perform_player_hitbox(base_dmg: float, reach_x: float, lane_z_tol: float, heavy: bool, is_assist: bool = false) -> void:
	var ch := party[active_idx]
	var fwd := 1.0 if facing == "right" else -1.0
	var p := player_body.position
	var hits_landed: int = 0
	var swing_total_dmg: float = 0.0
	var did_counter: bool = false
	var did_weakness: bool = false
	var did_reversal: bool = (reversal_window_timer > 0.0)
	var fever_dmg := 1.35 if fever_timer > 0.0 else 1.0
	var combo_mult: float = float(get_combo_rank(combo_count + 1)["mult"])

	for e in enemy_mgr.enemies:
		if not e["alive"]:
			continue
		var ep: Vector3 = e["root"].position
		var dx := (ep.x - p.x) * fwd
		var dz := absf(ep.z - p.z)
		if dx >= -0.45 and dx <= reach_x and dz <= lane_z_tol:
			hits_landed += 1
			var is_counter: bool = (float(e.get("windup_t", 0.0)) > 0.0)
			if is_counter:
				did_counter = true
			var m := Roster.calc_matchup_mult(ch, e["attr"])
			if float(m["mult"]) > 1.2:
				did_weakness = true
			var counter_mult: float = 1.20 if is_counter else 1.0
			var dmg: float = base_dmg * float(m["mult"]) * fever_dmg * combo_mult * counter_mult
			swing_total_dmg += dmg
			e["hp"] = maxf(0.0, e["hp"] - dmg)
			e["hurt_t"] = 0.34 if is_counter else 0.26
			e["vel_x"] = fwd * (6.2 if heavy else 3.2)
			_add_excitement(ch, m["excite"] * (1.3 if heavy else 1.0) * (1.25 if is_counter else 1.0))

			var hit_pos := ep + Vector3(0.0, 0.95, 0.0)
			var hit_theme: String = StageVfx.theme_for_char(String(ch["id"]), heavy or is_counter, fever_timer > 0.0)
			vfx.spawn_hit_lightning(hit_pos, fwd, heavy or is_counter, hit_theme, e["root"])
			var txt := "%d" % int(round(dmg))
			if is_counter:
				txt += " COUNTER!"
			elif m["tag"] != "":
				txt += " " + m["tag"]
			var pop_col: Color = Color(1.0, 0.92, 0.25) if is_counter else m["col"]
			_spawn_popup(ep + Vector3(0.0, 1.9, 0.0), txt, pop_col)

			if e["hp"] <= 0.0:
				e["alive"] = false
				e["root"].visible = false
				vfx.spawn_ko_burst(hit_pos, hit_theme)
				if sfx != null:
					sfx.play("ko", 0.05, -6.0)
				_spawn_popup(ep + Vector3(0.0, 2.2, 0.0), "撃破!", Color(1.0, 0.92, 0.35))
				if not stage_cleared and enemy_mgr.count_alive() == 0:
					stage_cleared = true
					_spawn_popup(player_body.position + Vector3(0.0, 2.65, 0.0), "★ 區域淨空！按 [R] 重新挑戰 ★", Color(0.55, 1.0, 0.72))
			else:
				enemy_mgr.refresh_enemy_label(e)

	if hits_landed > 0:
		if did_reversal:
			reversal_window_timer = 0.0
		var callout: String = ""
		if did_counter:
			callout = "COUNTER! 打斷反擊"
		elif is_assist:
			callout = "TAG ASSIST! 援護續連"
		elif did_reversal:
			callout = "REVERSAL! 受擊反打"
		elif hits_landed >= 3:
			callout = "TRIPLE HIT! 同時命中"
		elif hits_landed == 2:
			callout = "DOUBLE HIT! 雙重命中"
		elif heavy:
			callout = "FINISHER! 終結重斬"
		elif did_weakness:
			callout = "WEAKNESS! 屬性克制"
		_register_combo_hits(hits_landed, swing_total_dmg, callout, is_assist)
		hitstop_timer = 0.056 if (heavy or did_counter) else 0.024
		add_cam_trauma(0.72 if (heavy or did_counter) else 0.38, fwd * (0.18 if (heavy or did_counter) else 0.07))
		if sfx != null:
			var combo_pitch: float = 1.0 + minf(0.28, float(combo_count) * 0.018)
			sfx.play("hit_heavy" if heavy else "hit", 0.05, -6.5 if heavy else -8.5, combo_pitch)
			if did_counter:
				sfx.play("counter", 0.02, -7.0)
		mark_hud_dirty()


func _add_excitement(ch: Dictionary, amount: float) -> void:
	ch["excitement"] = clampf(ch["excitement"] + amount, 0.0, 100.0)
	mark_hud_dirty()
	if ch["excitement"] >= 100.0 and fever_timer <= 0.0:
		ch["excitement"] = 0.0
		fever_timer = 8.0
		_fever_hud_tick = 0.0
		add_cam_trauma(0.62)
		_sync_active_visuals()
		var p := player_body.position
		vfx.spawn_fever_burst(p)
		if sfx != null:
			sfx.play("fever", 0.0, -6.0)
		_spawn_popup(p + Vector3(0.0, 2.45, 0.0), "★ 超載覺醒! %s ★" % ch["virtue_name"], Color(1.0, 0.92, 0.35))


func _damage_player(raw_dmg: float, src_attr: int, src_label: String, ignore_invuln: bool = false) -> void:
	if not ignore_invuln and invuln_timer > 0.0:
		return
	var ch := party[active_idx]
	var mult := 1.35 if src_attr == ch["weak_attr"] else (0.75 if src_attr == ch["strong_attr"] else 1.0)
	var dmg := raw_dmg * mult
	ch["hp"] = maxf(1.0, ch["hp"] - dmg)
	if not ignore_invuln:
		invuln_timer = 0.65
	if combo_count > 0:
		_end_combo(true)
	add_cam_trauma(0.48)
	mark_hud_dirty()
	if sfx != null:
		sfx.play("hurt", 0.07, -7.5)
	_spawn_popup(player_body.position + Vector3(0.0, 2.0, 0.0), "-%d (%s)" % [int(round(dmg)), src_label], Color(1.0, 0.36, 0.42))

	# Low-HP auto armor-break trigger (uses break_excite_delta from CharacterRoster)
	var was_broken: bool = bool(ch["broken"])
	if not was_broken and float(ch["hp"]) <= float(ch["max_hp"]) * 0.35:
		ch["broken"] = true
		var delta_ex: float = float(ch.get("break_excite_delta", 0.0))
		if delta_ex != 0.0:
			_add_excitement(ch, delta_ex)
		_sync_active_visuals()
		_spawn_popup(player_body.position + Vector3(0.0, 2.4, 0.0), "危機破衣！能量 %+d" % int(delta_ex), Color(1.0, 0.45, 0.78))

	# OL 受擊時立即播放 8 幀「巨剪護臉・刀刃朝下」防禦受擊動畫（可被任何操作取消），並觸發立繪 click
	var is_ol_active: bool = (String(ch["id"]) == "ol")
	var is_broken: bool = bool(ch["broken"])
	if is_ol_active:
		atk_active = false
		atk_stage = 0
		atk_queued = false
		hurt_active = true
		hurt_frame_timer = 0.0
		hurt_elapsed = 0.0
		cur_frame = 0
		anim_state = "hurt"
		hurt_knockback_dir = -1.0 if facing == "right" else 1.0
		var guard_fwd: float = 1.0 if facing == "right" else -1.0
		var guard_pos: Vector3 = player_body.position + Vector3(guard_fwd * 0.28, 1.05, 0.06)
		_spawn_3d_ring(guard_pos, 0.08, 0.52, 0.14, Color(0.75, 0.90, 1.0))
		_spawn_3d_sparks(guard_pos, Vector3(guard_fwd * 1.2, 0.4, 0.0), 6, Color(0.88, 0.72, 1.0))
		_apply_player_frame()
	if is_ol_active and not is_broken and hud.hud_portrait_rig != null and hud.hud_portrait_rig.has_animation("click"):
		hud.hud_portrait_rig.play_oneshot("click", "idle", 0.05, 0.14)

	# Favored attribute damage builds Excitement!
	if src_attr == ch["strong_attr"]:
		_add_excitement(ch, 16.0)


# ==============================================================================
# CAMERA FOLLOW & TRAUMA² SHAKE (enemy AI -> stage/stage_enemies.gd, sparks/rings -> stage/stage_vfx.gd)
# ==============================================================================
func _update_camera(delta: float) -> void:
	var target_x := clampf(player_body.position.x + (1.1 if facing == "right" else -1.1), LANE_MIN_X + 4.5, LANE_MAX_X - 4.5)
	cam_x = lerpf(cam_x, target_x, minf(1.0, delta * 6.5))
	cam_trauma = maxf(0.0, cam_trauma - delta * 2.1)
	cam_kick_x = lerpf(cam_kick_x, 0.0, minf(1.0, delta * 14.0))
	var shake_mag: float = cam_trauma * cam_trauma * 0.42
	var sh := Vector3(randf_range(-shake_mag, shake_mag) + cam_kick_x, randf_range(-shake_mag, shake_mag), 0.0)
	var cp := Vector3(cam_x, 2.38, 9.326) + sh
	# Snap camera X/Y to the low-res pixel grid -> no sub-pixel shimmer while following
	cp.x = snappedf(cp.x, WORLD_PX)
	cp.y = snappedf(cp.y, WORLD_PX)
	camera.position = cp
	sky_sprite.position.x = cam_x


# ==============================================================================
# MODULE BRIDGES (keep call sites short; implementation lives in scripts/stage/)
# ==============================================================================
func _spawn_3d_sparks(origin: Vector3, base_vel: Vector3, count: int, col: Color) -> void:
	vfx.spawn_sparks(origin, base_vel, count, col)


func _spawn_3d_ring(pos: Vector3, r0: float, r1: float, life: float, col: Color) -> void:
	vfx.spawn_ring(pos, r0, r1, life, col)


func _spawn_popup(world_pos: Vector3, text: String, col: Color) -> void:
	hud.spawn_popup(world_pos, text, col)


func _build_hud() -> void:
	hud = StageHud.new()
	hud.name = "StageHud"
	hud.stage = self
	add_child(hud)
	hud.build()
	esc_menu = StageEscMenu.new()
	esc_menu.name = "StageEscMenu"
	esc_menu.stage = self
	hud.add_child(esc_menu)
	esc_menu.build()


func _update_hud() -> void:
	_hud_dirty = false
	hud.update_hud()
	if esc_menu_open and esc_menu != null:
		esc_menu.update_stage_info()


func _sync_esc_menu_controls() -> void:
	if esc_menu != null:
		esc_menu.sync_controls()
