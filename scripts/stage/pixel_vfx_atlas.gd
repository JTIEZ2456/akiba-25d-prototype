extends RefCounted
class_name PixelVfxAtlas

## 程序化 1:1 像素風斬擊與雷電特效圖集產生器（Godot 4.7.2）
## 所有貼圖於啟動時以整數像素（Bresenham 折線＋五階色帶＋1px 深色收邊）一次性產生並快取，
## 搭配 WORLD_PX = 0.0120 與 NEAREST 濾波，與 640x360 像素完美世界達成 1:1 像素對齊。

static var _cache: Dictionary = {}  # theme -> Dictionary of texture arrays (persists across scene changes)


static func get_palette(theme: String) -> Dictionary:
	match theme:
		"ol_finisher":
			return {
				"core":   Color(1.00, 1.00, 1.00, 1.0),
				"hot":    Color(0.62, 0.96, 1.00, 1.0),  # luminous ice-cyan flare (DomesticForce style!)
				"mid":    Color(0.96, 0.56, 1.00, 1.0),  # luminous pastel orchid-pink wake
				"deep":   Color(0.66, 0.42, 0.96, 0.85), # soft translucent violet fade
				"rim":    Color(0.16, 0.02, 0.22, 0.88),
				"accent": Color(0.54, 0.92, 1.00, 1.0),
			}
		"jk_cyan":
			return {
				"core":   Color(1.00, 1.00, 1.00, 1.0),
				"hot":    Color(0.85, 0.99, 1.00, 1.0),
				"mid":    Color(0.20, 0.84, 1.00, 1.0),
				"deep":   Color(0.06, 0.44, 0.86, 1.0),
				"rim":    Color(0.04, 0.10, 0.24, 0.88),
				"accent": Color(0.56, 0.96, 1.00, 1.0),
			}
		"gloom_volt":
			return {
				"core":   Color(1.00, 1.00, 1.00, 1.0),
				"hot":    Color(0.91, 1.00, 0.78, 1.0),
				"mid":    Color(0.41, 0.95, 0.32, 1.0),
				"deep":   Color(0.10, 0.58, 0.28, 1.0),
				"rim":    Color(0.03, 0.15, 0.10, 0.88),
				"accent": Color(0.66, 1.00, 0.92, 1.0),
			}
		"fever_gold":
			return {
				"core":   Color(1.00, 1.00, 1.00, 1.0),
				"hot":    Color(1.00, 0.96, 0.69, 1.0),
				"mid":    Color(1.00, 0.79, 0.20, 1.0),
				"deep":   Color(0.85, 0.38, 0.08, 1.0),
				"rim":    Color(0.22, 0.07, 0.03, 0.88),
				"accent": Color(0.72, 0.96, 1.00, 1.0),
			}
		_:
			# "ol_violet" (sakuga luminous palette: blinding white core + ice-cyan flare + pastel orchid-pink wisps!)
			return {
				"core":   Color(1.00, 1.00, 1.00, 1.0),
				"hot":    Color(0.60, 0.95, 1.00, 1.0),
				"mid":    Color(0.95, 0.58, 1.00, 1.0),
				"deep":   Color(0.68, 0.54, 0.88, 0.78),
				"rim":    Color(0.13, 0.03, 0.24, 0.88),
				"accent": Color(0.98, 0.62, 0.96, 1.0),
			}


func get_pack(theme: String) -> Dictionary:
	if _cache.has(theme):
		return _cache[theme]
	var pal: Dictionary = get_palette(theme)
	var seed_base: int = abs(theme.hash()) % 10000 + 137
	var pack: Dictionary = {
		"slash_windup":      _build_arc_slash_frames(pal, 96.0, 214.0, 128, 184, 112.0, 104.0, 92.0, 7.0, false, seed_base + 7, true),
		"slash_uppercut":    _build_arc_slash_frames(pal, -38.0, 94.0, 176, 232, 22.0, 144.0, 126.0, 11.0, false, seed_base + 11, false),
		"slash_cleave":      _build_arc_slash_frames(pal, 104.0, -32.0, 184, 228, 28.0, 146.0, 128.0, 13.0, true, seed_base + 29, false),
		"slash_horiz":       _build_arc_slash_frames(pal, -40.0, 44.0, 176, 118, 50.0, 59.0, 80.0, 10.0, false, seed_base + 47, false),
		"slash_sweep_persp": _build_persp_sweep_frames(pal, 244, 82, seed_base + 59),
		"slash_snip_x":      _build_snip_x_frames(pal, 188, 156, seed_base + 67),
		"slash_thrust":      _build_thrust_frames(pal, 196, 92, seed_base + 71),
		"bolt_arc_up":    _build_curved_bolt_variants(pal, 160, 224, 18.0, 136.0, 124.0, -34.0, 82.0, 6, seed_base + 101),
		"bolt_arc_down":  _build_curved_bolt_variants(pal, 168, 216, 26.0, 140.0, 124.0, 92.0, -22.0, 6, seed_base + 131),
		"bolt_horiz":     _build_linear_bolt_variants(pal, 152, 54, Vector2(10, 27), Vector2(142, 27), 6, 10.0, 2, seed_base + 163),
		"bolt_vert":      _build_linear_bolt_variants(pal, 76, 152, Vector2(38, 6), Vector2(38, 144), 6, 13.0, 2, seed_base + 197),
		"bolt_ground":    _build_linear_bolt_variants(pal, 132, 42, Vector2(8, 30), Vector2(124, 24), 6, 8.0, 2, seed_base + 229),
		"enemy_wrap":     _build_enemy_wrap_variants(pal, 80, 88, 6, seed_base + 271),
		"charge_spark":   _build_charge_variants(pal, 56, 56, 6, seed_base + 313),
		"hit_star":       _build_hit_star_frames(pal, 80, 80, seed_base + 359),
		"pixel_ring":     _build_pixel_ring_frames(pal, 124, 50, seed_base + 401),
		"spark_cross":    _build_spark_cross(pal),
		"spark_diamond":  _build_spark_diamond(pal),
		"spark_streak":   _build_spark_streak(pal),
		"spark_ember":    _build_spark_ember(pal),
	}
	_cache[theme] = pack
	return pack


# ==============================================================================
# 1. SAKUGA WHIP-SLASH ARCS (SOLID SILKY RIBBON, ZERO DARK OUTLINE, WIND FLARES)
# ==============================================================================
func _fill_tri_px(img: Image, a: Vector2, b: Vector2, c: Vector2, col: Color) -> void:
	var min_x: int = maxi(0, int(floor(minf(a.x, minf(b.x, c.x)))))
	var max_x: int = mini(img.get_width() - 1, int(ceil(maxf(a.x, maxf(b.x, c.x)))))
	var min_y: int = maxi(0, int(floor(minf(a.y, minf(b.y, c.y)))))
	var max_y: int = mini(img.get_height() - 1, int(ceil(maxf(a.y, maxf(b.y, c.y)))))
	var area: float = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
	if absf(area) < 0.01:
		return
	var inv: float = 1.0 / area
	for py in range(min_y, max_y + 1):
		var fy: float = float(py) + 0.5
		for px in range(min_x, max_x + 1):
			var fx: float = float(px) + 0.5
			var w0: float = ((b.x - fx) * (c.y - fy) - (b.y - fy) * (c.x - fx)) * inv
			var w1: float = ((c.x - fx) * (a.y - fy) - (c.y - fy) * (a.x - fx)) * inv
			var w2: float = 1.0 - w0 - w1
			if w0 >= -0.02 and w1 >= -0.02 and w2 >= -0.02:
				_plot_dot(img, px, py, col)


