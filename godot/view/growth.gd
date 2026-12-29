class_name Growth extends Node3D
## Trees and bushes: where each stands, how it is drawn near and far, how it goes over when a
## tank drives into it, and how much of it lies between an eye and what the eye looks for.

const DIR := "res://assets/flora/"

var ground: Ground
var scenery: Scenery
var kit := {}               ## kind -> its line of kit.json
var _mesh := {}
var _leaf := {}
var _bark := {}
var _card := {}
var _slots := {}            ## key -> [[MultiMesh, index, middle], ...]
var _look := {}             ## tree key -> {kind, v, at, c}
var _falling: Array = []
var _bending: Array = []    ## bushes going down under a tank: [bush, way, 0..1]
var _keys := 0              ## keys of the bushes run below zero
var _bushes := {}           ## 4 m cell -> [bush, ...]
var _groups := {}


func setup(g: Ground, s: Scenery) -> Growth:
	ground = g
	scenery = s
	kit = JSON.parse_string(FileAccess.get_file_as_string(DIR + "kit.json"))
	var n: Node = (load(DIR + "flora.glb") as PackedScene).instantiate()
	for c: Node in n.find_children("*", "MeshInstance3D", true, false): _mesh[String(c.name)] = (c as MeshInstance3D).mesh
	n.free()
	return self


func meshes() -> Dictionary: return _mesh


func leaf(kind: String) -> ShaderMaterial:
	if not _leaf.has(kind):
		var k: Dictionary = kit[kind]
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/%s.gdshader" % {"weed": "crop", "crop": "crop", "stand": "stand"}.get(k["class"], "leaf"))
		m.set_shader_parameter("colour", load(DIR + String(k.leaf) + "_c.png"))
		m.set_shader_parameter("relief", load(DIR + String(k.leaf) + "_n.png"))
		m.set_shader_parameter("tint", Spec.v3(k.tint))
		if k["class"] in ["weed", "crop"]:
			m.set_shader_parameter("high", float(k.high))
			m.set_shader_parameter("stiff", float(k.get("stiff", 0.6)))
		_leaf[kind] = m
	return _leaf[kind]


func bark(kind: String) -> ShaderMaterial:
	if not _bark.has(kind):
		var k: Dictionary = kit[kind]
		var name_: String = k.get("bark", "bark")
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/bark.gdshader")
		m.set_shader_parameter("colour", load(DIR + name_ + "_c.png"))
		m.set_shader_parameter("relief", load(DIR + name_ + "_n.png"))
		var young: String = k.get("bark_young", "")
		if young != "":
			m.set_shader_parameter("two", true)
			m.set_shader_parameter("young", load(DIR + young + "_c.png"))
			m.set_shader_parameter("young_relief", load(DIR + young + "_n.png"))
		if k.has("twig"): m.set_shader_parameter("twig", Color(k.twig[0], k.twig[1], k.twig[2]))
		_bark[kind] = m
	return _bark[kind]


## The tree as a picture, for far off.
func card(kind: String) -> ShaderMaterial:
	if not _card.has(kind):
		var k: Dictionary = kit[kind]
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/card.gdshader")
		m.set_shader_parameter("many", float(k.many))
		m.set_shader_parameter("colour", load(DIR + String(k.card) + "_c.png"))
		m.set_shader_parameter("relief", load(DIR + String(k.card) + "_n.png"))
		m.set_shader_parameter("tint", Spec.v3(k.tint))
		_card[kind] = m
	return _card[kind]


