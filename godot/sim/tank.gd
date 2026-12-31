class_name Tank extends RigidBody3D
## One tank as a body with weight: springs, tracks, turret, gun and its machine guns.
## It obeys `orders` and does not know whether a person, the network or the AI wrote
## them. A real mass on real springs, driven, laid and loaded by the figures of the
## documents in data/real.json.
## Frame: +z ahead, +x left, +y up, origin on the ground under the middle.

signal fired(round: Dictionary)
signal mg_fired(bullet: Dictionary)
signal smoke_laid(at: Vector3, dir: Vector3)
signal event(kind: String, data: Dictionary)
signal breech_open()

const G := 9.8
## the running gear, measured on the models: inner and outer edge of the track, its top, its two ends
const GEAR := {"tiger": [1.05, 1.78, 1.10, -2.50, 3.10], "t34": [0.975, 1.475, 0.94, -3.0, 2.88]}
const SAG := 0.11           ## m the springs give under the tank's own weight (about 1.5 Hz)
const DAMPING := 0.4        ## of critical: torsion bars with dampers at the ends only
const TRAVEL := 0.22        ## m of wheel travel before the stops
const SIDE_HOLD := 1.25     ## what a track holds sideways against its pull: the grousers bite in
const GEAR_HOLD := 1.1      ## s a gear is kept before the driver touches the lever again
const RPM := 60.0 / TAU
const DECK_LIFT := 0.6
const BASE_DISPERSION := 0.0002
const MIL := TAU / 6400.0

var id := ""
var spec: Dictionary
var ground: Ground
var orders := Orders.new()
var vitals: Vitals
var fumes := Fumes.new()
var marks: Array = []       ## what the plates carry: see `_mark`
var rng := RandomNumberGenerator.new()
var team := 0
var mirror := false         ## the truth about it is reckoned in another game (net/): here it is only shown
var off := false            ## not on the field: see set_off
var stride := 1             ## ticks from one reckoning to the next: more than one only where nobody sits in it (Battle)
var phase := 0
var _owed := 0.0            ## s not reckoned yet
var _slow := 0.0
var _odd := false
var _force := Vector3.ZERO  ## what the ground does to it, till the next reckoning
var _twist := Vector3.ZERO
var _along := Vector3.BACK
var radius := 4.0
var bound := 420.0      ## the edge of the map; the tests take it away

# driving
var speed := 0.0
var accel_now := 0.0
var slope := 0.0
var floor_ := Vector3.UP    ## which way the ground under it faces
var gear := 0               ## -2 .. 8, 0 = neutral
var revs := 0.0             ## of the engine, a minute
var rpm := 0.0              ## the same, 0..1
var effort := 0.0           ## 0..1: how hard the engine pulls, of all it can: what one hears
var running := true         ## the engine turns
var wheel := 0.0            ## -1 .. 1, how far the driver has the wheel over
var gauge := 2.8            ## m between the middles of the tracks
var _most := 0.0
var call_revs := 0.0        ## 0..1: the turret needs oil, the driver gives revolutions
var engine_heat := 0.0
var stalled := false
var run_l := 0.0            ## m each track has run
var run_r := 0.0
var belt_l := 0.0           ## the same, but a broken track lies still
var belt_r := 0.0
var wheels: Array = []      ## {x, z, d}: how far each wheel stands below its place
var bearing := 0.0          ## share of the weight that stands on the tracks
var shed := Shed.new(self)  ## a track that has come apart
var _spot := false          ## the clutch-and-brake turn on the spot
var _next_gear := 0
var _gear_was := 0
var _shift := 0.0
var _kept := 0.0
var _throttle_was := 0.0
var _cough := 0.0
var _k := 0.0
var _c := 0.0
var _k_pitch := 0.0    ## N·m a radian of pitch costs: how far it squats and dives
static var _skins := {}
var _gear: AABB            ## where the track and its wheels run, on the left; the right is its mirror
var _bumpers: Array = []    ## sprocket and idler, which strike before the wheels do

# gun
var turret_yaw := 0.0
var gun_pitch := 0.0
var turret_vel := 0.0       ## rad/s, to the left
var turret_rate := 0.0
var _asked := INF
var dispersion := 0.0
var shake := 0.0
var recoil_z := 0.0
var recoil_vel := 0.0
var shell := "AP"
const STERN := Vector3(0, 1.25, -3.05)     ## the canisters on a T-34, hull frame
var ammo := {}
var mg_ammo := 0
var mg_shots := {"coax": 0, "bow": 0}      ## how many each gun has fired: its belt goes by that
var gauges := Gauges.new()  ## water, oil, the way driven, the course: what the instruments show
var reload := 1.5
var reload_total := 1.5
var _breech := 0.0          ## seconds until the breech opens on the last round
var fired_n := 0
var hatches: Hatches
var burn: Burn              ## the fire in it, alive or dead
var _hung := 0.0            ## where the gun stood when nobody held it any more
var loader: Loader          ## the man at the breech and his racks; those of the T-34 are LoaderT34's
var _said := 100.0          ## s since something in the gun's way was last called out
var _holes := 0
var _coax_t := 0.0
var _bow_t := 0.0
var _coax_heat := 0.0
var _bow_heat := 0.0


## The men and the machinery come aboard.
func fit(v: Vitals) -> void:
	vitals = v
	v.within = encloses
	v.wall = far_wall
	v.stand = stands
	v.rounds = cartridges
	v.spoil = _spoil
	v.hell = func() -> Dictionary: return {"bay": burn.bay, "room": burn.room, "burst": burn.at_once()}
	v.event.connect(func(kind: String, data: Dictionary) -> void: event.emit(kind, data))


func setup(tank_id: String, land: Ground, seed_n := 0) -> Tank:
	id = tank_id
	spec = Spec.of(id)
	ground = land
	if seed_n: rng.seed = seed_n
	else: rng.randomize()
	fit(Vitals.new(spec, rng))
	hatches = Hatches.new(spec, id)
	for s: String in spec.shells: ammo[s] = int(spec.shells[s].count)
	mg_ammo = int(spec.mg.ammo)
	burn = Burn.new(self)
	burn.event.connect(_on_burn)
	event.connect(_tell_burn)
	if id.begins_with("tiger"): loader = Loader.new(self)
	elif id == "t34": loader = LoaderT34.new(self)
	vitals.load_time = _load_seconds()
	reload = 1.5
	revs = spec.engine.idle
	gauge = Spec.num(spec, "trackGauge", spec.hull.w - spec.chassis.trackW)
	dispersion = Spec.num(spec, "dispersion", BASE_DISPERSION)
	radius = spec.hull.len * 0.5
	_build_body()
	return self


