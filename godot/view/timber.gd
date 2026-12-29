class_name Timber extends RefCounted
## A house of the village taken to pieces. The models are drawn log by log and board by board (tools/village), so what
## hangs together in the mesh is a piece of timber; here every piece is found again, the logs get the inner half that
## nobody saw, the roof is cut into slabs, and the house gets what is behind its walls: a floor, joists and a ceiling,
## rafters, the stove with its chimney. Made once for a model, by the same rule in every game: tools/godot/ruins.gd counts on that.

enum Kind { LOG, BOARD, RAFTER, SLAB, CEILING, FAST }        ## FAST: it stays where it is
const ROOFS := ["thatch", "shingle", "tin"]
const THICK := {"thatch": 0.27, "shingle": 0.07, "tin": 0.02, "boards": 0.05}      ## of a roof, m
const SLAB := {"thatch": 1.9, "shingle": 1.5, "tin": 2.3, "boards": 1.4}      ## m along the ridge from cut to cut

class Soup:                       ## loose triangles
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()   ## a: 1 outside, 0 what only the inside of the house sees

	func add(p: Vector3, m: Vector3, t: Vector2, k: Color) -> void:
		v.append(p)
		n.append(m)
		uv.append(t)
		c.append(k)

	func take(o: Soup) -> void:
		v.append_array(o.v)
		n.append_array(o.n)
		uv.append_array(o.uv)
		c.append_array(o.c)

	func mix(a: int, b: int, t: float, to: Soup) -> void:
		to.add(v[a].lerp(v[b], t), n[a].lerp(n[b], t).normalized(), uv[a].lerp(uv[b], t), c[a].lerp(c[b], t))

	func quad(p: Array, m: Vector3, t: Array, k: Color) -> void:
		# clockwise from the side its normal looks to
		var turn: bool = (p[2] as Vector3 - p[0]).cross(p[1] - p[0]).dot(m) >= 0.0
		for i: int in ([0, 1, 2, 0, 2, 3] if turn else [0, 2, 1, 0, 3, 2]): add(p[i], m, t[i], k)


class Bit:
	var kind := Kind.BOARD
	var parts := {}               ## part -> Soup
	var box := AABB()
	var axis := Vector3.RIGHT     ## the way of its grain
	var r := 0.1                  ## half its thickness

	func soup(part: String) -> Soup:
		if not parts.has(part): parts[part] = Soup.new()
		return parts[part]

	func measure() -> void:
		var on := false
		for part: String in parts:
			for p in (parts[part] as Soup).v:
				if not on: box = AABB(p, Vector3.ZERO)
				else: box = box.expand(p)
				on = true
		var s := box.size
		axis = Vector3.RIGHT if s.x >= s.y and s.x >= s.z else Vector3.UP if s.y >= s.z else Vector3.BACK
		r = 0.5 * (s.x + s.y + s.z - s[s.max_axis_index()] - s[s.min_axis_index()])


var model: String
var bits: Array[Bit] = []
var floor_ := 0.0             ## how high the floor lies
var top := 2.8                ## of the walls
var foot := Rect2()
var along_x := false          ## the ridge
var ridge := 5.0
var cover := ""               ## what the roof is of
var chimneys: Array = []
var whole := {}               ## part -> all its pieces as one mesh (Havoc)
var _rng := RandomNumberGenerator.new()


## arrays: part -> the arrays of its mesh, taken beforehand, for this runs beside the game.
static func make(name_: String, m: Dictionary, arrays: Dictionary) -> Timber:
	var t := Timber.new()
	t.model = name_
	t._rng.seed = hash(name_) & 0xffff
	t._take_apart(m, arrays)
	return t


