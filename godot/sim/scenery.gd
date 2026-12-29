class_name Scenery extends RefCounted
## Houses, rocks, fences and trees as things a round can strike (scenery.js).
## Stone stops a round dead; a tree or a wooden wall is chipped and lets a solid one through.

const CELL := 32.0
const ROW := 4096       ## cells in a row of the grid's keys: far more than any map has

class Solid:
	var key: int
	var at: Transform3D   ## its own frame; `half` is measured in it
	var inv: Transform3D
	var half: Vector3
	var rock: bool
	var hp: float
	var up := true

class Stem:
	var key: int
	var pos: Vector3      ## foot
	var r: float          ## stem radius
	var h: float
	var crown: float      ## radius of the crown a round may clip
	var egg := Vector3(0.27, 0.39, 0.62)  ## the leaves as an egg: half its width, half its height and its middle, in shares of h
	var dense := 0.28     ## how much of what lies behind it a metre of its leaves hides (depth)
	var hp: float
	var up := true

var solids: Array = []
var trees: Array = []
var felled: Array = []      ## keys knocked down since the last look
var _walls := {}          ## cell -> keys of what stands there
var _woods := {}
var _solid := {}          ## key -> Solid
var _stem_of := {}        ## key -> Stem
var _next := 1


func add_solid(at: Transform3D, half: Vector3, rock := false, hp := INF) -> int:
	var s := Solid.new()
	s.key = _next
	_next += 1
	s.at = at
	s.inv = at.affine_inverse()
	s.half = half
	s.rock = rock
	s.hp = hp
	solids.append(s)
	_solid[s.key] = s
	_put(_walls, s.key, at.origin, Vector2(half.x, half.z).length())
	return s.key


func add_tree(foot: Vector3, r: float, h: float, hp := 30.0, dense := 0.28) -> int:
	var t := Stem.new()
	t.key = _next
	_next += 1
	t.pos = foot
	t.r = maxf(0.12, r * 0.35)
	t.h = h
	t.crown = r
	t.hp = hp
	t.dense = dense
	trees.append(t)
	_stem_of[t.key] = t
	_put(_woods, t.key, foot, maxf(r, h * 0.3))
	return t.key


func _put(grid: Dictionary, key: int, p: Vector3, r: float) -> void:
	for i in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1):
		for j in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
			var k := i * ROW + j
			if not grid.has(k): grid[k] = PackedInt32Array()
			grid[k].append(key)


## Every thing whose cell the segment crosses, cell by cell along it.
func _near(grid: Dictionary, a: Vector3, b: Vector3) -> Array:
	var seen := {}
	var x := floori(a.x / CELL)
	var z := floori(a.z / CELL)
	var x1 := floori(b.x / CELL)
	var z1 := floori(b.z / CELL)
	var dx := b.x - a.x
	var dz := b.z - a.z
	var sx := 1 if dx > 0.0 else -1
	var sz := 1 if dz > 0.0 else -1
	# share of the way to the next line of the grid each way, and from line to line
	var tx := ((x + (1 if sx > 0 else 0)) * CELL - a.x) / dx if absf(dx) > 1e-6 else INF
	var tz := ((z + (1 if sz > 0 else 0)) * CELL - a.z) / dz if absf(dz) > 1e-6 else INF
	var ex := CELL / absf(dx) if absf(dx) > 1e-6 else INF
	var ez := CELL / absf(dz) if absf(dz) > 1e-6 else INF
	for i in absi(x1 - x) + absi(z1 - z) + 1:
		for key: int in grid.get(x * ROW + z, NONE): seen[key] = true
		if tx < tz:
			x += sx
			tx += ex
		else:
			z += sz
			tz += ez
	return seen.keys()


const NONE: PackedInt32Array = []


## The nearest wall, rock or house on the way: {point, normal, rock, key}, or empty. `but`: keys that do not count.
func wall_hit(a: Vector3, b: Vector3, but := {}) -> Dictionary:
	var out := {}
	var best := 1.0
	var near := _near(_walls, a, b)
	var n := [Vector3.ZERO]
	for key: int in near:
		var s: Solid = _solid.get(key)
		if s == null or not s.up or but.has(key): continue
		var t := Armour.segment_box(s.inv * a, s.inv * b, -s.half, s.half, n)
		if t < 0.0 or t >= best: continue
		best = t
		out = {"point": a.lerp(b, t), "normal": s.at.basis * n[0], "rock": s.rock, "key": s.key, "t": t}
	return out