func _fill_ribbon_quad(img: Image, p0_in: Vector2, p0_out: Vector2, p1_out: Vector2, p1_in: Vector2, col: Color) -> void:
	_fill_tri_px(img, p0_in, p0_out, p1_out, col)
	_fill_tri_px(img, p0_in, p1_out, p1_in, col)


func _build_arc_slash_frames(
	pal: Dictionary, a0_deg: float, a1_deg: float, w: int, h: int,
	cx: float, cy: float, r_base: float, max_thick: float,
	is_cleave: bool, seed_val: int, is_subtle: bool = false
) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var col_core: Color = pal["core"]
	var col_hot: Color = pal["hot"]
	var col_mid: Color = pal["mid"]
	var col_fade := Color(pal["deep"].r * 0.85 + 0.15, pal["deep"].g * 0.85 + 0.15, pal["deep"].b * 0.85 + 0.15, 0.55)

	var n_frames: int = 4 if is_subtle else 6
	for f in range(n_frames):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))

		var r_out: float = r_base + float(f) * 2.0
		var t_start: float = [0.00, 0.08, 0.22, 0.38, 0.54, 0.70][f]
		var t_end: float   = [0.94, 1.00, 1.00, 0.98, 0.94, 0.90][f]
		var flare_w: float = max_thick * [0.92, 1.04, 0.62, 0.32, 0.16, 0.08][f]
		var apex_u: float  = 0.28 if is_cleave else 0.72
		var steps: int = 48

		var pts_in: Array[Vector2] = []
		var pts_mid: Array[Vector2] = []
		var pts_out: Array[Vector2] = []
		var pts_u: Array[float] = []
		var lead_pt := Vector2.ZERO
		var lead_tan := Vector2.RIGHT

		for s in range(steps + 1):
			var u_raw: float = lerpf(t_start, t_end, float(s) / float(steps))
			var seg_u: float = float(s) / float(steps)
			var ang_deg: float = lerpf(a0_deg, a1_deg, u_raw)
			var ang: float = deg_to_rad(ang_deg)

			var ex: float = r_out * 1.05
			var ey: float = r_out * 0.96
			var p_base := Vector2(cx + ex * cos(ang), cy - ey * sin(ang))
			var n_out := Vector2(cos(ang), -sin(ang)).normalized()
			var t_dir := Vector2(-sin(ang), -cos(ang)).normalized()
			if a1_deg < a0_deg:
				t_dir = -t_dir
			lead_pt = p_base
			lead_tan = t_dir

			# Smooth asymmetric sakuga ribbon profile: thick luminous flare at apex_u -> razor whip everywhere else!
			var env: float = sin(clampf(seg_u, 0.0, 1.0) * PI)
			var apex_flare: float = exp(-pow((u_raw - apex_u) / 0.22, 2.0))
			var w_outer: float = (1.8 + flare_w * apex_flare) * pow(env, 0.65)
			var w_inner: float = (2.8 if (f <= 1 and seg_u > 0.35) else 1.4) * pow(env, 0.55)
			if is_subtle:
				w_outer *= 0.45
				w_inner *= 0.55

			pts_in.append(p_base - n_out * w_inner)
			pts_mid.append(p_base)
			pts_out.append(p_base + n_out * w_outer)
			pts_u.append(u_raw)

		# 1. SOLID gap-free luminous outer cyan/orchid flare ribbon!
		if f <= 3:
			for s in range(pts_mid.size() - 1):
				var seg_u: float = float(s) / float(maxi(1, pts_mid.size() - 1))
				var u_m: float = pts_u[s]
				if f == 3 and sin(u_m * 28.0) < -0.1:
					continue
				var c_out: Color
				if is_subtle:
					c_out = Color(col_hot.r, col_hot.g, col_hot.b, 0.72 if f <= 1 else 0.45)
				elif f <= 1:
					c_out = col_hot if (absf(u_m - apex_u) < 0.32 or seg_u < 0.55) else col_core
				elif f == 2:
					c_out = col_hot if seg_u > 0.35 else Color(col_mid.r, col_mid.g, col_mid.b, 0.85)
				else:
					c_out = col_fade
				_fill_ribbon_quad(img, pts_mid[s], pts_out[s], pts_out[s + 1], pts_mid[s + 1], c_out)

		# 2. SOLID blinding pure-white inner whip-ribbon (matches reference's razor-clean white sweep!)
		for s in range(pts_mid.size() - 1):
			var seg_u: float = float(s) / float(maxi(1, pts_mid.size() - 1))
			var c_in: Color
			if is_subtle:
				c_in = Color(col_core.r, col_core.g, col_core.b, 0.85 if f <= 1 else 0.48)
			elif f <= 1:
				c_in = col_core if seg_u > 0.18 else col_hot
			elif f == 2:
				c_in = col_core if seg_u > 0.52 else col_hot
			elif f == 3:
				c_in = Color(col_hot.r, col_hot.g, col_hot.b, 0.82) if seg_u > 0.45 else col_fade
			else:
				c_in = Color(col_hot.r, col_hot.g, col_hot.b, 0.52 if f == 4 else 0.30)
			if f <= 2:
				_fill_ribbon_quad(img, pts_in[s], pts_mid[s], pts_mid[s + 1], pts_in[s + 1], c_in)
			_draw_bresenham(img, int(round(pts_mid[s].x)), int(round(pts_mid[s].y)),
				int(round(pts_mid[s + 1].x)), int(round(pts_mid[s + 1].y)), c_in)

		# 3. Bold SOLID wind-torn cyan spikes peeling tangentially off the apex flare (DomesticForce signature!)
		if not is_subtle and f <= 3:
			for sp_i in range(3):
				var su: float = clampf(apex_u + (float(sp_i) - 1.0) * 0.085, t_start + 0.05, t_end - 0.05)
				var sang: float = deg_to_rad(lerpf(a0_deg, a1_deg, su))
				var s_base := Vector2(cx + r_out * 1.05 * cos(sang), cy - r_out * 0.96 * sin(sang))
				var s_out := Vector2(cos(sang), -sin(sang)).normalized()
				var s_tan := Vector2(-sin(sang), -cos(sang)).normalized()
				if a1_deg < a0_deg:
					s_tan = -s_tan
				var spike_dir: Vector2 = (s_out * 0.36 - s_tan * 0.93).normalized()
				var spike_perp := Vector2(-spike_dir.y, spike_dir.x)
				var spike_len: float = (26.0 - float(sp_i) * 5.0) * (1.0 if f <= 1 else 0.62)
				var bw: float = (4.2 - float(sp_i) * 0.8) * (1.0 if f <= 1 else 0.55)
				var s_tip: Vector2 = s_base + s_out * 2.0 + spike_dir * spike_len
				var scol: Color = col_hot if f <= 2 else col_fade
				_fill_tri_px(img, s_base - spike_perp * bw, s_base + spike_perp * bw, s_tip, scol)
				if f == 0 and sp_i == 0:
					_fill_tri_px(img, s_base - spike_perp * (bw * 0.45), s_base + spike_perp * (bw * 0.45), s_base + spike_dir * (spike_len * 0.65), col_core)

		# 4. Explosive straight pure-white leading needle overshoot + crossing impact flash (f0..f2!)
		if not is_subtle and f <= 2 and lead_pt.length() > 1.0:
			var nlen: float = [36.0, 28.0, 14.0][f]
			var n_perp := Vector2(-lead_tan.y, lead_tan.x)
			var n_end: Vector2 = lead_pt + lead_tan * nlen
			if f <= 1:
				_fill_tri_px(img, lead_pt - n_perp * 1.8, lead_pt + n_perp * 1.8, n_end, col_core)
				var cdir: Vector2 = (n_perp * 0.82 + lead_tan * 0.57).normalized()
				var ca: float = 20.0 if f == 0 else 13.0
				_draw_bresenham(img, int(round(lead_pt.x - cdir.x * ca)), int(round(lead_pt.y - cdir.y * ca)),
					int(round(lead_pt.x + cdir.x * ca)), int(round(lead_pt.y + cdir.y * ca)), col_core)
			else:
				_draw_bresenham(img, int(round(lead_pt.x)), int(round(lead_pt.y)), int(round(n_end.x)), int(round(n_end.y)), Color(col_core.r, col_core.g, col_core.b, 0.72))

		# 5. Crisp 2px solid swirling wind-curl in wake + 3-4 tiny floating 1-2px sparkles
		if not is_subtle and f >= 1 and f <= 4:
			var curl_u: float = clampf(apex_u + 0.16, t_start + 0.05, t_end - 0.05)
			var cang: float = deg_to_rad(lerpf(a0_deg, a1_deg, curl_u))
			var c_center := Vector2(cx + (r_out - 18.0) * cos(cang), cy - (r_out - 18.0) * sin(cang))
			_draw_wind_curl(img, c_center, 8.5 + float(f) * 1.4, cang + 0.4, cang + 3.5, col_mid if f <= 2 else col_fade, 1 if f <= 2 else 0)

		var spark_n: int = (2 if f <= 1 else 1) if is_subtle else [3, 4, 4, 3, 2, 2][f]
		for _si in range(spark_n):
			var st: float = rng.randf_range(t_start, t_end)
			var sang: float = deg_to_rad(lerpf(a0_deg, a1_deg, st))
			var sr: float = r_out + rng.randf_range(-18.0, 14.0)
			var spx: int = int(round(cx + sr * cos(sang)))
			var spy: int = int(round(cy - sr * sin(sang)))
			var sc: Color = col_core if (f <= 1 and rng.randf() < 0.45) else (col_hot if rng.randf() < 0.6 else col_mid)
			if f >= 4:
				sc.a = 0.60 if f == 4 else 0.36
			_plot_dot(img, spx, spy, sc)
			if f <= 1 and rng.randf() < 0.40:
				_plot_dot(img, spx + 1, spy, sc)

		out.append(ImageTexture.create_from_image(img))
	return out


