class_name Hall extends Node3D
## The tank shop: brick walls with steel windows, trusses under a boarded roof with real
## openings for the light, open gates on the +z side, a crane and what lies about in such a
## place. Built from bars and turned profiles; the only pictures are the brick and planks
## the village already has.

const W := 13.0            ## half the width inside
const L := 18.0            ## half the length
const EAVE := 7.5
const RIDGE := 10.5
const BAY := 6.0
const GATE := Vector2(6.0, 5.6)      ## half the width of the gates, their height
const TEX := "res://assets/tex/"

var env: Environment
var sun: DirectionalLight3D
var _bars := {}            ## material -> transforms of a unit box
var _mats := {}


func build() -> Hall:
	_materials()
	_floor()
	_walls()
	_roof()
	_gates()
	_crane()
	_things()
	_flush()
	_light()
	return self


# ---- pieces

func _box(m: String, at: Vector3, size: Vector3, turn := Basis()) -> void:
	if not _bars.has(m): _bars[m] = []
	_bars[m].append(Transform3D(turn * Basis.from_scale(size), at))


## A bar from a to b, `w` wide and `h` high.
func _bar(m: String, a: Vector3, b: Vector3, w: float, h: float) -> void:
	var d := b - a
	var up := Vector3.UP if absf(d.normalized().y) < 0.99 else Vector3.RIGHT
	_box(m, (a + b) * 0.5, Vector3(w, h, d.length()), Basis.looking_at(d, up))


## A rolled I-beam from a to b: two flanges and a web.
func _beam(m: String, a: Vector3, b: Vector3, w: float, h: float, side := Vector3.UP) -> void:
	var z := (b - a).normalized()
	var y := (side - z * side.dot(z)).normalized()
	var turn := Basis(y.cross(z), y, z)
	var long := a.distance_to(b)
	var mid := (a + b) * 0.5
	for s: float in [-1.0, 1.0]: _box(m, mid + y * s * (h - 0.018) * 0.5, Vector3(w, 0.018, long), turn)
	_box(m, mid, Vector3(0.012, h, long), turn)


func _flush() -> void:
	for m: String in _bars:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = BoxMesh.new()
		mm.instance_count = _bars[m].size()
		for i in mm.instance_count: mm.set_instance_transform(i, _bars[m][i])
		var o := MultiMeshInstance3D.new()
		o.multimesh = mm
		o.material_override = _mats[m]
		add_child(o)
	_bars.clear()


## A body turned on a lathe: points (radius, height), sharp where they meet at an angle.
static func turned(points: Array, around := 40) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in points.size() - 1:
		var a: Vector2 = points[i]
		var b: Vector2 = points[i + 1]
		var t := (b - a).normalized()
		var n := Vector2(t.y, -t.x)
		for k in around:
			var u := Vector2.from_angle(TAU * k / around)
			var v := Vector2.from_angle(TAU * (k + 1) / around)
			for q: Array in [[a, u], [b, v], [b, u], [a, u], [a, v], [b, v]]:
				st.set_normal(Vector3(q[1].x * n.x, n.y, q[1].y * n.x))
				st.add_vertex(Vector3(q[1].x * q[0].x, q[0].y, q[1].y * q[0].x))
	return st.commit()


func _put(mesh: Mesh, m: Material, at: Transform3D) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = mesh
	o.material_override = m
	o.transform = at
	add_child(o)
	return o


