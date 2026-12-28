class_name Internals
## What stands behind the armour: boxes for the engine, the racks, the gun and the
## men, and how a round and its splinters walk through them (internals.js).

const RESIST := {
	"engine": 55.0, "transmission": 40.0, "breech": 45.0, "fuel": 12.0, "ammo": 10.0, "crew": 6.0,
	"traverse": 22.0, "elevation": 18.0, "barrel": 18.0, "radiator": 10.0,
}
const SPALL := {
	"AP": [3, 0.3, 0.55, 1.8], "APHE": [5, 0.55, 0.75, 2.4], "APCR": [2, 0.18, 0.35, 1.2],
	"HEAT": [3, 0.12, 0.6, 2.6], "HE": [5, 0.7, 0.6, 2.0],
}
const FILLER := {"APHE": [0.6, 0.006, 0.3, 3.0], "HE": [0.8, 0.01, 0.35, 3.0]}
const FUSE := {"APHE": [1.15, 8.0], "HE": [0.3, 0.0], "HEAT": [0.18, 0.0]}
const CREW := ["driver", "gunner", "commander", "loader", "radio"]

class Box:
	var key: String
	var kind: String
	var turret: bool
	var pos: Vector3
	var half: Vector3
	func _init(k: String, d: String, f: bool, p: Vector3, h: Vector3) -> void:
		key = k; kind = d; turret = f; pos = p; half = h

static var _cache := {}


static func crew_of(spec: Dictionary) -> Array:
	return CREW.slice(0, clampi(int(spec.crew), 1, 5))


