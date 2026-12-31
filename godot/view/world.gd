class_name World extends Node3D
## A real place on a real day: its land out of laser heights, its fields, ways, village and
## woods as the maps of the time show them, and the same place as things a round can strike.
## Everything about the place lies in assets/places/<name>/ (tools/map); a new one needs no code.

const PLACES := "res://assets/places/"
const TEX := "res://assets/tex/"
const LAYERS := ["grass", "meadow", "dry", "soil", "forest", "road", "mud", "rock"]
const CHUNK := 128

var ground: Ground
var scenery := Scenery.new()
var growth: Growth
var village: Village
var weeds: Weeds
var carpet: Carpet          ## corn, hay, flax, potatoes round the eye
var data: Dictionary
var place := ""
var half := 1024.0          ## m from the middle to the edge
var sun: DirectionalLight3D
var env: Environment
var trail: Trail
var grass: Array = []
var near_level := 1.0       ## how thick the grass is (quality)
var _dir := ""


func setup(level := 1.0, name_ := "malinava") -> World:
	for p: Array in parts(level, name_): (p[1] as Callable).call()
	return self


## The same bit by bit, for whoever wants to show how far it is: [what is made, the way to make it] one after another.
func parts(level := 1.0, name_ := "malinava") -> Array:
	near_level = level
	place = name_
	_dir = PLACES + name_ + "/"
	data = JSON.parse_string(FileAccess.get_file_as_string(_dir + "place.json"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var out: Array = [["land", _lay_out], ["land", _land], ["growth", func() -> void:
		growth = Growth.new()
		add_child(growth)
		growth.setup(ground, scenery)]]
	for kind: String in data.plants: out.append(["growth", func() -> void: growth.plant(kind, data.plants[kind], rng)])
	out.append(["growth", func() -> void: growth.horizon(data.horizon, data.get("stands", []), rng, half + 420.0)])
	for i in ROOTS: out.append(["growth", func() -> void: growth.root_some(i, ROOTS)])
	out.append(["growth", func() -> void:
		weeds = Weeds.new()
		add_child(weeds)
		weeds.setup(growth, _dir + "weeds.bin", data.get("weeds", []), half)])
	out.append(["village", func() -> void:
		village = Village.new()
		add_child(village)
		village.setup(self)])
	out.append(["fields", func() -> void:
		carpet = Carpet.new()
		add_child(carpet)
		carpet.ground = ground
		carpet.thick = clampf(near_level, 0.35, 1.0)
		carpet.setup(growth.kit, growth.meshes(), FileAccess.get_file_as_bytes(_dir + "kinds.bin").to_int32_array(), half)
		_grass()])
	return out


const ROOTS := 8


func _lay_out() -> void:
	ground = Ground.from_map(_dir.trim_suffix("/"))
	half = ground.half
	scenery.ground = ground
	ground.masks = _numbers("ground_a.png")
	ground.kinds = _numbers("ground_b.png")
	var h := Image.create_from_data(ground.n, ground.n, false, Image.FORMAT_RF, ground.h.to_byte_array())
	RenderingServer.global_shader_parameter_set("land_frame", Vector4(half, 0.5 / half, 1.0 / (2.0 * half + 1.0), 0.0))
	RenderingServer.global_shader_parameter_set("land_height", ImageTexture.create_from_image(h))
	RenderingServer.global_shader_parameter_set("land_a", load(_dir + "ground_a.png"))
	RenderingServer.global_shader_parameter_set("land_b", load(_dir + "ground_b.png"))
	trail = Trail.new()
	trail.limit = maxf(0.0, half - Trail.HALF)
	add_child(trail)
	RenderingServer.global_shader_parameter_set("land_trail", trail.get_texture())
	_sky()


func _numbers(file: String) -> Image:
	var i := (load(_dir + file) as Texture2D).get_image()
	if i.is_compressed(): i.decompress()
	return i


# ---- sky and light

func _sky() -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/sky/noon.json"))
	var d := Spec.v3(j.dir)
	var pano := PanoramaSkyMaterial.new()
	pano.panorama = load("res://assets/sky/noon.hdr")
	var sky := Sky.new()
	sky.sky_material = pano
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 0.72
	env.ssao_enabled = true
	env.ssao_radius = 1.6
	env.ssao_intensity = 2.0
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_hdr_threshold = 1.6
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_density = 0.00042
	env.fog_light_color = Color(0.62, 0.72, 0.86)
	env.fog_light_energy = 0.9
	env.fog_aerial_perspective = 0.45
	env.fog_sun_scatter = 0.12
	env.fog_sky_affect = 0.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.955, 0.875)
	sun.light_energy = 3.3
	sun.light_angular_distance = 0.5
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 420.0
	sun.directional_shadow_split_1 = 0.03
	sun.directional_shadow_split_2 = 0.10
	sun.directional_shadow_split_3 = 0.32
	sun.directional_shadow_blend_splits = true
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.0
	# the picture of the sky is turned until its sun stands over the right quarter for the hour
	var turn := deg_to_rad(float(data.sun.azimuth)) - atan2(d.x, -d.z)
	env.sky_rotation = Vector3(0, -turn, 0)
	d = d.rotated(Vector3.UP, -turn)
	sun.basis = Basis.looking_at(-d, Vector3.UP)
	add_child(sun)


# ---- the land itself

static func _grid_mesh(size: float, step: float, skirt: float, hole := 0.0) -> ArrayMesh:
	var n := int(size / step)
	var p := PackedVector3Array()
	var ix := PackedInt32Array()
	var half := size * 0.5
	for j in n + 1:
		for i in n + 1: p.append(Vector3(i * step - half, 0, j * step - half))
	for j in n:
		for i in n:
			var x := (i + 0.5) * step - half
			var z := (j + 0.5) * step - half
			if hole > 0.0 and maxf(absf(x), absf(z)) < hole: continue
			var a := j * (n + 1) + i
			ix.append_array([a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1])
	if skirt > 0.0:
		var rim: Array = []
		for i in n: rim.append(i)
		for j in n: rim.append(j * (n + 1) + n)
		for i in n: rim.append(n * (n + 1) + n - i)
		for j in n: rim.append((n - j) * (n + 1))
		var b := p.size()
		for k: int in rim: p.append(p[k] - Vector3(0, skirt, 0))
		var m := rim.size()
		for k in m:
			var q := (k + 1) % m
			ix.append_array([rim[k], b + k, rim[q], rim[q], b + k, b + q])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = p
	arr[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return mesh


func _layers(kind: String) -> Texture2DArray:
	var pics: Array[Image] = []
	for l: String in LAYERS: pics.append(Gfx.tex(TEX + l + "_" + kind + ".png").get_image())
	var t := Texture2DArray.new()
	t.create_from_images(pics)
	return t


func _land() -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ground.gdshader")
	m.set_shader_parameter("tex_ch", _layers("ch"))
	m.set_shader_parameter("tex_nr", _layers("nr"))
	var means := PackedVector3Array()
	for l: String in LAYERS:
		var i := Gfx.tex(TEX + l + "_ch.png").get_image()
		if i.is_compressed(): i.decompress()
		i.clear_mipmaps()
		i.resize(1, 1, Image.INTERPOLATE_TRILINEAR)
		var c := i.get_pixel(0, 0).srgb_to_linear()
		means.append(Vector3(c.r, c.g, c.b))
	m.set_shader_parameter("mean", means)
	var r := CHUNK * 0.5
	var levels := [[_grid_mesh(CHUNK, 1.0, 1.5), 0.0, 210.0], [_grid_mesh(CHUNK, 2.0, 3.0), 210.0, 460.0], [_grid_mesh(CHUNK, 4.0, 4.0), 460.0, 1100.0], [_grid_mesh(CHUNK, 8.0, 5.0), 1100.0, 0.0]]
	var n := int(2.0 * half / CHUNK)
	for j in n:
		for i in n:
			var x := (i + 0.5) * CHUNK - half
			var z := (j + 0.5) * CHUNK - half
			var lo := INF
			var hi := -INF
			for a in range(0, 17):
				for b in range(0, 17):
					var y := ground.height(x + (a - 8) * 8.0, z + (b - 8) * 8.0)
					lo = minf(lo, y)
					hi = maxf(hi, y)
			for l: Array in levels:
				var o := MeshInstance3D.new()
				o.mesh = l[0]
				o.material_override = m
				o.position = Vector3(x, 0, z)
				o.custom_aabb = AABB(Vector3(-r, lo - 6.0, -r), Vector3(CHUNK, hi - lo + 10.0, CHUNK))
				o.visibility_range_begin = l[1]
				o.visibility_range_end = l[2]
				o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(o)
	var f := m.duplicate() as ShaderMaterial
	f.set_shader_parameter("far", true)
	var raw := FileAccess.get_file_as_bytes(_dir + "far.f32")
	f.set_shader_parameter("far_height", ImageTexture.create_from_image(Image.create_from_data(513, 513, false, Image.FORMAT_RF, raw)))
	f.set_shader_parameter("far_cover", load(_dir + "far_cover.png"))
	var o := MeshInstance3D.new()
	o.mesh = _grid_mesh(8192.0, 16.0, 0.0, half)
	o.material_override = f
	o.custom_aabb = AABB(Vector3(-4096, -120, -4096), Vector3(8192, 400, 8192))
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)


# ---- grass

static func _tuft(blades: int, spread: float, width: float, rng: RandomNumberGenerator, two: bool) -> ArrayMesh:
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	for i in blades:
		var a := rng.randf() * TAU
		var r := sqrt(rng.randf()) * spread
		var root := Vector3(cos(a) * r, 0, sin(a) * r)
		var turn := rng.randf() * TAU
		var side := Vector3(cos(turn), 0, sin(turn)) * width * rng.randf_range(0.7, 1.3) * 0.5
		var lean := Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.02, 0.16) + Vector3(-side.z, 0, side.x).normalized() * rng.randf_range(-0.1, 0.1)
		var h := rng.randf_range(0.55, 1.0)
		var mid := root + lean * 0.35 + Vector3.UP * h * 0.55
		var tip := root + lean + Vector3.UP * h
		if two: for v: Vector3 in [root - side, mid - side * 0.8, root + side, root + side, mid - side * 0.8, mid + side * 0.8, mid - side * 0.8, tip, mid + side * 0.8]: p.append(v)
		else: for v: Vector3 in [root - side, tip, root + side]: p.append(v)
	for v in p: n.append(Vector3.UP)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = p
	arr[Mesh.ARRAY_NORMAL] = n
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return mesh