func _build_body() -> void:
	mass = spec.mass * 1000.0
	can_sleep = false
	continuous_cd = false
	# the engine's own "air" would hold the tank back like a parachute
	linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	linear_damp = 0.0
	angular_damp = 0.05
	collision_layer = 2
	collision_mask = 1 | 2 | 4
	var ch: Dictionary = spec.chassis
	var road: Dictionary = ch.road
	var lo := Spec.v3(spec.hullBox[0])
	var hi := Spec.v3(spec.hullBox[1])
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0, hi.y * 0.635, (road.from + road.to) * 0.5)
	var l := hi.z - lo.z
	var w := hi.x - lo.x
	var h: float = hi.y + spec.turret.h
	inertia = Vector3(l * l + h * h, l * l + w * w, w * w + h * h) * mass / 12.0
	physics_material_override = PhysicsMaterial.new()
	physics_material_override.friction = 0.15
	_add_box(Vector3(lo.x, spec.hull.clear + 0.12, lo.z), hi)
	skin(spec.id)
	_gear = AABB(Vector3(GEAR[spec.id][0], 0.0, GEAR[spec.id][3]), Vector3(GEAR[spec.id][1] - GEAR[spec.id][0], GEAR[spec.id][2], GEAR[spec.id][4] - GEAR[spec.id][3]))
	var at := Spec.v3(spec.at.turret)
	var tlo := Spec.v3(spec.turretBox[0])
	var thi := Spec.v3(spec.turretBox[1])
	_add_box(at + Vector3(tlo.x, 0, tlo.x), at + Vector3(thi.x, thi.y, thi.x))
	# springs: one to a wheel, both sides
	var n := int(road.count)
	for side: float in [1.0, -1.0]:
		for i in n:
			wheels.append({"x": side * gauge * 0.5, "z": float(road.each[i]) if road.has("each") else lerpf(road.from, road.to, float(i) / (n - 1)), "d": 0.0, "was": 0.0})
	_k = mass * G / wheels.size() / SAG
	_c = 2.0 * DAMPING * sqrt(_k * mass / wheels.size())
	for q: Dictionary in wheels: _k_pitch += _k * (float(q.z) - center_of_mass.z) ** 2
	for side: float in [1.0, -1.0]:
		for end: Dictionary in [ch.sprocket, ch.idler]:
			_bumpers.append(Vector3(side * gauge * 0.5, maxf(0.06, end.y - end.r - ch.thickness), end.z))


func _add_box(lo: Vector3, hi: Vector3) -> void:
	var c := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = hi - lo
	c.shape = b
	c.position = (lo + hi) * 0.5
	add_child(c)


## Set down on the springs, at rest. `yaw` 0 looks along +z.
func place(x: float, z: float, yaw: float) -> void:
	var b := Basis(Vector3.UP, yaw)
	var s := _lie(x, z, b.z)
	basis = Basis.from_euler(Vector3(s.pitch, yaw, s.roll))
	position = Vector3(x, ground.height(x, z), z)
	slope = s.slope
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	for w: Dictionary in wheels: w.was = INF
	orders.aim = position + basis.z * 800.0 + Vector3.UP * 2.0
	orders.shell = shell
	if is_inside_tree(): reset_physics_interpolation()


func alive() -> bool:
	return vitals.alive and not off


## Out of the fight: not come up yet, or gone from the field. Nobody sees, hears or hits it.
func set_off(yes: bool) -> void:
	off = yes
	visible = not yes
	freeze = yes
	collision_layer = 0 if yes else 2
	collision_mask = 0 if yes else 7
	if yes: position.y = -500.0


func heading() -> float:
	return atan2(basis.z.x, basis.z.z)


## What the ground under the ends of the tracks asks of the hull.
func _lie(x: float, z: float, fwd: Vector3) -> Dictionary:
	var f := Vector2(fwd.x, fwd.z).normalized()
	var hl: float = spec.hull.len * 0.42
	var hw: float = spec.hull.w * 0.42
	var l := Vector2(f.y, -f.x) * hw
	f *= hl
	var fl := ground.height(x + f.x + l.x, z + f.y + l.y)
	var fr := ground.height(x + f.x - l.x, z + f.y - l.y)
	var rl := ground.height(x - f.x + l.x, z - f.y + l.y)
	var rr := ground.height(x - f.x - l.x, z - f.y - l.y)
	var pitch := atan2((rl + rr - fl - fr) * 0.5, hl * 2.0)
	return {"pitch": pitch, "slope": -pitch, "roll": atan2((fl + rl - fr - rr) * 0.5, hw * 2.0)}


## Is it reckoned in this tick? One that nobody but the machine sits in is, every `stride` ticks, for the whole time since the last.
func due() -> bool:
	return stride <= 1 or (Engine.get_physics_frames() + phase) % stride == 0


## A force that goes on acting till the next reckoning.
func _push(f: Vector3, at: Vector3) -> void:
	_force += f
	_twist += (at - basis * center_of_mass).cross(f)


func _physics_process(tick: float) -> void:
	if mirror: vitals.numb = maxf(0.0, vitals.numb - tick)       # the host says it seldom
	if mirror or off or tick <= 0.0: return      # a tick without time in it: the clock was let go in the middle of one, after a film
	_owed += tick
	if due():
		var dt := _owed
		_owed = 0.0
		_force = Vector3.ZERO
		_twist = Vector3.ZERO
		_reckon(dt)
	apply_central_force(_force)
	apply_torque(_twist)


func _reckon(dt: float) -> void:
	# what goes on inside him changes slowly: with nobody aboard every other time is enough for that
	_slow += dt
	_odd = not _odd
	var inner := stride <= 1 or _odd
	var long := _slow
	if inner:
		_slow = 0.0
		_inside(long)
	var surf := ground.surface(position.x, position.z)
	_springs(dt)
	_drive(dt, surf)
	if inner: gauges.step(self, long)
	if not alive():
		_leave(dt)
		# the elevating gear holds by itself; burnt out or blown apart it lets the gun down on its stop
		if burn.sag > 0.0: gun_pitch = lerpf(_hung, elev_min(turret_yaw), burn.sag * burn.sag)
		return
	_lay_gun(dt)
	shake = maxf(0.0, shake - dt)
	_recoil(dt)
	if inner: _load(long)
	if orders.fire: try_fire()
	_machine_guns(dt)


## The men, the machinery, the fire, the air.
func _inside(dt: float) -> void:
	vitals.speed = speed
	vitals.works.starter = alive() and vitals.staffed("driver")
	vitals.works.step(dt, revs / float(spec.engine.max), running)
	vitals.step(dt, orders)
	hatches.fast = vitals.lids_fast() if vitals.works.by.has("lid") else []
	if vitals.numb > 0.0: orders.clear_buttons()
	if alive() and orders.smoke and vitals.kit.smoke > 0:
		vitals.kit.smoke -= 1
		# grenades off the turret go ahead of it; a T-34 has canisters on its stern and hides by driving on
		var f := turret_transform().basis.z if spec.get("smoke", "") != "stern" else -basis.z
		f = Vector3(f.x, 0, f.z).normalized()
		smoke_laid.emit(position + f * 14.0, f)
	vitals.blaze = maxf(burn.bay, burn.room)
	burn.step(dt)
	orders.clear_buttons()
	_air(dt)


## The round on its way into the gun.
func _load(dt: float) -> void:
	dispersion = float(spec.dispersion) * vitals.works.spread
	if vitals.numb > 0.0: return
	if loader != null: loader.step(dt)
	if loader != null and loader.by_hand: pass
	elif reload > 0.0 and vitals.can_load():
		reload = maxf(0.0, reload - dt)
		if reload == 0.0 and ammo.get(shell, 0) > 0: event.emit("loaded", {"shell": shell})
	if orders.shell != shell and ammo.get(orders.shell, 0) > 0 and not (loader != null and loader.by_hand) and not chambered():
		# nothing is in the gun yet: he turns back to the racks for the other kind
		shell = orders.shell
		vitals.load_time = _load_seconds()
		vitals.recount()
		reload = vitals.reload_time + (Loader.TAKE if loader != null and loader.hands != "" else 0.0)
		reload_total = reload
		if loader != null: loader.other()


func _tell_burn(kind: String, data: Dictionary) -> void:
	if mirror: return
	match kind:
		"fire":
			burn.start(data.seat)
			vitals.blaze_at = data.seat
		"fire_out": burn.out()
		"fire_held":
			burn.bay *= 0.45
			burn.room *= 0.45
		"destroyed":
			_hung = gun_pitch
			burn.left_alone(data.exploded)