# ==============================================================================
# 2. SAKUGA RAILGUN NEEDLE THRUST (BLINDING WHITE SPEAR + SWIRLING WIND CURLS)
# ==============================================================================
func _build_thrust_frames(pal: Dictionary, w: int, h: int, seed_val: int) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var col_core: Color = pal["core"]
	var col_hot: Color = pal["hot"]
	var col_mid: Color = pal["mid"]
	var col_fade := Color(pal["deep"].r * 0.88 + 0.12, pal["deep"].g * 0.88 + 0.12, pal["deep"].b * 0.88 + 0.12, 0.55)
	var cy: float = float(h) * 0.5

	for f in range(6):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))

		var x_tail: float = 12.0 + float(f) * 16.0
		var x_tip: float = float(w) - 6.0
		var half_core: float = [5.5, 4.5, 3.0, 1.8, 1.0, 0.6][f]

		# Razor-sharp blinding white needle lance with luminous cyan/orchid edge flare (NO dark border!)
		if f <= 4:
			for px in range(int(x_tail), int(x_tip) + 1):
				var u: float = (float(px) - x_tail) / maxf(1.0, x_tip - x_tail)
				var rear_t: float = pow(clampf(u / 0.18, 0.0, 1.0), 0.7)
				var front_t: float = pow(clampf((1.0 - u) / 0.86, 0.0, 1.0), 0.85)
				var hh: float = half_core * rear_t * front_t
				if hh < 0.45:
					if u > 0.35 and f <= 2:
						_plot_dot(img, px, int(round(cy)), col_core)
					continue
				var y0: int = maxi(1, int(floor(cy - hh)))
				var y1: int = mini(h - 2, int(ceil(cy + hh)))
				for py in range(y0, y1 + 1):
					var v: float = absf(float(py) - cy) / maxf(0.5, hh)
					var c: Color
					if f <= 1:
						c = col_core if v < 0.58 else col_hot
					elif f == 2:
						c = col_core if v < 0.38 else (col_hot if v < 0.78 else col_mid)
					else:
						c = Color(col_hot.r, col_hot.g, col_hot.b, 0.72 if f == 3 else 0.42)
					_plot_dot(img, px, py, c)

		# Sakuga crossing burst glint at lance base + swirling pastel wind-curls peeling back!
		if f <= 2:
			var bx: float = 34.0 + float(f) * 12.0
			var arm: float = [22.0, 18.0, 11.0][f]
			_draw_bresenham(img, int(round(bx - arm * 0.65)), int(round(cy - arm)), int(round(bx + arm * 0.65)), int(round(cy + arm)), col_core if f == 0 else col_hot)
			_draw_bresenham(img, int(round(bx - arm * 0.65)), int(round(cy + arm)), int(round(bx + arm * 0.65)), int(round(cy - arm)), col_core if f == 0 else col_mid)
			# Asymmetric wind-torn backward wisps above & below shaft
			_draw_tapered_wisp(img, Vector2(bx + 18.0, cy - 4.0), Vector2(bx - 16.0, cy - 22.0), 2 if f == 0 else 1, col_hot, col_core)
			_draw_tapered_wisp(img, Vector2(bx + 26.0, cy + 4.0), Vector2(bx - 12.0, cy + 20.0), 2 if f == 0 else 1, col_mid, col_hot)

		# Delicate detached swirling C-shaped air-wake curls along the thrust wake
		if f >= 1 and f <= 4:
			var c_col: Color = col_mid if f <= 2 else col_fade
			_draw_wind_curl(img, Vector2(48.0 + float(f) * 14.0, cy - 13.0), 8.0 + float(f) * 1.5, 2.2, 5.4, c_col)
			_draw_wind_curl(img, Vector2(68.0 + float(f) * 12.0, cy + 12.0), 7.0 + float(f) * 1.4, -0.5, 2.5, col_hot if f <= 2 else col_fade)

		# 3-4 crisp needle speedlines + 1px floating sparkles
		var n_sp: int = [4, 4, 3, 2, 2, 1][f]
		for _si in range(n_sp):
			var sx: int = rng.randi_range(int(x_tail), w - 20)
			var sy: int = int(clampf(cy + rng.randf_range(-22.0, 22.0), 3.0, float(h - 4)))
			var slen: int = rng.randi_range(8, 22)
			var sc: Color = col_core if (f <= 1 and rng.randf() < 0.45) else (col_hot if rng.randf() < 0.55 else col_mid)
			if f >= 3:
				sc.a = 0.65 if f == 3 else 0.38
			_draw_bresenham(img, sx, sy, mini(w - 2, sx + slen), sy, sc)

		out.append(ImageTexture.create_from_image(img))
	return out


