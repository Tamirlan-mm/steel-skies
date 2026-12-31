class_name Growth extends Node3D
## Trees and bushes: where each stands, how it is drawn near and far, how it goes over when a
## tank drives into it, and how much of it lies between an eye and what the eye looks for.

const DIR := "res://assets/flora/"

signal broke(at: Vector3, thick: float)                    ## a stem has given way there
signal landed(at: Vector3, tall: float, way: Vector3)      ## a crown has struck the ground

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
var _jolted := {}           ## tree key -> [axis, how far, s since]
var _stumps := {}           ## tree key -> its node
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
		m.shader = Gfx.crop() if k["class"] in ["weed", "crop"] else load("res://shaders/%s.gdshader" % ("stand" if k["class"] == "stand" else "leaf"))
		m.set_shader_parameter("colour", Gfx.tex(DIR + String(k.leaf) + "_c.png"))
		m.set_shader_parameter("relief", Gfx.tex(DIR + String(k.leaf) + "_n.png"))
		m.set_shader_parameter("tint", Spec.v3(k.tint))
		if k["class"] in ["weed", "crop"]:
			m.set_shader_parameter("high", float(k.high))
			m.set_shader_parameter("stiff", float(k.get("stiff", 0.6)))
		_leaf[kind] = m
	return _leaf[kind]


func soften() -> void:
	for kind: String in _leaf: if kit[kind]["class"] in ["weed", "crop"] and (_leaf[kind] as ShaderMaterial).shader != Gfx.crop(): (_leaf[kind] as ShaderMaterial).shader = Gfx.crop()


func bark(kind: String) -> ShaderMaterial:
	if not _bark.has(kind):
		var k: Dictionary = kit[kind]
		var name_: String = k.get("bark", "bark")
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/bark.gdshader")
		m.set_shader_parameter("colour", Gfx.tex(DIR + name_ + "_c.png"))
		m.set_shader_parameter("relief", Gfx.tex(DIR + name_ + "_n.png"))
		var young: String = k.get("bark_young", "")
		if young != "":
			m.set_shader_parameter("two", true)
			m.set_shader_parameter("young", Gfx.tex(DIR + young + "_c.png"))
			m.set_shader_parameter("young_relief", Gfx.tex(DIR + young + "_n.png"))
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
		m.set_shader_parameter("colour", Gfx.tex(DIR + String(k.card) + "_c.png"))
		m.set_shader_parameter("relief", Gfx.tex(DIR + String(k.card) + "_n.png"))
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
			key = scenery.add_tree(foot, float(k.stem) * s / 0.35, tall, 0.0, float(k.hides))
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
func root_all() -> void: root_some(0, 1)


## The same in so many parts: the kinds that fall to part `i`.
func root_some(i: int, of: int) -> void:
	var names: Array = _groups.keys()
	for n in names.size():
		if n % of != i: continue
		var name_: String = names[n]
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
		(_groups[name_] as Array)[1] = []


## A tree keeps its better shape to this share of the distance that is right for it.
func sharpen(k: float) -> void:
	if is_equal_approx(k, _keen): return
	_keen = k
	for o: Node in get_children():
		if not o.has_meta("far"): continue
		var q: Vector2 = o.get_meta("far")
		(o as GeometryInstance3D).visibility_range_begin = nearer(q.x, k)
		(o as GeometryInstance3D).visibility_range_end = nearer(q.y, k)


## The squares are 64 m wide: nothing turns coarse at one's feet.
static func nearer(far: float, k: float) -> float: return minf(far, maxf(far * k, 42.0))

var _keen := 1.0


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
			if cells[k].size() <= FEW:
				for e: Array in cells[k]:
					var one := MeshInstance3D.new()
					one.mesh = l[0]
					one.transform = e[0]
					one.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
					_reach(to, one, l)
					if l[1] is ShaderMaterial: one.set_instance_shader_parameter("single", e[1])
					if e[2] and slots.has(e[2]): slots[e[2]].append([one])
				continue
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
			o.position = mid
			_reach(to, o, l)


## So few of a kind in a cell stand there one by one: a MultiMesh of its own takes 64 KB of the card under DirectX 12,
## however small it is, and there were 28 000 of them.
const FEW := 3


