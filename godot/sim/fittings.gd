class_name Fittings extends RefCounted
## The small things a hit puts out inside: the sight, the glass before the slits, the lamps, the
## radio, the boards with the instruments. What a splinter flew through is smashed; a hard blow
## on the plate close by cracks glass, shakes the bulbs out and silences the radio with no hole
## in the armour at all: that is what crews tell of most often. And the scars: where in the
## machinery the blows went home, for the picture to show.

## key: [what, on the turret, place in the frame of the part, reach of it in m]
const OF := {
	"tiger": {
		"sight": ["sight", true, Vector3(0.48, 0.508, 0.30), 0.12],
		"lamp_loader": ["lamp", true, Vector3(-0.585, 0.80, 0.372), 0.10], "lamp_commander": ["lamp", true, Vector3(0.697, 0.80, 0.06), 0.10], "lamp_front": ["lamp", false, Vector3(0.0, 1.76, 1.87), 0.10],
		"radio": ["radio", false, Vector3(-0.10, 1.44, 1.72), 0.22],
		"board": ["board", false, Vector3(0.225, 1.43, 2.06), 0.15], "gyro": ["gyro", false, Vector3(1.0, 1.597, 2.20), 0.11],
		"glass_0": ["glass", true, Vector3(0.545, 0.9395, -0.1075), 0.08], "glass_1": ["glass", true, Vector3(0.8441, 0.9395, -0.3248), 0.08], "glass_2": ["glass", true, Vector3(0.7299, 0.9395, -0.6764), 0.08],
		"glass_3": ["glass", true, Vector3(0.3601, 0.9395, -0.6764), 0.08], "glass_4": ["glass", true, Vector3(0.2459, 0.9395, -0.3248), 0.08], "glass_5": ["glass", true, Vector3(0.8979, 0.508, 0.502), 0.09],
		"glass_6": ["glass", true, Vector3(-0.9095, 0.509, 0.4106), 0.09], "glass_7": ["glass", false, Vector3(0.504, 1.571, 2.351), 0.12],
	},
	"t34": {
		"sight": ["sight", true, Vector3(0.41, 0.47, 0.17), 0.12],
		"lamp_gun": ["lamp", true, Vector3(-0.215, 0.80, 0.33), 0.10], "lamp_back": ["lamp", true, Vector3(-0.15, 0.80, -0.64), 0.10], "lamp_front": ["lamp", false, Vector3(0.0, 1.49, 1.50), 0.10],
		"radio": ["radio", true, Vector3(0.69, 0.36, -0.37), 0.17],
		"board": ["board", false, Vector3(0.22, 0.975, 2.17), 0.13], "board_side": ["board", false, Vector3(0.75, 1.18, 1.52), 0.15],
		"glass_0": ["glass", true, Vector3(0.5815, 0.883, -0.200), 0.08], "glass_1": ["glass", true, Vector3(0.6433, 0.883, -0.5507), 0.08], "glass_2": ["glass", true, Vector3(0.3287, 0.883, -0.7180), 0.08],
		"glass_3": ["glass", true, Vector3(0.0725, 0.883, -0.4709), 0.08], "glass_4": ["glass", true, Vector3(0.2163, 0.883, -0.1580), 0.08], "glass_5": ["glass", true, Vector3(-0.7539, 0.5172, 0.1709), 0.09],
		"glass_6": ["glass", false, Vector3(0.378, 1.247, 1.728), 0.08], "glass_7": ["glass", false, Vector3(0.166, 1.247, 1.728), 0.08],
	},
}
## s till one of the crew has seen to it: new bulbs and spare blocks of glass were carried. The rest is for the workshop
const MEND := {"lamp": 35.0, "glass": 60.0}
const MOST := 10          ## scars kept

var of: Dictionary
var state := {}           ## key -> 1 cracked, 2 smashed
var since := {}           ## key -> s left till it is mended
var scars: Array = []     ## {turret, p, d, r, what}: in the frame of the part, the newest last
var luck := randf()      ## where the sight will crack
var _pivot: Vector3
var _rng := RandomNumberGenerator.new()      # its own, so that the dice of the damage fall as they always did


