class_name Effects extends Node3D
## Flash, smoke, dust, earth, sparks, fire, tracers, and what rounds leave on armour.

const DUST := Color(0.46, 0.38, 0.27)
const EARTH := Color(0.17, 0.125, 0.085)
const POWDER := Color(0.475, 0.46, 0.435)
const SPAN := {"pen": Vector2(4.4, 4.4), "hole": Vector2(4.4, 4.4), "nonpen": Vector2(3.6, 3.6), "ricochet": Vector2(6.0, 2.4), "mg": Vector2(4.0, 4.0), "blast": Vector2(16.0, 16.0)}

var world: World
var _smoke_mat: ShaderMaterial
var _wide_mat: ShaderMaterial          ## the same smoke for the big clouds: the gun's and a burst's
static var halves := 1      ## how often half of a big cloud's puffs go while it thins out; Gfx sets it
var _fire_mat: ShaderMaterial
var _spark_mat: StandardMaterial3D
var _flame_mat: ShaderMaterial
var _blaze_mat: ShaderMaterial
var _lamp_mat: ShaderMaterial
var _tracer_mat: StandardMaterial3D
var _indoor_mat: ShaderMaterial
var _curves := {}
var _tracers := {}          ## shell id -> MeshInstance3D
var _rounds := {}           ## calibre -> its body in the air
var _streaks: Array = []
var _lights: Array = []
var _marks := {}
var _blast := Vector4(0, 0, 0, 9)      ## where the last muzzle blast struck the ground, how far it reaches, how old it is
static var _kinds := {}     ## one particle material of every kind, held so that its program stays on the card
static var _faces := {}     ## Mesh -> TriangleMesh; kept from one fight to the next


func setup(w: World) -> Effects:
	world = w
	_smoke_mat = ShaderMaterial.new()
	_smoke_mat.shader = load("res://shaders/smoke.gdshader")
	for k: String in ["puff_a", "puff_b"]: _smoke_mat.set_shader_parameter(k, raw_picture(k))
	_wide_mat = _smoke_mat.duplicate()
	_fire_mat = _smoke_mat.duplicate()
	_fire_mat.set_shader_parameter("heat", 1.6)
	_spark_mat = _glow(Color(1.0, 0.62, 0.25), 14.0, null)
	_flame_mat = ShaderMaterial.new()
	_flame_mat.shader = load("res://shaders/flame.gdshader")
	for k: String in ["puff_a", "puff_b"]: _flame_mat.set_shader_parameter(k, raw_picture(k))
	_tracer_mat = _glow(Color(1.0, 0.5, 0.2), 18.0, null)
	for k: String in SPAN:
		_marks[k] = []
		for i in 3: _marks[k].append([load("res://assets/marks/%s_%d_c.png" % [k, i]), load("res://assets/marks/%s_%d_n.png" % [k, i]), load("res://assets/marks/%s_%d_o.png" % [k, i])])
	return self


## The tongues of an open fire.
func blaze_mat(blown := false) -> ShaderMaterial:
	if _blaze_mat == null:
		_blaze_mat = ShaderMaterial.new()
		_blaze_mat.shader = load("res://shaders/blaze.gdshader")
		_lamp_mat = _blaze_mat.duplicate()       # powder gas under pressure: long, straight and brighter
		for q: Array in [["tall", 3.4], ["wind", Vector3(0.25, 0, 0.14)], ["bright", 2.7]]: _lamp_mat.set_shader_parameter(q[0], q[1])
	return _lamp_mat if blown else _blaze_mat


## One of the places a burning tank stands in flames at, about `r` wide.
func open_flame(r: float) -> GPUParticles3D:
	return _cloud({"n": 15, "once": false, "burst": 0.0, "life": 0.8, "dir": Vector3.UP, "spread": 25.0, "speed": [0.1, 0.9], "size": [r * 2.2, r * 4.2], "damp": 0.3, "alpha": 0.95, "colour": Color.WHITE, "g": 0.9,
		"box": Vector3(r * 0.9, 0.02, r * 0.9), "material": blaze_mat(), "grow": [Vector2(0, 0.55), Vector2(0.3, 1.0), Vector2(1, 0.75)], "fade": [Vector2(0, 0.95), Vector2(0.6, 0.95), Vector2(1, 0.0)]})


## A picture kept as it is, not squeezed for the graphics card (assets/extra).
static var _raw := {}
static func raw_picture(name_: String) -> Texture2D:
	if not _raw.has(name_):
		var im := Image.new()
		im.load_webp_from_buffer(FileAccess.get_file_as_bytes("res://assets/extra/%s.bin" % name_))
		im.convert(Image.FORMAT_RGBA8)
		im.generate_mipmaps()
		_raw[name_] = ImageTexture.create_from_image(im)
	return _raw[name_]


func _glow(c: Color, energy: float, pic: Texture2D) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	m.disable_fog = true
	m.albedo_color = Color(c.r * energy, c.g * energy, c.b * energy, 1.0)
	if pic: m.albedo_texture = pic
	return m


func _curve(points: Array) -> CurveTexture:
	var key := str(points)
	if _curves.has(key): return _curves[key]
	var c := Curve.new()
	c.max_value = 4.0
	for p: Vector2 in points: c.add_point(p)
	var t := CurveTexture.new()
	t.curve = c
	_curves[key] = t
	return t


func _fade(c: Color, points: Array) -> GradientTexture1D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array(points.map(func(p: Vector2) -> float: return p.x))
	g.colors = PackedColorArray(points.map(func(p: Vector2) -> Color: return Color(c.r, c.g, c.b, p.y)))
	var t := GradientTexture1D.new()
	t.gradient = g
	return t