func _take_apart(m: Dictionary, arrays: Dictionary) -> void:
	var b: Array = m.boxes[0]
	foot = Rect2(b[0] - b[3], b[2] - b[5], b[3] * 2.0, b[5] * 2.0)
	top = b[1] + b[4]
	along_x = foot.size.x > foot.size.y
	ridge = m.ridge
	var lots := {}
	for part: String in arrays: lots[part] = _islands(arrays[part])
	for part: String in ROOFS + ["boards"]:
		for s: Soup in lots.get(part, []):
			var d := _box(s).size
			if cover == "" and d.x * d.z > foot.get_area() * 0.75 and d.y > 0.8: cover = part
	# the floor lies where the logs begin, or on the stones
	var low := INF
	for s: Soup in lots.get("logs", []): low = minf(low, _box(s).position.y)
	if low < 1.0: floor_ = low + 0.06
	else:
		for s: Soup in lots.get("stone", []):
			var b_ := _box(s)
			if b_.size.x > foot.size.x * 0.8 and b_.size.z > foot.size.y * 0.8 and b_.size.y < 0.5: floor_ = maxf(floor_, b_.end.y)
	var small: Array = []         # [Soup, its box, part]
	var skins: Array = []
	var fringe: Array = []
	for part: String in arrays:
		for s: Soup in lots[part]:
			var box := _box(s)
			var d := box.size
			var long := d[d.max_axis_index()]
			if part == "fringe":
				fringe.append(s)
				continue
			if part in [cover, "boards", "paint"] and d.x * d.z > foot.get_area() * 0.75 and d.y > 0.8:
				skins.append([s, part])
				continue
			if part != "glass" and long > 0.8 and s.v.size() <= 30 and d.x + d.y + d.z - long - d[d.min_axis_index()] > 0.42 and _light(s) < 0.09: continue
			# sheets that kept one from seeing that there was nothing behind the wall
			if part != "glass" and s.v.size() <= 30 and d[d.min_axis_index()] < 0.03 and long > 0.8 and d.x + d.y + d.z - long > 0.42 and _light(s) < 0.2: continue
			if part == "logs": _round_out(s, box)
			if part in ["stone", "brick", "lime"] or box.end.y < floor_ + 0.05:
				var f := Bit.new()
				f.kind = Kind.FAST
				f.parts[part] = s
				f.measure()
				bits.append(f)
				if part in ["brick", "lime"] and d.y > 0.7: chimneys.append(box)
			elif long < (0.9 if part == "logs" else 1.3): small.append([s, box, part])
			else:
				var o := Bit.new()
				o.kind = Kind.LOG if part == "logs" else Kind.BOARD
				o.parts[part] = s
				o.measure()
				bits.append(o)
	if chimneys.size() > 0: top = maxf(top, 2.0)
	_inside(arrays.has("logs"), m.role)
	_cut_roof(skins, fringe)
	# what is small goes along with what it is nailed to
	for q: Array in small:
		var mid := (q[1] as AABB).get_center()
		var best := INF
		var on: Bit = null
		for o in bits:
			if o.kind == Kind.CEILING or o.kind == Kind.RAFTER: continue
			var near := (mid - mid.clamp(o.box.position, o.box.end)).length() + (0.0 if o.parts.has(q[2]) else 0.05) + (0.3 if o.kind == Kind.FAST and q[2] != "tin" else 0.0)
			if near < best:
				best = near
				on = o
		if on != null: on.soup(q[2]).take(q[0])


static func _box(s: Soup) -> AABB:
	var b := AABB(s.v[0], Vector3.ZERO)
	for p in s.v: b = b.expand(p)
	return b


static func _light(s: Soup) -> float:
	var k := 0.0
	for c in s.c: k += c.get_luminance()
	return k / s.c.size()


## The pieces of a mesh: what has corners at the same place belongs together.
static func _islands(a: Array) -> Array:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var up := PackedInt32Array()
	up.resize(v.size())
	var seen := {}
	for i in v.size():
		var k := Vector3i((v[i] * 1000.0).round())
		if seen.has(k): up[i] = seen[k]
		else:
			seen[k] = i
			up[i] = i
	for i in range(0, ix.size(), 3):
		var p := _root(up, ix[i])
		for j in [1, 2]:
			var q := _root(up, ix[i + int(j)])
			if q != p:
				up[maxi(p, q)] = mini(p, q)
				p = mini(p, q)
	var by := {}
	for i in range(0, ix.size(), 3):
		var k := _root(up, ix[i])
		if not by.has(k): by[k] = Soup.new()
		var s: Soup = by[k]
		for j in 3:
			var w := ix[i + j]
			s.add(v[w], n[w], uv[w], Color(c[w], 1.0))
	return by.values()


static func _root(up: PackedInt32Array, i: int) -> int:
	while up[i] != i: i = up[i]
	return i


