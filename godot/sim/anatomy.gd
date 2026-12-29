class_name Anatomy extends RefCounted
## What stands behind the armour of one kind of tank, part by part: boxes, cylinders and capsules in
## the places they have in the tank itself (tools/godot/anatomy.py; measured on Tiger 131 and T-34-85
## No. 340 as they stand in the game), each with the work it does. And what a line through all that meets.

enum Shape {BOX, CAP, CYL}

class Part:
	var unit: String          ## pieces of one thing have one name
	var fn: String            ## the work it does: see Works
	var frame: int            ## 0 hull, 1 turret, 2 gun, 3 what runs back with the gun; 2 and 3 as the gun lies level
	var shape: int
	var a: Vector3            ## of a box the middle, else one end
	var b: Vector3            ## of a box the half sides, else the other end
	var r := 0.0
	var turn := Basis.IDENTITY   ## of a box: from the frame into its own axes
	var mid: Vector3
	var reach: float

class Heap:
	var mid: Vector3
	var reach: float
	var parts: Array[Part]

const HEAP := 9
static var _known := {}

var id: String
var units := {}             ## unit -> [fn, name]
var parts: Array[Part] = []
var of := {}                ## unit -> its parts
var men := {}               ## role -> his parts as he sits
var poses := {}             ## "loader_bent" and the like -> the parts of that man
var case_len := 0.6         ## m of a round that are cartridge case
var long := {}              ## kind of round -> its length
var litres := {}
var pivot: Vector3
var gun: Vector3
var _heaps := [[], [], [], []]


static func about(spec: Dictionary) -> Anatomy:
	if not _known.has(spec.id): _known[spec.id] = Anatomy.new(spec)
	return _known[spec.id]


func _init(spec: Dictionary) -> void:
	id = spec.id
	pivot = Internals.pivot(spec)
	gun = Spec.v3(spec.at.gun)
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/anatomy_%s.json" % id))
	units = d.units
	case_len = d["case"]
	long = d.rounds
	litres = d.litres
	var lists := [[], [], [], []]
	for q: Array in d.parts:
		var p := _part(q)
		parts.append(p)
		if not of.has(p.unit): of[p.unit] = []
		of[p.unit].append(p)
		if p.fn == "crew":
			var role := role_of(p.unit)
			if not men.has(role): men[role] = []
			men[role].append(p)
		else: lists[p.frame].append(p)
	for k: String in d.poses: poses[k] = (d.poses[k] as Array).map(func(q: Array) -> Part: return _part(q))
	for f in 4: _pile(lists[f], _heaps[f])


func _part(q: Array) -> Part:
	var p := Part.new()
	p.unit = q[0]
	p.fn = units[q[0]][0]
	p.frame = q[1]
	p.shape = q[2]
	p.a = Spec.v3(q[3])
	p.b = Spec.v3(q[4])
	if p.shape == Shape.BOX:
		if q.size() > 5: p.turn = Basis(Quaternion(q[5][0], q[5][1], q[5][2], q[5][3]).normalized()).inverse()
		p.mid = p.a
		p.reach = p.b.length()
	else:
		p.r = q[5]
		p.mid = (p.a + p.b) * 0.5
		p.reach = p.a.distance_to(p.b) * 0.5 + p.r * (1.0 if p.shape == Shape.CAP else 1.0)
	return p


## Those that stand close together in heaps, so that a line need not ask every one of them.
func _pile(list: Array, into: Array) -> void:
	if list.is_empty(): return
	var lo := (list[0] as Part).mid
	var hi := lo
	for p: Part in list:
		lo = lo.min(p.mid)
		hi = hi.max(p.mid)
	if list.size() > HEAP and hi != lo:
		var ax := (hi - lo).max_axis_index()
		list.sort_custom(func(a: Part, b: Part) -> bool: return a.mid[ax] < b.mid[ax])
		_pile(list.slice(0, list.size() / 2), into)
		_pile(list.slice(list.size() / 2), into)
		return
	var h := Heap.new()
	h.mid = (lo + hi) * 0.5
	for p: Part in list:
		h.parts.append(p)
		h.reach = maxf(h.reach, h.mid.distance_to(p.mid) + p.reach)
	into.append(h)


