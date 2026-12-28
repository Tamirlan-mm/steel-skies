class_name Spec
## The numbers a tank runs on (data/tanks.json, written out of the old game).

static var _all: Dictionary = {}


static func all() -> Dictionary:
	if _all.is_empty():
		_all = JSON.parse_string(FileAccess.get_file_as_string("res://data/tanks.json"))
	return _all


static func of(id: String) -> Dictionary:
	return all()[id]


static func mg(type: String) -> Dictionary:
	return all().mg[type]


static func v3(a: Variant) -> Vector3:
	return Vector3(a[0], a[1], a[2]) if a is Array else Vector3(a.x, a.y, a.z)


static func num(d: Dictionary, key: String, other: float) -> float:
	return float(d[key]) if d.has(key) and d[key] != null else other


## What the ground gives the tracks: grip, top speed, steering, rolling resistance.
const SURFACES := {
	"firm": [1.0, 1.0, 1.0, 1.0],
	"meadow": [1.0, 1.0, 1.0, 1.0],
	"dirt": [0.92, 0.97, 0.95, 1.12],
	"mud": [0.6, 0.7, 0.65, 1.6],
	"rock": [1.05, 0.95, 1.05, 1.15],
}