## A log in a wall was drawn from outside only, a little more than half round: the same again, turned over, is its other half.
func _round_out(s: Soup, box: AABB) -> void:
	var way := Vector3.ZERO
	var area := 0.0
	for i in range(0, s.v.size(), 3):
		var x := (s.v[i + 1] - s.v[i]).cross(s.v[i + 2] - s.v[i]).length()
		way += (s.n[i] + s.n[i + 1] + s.n[i + 2]) * x / 3.0
		area += x
	if way.length() < 0.4 * area: return          # one that is round already
	var k := way.abs().max_axis_index()
	if k == 1: return
	var mid := box.end[k] - box.size.y * 0.5 if way[k] > 0.0 else box.position[k] + box.size.y * 0.5
	for i in range(0, s.v.size(), 3):
		for j: int in [i, i + 2, i + 1]:
			var p := s.v[j]
			var n := s.n[j]
			p[k] = 2.0 * mid - p[k]
			n[k] = -n[k]
			s.add(p, n, s.uv[j], Color(s.c[j].r * 0.80, s.c[j].g * 0.70, s.c[j].b * 0.58, 0.0))
	# and its ends, which a frame or a corner had hidden
	var a := 2 if k == 0 else 0
	var e := Vector3.ZERO
	e[a] = 1.0
	var out := Vector3.ZERO
	out[k] = 1.0
	var c := box.get_center()
	c[k] = mid
	var r := box.size.y * 0.485
	var strip := _rng.randi() % 7
	var grey := _rng.randf_range(0.55, 0.8)
	for way_: float in [-1.0, 1.0]:
		var o := c
		o[a] = box.position[a] + 0.006 if way_ < 0.0 else box.end[a] - 0.006
		for i in 12:
			var p: Array = [o]
			var t: Array = [Vector2((strip + 0.5) * 0.25, 1.875)]
			for j in 2:
				var w := TAU * (i + j) / 12.0
				p.append(o + (out * cos(w) + Vector3.UP * sin(w)) * r)
				t.append(t[0] + Vector2(cos(w), sin(w)) * 0.11)
			var turn: bool = (p[1] as Vector3 - o).cross(p[2] as Vector3 - o).dot(e * way_) > 0.0
			for j: int in ([0, 2, 1] if turn else [0, 1, 2]): s.add(p[j], e * way_, t[j], Color(grey, grey * 0.9, grey * 0.78, 0.4))


# ---- what is made here

func _new(kind: Kind) -> Bit:
	var b := Bit.new()
	b.kind = kind
	bits.append(b)
	return b


## Round wood from a to b.
static func pole(s: Soup, a: Vector3, b: Vector3, r: float, k: int, c: Color, part: String, strip: int, u0: float) -> void:
	var d := (b - a).normalized()
	var x := d.cross(Vector3.UP if absf(d.y) < 0.9 else Vector3.RIGHT).normalized()
	var y := x.cross(d)
	var far := a.distance_to(b)
	var wide := 0.25 if part == "logs" else 0.125
	for i in k:
		var p: Array = []
		var m: Array = []
		var t: Array = []
		for j in 2:
			var w := TAU * (i + j) / k
			var o := x * cos(w) + y * sin(w)
			var v := (strip + 0.5) * wide + 0.42 * wide * asin(sin(w)) * 2.0 / PI
			for e: Array in [[a, 0.0], [b, far]]:
				p.append((e[0] as Vector3) + o * r)
				m.append(o)
				t.append(Vector2(u0 + float(e[1]), v))
		for q: int in [0, 1, 3, 0, 3, 2] if (p[1] as Vector3 - p[0]).cross(p[3] - p[0]).dot(m[0]) < 0.0 else [0, 3, 1, 0, 2, 3]: s.add(p[q], m[q], t[q], c)
	for e: Array in [[a, -d], [b, d]]:
		var o := Vector2((strip + 0.5) * 0.25, 1.875) if part == "logs" else Vector2(u0, (strip + 0.5) * 0.125)
		var size := 0.11 if part == "logs" else 0.045
		for i in range(1, k - 1):
			var p: Array = []
			for w: float in [0.0, TAU * i / k, TAU * (i + 1) / k]: p.append([(e[0] as Vector3) + (x * cos(w) + y * sin(w)) * r, o + Vector2(cos(w), sin(w)) * size])
			if (p[1][0] as Vector3 - p[0][0]).cross(p[2][0] - p[0][0]).dot(e[1]) > 0.0: p.reverse()
			for q: Array in p: s.add(q[0], e[1], q[1], c)


