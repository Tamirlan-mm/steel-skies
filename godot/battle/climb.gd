class_name Climb extends RefCounted
## A man's way from his seat out through his own hatch, in metres along it: 0 he sits, `mean` he
## stands with his head and shoulders over the rim, as before; the wheel puts him anywhere between
## and a little higher. The rims are measured on the models' lids.

const STEP := 0.05         ## m for one notch of the wheel
const PACE := 1.9          ## m/s he climbs or drops at most
const UNDER := 0.10        ## m the eye keeps below a rim that is shut or that the barrel lies over
const MORE := 0.24         ## m above `mean` he can still rise

var points: Array[Vector3] = []
var frame := ""
var mean := 0.0            ## m, to the place where he stands by himself
var rim := INF             ## m, where his eyes come over the edge; INF: he only goes up to the opening
var most := 0.0
var _long: Array[float] = []


static func of(view: Node3D, seat: Player.Seat) -> Climb:
	if not view.OUT.has(seat): return null
	var c := Climb.new()
	c.frame = view.OUT[seat][0]
	c.points = [view.EYES[seat][0]]
	if view.THROUGH.has(seat): c.points.append(view.THROUGH[seat][0])
	c.points.append(view.OUT[seat][1])
	c._long = [0.0]
	for i in range(1, c.points.size()): c._long.append(c._long[-1] + c.points[i].distance_to(c.points[i - 1]))
	c.mean = c._long[-1]
	c.most = c.mean
	if not view.THROUGH.has(seat): return c
	var y: float = view.THROUGH[seat][1]
	c.rim = c._long[-2] + (y - c.points[-2].y) / (c.points[-1].y - c.points[-2].y) * (c.mean - c._long[-2])
	c.most += MORE
	return c


func at(way: float) -> Vector3:
	for i in range(1, points.size()):
		if way <= _long[i]: return points[i - 1].lerp(points[i], way / _long[i] if i == 1 else (way - _long[i - 1]) / (_long[i] - _long[i - 1]))
	return points[-1] + Vector3.UP * (way - mean)


## One notch of the wheel from there. The first of the way may lead aside, under the lid: that
## much goes by in a few.
func notch(way: float, up: bool) -> float:
	var by := maxf(STEP, _long[1] / 4.0) if points.size() > 2 and (way < _long[1] - 0.001 if up else way <= _long[1] + 0.001) else STEP
	return clampf(way + (by if up else -by), 0.0, most)


## One frame of climbing: soft at the end, never faster than a man is.
static func go(from: float, to: float, dt: float) -> float:
	return move_toward(from, lerpf(from, to, 1.0 - exp(-dt * 9.0)), PACE * dt) if absf(to - from) > 0.002 else to
