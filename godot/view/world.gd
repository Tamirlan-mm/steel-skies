class_name World extends Node3D
## The Bocage at noon: land, fields, grass, woods, hedgerows, village, road and sky,
## all from the old game's own map, and the same map as things a round can strike.

const MAP := "res://assets/map/"
const TEX := "res://assets/tex/"
const LAYERS := ["grass", "meadow", "dry", "soil", "forest", "road", "mud", "rock"]
const CHUNK := 64
const STEM := {"oak": 0.42, "poplar": 0.33, "fruit": 0.13}
const BUILT := {"oak": 20.0, "poplar": 22.0, "fruit": 5.5}   ## the height a tree's mesh has

var ground: Ground
var scenery := Scenery.new()
var data: Dictionary
var sun: DirectionalLight3D
var env: Environment
var trail: Trail
var grass: Array = []
var near_level := 1.0       ## how thick the grass is (quality)
var _slots := {}            ## tree key -> [[MultiMesh, index], ...]
var _look := {}             ## tree key -> {kind, v, at}
var _falling: Array = []
var _bending: Array = []     ## bushes going down under a tank: [bush, way, 0..1]
var _hedges := 0            ## keys of the bushes run below zero
var _flora := {}
var _leaf := {}
var _bark: ShaderMaterial
var _bushes := {}           ## 4 m cell -> [[[MultiMesh, index], ...], transform, height, up]


func setup(level := 1.0) -> World:
	near_level = level
	data = JSON.parse_string(FileAccess.get_file_as_string(MAP + "map.json"))
	ground = Ground.from_map("res://assets/map")
	ground.masks = (load(MAP + "ground_a.png") as Texture2D).get_image()
	if ground.masks.is_compressed(): ground.masks.decompress()
	var h := Image.create_from_data(ground.n, ground.n, false, Image.FORMAT_RF, ground.h.to_byte_array())
	RenderingServer.global_shader_parameter_set("land_height", ImageTexture.create_from_image(h))
	RenderingServer.global_shader_parameter_set("land_a", load(MAP + "ground_a.png"))
	RenderingServer.global_shader_parameter_set("land_b", load(MAP + "ground_b.png"))
	trail = Trail.new()
	add_child(trail)
	RenderingServer.global_shader_parameter_set("land_trail", trail.get_texture())
	_sky()
	_land()
	_flora_kit()
	_place_props()
	_place_hedges()
	_small()
	_grass()
	return self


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
	for l: String in LAYERS: pics.append((load(TEX + l + "_" + kind + ".png") as Texture2D).get_image())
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
		var i := (load(TEX + l + "_ch.png") as Texture2D).get_image()
		if i.is_compressed(): i.decompress()
		i.clear_mipmaps()
		i.resize(1, 1, Image.INTERPOLATE_TRILINEAR)
		var c := i.get_pixel(0, 0).srgb_to_linear()
		means.append(Vector3(c.r, c.g, c.b))
	m.set_shader_parameter("mean", means)
	var levels := [[_grid_mesh(CHUNK, 1.0, 1.5), 0.0, 150.0], [_grid_mesh(CHUNK, 2.0, 3.0), 150.0, 340.0], [_grid_mesh(CHUNK, 4.0, 5.0), 340.0, 0.0]]
	var n := 1024 / CHUNK
	for j in n:
		for i in n:
			var x := (i + 0.5) * CHUNK - 512.0
			var z := (j + 0.5) * CHUNK - 512.0
			var lo := INF
			var hi := -INF
			for a in range(0, 9):
				for b in range(0, 9):
					var y := ground.height(x + (a - 4) * 8.0, z + (b - 4) * 8.0)
					lo = minf(lo, y)
					hi = maxf(hi, y)
			for l: Array in levels:
				var o := MeshInstance3D.new()
				o.mesh = l[0]
				o.material_override = m
				o.position = Vector3(x, 0, z)
				o.custom_aabb = AABB(Vector3(-32, lo - 6.0, -32), Vector3(64, hi - lo + 9.0, 64))
				o.visibility_range_begin = l[1]
				o.visibility_range_end = l[2]
				o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(o)
	var f := m.duplicate() as ShaderMaterial
	f.set_shader_parameter("far", true)
	var raw := FileAccess.get_file_as_bytes(MAP + "far.f32")
	f.set_shader_parameter("far_height", ImageTexture.create_from_image(Image.create_from_data(513, 513, false, Image.FORMAT_RF, raw)))
	var o := MeshInstance3D.new()
	o.mesh = _grid_mesh(8192.0, 16.0, 0.0, 512.0)
	o.material_override = f
	o.custom_aabb = AABB(Vector3(-4096, -120, -4096), Vector3(8192, 400, 8192))
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)


