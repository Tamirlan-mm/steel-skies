class_name Effects extends Node3D
## Flash, smoke, dust, earth, sparks, fire, tracers, and what rounds leave on armour.

const DUST := Color(0.46, 0.38, 0.27)
const EARTH := Color(0.17, 0.125, 0.085)
const POWDER := Color(0.62, 0.62, 0.62)
const SPAN := {"pen": Vector2(4.4, 4.4), "nonpen": Vector2(3.6, 3.6), "ricochet": Vector2(6.0, 2.4), "mg": Vector2(4.0, 4.0), "blast": Vector2(16.0, 16.0)}

var world: World
var _sheet: Texture2D
var _smoke_mat: ShaderMaterial
var _fire_mat: ShaderMaterial
var _spark_mat: StandardMaterial3D
var _flash_mat: StandardMaterial3D
var _tracer_mat: StandardMaterial3D
var _curves := {}
var _tracers := {}          ## shell id -> MeshInstance3D
var _streaks: Array = []
var _lights: Array = []
var _marks := {}
static var _faces := {}     ## Mesh -> TriangleMesh; kept from one fight to the next


func setup(w: World) -> Effects:
	world = w
	_sheet = load("res://assets/marks/smoke.png")
	_smoke_mat = ShaderMaterial.new()
	_smoke_mat.shader = load("res://shaders/smoke.gdshader")
	_smoke_mat.set_shader_parameter("sheet", _sheet)
	_fire_mat = _smoke_mat.duplicate()
	_fire_mat.set_shader_parameter("heat", 1.6)
	_spark_mat = _glow(Color(1.0, 0.62, 0.25), 14.0, null)
	_flash_mat = _glow(Color(1.0, 0.72, 0.38), 16.0, load("res://assets/marks/flash.png"))
	_flash_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	_flash_mat.particles_anim_h_frames = 1
	_flash_mat.particles_anim_v_frames = 1
	_tracer_mat = _glow(Color(1.0, 0.5, 0.2), 18.0, null)
	for k: String in SPAN:
		_marks[k] = []
		for i in 3: _marks[k].append([load("res://assets/marks/%s_%d_c.png" % [k, i]), load("res://assets/marks/%s_%d_n.png" % [k, i]), load("res://assets/marks/%s_%d_o.png" % [k, i])])
	return self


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
	p.process_material = m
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


func _sparks(at: Vector3, dir: Vector3, n: int, speed: float, spread: float, life := 0.55) -> void:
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
	var q := QuadMesh.new()
	q.size = Vector2(0.018, 0.42)
	q.material = _spark_mat
	p.draw_pass_1 = q
	_once(p, at)


func _flash(at: Vector3, size: float, life := 0.07) -> void:
	var p := _cloud({"n": 3, "life": life, "speed": [0.0, 0.5], "size": [size * 0.7, size], "colour": Color.WHITE, "alpha": 1.0, "grow": [Vector2(0, 0.7), Vector2(1, 1.25)], "fade": [Vector2(0, 1.0), Vector2(1, 0.0)], "material": _flash_mat, "g": 0.0})
	_once(p, at)


func light(at: Vector3, energy: float, reach: float, life: float, c := Color(1.0, 0.72, 0.42)) -> void:
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = energy
	l.omni_range = reach
	l.shadow_enabled = false
	add_child(l)
	l.global_position = at
	_lights.append([l, energy, life, life])


# ---- the gun