static func role_of(unit: String) -> String:
	return unit.get_slice("_", 1)


## "head", "chest", "belly", "arm_l" ...
static func limb_of(unit: String) -> String:
	return unit.substr(6 + role_of(unit).length())


func name_of(unit: String) -> String:
	return units[unit][1] if units.has(unit) else unit


# ---- the frames

## From the hull's frame into that of a part, with turret and gun as they stand. `stand`: {yaw, pitch, recoil}
func into(frame: int, p: Vector3, stand: Dictionary) -> Vector3:
	if frame == 0: return p
	var q := (p - pivot).rotated(Vector3.UP, -float(stand.yaw))
	if frame == 1: return q
	q = gun + (q - gun).rotated(Vector3.RIGHT, float(stand.get("pitch", 0.0)))
	return q if frame == 2 else q - Vector3(0, 0, float(stand.get("recoil", 0.0)))


func turned(frame: int, d: Vector3, stand: Dictionary) -> Vector3:
	if frame == 0: return d
	var q := d.rotated(Vector3.UP, -float(stand.yaw))
	return q if frame == 1 else q.rotated(Vector3.RIGHT, float(stand.get("pitch", 0.0)))


func back(frame: int, p: Vector3, stand: Dictionary) -> Vector3:
	if frame == 0: return p
	var q := p
	if frame == 3: q += Vector3(0, 0, float(stand.get("recoil", 0.0)))
	if frame >= 2: q = gun + (q - gun).rotated(Vector3.RIGHT, -float(stand.get("pitch", 0.0)))
	return q.rotated(Vector3.UP, float(stand.yaw)) + pivot


# ---- what a line meets

## All that lies on the line, the nearest first: [t, part, by how much it goes past (0: through it)].
## `w0`, `w1`: how thick the line is at its start and what it gains with every metre; only men and
## thin things are met by what goes past.
func along(o: Vector3, d: Vector3, far: float, stand: Dictionary, w0 := 0.0, w1 := 0.0) -> Array:
	var met: Array = []
	var os: Array = []
	var ds: Array = []
	for f in 4:
		os.append(into(f, o, stand))
		ds.append(turned(f, d, stand))
	var wide := w0 + w1 * minf(far, 4.0)
	for f in 4:
		var a: Vector3 = os[f]
		var v: Vector3 = ds[f]
		for h: Heap in _heaps[f]:
			var t := clampf((h.mid - a).dot(v), 0.0, far)
			if (a + v * t).distance_squared_to(h.mid) > (h.reach + wide) ** 2: continue
			for p: Part in h.parts: _ask(p, a, v, far, w0, w1, met)
	var how: Dictionary = stand.get("men", {})
	for role: String in men:
		if how.get(role, "") == "away": continue
		for p: Part in poses.get(how.get(role, ""), men[role]): _ask(p, os[p.frame], ds[p.frame], far, w0, w1, met)
	met.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	return met