# ---- what grows

func _flora_kit() -> void:
	var s: Node = (load("res://assets/flora/flora.glb") as PackedScene).instantiate()
	for c: Node in s.find_children("*", "MeshInstance3D", true, false): _flora[String(c.name)] = (c as MeshInstance3D).mesh
	s.free()
	for k: String in ["oak", "poplar", "fruit", "hedge"]:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/leaf.gdshader")
		m.set_shader_parameter("colour", load("res://assets/flora/%s_c.png" % k))
		m.set_shader_parameter("relief", load("res://assets/flora/%s_n.png" % k))
		m.set_shader_parameter("tint", {"oak": Vector3(0.80, 0.92, 0.72), "poplar": Vector3(0.95, 1.05, 0.85), "fruit": Vector3(0.95, 1.05, 0.9), "hedge": Vector3(0.78, 0.92, 0.7)}[k])
		_leaf[k] = m
	_bark = ShaderMaterial.new()
	_bark.shader = load("res://shaders/bark.gdshader")
	_bark.set_shader_parameter("colour", load("res://assets/flora/bark_c.png"))


## Many copies of a mesh, cut into cells, so far ones may be drawn simpler.
## list: [[Transform3D, Color, key]]; levels: [[mesh, material, from, to, shadow]]
func _scatter(list: Array, levels: Array, cell := 64.0) -> void:
	var cells := {}
	for e: Array in list:
		var k := Vector2i(floori(e[0].origin.x / cell), floori(e[0].origin.z / cell))
		if not cells.has(k): cells[k] = []
		cells[k].append(e)
	for k: Vector2i in cells:
		var mid := Vector3((k.x + 0.5) * cell, 0, (k.y + 0.5) * cell)
		mid.y = ground.height(clampf(mid.x, -500, 500), clampf(mid.z, -500, 500))
		for l: Array in levels:
			if l[0] == null: continue
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_custom_data = true
			mm.mesh = l[0]
			mm.instance_count = cells[k].size()
			for i: int in cells[k].size():
				var e: Array = cells[k][i]
				mm.set_instance_transform(i, Transform3D(e[0].basis, e[0].origin - mid))
				mm.set_instance_custom_data(i, e[1])
				if e[2]: _slots[e[2]].append([mm, i, mid])
			var o := MultiMeshInstance3D.new()
			o.multimesh = mm
			o.material_override = l[1]
			o.position = mid
			o.visibility_range_begin = l[2]
			o.visibility_range_end = l[3]
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if l[4] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(o)