## A sawn piece from a to b, `w` wide along `side`, `t` thick.
static func plank(s: Soup, a: Vector3, b: Vector3, side: Vector3, w: float, t: float, c: Color, strip: int, u0: float, tex := 0.125) -> void:
	var d := (b - a).normalized()
	var x := (side - d * side.dot(d)).normalized()
	var y := x.cross(d)
	var far := a.distance_to(b)
	var v0 := strip * tex + 0.006
	for q: Array in [[y, x, w, t], [-y, x, w, t], [x, y, t, w], [-x, y, t, w]]:
		var n: Vector3 = q[0]
		var h: Vector3 = (q[1] as Vector3) * float(q[2]) * 0.5
		var o: Vector3 = n * float(q[3]) * 0.5
		var v1 := v0 + minf(float(q[2]), tex - 0.012 if tex < 0.2 else 9.0)
		s.quad([a + o - h, b + o - h, b + o + h, a + o + h], n, [Vector2(u0, v0), Vector2(u0 + far, v0), Vector2(u0 + far, v1), Vector2(u0, v1)], c)
	for e: Array in [[a, -d], [b, d]]:
		var o: Vector3 = e[0]
		s.quad([o - x * w * 0.5 - y * t * 0.5, o + x * w * 0.5 - y * t * 0.5, o + x * w * 0.5 + y * t * 0.5, o - x * w * 0.5 + y * t * 0.5], e[1], [Vector2(u0, v0), Vector2(u0 + w, v0), Vector2(u0 + w, v0 + t), Vector2(u0, v0 + t)], Color(c.r * 0.85, c.g * 0.85, c.b * 0.85, c.a))


## In the frame of the house: `u` along the ridge, `w` across it.
func at(u: float, y: float, w: float) -> Vector3:
	var o := foot.get_center()
	return Vector3(o.x + u, y, o.y + w) if along_x else Vector3(o.x + w, y, o.y + u)


func _inside(logs: bool, role: String) -> void:
	var long := maxf(foot.size.x, foot.size.y) * 0.5
	var wide := minf(foot.size.x, foot.size.y) * 0.5
	var lives := role == "house"
	var wood := Color(0.62, 0.52, 0.42, 0.0)
	if role == "church" or lives and not logs:
		# framed under its boards: logs, as within any other
		var h := 0.24
		for i in int((top - floor_) / h):
			for q: Array in [[at(-long + 0.2, 0, -wide + 0.34), at(long - 0.2, 0, -wide + 0.34)], [at(-long + 0.2, 0, wide - 0.34), at(long - 0.2, 0, wide - 0.34)],
					[at(-long + 0.34, 0, -wide + 0.2), at(-long + 0.34, 0, wide - 0.2)], [at(long - 0.34, 0, -wide + 0.2), at(long - 0.34, 0, wide - 0.2)]]:
				var b := _new(Kind.LOG)
				var g := _rng.randf_range(0.8, 1.05)
				var up := Vector3.UP * (floor_ + (i + 0.5) * h)
				pole(b.soup("logs"), (q[0] as Vector3) + up, (q[1] as Vector3) + up, 0.128, 9, Color(0.74 * g, 0.62 * g, 0.48 * g, 0.0), "logs", _rng.randi() % 7, _rng.randf() * 2.0)
				b.measure()
	var in_l := long - 0.26
	var in_w := wide - 0.26
	if floor_ > 0.12:
		var b := _new(Kind.FAST)
		var s := b.soup("boards")
		var n := int(in_l * 2.0 / 0.24)
		for i in n:
			var u := -in_l + (i + 0.5) * in_l * 2.0 / n
			var g := _rng.randf_range(0.42, 0.62)
			plank(s, at(u, floor_ - 0.03, -in_w), at(u, floor_ - 0.03, in_w), at(1, 0, 0) - at(0, 0, 0), in_l * 2.0 / n - 0.008, 0.05, Color(g, g * 0.88, g * 0.74, 0.0), _rng.randi() % 16, _rng.randf() * 2.0)
		b.measure()
	if role == "church" or model.begins_with("leanto"): return
	# joists, and over a room a ceiling with clay on it
	var many := maxi(2, roundi(in_l * 2.0 / 1.5))
	for i in many:
		var u := -in_l + (i + 0.5) * in_l * 2.0 / many
		var b := _new(Kind.CEILING)
		pole(b.soup("logs"), at(u, top - 0.22, -in_w - 0.05), at(u, top - 0.22, in_w + 0.05), 0.085, 8, wood, "logs", _rng.randi() % 7, _rng.randf())
		b.measure()
	if lives:
		var n := int(in_l * 2.0 / 0.9)
		for i in n:
			for half: float in [-1.0, 1.0]:
				var u := -in_l + (i + 0.5) * in_l * 2.0 / n
				var b := _new(Kind.CEILING)
				for k in 4:
					var g := _rng.randf_range(0.36, 0.5)
					var o := u + (k - 1.5) * in_l * 0.5 / n
					plank(b.soup("boards"), at(o, top - 0.11, 0.01 * half), at(o, top - 0.11, in_w * half), at(1, 0, 0) - at(0, 0, 0), in_l * 0.5 / n - 0.006, 0.035, Color(g, g * 0.86, g * 0.7, 0.0), _rng.randi() % 16, _rng.randf() * 2.0)
				b.measure()
	for c: AABB in chimneys.duplicate():
		if c.position.y > top - 0.5: _stove(c)