func _on_burn(kind: String, data: Dictionary) -> void:
	if alive() and kind in ["bail", "too_hot"]: vitals.give_up("fire")
	event.emit(kind, data)


## The living get out, each by his own hatch, unless the barrel holds it down.
func _leave(dt: float) -> void:
	for r: String in vitals.roles:
		if vitals.crew[r] > 0.0 and hatches.of.has(r): hatches.want[hatches.of[r]] = 1.0
	hatches.step(dt, turret_yaw, gun_pitch)


## The air the crew breathe: what the gun put into it, what the fan and the hatches take out.
func _air(dt: float) -> void:
	if _breech > 0.0:
		_breech -= dt
		if _breech <= 0.0:
			fumes.shot(spec.shells[shell].caliber)
			if loader != null: loader.breech_open()
			breech_open.emit()
	fumes.fan = running
	fumes.speed = speed
	fumes.burning = vitals.burning
	fumes.hatches = _holes + hatches.count() + (1 if vitals.burning else 0)
	fumes.step(dt)
	var t := fumes.toll(dt)
	vitals.hands = t.hands * (1.0 - 0.5 * pow(vitals.stun, 1.5))
	if t.harm > 0.0:
		for r: String in vitals.roles:
			if vitals.crew[r] > 0.0: vitals.hurt(r, t.harm)


# ---- the ground and the springs

func _springs(dt: float) -> void:
	var t := transform
	var up := t.basis.y
	var com := t * center_of_mass
	var sum := 0.0
	# the ground pushes square to itself, not along the leaning hull
	floor_ = ground.normal(position.x, position.z, 2.5)
	# ... and square to the way the tracks lie, which is what _drive reckons the hill by: a bump under the middle
	# of the tank, where the ends lie level, would otherwise push it along with nothing taking that back
	var along := _track_way()
	floor_ = (floor_ - along * floor_.dot(along)).normalized()
	_along = along
	var sunk := vitals.works.sunk
	shed.step()
	var steep := maxf(0.3, floor_.dot(up)) / maxf(0.3, floor_.y)
	var held := mass * G
	for i in wheels.size():
		var w: Dictionary = wheels[i]
		if sunk.has(i):            # its spring is gone: the wheel hangs there and carries nothing
			w.d = -TRAVEL * 0.3
			w.was = INF
			continue
		var p: Vector3 = t * Vector3(w.x, 0, w.z)
		var d := (_reach(p, up) if stride <= 1 else (ground.height(p.x, p.z) - p.y) / steep) - shed.drop(w.x, w.z)
		if w.was == INF: w.was = d
		var x := d + SAG
		var f: float = _k * x + _c * (d - float(w.was)) / dt
		if x > SAG + TRAVEL: f += _k * 4.0 * (x - SAG - TRAVEL)
		w.was = d
		w.d = clampf(-d, -TRAVEL, SAG)
		if x <= 0.0 or f <= 0.0: continue
		f = minf(f, held)
		sum += f
		_push(floor_ * f, p - t.origin)
	for b: Vector3 in _bumpers:
		var p := t * Vector3(b.x, 0, b.z)
		var x: float = (_reach(p, up) if stride <= 1 else (ground.height(p.x, p.z) - p.y) / steep) - b.y
		if x <= 0.0: continue
		var v := (linear_velocity + angular_velocity.cross(p - com)).dot(up)
		var f := clampf(_k * 5.0 * x - _c * 2.0 * v, 0.0, mass * G * 2.0)
		sum += f
		_push(floor_ * f, p - t.origin)
	bearing = clampf(sum / (mass * G), 0.0, 1.3)


## Ahead along the ground, as the whole length of the tracks lies on it.
func _track_way() -> Vector3:
	slope = _lie(position.x, position.z, basis.z).slope
	return Vector3(basis.z.x, 0, basis.z.z).normalized() * cos(slope) + Vector3.UP * sin(slope)


## How far along `up` the ground stands above point p (below it: negative).
func _reach(p: Vector3, up: Vector3) -> float:
	var d := 0.0
	for i in 2:
		var q := p + up * d
		d += (ground.height(q.x, q.z) - q.y) / maxf(0.3, up.y)
	return d


# ---- engine, gearbox, tracks

