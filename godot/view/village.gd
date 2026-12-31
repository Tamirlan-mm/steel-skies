class_name Village extends Node3D
## What people have built: houses, sheds, fences, wells and poles, out of village.glb and its kit.json,
## each where the place's own list puts it; and the same things as walls for rounds and tanks.

const DIR := "res://assets/village/"

var world: World
var kit := {}
var _mesh := {}
var _skin := {}
var _fence := {}           ## 4 m cell -> [[key, Transform3D, stands, half length, is a fence], ...]: what a tank breaks
var _slots := {}
var _keys := 0
var _homes := {}           ## House.n -> [its key in _slots, the walls that stop a tank]


func setup(w: World) -> Village:
	world = w
	if not FileAccess.file_exists(DIR + "kit.json"): return self
	kit = JSON.parse_string(FileAccess.get_file_as_string(DIR + "kit.json"))
	var n: Node = (load(DIR + "village.glb") as PackedScene).instantiate()
	for c: Node in n.find_children("*", "MeshInstance3D", true, false): _mesh[String(c.name)] = (c as MeshInstance3D).mesh
	n.free()
	# [model, x, z, turn, scale, sink]
	var by := {}
	for q: Array in w.data.built:
		var name_: String = q[0]
		var m: Dictionary = kit.models[name_]
		var at := Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * float(q[4])), Vector3(q[1], w.ground.height(q[1], q[2]) + float(q[5]), q[2]))
		var key := 0
		var breaks: bool = m.role == "fence" or m.role == "small" and not name_.begins_with("well")
		if breaks:
			_keys -= 1
			key = _keys
			_slots[key] = []
			var cell := cell_of(at)
			if not _fence.has(cell): _fence[cell] = []
			_fence[cell].append([key, at, true, float(m.get("length", m.foot[0])) * 0.47, m.role == "fence"])
		if m.role == "fence":
			# a stretch of fence goes with the slope
			var e := at.basis.x.normalized()
			var up := w.ground.height(at.origin.x + e.x * 1.4, at.origin.z + e.z * 1.4) - w.ground.height(at.origin.x - e.x * 1.4, at.origin.z - e.z * 1.4)
			at.basis.x += Vector3.UP * up / 2.8 * at.basis.x.length()
			_fence[cell_of(at)][-1][1] = at
		else:
			var walls: Array[int] = []
			var bodies: Array = []
			for b: Array in m.boxes:
				var frame := at * Transform3D(Basis(), Vector3(b[0], b[1], b[2]))
				var size := Vector3(b[3], b[4], b[5]) * float(q[4])
				if b[6] != "thin" and not breaks: bodies.append(wall(Transform3D(frame.basis.orthonormalized(), frame.origin), size))
				walls.append(world.scenery.add_solid(frame, Vector3(b[3], b[4], b[5]), b[6] == "stone"))
			if m.get("ridge") and not small_(m):
				var b: Array = m.boxes[0]
				world.scenery.add_roof(at * Transform3D(Basis(), Vector3(b[0], 0, b[2])), Vector2(b[3], b[5]) + Vector2(0.6, 0.6), m.eaves, m.ridge)
			if not small_(m):
				_keys -= 1
				key = _keys
				_slots[key] = []
				var b: Array = m.boxes[0]
				var h := world.scenery.add_house(name_, at, Rect2(b[0] - b[3], b[2] - b[5], b[3] * 2.0, b[5] * 2.0), b[1] + b[4], walls, world.scenery.roofs.size() - 1 if m.get("ridge") else -1, b[6] == "thin", m.role == "church")
				_homes[h.n] = [key, bodies]
		if not by.has(name_): by[name_] = []
		by[name_].append([at, Color.WHITE, key])
	for name_: String in by:
		var m: Dictionary = kit.models[name_]
		var small := small_(m)
		for part: String in m.parts:
			var levels: Array = []
			var far: Array = m.far
			for l in 3:
				var id := "%s__%s__%d" % [name_, part, l]
				if not _mesh.has(id): continue
				levels.append([_mesh[id], skin(part), 0.0 if l == 0 else float(far[l - 1]), float(far[l]) if l < far.size() else 0.0, l < 2])
			Growth.scatter(self, w.ground, by[name_], levels, 64.0 if small else 32.0, _slots)
	_wires(w.data.built)
	_beyond(w.data.get("beyond", []))
	return self


static func small_(m: Dictionary) -> bool: return m.role in ["fence", "pole", "small"]


static func cell_of(at: Transform3D) -> Vector2i: return Vector2i(floori(at.origin.x / 4.0), floori(at.origin.z / 4.0))