## A brick stove, limewashed, and the chimney up from it to where the model has one.
func _stove(c: AABB) -> void:
	var b := _new(Kind.FAST)
	var mid := c.get_center()
	var lime := b.soup("lime")
	var brick := b.soup("brick")
	var h := Scenery.STOVE
	var foot_ := Vector3(mid.x, floor_, mid.z)
	var white := Color(0.80, 0.77, 0.70, 0.0)
	_block(brick, foot_, Vector3(h.x + 0.04, 0.22, h.z + 0.04), Color(0.75, 0.68, 0.62, 0.0))
	_block(lime, foot_ + Vector3.UP * 0.22, Vector3(h.x, h.y * 2.0 - 0.34, h.z), white)
	_block(lime, foot_ + Vector3.UP * (h.y * 2.0 - 0.12), Vector3(h.x + 0.05, 0.12, h.z + 0.05), white)
	# the mouth, black with soot, and over it
	for q: Array in [[0.0, 0.62, 0.52, 0.40, Color(0.03, 0.028, 0.025, 0.0)], [0.0, 1.10, 0.60, 0.26, Color(0.30, 0.28, 0.25, 0.0)]]:
		var o := foot_ + Vector3(0, float(q[1]), h.z + 0.004)
		var w := Vector3.RIGHT * float(q[2]) * 0.5
		var y := Vector3.UP * float(q[3])
		lime.quad([o - w, o + w, o + w + y, o - w + y], Vector3.BACK, [Vector2(0, 0), Vector2(0.5, 0), Vector2(0.5, 0.4), Vector2(0, 0.4)], q[4])
	var up := foot_.y + h.y * 2.0
	_block(brick, Vector3(mid.x, up, mid.z), Vector3(0.24, c.position.y + 0.06 - up, 0.24), Color(0.86, 0.80, 0.74, 0.0))
	b.measure()


static func _block(s: Soup, foot_: Vector3, h: Vector3, c: Color) -> void:
	for i in 4:
		var n := Vector3(sin(i * PI / 2.0), 0, cos(i * PI / 2.0)).round()
		var x := Vector3(n.z, 0, -n.x)
		var o := foot_ + n * (h.x if absf(n.x) > 0.5 else h.z)
		var w := h.z if absf(n.x) > 0.5 else h.x
		# in rows, so that soot and damp can lie on it unevenly
		var rows := maxi(1, int(h.y / 0.6))
		for k in rows:
			var y0 := h.y * k / rows
			var y1 := h.y * (k + 1) / rows
			s.quad([o - x * w + Vector3.UP * y0, o + x * w + Vector3.UP * y0, o + x * w + Vector3.UP * y1, o - x * w + Vector3.UP * y1], n, [Vector2(i * 0.6, -y0), Vector2(i * 0.6 + w * 2.0, -y0), Vector2(i * 0.6 + w * 2.0, -y1), Vector2(i * 0.6, -y1)], c)
	var t := foot_ + Vector3.UP * h.y
	s.quad([t + Vector3(-h.x, 0, -h.z), t + Vector3(h.x, 0, -h.z), t + Vector3(h.x, 0, h.z), t + Vector3(-h.x, 0, h.z)], Vector3.UP, [Vector2(0, 0), Vector2(h.x * 2.0, 0), Vector2(h.x * 2.0, h.z * 2.0), Vector2(0, h.z * 2.0)], c)


# ---- the roof