## How much of the picture is wanted (Gfx), while the world stands: what changes is made anew at once.
func settle(m: Menu) -> void:
	env.ssao_enabled = m.shade > 0
	env.glow_enabled = true
	var q: Array = Gfx.SUN[m.shadows]
	sun.shadow_enabled = not q.is_empty()
	if not q.is_empty():
		RenderingServer.directional_shadow_atlas_set_size(q[0], true)
		RenderingServer.directional_soft_shadow_filter_set_quality(q[3])
		sun.directional_shadow_max_distance = q[1]
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if q[2] == 4 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		sun.directional_shadow_split_1 = 0.03 if q[2] == 4 else 0.12
	growth.soften()
	carpet.soften()
	growth.sharpen(Gfx.FAR[m.trees])
	thicken(Gfx.THICK[m.plants])


func thicken(level: float) -> void:
	if is_equal_approx(level, near_level): return
	near_level = level
	for g: Array in grass: for t: Array in g[1]: (t[0] as Node).queue_free()
	grass.clear()
	_grass()
	carpet.thicken(clampf(level, 0.35, 1.0))
	follow(_eye)                     # at once, also while the fight stands still


func _grass() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	# [tile, tiles each way, tufts a tile, reach, from, tuft]
	var rings := [
		[6.0, 4, int(1150 * near_level), 26.0, 0.0, _tuft(11, 0.13, 0.010, rng, true), 1.0],
		[20.0, 4, int(2600 * near_level), 86.0, 22.0, _tuft(6, 0.30, 0.030, rng, false), 1.0],
		[64.0, 3, int(5200 * near_level), 215.0, 74.0, _tuft(5, 0.62, 0.10, rng, false), 1.0],
	]
	for g: Array in rings:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/grass.gdshader")
		m.set_shader_parameter("reach", g[3])
		m.set_shader_parameter("fade_in", g[4])
		m.set_shader_parameter("broad", 1.0 / near_level)
		m.set_shader_parameter("carpet", carpet.fields.keys().reduce(func(a: int, k: int) -> int: return a | (1 << k), 0))
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = g[5]
		mm.instance_count = g[2]
		var side: float = g[0]
		var per := ceili(sqrt(float(g[2])))
		for i: int in g[2]:
			var x := (i % per + rng.randf()) / per * side
			var z := (i / per + rng.randf()) / per * side
			mm.set_instance_transform(i, Transform3D(Basis(), Vector3(x, 0, z)))
		var tiles: Array = []
		for j in range(-int(g[1]) - 1, int(g[1]) + 1):
			for i in range(-int(g[1]) - 1, int(g[1]) + 1):
				var o := MultiMeshInstance3D.new()
				o.multimesh = mm
				o.material_override = m
				o.custom_aabb = AABB(Vector3(0, -60, 0), Vector3(side, 120, side))
				o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				o.layers = 1
				add_child(o)
				tiles.append([o, i, j])
		grass.append([side, tiles, Vector2i(1 << 20, 0)])