static func build(spec: Dictionary) -> Array:
	if _cache.has(spec.id): return _cache[spec.id]
	if spec.has("inside"):
		# measured on the tank itself: tools/tiger131/spec and tools/t34/spec, the sheets on the engine bay, the racks and the turret
		var own: Array = spec.inside.map(func(r: Array) -> Box: return Box.new(r[0], r[1], r[2] > 0, Spec.v3(r[3]), Spec.v3(r[4])))
		_cache[spec.id] = own
		return own
	var hull: Dictionary = spec.hull
	var t: Dictionary = spec.turret
	var h: float = hull.h
	var ln: float = hull.len
	var th: float = hull.trackH
	var w: float = hull.w
	var tw: float = t.w
	var tH: float = t.h
	var tl: float = t.len
	var mid := th + h * 0.5
	var low: float = hull.get("clear", th * 0.45)
	var roof := th + h
	var H := roof - low
	var rear_drive: bool = spec.chassis.sprocket.z < 0
	var tr_x := minf(0.55, w * 0.15)
	var eng_z := -ln * 0.23 if rear_drive else -ln * 0.33
	var eng_h := ln * 0.12 if rear_drive else ln * 0.15
	var bow := 0.0 if rear_drive else tr_x + 0.32
	var seats := {
		"driver": [false, Vector3(maxf(w * 0.24, bow), low + H * 0.5, ln * 0.3)],
		"radio": [false, Vector3(-maxf(w * 0.26, bow), low + H * 0.5, ln * 0.28)],
		"gunner": [true, Vector3(tw * 0.26, tH * 0.42 - 0.2, -tl * 0.02)],
		"loader": [true, Vector3(-tw * 0.28, tH * 0.4 - 0.2, tl * 0.05)],
		"commander": [true, Vector3(-tw * 0.2, tH * 0.52 - 0.2, -tl * 0.22)],
	}
	var crew: Array = []
	var reach := 0.0
	for role: String in crew_of(spec):
		var tur: bool = seats[role][0]
		var pos: Vector3 = seats[role][1]
		var half := Vector3(0.3, 0.55, 0.3) if tur else Vector3(0.3, 0.36, 0.3)
		if tur:
			var top := minf(pos.y + half.y, tH - 0.03)
			var bottom := maxf(pos.y - half.y, low - roof + 0.02)
			pos.y = (top + bottom) * 0.5
			half.y = (top - bottom) * 0.5
			reach = maxf(reach, absf(pos.x) + half.x)
		crew.append(Box.new("crew_" + role, "crew", tur, pos, half))
	var m: Array = []
	m.append(Box.new("engine", "engine", false, Vector3(0, low + H * 0.5, eng_z), Vector3(w * 0.2, H * 0.32, eng_h)))
	if rear_drive:
		m.append(Box.new("transmission", "transmission", false, Vector3(0, low + H * 0.42, -ln * 0.435), Vector3(w * 0.3, H * 0.38, ln * 0.055)))
	else:
		m.append(Box.new("transmission", "transmission", false, Vector3(0, low + H * 0.33, ln * 0.36), Vector3(tr_x, H * 0.3, ln * 0.1)))
	for side: float in [-1.0, 1.0]:
		m.append(Box.new("fuelL" if side < 0 else "fuelR", "fuel", false, Vector3(side * w * 0.33, mid - h * 0.2, eng_z + ln * 0.05), Vector3(w * 0.09, h * 0.24, ln * 0.13)))
	var rin := minf(w * 0.38, maxf(w * 0.15, reach + 0.03))
	var rout := w * 0.45
	for side: float in [-1.0, 1.0]:
		m.append(Box.new("ammoHullL" if side < 0 else "ammoHullR", "ammo", false, Vector3(side * (rin + rout) * 0.5, mid, ln * 0.06), Vector3((rout - rin) * 0.5, h * 0.34, ln * 0.16)))
	m.append(Box.new("ammoFloor", "ammo", false, Vector3(0, low + 0.17, t.offZ), Vector3(minf(tw * 0.34, w * 0.25), 0.15, minf(tl * 0.24, ln * 0.11))))
	m.append(Box.new("radiator", "radiator", false, Vector3(0, th + h * 0.82, -ln * 0.43), Vector3(w * 0.3, h * 0.15, ln * 0.06)))
	m.append(Box.new("breech", "breech", true, Vector3(0, tH * 0.5, tl * 0.05), Vector3(tw * 0.16, tH * 0.32, tl * 0.22)))
	var gl: float = spec.gunLen
	m.append(Box.new("barrel", "barrel", true, Vector3(0, tH * 0.48, tl * 0.3 + gl * 0.45), Vector3(0.12, 0.12, gl * 0.45 + tl * 0.2)))
	m.append(Box.new("traverse", "traverse", true, Vector3(tw * 0.3, tH * 0.13, tl * 0.08), Vector3(tw * 0.12, tH * 0.13, tl * 0.1)))
	m.append(Box.new("elevation", "elevation", true, Vector3(-tw * 0.21, tH * 0.3, tl * 0.17), Vector3(tw * 0.1, tH * 0.15, tl * 0.09)))
	if tl > 2.6:
		m.append(Box.new("ammoTurret", "ammo", true, Vector3(0, tH * 0.5, -tl * 0.34), Vector3(tw * 0.28, tH * 0.32, tl * 0.13)))
	if spec.has("hitBox"):
		var back: float = spec.hitBox.hull.min[2] + 0.07
		for b: Box in m:
			if b.turret: continue
			var past := back - (b.pos.z - b.half.z)
			if past <= 0: continue
			if b.kind == "radiator": b.pos.z += past
			else:
				b.pos.z += past / 2
				b.half.z -= past / 2
	m.append_array(crew)
	_cache[spec.id] = m
	return m


static func ray_box(o: Vector3, d: Vector3, c: Vector3, h: Vector3) -> float:
	var t0 := 0.0
	var t1 := INF
	for i in 3:
		var lo := c[i] - h[i]
		var hi := c[i] + h[i]
		if absf(d[i]) < 1e-9:
			if o[i] < lo or o[i] > hi: return -1.0
			continue
		var a := (lo - o[i]) / d[i]
		var b := (hi - o[i]) / d[i]
		if a > b:
			var x := a
			a = b
			b = x
		t0 = maxf(t0, a)
		t1 = minf(t1, b)
		if t0 > t1: return -1.0
	return t0