## q: n, life, life_rand, dir, spread, speed [a,b], size [a,b], grow, damp, g (pull), alpha, colour, box, up
func _cloud(q: Dictionary) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = q.n
	p.lifetime = q.life
	p.randomness = q.get("life_rand", 0.3)
	p.one_shot = q.get("once", true)
	p.explosiveness = q.get("burst", 1.0)
	p.fixed_fps = 60
	p.local_coords = false
	p.draw_order = GPUParticles3D.DRAW_ORDER_VIEW_DEPTH if q.n < 90 else GPUParticles3D.DRAW_ORDER_LIFETIME
	p.visibility_aabb = AABB(Vector3.ONE * -30.0, Vector3.ONE * 60.0)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new()
	m.direction = q.get("dir", Vector3.UP)
	m.spread = q.get("spread", 20.0)
	m.initial_velocity_min = q.speed[0]
	m.initial_velocity_max = q.speed[1]
	m.scale_min = q.size[0]
	m.scale_max = q.size[1]
	m.scale_curve = _curve(q.get("grow", [Vector2(0, 0.35), Vector2(0.25, 0.8), Vector2(1, 1.6)]))
	m.damping_min = q.get("damp", 2.0)
	m.damping_max = q.get("damp", 2.0) * 1.4
	if q.has("stop"):       # gas out of a gun stops in the first hundredths of a second, then only the wind has it
		m.damping_curve = _curve([Vector2(0, 1.0), Vector2(q.stop, 1.0), Vector2(q.stop * 1.3, 0.0), Vector2(1, 0.0)])
		m.turbulence_enabled = true
		m.turbulence_noise_strength = 1.6
		m.turbulence_noise_scale = 2.4
		m.turbulence_noise_speed_random = 0.6
		m.turbulence_influence_min = 0.03
		m.turbulence_influence_max = 0.10
		m.turbulence_influence_over_life = _curve([Vector2(0, 0.0), Vector2(q.stop * 1.3, 0.0), Vector2(q.stop * 2.0, 1.0), Vector2(1, 1.0)])
	m.gravity = Vector3(0.7, q.get("g", 0.4), 0.4)
	m.angle_min = 0.0
	m.angle_max = 360.0
	m.angular_velocity_min = -14.0
	m.angular_velocity_max = 14.0
	m.lifetime_randomness = q.get("life_rand", 0.3)
	var a: float = q.get("alpha", 0.5)
	m.color_ramp = _fade(q.colour, q.get("fade", [Vector2(0, 0.0), Vector2(0.04, a), Vector2(0.4, a * 0.6), Vector2(1, 0.0)]))
	if q.has("box"):
		m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		m.emission_box_extents = q.box
	if q.has("ring"):
		m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
		m.emission_ring_axis = Vector3.UP
		m.emission_ring_radius = q.ring
		m.emission_ring_inner_radius = q.ring * 0.2
		m.emission_ring_height = 0.2
		m.radial_velocity_min = q.out[0]
		m.radial_velocity_max = q.out[1]
	if q.has("flat"): m.flatness = 1.0
	p.process_material = m
	var kind := "%s%s%s%s" % [q.has("stop"), q.has("box"), q.has("ring"), q.has("flat")]
	if not _kinds.has(kind): _kinds[kind] = m
	var quad := QuadMesh.new()
	quad.material = q.get("material", _smoke_mat)
	p.draw_pass_1 = quad
	return p


func _once(p: GPUParticles3D, at: Vector3, basis_ := Basis()) -> void:
	add_child(p)
	p.global_transform = Transform3D(basis_, at)
	p.reset_physics_interpolation()
	p.emitting = true
	p.finished.connect(p.queue_free)


func _sparks(at: Vector3, dir: Vector3, n: int, speed: float, spread: float, life := 0.55, small := 1.0) -> void:
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 1.0
	p.randomness = 0.6
	p.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	p.visibility_aabb = AABB(Vector3.ONE * -20.0, Vector3.ONE * 40.0)
	var m := ParticleProcessMaterial.new()
	m.direction = dir
	m.spread = spread
	m.initial_velocity_min = speed * 0.25
	m.initial_velocity_max = speed
	m.gravity = Vector3(0, -9.8, 0)
	m.damping_min = 1.0
	m.damping_max = 6.0
	m.scale_min = 0.4
	m.scale_max = 1.3
	m.lifetime_randomness = 0.7
	m.color_ramp = _fade(Color.WHITE, [Vector2(0, 1.0), Vector2(0.5, 0.8), Vector2(1, 0.0)])
	p.process_material = m
	if not _kinds.has("sparks"): _kinds.sparks = m
	var q := QuadMesh.new()
	q.size = Vector2(0.018, 0.42) * small
	q.material = _spark_mat
	p.draw_pass_1 = q
	_once(p, at)


func _flash(at: Vector3, size: float, life := 0.07) -> void:
	_once(_cloud({"n": 5, "life": life, "dir": Vector3.UP, "spread": 180.0, "speed": [0.0, size * 0.18 / life], "size": [size * 0.35, size * 0.65], "colour": Color.WHITE, "grow": [Vector2(0, 0.55), Vector2(1, 1.3)], "fade": [Vector2(0, 1.0), Vector2(0.4, 0.8), Vector2(1, 0.0)], "material": _flame_mat, "g": 0.0, "damp": 0.0}), at)


## A tongue of burning gas out of a hole, `far` metres long.
func _tongue(at: Vector3, dir: Vector3, far: float, wide: float, n := 14, life := 0.055) -> void:
	_once(_cloud({"n": n, "life": life, "dir": dir, "spread": 7.0, "speed": [0.0, far / life], "size": [wide * 0.6, wide], "colour": Color.WHITE, "grow": [Vector2(0, 0.35), Vector2(0.3, 0.9), Vector2(1, 1.5)], "fade": [Vector2(0, 1.0), Vector2(0.35, 0.75), Vector2(1, 0.0)], "material": _flame_mat, "g": 0.0, "damp": 0.0}), at)