var _eye := Vector3.ZERO

func follow(eye: Vector3) -> void:
	_eye = eye
	RenderingServer.global_shader_parameter_set("land_eye", Vector4(eye.x, eye.y, eye.z, 0))
	trail.follow(eye)
	carpet.follow(eye)
	weeds.follow(eye)
	for g: Array in grass:
		var c := Vector2i(roundi(eye.x / g[0]), roundi(eye.z / g[0]))
		if c == g[2]: continue
		g[2] = c
		for t: Array in g[1]:
			var x: float = (c.x + t[1]) * g[0]
			var z: float = (c.y + t[2]) * g[0]
			var y := ground.height(x + g[0] * 0.5, z + g[0] * 0.5)
			t[0].position = Vector3(x, 0, z)
			t[0].custom_aabb = AABB(Vector3(-0.5, y - 14.0, -0.5), Vector3(g[0] + 1.0, 30.0, g[0] + 1.0))


# ---- what stands between two points

## The corn round those who stand so far off that no other is drawn there.
func carpet_afar(eye: Vector3, tanks: Array) -> void:
	if carpet == null: return
	var at: Array = tanks.filter(func(t: Tank) -> bool: return not t.off).map(func(t: Tank) -> Vector3: return t.position)
	carpet.afar(eye, at)
	weeds.afar(eye, at)