func _init(spec: Dictionary) -> void:
	of = OF.get(spec.id, {}).duplicate(true)
	# where the model itself has them
	var a := Anatomy.about(spec)
	var at := {}
	for u: String in a.units:
		if a.units[u].size() < 3 or not of.has(a.units[u][2]): continue
		for p: Anatomy.Part in a.of[u]:
			var k: String = a.units[u][2]
			if not at.has(k): at[k] = []
			at[k].append(p)
	for k: String in at:
		var sum := Vector3.ZERO
		for p: Anatomy.Part in at[k]: sum += p.mid / at[k].size()
		of[k][1] = (at[k][0] as Anatomy.Part).frame > 0
		of[k][2] = sum
	_pivot = Internals.pivot(spec)
	_rng.seed = randi()


func how(key: String) -> int:
	return state.get(key, 0)


func count(what: String, least := 1) -> int:
	var n := 0
	for k: String in state: if of[k][0] == what and state[k] >= least: n += 1
	return n


func many(what: String) -> int:
	var n := 0
	for k: String in of: if of[k][0] == what: n += 1
	return n


func _own(p: Vector3, yaw: float, turret: bool) -> Vector3:
	return Internals.to_turret(p - _pivot, yaw) if turret else p


func _break(key: String, how_: int, news: Array) -> void:
	if state.get(key, 0) >= how_: return
	state[key] = how_
	if MEND.has(of[key][0]): since[key] = MEND[of[key][0]]
	news.append(key)


## Something flew through it.
func smash(key: String, news: Array) -> void:
	_break(key, 2, news)


## A blow on the plate at `p` that did not come through; `k` 1 for a round of 88 mm.
func shaken(p: Vector3, yaw: float, k: float) -> Array:
	var news: Array = []
	for key: String in of:
		var q: Array = of[key]
		var near := 1.0 - _own(p, yaw, q[1]).distance_to(q[2]) / (0.95 if q[0] != "lamp" else 1.5)
		if near <= 0.0: continue
		var chance: float = {"glass": 0.75, "lamp": 0.6, "sight": 0.35, "radio": 0.4, "board": 0.15, "gyro": 0.3}[q[0]]
		if _rng.randf() < chance * k * minf(1.0, near * 1.6): _break(key, 1 if q[0] in ["glass", "sight"] else 2, news)
	return news


## Which glass or sight stands behind the slit a bullet has found (`hit` as Tank.struck has it), "" for none. Only what
## lies in the bullet's own way counts, and only from before: along the plate, or from the side into the hole of the
## sight, there is no way in; a hand's breadth beside it there is nothing but armour.
func behind(hit: Dictionary) -> String:
	if hit.zone == "gear": return ""
	var steep := -(hit.nl as Vector3).dot(hit.dir) > 0.4
	var p: Vector3 = hit.hp
	var d: Vector3 = hit.hdir
	var yaw: float = hit.yaw
	var best := ""
	var least := INF
	for key: String in of:
		var q: Array = of[key]
		if not q[0] in ["glass", "sight"]: continue
		var at := _own(p, yaw, q[1])
		var way := Internals.to_turret(d, yaw) if q[1] else d
		if q[0] == "sight" and way.z > -0.94: continue
		var on := (q[2] as Vector3 - at).dot(way)
		if on > (1.2 if q[0] == "sight" else 0.2) or on > 0.0 and not steep: continue      # less than nothing: an open slit, and he flew in by it
		var miss := (at + way * on).distance_to(q[2])
		if miss < float(q[3]) * (0.6 if q[0] == "sight" else 1.0) and miss < least:
			least = miss
			best = key
			hit.deep = on
	return best


## A bullet has struck it: glass cracks, and what is cracked already breaks.
func shot(key: String) -> Array:
	var news: Array = []
	if _rng.randf() < 0.5: _break(key, mini(2, how(key) + 1), news)
	return news


func scar(p: Vector3, d: Vector3, turret: bool, r: float, what: String) -> void:
	for s: Dictionary in scars:
		if s.turret == turret and (s.p as Vector3).distance_to(p) < 0.12:
			s.r = minf(0.4, maxf(s.r, r) * 1.12)
			return
	scars.append({"turret": turret, "p": p, "d": d.normalized(), "r": r, "what": what, "seed": _rng.randf()})
	if scars.size() > MOST: scars.pop_front()


## Bulbs and glass are changed while nothing burns and somebody has a hand free. Returns what is whole again.
func mend(dt: float, men: int) -> Array:
	var done: Array = []
	if men < 2: return done
	for k: String in since.keys():
		since[k] -= dt
		if since[k] > 0.0: continue
		since.erase(k)
		state.erase(k)
		done.append(k)
	return done