static func plain(c: Color, rough: float, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m


func _materials() -> void:
	var wall := ShaderMaterial.new()
	wall.shader = load("res://shaders/hall_wall.gdshader")
	wall.set_shader_parameter("colour", load(TEX + "brick_wall_006_c.png"))
	wall.set_shader_parameter("relief", load(TEX + "brick_wall_006_n.png"))
	wall.set_shader_parameter("arm", load(TEX + "brick_wall_006_arm.png"))
	_mats.wall = wall
	for q: Array in [["roof", 0.55, Color(0.34, 0.31, 0.28)], ["wood", 0.9, Color(0.85, 0.78, 0.68)], ["gate", 0.6, Color(0.30, 0.42, 0.34)]]:
		var m := StandardMaterial3D.new()
		m.albedo_texture = load(TEX + "weathered_planks_c.png")
		m.normal_enabled = true
		m.normal_texture = load(TEX + "weathered_planks_n.png")
		m.roughness_texture = load(TEX + "weathered_planks_arm.png")
		m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		m.albedo_color = q[2]
		m.uv1_triplanar = true
		m.uv1_world_triplanar = true
		m.uv1_scale = Vector3.ONE * float(q[1])
		_mats[q[0]] = m
	_mats.steel = plain(Color(0.115, 0.135, 0.13), 0.55, 0.0)
	_mats.crane = plain(Color(0.50, 0.33, 0.04), 0.5, 0.0)
	_mats.iron = plain(Color(0.10, 0.095, 0.09), 0.48, 0.7)
	_mats.sill = plain(Color(0.36, 0.34, 0.30), 0.9)


func _floor() -> void:
	for inside: float in [1.0, 0.0]:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/hall_floor.gdshader")
		m.set_shader_parameter("inside", inside)
		var p := PlaneMesh.new()
		p.size = Vector2(W * 2.0 + 0.8, L * 2.0 + 0.8) if inside else Vector2(60, 34)
		_put(p, m, Transform3D(Basis(), Vector3.ZERO if inside else Vector3(0, -0.012, L + 17.3)))
	# the field beyond
	var g := StandardMaterial3D.new()
	g.albedo_texture = load(TEX + "meadow_ch.png")
	g.uv1_scale = Vector3.ONE * 160.0
	g.roughness = 1.0
	g.albedo_color = Color(0.50, 0.66, 0.40)
	var far := PlaneMesh.new()
	far.size = Vector2(900, 900)
	_put(far, g, Transform3D(Basis(), Vector3(0, -0.05, 120)))


func _walls() -> void:
	var t := 0.4
	for s: float in [-1.0, 1.0]:
		var x := s * (W + t * 0.5)
		_box("wall", Vector3(x, 1.9, 0), Vector3(t, 3.8, L * 2.0 + 0.8))
		_box("wall", Vector3(x, 6.85, 0), Vector3(t, 1.3, L * 2.0 + 0.8))
		for i in 6:
			var z := -L + (i + 0.5) * BAY
			# a pier between the windows, a steel frame with small panes in each
			for e: float in [-1.0, 1.0]: _box("wall", Vector3(x, 5.0, z + e * 2.55), Vector3(t, 2.4, 0.9))
			_box("sill", Vector3(x - s * 0.06, 3.83, z), Vector3(t + 0.12, 0.06, 4.3))
			for k in 8: _box("steel", Vector3(x, 5.0, z - 2.1 + k * 0.6), Vector3(0.035, 2.4, 0.03))
			for k in 5: _box("steel", Vector3(x, 3.82 + k * 0.59, z), Vector3(0.035, 0.03, 4.2))
	_box("wall", Vector3(0, EAVE * 0.5, -L - t * 0.5), Vector3(W * 2.0 + 0.8, EAVE, t))
	var g := GATE.x
	for s: float in [-1.0, 1.0]: _box("wall", Vector3(s * (g + (W + 0.4 - g) * 0.5), EAVE * 0.5, L + t * 0.5), Vector3(W + 0.4 - g, EAVE, t))
	_box("wall", Vector3(0, (GATE.y + EAVE) * 0.5, L + t * 0.5), Vector3(g * 2.0, EAVE - GATE.y, t))
	_beam("steel", Vector3(-g - 0.4, GATE.y - 0.12, L), Vector3(g + 0.4, GATE.y - 0.12, L), 0.3, 0.3)
	# the gables
	for s: float in [-1.0, 1.0]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for k: float in [0.0, 1.0]:
			var z := s * (L + t * k)
			for v: Vector3 in [Vector3(-W - 0.4, EAVE, z), Vector3(0, RIDGE + 0.1, z), Vector3(W + 0.4, EAVE, z)]:
				st.set_normal(Vector3(0, 0, -s if k == 0.0 else s))
				st.add_vertex(v)
		_put(st.commit(), _mats.wall, Transform3D())


func _roof() -> void:
	var run := Vector2(W, RIDGE - EAVE)
	var long := run.length()
	var a := atan2(run.y, run.x)
	for s: float in [-1.0, 1.0]:
		var turn := Basis(Vector3.BACK, -s * a)
		var foot := Vector3(s * W, EAVE, 0)
		var up := Vector3(-s * cos(a), sin(a), 0)         # along the slope to the ridge
		var out := Vector3(s * sin(a), cos(a), 0)
		var slab := func(u0: float, u1: float, z0: float, z1: float) -> void:
			_box("roof", foot + up * (u0 + u1) * 0.5 + out * 0.16 + Vector3(0, 0, (z0 + z1) * 0.5), Vector3(u1 - u0, 0.09, z1 - z0), turn)
		slab.call(-0.6, 5.0, -L - 0.6, L + 0.6)
		slab.call(10.2, long + 0.05, -L - 0.6, L + 0.6)
		for i in 7:
			var z := -L + i * BAY
			slab.call(5.0, 10.2, maxf(z - 1.35, -L - 0.6), minf(z + 1.35, L + 0.6))
		for i in 6:
			var z := -L + (i + 0.5) * BAY
			for k in 6: _box("steel", foot + up * 7.6 + out * 0.17 + Vector3(0, 0, z - 1.65 + k * 0.66), Vector3(5.2, 0.05, 0.035), turn)
			for k in 4: _box("steel", foot + up * (5.0 + k * 1.733) + out * 0.17 + Vector3(0, 0, z), Vector3(0.035, 0.05, 3.3), turn)
		# purlins along the hall
		for k in 7: _bar("steel", foot + up * (0.3 + k * 2.1) + out * 0.04 + Vector3(0, 0, -L), foot + up * (0.3 + k * 2.1) + out * 0.04 + Vector3(0, 0, L), 0.07, 0.15)
	# a column on either side and a truss across, seven times
	for i in 7:
		var z := clampf(-L + i * BAY, -L + 0.16, L - 0.16)
		for s: float in [-1.0, 1.0]:
			_beam("steel", Vector3(s * (W - 0.17), 0, z), Vector3(s * (W - 0.17), EAVE - 0.1, z), 0.24, 0.28, Vector3.RIGHT)
			_box("steel", Vector3(s * (W - 0.17), 0.015, z), Vector3(0.5, 0.03, 0.42))
			_beam("steel", Vector3(s * W, EAVE - 0.05, z), Vector3(0, RIDGE - 0.05, z), 0.14, 0.14)
			var was := Vector3(s * W, EAVE - 0.1, z)
			for k in range(1, 7):
				var x := s * W * (1.0 - k / 6.0)
				var top := Vector3(x, EAVE - 0.08 + (RIDGE - EAVE) * k / 6.0, z)
				var foot_ := Vector3(x, EAVE - 0.1, z)
				_bar("steel", foot_, top, 0.06, 0.06)
				if k < 6: _bar("steel", top if k % 2 else foot_, Vector3(x - s * W / 6.0, foot_.y if k % 2 else top.y + (RIDGE - EAVE) / 6.0, z), 0.05, 0.05)
				was = foot_
		_beam("steel", Vector3(-W, EAVE - 0.1, z), Vector3(W, EAVE - 0.1, z), 0.14, 0.14)
	_box("wall", Vector3(0, -0.2, -L - 0.2), Vector3(W * 2.0, 0.1, 0.1))


## Two leaves on a rail, pushed aside to stand along the wall.
func _gates() -> void:
	_bar("iron", Vector3(-W, GATE.y + 0.12, L - 0.2), Vector3(W, GATE.y + 0.12, L - 0.2), 0.06, 0.12)
	for s: float in [-1.0, 1.0]:
		var x := s * (GATE.x + 3.2)
		_box("gate", Vector3(x, GATE.y * 0.5 + 0.04, L - 0.22), Vector3(6.0, GATE.y, 0.07))
		for e: float in [-1.0, 1.0]: _box("steel", Vector3(x + e * 2.94, GATE.y * 0.5 + 0.04, L - 0.28), Vector3(0.12, GATE.y, 0.05))
		for y: float in [0.1, GATE.y * 0.5, GATE.y - 0.04]: _box("steel", Vector3(x, y, L - 0.28), Vector3(6.0, 0.12, 0.05))
		_bar("steel", Vector3(x - 2.9, 0.15, L - 0.28), Vector3(x + 2.9, GATE.y * 0.5, L - 0.28), 0.05, 0.1)
		_bar("steel", Vector3(x - 2.9, GATE.y * 0.5, L - 0.28), Vector3(x + 2.9, GATE.y - 0.1, L - 0.28), 0.05, 0.1)


func _crane() -> void:
	var y := 6.45
	for s: float in [-1.0, 1.0]:
		_beam("steel", Vector3(s * (W - 0.62), y, -L), Vector3(s * (W - 0.62), y, L), 0.2, 0.34)
		for i in 7: _bar("steel", Vector3(s * (W - 0.3), y - 0.6, clampf(-L + i * BAY, -L + 0.16, L - 0.16)), Vector3(s * (W - 0.8), y - 0.18, clampf(-L + i * BAY, -L + 0.16, L - 0.16)), 0.12, 0.1)
	var z := -9.5
	for e: float in [-0.45, 0.45]: _beam("crane", Vector3(-W + 0.6, y + 0.4, z + e), Vector3(W - 0.6, y + 0.4, z + e), 0.18, 0.46)
	for s: float in [-1.0, 1.0]: _box("crane", Vector3(s * (W - 0.62), y + 0.28, z), Vector3(0.3, 0.22, 1.9))
	_box("iron", Vector3(3.2, y + 0.72, z), Vector3(0.9, 0.42, 1.1))
	for e: float in [-0.09, 0.09]: _bar("iron", Vector3(3.2 + e, y + 0.5, z), Vector3(3.2 + e, 4.3, z), 0.018, 0.018)
	_box("crane", Vector3(3.2, 4.15, z), Vector3(0.34, 0.42, 0.14))
	var hook := TorusMesh.new()
	hook.inner_radius = 0.075
	hook.outer_radius = 0.135
	_put(hook, _mats.iron, Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(3.2, 3.82, z)))