func _cut_roof(skins: Array, fringe: Array) -> void:
	if skins.is_empty(): return
	var all := _box(skins[0][0])
	for q: Array in skins: all = all.merge(_box(q[0]))
	var mid := all.get_center()
	var u := 0 if along_x else 2
	var w := 2 - u
	var half := all.size[w] * 0.5
	var from := all.position[u]
	var n := maxi(2, roundi(all.size[u] / float(SLAB[cover])))
	var e := Vector3.ZERO
	e[u] = 1.0
	var out := Vector3.ZERO
	out[w] = 1.0
	# the rafters: a pair every step and a bit, under the straw
	var steep := (ridge - all.position.y) / half
	var deep: float = (THICK[cover] + 0.09) * sqrt(1.0 + steep * steep)
	var wall := minf(foot.size.x, foot.size.y) * 0.5
	var pairs := maxi(3, roundi((all.size[u] - 1.0) / 1.15))
	for i in pairs:
		var o := mid
		o[u] = from + 0.5 + (all.size[u] - 1.0) * i / (pairs - 1.0)
		for sd: float in [-1.0, 1.0]:
			var a := o + out * sd * (wall + 0.05)
			a.y = ridge - deep - steep * (wall + 0.05)
			var b := o - out * sd * 0.06
			b.y = ridge - deep + 0.02
			if not (_under(skins, a.lerp(b, 0.12)) and _under(skins, a.lerp(b, 0.92))): continue
			var r := _new(Kind.RAFTER)
			pole(r.soup("logs"), a, b, 0.058, 7, Color(0.66, 0.56, 0.45, 0.0), "logs", _rng.randi() % 7, _rng.randf())
			r.measure()
			r.axis = (b - a).normalized()
			r.r = 0.058
	# battens across them
	for sd: float in [-1.0, 1.0]:
		for k: float in [0.25, 0.55, 0.85]:
			var a := mid + out * sd * wall * k
			a.y = ridge - deep - steep * wall * k + 0.075
			var b := a
			a[u] = from + 0.45
			b[u] = from + all.size[u] - 0.45
			var m := a.lerp(b, _rng.randf_range(0.4, 0.6))
			for q: Array in [[a, m], [m, b]]:
				if not (_under(skins, q[0]) and _under(skins, q[1])): continue
				var r := _new(Kind.RAFTER)
				pole(r.soup("boards"), q[0], q[1], 0.032, 6, Color(0.60, 0.52, 0.42, 0.0), "boards", _rng.randi() % 16, _rng.randf())
				r.measure()
	# slabs: cut across the ridge, along it, and once more half way down
	var cuts: Array = []
	for i in range(1, n):
		var p := mid
		p[u] = from + all.size[u] * (i + _rng.randf_range(-0.16, 0.16)) / n
		cuts.append([p, (e + out * _rng.randf_range(-0.13, 0.13) + Vector3.UP * _rng.randf_range(-0.1, 0.1)).normalized()])
	var slabs := {}
	var lots: Array = []
	for q: Array in skins: lots.append([q[0], q[1], q[1] == cover])
	for s: Soup in fringe: lots.append([s, "fringe", false])
	# a slab may come to lie on its back: it has an underside everywhere, not only over the rooms
	for q: Array in skins:
		if q[1] != cover: continue
		var o: Soup = q[0]
		var under := Soup.new()
		for i in range(0, o.v.size(), 3):
			if o.n[i].y < 0.25: continue
			for j: int in [i, i + 2, i + 1]: under.add(o.v[j] - o.n[j] * float(THICK[cover]) * 0.9, -o.n[j], o.uv[j], Color(o.c[j].r * 0.62, o.c[j].g * 0.55, o.c[j].b * 0.42, 0.0))
		lots.append([under, cover, false])
	var downs: Array = []
	for i in n: downs.append([half * _rng.randf_range(0.46, 0.60), half * _rng.randf_range(0.46, 0.60)])
	for q: Array in lots:
		var rest: Soup = q[0]
		for i in n:
			var strip := rest
			if i < n - 1:
				var two := split(rest, cuts[i][0], cuts[i][1], THICK[cover] if q[2] else 0.0)
				strip = two[0]
				rest = two[1]
			if strip.v.is_empty(): continue
			var sides := split(strip, mid, out, THICK[cover] if q[2] else 0.0)
			for sd in 2:
				if (sides[sd] as Soup).v.is_empty(): continue
				var o := mid + out * (float(sd) * 2.0 - 1.0) * float(downs[i][sd])
				var ends := split(sides[sd], o, out * (float(sd) * 2.0 - 1.0), THICK[cover] if q[2] else 0.0)
				for h in 2:
					if (ends[h] as Soup).v.is_empty(): continue
					var key := i * 4 + sd * 2 + h
					if not slabs.has(key): slabs[key] = _new(Kind.SLAB)
					(slabs[key] as Bit).soup(q[1]).take(ends[h])
	for b: Bit in slabs.values():
		b.measure()
		b.axis = e
		b.r = THICK[cover]


