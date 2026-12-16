extends RefCounted
class_name StageWorld

## 場景環境、相機、五層秋葉原背景與 3D 街道物件的建構 — 自 akiba_stage_01.gd 拆出，全部為 static。

const BG_DIR  := "res://assets/bg/"
const TEX_DIR := "res://assets/textures_3d/"


static func load_tex(res_path: String, force_disk: bool = false) -> Texture2D:
	if not force_disk and ResourceLoader.exists(res_path):
		var res: Resource = ResourceLoader.load(res_path)
		if res is Texture2D:
			return res
	var abs_p := ProjectSettings.globalize_path(res_path)
	var img := Image.new()
	if img.load(abs_p) != OK:
		push_error("Failed to load image: " + abs_p)
		return null
	return ImageTexture.create_from_image(img)


## cam_parent：相機要放進的節點（低解析度 SubViewport）；null 時放在 root
static func setup_environment_and_camera(root: Node3D, cam_parent: Node = null) -> Camera3D:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.32, 0.62, 0.92, 1.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.86, 0.91, 1.0, 1.0)
	env.ambient_light_energy = 0.85
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42.0, -28.0, 0.0)
	sun.light_color = Color(1.0, 0.97, 0.92)
	sun.light_energy = 1.15
	root.add_child(sun)

	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	# Pixel-perfect (2026-12-11): the 3D world renders into a 640x360 SubViewport, then NEAREST 2x upscale.
	# 1 sprite texel (pixel_size 0.0120 m) == 1 low-res pixel at the player lane:
	#   360 px * 0.012 m = 4.32 m visible height at view depth 9.258 m (player Z=0.2, sprite mid-height, -6.5 deg tilt)
	#   fov = 2 * atan(4.32 / (2 * 9.258)) = 26.26 deg   (was 34.0 -> 1 texel = 1.55 screen px, uneven pixels)
	camera.fov = AkibaStage.CAMERA_FOV
	# Orthographic mode ([6]) uses the same 4.32 m visible height -> also exactly 1 texel = 1 low-res pixel.
	camera.size = AkibaStage.CAMERA_ORTHO_SIZE
	camera.near = 0.1
	camera.far = 140.0
	camera.position = Vector3(0.0, 2.38, 9.326)
	camera.rotation_degrees = Vector3(-6.5, 0.0, 0.0)
	if cam_parent != null:
		cam_parent.add_child(camera)
	else:
		root.add_child(camera)
	camera.make_current()
	return camera


static func make_pixel_sprite3d(tex: Texture2D, px_size: float, bottom_aligned: bool = true) -> Sprite3D:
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