# ==============================================================================
# 3. BRANCHED PIXEL LIGHTNING POOLS (CURVED, LINEAR, VERTICAL, GROUND, WRAP)
# ==============================================================================
func _build_curved_bolt_variants(
	pal: Dictionary, w: int, h: int, cx: float, cy: float,
	radius: float, a0_deg: float, a1_deg: float, count: int, seed_val: int
) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	for _i in range(count):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		var r_var: float = radius + rng.randf_range(-4.0, 4.0)
		# Single crisp razor-thin curved lightning arc (clean, non-spaghetti!)
		_draw_curved_bolt(img, cx, cy, r_var, a0_deg, a1_deg, 8, 6.5, false, pal["core"], pal["hot"], pal["mid"], rng, 0.30)
		_apply_energy_halo(img, pal["mid"], 0.85)
		_apply_rim_outline(img, pal["rim"], 0.72)
		out.append(ImageTexture.create_from_image(img))
	return out


func _build_linear_bolt_variants(
	pal: Dictionary, w: int, h: int, p0: Vector2, p1: Vector2,
	count: int, jitter: float, forks: int, seed_val: int
) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	for _i in range(count):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		_draw_jagged_bolt(img, p0, p1, 9, jitter, forks, false, pal["core"], pal["hot"], pal["mid"], rng)
		_apply_energy_halo(img, pal["mid"], 0.85)
		_apply_rim_outline(img, pal["rim"], 0.72)
		out.append(ImageTexture.create_from_image(img))
	return out


func _build_enemy_wrap_variants(pal: Dictionary, w: int, h: int, count: int, seed_val: int) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	for _i in range(count):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		for _a in range(2):
			var ang0: float = rng.randf_range(0.0, TAU)
			var ang1: float = ang0 + rng.randf_range(1.2, 2.5)
			var rx: float = rng.randf_range(16.0, 28.0)
			var ry: float = rng.randf_range(20.0, 32.0)
			var p0 := Vector2(w * 0.5 + cos(ang0) * rx, h * 0.5 + sin(ang0) * ry)
			var p1 := Vector2(w * 0.5 + cos(ang1) * rx, h * 0.5 + sin(ang1) * ry)
			_draw_jagged_bolt(img, p0, p1, 5, 7.0, 1, false, pal["core"], pal["hot"], pal["mid"], rng)
		for _s in range(2):
			var sx: int = rng.randi_range(12, w - 13)
			var sy: int = rng.randi_range(12, h - 13)
			_plot_pixel_cross(img, sx, sy, 1, pal["core"], pal["hot"])
		_apply_energy_halo(img, pal["mid"], 0.85)
		_apply_rim_outline(img, pal["rim"], 0.72)
		out.append(ImageTexture.create_from_image(img))
	return out


func _build_charge_variants(pal: Dictionary, w: int, h: int, count: int, seed_val: int) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var center := Vector2(w * 0.5, h * 0.5)
	for _i in range(count):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		var ang: float = rng.randf_range(0.0, TAU)
		var r_start: float = rng.randf_range(14.0, 21.0)
		var p0 := center + Vector2(cos(ang), sin(ang)) * r_start
		var p1 := center + Vector2(rng.randf_range(-3.0, 3.0), rng.randf_range(-3.0, 3.0))
		_draw_jagged_bolt(img, p0, p1, 4, 4.5, 0, false, pal["core"], pal["hot"], pal["mid"], rng)
		_plot_pixel_cross(img, int(center.x), int(center.y), 2, pal["core"], pal["hot"])
		_apply_rim_outline(img, pal["rim"], 0.70)
		out.append(ImageTexture.create_from_image(img))
	return out


# ==============================================================================
# 4. ANIME PIXEL HIT-STAR, GROUND SHOCK RING & SPARK SPRITES
# ==============================================================================
func _build_hit_star_frames(pal: Dictionary, w: int, h: int, seed_val: int) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var cx: int = w / 2
	var cy: int = h / 2

	for f in range(5):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))

		if f == 0:
			# Blinding crisp 4-point impact star + razor diagonal cut line
			_draw_star_rays(img, cx, cy, 34, 4, pal["core"], pal["hot"])
			_draw_thick_line(img, cx - 32, cy + 20, cx + 32, cy - 20, 2, pal["core"])
			_draw_pixel_ellipse_ring(img, float(cx), float(cy), 14.0, 14.0, 2, pal["hot"], pal["mid"])
		elif f == 1:
			_draw_star_rays(img, cx, cy, 30, 3, pal["core"], pal["mid"])
			_draw_thick_line(img, cx - 36, cy + 22, cx + 36, cy - 22, 1, pal["hot"])
			_draw_pixel_ellipse_ring(img, float(cx), float(cy), 22.0, 22.0, 2, pal["mid"], pal["deep"])
			_draw_jagged_bolt(img, Vector2(cx - 24, cy - 18), Vector2(cx + 26, cy + 16), 5, 7.0, 1, false, pal["core"], pal["hot"], pal["mid"], rng)
		elif f == 2:
			_draw_star_rays(img, cx, cy, 22, 2, pal["hot"], pal["mid"])
			_draw_pixel_ellipse_ring(img, float(cx), float(cy), 29.0, 29.0, 1, pal["mid"], pal["deep"])
			_draw_jagged_bolt(img, Vector2(cx - 28, cy + 12), Vector2(cx + 24, cy - 20), 5, 8.0, 1, false, pal["hot"], pal["mid"], pal["accent"], rng)
		elif f == 3:
			for ang_deg in [25.0, 115.0, 205.0, 295.0]:
				var ang: float = deg_to_rad(ang_deg)
				var sx: int = cx + int(round(cos(ang) * 28.0))
				var sy: int = cy + int(round(sin(ang) * 28.0))
				_plot_pixel_cross(img, sx, sy, 2, pal["hot"], pal["mid"])
		else:
			for ang_deg in [35.0, 130.0, 220.0, 310.0]:
				var ang: float = deg_to_rad(ang_deg)
				var sx: int = cx + int(round(cos(ang) * 34.0))
				var sy: int = cy + int(round(sin(ang) * 34.0))
				var sc: Color = pal["mid"]
				sc.a = 0.65
				_plot_dot(img, sx, sy, sc)

		if f <= 2:
			_apply_rim_outline(img, pal["rim"], 0.78)
		out.append(ImageTexture.create_from_image(img))
	return out


