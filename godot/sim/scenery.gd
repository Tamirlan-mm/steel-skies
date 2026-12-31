class_name Scenery extends RefCounted
## Houses, rocks, fences and trees as things a round can strike (scenery.js).
## Stone stops a round dead; a tree or a wooden wall is chipped and lets a solid one through.
## A stem breaks where it is struck; a house takes so much and then comes down (class House). Who decides that is the
## host of a fight (struck, burst); everybody else is told of every wound in its turn (take).

const CELL := 32.0
const ROW := 4096       ## cells in a row of the grid's keys: far more than any map has

# How much things bear. All of this is by feel, there is no source for it: the sizes of the buildings are estimates too.
# The measure is a high explosive shell of 88 mm that bursts on the wall: that is 1.
const BEARS := 0.9          ## a house of no size at all
const BEARS_M2 := 0.025     ## and more for every square metre it stands on
const FLIMSY := 0.7         ## a shed of thin boards, against logs
const STOUT := 1.4          ## a church, framed out of heavy beams
const SOLID := 0.2          ## a solid round that only goes through
const NEAR := 0.8           ## a burst in the open right beside the wall, less with every metre
const NEAR_M := 4.0         ## and nothing from here on
const HALF_DOWN := 0.5      ## with less than this share left a part of the roof is down
const THIN := 0.36          ## m: a stem that one round of 88 mm breaks; what it takes grows with the thickness to the power of 1.5
const THICKEST := 4.6       ## and never more rounds than this
const FELLS := 240.0        ## what a burst of 88 mm does to a stem beside it, in the millimetres of a round
const FELLS_M := 7.0        ## and how far
const STOVES := {"house_0": [Vector2(0.36, 0.38)], "house_1": [Vector2(-0.30, 1.23)], "house_2": [Vector2(0.32, -0.55)], "house_3": [Vector2(-0.40, 0.93)],
	"house_4": [Vector2(0.32, 0.83)], "house_big_0": [Vector2(0.5, 1.6), Vector2(-0.6, -2.6)]}     ## under the chimneys of the models
const STOVE := Vector3(0.72, 0.85, 0.62)      ## half its size
const HEAP := 0.34          ## how high the heap of a fallen house lies in its middle, as a share of the walls

class Solid:
	var key: int
	var at: Transform3D   ## its own frame; `half` is measured in it
	var inv: Transform3D
	var half: Vector3
	var rock: bool
	var hp: float
	var up := true

class House:
	var n: int            ## its place in `houses`, the same in every game
	var model: String
	var at: Transform3D
	var foot: Rect2       ## the ground its walls stand on, in its own frame
	var top: float        ## of the walls
	var stoves: Array = []
	var keys: Array[int] = []      ## of its walls
	var roof := -1
	var full := 1.0
	var hp := 1.0
	var stage := 0        ## 0 whole, 1 with holes, 2 a part of the roof is down, 3 a heap
	var heap: Array = []  ## what it is to the ground now (Ground.heap)
	var last := -1        ## the last round that has gone through it: it counts once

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
	var stump := 0.0      ## m that still stand of a broken one

var ground: Ground          ## for the heaps; may be null
var houses: Array[House] = []
var wounds: Array[Dictionary] = []       ## all that has been done to houses, in its order: {h, how, at, d, cal, seed, hp, stage}
var _house_of := {}         ## key of a wall -> House
var solids: Array = []
var trees: Array = []
var felled: Array = []      ## knocked down since the last look: {key, push, high: where it broke; -1: a stump goes over}
var roofs: Array = []       ## [into its frame, half along the ridge, half across, eaves, ridge, the ridge lies along x]
var _tops := {}           ## cell -> which roofs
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


## The roof over a house: a ridge along the longer side. Rounds go through thatch and shingle; eyes do not.
func add_roof(at: Transform3D, half: Vector2, eaves: float, ridge: float) -> void:
	var along_x := half.x > half.y
	roofs.append([at.affine_inverse(), half.x if along_x else half.y, half.y if along_x else half.x, eaves, ridge, along_x])
	_put(_tops, roofs.size() - 1, at.origin, half.length() * at.basis.x.length())