## 回傳 {sky, clouds, highrise, buildings, props, sky_sprite, cloud_nodes}
static func build_layers(root: Node3D) -> Dictionary:
	var cloud_nodes: Array[Dictionary] = []
	# ---- LAYER 1: BLUE SKY (藍天, Z = -48) ----
	var layer_sky := Node3D.new()
	layer_sky.name = "Layer1_Sky"
	root.add_child(layer_sky)
	var tex_sky := load_tex(BG_DIR + "bg_sky.png")
	var sky_sprite := make_pixel_sprite3d(tex_sky, 0.28, false)
	sky_sprite.position = Vector3(0.0, 12.0, -48.0)
	sky_sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISABLED
	layer_sky.add_child(sky_sprite)

	# ---- LAYER 2: DRIFTING PIXEL CLOUDS (雲朵, Z = -36..-28) ----
	var layer_clouds := Node3D.new()
	layer_clouds.name = "Layer2_Clouds"
	root.add_child(layer_clouds)
	var cloud_texs := [
		load_tex(BG_DIR + "bg_cloud_1.png"),
		load_tex(BG_DIR + "bg_cloud_2.png"),
		load_tex(BG_DIR + "bg_cloud_3.png"),
	]
	for i in range(11):
		var sp := make_pixel_sprite3d(cloud_texs[i % 3], 0.095 + (i % 2) * 0.015, false)
		var cx := -38.0 + i * 9.5 + randf_range(-2.0, 2.0)
		var cy := 7.8 + (i % 3) * 2.4 + randf_range(-0.6, 0.6)
		var cz := -36.0 + (i % 3) * 3.0
		sp.position = Vector3(cx, cy, cz)
		layer_clouds.add_child(sp)
		cloud_nodes.append({"node": sp, "speed": 0.35 + (i % 3) * 0.18})

	# ---- LAYER 3: DISTANT HIGH-RISE SKYLINE (高樓, Z = -22..-18) ----
	var layer_highrise := Node3D.new()
	layer_highrise.name = "Layer3_HighRise"
	root.add_child(layer_highrise)
	var hr_texs := [
		load_tex(BG_DIR + "bg_highrise_1.png"),
		load_tex(BG_DIR + "bg_highrise_2.png"),
		load_tex(BG_DIR + "bg_highrise_3.png"),
	]
	for i in range(12):
		var sp := make_pixel_sprite3d(hr_texs[i % 3], 0.068, true)
		sp.position.x = -36.0 + i * 8.6
		sp.position.y -= 1.6
		sp.position.z = -21.5 + (i % 2) * 2.5
		layer_highrise.add_child(sp)

	# ---- LAYER 4: MIDGROUND 2-3F AKIHABARA SHOPS (建物 2-3F, Z = -6.8) ----
	var layer_buildings := Node3D.new()
	layer_buildings.name = "Layer4_Buildings_2F_3F"
	root.add_child(layer_buildings)
	var bld_texs := [
		load_tex(BG_DIR + "bg_building_3f_arcade.png"),
		load_tex(BG_DIR + "bg_building_2f_maid.png"),
		load_tex(BG_DIR + "bg_building_3f_elec.png"),
	]
	for i in range(14):
		var sp := make_pixel_sprite3d(bld_texs[i % 3], 0.036, true)
		sp.position.x = -25.0 + i * 5.75
		sp.position.z = -6.6 + (i % 2) * 0.25
		layer_buildings.add_child(sp)

	# ---- LAYER 5: REAL 3D STREET FLOOR + 3D AKIHABARA PROPS (保留並展現 3D 物件能力!) ----
	var layer_props_3d := Node3D.new()
	layer_props_3d.name = "Layer5_Props3D"
	root.add_child(layer_props_3d)

	# 5a. Real 3D Ground Street Plane (Sidewalk + Yellow Tactile Strip + Curb + Asphalt!)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(84.0, 11.4)
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_texture = load_tex(TEX_DIR + "tex_street_floor.png")
	floor_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	floor_mat.uv1_scale = Vector3(18.0, 1.0, 1.0)
	floor_mat.roughness = 0.92
	var floor_mi := MeshInstance3D.new()
	floor_mi.mesh = floor_mesh
	floor_mi.material_override = floor_mat
	floor_mi.position = Vector3(11.0, 0.0, -0.9)
	root.add_child(floor_mi) # Keep playable floor always visible even if 3D props toggle off!

	# 5b. Real 3D Pixel-Textured Japanese Vending Machines along back sidewalk!
	var vm_front_tex := load_tex(TEX_DIR + "tex_vending_front.png")
	var vm_side_tex  := load_tex(TEX_DIR + "tex_vending_side.png")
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

	var vm_box_mesh := BoxMesh.new()
	vm_box_mesh.size = Vector3(1.05, 1.95, 0.72)
	var vm_face_mesh := QuadMesh.new()
	vm_face_mesh.size = Vector2(1.03, 1.93)
	for vx in [-8.5, 1.2, 11.8, 22.4, 31.5]:
		var vm_root := Node3D.new()
		vm_root.position = Vector3(vx, 0.0, -4.3)
		var box := MeshInstance3D.new()
		box.mesh = vm_box_mesh
		box.material_override = vm_body_mat
		box.position.y = 0.975
		vm_root.add_child(box)
		# Front textured face quad cleanly mapped to front (+Z) of the 3D box!
		var face := MeshInstance3D.new()
		face.mesh = vm_face_mesh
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

	var pole_mesh := CylinderMesh.new()
	pole_mesh.top_radius = 0.07; pole_mesh.bottom_radius = 0.09; pole_mesh.height = 4.6
	var arm_mesh := BoxMesh.new(); arm_mesh.size = Vector3(0.10, 0.09, 1.25)
	var bulb_mesh := BoxMesh.new(); bulb_mesh.size = Vector3(0.28, 0.14, 0.46)
	for sx in [-12.0, -2.0, 8.0, 18.0, 28.0, 38.0]:
		var lamp_root := Node3D.new()
		lamp_root.position = Vector3(sx, 0.0, -3.5)
		var pole := MeshInstance3D.new()
		pole.mesh = pole_mesh; pole.material_override = pole_mat; pole.position.y = 2.3
		lamp_root.add_child(pole)
		var arm := MeshInstance3D.new()
		arm.mesh = arm_mesh; arm.material_override = pole_mat; arm.position = Vector3(0.0, 4.5, 0.55)
		lamp_root.add_child(arm)
		var bulb := MeshInstance3D.new()
		bulb.mesh = bulb_mesh; bulb.material_override = lamp_mat; bulb.position = Vector3(0.0, 4.42, 1.05)
		lamp_root.add_child(bulb)
		layer_props_3d.add_child(lamp_root)

	# 3D Sidewalk Guardrail segments along curb edge (Z = -2.75)
	var rail_mesh := BoxMesh.new(); rail_mesh.size = Vector3(3.6, 0.07, 0.07)
	var post_mesh := CylinderMesh.new(); post_mesh.top_radius = 0.04; post_mesh.bottom_radius = 0.04; post_mesh.height = 0.78
	for rx in [-10.0, -4.0, 4.0, 10.0, 16.0, 24.0, 30.0]:
		var rail := MeshInstance3D.new()
		rail.mesh = rail_mesh; rail.material_override = rail_mat; rail.position = Vector3(rx, 0.72, -2.75)
		layer_props_3d.add_child(rail)
		for px_off in [-1.6, 0.0, 1.6]:
			var post := MeshInstance3D.new()
			post.mesh = post_mesh; post.material_override = rail_mat; post.position = Vector3(rx + px_off, 0.39, -2.75)
			layer_props_3d.add_child(post)

	# 5d. Real 3D Foreground Parallax Props (Traffic Cones & Street Sign Posts at Z = +3.65, passing IN FRONT of player!)
	var cone_mat := StandardMaterial3D.new()
	cone_mat.albedo_color = Color(0.96, 0.34, 0.14)
	cone_mat.roughness = 0.55
	var cone_mesh := CylinderMesh.new(); cone_mesh.top_radius = 0.05; cone_mesh.bottom_radius = 0.24; cone_mesh.height = 0.72
	var band_mesh := CylinderMesh.new(); band_mesh.top_radius = 0.12; band_mesh.bottom_radius = 0.16; band_mesh.height = 0.16
	for fx in [-6.5, 5.5, 16.5, 27.5]:
		var cone := MeshInstance3D.new()
		cone.mesh = cone_mesh; cone.material_override = cone_mat
		cone.position = Vector3(fx, 0.36, 3.65)
		layer_props_3d.add_child(cone)
		# Crisp white reflective stripe band
		var band := MeshInstance3D.new()
		band.mesh = band_mesh; band.material_override = rail_mat
		band.position = Vector3(fx, 0.42, 3.65)
		layer_props_3d.add_child(band)

	return {
		"sky": layer_sky, "clouds": layer_clouds, "highrise": layer_highrise,
		"buildings": layer_buildings, "props": layer_props_3d,
		"sky_sprite": sky_sprite, "cloud_nodes": cloud_nodes,
	}


static func make_ground_disc(radius: float, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = radius; cm.bottom_radius = radius; cm.height = 0.01; cm.radial_segments = 20
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = col
	mi.mesh = cm; mi.material_override = mat
	return mi


static func make_ground_ring(radius: float, col: Color) -> MeshInstance3D:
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