## The engine turns a shaft, the shaft a gear, the gear the tracks: nothing here knows how
## fast the tank "should" go. The figures are in data/real.json with their documents.
func _drive(dt: float, surf: Array) -> void:
	var w := vitals.works
	var e: Dictionary = spec.engine
	var g: Dictionary = spec.gears
	var dead_side: int = 0 if w.side[0] and w.side[1] else 1 if w.side[1] else -1 if w.side[0] else 2      # the track that does not pull: 1 the left one, -1 the right, 2 both
	var on := alive() and dead_side != 2 and vitals.can_drive and vitals.numb <= 0.0
	var throttle := clampf(orders.throttle, -1, 1) if on else 0.0
	engine_heat = clampf((gauges.water - float(e.hot)) / 25.0, 0.0, 1.0)
	running = alive() and w.engine_ok and w.stall <= 0.0
	var health := (1.0 - 0.45 * engine_heat) * vitals.drive * w.power * w.clutch if running and w.drive_ok else 0.0
	# the tracks pull along the ground, however the hull squats on its springs
	var fwd := _along
	speed = linear_velocity.dot(fwd)
	var v := absf(speed)
	var weight := mass * G
	if absf(position.x) > bound and position.x * fwd.x * throttle > 0.0 or absf(position.z) > bound and position.z * fwd.z * throttle > 0.0: throttle = 0.0

	# the wheel goes over in the driver's hands, so a turn begins wide and then tightens
	var ask := clampf(orders.steer, -1, 1) if on else 0.0
	if ask != 0.0: ask *= float(w.turn[0 if ask > 0.0 else 1])
	var one := dead_side != 0 and dead_side != 2
	var asks := absf(ask) >= 0.05 or throttle != 0.0
	if one:
		# one track pulls: the tank swings towards the other, and all it can do is go round on the spot
		if absf(ask) < 0.05 and throttle != 0.0: ask = dead_side * signf(throttle)
		if v > 3.0 or not asks: ask = dead_side * signf(speed) if v > 0.7 else 0.0      # it only rolls on yet
		throttle = 0.0
	wheel = move_toward(wheel, ask, dt * vitals.hands * (1.5 if absf(ask) > absf(wheel) and ask * wheel >= 0.0 else 4.0))
	var regen: bool = spec.steer.kind == "regenerative" and w.wheel_ok and dead_side == 0
	var levers: bool = not regen and spec.steer.kind == "regenerative" and dead_side == 0       # one brake pulls it round, but only on the move
	var pivot := absf(wheel) > 0.05 and absf(throttle) < 0.05 and v < (0.5 if regen else 3.0) and health > 0.0 and not levers and (not one or asks)
	if pivot and not regen: throttle = 0.8 * (1.0 if dead_side == 0 else signf(wheel) * dead_side)      # one track held, the other pulls it round

	# where he wants to go, and whether he has to stop first
	var want := 1 if throttle > 0.05 else -1 if throttle < -0.05 else 0
	var rolling := int(signf(speed)) if v > 0.4 else 0
	var braking := want != 0 and (rolling != 0 and want != rolling or speed * want < -0.03)
	var way := want if want != 0 and not braking else rolling if rolling != 0 else 1
	var arc := _arc(regen, pivot, v)            # {w: rad/s round, r: metres of the arc}
	var twist_drag := float(surf[2]) * weight * float(spec.steer.contact) * 0.25 / (0.925 + 0.15 * float(arc.r) / gauge)
	var roll: float = surf[1] * weight * cos(slope) * (1.0 + w.roll)
	var hill := weight * fwd.y * way            # what the slope takes, going the way he goes
	var turning := 0.0                          # N at the tracks a clutch-and-brake turn costs
	if not regen and arc.w > 0.0: turning = (1.0 if pivot else 1.25) * twist_drag / float(arc.r)
	var outer := 1.0 if regen or arc.w == 0.0 else 1.0 + gauge * 0.5 / float(arc.r)

	_spot = pivot and not regen
	_choose_gear(dt, want if not braking else 0, absf(throttle), roll + hill + turning, health, v, outer)
	var k := _ratio(gear) * outer               # rad/s of the engine for each m/s of the tank
	var turned := v * k * RPM
	# with one gear left he keeps the clutch out till the tank has slowed down to it
	var over_rev: bool = w.stuck > 0 and turned > float(e.max) * 1.05
	var clutch := gear != 0 and _shift <= 0.0 and not over_rev
	var pull := 0.0
	var drag := roll + turning
	var idle: float = e.idle
	var steer_load := 0.0
	if regen and arc.w > 0.0: steer_load = twist_drag * float(arc.w) / (_eff(v) * maxf(idle, revs) / RPM)
	var goal := idle
	if clutch and want != 0 and not braking:
		var slip := turned < float(e.launch)
		goal = lerpf(idle, e.launch, absf(throttle)) if slip else turned
		var t := absf(throttle) * health * torque(maxf(goal, e.launch if slip else 0.0)) - steer_load
		pull = maxf(0.0, t) * _eff(v) * k
	elif clutch and turned > idle:
		goal = turned                           # foot off: the engine holds the tank back
		drag += 0.16 * torque(e.launch) * (turned / float(e.max)) * k / _eff(v)
	elif gear != 0 and _shift > 0.0: goal = clampf(turned, idle, float(e.max))
	elif regen and pivot: goal = lerpf(idle, e.calm, absf(wheel))
	var work := steer_load / _peak()
	if clutch and want != 0 and not braking: work += absf(throttle) * torque(maxf(goal, e.launch)) / _peak()
	if gear == 0 or not clutch: goal = maxf(goal, lerpf(idle, e.calm, call_revs))    # the gunner asks for revolutions
	if not running: goal = 0.0
	if goal > revs + 40.0: work = maxf(work, 0.35)     # it takes some to spin itself up
	effort = lerpf(effort, clampf(work, 0.0, 1.0) if running else 0.0, 1.0 - exp(-dt / 0.09))
	revs = move_toward(revs, goal, dt * (4000.0 if goal > revs else 2600.0))
	rpm = revs / float(e.max)
	# brakes locked on while he stands, and on a hill until the clutch has bitten
	if v < 0.6 and (want == 0 and not pivot or want != 0 and not clutch): drag += 9.0 * mass
	elif braking or dead_side == 2 or regen and pivot: drag += float(spec.brake) * mass * w.brakes
	elif dead_side != 0 and not pivot: drag += float(spec.brake) * mass * 0.4
	elif over_rev: drag += float(spec.brake) * mass * w.brakes * 0.25
	var before := speed
	var heavy: float = mass * 1.12 + (float(e.flywheel) * k * k if clutch and turned > float(e.launch) else 0.0)
	var next := speed + (pull * signf(want) - weight * fwd.y) / heavy * dt
	next = move_toward(next, 0.0, drag / heavy * dt)
	stalled = want != 0 and pull < absf(hill) + roll and v < 0.1

	# the tracks give that much, as far as they hold
	var hold: float = weight * bearing * float(surf[0])
	var push := clampf(mass * ((next - speed) / dt + G * fwd.y), -hold, hold)
	# the tracks pull at the ground, not at the middle of the tank: that offset IS the
	# squat under power and the dive under the brakes, so nothing else has to fake it
	_push(fwd * push, basis * Vector3(0, 0, center_of_mass.z))
	accel_now = lerpf(accel_now, clampf((next - before) / dt, -14, 14), minf(1.0, dt * 40.0))
	var side := floor_.cross(fwd).normalized()
	var slide := linear_velocity.dot(side)
	var side_hold := weight * SIDE_HOLD * bearing * float(surf[0])
	_force += side * clampf(mass * (G * side.y - slide * 0.5 / dt), -side_hold, side_hold)
	var spin := angular_velocity.dot(basis.y)
	var w_want := signf(wheel) * float(arc.w)
	var grip := side_hold * float(spec.steer.contact) * 0.5
	_twist += basis.y * clampf(inertia.y * (w_want - spin) * minf(1.0 / dt, 14.0), -grip, grip)

	var half := gauge * 0.5 * spin
	run_l = fmod(run_l + (speed - half) * dt, 500.0)
	run_r = fmod(run_r + (speed + half) * dt, 500.0)
	if w.side[0]: belt_l = fmod(belt_l + (speed - half) * dt, 500.0)
	if w.side[1]: belt_r = fmod(belt_r + (speed + half) * dt, 500.0)
	_coughs(dt, throttle)


## How fast the hull comes round and on what arc.
## Tiger: a shaft straight from the engine turns the suns of both epicyclics, at one of two
## speeds, so the rate goes with the revolutions alone and the arc widens with the gear.
## T-34: one clutch let go, then that track braked; the arc is what the driver makes of it.
func _arc(regen: bool, pivot: bool, v: float) -> Dictionary:
	var a := absf(wheel)
	if a < 0.05 or not running and v < 0.3 or not vitals.can_drive: return {"w": 0.0, "r": 1e6}
	if regen:
		var top: float = revs / float(spec.engine.max)
		var wide := _gear_speed(8) / float(spec.steer.wide) * top
		var tight := _gear_speed(1) / float(spec.steer.tight) * top
		var w := wide * smoothstep(0.05, 0.4, a) + (tight - wide) * smoothstep(0.45, 0.85, a)
		if not pivot and v < 0.05: w = 0.0
		return {"w": w, "r": 0.0 if pivot else v / maxf(1e-4, w)}
	var near := lerpf(gauge * 0.5, 13.0, clampf((v - 1.8) / 7.0, 0.0, 1.0))
	var r := lerpf(near * 3.0 + 5.0, near, smoothstep(0.35, 0.85, a))
	if pivot: r = gauge * 0.5
	elif spec.steer.kind == "regenerative" and vitals.works.side[0] and vitals.works.side[1]: r = maxf(r, 8.0)      # a Tiger on its brake levers
	return {"w": v / r * smoothstep(0.05, 0.2, a), "r": r}


## The most it ever gives.
func _peak() -> float:
	if _most == 0.0: for n in range(600, int(spec.engine.max), 50): _most = maxf(_most, torque(n))
	return maxf(_most, 1.0)


## Torque in N·m the engine gives at these revolutions with the pedal down; nothing past the governor.
func torque(n: float) -> float:
	var t: Array = spec.engine.torque
	var top: float = spec.engine.max
	if n > top: return maxf(0.0, float(t[-1][1]) * (1.0 - (n - top) / (top * 0.03)))
	for i in range(1, t.size()):
		if n <= t[i][0]: return remap(maxf(n, t[i - 1][0]), t[i - 1][0], t[i][0], t[i - 1][1], t[i][1])
	return t[-1][1]


## m/s in a gear at the engine's top revolutions.
func _gear_speed(i: int) -> float:
	var g: Dictionary = spec.gears
	var list: Array = g.forward if i > 0 else g.reverse
	return float(list[absi(i) - 1]) / 3.6 * float(spec.engine.max) / float(g.at)