static func _reach(to: Node3D, o: GeometryInstance3D, l: Array) -> void:
	o.material_override = l[1]
	o.visibility_range_begin = l[2]
	o.visibility_range_end = l[3]
	if l[2] != 0.0 or l[3] != 0.0: o.set_meta("far", Vector2(l[2], l[3]))
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if l[4] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	to.add_child(o)


## Another place for all shapes of a planted thing; `slot` as scatter() has filled it.
static func move(slot: Array, t: Transform3D) -> void:
	for s: Array in slot:
		if s.size() == 1: (s[0] as Node3D).transform = t
		else: s[0].set_instance_transform(s[1], Transform3D(t.basis, t.origin - s[2]))


static func away(slot: Array) -> void: move(slot, Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -100, 0)))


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
	for f: Dictionary in scenery.felled:
		if f.high < 0.0: _uproot(f.key, f.push)
		else: _topple(f.key, f.push, f.high)
	scenery.felled.clear()
	for i in range(_falling.size() - 1, -1, -1):
		var f: Dictionary = _falling[i]
		f.v += (f.pull * 0.13 + f.pull * sin(f.a)) * dt
		f.a += f.v * dt
		if f.a > f.stop:
			f.a = f.stop
			if not f.told:
				f.told = true
				landed.emit(f.at.origin + (f.axis as Vector3).cross(Vector3.UP) * float(f.tall) * 0.6 * sin(f.stop) + Vector3.UP * float(f.tall) * 0.6 * cos(f.stop), f.tall, (f.axis as Vector3).cross(Vector3.UP))
			f.v = -f.v * 0.22 if f.v > 0.35 else 0.0
			if f.v == 0.0: _falling.remove_at(i)
		f.node.transform = Transform3D(Basis(f.axis, f.a) * f.at.basis, f.at.origin)
	for key: int in _jolted.keys():
		var j: Array = _jolted[key]
		j[2] += dt
		var at: Transform3D = _look[key].at
		var k: float = float(j[1]) * exp(-1.5 * float(j[2])) * sin(float(j[2]) * 7.0)
		if j[2] > 3.5 or not scenery.find_tree(key).up:
			_jolted.erase(key)
			k = 0.0
			if not scenery.find_tree(key).up: continue
		move(_slots[key], Transform3D(Basis(j[0], k) * at.basis, at.origin))
	for i in range(_bending.size() - 1, -1, -1):
		var f: Array = _bending[i]
		f[2] = minf(1.0, f[2] + dt / 0.45)
		var k: float = 1.0 - pow(1.0 - float(f[2]), 2.0)
		var b: Dictionary = f[0]
		var h: float = b.h
		# it goes over the way the tank goes, and spreads
		var q := Basis(b.at.basis.x * (1.0 + 0.15 * k), b.at.basis.y * lerpf(1.0, 0.16, k) + (f[1] as Vector3) * h * 0.55 * k, b.at.basis.z * (1.0 + 0.15 * k))
		move(_slots[b.key], Transform3D(q, b.at.origin))
		if f[2] >= 1.0: _bending.remove_at(i)


## A round has gone through its stem: the crown swings.
func jolt(key: int, d: Vector3, k: float) -> void:
	if not _look.has(key) or not scenery.find_tree(key).up: return
	var t := scenery.find_tree(key)
	_jolted[key] = [Vector3.UP.cross(Vector3(d.x, 0.001, d.z)).normalized(), 0.03 * k * clampf(0.2 / t.r, 0.12, 1.5), 0.0]


## A shell has burst there: the trees round it sway and lose their leaves. Those that lost any.
func blown(at: Vector3, cal: float) -> Array:
	var got: Array = []
	for t: Scenery.Stem in scenery.about(at, 12.0):
		if not t.up or not _look.has(t.key): continue
		var off := Vector2(t.pos.x - at.x, t.pos.z - at.z)
		var share := Scenery.bared(off.length(), cal)
		if share <= 0.02: continue
		got.append(t)
		jolt(t.key, Vector3(off.x, 0, off.y), 1.0 + 2.0 * share)
		var c: Color = _look[t.key].c
		c.a *= 1.0 - share
		_look[t.key].c = c
		for s: Array in _slots[t.key]:
			if s.size() == 1: (s[0] as GeometryInstance3D).set_instance_shader_parameter("single", c)
			else: s[0].set_instance_custom_data(s[1], c)
	return got