# ---- what lies about

## The round of the 8,8 cm KwK 36: a case 571 mm long with a 112 mm rim, 873 mm over all.
func _round(at: Transform3D, body: Color, tip: Color) -> void:
	var brass := plain(Color(0.72, 0.52, 0.22), 0.36, 0.6)
	_put(turned([Vector2(0, 0), Vector2(0.056, 0), Vector2(0.056, 0.006), Vector2(0.050, 0.010), Vector2(0.0535, 0.016), Vector2(0.0505, 0.46), Vector2(0.0455, 0.505), Vector2(0.0452, 0.571), Vector2(0.0435, 0.571)]), brass, at)
	var ogive := [Vector2(0.0436, 0.571), Vector2(0.0436, 0.63)]
	for i in range(1, 11):
		var k := i / 10.0
		ogive.append(Vector2(0.0436 * sqrt(maxf(0.0, 1.0 - pow(k, 1.9))), 0.63 + 0.243 * k))
	var cut := 9
	_put(turned(ogive.slice(0, cut)), plain(body, 0.42), at)
	_put(turned(ogive.slice(cut - 1)), plain(tip, 0.42), at)


func _things() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	# a rack with the three rounds the gunner can call for
	var o := Vector3(4.6, 0, 1.4)
	for s: float in [-1.0, 1.0]:
		for z: float in [-0.22, 0.22]: _bar("wood", o + Vector3(z, 0, s * 0.75), o + Vector3(z * 0.9, 0.62, s * 0.75), 0.07, 0.07)
	_box("wood", o + Vector3(0, 0.64, 0), Vector3(0.56, 0.05, 1.7))
	_box("wood", o + Vector3(0, 0.22, 0), Vector3(0.44, 0.035, 1.6))
	for q: Array in [[-0.5, Color(0.018, 0.018, 0.02), Color(0.75, 0.74, 0.70)], [0.0, Color(0.33, 0.29, 0.09), Color(0.42, 0.40, 0.36)], [0.5, Color(0.018, 0.018, 0.02), Color(0.03, 0.03, 0.03)]]:
		_round(Transform3D(Basis(), o + Vector3(0, 0.665, q[0])), q[1], q[2])
	for i in 4: _round(Transform3D(Basis(Vector3.BACK, PI / 2) * Basis(Vector3.UP, 0.7 * i), o + Vector3(0.42, 0.245 + 0.056, -0.54 + i * 0.13)), Color(0.018, 0.018, 0.02), Color(0.75, 0.74, 0.70))
	# crates
	for q: Array in [[-10.9, 0, -7.0, 0.1], [-10.7, 0, -5.5, -0.06], [-10.95, 0.62, -6.6, 0.32], [10.9, 0, -13.2, 0.05], [10.8, 0, -11.7, -0.12], [10.9, 0.62, -12.6, 0.0], [10.2, 0, 14.2, 0.4]]:
		var turn := Basis(Vector3.UP, q[3])
		var at := Vector3(q[0], q[1] + 0.31, q[2])
		_box("wood", at, Vector3(0.78, 0.58, 1.25), turn)
		for e: float in [-0.45, 0.45]:
			_box("wood", at + turn * Vector3(0, 0, e), Vector3(0.84, 0.62, 0.09), turn)
		_box("iron", at + turn * Vector3(0.40, 0.08, 0), Vector3(0.02, 0.10, 0.08), turn)
	# drums
	var drum := []
	for p: Array in [[0.0, 0.0], [0.285, 0.0], [0.292, 0.012], [0.285, 0.024], [0.285, 0.28], [0.296, 0.295], [0.285, 0.31], [0.285, 0.57], [0.296, 0.585], [0.285, 0.60], [0.285, 0.856], [0.292, 0.868], [0.285, 0.88], [0.275, 0.872], [0.0, 0.872]]: drum.append(Vector2(p[0], p[1]))
	var skin := turned(drum, 36)
	for q: Array in [[-11.2, -14.0, 0], [-10.55, -14.3, 1], [-11.1, -14.75, 0], [-10.4, -13.6, 2], [11.3, 6.3, 1], [11.2, 7.0, 0]]:
		_put(skin, plain([Color(0.13, 0.16, 0.10), Color(0.22, 0.055, 0.03), Color(0.09, 0.10, 0.12)][q[2]], 0.46, 0.25), Transform3D(Basis(Vector3.UP, rng.randf() * TAU), Vector3(q[0], 0, q[1])))
	# a bench along the wall with a vice
	var b := Vector3(-11.7, 0, 3.0)
	_box("wood", b + Vector3(0, 0.86, 0), Vector3(0.95, 0.08, 4.4))
	_box("wood", b + Vector3(0, 0.25, 0), Vector3(0.8, 0.04, 4.2))
	for z: float in [-2.0, 0.0, 2.0]:
		for x: float in [-0.38, 0.38]: _box("wood", b + Vector3(x, 0.41, z), Vector3(0.1, 0.82, 0.1))
	_box("iron", b + Vector3(0.30, 0.98, 1.2), Vector3(0.30, 0.16, 0.16))
	_box("iron", b + Vector3(0.44, 1.06, 1.2), Vector3(0.05, 0.12, 0.2))
	_box("iron", b + Vector3(0.30, 1.06, 1.2), Vector3(0.05, 0.12, 0.2))
	_bar("iron", b + Vector3(0.44, 0.97, 1.2), b + Vector3(0.66, 0.97, 1.2), 0.03, 0.03)
	_box("gate", b + Vector3(-0.1, 1.03, -1.3), Vector3(0.36, 0.26, 0.62))
	# a pair of steps to climb on the hull by
	var st := Vector3(-3.6, 0, -2.6)
	for e: float in [-0.3, 0.3]:
		_bar("wood", st + Vector3(-1.05, 0, e), st + Vector3(0.0, 1.5, e), 0.045, 0.12)
		_bar("wood", st + Vector3(0.12, 0, e), st + Vector3(0.0, 1.5, e), 0.045, 0.07)
	for k in 5: _box("wood", st + Vector3(-0.86 + k * 0.2, 0.28 + k * 0.285, 0), Vector3(0.24, 0.035, 0.6))
	# lamps
	var shade := turned([Vector2(0.03, 0.26), Vector2(0.05, 0.16), Vector2(0.10, 0.12), Vector2(0.21, 0.0), Vector2(0.215, -0.01), Vector2(0.20, -0.004), Vector2(0.09, 0.10), Vector2(0.0, 0.12)], 32)
	var enamel := plain(Color(0.05, 0.10, 0.075), 0.3)
	enamel.cull_mode = BaseMaterial3D.CULL_DISABLED
	var glow := plain(Color(1, 0.9, 0.7), 1.0)
	glow.emission_enabled = true
	glow.emission = Color(1.0, 0.78, 0.48)
	glow.emission_energy_multiplier = 9.0
	var bulb := SphereMesh.new()
	bulb.radius = 0.045
	bulb.height = 0.11
	for i in 3:
		for s: float in [-1.0, 1.0]:
			var at := Vector3(s * 6.4, 5.4, -L + 6.0 + i * 12.0)
			_bar("iron", at + Vector3(0, 0.25, 0), Vector3(at.x, EAVE - 0.15, at.z), 0.012, 0.012)
			_put(shade, enamel, Transform3D(Basis(), at)).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_put(bulb, glow, Transform3D(Basis(), at + Vector3(0, 0.035, 0))).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var l := OmniLight3D.new()
			l.position = at + Vector3(0, -0.12, 0)
			l.light_color = Color(1.0, 0.76, 0.48)
			l.light_energy = 1.1
			l.omni_range = 9.0
			l.shadow_enabled = false
			add_child(l)