## The first standing tree the segment clips: {point, key}, or empty.
func tree_hit(a: Vector3, b: Vector3) -> Dictionary:
	var near := _near(_woods, a, b)
	var best := 1.0
	var out := {}
	for key: int in near:
		var t: Stem = _stem_of.get(key)
		if t == null or not t.up: continue
		var k := _stem(a, b, t)
		if k < 0.0 or k >= best: continue
		best = k
		out = {"point": a.lerp(b, k), "key": t.key}
	return out


## Where a segment meets the stem (a standing cylinder): share of the way, or -1.
func _stem(a: Vector3, b: Vector3, t: Stem) -> float:
	var d := b - a
	var o: Vector3 = a - t.pos
	var r := t.r
	var qa := d.x * d.x + d.z * d.z
	if qa < 1e-9: return -1.0
	var qb: float = 2.0 * (o.x * d.x + o.z * d.z)
	var qc: float = o.x * o.x + o.z * o.z - r * r
	var disc: float = qb * qb - 4.0 * qa * qc
	if disc < 0.0: return -1.0
	var k: float = (-qb - sqrt(disc)) / (2.0 * qa)
	if k < 0.0: k = (-qb + sqrt(disc)) / (2.0 * qa)
	if k < 0.0 or k > 1.0: return -1.0
	var y: float = o.y + d.y * k
	return k if y >= 0.0 and y <= t.h else -1.0


func find_tree(key: int) -> Stem:
	return _stem_of.get(key)


## A round has gone through it: a tree takes damage and may come down.
func fell(key: int, push: Vector3, damage: float) -> bool:
	var t := find_tree(key)
	if t == null or not t.up: return false
	t.hp -= damage
	if t.hp > 0.0: return false
	t.up = false
	felled.append({"key": key, "push": Vector3(push.x, 0, push.z).normalized()})
	return true


## A hull drives through: stems up to `thick` go over, thicker ones stop it.
## Returns the keys that fell and the nearest stem that did not.
func shove(at: Transform3D, half: Vector2, thick: float) -> Dictionary:
	var fell_: Array = []
	var stop: Stem = null
	var inv := at.affine_inverse()
	var far := at.basis.z * half.y
	for key: int in _near(_woods, at.origin - far, at.origin + far):
		var t: Stem = _stem_of.get(key)
		if t == null or not t.up: continue
		var q := inv * t.pos
		if absf(q.x) > half.x + t.r or absf(q.z) > half.y + t.r: continue
		if t.r > thick: stop = t
		else: fell_.append(key)
	return {"fell": fell_, "stop": stop}


## The trees whose leaves may reach within `r` of a place.
func about(at: Vector3, r: float) -> Array:
	var seen := {}
	for i in range(floori((at.x - r) / CELL), floori((at.x + r) / CELL) + 1):
		for j in range(floori((at.z - r) / CELL), floori((at.z + r) / CELL) + 1):
			for key: int in _woods.get(i * ROW + j, NONE): seen[_stem_of[key]] = true
	return seen.keys()


## Metres of leaves between two points: every crown is taken as an egg.
func leaves(a: Vector3, b: Vector3) -> float:
	var d := b - a
	var far := d.length()
	var flat := Vector2(d.x, d.z)
	var l2 := maxf(flat.length_squared(), 1e-6)
	var got := 0.0
	for key: int in _near(_woods, a, b):
		var t: Stem = _stem_of[key]
		if not t.up: continue
		var q := Vector2(t.pos.x - a.x, t.pos.z - a.z)
		var k := q.dot(flat) / l2
		if k < 0.0 or k > 1.0: continue
		var wide := t.h * t.egg.x
		if q.distance_squared_to(flat * k) > wide * wide: continue
		var s := Vector3(1.0 / wide, 1.0 / (t.h * t.egg.y), 1.0 / wide)
		var o := (a - t.pos - Vector3.UP * t.h * t.egg.z) * s
		var e := d * s
		var aa := e.length_squared()
		var bb := o.dot(e)
		var disc := bb * bb - aa * (o.length_squared() - 1.0)
		if disc > 0.0: got += 2.0 * sqrt(disc) / aa * far * t.dense
	return got


## Everything within `r` of a burst: trees come down, nothing else does.
func blast(at: Vector3, r: float, damage: float) -> void:
	for t: Stem in about(at, r):
		if not t.up: continue
		var d := Vector2(t.pos.x - at.x, t.pos.z - at.z).length()
		if d > r + t.crown or at.y > t.pos.y + t.h + r or at.y < t.pos.y - r: continue
		fell(t.key, Vector3(t.pos.x - at.x, 0, t.pos.z - at.z), damage * maxf(0.0, 1.0 - d / (r + t.crown)))


## Does anything block the line? (the AI's eyes; trees count as half-screens)
func blocked(a: Vector3, b: Vector3) -> bool:
	return not wall_hit(a, b).is_empty()
