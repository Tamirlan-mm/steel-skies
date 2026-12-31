class_name Carpet extends Node3D
## Field crops round the eye: tiles of tufts in three rings, each tile only with what the map says grows there.
## The shader (crop.gdshader) sets every tuft on the ground and hides those outside their field.

const RINGS := [[6.0, 5, 26.0, 0.0], [20.0, 5, 86.0, 24.0], [64.0, 4, 215.0, 80.0]]     # tile, tiles each way, reach, from
## Beyond the last ring a field is only a colour on the ground, and through the glass a tank would stand there on it as on
## a table. So the corn grows round every tank that is far off, too: as thick as in the middle ring.
const AFAR := [8.0, 2, 1e6, 206.0]
const ROUND := 13.0       ## m round such a tank
const MOST := 8           ## of them, the nearest
var ground: Ground
var kit := {}
var mesh := {}
var fields := {}          ## number of the ground's kind -> name in the kit
var _cells := PackedInt32Array()   ## which kinds of ground there are in every square of 8 m: a bit to each
var _n := 0
var _half := 0.0
var _mm := {}
var _mat := {}
var _tiles: Array = []    ## per ring: {Vector2i: [nodes]}
var _at: Array = []
var thick := 1.0          ## quality
var _far := {}            ## Vector2i -> nodes, round the tanks afar
var _far_t := 0


## cells: a mask of kinds for every 8 m of the map, row by row (tools/map/settle.py); half: from its middle to its edge
func setup(kit_: Dictionary, mesh_: Dictionary, cells: PackedInt32Array, half: float) -> Carpet:
	kit = kit_
	mesh = mesh_
	_half = half
	_cells = cells
	_n = roundi(sqrt(cells.size()))
	for k: String in kit:
		if kit[k].has("field"): 
			if not fields.has(int(kit[k].field)): fields[int(kit[k].field)] = []
			fields[int(kit[k].field)].append(k)
	for r in RINGS.size():
		_tiles.append({})
		_at.append(Vector2i(1 << 20, 0))
	return self


## Sown anew, thinner or thicker. What is thinner is as much wider: who stands in it is hidden as well as before.
func thicken(k: float) -> void:
	if is_equal_approx(k, thick): return
	thick = k
	for all: Dictionary in _tiles + [_far]:
		for list: Array in all.values(): for o: Node in list: o.queue_free()
		all.clear()
	_mm.clear()
	_mat.clear()
	for r in RINGS.size(): _at[r] = Vector2i(1 << 20, 0)
	_far_t = 0


func material(kind: String, ring: int) -> ShaderMaterial:
	var key := "%s %d" % [kind, ring]
	if not _mat.has(key):
		var k: Dictionary = kit[kind]
		var m := ShaderMaterial.new()
		m.shader = Gfx.crop()
		m.set_shader_parameter("colour", Gfx.tex("res://assets/flora/%s_c.png" % k.leaf))
		m.set_shader_parameter("relief", Gfx.tex("res://assets/flora/%s_n.png" % k.leaf))
		m.set_shader_parameter("tint", Vector3(k.tint[0], k.tint[1], k.tint[2]))
		m.set_shader_parameter("field", int(k.field))
		m.set_shader_parameter("mean", Spec.v3(k.mean))
		m.set_shader_parameter("high", float(k.high))
		m.set_shader_parameter("stiff", float(k.stiff))
		m.set_shader_parameter("row", float(k.get("row", 0.0)))
		m.set_shader_parameter("lodge", float(k.get("lodge", 0.0)))
		# two crops on one kind of ground (oats, barley) share its fields among them by the fields' own numbers
		var list: Array = fields[int(k.field)]
		m.set_shader_parameter("share", Vector2(float(list.find(kind)) / list.size(), float(list.find(kind) + 1) / list.size() + (0.01 if list[-1] == kind else 0.0)))
		var g: Array = AFAR if ring == 3 else RINGS[ring]
		m.set_shader_parameter("broad", 1.0 / thick)
		m.set_shader_parameter("reach", g[2])
		m.set_shader_parameter("fade_in", g[3])
		_mat[key] = m
	return _mat[key]


func soften() -> void: for m: ShaderMaterial in _mat.values(): if m.shader != Gfx.crop(): m.shader = Gfx.crop()


func tufts(kind: String, ring: int, v: int, level: int) -> MultiMesh:
	var key := "%s %d %d %d" % [kind, ring, v, level]
	if not _mm.has(key):
		var k: Dictionary = kit[kind]
		var side: float = AFAR[0] if ring == 3 else RINGS[ring][0]
		var share: float = 1.0 / int(k.many) if ring == 0 else 1.0
		var n := int(float(k.per_m2[mini(ring, 1) if ring == 3 else ring]) * side * side * thick * share)
		var rng := RandomNumberGenerator.new()
		rng.seed = hash("%s %d %d" % [kind, ring, v])
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh["%s_%d_leaf_%d" % [kind, v, level]]
		mm.instance_count = n
		var per := ceili(sqrt(float(n)))
		for i in n: mm.set_instance_transform(i, Transform3D(Basis(), Vector3((i % per + rng.randf()) / per * side, 0, (i / per + rng.randf()) / per * side)))
		_mm[key] = mm
	return _mm[key]