func light(at: Vector3, energy: float, reach: float, life: float, c := Color(1.0, 0.72, 0.42)) -> void:
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = energy
	l.omni_range = reach
	l.shadow_enabled = false
	add_child(l)
	l.global_position = at
	_lights.append([l, energy, life, life])


## Seen from within. In the T-34 scale jumps off the plate that was struck; in the Tiger there was
## a yellow flash and no word of scale. Behind a hole there are splinters and sparks in both.
func inside_hit(view: Node3D, at: Vector3, dir: Vector3, how: String, weight: float) -> void:
	var hull: Node3D = view.frames.hull
	var heart: Vector3 = (view.frames.turret as Node3D).global_position + Vector3.DOWN * 0.15
	var through := how == "pen" or how == "kill"
	var from := at + dir.normalized() * 0.22
	# where the plate is from within: on the way from the middle of the men's room to the place
	for i in 24:
		if view.holds(from): break
		from = from.lerp(heart, 0.08)
	if view.NAME != "Т-34-85" and not through:
		light(from, 1.6 * weight, 2.2, 0.09, Color(1.0, 0.82, 0.38))
		return
	if through: light(from, 9.0, 4.0, 0.12, Color(1.0, 0.95, 0.88))
	var p := GPUParticles3D.new()
	p.amount = int({"ricochet": 26, "nonpen": 90}.get(how, 150) * clampf(weight, 0.4, 1.3))
	p.lifetime = 2.6
	p.one_shot = true
	p.explosiveness = 0.94
	p.randomness = 0.5
	p.local_coords = true
	p.visibility_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new()
	var q := hull.global_basis.inverse() * (heart - from).normalized()
	m.direction = q
	m.spread = 62.0
	m.initial_velocity_min = 0.4
	m.initial_velocity_max = 6.5 if through else 3.8
	m.damping_min = 1.2
	m.damping_max = 4.0
	m.gravity = Vector3(0, -4.2, 0)
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.16
	m.scale_min = 0.25
	m.scale_max = 1.5
	m.angle_max = 360.0
	m.angular_velocity_min = -700.0
	m.angular_velocity_max = 700.0
	m.lifetime_randomness = 0.6
	p.process_material = m
	var flake := QuadMesh.new()
	flake.size = Vector2(0.007, 0.0045)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.albedo_color = Color(0.40, 0.37, 0.29) if view.NAME != "Т-34-85" else Color(0.36, 0.38, 0.34)
	look.disable_fog = true
	flake.material = look
	p.draw_pass_1 = flake
	hull.add_child(p)
	p.position = hull.to_local(from)
	p.emitting = true
	p.finished.connect(p.queue_free)
	if through: _sparks(from, dir.normalized(), 46, 11.0, 34.0, 0.5, 0.22)


# ---- the gun

## As wartime film shows it by day: hardly any fire, and it is gone within a frame; by the next
## frame a pale cloud as high as the tank stands before the muzzle, the dust is off the ground
## and the grass lies flat. The brake of the 88 throws part of the gas to both sides.
func shot(at: Vector3, dir: Vector3, caliber: float, brake: bool) -> void:
	var k := caliber / 88.0
	_wide_mat.set_shader_parameter("halves", halves)
	var side := dir.cross(Vector3.UP).normalized()
	var fade := [Vector2(0, 0.62), Vector2(0.05, 0.48), Vector2(0.25, 0.20), Vector2(0.55, 0.07), Vector2(1, 0.0)]
	_tongue(at + dir * 0.15, dir, 2.2 * k, 0.8 * k)
	light(at + dir * 0.6, 26.0 * k, 24.0, 0.06)
	_once(_cloud({"n": 52, "life": 4.4, "dir": dir, "spread": 13.0, "speed": [4.0, 120.0 * k], "size": [1.2 * k, 2.4 * k], "damp": 900.0, "material": _wide_mat, "stop": 0.05, "colour": POWDER, "g": 0.10, "grow": [Vector2(0, 0.35), Vector2(0.01, 0.85), Vector2(0.06, 1.15), Vector2(1, 2.7)], "fade": fade}), at)
	if brake:
		for s: float in [1.0, -1.0]:
			var out_ := (side * s - dir * 0.22).normalized()
			_tongue(at - dir * 0.28 + side * s * 0.12, out_, 1.3 * k, 0.55 * k, 10)
			_once(_cloud({"n": 30, "life": 3.8, "dir": out_, "spread": 15.0, "speed": [4.0, 88.0 * k], "size": [1.0 * k, 2.0 * k], "damp": 900.0, "material": _wide_mat, "stop": 0.04, "colour": POWDER, "g": 0.10, "grow": [Vector2(0, 0.35), Vector2(0.01, 0.85), Vector2(0.06, 1.15), Vector2(1, 2.7)], "fade": fade}), at - dir * 0.28)
	var y := world.ground.height(at.x, at.z)
	var high := at.y - y
	if high < 6.0:
		var a := 0.34 * (1.0 - high / 8.0)
		_once(_cloud({"n": 64, "life": 5.0, "box": Vector3(0.9, 0.15, 0.9), "dir": Vector3.RIGHT, "spread": 180.0, "flat": true, "speed": [3.0, 66.0], "size": [1.6 * k, 3.2 * k], "damp": 420.0, "material": _wide_mat, "stop": 0.05, "colour": DUST, "g": 0.05, "grow": [Vector2(0, 0.25), Vector2(0.03, 0.75), Vector2(0.12, 1.1), Vector2(1, 2.6)], "fade": [Vector2(0, 0.0), Vector2(0.012, a), Vector2(0.35, a * 0.5), Vector2(1, 0.0)]}), Vector3(at.x, y + 0.45, at.z) + dir * 1.6)
		_blast = Vector4(at.x + dir.x * 1.5, 9.0 * k * (1.0 - high / 8.0), at.z + dir.z * 1.5, 0.0)