## What has been knocked down so far lies already: for one who comes into a fight that goes on.
func settle() -> void:
	set_block_signals(true)
	_process(0.0)
	for f: Dictionary in _falling: f.node.transform = Transform3D(Basis(f.axis, f.stop) * f.at.basis, f.at.origin)
	_falling.clear()
	set_block_signals(false)


func _topple(key: int, push: Vector3, high := 0.0) -> void:
	if not _slots.has(key): return
	_jolted.erase(key)
	away(_slots[key])
	var q: Dictionary = _look[key]
	var at: Transform3D = q.at
	if push.length() < 0.1: push = Vector3.FORWARD
	var tall := scenery.find_tree(key).h - high
	var pull := 2.6
	var hinge := Vector3.ZERO
	var n := Node3D.new()
	add_child(n)
	if high <= 0.0: _draw_tree(n, q, Vector2(-1000, 1000), Vector3.ZERO)
	else:
		var y := high / at.basis.y.length()
		var ring := _ring("%s_%d" % [q.kind, q.v], y)
		hinge = Vector3(ring.x, y, ring.y)
		_draw_tree(n, q, Vector2(y, 1000), hinge)
		var foot := Node3D.new()
		add_child(foot)
		foot.transform = at
		_draw_tree(foot, q, Vector2(-1000, y), Vector3.ZERO)
		_stumps[key] = foot
		# what stays standing has a tall splinter on the side the tree goes over to: it tore off there last
		var rng := RandomNumberGenerator.new()
		rng.seed = key
		var far := (at.basis.inverse() * push).normalized()
		for e: Array in [[foot, hinge, 1.0, 3.4], [n, Vector3.ZERO, -1.0, 2.6]]:
			var s := Timber.Soup.new()
			Timber.torn(s, (e[1] as Vector3) + far * ring.z * 0.05, Vector3.UP * float(e[2]), ring.z * 0.96, ring.z * float(e[3]), rng)
			var o := MeshInstance3D.new()
			o.mesh = Timber.mesh_of(s, PackedFloat32Array())
			o.material_override = torn_wood()
			(e[0] as Node3D).add_child(o)
			o.position = Vector3.ZERO
		pull = clampf(1.5 * 9.8 / maxf(tall, 2.0), 0.7, 3.0)
		broke.emit(at * hinge, ring.z * at.basis.x.length())
	n.transform = Transform3D(at.basis, at * hinge)
	# its top comes to the ground, which may lie lower than the break
	var tip := at.origin + push * tall * 0.8
	var drop := (at * hinge).y - ground.height(tip.x, tip.z)
	var stop := deg_to_rad(84.0) + (asin(clampf(drop / maxf(1.0, tall * 0.85), -0.35, 0.95)) if high > 0.0 else 0.0)
	_falling.append({"node": n, "at": n.transform, "axis": Vector3.UP.cross(push).normalized(), "a": 0.02, "v": 0.1 if high <= 0.0 else 0.16, "stop": stop, "pull": pull, "tall": tall, "told": false})


## A tank goes over what was left standing.
func _uproot(key: int, push: Vector3) -> void:
	var n: Node3D = _stumps.get(key)
	if n == null: return
	_stumps.erase(key)
	_falling.append({"node": n, "at": n.transform, "axis": Vector3.UP.cross(push if push.length() > 0.1 else Vector3.FORWARD).normalized(), "a": 0.05, "v": 0.6, "stop": deg_to_rad(86.0), "pull": 4.0, "tall": 1.0, "told": true})


## A broken tree, for as long as nobody can see it (Havoc.rehearse).
func rehearse(to: Havoc, at: Vector3) -> void:
	for key: int in _look:
		var n := Node3D.new()
		to.add_child(n)
		n.global_position = at
		_draw_tree(n, _look[key], Vector2(1.0, 1.4), Vector3.ZERO)
		to.after(1.0, n.queue_free)
		return


## A tree by itself, or that part of it between two heights of its model.
func _draw_tree(n: Node3D, q: Dictionary, keep: Vector2, off: Vector3) -> void:
	var name_ := "%s_%d" % [q.kind, q.v]
	var whole := keep.x < -999.0 and keep.y > 999.0
	for part: Array in [["_leaf_0", leaf(q.kind), "leaf_piece"], ["_bark_0", bark(q.kind), "bark_piece"]]:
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
		var m: ShaderMaterial = part[1]
		if not whole:
			m = m.duplicate()
			m.shader = load("res://shaders/%s.gdshader" % part[2])
			m.set_shader_parameter("keep", keep)
		o.material_override = m
		n.add_child(o)
		o.position = -off