func _place_props() -> void:
	var groups := {}
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for p: Dictionary in data.props:
		match String(p.kind):
			"tree", "grove":
				var kind: String = p.species if BUILT.has(p.species) else "oak"
				var scale_: float = p.h / BUILT[kind]
				var key := scenery.add_tree(Vector3(p.x, ground.height(p.x, p.z), p.z), float(STEM[kind]) * scale_ / 0.35, p.h, 30.0 + 3.0 * p.h)
				var v := rng.randi() % (4 if kind == "oak" else 2)
				var b := Basis(Vector3.UP, float(p.get("yaw", 0.0)) + rng.randf() * 6.0).scaled(Vector3(scale_ * rng.randf_range(0.88, 1.15), scale_, scale_ * rng.randf_range(0.88, 1.15)))
				var g := rng.randf_range(0.82, 1.12)
				var c := Color(g * rng.randf_range(0.92, 1.12), g, g * rng.randf_range(0.85, 1.05))
				var at := Transform3D(b, Vector3(p.x, ground.height(p.x, p.z) - 0.05, p.z))
				_slots[key] = []
				_look[key] = {"kind": kind, "v": v, "at": at, "c": c, "h": p.h}
				var gk := "%s_%d" % [kind, v]
				if not groups.has(gk): groups[gk] = []
				groups[gk].append([at, c, key])
			"house": _house(p)
	for gk: String in groups:
		var kind := gk.get_slice("_", 0)
		var near := 75.0 if kind != "fruit" else 60.0
		_scatter(groups[gk], [
			[_flora[gk + "_leaf_0"], _leaf[kind], 0.0, near, true], [_flora[gk + "_bark_0"], _bark, 0.0, near, true],
			[_flora[gk + "_leaf_1"], _leaf[kind], near, 260.0, true], [_flora[gk + "_bark_1"], _bark, near, 260.0, false],
			[_flora[gk + "_leaf_2"], _leaf[kind], 260.0, 0.0, false], [_flora.get(gk + "_bark_2"), _bark, 260.0, 0.0, false],
		])


static func _twelve(m: Array) -> Transform3D:
	return Transform3D(Vector3(m[0], m[1], m[2]), Vector3(m[3], m[4], m[5]), Vector3(m[6], m[7], m[8]), Vector3(m[9], m[10], m[11]))


func _place_hedges() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var groups := [[], [], []]
	for m: Array in data.place.hedges:
		var t := _twelve(m)
		var g := rng.randf_range(0.75, 1.1)
		t.origin.y = ground.height(t.origin.x, t.origin.z) - 0.1 if absf(t.origin.x) < 512.0 and absf(t.origin.z) < 512.0 else t.origin.y
		t.basis = t.basis.scaled(Vector3(1.0, 0.8, 1.0))
		_hedges -= 1
		_slots[_hedges] = []
		groups[rng.randi() % 3].append([t, Color(g, g, g * 0.95), _hedges])
		var c := Vector2i(floori(t.origin.x / 4.0), floori(t.origin.z / 4.0))
		if not _bushes.has(c): _bushes[c] = []
		_bushes[c].append({"key": _hedges, "at": t, "h": t.basis.y.length(), "up": true})
	for v in 3:
		_scatter(groups[v], [
			[_flora["bush_%d_leaf_0" % v], _leaf.hedge, 0.0, 60.0, true],
			[_flora["bush_%d_leaf_1" % v], _leaf.hedge, 60.0, 220.0, true],
			[_flora["bush_%d_leaf_2" % v], _leaf.hedge, 220.0, 0.0, false],
		])
	# the woods on the horizon: the crowns of the same oaks, many to a clump
	var far: Array = []
	for m: Array in data.place["distant-woods"]:
		var t := _twelve(m)
		var wide := t.basis.x.length()
		var deep := t.basis.z.length()
		var tall := t.basis.y.length()
		for i in 14:
			var q := Vector2(rng.randf_range(-0.46, 0.46), rng.randf_range(-0.46, 0.46))
			var at := t.origin + t.basis.x.normalized() * wide * q.x + t.basis.z.normalized() * deep * q.y
			var s := tall / 20.0 * rng.randf_range(0.85, 1.25)
			far.append([Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s * 1.5, s, s * 1.5)), at), Color(0.8, 0.85, 0.8), 0])
	_scatter(far, [[_flora["oak_1_leaf_2"], _leaf.oak, 0.0, 0.0, false]], 512.0)


# ---- what was built

