class_name Armour
## Plate against shell: the old game's sums, one to one (tanks.js, tankEntity.js solvePlate).

const PEN_SCATTER := 0.05
## angle from the plate's normal where a round starts to skid, and where it always does
const RICOCHET := {
	"AP": [1.19, 1.36], "APHE": [1.19, 1.36], "APCR": [1.13, 1.26], "HEAT": [1.36, 1.48], "HE": [1.4, 1.52],
}
const NORMALIZATION := {"AP": 0.07, "APHE": 0.07, "APCR": 0.035, "HEAT": 0.0, "HE": 0.0}


static func pen_at(shell: Dictionary, dist: float, roll: float = 0.0) -> float:
	var kind: String = shell.kind
	var falloff := 0.0 if kind == "HE" or kind == "HEAT" else 0.4 if kind == "APCR" else 0.25
	return shell.pen * (1.0 - minf(dist, 1500.0) / 1500.0 * falloff) * (1.0 + roll * PEN_SCATTER)


static func plate_normal(zone: String, slope_deg: float, local_dir: Vector3) -> Vector3:
	var s := deg_to_rad(slope_deg)
	match zone:
		"front": return Vector3(0, sin(s), cos(s))
		"rear": return Vector3(0, sin(s), -cos(s))
		"top": return Vector3.UP
		"bottom": return Vector3.DOWN
	return Vector3(-cos(s) if local_dir.x > 0 else cos(s), sin(s), 0)


static func zone_of(n: Vector3) -> String:
	var a := n.abs()
	if a.z >= a.x and a.z >= a.y: return "front" if n.z > 0 else "rear"
	if a.y >= a.x: return "top" if n.y > 0 else "bottom"
	return "side"


## Thickness, face and normal of the plate that was struck, in the frame of its part.
static func face(spec: Dictionary, turret: bool, zone: String, p: Vector3, dir: Vector3, with_point := true) -> Dictionary:
	var a: Dictionary = spec.armor
	var key := "top" if zone == "bottom" else zone
	var plates: Dictionary = a.turret if turret else a.hull
	var slopes: Dictionary = a.get("turretSlope" if turret else "hullSlope", {})
	var thick: float = plates.get(key, plates.get("side", 25.0))
	var slope: float = slopes.get(key, 0.0)
	var name := key
	if turret and key == "front":
		var t: Dictionary = spec.turret
		var mz: Dictionary = a.get("mantletZone", {"x0": -t.w * 0.24, "x1": t.w * 0.24, "y0": t.h * 0.16, "y1": t.h * 0.86})
		var on: bool = with_point and p.x > mz.x0 and p.x < mz.x1 and p.y > mz.y0 and p.y < mz.y1
		if on and a.has("mantlet"):
			thick = a.mantlet
			slope = a.get("mantletSlope", 0.0)
			name = "mantlet"
		elif not on and a.has("turretCheek"):
			thick = a.turretCheek
			name = "cheek"
	return {"thickness": thick, "face": name, "normal": plate_normal(zone, slope, dir)}


## The whole meeting of one round with one plate. `roll` is -1..1, the round-to-round scatter.
static func solve(spec: Dictionary, turret: bool, zone: String, p: Vector3, dir: Vector3, shell: Dictionary, dist: float, roll := 0.0, facing := Vector3.ZERO) -> Dictionary:
	var kind: String = shell.kind
	var plate := face(spec, turret, zone, p, dir)
	if facing != Vector3.ZERO: plate.normal = facing      # as the plate really stands where it was struck
	var armor: float = plate.thickness
	var impact := acos(clampf(absf(dir.dot(plate.normal)), 0.0, 1.0))
	var overmatch: bool = shell.caliber >= armor * 3.0
	var band: Array = RICOCHET.get(kind, RICOCHET.AP)
	var norm: float = impact if overmatch else NORMALIZATION.get(kind, 0.05)
	return {
		"kind": kind, "armor": armor, "face": plate.face, "normal": plate.normal, "impact": impact, "overmatch": overmatch,
		"ricochet": 0.0 if overmatch else clampf((impact - band[0]) / maxf(1e-4, band[1] - band[0]), 0.0, 1.0),
		"eff_armor": armor / maxf(0.2, cos(maxf(0.0, impact - norm))),
		"eff_pen": pen_at(shell, 0.0 if kind == "HE" or kind == "HEAT" else dist, roll),
	}


## What the sight may promise: 'yes', 'maybe', 'no' or 'ricochet'.
static func verdict(s: Dictionary) -> String:
	var ratio: float = s.eff_pen / s.eff_armor if s.eff_armor > 0.0 else INF
	if s.ricochet >= 0.5: return "ricochet"
	if ratio < 1.0 - PEN_SCATTER * 2.0: return "no"
	if ratio >= 1.0 + PEN_SCATTER * 2.0 and s.ricochet <= 0.15: return "yes"
	return "maybe"


## A segment against a box in the box's frame: x = share of the way (-1 = missed), normal in `out[0]`.
static func segment_box(a: Vector3, b: Vector3, lo: Vector3, hi: Vector3, out: Array) -> float:
	var t0 := 0.0
	var t1 := 1.0
	var axis := -1
	var sgn := 0.0
	for i in 3:
		var o := a[i]
		var d := b[i] - o
		if absf(d) < 1e-9:
			if o < lo[i] or o > hi[i]: return -1.0
			continue
		var n := (lo[i] - o) / d
		var f := (hi[i] - o) / d
		var s := -1.0
		if n > f:
			var x := n
			n = f
			f = x
			s = 1.0
		if n > t0:
			t0 = n
			axis = i
			sgn = s
		t1 = minf(t1, f)
		if t0 > t1: return -1.0
	if axis < 0: return -1.0
	var v := Vector3.ZERO
	v[axis] = sgn
	out[0] = v
	return t0
