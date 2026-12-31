class_name ThrownTrack extends Node3D
## A track that has been shot through: the link that was struck flies off with its pins, the rest slides
## off the wheels, falls and stays behind on the ground as the tank rolls on. What the game knows of it is
## only that the track is broken and how far each side has rolled since; both are told to everybody who
## plays along, so each reckons the band for himself (Band) and nothing more has to be sent.

const GEARS := ["track_l", "track_r"]
const PIN := [Vector2(0.014, 0.36), Vector2(0.018, 0.26)]      ## the pins of the two tanks: radius, length of a half, m
const BITS := 5                 ## pieces of pins and links that fly off with the link
const FREE := 0.05              ## how firmly the gears hold a sprocket nobody drives,
const HELD := 0.015             ## and as the tank stands, out of gear
const MEND := 3.2               ## s the crew take to draw it up again, before somebody's eyes
const EYE := 120.0              ## m from which nobody sees it any more
const BACK_BY := 0.35           ## share of real speed in the film

static var _steel: StandardMaterial3D

## One side of one tank, come apart.
class Half:
	var band: Band
	var order := PackedInt32Array()       ## which link of the chain lies at each place of the band
	var loose: int                        ## the one that was struck
	var bits: Array[Bit] = []             ## it and what flew off with it
	var age := 0.0
	var mend := -1.0                      ## 0..1 it is being drawn up again
	var start: Array[Transform3D] = []    ## where every link lay then


## A thing in the air, and later on the ground.
class Bit:
	var at: Transform3D
	var was: Transform3D
	var v: Vector3
	var w: Vector3
	var flat: float               ## how high its middle lies on the ground
	var still := false
	var node: MeshInstance3D      ## nothing: it is the link

	func step(dt: float, land: Ground) -> void:
		was = at
		if still: return
		v.y -= Band.GRAVITY * dt
		at.origin += v * dt
		if w.length_squared() > 1e-6: at.basis = Basis(w.normalized(), w.length() * dt) * at.basis
		var low := land.height(at.origin.x, at.origin.z) + flat
		if at.origin.y > low: return
		at.origin.y = low
		var n := land.normal(at.origin.x, at.origin.z, 0.3)
		var into := v.dot(n)
		if into < 0.0: v -= n * into * (1.22 if into < -1.2 else 1.0)
		v -= (v - n * v.dot(n)) * minf(1.0, dt * 14.0)
		# it topples onto its broad side
		var up := at.basis.y * (1.0 if at.basis.y.dot(n) > 0.0 else -1.0)
		var over := up.cross(n)
		w = w * maxf(0.0, 1.0 - dt * 16.0) + over * dt * 90.0
		if v.length() < 0.12 and w.length() < 0.25 and over.length() < 0.06: still = true


var view: Node3D
var tank: Tank
var sides: Array[Half] = [null, null]
var _seen := [false, false]
var _film: Array[Half] = []        ## while a film is shown: how it stood then
var _filming := false
var _film_age := 0.0
var _film_at := Transform3D.IDENTITY
var _film_new := [false, false]
var _film_from := {}
var _rolled := [0.0, 0.0]          ## m of the sides at the last step
var _pace := [0.0, 0.0]            ## m/s
var _at := Transform3D.IDENTITY
var _drawn := Transform3D.IDENTITY
var _stale := true
var _first := true
var _thump := 0.0
var _drag := 0.0


func setup(v: Node3D) -> ThrownTrack:
	view = v
	tank = v.tank
	name = "ThrownTrack"
	_at = tank.transform
	_rolled = [tank.run_l, tank.run_r]
	return self


# ---- what the view asks

func _now() -> Array[Half]:
	return _film if _filming else sides


## The links of that side are laid by this and not by the chain.
func holds(s: int) -> bool:
	return _now()[s] != null


## Something has to be drawn anew though no belt has run.
func stirs() -> bool:
	if _stale: return true
	for q: Half in _now(): if q != null and (q.mend >= 0.0 or not q.band.asleep or not _drawn.is_equal_approx(view.transform) or q.age < 6.0): return true
	return false


## m the sprocket's edge (or the idler's) has run on without a track.
func spun(s: int, sprocket: bool) -> float:
	var q := _now()[s]
	return 0.0 if q == null else q.band.spun if sprocket else q.band.idled


# ---- the reckoning