## Does the line go through a roof, or come within `room` of one?
func roofed(a: Vector3, b: Vector3, room := 0.0) -> bool:
	for k: int in _near(_tops, a, b):
		var r: Array = roofs[k]
		if r.is_empty(): continue
		var p: Vector3 = r[0] * a
		var q: Vector3 = r[0] * b
		if r[5]:
			p = Vector3(p.z, p.y, p.x)
			q = Vector3(q.z, q.y, q.x)
		var steep: float = (r[4] - r[3]) / r[2]
		# how far beyond each of its faces the two ends are: past none of them at once, and the line is in it
		var t0 := 0.0
		var t1 := 1.0
		for f: Vector2 in [Vector2(p.z - r[1], q.z - r[1]), Vector2(-p.z - r[1], -q.z - r[1]), Vector2(r[3] - 0.35 - p.y, r[3] - 0.35 - q.y),
				Vector2(p.y + p.x * steep - r[4], q.y + q.x * steep - r[4]), Vector2(p.y - p.x * steep - r[4], q.y - q.x * steep - r[4])]:
			var u := f.x - room
			var v := f.y - room
			if u > 0.0 and v > 0.0: t0 = 2.0
			elif u > 0.0: t0 = maxf(t0, u / (u - v))
			elif v > 0.0: t1 = minf(t1, u / (u - v))
		if t0 <= t1: return true
	return false


## Is this spot in a house or a rock, or less than `room` from its walls? A line that begins inside meets none.
func holds(p: Vector3, room := 0.0) -> bool:
	for key: int in _near(_walls, p - Vector3(room, 0, room), p + Vector3(room, 0, room)) + _near(_walls, p - Vector3(room, 0, -room), p + Vector3(room, 0, -room)):
		var s: Solid = _solid.get(key)
		if s == null or not s.up: continue
		var q := (s.inv * p).abs() - s.half
		if q.max(Vector3.ZERO).length() * s.at.basis.x.length() <= room: return true
	return false


## What a stem of that radius bears, in millimetres of the rounds that go through it.
static func stem_bears(r: float) -> float:
	return 88.0 * minf(THICKEST, pow(2.0 * r / THIN, 1.5))


func add_tree(foot: Vector3, r: float, h: float, hp := 0.0, dense := 0.28) -> int:
	var t := Stem.new()
	t.key = _next
	_next += 1
	t.pos = foot
	t.r = maxf(0.12, r * 0.35)
	t.h = h
	t.crown = r
	t.hp = hp if hp > 0.0 else stem_bears(t.r)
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
		var la := s.inv * a
		var lb := s.inv * b
		if AABB(-s.half, s.half * 2.0).grow(0.001).intersects_segment(la, lb) == null: continue      # the engine says no far sooner than we do
		var t := Armour.segment_box(la, lb, -s.half, s.half, n)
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
		if t == null or not t.up and t.stump <= 0.0: continue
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
	return k if y >= 0.0 and y <= (t.h if t.up else t.stump) else -1.0


func find_tree(key: int) -> Stem:
	return _stem_of.get(key)


## A round has gone through it `high` metres over its foot: a tree takes damage and may break there. A tank presses
## it over from the foot, and a stump too.
func fell(key: int, push: Vector3, damage: float, high := 0.0) -> bool:
	var t := find_tree(key)
	if t == null: return false
	var way := Vector3(push.x, 0, push.z).normalized()
	if not t.up:
		if t.stump <= 0.0 or damage < 1e6: return false
		t.stump = 0.0
		felled.append({"key": key, "push": way, "high": -1.0})
		return true
	t.hp -= damage
	if t.hp > 0.0: return false
	t.up = false
	t.stump = minf(high, t.h * 0.7) if high > 0.4 else 0.0
	felled.append({"key": key, "push": way, "high": t.stump})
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
		if t == null or not t.up and t.stump < 0.45: continue        # what is lower goes under the belly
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
const LEAVES := 1.15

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
		var wide := t.h * t.egg.x * LEAVES      # twigs hang out of the egg the crown is reckoned as
		if q.distance_squared_to(flat * k) > wide * wide: continue
		var s := Vector3(1.0 / wide, 1.0 / (t.h * t.egg.y * LEAVES), 1.0 / wide)
		var o := (a - t.pos - Vector3.UP * t.h * t.egg.z) * s
		var e := d * s
		var aa := e.length_squared()
		var bb := o.dot(e)
		var disc := bb * bb - aa * (o.length_squared() - 1.0)
		if disc > 0.0: got += 2.0 * sqrt(disc) / aa * far * t.dense
	return got


# ---- what shells do to houses and stems