func _ratio(i: int) -> float:
	return 0.0 if i == 0 else float(spec.engine.max) / RPM / _gear_speed(i)


## N at the tracks with the pedal down in that gear at that speed.
func _pull_in(i: int, v: float, health: float, outer := 1.0) -> float:
	var k := _ratio(i) * outer
	return torque(maxf(v * k * RPM, spec.engine.launch)) * health * _eff(v) * k


## What of the engine's work reaches the ground: the tracks eat more the faster they run.
func _eff(v: float) -> float:
	return maxf(0.4, float(spec.gears.eff) - 0.012 * v)


## The driver's head: which gear. `orders.gear` is what a person at the lever has set
## (0: the driver sees to it himself).
func _choose_gear(dt: float, want: int, pedal: float, load_n: float, health: float, v: float, outer: float) -> void:
	_kept = maxf(0.0, _kept - dt)
	if _shift > 0.0:
		_shift -= dt
		if _shift <= 0.0: gear = _next_gear
		return
	var g: Dictionary = spec.gears
	if want == 0:
		if v < 0.4: gear = 0
		return
	var n: int = (g.forward if want > 0 else g.reverse).size()
	var only := vitals.works.stuck
	var set_ := clampi(only if only > 0 else orders.gear, 0, n)
	if gear == 0 or signi(gear) != want:
		var first := set_
		if first == 0:
			first = 1               # with one track held only the lowest has the strength
			for i in range(0 if _spot else mini(g.start, n), 0, -1):
				if _pull_in(i * want, v, health, outer) > load_n + mass * 0.7:
					first = i
					break
		_shift_to(first * want, g.shift * 0.5)
		return
	var i := absi(gear)
	if set_ > 0:
		if set_ != i: _shift_to((i + signi(set_ - i)) * want, g.shift)
		return
	if _kept > 0.0: return
	var e: Dictionary = spec.engine
	var turned := v * _ratio(gear) * outer * RPM
	# while the clutch is out the hill and the ground go on taking speed: he allows for it
	var after := maxf(0.0, v - load_n / (mass * 1.12) * float(g.shift))
	var up := lerpf(float(e.down) * 1.25, e.up, sqrt(pedal))
	if i < n and turned > up:
		var sped := after * _ratio((i + 1) * want) * outer * RPM
		if sped > float(e.launch) * 0.75 and _pull_in((i + 1) * want, after, health, outer) * maxf(0.5, pedal) > load_n * 1.05: _shift_to((i + 1) * want, g.shift)
	elif i > 1 and accel_now * want < 0.04 and turned < float(e.up) * 0.95 and (turned < float(e.down) or _pull_in(gear, v, health, outer) < load_n):
		# down to the first that will pull him, over more than one if need be
		for j in range(i - 1, 0, -1):
			if after * _ratio(j * want) * outer * RPM > float(e.max) * 0.97: break
			if j == 1 or _pull_in(j * want, after, health, outer) > load_n + mass * 0.12:
				_shift_to(j * want, g.shift * 0.8)
				break


func _shift_to(i: int, secs: float) -> void:
	_next_gear = i
	_shift = secs
	_kept = secs + GEAR_HOLD


## The exhaust coughs when the pedal goes down hard or the gear goes in.
func _coughs(dt: float, throttle: float) -> void:
	_cough -= dt
	if _cough <= 0.0:
		var stab := absf(throttle) - _throttle_was > 0.35 and absf(throttle) > 0.5
		if stab or gear != _gear_was and gear != 0:
			_cough = 1.5
			event.emit("throttle" if stab else "shift", {})
	_gear_was = gear
	_throttle_was = absf(throttle)


# ---- turret and gun

## Where the turret and the gun stand in the world (the gun's x axis is the trunnion's).
func turret_transform(from := transform) -> Transform3D:
	return from * Transform3D(Basis(Vector3.UP, turret_yaw), Spec.v3(spec.at.turret))


func gun_transform(from := transform) -> Transform3D:
	return turret_transform(from) * Transform3D(Basis(Vector3.RIGHT, -gun_pitch), Spec.v3(spec.at.gun))


func muzzle() -> Vector3:
	return gun_transform() * Spec.v3(spec.at.muzzle)


func elev_min(yaw: float) -> float:
	var least := Spec.num(spec, "elevMin", -0.14)
	if not spec.has("gunElevOver"): return least
	var a := absf(rad_to_deg(wrapf(yaw, -PI, PI)))
	var t: Array = spec.gunElevOver
	var deg: float = t[0][1]
	if a > t[0][0]:
		deg = t[-1][1]
		for i in range(1, t.size()):
			if a < t[i][0]:
				deg = remap(a, t[i - 1][0], t[i][0], t[i - 1][1], t[i][1])
				break
	return maxf(least, deg_to_rad(deg))


## Turret and gun angles that send the round through `point`: the bore has to pass above
## it by the drop of the flight. {yaw, pitch, time}
func lay_solution(point: Vector3, v0: float, port := Vector3.ZERO) -> Dictionary:
	var gun := Spec.v3(spec.at.gun)
	var at := port if port != Vector3.ZERO else Spec.v3(spec.at.muzzle)
	var ox := gun.x + at.x
	var inv := basis.inverse()
	var lift := 0.0
	var yaw := 0.0
	var pitch := 0.0
	var time := 0.0
	for i in 3:
		var d := inv * (point - position + Vector3.UP * lift) - Spec.v3(spec.at.turret)
		var flat := maxf(0.5, Vector2(d.x, d.z).length())
		yaw = atan2(d.x, d.z) - asin(clampf(ox / flat, -1, 1))
		var z := maxf(0.25, sqrt(maxf(0.0, flat * flat - ox * ox)) - gun.z)
		var y := d.y - gun.y
		var reach := sqrt(y * y + z * z)
		pitch = atan2(y, z) - asin(clampf(at.y / reach, -1, 1))
		time = maxf(0.0, reach - at.z) / v0
		lift = 0.5 * G * time * time
	yaw = wrapf(yaw, -PI, PI)
	var can := clampf(pitch, elev_min(yaw), Spec.num(spec, "elevMax", 0.38))
	return {"yaw": yaw, "pitch": can, "time": time, "short": pitch - can}      # short: what the gun lacks to get there, below or above


## How fast the turret can come round now, rad/s. The Tiger's oil gear hangs on the main
## engine and goes with its revolutions, up to a minute for the circle and no faster; the
## T-34's electric motor does not. With no engine there is the handwheel, 720 turns of it
## for a circle.
func traverse_top() -> float:
	var l: Dictionary = spec.lay
	var deg: float = l.hand if vitals.works.trav_hand else 0.0
	if vitals.works.trav_power: deg = maxf(deg, minf(l.most, float(l.deg_per_1000) * revs / 1000.0) if l.kind == "hydraulic" else float(l.deg))
	return deg_to_rad(deg) * vitals.traverse


## How far the turret still has to go to where the gunner wants it, rad to the left.
func to_go() -> float:
	return wrapf(_asked - turret_yaw, -PI, PI) if _asked != INF else 0.0


## What the turret cannot do by itself any more: how far the hull has to come round for the gunner, rad to the left.
func hull_owes() -> float:
	if _asked == INF: return 0.0
	var w := vitals.works
	if w.jam == 2 or not w.trav_hand and not w.trav_power: return to_go()
	if w.jam == 0: return 0.0
	var off := wrapf(_asked - (w.sector.x + w.sector.y) * 0.5, -PI, PI)
	return off if absf(off) > (w.sector.y - w.sector.x) * 0.5 else 0.0