func _surface(name_: String, scale_: float, tint := Color.WHITE, rough := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = load(TEX + name_ + "_c.png")
	m.normal_enabled = true
	m.normal_texture = load(TEX + name_ + "_n.png")
	m.orm_texture = null
	m.roughness_texture = load(TEX + name_ + "_arm.png")
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.ao_enabled = true
	m.ao_texture = load(TEX + name_ + "_arm.png")
	m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness = rough
	m.albedo_color = tint
	m.uv1_triplanar = true
	m.uv1_scale = Vector3.ONE * scale_
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


var _houses := {}

func _house(p: Dictionary) -> void:
	if _houses.is_empty():
		var s: Node = (load(MAP + "houses.glb") as PackedScene).instantiate()
		for c: Node in s.find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (c as MeshInstance3D).mesh
			if String(c.name).ends_with("_roof"):
				# the tiles run down the slope: their picture lies by the mesh's own metres
				var st := SurfaceTool.new()
				st.create_from(mesh, 0)
				st.generate_tangents()
				mesh = st.commit()
			_houses[String(c.name)] = mesh
		s.free()
	var at := Transform3D(Basis(Vector3.UP, p.yaw).scaled(Vector3.ONE * float(p.s)), Vector3(p.x, p.y, p.z))
	var barn: bool = p.role != "house" and p.role != "church"
	for part: String in ["walls", "roof", "trim"]:
		var o := MeshInstance3D.new()
		o.mesh = _houses[p.arch + "_" + part]
		var t: Array = p.tint[["walls", "roof", "trim"].find(part)]
		var c := Color(t[0], t[1], t[2])
		match part:
			"walls":
				# dressed stone for barns and the church, limewashed render for the houses
				var w: StandardMaterial3D
				if barn or p.role == "church": w = _surface("stone_wall", 0.42, Color.WHITE.lerp(c, 0.35))
				else: w = _surface("plastered_stone_wall", 0.42, Color(2.45, 2.32, 2.05) * Color.WHITE.lerp(c, 0.3))
				w.normal_scale = 0.55
				o.material_override = w
			"roof":
				var r := _surface("roof_slates_02" if c.b > c.r else "clay_roof_tiles", 0.5, Color(minf(c.r, 1.0), minf(c.g, 1.0), minf(c.b, 1.0)))
				r.uv1_triplanar = false
				r.uv1_scale = Vector3(0.5, -0.5, 1)
				o.material_override = r
			_: o.material_override = _surface("weathered_planks", 0.7, Color(0.62, 0.6, 0.57))
		(o.material_override as StandardMaterial3D).vertex_color_use_as_albedo = true
		o.transform = at
		add_child(o)
	var box: AABB = _houses[p.arch + "_walls"].get_aabb()
	var eaves: float = (_houses[p.arch + "_roof"] as Mesh).get_aabb().position.y + 0.8
	var mid := box.get_center()
	var half := Vector3(box.size.x * 0.5, eaves * 0.5, box.size.z * 0.5)
	var frame := at * Transform3D(Basis(), Vector3(mid.x, eaves * 0.5, mid.z))
	scenery.add_solid(frame, half * float(p.s), false)
	_wall(frame, half * float(p.s))


## The same box for the tanks to run into.
func _wall(at: Transform3D, half: Vector3) -> void:
	var b := StaticBody3D.new()
	b.collision_layer = 4
	b.collision_mask = 0
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = half * 2.0
	c.shape = s
	b.add_child(c)
	b.transform = Transform3D(at.basis.orthonormalized(), at.origin)
	add_child(b)


func _small() -> void:
	var s: Node = (load(MAP + "small.glb") as PackedScene).instantiate()
	var mesh := {}
	for c: Node in s.find_children("*", "MeshInstance3D", true, false): mesh[String(c.name)] = (c as MeshInstance3D).mesh
	s.free()
	var rock := _surface("rock_none", 0.0) if false else StandardMaterial3D.new()
	rock.albedo_color = Color(0.42, 0.4, 0.36)
	rock.roughness = 0.95
	var wood := _surface("weathered_planks", 1.4, Color(0.6, 0.58, 0.55))
	for k: String in ["rocks", "fence-posts", "fence-rails", "telegraph-poles"]:
		var list: Array = []
		for m: Array in data.place[k]:
			var t := _twelve(m)
			list.append([t, Color.WHITE, 0])
			if k == "rocks":
				var half := Vector3(t.basis.x.length() * 0.85, t.basis.y.length() * 0.6, t.basis.z.length() * 0.85)
				scenery.add_solid(Transform3D(t.basis.orthonormalized(), t.origin), half, true)
				if half.y > 0.5: _wall(t, half)
		_scatter(list, [[mesh[k], rock if k == "rocks" else wood, 0.0, 420.0, true]], 128.0)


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


func follow(eye: Vector3) -> void:
	RenderingServer.global_shader_parameter_set("land_eye", Vector4(eye.x, eye.y, eye.z, 0))
	for g: Array in grass:
		var c := Vector2i(roundi(eye.x / g[0]), roundi(eye.z / g[0]))
		if c == g[2]: continue
		g[2] = c
		for t: Array in g[1]:
			var x: float = (c.x + t[1]) * g[0]
			var z: float = (c.y + t[2]) * g[0]
			var y := ground.height(clampf(x + g[0] * 0.5, -511, 511), clampf(z + g[0] * 0.5, -511, 511))
			t[0].position = Vector3(x, 0, z)
			t[0].custom_aabb = AABB(Vector3(-0.5, y - 14.0, -0.5), Vector3(g[0] + 1.0, 30.0, g[0] + 1.0))


# ---- trees that come down

func _process(dt: float) -> void:
	for f: Dictionary in scenery.felled: _topple(f.key, f.push)
	scenery.felled.clear()
	for i in range(_falling.size() - 1, -1, -1):
		var f: Dictionary = _falling[i]
		f.v += (0.35 + 2.6 * sin(f.a)) * dt
		f.a += f.v * dt
		if f.a > f.stop:
			f.a = f.stop
			f.v = -f.v * 0.22 if f.v > 0.35 else 0.0
			if f.v == 0.0: _falling.remove_at(i)
		f.node.transform = Transform3D(Basis(f.axis, f.a) * f.at.basis, f.at.origin)


	for i in range(_bending.size() - 1, -1, -1):
		var f: Array = _bending[i]
		f[2] = minf(1.0, f[2] + dt / 0.45)
		var k: float = 1.0 - pow(1.0 - float(f[2]), 2.0)
		var b: Dictionary = f[0]
		var h: float = b.h
		# it goes over the way the tank goes, and spreads
		var q := Basis(b.at.basis.x * (1.0 + 0.15 * k), b.at.basis.y * lerpf(1.0, 0.16, k) + (f[1] as Vector3) * h * 0.55 * k, b.at.basis.z * (1.0 + 0.15 * k))
		for s: Array in _slots[b.key]: s[0].set_instance_transform(s[1], Transform3D(q, b.at.origin - s[2]))
		if f[2] >= 1.0: _bending.remove_at(i)


## Is this point in the leaves of a hedge?
func hedge_at(p: Vector3) -> bool:
	for b: Dictionary in _bushes.get(Vector2i(floori(p.x / 4.0), floori(p.z / 4.0)), []):
		if b.up and Vector2(p.x - b.at.origin.x, p.z - b.at.origin.z).length() < 2.2 and p.y < b.at.origin.y + float(b.h) * 0.95: return true
	return false


## Metres of hedge between two points, bush by bush. What grows within `free` metres of the
## eye does not count: a crew parts the twigs in front of its glass.
func hedged(a: Vector3, b: Vector3, free := 5.0) -> float:
	const R := 1.9
	var flat := Vector2(b.x - a.x, b.z - a.z)
	var far := flat.length()
	if far < 1.0: return 0.0
	var n := flat / far
	var got := 0.0
	var done := {}
	for i in int(far / 3.0) + 1:
		var p := a.lerp(b, minf(1.0, i * 3.0 / far))
		var c := Vector2i(floori(p.x / 4.0), floori(p.z / 4.0))
		if done.has(c): continue
		done[c] = true
		for dx in range(-1, 2):
			for dz in range(-1, 2):
				var k := c + Vector2i(dx, dz)
				if done.get(k) == false: continue
				if not done.has(k): done[k] = false          # looked at, but not yet stepped through
				elif done[k] == true and k != c: continue
				for q: Dictionary in _bushes.get(k, []):
					if not q.up: continue
					var o := Vector2(q.at.origin.x - a.x, q.at.origin.z - a.z)
					var along := o.dot(n)
					if along < free or along > far: continue
					var off := absf(o.dot(Vector2(n.y, -n.x)))
					if off >= R: continue
					# the coarser clumps drawn far off stand higher than the near ones
					var tall := 1.0 if along < 60.0 else 1.15 if along < 220.0 else 1.3
					if lerpf(a.y, b.y, along / far) > q.at.origin.y + float(q.h) * tall: continue
					got += 2.0 * sqrt(R * R - off * off)
	return got


## Metres of leaves between two points: the crowns are taken as eggs.
func leaves(a: Vector3, b: Vector3) -> float:
	var d := b - a
	var far := d.length()
	var flat := Vector2(d.x, d.z)
	var l2 := flat.length_squared()
	var got := 0.0
	for t: Scenery.Stem in scenery.trees:
		if not t.up: continue
		var q := Vector2(t.pos.x - a.x, t.pos.z - a.z)
		var k := q.dot(flat) / l2
		if k < 0.0 or k > 1.0: continue
		var wide := t.h * (0.15 if _look[t.key].kind == "poplar" else 0.27)
		if q.distance_squared_to(flat * k) > wide * wide: continue
		var tall := t.h * 0.39
		var s := Vector3(1.0 / wide, 1.0 / tall, 1.0 / wide)
		var o := (a - t.pos - Vector3.UP * t.h * 0.62) * s
		var e := d * s
		var aa := e.length_squared()
		var bb := o.dot(e)
		var disc := bb * bb - aa * (o.length_squared() - 1.0)
		if disc > 0.0: got += 2.0 * sqrt(disc) / aa * far
	return got


## Metres of wood between two points.
func woods(a: Vector3, b: Vector3) -> float:
	var n := int(a.distance_to(b) / 4.0)
	var got := 0.0
	var side := ground.masks.get_width()
	for i in n:
		var p := a.lerp(b, (i + 0.5) / n)
		if p.y > ground.height(p.x, p.z) + 16.0: continue
		var c := ground.masks.get_pixel(clampi(int((p.x + 512.0) * side / 1024.0), 0, side - 1), clampi(int((p.z + 512.0) * side / 1024.0), 0, side - 1))
		if c.a > 0.5: got += 4.0
	return got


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


## A tank goes through: the bushes under it are laid flat, the way it goes. How many.
func crush(at: Transform3D, half: Vector2, ahead := 1.0) -> int:
	var n := 0
	var inv := at.affine_inverse()
	var c := Vector2i(floori(at.origin.x / 4.0), floori(at.origin.z / 4.0))
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for b: Dictionary in _bushes.get(c + Vector2i(dx, dz), []):
				if not b.up: continue
				var q: Vector3 = inv * b.at.origin
				if absf(q.x) > half.x + 0.4 or absf(q.z) > half.y + 0.2: continue
				b.up = false
				n += 1
				_bending.append([b, at.basis.z * ahead, 0.0])
	return n


func _topple(key: int, push: Vector3) -> void:
	if not _slots.has(key): return
	for s: Array in _slots[key]: s[0].set_instance_transform(s[1], Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -100, 0)))
	var q: Dictionary = _look[key]
	var n := Node3D.new()
	var name_ := "%s_%d" % [q.kind, q.v]
	for part: Array in [["_leaf_0", _leaf[q.kind]], ["_bark_0", _bark]]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _flora[name_ + part[0]]
		mm.instance_count = 1
		mm.set_instance_transform(0, Transform3D())
		mm.set_instance_custom_data(0, q.c)
		var o := MultiMeshInstance3D.new()
		o.multimesh = mm
		o.material_override = part[1]
		n.add_child(o)
	n.transform = q.at
	add_child(n)
	if push.length() < 0.1: push = Vector3.FORWARD
	_falling.append({"node": n, "at": q.at, "axis": Vector3.UP.cross(push).normalized(), "a": 0.02, "v": 0.1, "stop": deg_to_rad(84.0)})