func _build_pixel_ring_frames(pal: Dictionary, w: int, h: int, seed_val: int) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var cx: float = float(w) * 0.5
	var cy: float = float(h) * 0.5
	for f in range(5):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		var u: float = float(f) / 4.0
		var rx: float = lerpf(20.0, float(w) * 0.45, 1.0 - pow(1.0 - u, 1.8))
		var ry: float = lerpf(8.0, float(h) * 0.42, 1.0 - pow(1.0 - u, 1.8))
		var alpha: float = 1.0 if f <= 2 else (0.75 if f == 3 else 0.45)
		var main_c: Color = pal["core"] if f == 0 else (pal["hot"] if f == 1 else pal["mid"])
		main_c.a = alpha
		var sub_c: Color = pal["mid"] if f <= 1 else pal["deep"]
		sub_c.a = alpha * 0.9
		_draw_pixel_ellipse_ring(img, cx, cy, rx, ry, 2 if f <= 1 else 1, main_c, sub_c)
		if f <= 2:
			_draw_pixel_ellipse_ring(img, cx, cy, rx * 0.68, ry * 0.68, 1, pal["hot"] if f == 0 else pal["accent"], sub_c)
		# Crisp electric spikes radiating on outer ground ring
		var spikes: int = 8 if f <= 2 else 5
		for k in range(spikes):
			var ang: float = (TAU * float(k) / float(spikes)) + rng.randf_range(-0.2, 0.2)
			var x0: int = int(round(cx + cos(ang) * rx))
			var y0: int = int(round(cy + sin(ang) * ry))
			var x1: int = int(round(cx + cos(ang) * (rx + 7.0)))
			var y1: int = int(round(cy + sin(ang) * (ry + 3.0)))
			_draw_bresenham(img, x0, y0, x1, y1, main_c)
		if f <= 2:
			_apply_rim_outline(img, pal["rim"], 0.72)
		out.append(ImageTexture.create_from_image(img))
	return out