func follow(eye: Vector3) -> void:
	for r in RINGS.size():
		var side: float = RINGS[r][0]
		var c := Vector2i(floori(eye.x / side), floori(eye.z / side))
		if c == _at[r]: continue
		_at[r] = c
		var want := {}
		var n: int = RINGS[r][1]
		for j in range(-n, n + 1):
			for i in range(-n, n + 1):
				var mid := Vector2((c.x + i + 0.5) * side, (c.y + j + 0.5) * side)
				var off := mid - Vector2(eye.x, eye.z)
				if off.length() - side * 1.42 > float(RINGS[r][2]) * 1.1 or off.length() + side * 1.42 < float(RINGS[r][3]) * 0.9: continue
				want[Vector2i(c.x + i, c.y + j)] = true
		for k: Vector2i in _tiles[r].keys():
			if not want.has(k):
				for o: Node in _tiles[r][k]: o.queue_free()
				_tiles[r].erase(k)
		for k: Vector2i in want:
			if _tiles[r].has(k): continue
			var got: Array = []
			var mask := _grows(k, side)
			for f: int in fields:
				if not (mask >> f) & 1: continue
				for kind: String in fields[f]:
					var many := int(kit[kind].many)
					var y := ground.height((k.x + 0.5) * side, (k.y + 0.5) * side)
					for v: int in (range(many) if r == 0 else [posmod(k.x * 7 + k.y * 13, many)]):
						for part: int in (2 if r == 0 else 1):        # near by the shadow is thrown by the light middle picture
							var o := MultiMeshInstance3D.new()
							o.multimesh = tufts(kind, r, v, 1 if part == 1 else r)
							o.material_override = material(kind, r)
							o.position = Vector3(k.x * side, 0, k.y * side)
							o.custom_aabb = AABB(Vector3(-1, y - 14.0, -1), Vector3(side + 2.0, 30.0, side + 2.0))
							o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if part == 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
							add_child(o)
							got.append(o)
			_tiles[r][k] = got


func _grows(k: Vector2i, side: float) -> int:
	var mask := 0
	for y in range(maxi(0, floori((k.y * side + _half) / 8.0)), mini(_n, ceili(((k.y + 1) * side + _half) / 8.0))):
		for x in range(maxi(0, floori((k.x * side + _half) / 8.0)), mini(_n, ceili(((k.x + 1) * side + _half) / 8.0))): mask |= _cells[y * _n + x]
	return mask


## The corn round the tanks that stand beyond the rings. `at`: where they are.
func afar(eye: Vector3, at: Array) -> void:
	_far_t -= 1
	if _far_t > 0: return
	_far_t = 12          # frames: nobody gets far in that time
	var flat := Vector2(eye.x, eye.z)
	var list: Array = at.map(func(p: Vector3) -> Vector2: return Vector2(p.x, p.z)).filter(func(p: Vector2) -> bool: return p.distance_to(flat) > float(AFAR[3]) - 20.0)
	list.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_to(flat) < b.distance_to(flat))
	var side: float = AFAR[0]
	var want := {}
	for p: Vector2 in list.slice(0, MOST):
		var n := int(AFAR[1])
		var c := Vector2i(floori(p.x / side), floori(p.y / side))
		for j in range(-n, n + 1):
			for i in range(-n, n + 1):
				var k := c + Vector2i(i, j)
				if ((Vector2(k) + Vector2(0.5, 0.5)) * side).distance_to(p) < ROUND + side * 0.5: want[k] = true
	for k: Vector2i in _far.keys():
		if want.has(k): continue
		for o: Node in _far[k]: o.queue_free()
		_far.erase(k)
	for k: Vector2i in want:
		if _far.has(k): continue
		var got: Array = []
		var mask := _grows(k, side)
		for f: int in fields:
			if not (mask >> f) & 1: continue
			for kind: String in fields[f]:
				var o := MultiMeshInstance3D.new()
				o.multimesh = tufts(kind, 3, posmod(k.x * 7 + k.y * 13, int(kit[kind].many)), 1)
				o.material_override = material(kind, 3)
				var y := ground.height((k.x + 0.5) * side, (k.y + 0.5) * side)
				o.position = Vector3(k.x * side, 0, k.y * side)
				o.custom_aabb = AABB(Vector3(-1, y - 6.0, -1), Vector3(side + 2.0, 12.0, side + 2.0))
				o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(o)
				got.append(o)
		_far[k] = got