## The brake of the 88 throws part of the gas to both sides; the rest goes ahead, and the
## blast lifts the dust off the ground under the muzzle.
func shot(at: Vector3, dir: Vector3, caliber: float, brake: bool) -> void:
	var k := caliber / 88.0
	var side := dir.cross(Vector3.UP).normalized()
	_flash(at + dir * 0.4 * k, 3.4 * k)
	light(at + dir * 0.6, 26.0 * k, 24.0, 0.09)
	_once(_cloud({"n": 22, "life": 3.4, "dir": dir, "spread": 9.0, "speed": [6.0, 34.0], "size": [1.0 * k, 2.0 * k], "damp": 11.0, "alpha": 0.42, "colour": POWDER, "g": 0.25, "grow": [Vector2(0, 0.35), Vector2(0.12, 1.0), Vector2(1, 2.6)]}), at)
	if brake:
		for s: float in [1.0, -1.0]:
			_flash(at - dir * 0.28 + side * s * 0.7, 2.0 * k)
			_once(_cloud({"n": 16, "life": 2.9, "dir": (side * s - dir * 0.22).normalized(), "spread": 13.0, "speed": [5.0, 24.0], "size": [0.9 * k, 1.7 * k], "damp": 10.0, "alpha": 0.4, "colour": POWDER, "g": 0.25, "grow": [Vector2(0, 0.35), Vector2(0.12, 1.0), Vector2(1, 2.4)]}), at - dir * 0.28)
	var y := world.ground.height(at.x, at.z)
	var high := at.y - y
	if high < 6.0:
		_once(_cloud({"n": 34, "life": 3.8, "ring": 1.6, "out": [3.0, 11.0], "speed": [0.0, 1.5], "size": [1.3 * k, 2.8 * k], "damp": 4.5, "alpha": 0.34 * (1.0 - high / 8.0), "colour": DUST, "g": 0.12, "grow": [Vector2(0, 0.3), Vector2(0.2, 1.0), Vector2(1, 2.2)]}), Vector3(at.x, y + 0.4, at.z) + dir * 1.2)


func mg_shot(at: Vector3, dir: Vector3) -> void:
	_flash(at + dir * 0.12, 0.5, 0.04)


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
	_flash(at + n * 0.6, 5.0 * k, 0.09)
	light(at + n * 1.2, 40.0 * k, 34.0, 0.14)
	_once(_cloud({"n": 14, "life": 0.55, "dir": n, "spread": 70.0, "speed": [2.0, 12.0], "size": [1.2 * k, 2.6 * k], "damp": 9.0, "alpha": 0.9, "colour": Color(0.1, 0.09, 0.08), "g": 1.0, "material": _fire_mat}), at + n * 0.5)
	_once(_cloud({"n": 34, "life": 5.5, "dir": n, "spread": 55.0, "speed": [2.0, 16.0], "size": [1.8 * k, 3.6 * k], "damp": 6.0, "alpha": 0.62, "colour": Color(0.2, 0.18, 0.16), "g": 0.7, "grow": [Vector2(0, 0.35), Vector2(0.15, 1.0), Vector2(1, 2.4)]}), at + n * 0.5)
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

## Exhaust, and the dust the tracks throw up. Returned to whoever drives them.
func engine_smoke(on: Node3D, at: Vector3) -> GPUParticles3D:
	var p := _cloud({"n": 60, "once": false, "burst": 0.0, "life": 2.2, "dir": Vector3(0, 0.6, -1), "spread": 16.0, "speed": [1.0, 3.0], "size": [0.3, 0.55], "damp": 0.8, "alpha": 0.16, "colour": Color(0.2, 0.2, 0.21), "g": 0.7, "grow": [Vector2(0, 0.3), Vector2(1, 3.0)], "box": Vector3(0.6, 0.02, 0.05)})
	on.add_child(p)
	p.position = at
	p.emitting = true
	return p


func track_dust(on: Node3D, at: Vector3) -> GPUParticles3D:
	var p := _cloud({"n": 70, "once": false, "burst": 0.0, "life": 3.2, "dir": Vector3(0, 0.5, -1), "spread": 32.0, "speed": [0.6, 2.6], "size": [0.7, 1.5], "damp": 0.8, "alpha": 0.2, "colour": DUST, "g": 0.1, "grow": [Vector2(0, 0.3), Vector2(1, 2.8)], "box": Vector3(0.35, 0.1, 0.5)})
	on.add_child(p)
	p.position = at
	p.amount_ratio = 0.0
	p.emitting = true
	return p


func burn(on: Node3D, at: Vector3, big: bool) -> Node3D:
	var root := Node3D.new()
	on.add_child(root)
	root.position = at
	var k := 1.0 if big else 0.6
	var fire := _cloud({"n": 40, "once": false, "burst": 0.0, "life": 0.9, "dir": Vector3.UP, "spread": 14.0, "speed": [1.0, 3.2], "size": [0.7 * k, 1.4 * k], "damp": 0.4, "alpha": 0.85, "colour": Color(0.09, 0.07, 0.06), "g": 2.4, "box": Vector3(0.6, 0.1, 0.8) * k, "material": _fire_mat, "grow": [Vector2(0, 0.7), Vector2(1, 0.9)]})
	var smoke := _cloud({"n": 110, "once": false, "burst": 0.0, "life": 9.0, "dir": Vector3.UP, "spread": 9.0, "speed": [1.6, 3.4], "size": [1.4 * k, 2.4 * k], "damp": 0.1, "alpha": 0.6, "colour": Color(0.055, 0.052, 0.05), "g": 0.35, "box": Vector3(0.5, 0.2, 0.7) * k, "grow": [Vector2(0, 0.5), Vector2(1, 4.0)]})
	smoke.visibility_aabb = AABB(Vector3(-40, -5, -40), Vector3(80, 70, 80))
	for p: GPUParticles3D in [fire, smoke]:
		root.add_child(p)
		p.emitting = true
	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.55, 0.22)
	l.light_energy = 5.0 * k
	l.omni_range = 10.0
	l.position.y = 1.0
	root.add_child(l)
	_lights.append([l, 5.0 * k, -1.0, 0.0])
	return root