## A list of [x, z, height, turn] of one kind.
func plant(kind: String, list: Array, rng: RandomNumberGenerator) -> void:
	var k: Dictionary = kit[kind]
	for q: Array in list:
		var x: float = q[0]
		var z: float = q[1]
		var tall: float = q[2]
		var s := tall / float(k.high)
		var v := rng.randi() % int(k.many)
		var b := Basis(Vector3.UP, q[3]).scaled(Vector3(s * rng.randf_range(0.9, 1.12), s, s * rng.randf_range(0.9, 1.12)))
		var g := rng.randf_range(0.84, 1.12)
		var c := Color(g * rng.randf_range(0.93, 1.10), g, g * rng.randf_range(0.86, 1.04))
		var foot := Vector3(x, ground.height(x, z), z)
		var at := Transform3D(b, foot - Vector3(0, 0.05, 0))
		var key := 0
		if String(k["class"]) == "tree":
			key = scenery.add_tree(foot, float(k.stem) * s / 0.35, tall, 30.0 + 3.0 * tall, float(k.hides))
			scenery.find_tree(key).egg = Spec.v3(k.egg)
			_look[key] = {"kind": kind, "v": v, "at": at, "c": c}
		elif not k["class"] in ["weed", "crop"]:         # weeds and what grows on the beds bow to the wheel by themselves (crop.gdshader)
			_keys -= 1
			key = _keys
			var cell := Vector2i(floori(x / 4.0), floori(z / 4.0))
			if not _bushes.has(cell): _bushes[cell] = []
			_bushes[cell].append({"key": key, "at": at, "h": tall, "r": float(k.get("wide", 1.9)) * s, "dense": float(k.hides), "up": true})
		if key: _slots[key] = []
		var name_ := "%s_%d" % [kind, v]
		if not _groups.has(name_): _groups[name_] = [kind, []]
		_groups[name_][1].append([at, c, key])


## Everything planted so far is handed over to be drawn.
func root_all() -> void:
	for name_: String in _groups:
		var kind: String = _groups[name_][0]
		var k: Dictionary = kit[kind]
		var far: Array = k.far
		var levels: Array = []
		var from := 0.0
		for l in 3:
			var to: float = far[l] + (20.0 if String(k["class"]) != "tree" else 0.0) if l < far.size() else 0.0          # the squares are 64 m wide: what is low must not turn coarse at one's feet
			var shade: bool = l < 2 or k.get("shade", false)
			if _mesh.has("%s_leaf_%d" % [name_, l]): levels.append([_mesh["%s_leaf_%d" % [name_, l]], leaf(kind), from, to, shade])
			if _mesh.has("%s_bark_%d" % [name_, l]): levels.append([_mesh["%s_bark_%d" % [name_, l]], bark(kind), from, to, l == 0])
			from = to
			if to == 0.0: break
		if _mesh.has(name_ + "_card_3") and from > 0.0: levels.append([_mesh[name_ + "_card_3"], card(kind), from, 0.0, true])
		scatter(self, ground, _groups[name_][1], levels, 64.0, _slots)
	_groups.clear()


## Many copies of a mesh, cut into cells, so far ones may be drawn simpler.
## list: [[Transform3D, Color, key]]; levels: [[mesh, material, from, to, shadow]]
static func scatter(to: Node3D, ground_: Ground, list: Array, levels: Array, cell := 64.0, slots := {}) -> void:
	var cells := {}
	for e: Array in list:
		var k := Vector2i(floori(e[0].origin.x / cell), floori(e[0].origin.z / cell))
		if not cells.has(k): cells[k] = []
		cells[k].append(e)
	for k: Vector2i in cells:
		var mid := Vector3((k.x + 0.5) * cell, 0, (k.y + 0.5) * cell)
		mid.y = ground_.height(mid.x, mid.z)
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
				if e[2] and slots.has(e[2]): slots[e[2]].append([mm, i, mid])
			var o := MultiMeshInstance3D.new()
			o.multimesh = mm
			o.material_override = l[1]
			o.position = mid
			o.visibility_range_begin = l[2]
			o.visibility_range_end = l[3]
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if l[4] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			to.add_child(o)