## Reed, hemp and such, taller than a man, that a look goes through.
func reeds(a: Vector3, b: Vector3) -> float: return weeds.through(a, b) if weeds != null else 0.0


func hedge_at(p: Vector3) -> bool: return growth.hedge_at(p)
func hedged(a: Vector3, b: Vector3, free := 5.0) -> float: return growth.hedged(a, b, free)
func leaves(a: Vector3, b: Vector3) -> float: return scenery.leaves(a, b)
func crush(at: Transform3D, wide: Vector2, ahead := 1.0) -> int: return growth.crush(at, wide, ahead) + village.crush(at, wide, ahead)


## Can a tank be at this place at all: on the map and not over its edge.
func inside(x: float, z: float, margin := 60.0) -> bool:
	return maxf(absf(x), absf(z)) < half - margin


## Where the tanks stand, for what grows: leaves bend round them (shaders/tanks.gdshaderinc).
static func stand(views: Array) -> void:
	for i in 2:
		var hull := Projection(Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4.ZERO)
		var turret := hull
		if i < views.size():
			var v: Array = views[i]
			hull = Projection(((v[0].hull as Node3D).global_transform * Transform3D(Basis.from_scale(v[1].size * 0.5), v[1].get_center())).affine_inverse())
			turret = Projection(((v[0].turret as Node3D).global_transform * Transform3D(Basis.from_scale(v[2].size * 0.5), v[2].get_center())).affine_inverse())
		RenderingServer.global_shader_parameter_set("tank_hull_" + "ab"[i], hull)
		RenderingServer.global_shader_parameter_set("tank_turret_" + "ab"[i], turret)