func mg_shot(at: Vector3, dir: Vector3) -> void:
	_tongue(at, dir, 0.42, 0.13, 6, 0.03)


# ---- where it lands

func impact(kind: String, info: Dictionary) -> void:
	var at: Vector3 = info.point
	var s: Dictionary = info.get("shell", {})
	var cal: float = s.shell.caliber if s.has("shell") else 88.0
	var k := cal / 88.0
	var he: bool = s.get("kind", "") == "HE"
	match kind:
		"ground":
			if info.get("graze", false):
				_dirt(at, info.normal, 0.45 * k)
				world.trail.burn(at, 0.5, 0.6)
			elif he: _burst(at, info.normal, k)
			else:
				_dirt(at, info.normal, 0.9 * k)
				world.trail.burn(at, 0.9 * k, 0.9)
		"wall":
			if he: _burst(at, info.normal, k)
			_once(_cloud({"n": 30, "life": 4.0, "dir": info.normal, "spread": 50.0, "speed": [2.0, 13.0], "size": [1.2 * k, 2.6 * k], "damp": 5.0, "alpha": 0.5, "colour": Color(0.55, 0.52, 0.47), "g": -0.1}), at)
			_sparks(at, info.normal, 16, 16.0, 60.0)
		"wood":
			_once(_cloud({"n": 26, "life": 3.2, "dir": info.normal, "spread": 55.0, "speed": [1.5, 9.0], "size": [0.5, 1.5], "damp": 4.0, "alpha": 0.5, "colour": Color(0.46, 0.41, 0.34), "g": -0.4}), at)
			_dirt(at, info.normal, 0.35)
		"tree":
			_once(_cloud({"n": 14, "life": 2.0, "dir": Vector3.UP, "spread": 90.0, "speed": [1.0, 6.0], "size": [0.5, 1.2], "damp": 3.0, "alpha": 0.5, "colour": Color(0.25, 0.3, 0.14), "g": -1.6}), at)
		"tank":
			var r: String = info.result.result
			var n: Vector3 = info.normal
			var out: Vector3 = (info.dir as Vector3).bounce(n).normalized()
			_flash(at + n * 0.15, 1.6 * k if r != "ricochet" else 1.0 * k)
			light(at + n * 0.5, 12.0, 12.0, 0.1)
			_sparks(at + n * 0.05, out if r == "ricochet" else n, 70 if r == "ricochet" else 46, 34.0 if r == "ricochet" else 20.0, 16.0 if r == "ricochet" else 58.0)
			_once(_cloud({"n": 14, "life": 2.4, "dir": n, "spread": 45.0, "speed": [1.0, 7.0], "size": [0.6 * k, 1.4 * k], "damp": 4.0, "alpha": 0.45, "colour": Color(0.32, 0.3, 0.28), "g": 0.5}), at)
			if he: _burst(at, n, k * 0.8, false)
			if r == "pen" or r == "kill":
				_once(_cloud({"n": 26, "life": 5.0, "burst": 0.1, "dir": n, "spread": 14.0, "speed": [0.6, 2.4], "size": [0.4, 0.9], "damp": 0.8, "alpha": 0.5, "colour": Color(0.12, 0.115, 0.11), "g": 1.1, "grow": [Vector2(0, 0.4), Vector2(1, 3.0)]}), at)


func _dirt(at: Vector3, n: Vector3, k: float) -> void:
	_once(_cloud({"n": 26, "life": 1.7, "dir": n, "spread": 17.0, "speed": [4.0 * k, 17.0 * k], "size": [0.35 * k, 0.9 * k], "damp": 1.5, "alpha": 0.95, "colour": EARTH, "g": -11.0, "grow": [Vector2(0, 0.6), Vector2(1, 2.0)]}), at)
	_once(_cloud({"n": 18, "life": 4.2, "dir": n, "spread": 38.0, "speed": [1.0 * k, 7.0 * k], "size": [1.2 * k, 2.6 * k], "damp": 3.0, "alpha": 0.4, "colour": DUST, "g": 0.1, "grow": [Vector2(0, 0.35), Vector2(0.2, 1.0), Vector2(1, 2.4)]}), at)


func _burst(at: Vector3, n: Vector3, k: float, hole := true) -> void:
	_wide_mat.set_shader_parameter("halves", halves)
	_flash(at + n * 0.6, 5.0 * k, 0.09)
	light(at + n * 1.2, 40.0 * k, 34.0, 0.14)
	_once(_cloud({"n": 14, "life": 0.55, "dir": n, "spread": 70.0, "speed": [2.0, 12.0], "size": [1.2 * k, 2.6 * k], "damp": 9.0, "alpha": 0.9, "colour": Color(0.1, 0.09, 0.08), "g": 1.0, "material": _fire_mat}), at + n * 0.5)
	_once(_cloud({"material": _wide_mat, "n": 34, "life": 5.5, "dir": n, "spread": 55.0, "speed": [2.0, 16.0], "size": [1.8 * k, 3.6 * k], "damp": 6.0, "alpha": 0.62, "colour": Color(0.2, 0.18, 0.16), "g": 0.7, "grow": [Vector2(0, 0.35), Vector2(0.15, 1.0), Vector2(1, 2.4)]}), at + n * 0.5)
	if hole:
		_dirt(at, n, 1.6 * k)
		world.trail.burn(at, 2.6 * k)
	_sparks(at + n * 0.4, n, 40, 26.0, 80.0, 0.7)