func _physics_process(dt: float) -> void:
	if not view.is_physics_processing() or dt <= 0.0: return        # a film: the world stands still; and a tick without time (Tank)
	var at := tank.transform
	var run := [tank.run_l, tank.run_r]
	for s in 2:
		var d: float = run[s] - _rolled[s]
		if absf(d) > 250.0: d -= signf(d) * 500.0
		_pace[s] = d / dt if absf(d) < 1.0 else 0.0
	_rolled = run
	var leap := _at.origin.distance_to(at.origin) > 1.5      # it has been set down elsewhere
	for s in 2:
		var gone := tank.vitals.works.is_out(GEARS[s])
		if gone != _seen[s]:
			_seen[s] = gone
			if gone:
				_forget(sides[s])
				var place := Shed.place(tank, s)
				sides[s] = _part(s, at, _pace[s], place, place != Vector3.INF and not _first)
				if _first: for i in 240: sides[s].band.step(1.0 / 120.0, at)
				else: _bang(sides[s])
			elif sides[s] != null: _draw_up(s)
		var q := sides[s]
		if q == null: continue
		if leap: q.band.shift(at * _at.affine_inverse())
		q.age += dt
		if q.mend < 0.0:
			q.band.roll = _pace[s]
			q.band.hold = FREE if absf(_pace[s]) > 0.3 else HELD
			q.band.step(dt, at)
			_tell(q, dt)
		for b in q.bits: b.step(dt, tank.ground)
		if q.mend >= 0.0:
			q.mend += dt / MEND
			if q.mend >= 1.0:
				_forget(q)
				sides[s] = null
				_stale = true
	_at = at
	_first = false


## Half `s` comes apart, at the place `hit` (hull frame) or where the upper run is slack.
func _part(s: int, at: Transform3D, pace: float, hit: Vector3, blow: bool) -> Half:
	var q := Half.new()
	var c: TigerView.Chain = view.chains[s]
	var rest := at * Transform3D(Basis(), view.OFFSET.hull)
	var all := c.lay(_way(s) / c.pitch)
	var aim := hit - (view.OFFSET.hull as Vector3) if hit != Vector3.INF else Vector3(0, 0.95, 0.4)
	var best := INF
	for i in c.n:
		var o := all[i].origin
		var far := Vector2(o.y - aim.y, o.z - aim.z).length()
		if far < best:
			best = far
			q.loose = i
	var pins := PackedVector3Array()
	var speeds := PackedVector3Array()
	var over := _over(c)
	for k in c.n:
		var i := posmod(q.loose + c.next * (k + 1), c.n)
		if k < c.n - 1: q.order.append(i)
		pins.append(rest * all[i].origin)
		speeds.append(_moves(pins[k], at) - (rest.basis * all[i].basis.z) * over * pace)
	var out := at.basis.x * (1.0 if c.x > 0.0 else -1.0)
	if blow:                          # the blow throws the two ends apart
		for k in 5:
			var hard := 1.0 - k / 5.0
			speeds[k] += out * 0.6 * hard + Vector3.UP * 0.7 * hard
			speeds[c.n - 1 - k] += out * 0.4 * hard + Vector3.UP * 0.9 * hard
	var b := Band.new()
	_shape(b, c)
	b.rim = pace
	b.roll = pace
	b.hold = FREE if absf(pace) > 0.3 else HELD
	q.band = b.begin(pins, tank.ground, at, speeds)
	_wide(s, 14.0)
	# the struck link and pieces of its pins
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(q.loose) + s
	for k in BITS + 1:
		var o := Bit.new()
		o.at = rest * all[q.loose]
		o.v = _moves(o.at.origin, at) - o.at.basis.z * over * pace
		if k == 0:
			o.flat = b.up_out
			if blow:
				o.v += out * rng.randf_range(2.0, 3.2) + Vector3.UP * rng.randf_range(2.2, 3.6)
				o.w = Vector3(rng.randf_range(-7, 7), rng.randf_range(-4, 4), rng.randf_range(-7, 7))
			else: o.v += out * 0.9
		else:
			if not blow and k > 1: break
			o.at.origin += at.basis.x * rng.randf_range(-0.2, 0.2) + out * 0.25
			o.at.basis = Basis.from_euler(Vector3(rng.randf() * TAU, rng.randf() * TAU, 0))
			o.v += out * rng.randf_range(1.5, 7.0) + Vector3.UP * rng.randf_range(1.0, 6.0) + at.basis.z * rng.randf_range(-3.0, 3.0)
			o.w = Vector3(rng.randfn(), rng.randfn(), rng.randfn()) * 9.0
			o.node = _piece(k)
			o.flat = 0.015 if k < 3 else 0.02
		o.was = o.at
		q.bits.append(o)
	return q


## 1 when the links look ahead on the upper run.
func _over(c: TigerView.Chain) -> float:
	return -c.sense * c.next


func _way(s: int) -> float:
	if _filming: return float(_film_from.pose[["l", "r"][s]])
	return [tank.belt_l, tank.belt_r][s]


