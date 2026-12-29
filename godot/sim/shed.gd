class_name Shed extends RefCounted
## The track that has come apart, as far as the tank feels it: its wheels run off the end of the band
## and come down on the ground by the thickness of a link. The band itself is seen in view/thrown_track.gd.

const LONG := 12.5              ## m of track on either tank
const EASE := 0.35              ## m over which a wheel comes down from the last link

var t: Tank
var out := [false, false]
var ran := [0.0, 0.0]           ## m that side has rolled since it broke
var fore := [0.0, 0.0]          ## z in the hull's frame up to which the band lay before the wheels as it broke,
var aft := [0.0, 0.0]           ## and behind them
var _was := [0.0, 0.0]


func _init(of: Tank) -> void:
	t = of


## Where the track of side `s` was struck last, hull frame; INF if nobody knows.
static func place(tank: Tank, s: int) -> Vector3:
	var hits: Array = tank.vitals.film.get("hits", [])
	for i in range(hits.size() - 1, -1, -1):
		var h: Dictionary = hits[i]
		if h.get("kind", "") == ["track_l", "track_r"][s] and h.has("at"): return h.at
	return Vector3.INF


func step() -> void:
	var now := [t.run_l, t.run_r]
	for s in 2:
		var gone: bool = t.vitals.works.is_out(["track_l", "track_r"][s])
		if gone and not out[s]:
			ran[s] = 0.0
			_open(s)
		elif gone:
			var d: float = now[s] - _was[s]
			ran[s] += d - (signf(d) * 500.0 if absf(d) > 250.0 else 0.0)
		out[s] = gone
		_was[s] = now[s]


## The free ends: from the ground up along the track to where it parted.
func _open(s: int) -> void:
	var c: Dictionary = t.spec.chassis
	var front: float = maxf(c.road.from, c.road.to) + 0.2
	var rear: float = minf(c.road.from, c.road.to) - 0.2
	var head: float = maxf(c.sprocket.z, c.idler.z)
	var tail: float = minf(c.sprocket.z, c.idler.z)
	var round_ := (LONG - (front - rear) - (head - tail)) * 0.5
	var at := place(t, s)
	if at == Vector3.INF: at = Vector3(0, 1.0, 0.5)
	var ahead: float                     # m of band beyond the foremost wheel
	if at.y < 0.35 and at.z < front and at.z > rear: ahead = LONG
	elif at.z > head: ahead = round_ * clampf(at.y, 0.1, 1.0)
	elif at.z < tail: ahead = LONG - (front - rear) - round_ * clampf(at.y, 0.1, 1.0)
	else: ahead = round_ + head - at.z
	fore[s] = front + ahead
	aft[s] = rear - (LONG if ahead == LONG else LONG - (front - rear) - ahead)


## How much lower than on its track the wheel stands: x > 0 is left.
func drop(x: float, z: float) -> float:
	var s := 0 if x > 0.0 else 1
	if not out[s]: return 0.0
	var at: float = z + ran[s]
	return float(t.spec.chassis.thickness) * smoothstep(0.0, EASE, maxf(at - float(fore[s]), float(aft[s]) - at))