func bullet(at: Vector3, n: Vector3, on_plate: bool) -> void:
	if on_plate:
		_sparks(at, n, 7, 9.0, 40.0, 0.3)
		_flash(at + n * 0.03, 0.25, 0.04)
	else: _once(_cloud({"n": 6, "life": 1.0, "dir": n, "spread": 16.0, "speed": [1.0, 4.5], "size": [0.12, 0.35], "damp": 2.0, "alpha": 0.6, "colour": DUST * 0.75, "g": -3.0}), at)


# ---- things that go on

## What the engine breathes out, pipe by pipe. A petrol engine that is warm and pulls evenly
## shows next to nothing: a thin blue haze, and the air over the pipe. Give it the throttle and
## for a moment it is too rich: a dark puff. A diesel does the same, only blacker.
class Exhaust extends RefCounted:
	var pipes: Array[GPUParticles3D] = []
	var diesel := false
	var rich := 0.0
	var _was := 0.0

	func breathe(dt: float, rpm: float, throttle: float, on: bool) -> void:
		var push := absf(throttle) if on else 0.0
		# the pump gives more than the turning engine can burn, until the revs come up
		var over := maxf(0.0, push - _was) * 2.4 + push * maxf(0.0, 0.75 - rpm) * 0.9
		_was = lerpf(_was, push, minf(1.0, dt * 1.8))
		rich = lerpf(rich, clampf(over, 0.0, 1.0), minf(1.0, dt * (7.0 if over > rich else 1.1)))
		for p in pipes:
			p.emitting = on
			p.amount_ratio = clampf(0.3 + rpm * 0.7, 0.0, 1.0)
			var m := p.process_material as ParticleProcessMaterial
			var thin := Color(0.42, 0.45, 0.50, 0.30 + 0.25 * rpm) if not diesel else Color(0.24, 0.24, 0.25, 0.45 + 0.3 * rpm)
			var thick := Color(0.16, 0.155, 0.15, 1.6) if not diesel else Color(0.045, 0.045, 0.045, 2.6)
			m.color = thin.lerp(thick, rich)
			m.initial_velocity_min = 1.2 + 3.0 * rpm
			m.initial_velocity_max = 2.0 + 5.5 * rpm


func engine_smoke(on: Node3D, at: Array, dir: Vector3, diesel: bool) -> Exhaust:
	var e := Exhaust.new()
	e.diesel = diesel
	for q: Vector3 in at:
		var p := _cloud({"n": 110, "once": false, "burst": 0.0, "life": 2.8, "dir": dir, "spread": 6.0, "speed": [1.0, 3.0], "size": [0.30, 0.46], "damp": 1.6, "alpha": 0.2, "colour": Color.WHITE, "g": 0.55, "grow": [Vector2(0, 0.45), Vector2(0.12, 1.1), Vector2(0.5, 2.8), Vector2(1, 4.0)], "fade": [Vector2(0, 0.0), Vector2(0.03, 0.2), Vector2(0.25, 0.11), Vector2(1, 0.0)], "box": Vector3(0.03, 0.01, 0.03)})
		on.add_child(p)
		p.position = q
		p.emitting = true
		e.pipes.append(p)
	return e


## Powder gas after the round has gone: some seconds of it curl out of the muzzle, and when
## the breech opens behind it a cloud rolls out over the guard into the turret.
func barrel_smoke(gun: Node3D, muzzle: Vector3, k: float) -> void:
	var p := _cloud({"n": 80, "life": 3.0, "burst": 0.0, "dir": Vector3(0, 0.12, 1), "spread": 9.0, "speed": [0.25, 1.1], "size": [0.20 * k, 0.32 * k], "damp": 0.9, "alpha": 0.3, "colour": POWDER, "g": 0.55, "grow": [Vector2(0, 0.5), Vector2(0.3, 1.4), Vector2(1, 3.6)]})
	gun.add_child(p)
	p.position = muzzle
	p.speed_scale = 0.55
	p.emitting = true
	p.finished.connect(p.queue_free)


func breech_smoke(gun: Node3D, breech: Vector3) -> void:
	if _indoor_mat == null:
		_indoor_mat = _smoke_mat.duplicate()
		_indoor_mat.set_shader_parameter("indoors", true)
		_indoor_mat.set_shader_parameter("sun", Vector3(0.30, 0.27, 0.21))
		_indoor_mat.set_shader_parameter("sky", Vector3(0.16, 0.15, 0.13))
		_indoor_mat.set_shader_parameter("soft", 0.12)
	var p := _cloud({"n": 70, "life": 4.6, "burst": 0.7, "dir": Vector3(0, 0.1, -1), "spread": 14.0, "speed": [0.2, 1.8], "size": [0.16, 0.30], "damp": 1.5, "alpha": 0.30, "colour": Color(0.75, 0.75, 0.76), "g": 0.10, "grow": [Vector2(0, 0.4), Vector2(0.25, 1.6), Vector2(1, 3.8)], "material": _indoor_mat})
	(p.process_material as ParticleProcessMaterial).gravity = Vector3(0, 0.10, 0)
	p.layers = 4
	gun.add_child(p)
	p.position = breech
	p.emitting = true
	p.finished.connect(p.queue_free)


## Where the turret breathes: the roof fan, and either hatch when it is open.
func vent(on: Node3D, at: Vector3, wide: float) -> GPUParticles3D:
	var p := _cloud({"n": 50, "once": false, "burst": 0.0, "life": 3.4, "dir": Vector3.UP, "spread": 18.0, "speed": [0.3, 1.0], "size": [0.25, 0.45], "damp": 0.5, "alpha": 0.2, "colour": POWDER, "g": 0.35, "grow": [Vector2(0, 0.4), Vector2(1, 3.4)], "box": Vector3(wide, 0.01, wide)})
	on.add_child(p)
	p.position = at
	p.emitting = false
	return p