func _moves(p: Vector3, at: Transform3D) -> Vector3:
	if _filming or _first or _at.origin.distance_to(at.origin) > 1.5: return Vector3.ZERO
	return (p - _at * (at.affine_inverse() * p)) * Engine.physics_ticks_per_second      # out of the places alone: a guest has no more


## Wheels, links and all that lies in the way, out of the model itself.
func _shape(b: Band, c: TigerView.Chain) -> void:
	var off: Vector3 = view.OFFSET.hull
	var tiger: bool = c.alt == null
	b.pitch = c.pitch
	b.lane = c.x + off.x
	b.turned = c.sx
	b.up_out = 0.078 if tiger else 0.021
	b.up_in = 0.115 if tiger else 0.075
	b.thick = 0.10 if tiger else 0.055
	var low := INF
	b.top = -INF
	for i in c.n:
		low = minf(low, c.y[i])
		b.top = maxf(b.top, c.y[i] + off.y + (0.02 if tiger else 0.12))      # the sponson, the fender
	var seen := {}
	for q: Dictionary in view.spins:
		for t: Transform3D in q.rest:
			if t.origin.x * c.x < 0.0: continue
			var mid := t.origin + off
			if String(q.name).begins_with("wheel"):
				if seen.has(roundi(mid.z * 50.0)): continue
				seen[roundi(mid.z * 50.0)] = true
				b.road.append(Vector3(mid.z, mid.y, t.origin.y - low - 0.004))
			else:
				var r := INF
				for i in c.n: r = minf(r, Vector2(c.y[i] - t.origin.y, c.z[i] - t.origin.z).length())
				if q.name == "sprocket": b.cog = Vector3(mid.z, mid.y, r)
				else: b.idler = Vector3(mid.z, mid.y, r)


func _piece(k: int) -> MeshInstance3D:
	if _steel == null:
		_steel = StandardMaterial3D.new()
		_steel.albedo_color = Color(0.17, 0.15, 0.13)
		_steel.metallic = 0.75
		_steel.roughness = 0.55
	var o := MeshInstance3D.new()
	var pin: Vector2 = PIN[0 if tank.id == "tiger" else 1]
	if k < 3:
		var m := CylinderMesh.new()
		m.top_radius = pin.x
		m.bottom_radius = pin.x
		m.height = pin.y * (1.0 if k == 1 else 0.55)
		m.radial_segments = 10
		m.rings = 0
		o.mesh = m
	else:
		var m := PrismMesh.new()          # a corner off the casting
		m.size = Vector3(0.09, 0.05, 0.035) * (1.0 if k == 3 else 0.6)
		m.left_to_right = 0.2 * k - 0.4
		o.mesh = m
	o.material_override = _steel
	o.layers = 2
	o.top_level = true
	o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(o)
	return o


## The box the renderer reckons with: the band may lie far from its tank.
func _wide(s: int, more: float) -> void:
	var c: TigerView.Chain = view.chains[s]
	for m: MultiMesh in [c.mm, c.alt]:
		if m == null: continue
		if not m.has_meta("box"): m.set_meta("box", m.custom_aabb)
		m.custom_aabb = (m.get_meta("box") as AABB).grow(more)


func _forget(q: Half) -> void:
	if q == null: return
	for b in q.bits: if b.node != null: b.node.queue_free()
	if sides[0] == null and sides[1] == null: _wide(0, 0.0)


# ---- mended

## Before nobody's eyes it simply is up again.
func _draw_up(s: int) -> void:
	var q := sides[s]
	var eye := get_viewport().get_camera_3d() if is_inside_tree() else null
	_stale = true
	if eye == null or eye.global_position.distance_to(tank.position) > EYE or not eye.is_position_in_frustum(tank.position + Vector3.UP):
		_forget(q)
		sides[s] = null
		return
	q.mend = 0.0
	q.start = _lying(q, 1.0)


## The world places of all links of the chain, in the chain's own order.
func _lying(q: Half, f: float) -> Array[Transform3D]:
	var all: Array[Transform3D] = []
	all.resize(q.order.size() + 1)
	for k in q.order.size(): all[q.order[k]] = q.band.link(k, f)
	all[q.loose] = TigerView.midway(q.bits[0].was, q.bits[0].at, f)
	return all


# ---- the picture

func draw(f: float, phase: Array) -> void:
	_drawn = view.transform
	_stale = false
	var back: Transform3D = (view.nodes.hull.global_transform as Transform3D).affine_inverse() if view.is_inside_tree() else (view.transform * Transform3D(Basis(), view.OFFSET.hull)).affine_inverse()
	for s in 2:
		var q := _now()[s]
		if q == null: continue
		var c: TigerView.Chain = view.chains[s]
		if q.mend >= 0.0:
			var goal := c.lay(phase[s])
			for i in c.n:
				# one after the other, as it is pulled over the wheels: those that go round the back first
				var k := smoothstep(0.0, 1.0, clampf(q.mend * 1.9 - 0.9 * absf(goal[i].origin.z - 3.0) / 6.2, 0.0, 1.0))
				var from := back * q.start[i]
				var at := from.interpolate_with(goal[i], k)
				at.origin.y += sin(k * PI) * 0.12
				c.put(i, at)
		else:
			var all := _lying(q, f)
			for i in c.n: c.put(i, back * all[i])
		for b in q.bits: if b.node != null: b.node.global_transform = TigerView.midway(b.was, b.at, f)