## A house out of walls that stand already. `thin`: nothing but boards.
func add_house(model: String, at: Transform3D, foot: Rect2, top: float, keys: Array[int], roof: int, thin := false, stout := false) -> House:
	var h := House.new()
	h.n = houses.size()
	h.model = model
	h.at = at
	h.foot = foot
	h.top = top
	h.keys = keys
	h.roof = roof
	h.stoves = STOVES.get(model, [])
	h.full = (BEARS + BEARS_M2 * foot.get_area() * at.basis.x.length_squared()) * (FLIMSY if thin else STOUT if stout else 1.0)
	h.hp = h.full
	houses.append(h)
	for k in keys: _house_of[k] = h
	return h


static func weight(cal: float) -> float: return (cal / 88.0) * (cal / 88.0)


## A round has met a wall: a solid one has gone through it, a high explosive one has burst on it.
func struck(info: Dictionary) -> void:
	var h: House = _house_of.get(info.get("key", 0))
	if h == null or h.stage >= 3: return
	var s: Dictionary = info.shell
	var he: bool = s.kind == "HE"
	var hurt := weight(s.shell.caliber) * (1.0 if he else SOLID)
	if s.id == h.last: hurt = 0.0
	h.last = s.id
	_wound(h, "burst" if he else "shot", info.point, info.dir, s.shell.caliber, hurt)


## High explosive has burst there: stems break, and houses near by that it has not struck itself feel it too.
func burst(at: Vector3, cal: float, struck_ := 0) -> void:
	var k := weight(cal)
	for t: Stem in about(at, FELLS_M + 2.0):
		if not t.up: continue
		var d := Vector2(t.pos.x - at.x, t.pos.z - at.z).length()
		if d > FELLS_M + 3.0 or at.y > t.pos.y + t.h + 3.0 or at.y < t.pos.y - 3.0: continue
		t.dense *= 1.0 - bared(d, cal)
		if d < FELLS_M: fell(t.key, Vector3(t.pos.x - at.x, 0, t.pos.z - at.z), FELLS * k * pow(1.0 - d / FELLS_M, 1.5), clampf(at.y - t.pos.y, 0.3, 6.0) + 0.9 * fposmod(t.key * 0.618, 1.0))
	var own: House = _house_of.get(struck_)
	for h in houses:
		if h == own or h.stage >= 3 or h.at.origin.distance_squared_to(at) > 900.0: continue
		var q := h.at.affine_inverse() * at
		var on := Vector3(clampf(q.x, h.foot.position.x, h.foot.end.x), clampf(q.y, 0.3, h.top), clampf(q.z, h.foot.position.y, h.foot.end.y))
		var d := h.at.basis.x.length() * q.distance_to(on)
		if d < NEAR_M: _wound(h, "near", h.at * on, h.at.basis * (on - q), cal, k * NEAR * (1.0 - d / NEAR_M))


## The share of its leaves a tree loses to a burst so far from its stem.
static func bared(d: float, cal: float) -> float:
	return clampf(0.75 * weight(cal) * (1.0 - d / (FELLS_M + 3.0)), 0.0, 0.7)


func _wound(h: House, how: String, at: Vector3, d: Vector3, cal: float, hurt: float) -> void:
	var left := h.hp - hurt
	if left < 0.02: left = 0.0
	var stage := 3 if left <= 0.0 else 2 if left < h.full * HALF_DOWN else 1
	var inv := h.at.affine_inverse()
	take({"h": h.n, "how": how, "at": inv * at, "d": (inv.basis * d).normalized(), "cal": cal, "seed": randi() & 0xffff, "hp": left, "stage": maxi(stage, h.stage)})


## One wound more, decided here or in the host's game.
func take(w: Dictionary) -> void:
	var h := houses[w.h]
	h.hp = w.hp
	var fell_: bool = w.stage >= 3 and h.stage < 3
	h.stage = w.stage
	wounds.append(w)
	if not fell_: return
	for k in h.keys:
		(_solid[k] as Solid).up = false
	if h.roof >= 0: roofs[h.roof] = []
	for q: Vector2 in h.stoves: add_solid(h.at * Transform3D(Basis(), Vector3(q.x, STOVE.y + 0.4, q.y)), STOVE)
	if ground != null: h.heap = ground.heap(h.at, h.foot, h.top * HEAP)


## Does anything block the line? (the AI's eyes; trees count as half-screens)
func blocked(a: Vector3, b: Vector3) -> bool:
	return not wall_hit(a, b).is_empty() or roofed(a, b)