func _lay_gun(dt: float) -> void:
	var want := {"yaw": turret_yaw, "pitch": gun_pitch}
	var lead := 0.0
	if orders.by_hand: want = {"yaw": orders.lay.x, "pitch": orders.lay.y}
	elif not orders.hold_gun:
		want = lay_solution(orders.aim, spec.shells[shell].speed)
		if _asked != INF: lead = clampf(wrapf(want.yaw - _asked, -PI, PI) / dt, -0.4, 0.4)
	if vitals.numb > 0.0:
		want = {"yaw": turret_yaw, "pitch": gun_pitch}
		lead = 0.0
	_asked = want.yaw if not orders.by_hand and not orders.hold_gun else INF
	if not orders.by_hand:
		var free := hatches.aside(turret_yaw, gun_pitch)
		if not is_nan(free):
			want.yaw = free
			lead = 0.0
	var off := wrapf(want.yaw - turret_yaw, -PI, PI)
	var top := traverse_top()
	var push := deg_to_rad(spec.lay.accel)
	var goal := signf(off) * minf(absf(off) * 5.0, sqrt(absf(off) * push * 1.2)) + lead
	if absf(off) < 2e-5 and lead == 0.0: goal = 0.0
	turret_vel = move_toward(turret_vel, clampf(goal, -top, top), push * dt * (1.0 if top > 0.0 else 4.0))
	var was := turret_yaw
	turret_yaw = wrapf(turret_yaw + turret_vel * dt, -PI, PI)
	if vitals.works.jam == 1:
		# a bent ring lets it turn from here to there and no farther
		var s := vitals.works.sector
		var held := was + clampf(wrapf(turret_yaw - was, -PI, PI), minf(0.0, wrapf(s.x - was, -PI, PI)), maxf(0.0, wrapf(s.y - was, -PI, PI)))
		if held != turret_yaw and absf(wrapf(held - turret_yaw, -PI, PI)) > 1e-9:
			turret_yaw = wrapf(held, -PI, PI)
			turret_vel = 0.0
	call_revs = move_toward(call_revs, 1.0 if absf(off) > 0.12 and spec.lay.kind == "hydraulic" else 0.0, dt * 1.5)
	var least := elev_min(turret_yaw)
	var turn: float = deg_to_rad(spec.lay.elev) * vitals.pitch_speed
	var rate := maxf(turn, DECK_LIFT) if gun_pitch < least else turn
	var up := move_toward(gun_pitch, clampf(want.pitch, least, spec.elevMax), rate * dt)
	# an open lid or a man's head stops the barrel
	var got := hatches.pass_(was, gun_pitch, turret_yaw, up)
	if got[0] != turret_yaw: turret_vel = 0.0
	turret_yaw = got[0]
	gun_pitch = got[1]
	turret_rate = absf(turret_vel)
	hatches.step(dt, turret_yaw, gun_pitch)
	_said += dt
	if _said > 5.0 and (hatches.jam != "" or hatches.stuck != ""):
		_said = 0.0
		vitals.event.emit("in_the_way", {"gun": hatches.jam, "lid": hatches.stuck, "shut": hatches.shutting})


## The gun lies still enough to fire: turret, hull and springs have come to rest.
func steady() -> bool:
	return absf(speed) < 0.35 and turret_rate < 0.012 and absf(angular_velocity.dot(basis.x)) < 0.006 and absf(angular_velocity.dot(basis.y)) < 0.02


## Seconds for the next round from a good place; what the others cost more the Tiger's loader
## knows himself (Loader.extra). For a T-34 it is counted: the twenty in the turret, then the
## floor. Its loader spreads his work over what comes out of this.
func _load_seconds() -> float:
	var l: Dictionary = spec.load
	var s: float = l.quick + float(l.spread) * rng.randf()
	var k: String = orders.shell if int(ammo.get(orders.shell, 0)) > 0 else shell
	if l.has("ready") and (not loader.racks.at_hand(k) if loader != null else fired_n >= int(l.ready)): s += l.later
	return s


## His own choice of rounds instead of the usual one: what lies where, and what is in the gun.
## The one in the gun came out of its place, as it does by default.
func stow(plan: Dictionary) -> void:
	if loader == null or plan.is_empty(): return
	loader.racks.lay(plan)
	for k: String in ammo: ammo[k] = loader.racks.total(k)
	loader.chamber = ""
	loader.hands = ""
	var first: String = plan.get("gun", "AP")
	for k: String in [first] + Spec.rounds(id):
		if int(ammo.get(k, 0)) <= 0: continue
		loader.chamber = loader.lift(k)
		shell = k
		orders.shell = k
		break
	vitals.load_time = _load_seconds()
	vitals.recount()


func add_shake(amount: float) -> void:
	shake = minf(3.0, shake + amount)


func _recoil(dt: float) -> void:
	if recoil_z == 0.0 and recoil_vel == 0.0: return
	recoil_vel += (-recoil_z * 160.0 - recoil_vel * 17.0) * dt
	recoil_z += recoil_vel * dt
	if absf(recoil_z) < 0.002 and absf(recoil_vel) < 0.02:
		recoil_z = 0.0
		recoil_vel = 0.0


## The gun slams back and the whole tank rocks on its springs.
func kick() -> void:
	var s: Dictionary = spec.shells[shell]
	recoil_z = -float(spec.recoil)
	recoil_vel = 0.0
	var g := gun_transform()
	var kilos: float = 10.2 * pow(s.caliber / 88.0, 3.0)
	apply_impulse(-g.basis.z * kilos * s.speed * 1.35, g.origin - position)


## A round lies in the gun, or is on its way in: it stays there until it is fired. Whatever
## is called for then is the next one.
func chambered() -> bool:
	if ammo.get(shell, 0) <= 0: return false
	if loader != null: return loader.chamber != "" or loader.ram >= 0.0
	return reload <= Loader.RAM


func can_fire() -> bool:
	return alive() and vitals.numb <= 0.0 and reload <= 0.0 and vitals.works.gun_ok and ammo.get(shell, 0) > 0 and vitals.staffed("gunner")


func try_fire() -> bool:
	if not can_fire(): return false
	ammo[shell] -= 1
	fired_n += 1
	vitals.load_time = _load_seconds()
	vitals.recount()
	reload = vitals.reload_time
	reload_total = reload
	var g := gun_transform()
	var round := {
		"pos": muzzle(), "dir": Tank.scatter(rng, g.basis.z, dispersion), "shell": spec.shells[shell], "type": shell,
		"shooter": self, "bore": g.basis.z,
	}
	kick()
	_breech = 0.5 + 0.08 * rng.randf()
	if loader != null: loader.fired()
	if ammo.get(orders.shell, 0) > 0: shell = orders.shell
	fired.emit(round)
	if not vitals.works.tiger and vitals.works.is_out("recoil") and rng.randf() < 0.3:
		# nothing holds the gun back any more: it has torn itself off its cradle
		vitals.works.smash("gun_cradle")
		vitals.works.reckon()
	return true


## A direction a little off the bore: a bell curve either way, `spread` its sigma in radians.
static func scatter(r: RandomNumberGenerator, dir: Vector3, spread: float) -> Vector3:
	if spread <= 0.0: return dir.normalized()
	var a := dir.cross(Vector3.RIGHT if absf(dir.y) > 0.9 else Vector3.UP).normalized()
	var b := dir.cross(a).normalized()
	return (dir + a * r.randfn(0.0, spread) + b * r.randfn(0.0, spread)).normalized()


# ---- machine guns