# ---- what is heard and thrown up

func _around(what: String) -> Node:
	var w := tank.get_parent()
	return w.get(what) if w != null else null


func _bang(q: Half) -> void:
	var at := q.bits[0].at.origin
	var snd := _around("sound") as Sound
	if snd != null: snd.play("track_break", at, 3.0, randf_range(0.92, 1.05))
	var fx := _around("effects") as Effects
	if fx != null:
		var out := (at - tank.position).slide(Vector3.UP).normalized()
		fx._sparks(at, (out + Vector3.UP * 0.4).normalized(), 26, 9.0, 55.0, 0.6, 0.5)


## Each heavy fall is heard, but no more of them than one can tell apart; and it rattles while it runs off.
func _tell(q: Half, dt: float) -> void:
	_thump -= dt
	_drag -= dt
	var b := q.band
	if b.asleep: return
	var snd := _around("sound") as Sound
	if b.slap > 1.6 and _thump <= 0.0:
		_thump = randf_range(0.09, 0.22)
		if snd != null: snd.play("track_fall", b.slap_at, clampf(-16.0 + b.slap * 3.2, -14.0, 1.0), randf_range(0.85, 1.12), 350.0)
		var fx := _around("effects") as Effects
		if fx != null and b.slap > 2.4: fx._once(fx._cloud({"n": 7, "life": 1.6, "dir": Vector3.UP, "spread": 75.0, "speed": [0.3, 1.5], "size": [0.35, 0.9], "damp": 3.0, "alpha": 0.28, "colour": Effects.DUST, "g": 0.1, "grow": [Vector2(0, 0.35), Vector2(0.2, 1.0), Vector2(1, 2.2)]}), b.slap_at)
	if snd != null and b.hangs and b.stir > 0.5 and _drag <= 0.0 and q.age > 0.5:
		_drag = randf_range(0.7, 1.1)
		snd.play("track_drag", b.p[b.p.size() / 2], clampf(-13.0 + b.stir * 3.0, -12.0, -3.0), randf_range(0.9, 1.1), 300.0)


# ---- in a film of the hit

## The tank as it stood when the round came (Vitals.film). What broke only by that hit is whole yet.
func film(rec: Dictionary) -> void:
	film_end()
	_film_from = rec
	_film_at = rec.pose.at
	_film_age = 0.0
	_film = [null, null]
	var before: Dictionary = rec.get("before", {}).get("state", {})
	for s in 2:
		var old := false
		for u: String in before: old = old or int(before[u]) >= 2 and tank.vitals.works.fn_of(u) == GEARS[s]
		_film_new[s] = false
		for h: Dictionary in rec.get("hits", []): if not old and h.get("out", false) and h.get("kind", "") == GEARS[s]: _film_new[s] = true
		if old: _film[s] = sides[s]
	_filming = true
	_stale = true
	_show(false)


## `age`: s since the blow, by the clock of the film.
func film_to(age: float) -> void:
	if not _filming or age <= 0.0: return
	for s in 2:
		if not _film_new[s]: continue
		if _film[s] == null:
			var at := Vector3.INF
			for h: Dictionary in _film_from.hits: if h.get("kind", "") == GEARS[s] and h.has("at"): at = h.at
			_film[s] = _part(s, _film_at, 0.0, at, true)
	var goal := age * BACK_BY
	var n := 0
	while _film_age < goal and n < 12:
		_film_age += 1.0 / 120.0
		n += 1
		for s in 2:
			if not _film_new[s]: continue
			_film[s].age += 1.0 / 120.0
			_film[s].band.step(1.0 / 120.0, _film_at)
			for b in _film[s].bits: b.step(1.0 / 120.0, tank.ground)


func film_end() -> void:
	if not _filming: return
	for s in 2: if _film_new[s] and _film[s] != null: for b in _film[s].bits: if b.node != null: b.node.queue_free()
	_film = []
	_filming = false
	_stale = true
	_show(true)


## The pieces of what is broken now, but was not in the film.
func _show(yes: bool) -> void:
	for s in 2:
		if sides[s] == null: continue
		for b in sides[s].bits: if b.node != null: b.node.visible = yes or _film.size() > 0 and _film[s] == sides[s]