static func pivot(spec: Dictionary) -> Vector3:
	return Vector3(0, spec.hull.trackH + spec.hull.h, spec.turret.offZ)


static func to_turret(v: Vector3, yaw: float) -> Vector3:
	return v.rotated(Vector3.UP, -yaw)


static func trace(spec: Dictionary, o: Vector3, d: Vector3, yaw: float, budget: float, far := INF) -> Array:
	var met: Array = []
	var to := to_turret(o - pivot(spec), yaw)
	var td := to_turret(d, yaw)
	for b: Box in build(spec):
		var t := ray_box(to if b.turret else o, td if b.turret else d, b.pos, b.half)
		if t >= 0.0 and t <= far: met.append([t, b])
	met.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var out: Array = []
	var left := budget
	for r: Array in met:
		if left <= 0.0: break
		var b: Box = r[1]
		out.append({"key": b.key, "kind": b.kind, "t": r[0], "energy": left})
		left -= RESIST[b.kind]
	return out


static func in_engine_bay(spec: Dictionary, p: Vector3) -> bool:
	if p.y >= spec.hull.trackH + spec.hull.h: return false
	var front := -INF
	for b: Box in build(spec): if b.key == "engine" or spec.has("inside") and b.kind == "fuel" and b.pos.z < -0.5: front = maxf(front, b.pos.z + b.half.z)
	return p.z < front


static func _gap(p: Vector3, b: Box) -> float:
	return ((p - b.pos).abs() - b.half).max(Vector3.ZERO).length()


static func _shielded(spec: Dictionary, a: Vector3, b: Vector3) -> bool:
	for m: Box in build(spec):
		if m.kind != "engine" and m.kind != "transmission": continue
		var t := ray_box(a, b - a, m.pos, m.half)
		if t >= 0.0 and t < 1.0 - 1e-6: return true
	return false


## Everything a bursting charge at `p` (hull frame) reaches within `far` metres.
static func burst(spec: Dictionary, p: Vector3, yaw: float, far: float) -> Array:
	var out: Array = []
	if in_engine_bay(spec, p):
		for b: Box in build(spec):
			if b.turret or not b.kind in ["engine", "radiator", "fuel"]: continue
			var d := _gap(p, b)
			if d <= far: out.append({"key": b.key, "kind": b.kind, "d": d})
		return out
	var piv := pivot(spec)
	var tp := to_turret(p - piv, yaw)
	for b: Box in build(spec):
		if b.kind == "crew":
			var q := tp if b.turret else p
			var d := _gap(q, b)
			if d > far: continue
			if d > 0.0:
				var near := q.clamp(b.pos - b.half, b.pos + b.half)
				if _shielded(spec, p, near.rotated(Vector3.UP, yaw) + piv if b.turret else near):
					d = q.distance_to(b.pos)
					if d > far or _shielded(spec, p, b.pos.rotated(Vector3.UP, yaw) + piv if b.turret else b.pos): continue
			out.append({"key": b.key, "kind": b.kind, "d": d})
		elif b.kind == "engine" or b.kind == "transmission":
			if _gap(p, b) == 0.0: out.append({"key": b.key, "kind": b.kind, "d": 0.0})
	return out


static func cone(rng: RandomNumberGenerator, dir: Vector3, count: int, spread: float) -> Array:
	var a := dir.cross(Vector3.RIGHT if absf(dir.y) > 0.9 else Vector3.UP).normalized()
	var b := dir.cross(a).normalized()
	var out: Array = []
	for i in count:
		var g := rng.randf() * TAU
		var r := tan(spread * sqrt(rng.randf()))
		out.append((dir + a * cos(g) * r + b * sin(g) * r).normalized())
	return out