func _machine_guns(dt: float) -> void:
	_coax_t -= dt
	_bow_t -= dt
	_coax_heat = maxf(0.0, _coax_heat - 8.0 * dt)
	_bow_heat = maxf(0.0, _bow_heat - 8.0 * dt)
	if mg_ammo <= 0 or vitals.numb > 0.0: return
	if orders.coax and _coax_t <= 0.0 and vitals.works.coax_ok and vitals.staffed("gunner") and spec.mgMounts.has("coax"):
		var m: Dictionary = spec.mgMounts.coax
		var type := Spec.mg(m.type)
		_coax_t = 1.0 / type.rof
		var g := gun_transform()
		_bullet(g * Vector3(m.x, m.y, m.z), g.basis.z, type, _coax_heat, 0.0, "coax")
		_coax_heat += 1.0
	if orders.bow and _bow_t <= 0.0 and vitals.works.bow_ok and vitals.staffed("radio") and spec.mgMounts.has("hull"):
		var dir := bow_dir(orders.bow_aim)
		if dir == Vector3.ZERO: return
		var m: Dictionary = spec.mgMounts.hull
		var type := Spec.mg(m.type)
		_bow_t = 1.0 / type.rof
		# held over by what the bullet falls on its way there
		var far := orders.bow_aim.distance_to(transform * Vector3(m.x, m.y, m.z))
		dir = (dir + Vector3.UP * 0.5 * 9.8 * far / pow(type.speed, 2.0)).normalized()
		_bullet(transform * Vector3(m.x, m.y, m.z), dir, type, _bow_heat, 1.5, "bow")
		_bow_heat += 1.0


func _bullet(at: Vector3, dir: Vector3, type: Dictionary, heat: float, extra: float, gun: String) -> void:
	mg_ammo -= 1
	mg_shots[gun] += 1
	fumes.mg_round()
	var sigma: float = (type.cone + extra) / 5.0 * MIL * (1.0 + minf(0.4, heat * 0.025))
	var a := dir.cross(Vector3.UP).normalized()
	var b := dir.cross(a).normalized()
	var d := (dir + a * rng.randfn(0.0, sigma) + b * rng.randfn(0.0, sigma)).normalized()
	mg_fired.emit({"pos": at, "dir": d, "speed": float(type.speed), "shooter": self, "gun": gun})


## The way the bow gun has to point to bear on `point`; zero when its ball does not turn that far.
func bow_dir(point: Vector3) -> Vector3:
	var m: Dictionary = spec.mgMounts.hull
	var d := point - transform * Vector3(m.x, m.y, m.z)
	if d.length() < 1.0: return Vector3.ZERO
	var q := basis.inverse() * d
	var yaw := atan2(q.x, q.z)
	var pitch := atan2(q.y, maxf(1e-6, Vector2(q.x, q.z).length()))
	if q.z <= 0.0 or absf(yaw) > m.yaw or pitch > m.up or pitch < -m.down: return Vector3.ZERO
	return d.normalized()


# ---- being hit

## The skin of the armour (data/shape_*.bin, made by tools/godot/shape.py out of the very model
## one sees): part -> TriangleMesh, each in the frame it moves with.
static func skin(id: String) -> Dictionary:
	if _skins.has(id): return _skins[id]
	var out := {}
	var f := FileAccess.open("res://data/shape_%s.bin" % id, FileAccess.READ)
	for part: String in ["hull", "turret", "gun"]:
		var m := TriangleMesh.new()
		var raw := f.get_buffer(f.get_32() * 36).to_float32_array()
		var pts := PackedVector3Array()
		pts.resize(raw.size() / 3)
		for i in pts.size(): pts[i] = Vector3(raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2])
		m.create_from_faces(pts)
		out[part] = m
	_skins[id] = out
	return out


## Which plate it is by the way it faces. A plate that is let down towards the front, however
## flat, is still the front; only what lies level is roof or floor.
static func _zone(n: Vector3, turret: bool) -> String:
	if absf(n.y) > (0.93 if turret else 0.993): return "top" if n.y > 0.0 else "bottom"
	if absf(n.z) >= absf(n.x): return "front" if n.z > 0.0 else "rear"
	return "side"


## The plate a segment meets first: {t, point, turret, gun, zone, p, dir, hp, hdir, yaw, normal,
## nl, gear}, or empty. The tracks and wheels stop nothing by themselves, but a round that has
## been through them says so (`gear`); one that meets nothing behind them ends there (zone "gear").
func struck(a: Vector3, b: Vector3) -> Dictionary:
	var hull := transform.affine_inverse()
	var la := hull * a
	var lb := hull * b
	var n := [Vector3.ZERO]
	if Armour.segment_box(la, lb, Vector3(-2.3, -0.2, -3.6), Vector3(2.3, 3.3, 3.8), n) < 0.0 and not AABB(Vector3(-2.3, -0.2, -3.6), Vector3(4.6, 3.5, 7.4)).has_point(la): return {}
	var hit := _plate(a, b)
	var way := (lb - la).normalized()
	if hit.is_empty():
		for side: float in [1.0, -1.0]:
			var lo := _gear_from(side)
			var g := Armour.segment_box(la, lb, lo, lo + _gear.size, n)
			if g < 0.0 or not hit.is_empty() and g >= hit.t: continue
			# what is behind the wheels may lie beyond this step of the flight
			var at := a.lerp(b, g)
			hit = _plate(at, at + (b - a).normalized() * 7.5)
			if hit.is_empty():
				hit = {"point": at, "turret": false, "gun": false, "zone": "gear", "p": hull * at, "dir": way, "normal": transform.basis * (n[0] as Vector3), "nl": n[0]}
			hit.t = g
	if hit.is_empty(): return {}
	hit.hp = hull * (hit.point as Vector3)
	hit.hdir = way
	hit.yaw = turret_yaw
	hit.gear = hit.zone == "gear" or not hit.turret and _through_gear(hit.hp, way)
	return hit


func _gear_from(side: float) -> Vector3:
	return _gear.position if side > 0.0 else Vector3(-_gear.end.x, _gear.position.y, _gear.position.z)


func _through_gear(p: Vector3, way: Vector3) -> bool:
	for side: float in [1.0, -1.0]:
		var lo := _gear_from(side)
		if Armour.segment_box(p - way * 9.0, p, lo, lo + _gear.size, [Vector3.ZERO]) >= 0.0: return true
	return false


func _plate(a: Vector3, b: Vector3) -> Dictionary:
	var best := {}
	var far := INF
	var parts := skin(spec.id)
	var frames := {"hull": transform, "turret": turret_transform(), "gun": gun_transform()}
	for part: String in parts:
		if burn.burst > 1 and part != "hull": continue       # the turret lies somewhere else
		var t: Transform3D = frames[part]
		var inv := t.affine_inverse()
		var h: Dictionary = (parts[part] as TriangleMesh).intersect_segment(inv * a, inv * b)
		if h.is_empty(): continue
		var at: Vector3 = t * (h.position as Vector3)
		if a.distance_to(at) >= far: continue
		far = a.distance_to(at)
		var own: Transform3D = frames["hull" if part == "hull" else "turret"]
		var home := own.affine_inverse()
		var dir := (home.basis * (b - a)).normalized()
		var nl := (home.basis * (t.basis * (h.normal as Vector3))).normalized()
		if nl.dot(dir) > 0.0: nl = -nl
		best = {"t": far / a.distance_to(b), "point": at, "turret": part != "hull", "gun": part == "gun", "zone": _zone(nl, part != "hull"), "p": home * at, "dir": dir, "normal": own.basis * nl, "nl": nl}
	return best