## Is there roof over that place? A church has several, one lower than the other.
func _under(skins: Array, p: Vector3) -> bool:
	for q: Array in skins:
		var s: Soup = q[0]
		for i in range(0, s.v.size(), 3):
			var hit: Variant = Geometry3D.segment_intersects_triangle(p, p + Vector3.UP * 1.6, s.v[i], s.v[i + 1], s.v[i + 2])
			if hit != null: return true
	return false


## Cuts through triangles: [what lies behind the plane, what lies before it]. `deep`: the cut shows so much of the
## body under an upper side.
static func split(s: Soup, p: Vector3, n: Vector3, deep := 0.0) -> Array:
	var out := [Soup.new(), Soup.new()]
	var d := PackedFloat32Array()
	d.resize(3)
	for i in range(0, s.v.size(), 3):
		var ahead := 0
		for j in 3:
			d[j] = n.dot(s.v[i + j] - p)
			if d[j] > 0.0: ahead += 1
		if ahead == 0 or ahead == 3:
			var to: Soup = out[1 if ahead == 3 else 0]
			for j in 3: to.add(s.v[i + j], s.n[i + j], s.uv[i + j], s.c[i + j])
			continue
		# one corner is alone on its side
		var one := 0
		for j in 3: if (d[j] > 0.0) == (ahead == 1): one = j
		var a := i + one
		var b := i + (one + 1) % 3
		var c := i + (one + 2) % 3
		var tb := d[one] / (d[one] - d[(one + 1) % 3])
		var tc := d[one] / (d[one] - d[(one + 2) % 3])
		var lone: Soup = out[1 if ahead == 1 else 0]
		var two: Soup = out[0 if ahead == 1 else 1]
		lone.add(s.v[a], s.n[a], s.uv[a], s.c[a])
		s.mix(a, b, tb, lone)
		s.mix(a, c, tc, lone)
		s.mix(a, b, tb, two)
		two.add(s.v[b], s.n[b], s.uv[b], s.c[b])
		two.add(s.v[c], s.n[c], s.uv[c], s.c[c])
		s.mix(a, b, tb, two)
		two.add(s.v[c], s.n[c], s.uv[c], s.c[c])
		s.mix(a, c, tc, two)
		if deep > 0.0 and s.n[a].y > 0.25:
			var x := s.v[a].lerp(s.v[b], tb)
			var y := s.v[a].lerp(s.v[c], tc)
			var u := s.uv[a].lerp(s.uv[b], tb)
			var w := s.uv[a].lerp(s.uv[c], tc)
			var down := s.n[a] * -deep
			var k := Color(s.c[a].r * 0.62, s.c[a].g * 0.55, s.c[a].b * 0.42, 1.0)
			for side in 2:
				(out[side] as Soup).quad([x, y, y + down, x + down], n * (1.0 if side == 0 else -1.0), [u, w, w + Vector2(0, deep), u + Vector2(0, deep)], k)
	return out


# ---- torn wood

