class_name Scenery extends RefCounted
## Houses, rocks, fences and trees as things a round can strike (scenery.js).
## Boxes stop a round dead; a tree is chipped and lets it through.

const CELL := 32.0
const HALF := 16        ## cells each way from the middle: ±512 m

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
	var hp: float
	var up := true

var solids: Array = []
var trees: Array = []
var felled: Array = []      ## keys knocked down since the last look
var _grid := {}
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
	_put(s.key, at.origin, maxf(half.x, half.z) + maxf(half.x, half.z))
	return s.key


func add_tree(foot: Vector3, r: float, h: float, hp := 30.0) -> int:
	var t := Stem.new()
	t.key = _next
	_next += 1
	t.pos = foot
	t.r = maxf(0.12, r * 0.35)
	t.h = h
	t.crown = r
	t.hp = hp
	trees.append(t)
	_stem_of[t.key] = t
	_put(t.key, foot, r)
	return t.key


func _put(key: int, p: Vector3, r: float) -> void:
	var a := int(floor((p.x - r) / CELL))
	var b := int(floor((p.x + r) / CELL))
	var c := int(floor((p.z - r) / CELL))
	var d := int(floor((p.z + r) / CELL))
	for i in range(a, b + 1):
		for j in range(c, d + 1):
			var k := clampi(i, -HALF, HALF) * 64 + clampi(j, -HALF, HALF)
			if not _grid.has(k): _grid[k] = []
			_grid[k].append(key)


## Every thing whose cell the segment crosses.
func _near(a: Vector3, b: Vector3) -> Array:
	var seen := {}
	var steps := maxi(1, ceili(Vector2(b.x - a.x, b.z - a.z).length() / CELL) * 2)
	for i in range(steps + 1):
		var p := a.lerp(b, float(i) / steps)
		var x := clampi(int(floor(p.x / CELL)), -HALF, HALF)
		var z := clampi(int(floor(p.z / CELL)), -HALF, HALF)
		for dx in [-1, 0, 1]:
			for dz in [-1, 0, 1]:
				for key: int in _grid.get(clampi(x + dx, -HALF, HALF) * 64 + clampi(z + dz, -HALF, HALF), []):
					seen[key] = true
	return seen.keys()


## The nearest wall, rock or house on the way: {point, normal, rock, key}, or empty.
func wall_hit(a: Vector3, b: Vector3) -> Dictionary:
	var out := {}
	var best := 1.0
	var near := _near(a, b)
	var n := [Vector3.ZERO]
	for key: int in near:
		var s: Solid = _solid.get(key)
		if s == null or not s.up: continue
		var t := Armour.segment_box(s.inv * a, s.inv * b, -s.half, s.half, n)
		if t < 0.0 or t >= best: continue
		best = t
		out = {"point": a.lerp(b, t), "normal": s.at.basis * n[0], "rock": s.rock, "key": s.key, "t": t}
	return out


## The first standing tree the segment clips: {point, key}, or empty.
func tree_hit(a: Vector3, b: Vector3) -> Dictionary:
	var near := _near(a, b)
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
	for key: int in _near(at.origin, at.origin):
		var t: Stem = _stem_of.get(key)
		if t == null or not t.up: continue
		var q := inv * t.pos
		if absf(q.x) > half.x + t.r or absf(q.z) > half.y + t.r: continue
		if t.r > thick: stop = t
		else: fell_.append(key)
	return {"fell": fell_, "stop": stop}


## Everything within `r` of a burst: trees come down, nothing else does.
func blast(at: Vector3, r: float, damage: float) -> void:
	for t: Stem in trees:
		if not t.up: continue
		var d := Vector2(t.pos.x - at.x, t.pos.z - at.z).length()
		if d > r + t.crown or at.y > t.pos.y + t.h + r or at.y < t.pos.y - r: continue
		fell(t.key, Vector3(t.pos.x - at.x, 0, t.pos.z - at.z), damage * maxf(0.0, 1.0 - d / (r + t.crown)))


## Does anything block the line? (the AI's eyes; trees count as half-screens)
func blocked(a: Vector3, b: Vector3) -> bool:
	return not wall_hit(a, b).is_empty()