## The wires from pole to pole, in the order in which the list has the poles.
func _wires(built: Array) -> void:
	var last := {}
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var many := 0
	for q: Array in built:
		if kit.models[q[0]].role != "pole": continue
		var at := Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * float(q[4])), Vector3(q[1], world.ground.height(q[1], q[2]) + float(q[5]), q[2]))
		var ends: Array = kit.models[q[0]].get("wires", []).map(func(e: Array) -> Vector3: return at * Vector3(e[0], e[1], e[2]))
		var before: Array = last.get(q[0], [])
		if before.size() == ends.size() and not ends.is_empty() and (before[0] as Vector3).distance_to(ends[0]) < 75.0:
			for i in ends.size():
				var a: Vector3 = before[i]
				var b: Vector3 = ends[i]
				var sag := a.distance_to(b) * 0.011 * (1.0 + 0.12 * sin(i * 2.3 + q[1]))
				for k in 8:
					many += 1
					var pts: Array[Vector3] = []
					for t: float in [k / 8.0, (k + 1) / 8.0]: pts.append(a.lerp(b, t) - Vector3.UP * sag * 4.0 * t * (1.0 - t))
					var way := (pts[1] - pts[0]).normalized()
					# the shader opens it to the width of a wire, or of a hair of the picture (shaders/wire.gdshader)
					for c: Array in [[0, -1.0], [1, -1.0], [0, 1.0], [0, 1.0], [1, -1.0], [1, 1.0]]:
						tool.set_normal(way)
						tool.set_uv(Vector2(c[1], 0))
						tool.add_vertex(pts[c[0]])
		last[q[0]] = ends
	if many == 0: return
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/wire.gdshader")
	var o := MeshInstance3D.new()
	o.mesh = tool.commit()
	o.material_override = m
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)


## The farms of the far land, of the simplest kind. list: [model, x, y, z, turn]
func _beyond(list: Array) -> void:
	var by := {}
	for q: Array in list:
		if not by.has(q[0]): by[q[0]] = []
		by[q[0]].append([Transform3D(Basis(Vector3.UP, q[4]), Vector3(q[1], q[2], q[3])), Color.WHITE, 0])
	for name_: String in by:
		for part: String in kit.models[name_].parts:
			var id := "%s__%s__2" % [name_, part]
			if _mesh.has(id): Growth.scatter(self, world.ground, by[name_], [[_mesh[id], skin(part), 0.0, 0.0, false]], 1024.0)


func skin(part: String) -> StandardMaterial3D:
	if _skin.has(part): return _skin[part]
	var k: Dictionary = kit.materials[part]
	var m := StandardMaterial3D.new()
	var t: String = DIR + String(k.tex)
	m.albedo_texture = Gfx.tex(t + "_c.png")
	m.normal_enabled = true
	m.normal_texture = Gfx.tex(t + "_n.png")
	m.normal_scale = k.get("normal", 1.0)
	m.roughness_texture = Gfx.tex(t + "_arm.png")
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.ao_enabled = true
	m.ao_texture = Gfx.tex(t + "_arm.png")
	m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness = k.get("rough", 1.0)
	var c: Array = k.get("tint", [1, 1, 1])
	m.albedo_color = Color(c[0], c[1], c[2])
	m.uv1_scale = Vector3.ONE / float(k.get("size", 1.0))
	m.vertex_color_use_as_albedo = true
	m.metallic_specular = 0.3
	if k.get("two_sided", false): m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if k.get("alpha", false):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.4
	_skin[part] = m
	return m


## A house that is hit is drawn by Havoc from then on, piece by piece.
func hide_house(n: int) -> void:
	for s: Array in _slots[_homes[n][0]]: s[0].set_instance_transform(s[1], Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -100, 0)))


## Its walls do not hold a tank any more, only the stove does.
func open_house(h: Scenery.House) -> void:
	for b: Node in _homes[h.n][1]: b.queue_free()
	_homes[h.n][1] = []
	for q: Vector2 in h.stoves: wall(h.at * Transform3D(Basis(), Vector3(q.x, Scenery.STOVE.y + 0.4, q.y)), Scenery.STOVE)


func meshes() -> Dictionary: return _mesh


## A box for the tanks to run into.
func wall(at: Transform3D, half: Vector3) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.collision_layer = 4
	b.collision_mask = 0
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = half * 2.0
	c.shape = s
	b.add_child(c)
	b.transform = at
	add_child(b)
	return b


## A tank goes through a fence or over a cart, a kennel, a stack of wood: what is under it lies down. How many.
func crush(at: Transform3D, half: Vector2, ahead := 1.0) -> int:
	var n := 0
	var inv := at.affine_inverse()
	var c := cell_of(at)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for f: Array in _fence.get(c + Vector2i(dx, dz), []):
				if not f[2]: continue
				var t: Transform3D = f[1]
				var hit := false
				for s: float in [-1.0, -0.5, 0.0, 0.5, 1.0]:
					var q: Vector3 = inv * (t * Vector3(s * float(f[3]), 0.4, 0))
					if absf(q.x) < half.x + 0.05 and absf(q.z) < half.y + 0.1: hit = true
				if not hit: continue
				f[2] = false
				n += 1
				# flat on the ground, the way the tank goes, a little askew
				var way := (at.basis.z * ahead).normalized()
				var fall := Basis(t.basis.x, way * t.basis.y.length() * 0.96 + Vector3.UP * 0.06, Vector3.UP * t.basis.z.length() * 0.6).rotated(Vector3.UP, randf_range(-0.12, 0.12))
				# what is no fence is pressed into a heap of boards where it stood
				if not f[4]: fall = t.basis * Basis(Vector3(1.12, 0, 0), Vector3(randf_range(-0.2, 0.2), randf_range(0.1, 0.2), randf_range(-0.2, 0.2)), Vector3(0, 0, 1.12))
				for s: Array in _slots[f[0]]: s[0].set_instance_transform(s[1], Transform3D(fall, t.origin + Vector3.UP * 0.05 - s[2]))
	return n