## The end of a broken log or trunk: long splinters round a ragged heart. `d`: the way it points, `r`: how thick the
## wood is, `long`: how far the longest reaches. uv: across and along the fibres, m; colour r: how deep between them.
static func torn(s: Soup, o: Vector3, d: Vector3, r: float, long: float, rng: RandomNumberGenerator, flat := Vector3.ZERO, thin := 1.0) -> void:
	var x := flat if flat != Vector3.ZERO else d.cross(Vector3.UP if absf(d.y) < 0.9 else Vector3.RIGHT).normalized()
	var y := d.cross(x).normalized() * thin
	# the heart: an uneven cone of short fibres
	var k := 13
	var rim: Array = []
	for i in k: rim.append([TAU * i / k, long * rng.randf_range(0.02, 0.30), rng.randf_range(0.9, 1.0)])
	var mid := o + d * long * rng.randf_range(0.05, 0.25)
	for i in k:
		var a: Array = rim[i]
		var b: Array = rim[(i + 1) % k]
		var p := o + (x * cos(a[0]) + y * sin(a[0])) * r * float(a[2]) + d * float(a[1])
		var q := o + (x * cos(b[0]) + y * sin(b[0])) * r * float(b[2]) + d * float(b[1])
		var n := (q - mid).cross(p - mid).normalized()
		if n.dot(d) < 0.0: n = -n
		_face(s, [mid, p, q], n, [Vector2(0, 0), Vector2(r * a[0], r), Vector2(r * (a[0] + TAU / k), r)], [0.35, 0.8, 0.8])
		# the skin of the log up to the ragged rim
		var pa := p - d * float(a[1])
		var qb := q - d * float(b[1])
		var side := (p + q - (o + d * float(a[1])) * 2.0).normalized()
		_face(s, [pa, p, q], side, [Vector2(r * a[0], 0), Vector2(r * a[0], a[1]), Vector2(r * (a[0] + TAU / k), b[1])], [0.9, 1.0, 1.0])
		_face(s, [pa, q, qb], side, [Vector2(r * a[0], 0), Vector2(r * (a[0] + TAU / k), b[1]), Vector2(r * (a[0] + TAU / k), 0)], [0.9, 1.0, 0.9])
	# splinters: three-sided, broad at the foot, most of them from one side of the break
	var lean := rng.randf() * TAU
	var many := int(clampf(9.0 + r * 34.0, 10.0, 30.0))
	for i in many:
		var a := lean + rng.randfn(0.0, 1.1) if i % 3 else rng.randf() * TAU
		var f := sqrt(rng.randf_range(0.12, 1.0)) * 0.93
		var foot_ := o + (x * cos(a) + y * sin(a)) * r * f
		var w := r * rng.randf_range(0.10, 0.30)
		var far := long * rng.randf_range(0.18, 1.0) * (1.0 if i % 3 else 0.6)
		var bend := (x * cos(a) + y * sin(a)) * far * rng.randf_range(-0.08, 0.22)
		var tip := foot_ + d * far + bend
		var t1 := (y * cos(a) / thin - x * sin(a)).normalized() * w
		var t2 := (x * cos(a) + y * sin(a)).normalized() * w * 0.45
		var u := rng.randf() * 3.0
		var c := [foot_ - t1, foot_ + t1, foot_ + t2 * 1.6, foot_ - t2]
		var broad := rng.randf_range(0.0, 0.45)       # some end in an edge, some in a point
		var tips := [tip - t1 * broad, tip + t1 * broad]
		for q: Array in [[c[0], c[1], tips[1], tips[0], t2], [c[1], c[0], tips[0], tips[1], -t2]]:
			var n := (q[4] as Vector3).normalized()
			_face(s, [q[0], q[1], q[2]], n, [Vector2(u, 0), Vector2(u + w * 2.0, 0), Vector2(u + w * 1.5, far)], [0.55, 0.55, 1.0])
			_face(s, [q[0], q[2], q[3]], n, [Vector2(u, 0), Vector2(u + w * 1.5, far), Vector2(u + w * 0.5, far)], [0.55, 1.0, 1.0])
		for q: Array in [[c[0], c[2], tips[0], -t1], [c[2], c[1], tips[1], t1]]:
			_face(s, [q[0], q[1], q[2]], ((q[3] as Vector3) + t2).normalized(), [Vector2(u, 0), Vector2(u + w, 0), Vector2(u + w * 0.5, far)], [0.5, 0.6, 1.0])


static func _face(s: Soup, p: Array, n: Vector3, t: Array, k: Array) -> void:
	var turn: bool = (p[1] as Vector3 - p[0]).cross(p[2] as Vector3 - p[0]).dot(n) > 0.0
	for i: int in ([0, 2, 1] if turn else [0, 1, 2]): s.add(p[i], n, t[i], Color(k[i], k[i], k[i], 1.0))


## Triangles as a mesh; ids: how many corners belong to which piece.
static func mesh_of(s: Soup, ids: PackedFloat32Array) -> ArrayMesh:
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = s.v
	a[Mesh.ARRAY_NORMAL] = s.n
	a[Mesh.ARRAY_TEX_UV] = s.uv
	a[Mesh.ARRAY_COLOR] = s.c
	if not ids.is_empty(): a[Mesh.ARRAY_CUSTOM0] = ids
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT if not ids.is_empty() else 0)
	return m