## Where the stem of a model is at that height: its middle, and how thick it is there. Read off its own bark.
func _ring(name_: String, y: float) -> Vector3:
	var id := name_ + "_bark_0"
	if not _stem_of.has(id): _stem_of[id] = (_mesh[id] as Mesh).surface_get_arrays(0) if _mesh.has(id) else []
	var a: Array = _stem_of[id]
	var r0 := float(kit[name_.substr(0, name_.rfind("_"))].stem)
	if a.is_empty(): return Vector3(0, 0, r0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	# up along the stem ring by ring, for it leans and bends; what looks at the middle from too far is a branch
	var mid := Vector2.ZERO
	var r := r0
	for step in range(1, 9):
		var h := y * step / 8.0
		var sum := Vector2.ZERO
		var far := 0.0
		var many := 0
		for i in v.size():
			if absf(v[i].y - h) > maxf(0.25, y * 0.09) or absf(n[i].y) > 0.6: continue
			var p := Vector2(v[i].x, v[i].z)
			if p.distance_to(mid) > r * 1.45: continue
			sum += p
			far += p.distance_to(mid)
			many += 1
		if many < 5: continue
		mid = sum / many
		r = clampf(far / many, r * 0.72, r * 1.05)
	return Vector3(mid.x, mid.y, r)


var _stem_of := {}
static var _torn: ShaderMaterial


## Fresh broken wood.
static func torn_wood() -> ShaderMaterial:
	if _torn == null:
		_torn = ShaderMaterial.new()
		_torn.shader = load("res://shaders/torn.gdshader")
	return _torn


## Is this point in the leaves of a bush?
func hedge_at(p: Vector3) -> bool:
	for b: Dictionary in _bushes.get(Vector2i(floori(p.x / 4.0), floori(p.z / 4.0)), []):
		if b.up and Vector2(p.x - b.at.origin.x, p.z - b.at.origin.z).length() < float(b.r) * 1.15 and p.y < b.at.origin.y + float(b.h) * 0.95: return true
	return false


## How thick the bushes stand between two points: metres of them, each by how much a metre of its kind hides. What grows within `free` metres of the
## eye does not count: a crew parts the twigs in front of its glass.
func hedged(a: Vector3, b: Vector3, free := 5.0) -> float:
	return through(along(a, b), a, b, free)


## All that stands within some eight metres of the line between them.
func along(a: Vector3, b: Vector3) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var p := Vector2(a.x, a.z) / 4.0
	var d := Vector2(b.x, b.z) / 4.0 - p
	var over := absf(d.x) >= absf(d.y)           # walks along x, and looks two squares to either side
	if not over:
		p = Vector2(p.y, p.x)
		d = Vector2(d.y, d.x)
	if d.x < 0.0:
		p += d
		d = -d
	var slope := d.y / maxf(d.x, 0.001)
	for i in range(floori(p.x) - 1, floori(p.x + d.x) + 2):
		var at := floori(p.y + slope * clampf(i + 0.5 - p.x, 0.0, d.x))
		for j in range(at - 2, at + 3):
			var k := Vector2i(i, j) if over else Vector2i(j, i)
			if _bushes.has(k): out.append_array(_bushes[k])
	return out


## How much of `list` is on the way from a to b.
func through(list: Array[Dictionary], a: Vector3, b: Vector3, free := 5.0) -> float:
	var flat := Vector2(b.x - a.x, b.z - a.z)
	var far := flat.length()
	if far < 1.0: return 0.0
	var n := flat / far
	var got := 0.0
	for q: Dictionary in list:
		if not q.up: continue
		var o := Vector2(q.at.origin.x - a.x, q.at.origin.z - a.z)
		var on := o.dot(n)
		if on < free or on > far: continue
		var off := absf(o.dot(Vector2(n.y, -n.x)))
		var r: float = q.r
		if off >= r: continue
		# the coarser clumps drawn far off stand higher than the near ones
		var tall := 1.0 if on < 60.0 else 1.08 if on < 220.0 else 1.15
		if lerpf(a.y, b.y, on / far) > q.at.origin.y + float(q.h) * tall: continue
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