func track_dust(on: Node3D, at: Vector3) -> GPUParticles3D:
	var p := _cloud({"n": 70, "once": false, "burst": 0.0, "life": 3.2, "dir": Vector3(0, 0.5, -1), "spread": 32.0, "speed": [0.6, 2.6], "size": [0.7, 1.5], "damp": 0.8, "alpha": 0.2, "colour": DUST, "g": 0.1, "grow": [Vector2(0, 0.3), Vector2(1, 2.8)], "box": Vector3(0.35, 0.1, 0.5)})
	on.add_child(p)
	p.position = at
	p.amount_ratio = 0.0
	p.emitting = true
	return p


func blow_up(at: Vector3) -> void:
	_burst(at + Vector3.UP, Vector3.UP, 1.9, false)
	_once(_cloud({"n": 50, "life": 1.4, "dir": Vector3.UP, "spread": 22.0, "speed": [6.0, 22.0], "size": [1.4, 3.2], "damp": 5.0, "alpha": 0.95, "colour": Color(0.1, 0.08, 0.07), "g": 3.0, "material": _fire_mat}), at + Vector3.UP)


## Three smoke candles out of the dischargers on the turret: they fly, fall, and burn. Each
## makes a stream that starts thin at the candle and spreads down the wind.
func smoke_screen(from: Transform3D, land: Vector3) -> void:
	var ahead := from.basis.z
	for i in 3:
		var a := from * Vector3(1.15 if i % 2 == 0 else -1.15, 0.45, 0.35 - i * 0.12)
		var p := land + from.basis.x * (i - 1) * 6.5 + ahead * randf_range(-2, 2)
		p.y = world.ground.height(p.x, p.z) + 0.15
		_flash(a, 0.5, 0.05)
		_once(_cloud({"n": 14, "life": 1.6, "dir": (ahead + Vector3.UP * 0.8).normalized(), "spread": 18.0, "speed": [1.0, 7.0], "size": [0.3, 0.7], "damp": 5.0, "alpha": 0.5, "colour": POWDER}), a)
		var t := 1.35 + 0.15 * i
		var v := (p - a) / t + Vector3.UP * 4.9 * t
		var fly := _cloud({"n": 60, "once": false, "burst": 0.0, "life": 1.3, "dir": Vector3.UP, "spread": 60.0, "speed": [0.1, 0.5], "size": [0.12, 0.25], "damp": 0.5, "alpha": 0.6, "colour": Color(0.8, 0.8, 0.79), "grow": [Vector2(0, 0.5), Vector2(1, 3.0)]})
		add_child(fly)
		fly.global_position = a
		fly.reset_physics_interpolation()
		fly.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		fly.emitting = true
		var way := create_tween()
		way.tween_method(func(s: float) -> void: fly.global_position = a + v * s + Vector3.DOWN * 4.9 * s * s, 0.0, t, t)
		way.tween_callback(func() -> void:
			fly.emitting = false
			get_tree().create_timer(2.0).timeout.connect(fly.queue_free)
			var c := _cloud({"n": 170, "life": 13.0, "burst": 0.0, "dir": Vector3(0.6, 1.0, 0.35), "spread": 48.0, "speed": [0.8, 3.6], "size": [1.4, 2.4], "damp": 0.8, "alpha": 0.8, "colour": Color(0.62, 0.62, 0.615), "g": -0.01, "grow": [Vector2(0, 0.25), Vector2(0.12, 1.3), Vector2(1, 4.0)], "fade": [Vector2(0, 0.0), Vector2(0.03, 0.6), Vector2(0.55, 0.42), Vector2(1, 0.0)]})
			c.speed_scale = 0.7
			_once(c, p))


## A screen that stood before he came: thick at once, and gone when it hides nobody any more.
func smoke_stands(p: Vector3, left: float) -> void:
	var c := _cloud({"n": 100, "life": left + 2.0, "burst": 0.9, "dir": Vector3(0.6, 1.0, 0.35), "spread": 48.0, "speed": [0.8, 3.6], "size": [1.4, 2.4], "damp": 0.8, "alpha": 0.8, "colour": Color(0.62, 0.62, 0.615), "g": -0.01, "grow": [Vector2(0, 1.3), Vector2(1, 4.0)], "box": Vector3(5.0, 0.3, 5.0)})
	c.preprocess = 1.5
	_once(c, Vector3(p.x, world.ground.height(p.x, p.z) + 0.15, p.z))


## A canister lit on the stern: thick white smoke that stays where it came out while the tank goes on.
func smoke_pot(hull: Node3D, at: Vector3, long := 25.0) -> void:
	var c := _cloud({"n": 260, "once": false, "burst": 0.0, "life": 13.0, "dir": Vector3(0.1, 0.35, -1.0), "spread": 24.0, "speed": [0.8, 3.0], "size": [1.1, 2.3], "damp": 0.7, "alpha": 0.8, "colour": Color(0.80, 0.80, 0.78)})
	hull.add_child(c)
	c.position = at
	c.emitting = true
	var w: WeakRef = weakref(c)         # a new fight may clear it away before its time
	get_tree().create_timer(long, false).timeout.connect(func() -> void: if w.get_ref(): w.get_ref().emitting = false)
	get_tree().create_timer(long + 14.0, false).timeout.connect(func() -> void: if w.get_ref(): w.get_ref().queue_free())


# ---- tracers