# ---- the light

func _light() -> void:
	var d := Vector3(sin(0.62) * 0.671, 0.7415, cos(0.62) * 0.671)          # to the sun: in by the gates, and down through the roof
	var pano := PanoramaSkyMaterial.new()
	pano.panorama = load("res://assets/sky/noon.hdr")
	var sky := Sky.new()
	sky.sky_material = pano
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.sky_rotation = Vector3(0, atan2(d.x, d.z) - atan2(0.3775, -0.5547), 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.86, 0.86, 0.84)
	env.ambient_light_energy = 0.2
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.12
	env.ssao_enabled = true
	env.ssao_radius = 1.8
	env.ssao_intensity = 2.4
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_hdr_threshold = 1.7
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.006
	env.volumetric_fog_albedo = Color(0.95, 0.93, 0.9)
	env.volumetric_fog_anisotropy = 0.45
	env.volumetric_fog_length = 48.0
	env.volumetric_fog_ambient_inject = 0.0
	env.volumetric_fog_sky_affect = 0.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.94, 0.84)
	sun.light_energy = 4.2
	sun.light_angular_distance = 0.5
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 60.0
	sun.directional_shadow_split_1 = 0.10
	sun.directional_shadow_split_2 = 0.25
	sun.directional_shadow_split_3 = 0.5
	sun.shadow_bias = 0.05
	sun.shadow_normal_bias = 1.6
	sun.light_volumetric_fog_energy = 1.6
	sun.basis = Basis.looking_at(-d, Vector3.UP)
	add_child(sun)
	# the sky itself, by the openings it looks in through
	var a := atan2(RIDGE - EAVE, W)
	for s: float in [-1.0, 1.0]:
		_pane(Vector3(s * (W - 7.6 * cos(a)), EAVE + 7.6 * sin(a) - 0.12, 0), Vector3(-s * sin(a), -cos(a), 0), Vector2(5.0, 33.0), 0.85, true)
		_pane(Vector3(s * (W - 0.05), 5.0, 0), Vector3(-s, -0.25, 0).normalized(), Vector2(33.0, 2.3), 0.6, false)
	_pane(Vector3(0, GATE.y * 0.5, L - 0.4), Vector3(0, -0.12, -1).normalized(), Vector2(GATE.x * 2.0, GATE.y), 1.5, true)
	var probe := ReflectionProbe.new()
	probe.size = Vector3(W * 2.0 + 0.2, RIDGE + 0.4, L * 2.0 + 0.2)
	probe.position = Vector3(0, RIDGE * 0.5, 0)
	probe.origin_offset = Vector3(0, -1.6, 9.0)
	probe.box_projection = true
	probe.interior = true
	probe.ambient_mode = ReflectionProbe.AMBIENT_COLOR
	probe.ambient_color = Color(0.86, 0.86, 0.84)
	probe.ambient_color_energy = 0.22
	probe.max_distance = 60.0
	probe.cull_mask = 1
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(probe)


## 0 fast, 1 middle, 2 best
func settle(quality: int) -> void:
	env.ssao_enabled = quality > 0
	env.volumetric_fog_enabled = quality > 0
	var q := [RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_ULTRA][quality] as RenderingServer.ShadowQuality
	RenderingServer.directional_soft_shadow_filter_set_quality(q)
	RenderingServer.positional_soft_shadow_filter_set_quality(q)


## The fight has its own setting for shadows.
func _exit_tree() -> void:
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
	RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)


func _pane(at: Vector3, look: Vector3, size: Vector2, energy: float, shadow: bool) -> void:
	var l := AreaLight3D.new()
	l.position = at
	l.basis = Basis.looking_at(look, Vector3.BACK if absf(look.y) > 0.9 else Vector3.UP)
	l.area_size = size
	l.area_range = 40.0
	l.light_color = Color(0.88, 0.94, 1.0)
	l.light_energy = energy
	l.shadow_enabled = shadow
	l.light_volumetric_fog_energy = 0.15
	add_child(l)