## The woods beyond the map: those within `near` metres of its middle like the trees on it, the rest as single crowns
## drawn as pictures and as whole pieces of wood.
## list: [x, y, z, height, kind]; stands: [x, y, z, kind, variant, turn, slope along its own x, along its own z]
func horizon(list: Array, stands: Array, rng: RandomNumberGenerator, near := 0.0) -> void:
	var by := {}
	for q: Array in list:
		var kind: String = q[4]
		var name_ := "%s_%d" % [kind, rng.randi() % int(kit[kind].many)]
		var s := float(q[3]) / float(kit[kind].high)
		var to := _groups if maxf(absf(q[0]), absf(q[2])) < near else by
		if not to.has(name_): to[name_] = [kind, []]
		var g := rng.randf_range(0.82, 1.05)
		to[name_][1].append([Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), Vector3(q[0], q[1], q[2])), Color(g, g, g), 0])
	for name_: String in by: scatter(self, ground, by[name_][1], [[_mesh[name_ + "_card_3"], card(by[name_][0]), 0.0, 0.0, false]], 1024.0)
	by.clear()
	for q: Array in stands:
		var name_ := "%s_%d" % [q[3], q[4]]
		if not by.has(name_): by[name_] = [q[3], []]
		var b := Basis(Vector3.UP, q[5])
		by[name_][1].append([Transform3D(Basis(b.x + Vector3.UP * float(q[6]), b.y, b.z + Vector3.UP * float(q[7])), Vector3(q[0], q[1], q[2])), Color.WHITE, 0])
	for name_: String in by:
		var far: float = kit[by[name_][0]].far[0]
		scatter(self, ground, by[name_][1], [[_mesh[name_ + "_leaf_0"], leaf(by[name_][0]), 0.0, far, false], [_mesh[name_ + "_leaf_1"], leaf(by[name_][0]), far, 0.0, false]], 512.0)


# ---- what gives way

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


func _topple(key: int, push: Vector3) -> void:
	if not _slots.has(key): return
	for s: Array in _slots[key]: s[0].set_instance_transform(s[1], Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -100, 0)))
	var q: Dictionary = _look[key]
	var n := Node3D.new()
	var name_ := "%s_%d" % [q.kind, q.v]
	for part: Array in [["_leaf_0", leaf(q.kind)], ["_bark_0", bark(q.kind)]]:
		if not _mesh.has(name_ + part[0]): continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _mesh[name_ + part[0]]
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


## Is this point in the leaves of a bush?
func hedge_at(p: Vector3) -> bool:
	for b: Dictionary in _bushes.get(Vector2i(floori(p.x / 4.0), floori(p.z / 4.0)), []):
		if b.up and Vector2(p.x - b.at.origin.x, p.z - b.at.origin.z).length() < float(b.r) * 1.15 and p.y < b.at.origin.y + float(b.h) * 0.95: return true
	return false


## How thick the bushes stand between two points: metres of them, each by how much a metre of its kind hides. What grows within `free` metres of the
## eye does not count: a crew parts the twigs in front of its glass.
func hedged(a: Vector3, b: Vector3, free := 5.0) -> float:
	var flat := Vector2(b.x - a.x, b.z - a.z)
	var far := flat.length()
	if far < 1.0: return 0.0
	var n := flat / far
	var got := 0.0
	var done := {}
	for i in int(far / 3.0) + 1:
		var p := a.lerp(b, minf(1.0, i * 3.0 / far))
		var c := Vector2i(floori(p.x / 4.0), floori(p.z / 4.0))
		for dx in range(-1, 2):
			for dz in range(-1, 2):
				var k := c + Vector2i(dx, dz)
				if done.has(k): continue
				done[k] = true
				for q: Dictionary in _bushes.get(k, []):
					if not q.up: continue
					var o := Vector2(q.at.origin.x - a.x, q.at.origin.z - a.z)
					var along := o.dot(n)
					if along < free or along > far: continue
					var off := absf(o.dot(Vector2(n.y, -n.x)))
					var r: float = q.r
					if off >= r: continue
					# the coarser clumps drawn far off stand higher than the near ones
					var tall := 1.0 if along < 60.0 else 1.15 if along < 220.0 else 1.3
					if lerpf(a.y, b.y, along / far) > q.at.origin.y + float(q.h) * tall: continue
					got += 2.0 * sqrt(r * r - off * off) * float(q.dense)
	return got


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
