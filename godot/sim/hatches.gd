class_name Hatches extends RefCounted
## The lids that can stand in the way of the barrel, and the men in them. The driver's and
## the radio operator's lids swing up on hinges by the hull's sides and stand higher than the
## barrel lies; the engine deck's opens towards the rear. Sizes measured on the model
## (tests/hatches.gd holds them against it).

## The lid of the cupola as it stands open, in the turret's frame, measured on the model: middle, the way of its hinge,
## the way it faces, half its width and height. No bullet goes through it: the T-34's stands before its man like a shield.
const SHIELD := {
	"tiger": [Vector3(0.224, 1.393, -0.315), Vector3(-0.309, 0, -0.951), Vector3(-0.930, -0.208, 0.302), Vector2(0.27, 0.27)],
	"t34": [Vector3(0.371, 1.222, -0.377), Vector3(1, 0, 0), Vector3(0, -0.139, 0.990), Vector2(0.286, 0.166)],
}
const SWING := 0.7        ## s from shut to open
const THICK := 0.035      ## half of what a plate and its ribs take
## For each tank: the lids, whose they are, and
## plates: hinge, axis, angle open, the plate itself: middle, half sizes, the way its length runs, round or not. Hull frame.
## men: with head and shoulders out: from, to, how wide. Those in the turret turn with it.
## gun: as it sweeps, in its own frame: from, to, radius (sleeve, barrel, muzzle).
const BOOK := {
	"tiger": {
		"lids": ["cupola_lid", "loader_lid", "lid_driver", "lid_radio", "deck_hatch"],
		"of": {"commander": "cupola_lid", "loader": "loader_lid", "driver": "lid_driver", "radio": "lid_radio"},
		"plates": {
			"lid_driver": {"p": Vector3(1.192, 1.832, 1.916), "a": Vector3(0, 0, -1), "open": 100.0, "mid": Vector3(0.905, 1.86, 1.982), "half": Vector2(0.285, 0.346), "v": Vector3(0, 0, 1), "round": true},
			"lid_radio": {"p": Vector3(-1.192, 1.832, 1.916), "a": Vector3(0, 0, 1), "open": 100.0, "mid": Vector3(-0.905, 1.86, 1.982), "half": Vector2(0.285, 0.346), "v": Vector3(0, 0, 1), "round": true},
			"deck_hatch": {"p": Vector3(0, 1.828, -2.125), "a": Vector3(1, 0, 0), "open": -72.0, "mid": Vector3(0, 1.86, -1.555), "half": Vector2(0.53, 0.57), "v": Vector3(0, 0, 1), "round": false},
		},
		"men": {"driver": [Vector3(0.9, 1.9, 1.94), Vector3(0.9, 2.42, 1.94), 0.19], "radio": [Vector3(-0.9, 1.9, 1.94), Vector3(-0.9, 2.42, 1.94), 0.19]},
		"gun": [[0.35, 1.2, 0.20], [1.2, 3.7, 0.115], [3.7, 4.14, 0.142]],
	},
	# the machine gunner has no lid of his own: he leaves through the driver's or the floor
	"t34": {
		"lids": ["cupola_lid", "loader_lid", "lid_driver", "deck_hatch", "rear_hatch"],
		"of": {"commander": "cupola_lid", "loader": "loader_lid", "driver": "lid_driver"},
		"plates": {
			"lid_driver": {"p": Vector3(0.278, 1.4217, 1.7077), "a": Vector3(-1, 0, 0), "open": 62.0, "mid": Vector3(0.279, 1.274, 1.867), "half": Vector2(0.279, 0.318), "v": Vector3(0, -0.568, 0.823), "round": false},
			"deck_hatch": {"p": Vector3(0, 1.6895, -1.542), "a": Vector3(1, 0, 0), "open": -70.0, "mid": Vector3(0, 1.682, -1.27), "half": Vector2(0.241, 0.281), "v": Vector3(0, 0.05, 0.999), "round": false},
		},
		"men": {},
		"gun": [[0.3, 0.75, 0.19], [0.75, 1.9, 0.10], [1.9, 3.62, 0.081]],
	},
}

var lids: Array           ## the names, as in BOOK
var of: Dictionary
var plates: Dictionary
var men: Dictionary
var gun: Array
var k := {}               ## lid -> 0 shut .. 1 open
var want := {}
var out := {}             ## role -> his head is out
var fast: Array = []      ## lids a blow has jammed: they stay as they are
var stuck := ""           ## the lid the barrel is in the way of
var shutting := false     ## and it was coming down, not up
var jam := ""             ## what the gun has run up against
var _turret := Vector3.ZERO
var _gun := Vector3.ZERO
var _rim := {}


func _init(spec: Dictionary, id: String) -> void:
	lids = BOOK[id].lids
	of = BOOK[id].of
	plates = BOOK[id].plates
	men = BOOK[id].men
	gun = BOOK[id].gun
	for l: String in lids:
		k[l] = 0.0
		want[l] = 0.0
	_turret = Spec.v3(spec.at.turret)
	_gun = Spec.v3(spec.at.gun)
	for l: String in plates:
		var q: Dictionary = plates[l]
		var pts: Array = []
		for i in 20:
			var u := Vector2.from_angle(TAU * i / 20.0)
			if not q.round: u /= maxf(absf(u.x), absf(u.y))
			for r: float in [1.0, 0.5]: pts.append(q.mid + (Vector3(u.x * q.half.x, 0, 0) + q.v * u.y * q.half.y) * r)
		_rim[l] = pts