func _ask(p: Part, o: Vector3, d: Vector3, far: float, w0: float, w1: float, met: Array) -> void:
	var t := clampf((p.mid - o).dot(d), 0.0, far)
	var w := w0 + w1 * t
	if (o + d * t).distance_squared_to(p.mid) > (p.reach + w) ** 2: return
	if p.shape == Shape.BOX:
		t = Internals.ray_box(p.turn * (o - p.a), p.turn * d, Vector3.ZERO, p.b)
		if t >= 0.0 and t <= far: met.append([t, p, 0.0])
		elif p.reach < 0.12 and w > 0.0 and t < 0.0:
			t = clampf((p.a - o).dot(d), 0.0, far)
			met.append([t, p, 0.5])
		return
	if p.shape == Shape.CYL and p.r > 0.06:
		t = ray_drum(o, d, p.a, p.b, p.r)
		if t >= 0.0 and t <= far: met.append([t, p, 0.0])
		return
	var n := near(o, d, far, p.a, p.b)
	var gap := n.y - p.r
	if gap <= 0.0: met.append([maxf(0.0, n.x - sqrt(p.r * p.r - n.y * n.y)), p, 0.0])
	elif gap < w0 + w1 * n.x and (p.fn == "crew" or p.r < 0.05): met.append([n.x, p, gap / (w0 + w1 * n.x)])


## Where a line comes nearest to a rod from a to b: (how far along the line, how near).
static func near(o: Vector3, d: Vector3, far: float, a: Vector3, b: Vector3) -> Vector2:
	var u := b - a
	var r := o - a
	var uu := maxf(1e-9, u.dot(u))
	var ud := u.dot(d)
	var ur := u.dot(r)
	var dr := d.dot(r)
	var den := uu - ud * ud
	var t := clampf((ud * ur - uu * dr) / den, 0.0, far) if den > 1e-9 else 0.0
	var s := clampf((ur + ud * t) / uu, 0.0, 1.0)
	t = clampf((a + u * s - o).dot(d), 0.0, far)
	return Vector2(t, (o + d * t).distance_to(a + u * s))


## How far to a drum with flat ends; -1 when past it.
static func ray_drum(o: Vector3, d: Vector3, a: Vector3, b: Vector3, rad: float) -> float:
	var ln := a.distance_to(b)
	var u := (b - a) / maxf(1e-6, ln)
	var m := o - a
	var mu := m.dot(u)
	var du := d.dot(u)
	var t0 := 0.0
	var t1 := INF
	if absf(du) < 1e-9:
		if mu < 0.0 or mu > ln: return -1.0
	else:
		var x := -mu / du
		var y := (ln - mu) / du
		t0 = maxf(t0, minf(x, y))
		t1 = minf(t1, maxf(x, y))
	var mp := m - u * mu
	var dp := d - u * du
	var qa := dp.dot(dp)
	var qc := mp.dot(mp) - rad * rad
	if qa < 1e-9:
		if qc > 0.0: return -1.0
	else:
		var qb := mp.dot(dp)
		var disc := qb * qb - qa * qc
		if disc < 0.0: return -1.0
		disc = sqrt(disc)
		t0 = maxf(t0, (-qb - disc) / qa)
		t1 = minf(t1, (-qb + disc) / qa)
	return t0 if t0 <= t1 else -1.0


## The parts of a man as he stands now.
func body(role: String, stand: Dictionary) -> Array:
	return poses.get(stand.get("men", {}).get(role, ""), men.get(role, []))


## How far the nearest of him is from a place in the hull's frame.
func gap(role: String, p: Vector3, stand: Dictionary) -> float:
	var least := INF
	for q: Part in body(role, stand):
		var at := into(q.frame, p, stand)
		var u := q.b - q.a
		var s := clampf((at - q.a).dot(u) / maxf(1e-9, u.dot(u)), 0.0, 1.0)
		least = minf(least, at.distance_to(q.a + u * s) - q.r)
	return maxf(0.0, least)


## The middle of a thing, or of a man, in the hull's frame.
func place(unit: String, stand: Dictionary) -> Vector3:
	var list: Array = of.get(unit, [])
	if unit.begins_with("crew_"):
		var role := role_of(unit)
		list = body(role, stand).filter(func(q: Part) -> bool: return q.unit == unit or unit == "crew_" + role)
	if list.is_empty(): return Vector3.ZERO
	var sum := Vector3.ZERO
	for q: Part in list: sum += back(q.frame, q.mid, stand)
	return sum / list.size()