func _build_spark_cross(pal: Dictionary) -> Texture2D:
	var img := Image.create(9, 9, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	_plot_pixel_cross(img, 4, 4, 3, pal["core"], pal["hot"])
	_apply_rim_outline(img, pal["rim"], 0.75)
	return ImageTexture.create_from_image(img)


func _build_spark_diamond(pal: Dictionary) -> Texture2D:
	var img := Image.create(9, 9, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			var md: int = abs(dx) + abs(dy)
			if md == 0:
				img.set_pixel(4 + dx, 4 + dy, pal["core"])
			elif md == 1:
				img.set_pixel(4 + dx, 4 + dy, pal["hot"])
			elif md == 2:
				img.set_pixel(4 + dx, 4 + dy, pal["mid"])
	_apply_rim_outline(img, pal["rim"], 0.75)
	return ImageTexture.create_from_image(img)


func _build_spark_streak(pal: Dictionary) -> Texture2D:
	var img := Image.create(15, 7, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	_draw_bresenham(img, 2, 3, 12, 3, pal["hot"])
	_draw_bresenham(img, 5, 3, 11, 3, pal["core"])
	_plot_dot(img, 8, 2, pal["mid"])
	_plot_dot(img, 7, 4, pal["mid"])
	_apply_rim_outline(img, pal["rim"], 0.75)
	return ImageTexture.create_from_image(img)


func _build_spark_ember(pal: Dictionary) -> Texture2D:
	var img := Image.create(5, 5, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	img.set_pixel(2, 2, pal["core"])
	img.set_pixel(1, 2, pal["hot"])
	img.set_pixel(3, 2, pal["hot"])
	img.set_pixel(2, 1, pal["mid"])
	img.set_pixel(2, 3, pal["mid"])
	_apply_rim_outline(img, pal["rim"], 0.75)
	return ImageTexture.create_from_image(img)


# ==============================================================================
# LOW-LEVEL INTEGER PIXEL RASTERIZERS (ZERO AA, ZERO BLUR)
# ==============================================================================
func _draw_curved_bolt(
	img: Image, cx: float, cy: float, radius: float, a0_deg: float, a1_deg: float,
	segs: int, jitter: float, thick_trunk: bool,
	col_core: Color, col_glow: Color, col_fork: Color, rng: RandomNumberGenerator, fork_prob: float = 0.35
) -> void:
	var pts: Array[Vector2] = []
	for i in range(segs + 1):
		var u: float = float(i) / float(segs)
		var ang: float = deg_to_rad(lerpf(a0_deg, a1_deg, u))
		var env: float = sin(u * PI)
		var r_off: float = rng.randf_range(-jitter, jitter) * env
		var a_off: float = rng.randf_range(-0.08, 0.08) * env
		pts.append(Vector2(cx + (radius + r_off) * cos(ang + a_off), cy - (radius + r_off) * sin(ang + a_off)))

	for i in range(pts.size() - 1):
		var p0: Vector2 = pts[i]
		var p1: Vector2 = pts[i + 1]
		if thick_trunk:
			_draw_thick_line(img, int(round(p0.x)), int(round(p0.y)), int(round(p1.x)), int(round(p1.y)), 1, col_glow)
		_draw_bresenham(img, int(round(p0.x)), int(round(p0.y)), int(round(p1.x)), int(round(p1.y)), col_core)

		if i > 0 and i < pts.size() - 2 and rng.randf() < fork_prob:
			var tangent: Vector2 = (p1 - p0).normalized()
			var fork_ang: float = rng.randf_range(0.45, 0.90) * (1.0 if rng.randf() < 0.5 else -1.0)
			var fdir: Vector2 = tangent.rotated(fork_ang)
			var fmid: Vector2 = p0 + fdir * rng.randf_range(6.0, 10.0)
			var fend: Vector2 = fmid + fdir.rotated(rng.randf_range(-0.5, 0.5)) * rng.randf_range(5.0, 9.0)
			_draw_bresenham(img, int(round(p0.x)), int(round(p0.y)), int(round(fmid.x)), int(round(fmid.y)), col_glow)
			_draw_bresenham(img, int(round(fmid.x)), int(round(fmid.y)), int(round(fend.x)), int(round(fend.y)), col_fork)


func _draw_jagged_bolt(
	img: Image, p0: Vector2, p1: Vector2, segs: int, jitter: float,
	fork_count: int, thick_trunk: bool,
	col_core: Color, col_glow: Color, col_fork: Color, rng: RandomNumberGenerator
) -> void:
	var dir: Vector2 = p1 - p0
	var length: float = dir.length()
	if length < 3.0:
		return
	var perp: Vector2 = Vector2(-dir.y, dir.x) / length
	var pts: Array[Vector2] = []
	for i in range(segs + 1):
		var u: float = float(i) / float(segs)
		var env: float = sin(u * PI)
		var off: float = rng.randf_range(-jitter, jitter) * env
		pts.append(p0.lerp(p1, u) + perp * off)

	for i in range(pts.size() - 1):
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		if thick_trunk:
			_draw_thick_line(img, int(round(a.x)), int(round(a.y)), int(round(b.x)), int(round(b.y)), 1, col_glow)
		_draw_bresenham(img, int(round(a.x)), int(round(a.y)), int(round(b.x)), int(round(b.y)), col_core)

	# Sharp angled lightning forks
	var unit_dir: Vector2 = dir / length
	for _fi in range(fork_count):
		if pts.size() < 4:
			break
		var idx: int = rng.randi_range(1, pts.size() - 3)
		var start_p: Vector2 = pts[idx]
		var side: float = 1.0 if rng.randf() < 0.5 else -1.0
		var fdir: Vector2 = unit_dir.rotated(side * rng.randf_range(0.42, 0.92))
		var mid_p: Vector2 = start_p + fdir * rng.randf_range(length * 0.12, length * 0.24)
		var end_p: Vector2 = mid_p + fdir.rotated(rng.randf_range(-0.55, 0.55)) * rng.randf_range(length * 0.08, length * 0.18)
		_draw_bresenham(img, int(round(start_p.x)), int(round(start_p.y)), int(round(mid_p.x)), int(round(mid_p.y)), col_glow)
		_draw_bresenham(img, int(round(mid_p.x)), int(round(mid_p.y)), int(round(end_p.x)), int(round(end_p.y)), col_fork)


func _draw_star_rays(img: Image, cx: int, cy: int, reach: int, half_w: int, col_core: Color, col_outer: Color) -> void:
	for r in range(reach + 1):
		var t: float = float(r) / float(maxi(1, reach))
		var w_cur: int = maxi(0, int(round(float(half_w) * (1.0 - t) * (1.0 - t))))
		var c: Color = col_core if t < 0.48 else col_outer
		for d in range(-w_cur, w_cur + 1):
			_plot_dot(img, cx + r, cy + d, c)
			_plot_dot(img, cx - r, cy + d, c)
			_plot_dot(img, cx + d, cy + r, c)
			_plot_dot(img, cx + d, cy - r, c)
	var diag_reach: int = int(float(reach) * 0.52)
	for r in range(diag_reach + 1):
		var c2: Color = col_core if r < diag_reach / 2 else col_outer
		_plot_dot(img, cx + r, cy + r, c2)
		_plot_dot(img, cx - r, cy - r, c2)
		_plot_dot(img, cx + r, cy - r, c2)
		_plot_dot(img, cx - r, cy + r, c2)


func _draw_pixel_ellipse_ring(img: Image, cx: float, cy: float, rx: float, ry: float, thick: int, col_main: Color, col_sub: Color) -> void:
	var steps: int = maxi(24, int((rx + ry) * 3.0))
	for i in range(steps):
		var ang: float = TAU * float(i) / float(steps)
		var px: int = int(round(cx + cos(ang) * rx))
		var py: int = int(round(cy + sin(ang) * ry))
		_plot_dot(img, px, py, col_main)
		if thick >= 2:
			_plot_dot(img, px, py + 1, col_sub)
			_plot_dot(img, px + 1, py, col_sub)


func _plot_pixel_cross(img: Image, cx: int, cy: int, arm: int, col_center: Color, col_arm: Color) -> void:
	_plot_dot(img, cx, cy, col_center)
	for d in range(1, arm + 1):
		var c: Color = col_center if d == 1 and arm >= 2 else col_arm
		_plot_dot(img, cx + d, cy, c)
		_plot_dot(img, cx - d, cy, c)
		_plot_dot(img, cx, cy + d, c)
		_plot_dot(img, cx, cy - d, c)


func _draw_thick_line(img: Image, x0: int, y0: int, x1: int, y1: int, radius: int, col: Color) -> void:
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			if abs(dx) + abs(dy) <= radius:
				_draw_bresenham(img, x0 + dx, y0 + dy, x1 + dx, y1 + dy, col)


func _draw_bresenham(img: Image, x0: int, y0: int, x1: int, y1: int, col: Color) -> void:
	var dx: int = abs(x1 - x0)
	var sx: int = 1 if x0 < x1 else -1
	var dy: int = -abs(y1 - y0)
	var sy: int = 1 if y0 < y1 else -1
	var err: int = dx + dy
	var cx: int = x0
	var cy: int = y0
	while true:
		_plot_dot(img, cx, cy, col)
		if cx == x1 and cy == y1:
			break
		var e2: int = 2 * err
		if e2 >= dy:
			err += dy
			cx += sx
		if e2 <= dx:
			err += dx
			cy += sy


func _plot_dot(img: Image, x: int, y: int, col: Color) -> void:
	if x < 0 or y < 0 or x >= img.get_width() or y >= img.get_height():
		return
	var cur: Color = img.get_pixel(x, y)
	if cur.a < 0.05 or col.a >= cur.a:
		img.set_pixel(x, y, col)


func _apply_energy_halo(img: Image, halo_col: Color, alpha_thresh: float) -> void:
	var w: int = img.get_width()
	var h: int = img.get_height()
	var pts: Array[Vector2i] = []
	for y in range(1, h - 1):
		for x in range(1, w - 1):
			if img.get_pixel(x, y).a >= 0.05:
				continue
			if (
				img.get_pixel(x - 1, y).a >= alpha_thresh
				or img.get_pixel(x + 1, y).a >= alpha_thresh
				or img.get_pixel(x, y - 1).a >= alpha_thresh
				or img.get_pixel(x, y + 1).a >= alpha_thresh
			):
				pts.append(Vector2i(x, y))
	var hc := Color(halo_col.r, halo_col.g, halo_col.b, 0.90)
	for pt in pts:
		img.set_pixel(pt.x, pt.y, hc)


func _apply_rim_outline(img: Image, rim_col: Color, alpha_thresh: float) -> void:
	var w: int = img.get_width()
	var h: int = img.get_height()
	var rim_pts: Array[Vector2i] = []
	for y in range(1, h - 1):
		for x in range(1, w - 1):
			if img.get_pixel(x, y).a >= 0.05:
				continue
			if (
				img.get_pixel(x - 1, y).a >= alpha_thresh
				or img.get_pixel(x + 1, y).a >= alpha_thresh
				or img.get_pixel(x, y - 1).a >= alpha_thresh
				or img.get_pixel(x, y + 1).a >= alpha_thresh
			):
				rim_pts.append(Vector2i(x, y))
	for pt in rim_pts:
		img.set_pixel(pt.x, pt.y, rim_col)


# ==============================================================================
# 8. GWEN-STYLE ATK2 SAKUGA PIXEL VFX (LOOPING HORIZ WHIP-SWEEP + TWIN WHIP-SNIP)
# ==============================================================================
func _draw_tapered_wisp(img: Image, p0: Vector2, p1: Vector2, base_r: int, col_body: Color, col_tip: Color) -> void:
	var steps: int = maxi(4, int(ceil(p0.distance_to(p1))))
	for i in range(steps + 1):
		var u: float = float(i) / float(steps)
		var pt: Vector2 = p0.lerp(p1, u)
		var r: int = base_r if u < 0.45 else 0
		var c: Color = col_tip if u < 0.30 else col_body
		var ix: int = int(round(pt.x))
		var iy: int = int(round(pt.y))
		if r <= 0:
			_plot_dot(img, ix, iy, c)
		else:
			for dy in range(-r, r + 1):
				for dx in range(-r, r + 1):
					if abs(dx) + abs(dy) <= r:
						_plot_dot(img, ix + dx, iy + dy, c)


func _draw_wind_curl(img: Image, center: Vector2, rad: float, a0: float, a1: float, col: Color, thick_r: int = 1) -> void:
	var steps: int = 20
	var prev := Vector2i(-999, -999)
	for i in range(steps + 1):
		var u: float = float(i) / float(steps)
		var a: float = lerpf(a0, a1, u)
		var rr: float = rad * (1.0 - 0.38 * u)
		var ix: int = int(round(center.x + rr * cos(a)))
		var iy: int = int(round(center.y + rr * sin(a) * 0.72))
		if prev.x != -999:
			if thick_r > 0 and u < 0.65:
				_draw_thick_line(img, prev.x, prev.y, ix, iy, thick_r, col)
			else:
				_draw_bresenham(img, prev.x, prev.y, ix, iy, col)
		prev = Vector2i(ix, iy)


func _build_persp_sweep_frames(pal: Dictionary, w: int, h: int, seed_val: int) -> Array[Texture2D]:
	# Directly mirrors the left-side horizontal sakuga loop-sweep in reference:
	# SOLID silky pure-white rear loop -> vibrant neon orchid-pink horizontal sweep + C-curls -> razor white needle!
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var col_core: Color = pal["core"]
	var col_hot: Color = pal["hot"]
	var col_mid: Color = pal["mid"]
	var col_fade := Color(pal["deep"].r * 0.86 + 0.14, pal["deep"].g * 0.86 + 0.14, pal["deep"].b * 0.86 + 0.14, 0.52)
	var cx: float = float(w) * 0.44
	var cy: float = float(h) * 0.52
	var rx: float = float(w) * 0.44
	var ry: float = float(h) * 0.28

	for f in range(6):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		var t_start: float = [0.00, 0.12, 0.28, 0.44, 0.60, 0.74][f]
		var t_end: float   = [0.90, 1.00, 1.00, 0.96, 0.90, 0.84][f]
		var w_scale: float = [1.00, 0.90, 0.58, 0.32, 0.16, 0.08][f]
		var steps: int = 44

		var pts_top: Array[Vector2] = []
		var pts_mid: Array[Vector2] = []
		var pts_bot: Array[Vector2] = []
		var pts_u: Array[float] = []
		var lead_pt := Vector2(cx + rx, cy)

		for s in range(steps + 1):
			var u: float = lerpf(t_start, t_end, float(s) / float(steps))
			var seg_u: float = float(s) / float(steps)
			var ang: float = deg_to_rad(lerpf(214.0, -14.0, u))
			var p_c := Vector2(cx + rx * cos(ang), cy + ry * sin(ang) - 4.0 * cos(ang))
			lead_pt = p_c
			# Normal pointing outward vertically/radially for smooth ribbon thickness
			var n_v := Vector2(0.28 * cos(ang), sin(ang)).normalized()
			if n_v.length() < 0.1:
				n_v = Vector2(0.0, 1.0)
			var env: float = pow(sin(clampf(seg_u, 0.0, 1.0) * PI), 0.62)
			# Bold 5-6px flare at rear loop bend (u~0.18) AND front strike curve (u~0.78), sleek 2-3px in between!
			var flare: float = 1.4 + exp(-pow((u - 0.18) / 0.16, 2.0)) * 5.0 + exp(-pow((u - 0.78) / 0.18, 2.0)) * 3.2
			var hw: float = flare * w_scale * env
			pts_top.append(p_c - n_v * (hw * 0.55))
			pts_mid.append(p_c)
			pts_bot.append(p_c + n_v * (hw * 0.85))
			pts_u.append(u)

		# SOLID gap-free sakuga sweep ribbon (pure white rear hook & leading edge, vibrant orchid-pink body!)
		for s in range(pts_mid.size() - 1):
			var u_m: float = pts_u[s]
			var c_body: Color
			var c_core: Color
			if f <= 1:
				c_body = col_core if (u_m < 0.24) else (col_mid if u_m < 0.64 else col_hot)
				c_core = col_core if (u_m < 0.34 or u_m > 0.58) else col_mid
			elif f == 2:
				c_body = col_mid if u_m < 0.62 else col_hot
				c_core = col_core if u_m > 0.68 else col_mid
			else:
				c_body = col_fade
				c_core = Color(col_mid.r, col_mid.g, col_mid.b, 0.62 if f == 3 else 0.34)
			if f <= 3:
				_fill_ribbon_quad(img, pts_mid[s], pts_bot[s], pts_bot[s + 1], pts_mid[s + 1], c_body)
			if f <= 2:
				_fill_ribbon_quad(img, pts_top[s], pts_mid[s], pts_mid[s + 1], pts_top[s + 1], c_core)
			_draw_bresenham(img, int(round(pts_mid[s].x)), int(round(pts_mid[s].y)),
				int(round(pts_mid[s + 1].x)), int(round(pts_mid[s + 1].y)), c_core)

		# Razor-sharp straight white leading needle + sakuga cross-glint (f0..f2)
		if f <= 2:
			var nlen: float = [32.0, 24.0, 12.0][f]
			var n_end := Vector2(minf(float(w - 2), lead_pt.x + nlen), lead_pt.y - 3.0)
			if f <= 1:
				_fill_tri_px(img, lead_pt + Vector2(0, -1.6), lead_pt + Vector2(0, 1.6), n_end, col_core)
				var gx: int = int(round(lead_pt.x)) - 4
				var gy: int = int(round(lead_pt.y))
				var ga: int = 18 if f == 0 else 12
				_draw_bresenham(img, gx - ga / 2, gy - ga, gx + ga / 2, gy + ga, col_core)
				_draw_bresenham(img, gx - ga, gy + ga / 3, gx + ga, gy - ga / 3, col_hot)
			else:
				_draw_bresenham(img, int(round(lead_pt.x)), int(round(lead_pt.y)), int(round(n_end.x)), int(round(n_end.y)), col_hot)

		# Bold solid swirling orchid-pink C-curls around waist (exact signature of left character in reference!)
		if f <= 4:
			var curl_c: Color = col_mid if f <= 2 else col_fade
			_draw_wind_curl(img, Vector2(cx - 20.0 - float(f) * 4.0, cy - 13.0), 10.5 + float(f) * 1.4, 2.5, 5.8, curl_c, 1 if f <= 2 else 0)
			_draw_wind_curl(img, Vector2(cx + 8.0 - float(f) * 3.0, cy + 15.0), 9.0 + float(f) * 1.2, -0.4, 2.7, col_mid if f <= 1 else col_fade, 1 if f <= 1 else 0)
			if f <= 2:
				_fill_tri_px(img, Vector2(cx - rx * 0.72, cy + 6.0), Vector2(cx - rx * 0.72, cy + 11.0), Vector2(cx - rx * 0.98, cy + 16.0), col_mid)

		# Crisp floating 1-2px dust-mote sparkles
		for _si in range([4, 4, 3, 2, 2, 1][f]):
			var sx: int = rng.randi_range(16, w - 16)
			var sy: int = rng.randi_range(10, h - 10)
			var sc: Color = col_core if (f <= 1 and rng.randf() < 0.4) else col_mid
			if f >= 3:
				sc.a = 0.55 if f == 3 else 0.32
			_plot_dot(img, sx, sy, sc)

		out.append(ImageTexture.create_from_image(img))
	return out


func _build_snip_x_frames(pal: Dictionary, w: int, h: int, seed_val: int) -> Array[Texture2D]:
	# Twin SOLID curved sakuga whip-ribbons (upper ice-cyan, lower pastel orchid-pink) snapping into blinding white X-burst!
	var out: Array[Texture2D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var col_core: Color = pal["core"]
	var col_hot: Color = pal["hot"]
	var col_mid: Color = pal["mid"]
	var col_fade := Color(pal["deep"].r * 0.86 + 0.14, pal["deep"].g * 0.86 + 0.14, pal["deep"].b * 0.86 + 0.14, 0.52)
	var cy: float = float(h) * 0.5

	for f in range(6):
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		var open_px: float = [58.0, 28.0, 12.0, 5.0, 2.0, 1.0][f]
		var x_piv: float = 12.0
		var x_tip: float = float(w) - 10.0
		var x_hit: float = float(w) * 0.58

		# 1. Twin SOLID curved whip-ribbons closing rapidly (ZERO railroad-track gaps!)
		if f <= 3:
			for side in [-1.0, 1.0]:
				var s_col: Color = col_hot if side < 0.0 else col_mid
				var p_in: Array[Vector2] = []
				var p_out: Array[Vector2] = []
				var steps: int = 28
				for s in range(steps + 1):
					var u: float = float(s) / float(steps)
					var px_f: float = lerpf(x_piv, x_tip, u)
					var arch: float = sin(u * PI) * (10.0 if f <= 1 else 4.0)
					var py_f: float = cy + side * (open_px * pow(u, 0.82) + arch)
					var flare: float = (1.2 + exp(-pow((u - 0.55) / 0.24, 2.0)) * (6.2 if f == 0 else (4.4 if f == 1 else 2.2))) * sin(clampf(u, 0.0, 1.0) * PI)
					p_in.append(Vector2(px_f, py_f))
					p_out.append(Vector2(px_f, py_f + side * flare))
				for s in range(steps):
					var u_m: float = float(s) / float(steps)
					_fill_ribbon_quad(img, p_in[s], p_out[s], p_out[s + 1], p_in[s + 1], s_col if f <= 2 else col_fade)
					var c_edge: Color = col_core if (f <= 1 and u_m > 0.22) else (s_col if f <= 2 else col_fade)
					_draw_bresenham(img, int(round(p_in[s].x)), int(round(p_in[s].y)), int(round(p_in[s + 1].x)), int(round(p_in[s + 1].y)), c_edge)

		# 2. Blinding pure-white sakuga cross-needle starburst at bite point!
		if f <= 4:
			var arm_x: float = [42.0, 48.0, 38.0, 24.0, 14.0][f]
			var arm_y: float = [52.0, 58.0, 44.0, 26.0, 14.0][f]
			var bw: float = [3.2, 2.8, 1.8, 1.0, 0.6][f]
			var c_hi: Color = col_core if f <= 2 else Color(col_hot.r, col_hot.g, col_hot.b, 0.72 if f == 3 else 0.40)
			for diag in [Vector2(arm_x, -arm_y), Vector2(-arm_x * 0.72, arm_y * 0.72), Vector2(arm_x, arm_y), Vector2(-arm_x * 0.72, -arm_y * 0.72)]:
				var dn: Vector2 = diag.normalized()
				var dp := Vector2(-dn.y, dn.x)
				var base_c := Vector2(x_hit, cy)
				var col_d: Color = col_hot if diag.y < 0.0 else col_mid
				if f <= 2:
					_fill_tri_px(img, base_c - dp * (bw * 1.4), base_c + dp * (bw * 1.4), base_c + diag, col_d)
					_fill_tri_px(img, base_c - dp * (bw * 0.7), base_c + dp * (bw * 0.7), base_c + diag * 0.85, c_hi)
				else:
					_draw_bresenham(img, int(round(x_hit)), int(round(cy)), int(round(x_hit + diag.x)), int(round(cy + diag.y)), c_hi)
			if f <= 2:
				_fill_tri_px(img, Vector2(x_hit - arm_x * 0.8, cy), Vector2(x_hit, cy - 2.0), Vector2(minf(float(w - 2), x_hit + arm_x * 1.35), cy), col_core)
				_fill_tri_px(img, Vector2(x_hit - arm_x * 0.8, cy), Vector2(x_hit, cy + 2.0), Vector2(minf(float(w - 2), x_hit + arm_x * 1.35), cy), col_core)

		if f >= 1 and f <= 4:
			_draw_wind_curl(img, Vector2(x_hit - 14.0, cy - 22.0), 8.5 + float(f) * 1.4, 2.4, 5.2, col_hot if f <= 2 else col_fade, 1 if f <= 2 else 0)
			_draw_wind_curl(img, Vector2(x_hit - 10.0, cy + 22.0), 8.5 + float(f) * 1.4, -0.4, 2.4, col_mid if f <= 2 else col_fade, 1 if f <= 2 else 0)
		for _si in range([4, 5, 4, 3, 2, 1][f]):
			var sx: int = int(clampf(x_hit + rng.randf_range(-44.0, 44.0), 4.0, float(w - 5)))
			var sy: int = int(clampf(cy + rng.randf_range(-42.0, 42.0), 4.0, float(h - 5)))
			var sc: Color = col_core if (f <= 1 and rng.randf() < 0.5) else (col_hot if rng.randf() < 0.5 else col_mid)
			if f >= 4:
				sc.a = 0.42
			_plot_dot(img, sx, sy, sc)

		out.append(ImageTexture.create_from_image(img))
	return out