func blow_up(at: Vector3) -> void:
	_burst(at + Vector3.UP, Vector3.UP, 1.9, false)
	_once(_cloud({"n": 50, "life": 1.4, "dir": Vector3.UP, "spread": 22.0, "speed": [6.0, 22.0], "size": [1.4, 3.2], "damp": 5.0, "alpha": 0.95, "colour": Color(0.1, 0.08, 0.07), "g": 3.0, "material": _fire_mat}), at + Vector3.UP)


func smoke_screen(at: Vector3) -> void:
	for i in 3:
		var p := at + Vector3(randf_range(-7, 7), 0, randf_range(-7, 7))
		p.y = world.ground.height(p.x, p.z) + 0.5
		_once(_cloud({"n": 70, "life": 16.0, "burst": 0.75, "dir": Vector3.UP, "spread": 80.0, "speed": [1.0, 5.0], "size": [2.5, 4.5], "damp": 1.6, "alpha": 0.85, "colour": Color(0.75, 0.75, 0.74), "g": 0.04, "grow": [Vector2(0, 0.3), Vector2(0.2, 1.4), Vector2(1, 2.4)]}), p)


# ---- tracers

func tracers(live: Array, ahead: float) -> void:
	var seen := {}
	for s: Dictionary in live:
		seen[s.id] = true
		var o: MeshInstance3D = _tracers.get(s.id)
		if o == null:
			o = MeshInstance3D.new()
			var b := BoxMesh.new()
			b.size = Vector3(0.09, 0.09, 1.0)
			b.material = _tracer_mat
			o.mesh = b
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			add_child(o)
			_tracers[s.id] = o
		var v: Vector3 = s.vel
		var p: Vector3 = s.pos + v * ahead
		var long: float = minf(v.length() * 0.012, maxf(0.5, s.travel))
		o.global_transform = Transform3D(Basis.looking_at(v.normalized(), Vector3.UP).scaled_local(Vector3(1, 1, long)), p - v.normalized() * long * 0.5)
	for id: int in _tracers.keys():
		if not seen.has(id):
			_tracers[id].queue_free()
			_tracers.erase(id)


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

func _solid(m: Mesh) -> TriangleMesh:
	if not _faces.has(m): _faces[m] = m.generate_triangle_mesh()
	return _faces[m]


## Make the plates of a tank ready to be struck: half a second better spent while loading.
func warm(view: Node3D) -> void:
	for f: String in ["hull", "turret", "gun", "recoil"]:
		for o: Node in view.nodes[f].get_children():
			if o is MeshInstance3D and o.visible and not (view is TigerView and o in view.inner): _solid((o as MeshInstance3D).mesh).intersect_ray(Vector3.UP * 9.0, Vector3.DOWN)


## The sim strikes plain boxes; the picture has every plate. Follow the round on to the
## real plate and lay the mark there, square to it.
func mark(view: Node3D, m: Dictionary) -> void:
	var frame: Node3D = view.frames.turret if m.turret else view.frames.hull
	var from: Vector3 = (m.p as Vector3) - (m.lie as Vector3) * 3.0
	var best := INF
	var at: Vector3 = m.p
	var n: Vector3 = m.n
	var host := frame
	var names := ["turret", "gun", "recoil"] if m.turret else ["hull"]
	for f: String in names:
		for o: Node in view.nodes[f].get_children():
			if not o is MeshInstance3D or not o.visible or String(o.name).begins_with("plug") or view is TigerView and o in view.inner: continue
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
	d.transform = Transform3D(Basis(along, n, along.cross(n)), at)
	if kind != "ricochet": d.rotate_object_local(Vector3.UP, randf() * TAU)