## The burning base of a round leaves a streak as long as the eye holds on to it, some twelve
## thousandths of a second; slowed down or stopped, one sees the round itself.
func tracers(live: Array, ahead: float) -> void:
	var seen := {}
	var eye := get_viewport().get_camera_3d().global_position if get_viewport().get_camera_3d() else Vector3.ZERO
	for s: Dictionary in live:
		seen[s.id] = true
		var o: MeshInstance3D = _tracers.get(s.id)
		if o == null:
			o = MeshInstance3D.new()
			var b := BoxMesh.new()
			b.size = Vector3.ONE
			b.material = _tracer_mat
			o.mesh = b
			var body := MeshInstance3D.new()
			body.mesh = _round(s.shell.caliber / 1000.0)
			body.top_level = true
			body.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			o.add_child(body)
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			add_child(o)
			_tracers[s.id] = o
		var v: Vector3 = s.vel
		var p: Vector3 = s.pos + v * ahead
		var n := v.normalized()
		var q := Basis.looking_at(n, Vector3.UP)
		# close behind the muzzle the flash hides it, and a streak begun at one's very eye would be a wedge of light
		var long: float = minf(v.length() * 0.012 * minf(1.0, Engine.time_scale) + 0.35, s.travel - 15.0 * minf(1.0, Engine.time_scale))
		var body: MeshInstance3D = o.get_child(0)
		body.visible = Engine.time_scale < 0.5
		body.global_transform = Transform3D(q, p)
		o.visible = long > 0.1
		if not o.visible: continue
		var wide := clampf(p.distance_to(eye) * 0.0012, 0.028, 0.09)
		var tail: float = s.shell.caliber / 1000.0 * 1.6
		o.global_transform = Transform3D(q.scaled_local(Vector3(wide, wide, long)), p - n * (long * 0.5 + tail))
	for id: int in _tracers.keys():
		if not seen.has(id):
			_tracers[id].queue_free()
			_tracers.erase(id)


## A round as it flies: a plain body with its pointed cap, nose to -z, the middle at zero.
func _round(cal: float) -> Mesh:
	if _rounds.has(cal): return _rounds[cal]
	var s := SurfaceTool.new()
	s.begin(Mesh.PRIMITIVE_TRIANGLES)
	var line := [Vector2(0.0, 1.6), Vector2(0.40, 1.6), Vector2(0.47, 1.35), Vector2(0.5, 1.3), Vector2(0.5, -0.1), Vector2(0.47, -0.6), Vector2(0.38, -1.2), Vector2(0.23, -1.8), Vector2(0.04, -2.3), Vector2(0.0, -2.32)]
	for i in line.size():
		for k in 25:
			var a := k * TAU / 24.0
			s.set_smooth_group(0 if i > 4 else i)
			s.add_vertex(Vector3(cos(a) * line[i].x, sin(a) * line[i].x, line[i].y) * cal)
	for i in line.size() - 1:
		for k in 24:
			var a := i * 25 + k
			for j: int in [a, a + 25, a + 1, a + 1, a + 25, a + 26]: s.add_index(j)
	s.generate_normals()
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.07, 0.07, 0.068)
	m.roughness = 0.5
	m.metallic = 0.3
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	s.set_material(m)
	_rounds[cal] = s.commit()
	return _rounds[cal]


func streak(a: Vector3, b: Vector3, speed: float) -> void:
	var o := MeshInstance3D.new()
	var m := BoxMesh.new()
	m.size = Vector3(0.025, 0.025, 1.0)
	m.material = _tracer_mat
	o.mesh = m
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(o)
	o.global_transform = Transform3D(Basis.looking_at((b - a).normalized(), Vector3.UP).scaled_local(Vector3(1, 1, 6.0)), a)
	_streaks.append([o, a, b, speed, 0.0])


func _process(dt: float) -> void:
	if _blast.w < 3.0:
		_blast.w += dt
		RenderingServer.global_shader_parameter_set("land_blast", _blast)
	for i in range(_lights.size() - 1, -1, -1):
		var l: Array = _lights[i]
		if not is_instance_valid(l[0]):
			_lights.remove_at(i)
			continue
		if l[2] < 0.0:
			l[3] += dt
			l[0].light_energy = l[1] * (0.75 + 0.25 * sin(l[3] * 21.0) * sin(l[3] * 13.7))
			continue
		l[3] -= dt
		if l[3] <= 0.0:
			l[0].queue_free()
			_lights.remove_at(i)
		else: l[0].light_energy = l[1] * l[3] / l[2]
	for i in range(_streaks.size() - 1, -1, -1):
		var s: Array = _streaks[i]
		s[4] += s[3] * dt
		var d: float = s[1].distance_to(s[2])
		if s[4] >= d:
			s[0].queue_free()
			_streaks.remove_at(i)
		else: s[0].global_position = s[1].lerp(s[2], s[4] / d)


# ---- marks on armour

static func _solid(m: Mesh) -> TriangleMesh:
	if not _faces.has(m): _faces[m] = m.generate_triangle_mesh()
	return _faces[m]


## Show one of everything before the eye, for as long as the loading sheet hides it: the card
## makes its programs now and not in the middle of the first shot.
func rehearse(cam: Camera3D) -> void:
	var had := get_children()
	var ahead := -cam.global_basis.z
	var at := cam.global_position + ahead * 5.0
	shot(at, ahead, 88.0, true)
	mg_shot(at, ahead)
	_burst(at, Vector3.UP, 0.3, false)
	_dirt(at, Vector3.UP, 0.3)
	barrel_smoke(self, at, 1.0)
	breech_smoke(self, at)
	var fire := open_flame(0.3)
	add_child(fire)
	fire.global_position = at
	fire.emitting = true
	var trace := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.material = _tracer_mat
	trace.mesh = quad
	add_child(trace)
	trace.global_position = at
	# the torn metal of a first hole and the glass tank of a first film
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for v: Vector3 in [Vector3(-0.3, -0.3, 0), Vector3(0.3, -0.3, 0), Vector3(0, 0.3, 0)]:
		st.set_normal(Vector3.BACK)
		st.set_color(Color.WHITE)
		st.set_uv(Vector2(v.x, v.y))
		st.add_vertex(v)
	var scrap := st.commit()
	for sh: String in ["breach", "breach_in", "ghost", "guts", "streak", "veil"]:
		var one := MeshInstance3D.new()
		one.mesh = scrap
		var paint := ShaderMaterial.new()
		paint.shader = load("res://shaders/%s.gdshader" % sh)
		one.material_override = paint
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		one.global_transform = Transform3D(cam.global_basis, at)
	for i in 6: await get_tree().process_frame
	fire.queue_free()
	for o: Node in get_children(): if not had.has(o): o.queue_free()
	_blast.w = 9.0
	RenderingServer.global_shader_parameter_set("land_blast", _blast)