func _barrel(yaw: float, pitch: float) -> Transform3D:
	var t := Transform3D(Basis(Vector3.UP, yaw), _turret)
	return t * Transform3D(Basis(Vector3.RIGHT, -pitch), _gun)


## How deep the gun would lie in a lid that is open by `share` (metres, 0: clear).
func _in_lid(g: Transform3D, l: String, share: float) -> float:
	var q: Dictionary = plates[l]
	var turn := Basis(q.a, deg_to_rad(q.open) * smoothstep(0.0, 1.0, share))
	var inv := g.affine_inverse()
	var deep := 0.0
	for p: Vector3 in _rim[l]:
		var w: Vector3 = inv * (turn * (p - q.p) + q.p)
		for s: Array in gun:
			if w.z < s[0] - 0.05 or w.z > s[1] + 0.05: continue
			deep = maxf(deep, float(s[2]) + THICK - Vector2(w.x, w.y).length())
	return deep


func _in_man(g: Transform3D, role: String) -> float:
	var m: Array = men[role]
	var deep := 0.0
	for s: Array in gun:
		var c := Geometry3D.get_closest_points_between_segments(g * Vector3(0, 0, s[0]), g * Vector3(0, 0, s[1]), m[0], m[1])
		deep = maxf(deep, float(s[2]) + float(m[2]) - c[0].distance_to(c[1]))
	return deep


## What the gun would strike lying so: [name, how deep], or ["", 0].
func strikes(yaw: float, pitch: float) -> Array:
	var worst := ["", 0.0]
	var g := _barrel(yaw, pitch)
	for l: String in plates:
		if k[l] <= 0.02: continue
		var d := _in_lid(g, l, k[l])
		if d > worst[1]: worst = [l, d]
	for r: String in men:
		if not out.get(r, false): continue
		var d := _in_man(g, r)
		if d > worst[1]: worst = [r, d]
	return worst


## Where the gun gets to on its way from one lay to the next: it stops at what it meets,
## but may always back away from it.
func pass_(yaw: float, pitch: float, to_yaw: float, to_pitch: float) -> Array:
	jam = ""
	var busy := out.values().has(true)
	for l: String in plates: busy = busy or k[l] > 0.02
	if not busy: return [to_yaw, to_pitch]
	var now: float = strikes(yaw, pitch)[1]
	var got := [yaw, pitch]          # not a Vector2: that would round the angles off
	var a := strikes(to_yaw, pitch)
	if a[1] <= maxf(0.0, now - 1e-6): got[0] = to_yaw
	else: jam = a[0]
	var b := strikes(got[0], to_pitch)
	if b[1] <= maxf(0.0, float(strikes(got[0], pitch)[1]) - 1e-6): got[1] = to_pitch
	elif jam == "": jam = b[0]
	return got


## Swing the lids. One that comes up under the barrel goes no further than that. One that is to
## come down waits until its whole way is free, and then goes by itself: if it followed the
## barrel down it would catch behind the step of the sleeve, and neither could move again.
func step(dt: float, yaw: float, pitch: float) -> void:
	stuck = ""
	for l: String in lids:
		if l in fast: continue
		var to := move_toward(k[l], want[l], dt / SWING)
		if to != k[l] and plates.has(l):
			var g := _barrel(yaw, pitch)
			var down: bool = to < k[l]
			if _in_lid(g, l, to) > 0.0 or down and _barred(g, l, to):
				stuck = l
				shutting = down
				continue
		k[l] = to


## Does the barrel lie anywhere on the lid's way down from there?
func _barred(g: Transform3D, l: String, from: float) -> bool:
	for i in 8: if _in_lid(g, l, from * i / 8.0) > 0.0: return true
	return false


## A lid is coming down: where the gunner keeps the gun meanwhile (NAN: nothing asks for it).
## Without it a gun that had come to rest against the lid held it open for good.
func aside(yaw: float, pitch: float) -> float:
	for l: String in plates:
		if want[l] > 0.0 or k[l] <= 0.0 or l in fast: continue
		if not _barred(_barrel(yaw, pitch), l, k[l]): return yaw
		return signf(yaw) * PI * 0.5 if l == "deck_hatch" else 0.0
	return NAN


## Where the open lid stands in a bullet's way, both ends in the turret's frame: 0..1 of it, or -1.
static func shield(id: String, a: Vector3, b: Vector3) -> float:
	var q: Array = SHIELD[id]
	var n: Vector3 = q[2]
	var way := (b - a).dot(n)
	if absf(way) < 1e-6: return -1.0
	var t := (q[0] as Vector3 - a).dot(n) / way
	if t < 0.0 or t > 1.0: return -1.0
	var p := a.lerp(b, t) - (q[0] as Vector3)
	var half: Vector2 = q[3]
	return t if Vector2(p.dot(q[1]) / half.x, p.dot((q[1] as Vector3).cross(n)) / half.y).length() < 1.0 else -1.0


## Can he put his head out, and has he?
func up(role: String) -> bool:
	return out.get(role, false) and float(k[of[role]]) > 0.85


## Ask for a lid; the man goes out once it stands open.
func open(role: String, on: bool) -> void:
	want[of[role]] = 1.0 if on else 0.0
	if not on: out[role] = false


## The man follows his lid out, unless the barrel lies where his head would be.
func climb(role: String, yaw: float, pitch: float) -> void:
	if float(k[of[role]]) < 0.85 or out.get(role, false): return
	if men.has(role) and _in_man(_barrel(yaw, pitch), role) > 0.0:
		stuck = of[role]
		shutting = false
		return
	out[role] = true


func count() -> int:
	return lids.filter(func(l: String) -> bool: return not l in ["deck_hatch", "rear_hatch"] and k[l] > 0.5).size()
