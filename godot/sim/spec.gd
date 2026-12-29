class_name Spec
## The numbers a tank runs on: shapes, plates and rounds out of the old game
## (data/tanks.json), and how it drives, lays and loads out of documents (data/real.json,
## each with its source).

## The rounds as the men call them.
const ROUNDS := {"AP": "бронебойный", "HE": "осколочный", "APCR": "подкалиберный", "APHE": "каморный"}

static var _all: Dictionary = {}


## What a tank carries, in the order of the keys Z, X, V: solid shot, high explosive, the other one.
static func rounds(id: String) -> Array:
	var list := ["AP", "HE"]
	for k: String in of(id).shells: if not list.has(k): list.append(k)
	return list


static func all() -> Dictionary:
	if _all.is_empty():
		_all = JSON.parse_string(FileAccess.get_file_as_string("res://data/tanks.json"))
		var real: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/real.json"))
		for id: String in ["tiger", "t34"]:
			_all[id].merge(real[id], true)
			for k: String in real[id].bow: _all[id].mgMounts.hull[k] = real[id].bow[k]
			for k: String in real[id].counts: _all[id].shells[k].count = real[id].counts[k]
	return _all


static func of(id: String) -> Dictionary:
	return all()[id]


static func mg(type: String) -> Dictionary:
	return all().mg[type]


static func v3(a: Variant) -> Vector3:
	return Vector3(a[0], a[1], a[2]) if a is Array else Vector3(a.x, a.y, a.z)


static func num(d: Dictionary, key: String, other: float) -> float:
	return float(d[key]) if d.has(key) and d[key] != null else other


## What the ground gives the tracks: grip (share of the weight they can pull), how much of
## the weight it takes to roll, and the drag of slewing the tracks sideways.
const SURFACES := {
	"firm": [0.9, 0.045, 0.6],
	"meadow": [0.85, 0.08, 0.7],
	"dirt": [0.82, 0.05, 0.62],
	"plough": [0.7, 0.11, 0.75],
	"mud": [0.5, 0.15, 0.5],
	"rock": [0.75, 0.055, 0.65],
}