## Make the plates of a tank ready to be struck: half a second better spent while loading.
func warm(view: Node3D) -> void:
	for f: String in ["hull", "turret", "gun", "recoil"]:
		for o: Node in view.nodes[f].get_children():
			if o is MeshInstance3D and (o.visible and not o in view.inner or String(o.name) in ["hull_inner", "turret_inner"]): _solid((o as MeshInstance3D).mesh).intersect_ray(Vector3.UP * 9.0, Vector3.DOWN)


## What hangs on the armour or turns beside it: the round goes on through that to the plate.
const LOOSE := ["_fit", "running", "hoses", "antenna", "belt", "tyre", "spin", "wood", "track", "rust", "drums"]


## The sim strikes plain boxes; the picture has every plate. Follow the round on to the
## real plate and lay the mark there, square to it.
## `through`: the round went clean through, so the plate has a hole and not a picture of one.
func mark(view: Node3D, m: Dictionary, through := false) -> Breach:
	var frame: Node3D = view.frames.turret if m.turret else view.frames.hull
	# a hole goes where the reckoning has struck the plate; what hangs before it is passed by
	var from: Vector3 = (m.p as Vector3) - (m.lie as Vector3) * (0.04 if through and m.kind in ["pen", "kill"] else 3.0)
	var best := INF
	var at: Vector3 = m.p
	var n: Vector3 = m.n
	var host := frame
	var names := ["turret", "gun", "recoil"] if m.turret else ["hull"]
	for f: String in names:
		for o: Node in view.nodes[f].get_children():
			if not o is MeshInstance3D or not o.visible or String(o.name).begins_with("plug") or o in view.inner: continue
			if through and m.kind in ["pen", "kill"] and LOOSE.any(func(s: String) -> bool: return s in String(o.name)): continue
			var inv: Transform3D = (o as Node3D).global_transform.affine_inverse() * frame.global_transform
			var a := inv * from
			var d: Vector3 = (inv.basis * (m.lie as Vector3)).normalized()
			var hit := _solid((o as MeshInstance3D).mesh).intersect_ray(a, d)
			if hit.is_empty(): continue
			var far: float = a.distance_to(hit.position)
			if far >= best or far > 6.0: continue
			best = far
			host = view.frames[f]
			var back: Transform3D = host.global_transform.affine_inverse() * (o as Node3D).global_transform
			at = back * (hit.position as Vector3)
			n = (back.basis * (hit.normal as Vector3)).normalized()
	var turn: Transform3D = host.global_transform.affine_inverse() * frame.global_transform
	var lie: Vector3 = (turn.basis * (m.lie as Vector3)).normalized()
	if best == INF:
		at = turn * (m.p as Vector3)
		n = (turn.basis * (m.n as Vector3)).normalized()
	if n.dot(lie) > 0.0: n = -n
	var kind: String = m.kind if SPAN.has(m.kind) else "pen"
	var cal: float = m.caliber * 0.001 * (1.7 if kind == "mg" else 1.0)
	var along := lie - n * lie.dot(n)
	if along.length() < 0.05: along = n.cross(Vector3.UP if absf(n.y) < 0.9 else Vector3.RIGHT)
	along = along.normalized()
	var hole: Breach
	if through and kind == "pen" and best < INF:
		hole = _pierce(view, host, at, n, lie, m.caliber * 0.001)
		kind = "hole"
	var pic: Array = _marks[kind][randi() % 3]
	var d := Decal.new()
	d.texture_albedo = pic[0]
	d.texture_normal = pic[1]
	d.texture_orm = pic[2]
	d.size = Vector3(SPAN[kind].x * cal, maxf(0.12, cal * 2.2), SPAN[kind].y * cal)
	d.cull_mask = 2
	d.normal_fade = 0.35
	d.upper_fade = 0.02
	d.lower_fade = 0.02
	host.add_child(d)
	if hole: hole.scar = d
	d.transform = Transform3D(Basis(along, n, along.cross(n)), at)
	if kind != "ricochet": d.rotate_object_local(Vector3.UP, randf() * TAU)
	return hole


## Where the round comes out of the lining, the hole has its other end; without a lining
## behind the plate (the engine bay, the gun) it ends in the dark.
func _pierce(view: Node3D, host: Node3D, at: Vector3, n: Vector3, lie: Vector3, cal: float) -> Breach:
	var far := 0.0
	var nb := n
	var lining := "hull_inner" if host == view.frames.hull else "turret_inner" if host == view.frames.turret else ""
	if view.parts.has(lining):
		var o: MeshInstance3D = view.parts[lining]
		var to: Transform3D = o.global_transform.affine_inverse() * host.global_transform
		var hit := _solid(o.mesh).intersect_ray(to * (at + lie * 0.012), (to.basis * lie).normalized())
		if not hit.is_empty():
			far = (to * at).distance_to(hit.position)
			nb = (to.basis.inverse() * (hit.normal as Vector3)).normalized()
			if far > 0.9: far = 0.0
	var h := Breach.make(host, at, n, lie, cal, far, nb, randf())
	view.holes.append(h)
	if view.holes.size() > Breach.MOST: (view.holes.pop_front() as Breach).queue_free()
	return h