## Has this place, in the hull's frame, armour about it? One side may be open: there are gaps
## at the ring and about the mantlet that a single look can slip through.
func encloses(p: Vector3) -> bool:
	var at := transform * p
	var open_ := 0
	for d: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.BACK, Vector3.FORWARD]:
		if _plate(at, at + transform.basis * d * 8.0).is_empty(): open_ += 1
	return open_ < 2


## A man with his head out of a hatch whom this stretch of a bullet's way meets: {role, limb, t, point}, or empty. What
## strikes his open lid instead has "" for a role.
func bared(a: Vector3, b: Vector3) -> Dictionary:
	var best := {}
	if not hatches.out.values().has(true): return best
	var hull := transform.affine_inverse()
	var stand := {"yaw": turret_yaw, "pitch": gun_pitch, "recoil": 0.0}
	for role: String in hatches.out:
		if not hatches.up(role) or float(vitals.crew.get(role, 0.0)) <= 0.0: continue
		for p: Anatomy.Part in vitals.a.poses.get(role + "_out", []):
			var limb := Anatomy.limb_of(p.unit)
			if p.shape == Anatomy.Shape.BOX or limb.begins_with("leg"): continue
			var u := vitals.a.into(p.frame, hull * a, stand)
			var v := vitals.a.into(p.frame, hull * b, stand)
			var c := Geometry3D.get_closest_points_between_segments(u, v, p.a, p.b)
			var t := u.distance_to(c[0]) / maxf(0.001, u.distance_to(v))
			if c[0].distance_to(c[1]) <= p.r and (best.is_empty() or t < best.t): best = {"role": role, "limb": limb, "t": t, "point": a.lerp(b, t)}
	if best.is_empty() or best.role != "commander": return best
	var s := Hatches.shield(spec.id, vitals.a.into(1, hull * a, stand), vitals.a.into(1, hull * b, stand))
	return {"role": "", "limb": "", "t": s, "point": a.lerp(b, s)} if s >= 0.0 and s < best.t else best


## Where such a man's head is, for those who lay on it; INF while they are all under their lids, or behind an open one
## for him who looks from `from`.
func head(from := Vector3.INF) -> Vector3:
	for role: String in hatches.out:
		if not hatches.up(role) or float(vitals.crew.get(role, 0.0)) <= 0.0: continue
		for p: Anatomy.Part in vitals.a.poses.get(role + "_out", []):
			if Anatomy.limb_of(p.unit) != "head": continue
			var at := transform * (vitals.a.pivot + p.mid.rotated(Vector3.UP, turret_yaw) if p.frame == 1 else p.mid)
			if from == Vector3.INF or bared(from, at + Vector3.UP * p.r * 0.5).get("role", "") == role: return at + (Vector3.UP * p.r * 0.5 if from != Vector3.INF else Vector3.ZERO)
	return Vector3.INF


## A round has come: what it does, and the shove it gives.
func take(hit: Dictionary, with: Dictionary, dir: Vector3) -> Dictionary:
	var res := vitals.apply_hit(hit, with)
	vitals.shaken(res.result, with.caliber)
	_close_film(res)
	add_shake({"ricochet": 0.7, "nonpen": 1.0}.get(res.result, 1.4))
	apply_impulse(dir * 9.0 * with.speed * 0.6, hit.point - position)
	_mark(hit, res.result, with.caliber, hit.dir)
	if res.result == "pen" or res.result == "kill":
		_holes = mini(_holes + 1, 4)
		fumes.haze = minf(1.0, fumes.haze + 0.3)
	return res


## What the plate carries afterwards, in the frame of the part that was struck, so the
## view can put a hole, a gouge or a scar of bare metal exactly where the round landed.
## `kind`: pen | nonpen | ricochet | mg | blast. `lie` is the way the round was going,
## which decides which way a gouge is drawn and how long it is.
func _mark(hit: Dictionary, kind: String, caliber: float, lie: Vector3) -> void:
	var n: Vector3 = hit.get("nl", -lie)
	if hit.get("zone", "") == "gear": return
	marks.append({
		"turret": hit.turret, "p": hit.p, "n": n, "lie": lie, "kind": kind, "caliber": caliber,
		"bite": acos(clampf(absf(lie.dot(n)), 0, 1)), "at": Time.get_ticks_msec() * 0.001,
	})
	if marks.size() > 96: marks = marks.slice(marks.size() - 96)


## A burst of bullets or splinters scars the paint without doing anything else.
func scuff(hit: Dictionary, caliber: float) -> void:
	_mark(hit, "mg", caliber, hit.dir)


func _close_film(res: Dictionary) -> void:
	if res.result == "dead" or res.result == "none": return
	var after := vitals.record()
	after.merge({"blown": vitals.exploded, "toll": vitals.toll()})
	vitals.film.merge({"result": res.result, "events": res.events.duplicate(), "losses": res.losses.duplicate(), "after": after,
		"pose": {"at": transform, "yaw": turret_yaw, "pitch": gun_pitch, "l": belt_l, "r": belt_r, "z": recoil_z, "wl": run_l, "wr": run_r, "lids": hatches.k.duplicate()}}, true)


## How far from a place inside to the armour on the other side, going that way. Between hull and
## turret there is a plate to be passed that is no wall.
func far_wall(o: Vector3, d: Vector3) -> float:
	var way := 0.0
	for i in 4:
		var a := o + d * (way + 0.03)
		var h := _plate(transform * a, transform * (a + d * 9.0))
		if h.is_empty(): return way if i > 0 else 9.0
		way = o.distance_to(transform.affine_inverse() * (h.point as Vector3))
		if not encloses(o + d * (way + 0.10)): break
	return way


## How turret, gun and men stand, for Anatomy.
func stands() -> Dictionary:
	var how := {}
	var poses := vitals.a.poses
	for r: String in vitals.roles:
		if vitals.crew[r] <= 0.0: how[r] = "away"
		elif hatches.out.get(r, false) and poses.has(r + "_out"): how[r] = r + "_out"
		elif r == "loader" and loader != null and loader.hands == "" and loader.chamber == "" and gun_pitch < 0.15: how[r] = "loader_bent"
	return {"yaw": turret_yaw, "pitch": gun_pitch, "recoil": recoil_z, "men": how}


## Every cartridge where it lies now, hull frame, from its base to its tip.
func cartridges() -> Array:
	var out: Array = []
	if loader == null: return out
	var long := vitals.a.long
	for c: Stowage.Cell in loader.racks.cells:
		if c.kind == "": continue
		var at := loader.where(c)
		out.append({"a": at.origin, "b": at * Vector3(0, 0, long.get(c.kind, 0.9)), "r": 0.056, "kind": c.kind, "bin": c.bin, "cell": c})
	return out


## It is no use any more: the case is torn, the powder runs out.
func _spoil(c: Dictionary) -> void:
	var cell: Stowage.Cell = c.cell
	if cell.kind == "" or loader.next == cell: return
	ammo[cell.kind] = maxi(0, int(ammo.get(cell.kind, 0)) - 1)
	cell.kind = ""
	loader.racks.sink(cell.bin)


func blast(at: Vector3, r: float) -> Dictionary:
	if position.distance_to(at) > r + radius: return {"result": "none", "events": [], "losses": []}
	var res := vitals.apply_blast(transform.affine_inverse() * at, r)
	_close_film(res)
	if res.result in ["nonpen", "pen", "kill"]: vitals.benumb(1.2)
	if res.result != "none" and res.result != "dead": add_shake(1.0 + 2.0 * (1.0 - minf(1.0, position.distance_to(at) / (r + radius))))
	return res
