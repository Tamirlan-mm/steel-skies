class_name Tank extends RigidBody3D
## One tank as a body with weight: springs, tracks, turret, gun and its machine guns.
## It obeys `orders` and does not know whether a person, the network or the AI wrote
## them. The laws of driving and laying are the old game's; what was a drawn attitude
## there is a real mass on real springs here.
## Frame: +z ahead, +x left, +y up, origin on the ground under the middle.

signal fired(round: Dictionary)
signal mg_fired(bullet: Dictionary)
signal smoke_laid(at: Vector3, dir: Vector3)
signal event(kind: String, data: Dictionary)

const G := 9.8
const SAG := 0.11           ## m the springs give under the tank's own weight (about 1.5 Hz)
const DAMPING := 0.4        ## of critical: torsion bars with dampers at the ends only
const TRAVEL := 0.22        ## m of wheel travel before the stops
const HOLD := 1.15          ## what a track pulls on firm ground, share of the weight
const SIDE_HOLD := 1.6      ## what it holds sideways: the grousers bite into the soil
const GEAR_HOLD := 0.6      ## s a gear is kept before the lever may go the other way
const DECK_LIFT := 0.6
const BASE_DISPERSION := 0.0012
const DISP_MOVE := 0.005
const DISP_SLEW := 0.0024
const DISP_PITCH := 0.005
const DISP_SHAKE := 0.0018
const DISP_SHAKE_DECAY := 0.0028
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
var radius := 4.0
var bound := 420.0      ## the edge of the map; the tests take it away

# driving
var speed := 0.0
var accel_now := 0.0
var slope := 0.0
var gear := 0               ## -2 .. 8, 0 = neutral
var rpm := 0.0              ## 0..1
var engine_heat := 0.0
var stalled := false
var run_l := 0.0            ## m each track has run
var run_r := 0.0
var belt_l := 0.0           ## the same, but a broken track lies still
var belt_r := 0.0
var wheels: Array = []      ## {x, z, d}: how far each wheel stands below its place
var bearing := 0.0          ## share of the weight that stands on the tracks
var _gear_dir := 0
var _gear_i := 0
var _shift := 0.0
var _kept := 0.0
var _throttle_was := 0.0
var _cough := 0.0
var _k := 0.0
var _c := 0.0
var _k_pitch := 0.0    ## N·m a radian of pitch costs: how far it squats and dives
var _bumpers: Array = []    ## sprocket and idler, which strike before the wheels do

# gun
var turret_yaw := 0.0
var gun_pitch := 0.0
var turret_rate := 0.0
var dispersion := 0.0
var shake := 0.0
var recoil_z := 0.0
var recoil_vel := 0.0
var shell := "AP"
var ammo := {}
var mg_ammo := 0
var reload := 1.5
var reload_total := 1.5
var _breech := 0.0          ## seconds until the breech opens on the last round
var _holes := 0
var _coax_t := 0.0
var _bow_t := 0.0
var _coax_heat := 0.0
var _bow_heat := 0.0


func setup(tank_id: String, land: Ground, seed_n := 0) -> Tank:
	id = tank_id
	spec = Spec.of(id)
	ground = land
	if seed_n: rng.seed = seed_n
	else: rng.randomize()
	vitals = Vitals.new(spec, rng)
	vitals.event.connect(func(kind: String, data: Dictionary) -> void: event.emit(kind, data))
	for s: String in spec.shells: ammo[s] = int(spec.shells[s].count)
	mg_ammo = int(spec.mg.ammo)
	reload_total = spec.reload
	dispersion = Spec.num(spec, "dispersion", BASE_DISPERSION)
	radius = spec.hull.len * 0.5
	_build_body()
	return self


func _build_body() -> void:
	mass = spec.mass * 1000.0
	can_sleep = false
	continuous_cd = false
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
	var at := Spec.v3(spec.at.turret)
	var tlo := Spec.v3(spec.turretBox[0])
	var thi := Spec.v3(spec.turretBox[1])
	_add_box(at + Vector3(tlo.x, 0, tlo.x), at + Vector3(thi.x, thi.y, thi.x))
	# springs: one to a wheel, both sides
	var n := int(road.count)
	var gauge := Spec.num(spec, "trackGauge", spec.hull.w - ch.trackW)
	for side: float in [1.0, -1.0]:
		for i in n:
			wheels.append({"x": side * gauge * 0.5, "z": lerpf(road.from, road.to, float(i) / (n - 1)), "d": 0.0, "was": 0.0})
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
	return vitals.alive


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


func _physics_process(dt: float) -> void:
	vitals.speed = speed
	vitals.step(dt, orders)
	if alive() and orders.smoke and vitals.kit.smoke > 0:
		vitals.kit.smoke -= 1
		var f := turret_transform().basis.z
		f = Vector3(f.x, 0, f.z).normalized()
		smoke_laid.emit(position + f * 14.0, f)
	orders.clear_buttons()
	_air(dt)
	var surf := ground.surface(position.x, position.z)
	_springs()
	_drive(dt, surf)
	if not alive(): return
	_lay_gun(dt)
	_settle_sight(dt)
	_recoil(dt)
	reload = maxf(0.0, reload - dt)
	if orders.shell != shell and ammo.get(orders.shell, 0) > 0:
		shell = orders.shell
		reload = maxf(reload, vitals.reload_time * 0.7)
		reload_total = maxf(reload_total, reload)
	if orders.fire: try_fire()
	_machine_guns(dt)


## The air the crew breathe: what the gun put into it, what the fan and the hatches take out.
func _air(dt: float) -> void:
	if _breech > 0.0:
		_breech -= dt
		if _breech <= 0.0: fumes.shot(spec.shells[shell].caliber)
	fumes.fan = vitals.ok.engine and vitals.alive
	fumes.speed = speed
	fumes.burning = vitals.burning
	fumes.hatches = _holes + (1 if vitals.burning else 0)
	fumes.step(dt)
	var t := fumes.toll(dt)
	vitals.hands = t.hands
	if t.harm > 0.0:
		for r: String in vitals.roles:
			if vitals.crew[r] > 0.0: vitals.hurt(r, t.harm)


# ---- the ground and the springs

func _springs() -> void:
	var dt := get_physics_process_delta_time()
	var t := transform
	var up := t.basis.y
	var com := t * center_of_mass
	var sum := 0.0
	for w: Dictionary in wheels:
		var p: Vector3 = t * Vector3(w.x, 0, w.z)
		var d := _reach(p, up)
		if w.was == INF: w.was = d
		var x := d + SAG
		var f: float = _k * x + _c * (d - float(w.was)) / dt
		if x > SAG + TRAVEL: f += _k * 4.0 * (x - SAG - TRAVEL)
		w.was = d
		w.d = clampf(-d, -TRAVEL, SAG)
		if x <= 0.0 or f <= 0.0: continue
		f = minf(f, mass * G)
		sum += f
		apply_force(up * f, p - t.origin)
	for b: Vector3 in _bumpers:
		var p := t * Vector3(b.x, 0, b.z)
		var x: float = _reach(p, up) - b.y
		if x <= 0.0: continue
		var v := (linear_velocity + angular_velocity.cross(p - com)).dot(up)
		var f := clampf(_k * 5.0 * x - _c * 2.0 * v, 0.0, mass * G * 2.0)
		apply_force(up * f, p - t.origin)
	bearing = clampf(sum / (mass * G), 0.0, 1.3)


## How far along `up` the ground stands above point p (below it: negative).
func _reach(p: Vector3, up: Vector3) -> float:
	var d := 0.0
	for i in 2:
		var q := p + up * d
		d += (ground.height(q.x, q.z) - q.y) / maxf(0.3, up.y)
	return d


# ---- engine, gearbox, tracks

func _drive(dt: float, surf: Array) -> void:
	var gb: Dictionary = spec.gearbox
	var ok := vitals.ok
	var on := bool(ok.tracks) and vitals.can_drive
	var throttle := clampf(orders.throttle, -1, 1) if on else 0.0
	if not ok.radiator: engine_heat = minf(1.0, engine_heat + dt * 0.045 * (0.3 + absf(throttle)))
	else: engine_heat = maxf(0.0, engine_heat - dt * 0.09)
	var power: float = (1.0 if ok.engine else 0.25) * (1.0 if ok.transmission else 0.4) * (1.0 - 0.45 * engine_heat) * vitals.drive * vitals.command
	var grip: float = surf[0]
	var fwd := basis.z
	speed = linear_velocity.dot(fwd)
	slope = _lie(position.x, position.z, fwd).slope
	var before := speed
	var next := _next_speed(dt, throttle, power, grip, surf[1], surf[3], gb)

	# steering: what the driver may ask of the tracks at this speed
	var w_want := 0.0
	var steer := clampf(orders.steer, -1, 1)
	if on and absf(steer) > 0.05:
		var v := absf(speed)
		var rate := 0.0
		var top: float = spec.maxSpeed
		if spec.neutralSteer and v < 0.8: rate = spec.turnRate * 0.62 * power
		else: rate = spec.turnRate * clampf(v / maxf(1.0, top * 0.28), 0, 1) * (1.0 - 0.32 * v / maxf(1.0, top)) * power
		w_want = steer * rate * surf[2]
		next -= next * clampf(absf(steer) * (0.3 + 0.45 * (1.0 - grip)) * dt, 0.0, 0.5)
	if absf(position.x) > bound and position.x * fwd.x * next > 0.0 or absf(position.z) > bound and position.z * fwd.z * next > 0.0: next = 0.0

	# the tracks give that much, as far as they hold
	var hold := mass * G * HOLD * bearing
	var pull := mass * ((next - speed) / dt + G * fwd.y)
	pull = clampf(pull, -hold * maxf(0.75, grip), hold * maxf(0.75, grip))
	# the tracks pull at the ground, not at the middle of the tank: that offset IS the
	# squat under power and the dive under the brakes, so nothing else has to fake it
	apply_force(fwd * pull, basis * Vector3(0, 0, center_of_mass.z))
	accel_now = lerpf(accel_now, clampf((next - before) / dt, -14, 14), minf(1.0, dt * 40.0))
	var side := basis.x
	var slip := linear_velocity.dot(side)
	var side_hold := mass * G * SIDE_HOLD * bearing * maxf(0.75, grip)
	apply_central_force(side * clampf(mass * (G * side.y - slip * 0.5 / dt), -side_hold, side_hold))
	var spin := angular_velocity.dot(basis.y)
	var twist: float = side_hold * float(spec.hull.len) * 0.42
	apply_torque(basis.y * clampf(inertia.y * (w_want - spin) * minf(1.0 / dt, 14.0), -twist, twist))

	var half: float = Spec.num(spec, "trackGauge", spec.hull.w - spec.chassis.trackW) * 0.5 * spin
	run_l = fmod(run_l + (speed - half) * dt, 500.0)
	run_r = fmod(run_r + (speed + half) * dt, 500.0)
	if ok.tracks:
		belt_l = fmod(belt_l + (speed - half) * dt, 500.0)
		belt_r = fmod(belt_r + (speed + half) * dt, 500.0)


## The speed the engine, the gears, the hill and the brakes leave after `dt`.
func _next_speed(dt: float, throttle: float, power: float, grip: float, top: float, roll: float, gb: Dictionary) -> float:
	var v := speed
	var sp := absf(v)
	var max_r := Spec.num(spec, "maxReverse", spec.maxSpeed * 0.32)
	var want := 1 if throttle > 0.05 else -1 if throttle < -0.05 else 0
	var rolling := int(signf(v)) if sp > 0.4 else 0
	var turning := want != 0 and rolling != 0 and want != rolling
	if want != 0 and not turning:
		if _gear_dir != want:
			_gear_dir = want
			_gear_i = 0
			_shift = gb.shift
		_gear_i = mini(_gear_i, (gb.forward if want > 0 else gb.reverse).size() - 1)
	elif want == 0 and sp < 0.2:
		_gear_dir = 0
		_gear_i = 0
	var way := want if want != 0 else rolling if rolling != 0 else 1
	var grade := slope * way
	var limit := Spec.num(spec, "climbMax", 0.58) * (0.6 + 0.4 * grip)
	stalled = want != 0 and grade > limit and power > 0.0
	var loss := 0.0 if stalled else clampf(1.0 - grade / maxf(0.05, limit) * 0.55, 0.2, 1.1)
	var gears: Array = gb.reverse if _gear_dir < 0 else gb.forward
	var ceiling: float = max_r if _gear_dir < 0 else spec.maxSpeed
	var gear_top := maxf(0.5, ceiling * gears[_gear_i])
	var deliver := maxf(0.4, gear_top * power * top * loss)
	var revs := clampf(sp / gear_top, 0, 1.05)
	_kept = maxf(0.0, _kept - dt)
	if _shift > 0.0: _shift -= dt
	elif _gear_dir != 0:
		# A gear just taken is held for a moment, the way a driver holds one. Without
		# that, a hill makes the lever hunt: the torque cut of the shift itself drops
		# the speed below the gear's own floor and it comes straight back down.
		if not stalled and sp / deliver > 0.95 and _gear_i < gears.size() - 1:
			_gear_i += 1
			_shift = gb.shift
			_kept = GEAR_HOLD
		elif revs < 0.35 and _gear_i > 0 and _kept <= 0.0:
			_gear_i -= 1
			_shift = gb.shift * 0.6
			_kept = GEAR_HOLD
	var shifting := _shift > 0.0
	var blip := 0.3 * absf(throttle) if absf(throttle) > 0.05 and revs < 0.15 else 0.0
	rpm = clampf(0.1 + 0.85 * revs + blip - (0.3 if shifting else 0.0), 0, 1)
	var was := gear
	gear = _gear_dir * (_gear_i + 1)
	_cough -= dt
	if _cough <= 0.0:
		var stab := absf(throttle) - _throttle_was > 0.35 and absf(throttle) > 0.5
		if stab or gear != was and gear != 0:
			_cough = 1.5
			event.emit("throttle" if stab else "shift", {})
	_throttle_was = absf(throttle)

	var pull := clampf(0.62 / maxf(0.1, gears[_gear_i]), 0.85, 2.6)
	var a: float = spec.accel * pull * (0.55 + 0.85 * rpm - 0.5 * rpm * rpm) * power * grip
	if shifting: a *= 0.05
	var target := 0.0
	if turning: a = spec.accel * 1.6 * power
	elif not stalled and want != 0: target = want * deliver
	v = move_toward(v, target, maxf(0.5, a) * dt)
	v -= G * sin(slope) * 0.42 * dt
	if want == 0: v = move_toward(v, 0.0, spec.accel * 0.55 * roll * dt)
	var over := (max_r if _gear_dir < 0 else float(spec.maxSpeed)) * 1.3
	return clampf(v, -over, over)


# ---- turret and gun

## Where the turret and the gun stand in the world (the gun's x axis is the trunnion's).
func turret_transform(from := transform) -> Transform3D:
	return from * Transform3D(Basis(Vector3.UP, turret_yaw), Spec.v3(spec.at.turret))


func gun_transform(from := transform) -> Transform3D:
	return turret_transform(from) * Transform3D(Basis(Vector3.RIGHT, -gun_pitch), Spec.v3(spec.at.gun))


func muzzle() -> Vector3:
	return gun_transform() * Spec.v3(spec.at.muzzle)


func elev_min(yaw: float) -> float:
	var least := -0.14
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
	return {"yaw": yaw, "pitch": clampf(pitch, elev_min(yaw), Spec.num(spec, "elevMax", 0.38)), "time": time}


func _lay_gun(dt: float) -> void:
	var was := turret_yaw
	var want := {"yaw": turret_yaw, "pitch": gun_pitch}
	if not orders.hold_gun: want = lay_solution(orders.aim, spec.shells[shell].speed)
	turret_yaw = wrapf(rotate_toward(turret_yaw, want.yaw, vitals.traverse * dt), -PI, PI)
	turret_rate = absf(wrapf(turret_yaw - was, -PI, PI)) / dt
	var least := elev_min(turret_yaw)
	var rate := maxf(vitals.pitch_speed, DECK_LIFT) if gun_pitch < least else vitals.pitch_speed
	gun_pitch = move_toward(gun_pitch, maxf(want.pitch, least), rate * dt)


func _settle_sight(dt: float) -> void:
	var rock := absf(angular_velocity.dot(basis.x))
	var stir: float = absf(speed) / maxf(1.0, spec.maxSpeed) * DISP_MOVE + turret_rate * DISP_SLEW + rock * DISP_PITCH + shake
	var g := vitals.seat_health("gunner")
	var hands := 1.0 + (1.0 - g) * 0.8 if g > 0.0 else 2.1
	var target := minf(0.04, (Spec.num(spec, "dispersion", BASE_DISPERSION) + stir) * hands * (1.0 if vitals.ok.barrel else 8.0))
	dispersion += (target - dispersion) * minf(1.0, (10.0 if target > dispersion else 1.6) * dt)
	shake = maxf(0.0, shake - dt * DISP_SHAKE_DECAY)


func add_shake(amount: float) -> void:
	shake = minf(0.02, shake + DISP_SHAKE * amount)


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
	recoil_z = -clampf(s.caliber / 620.0, 0.1, 0.42)
	recoil_vel = 0.0
	var g := gun_transform()
	var kilos: float = 10.2 * pow(s.caliber / 88.0, 3.0)
	apply_impulse(-g.basis.z * kilos * s.speed * 1.35, g.origin - position)


func can_fire() -> bool:
	return alive() and reload <= 0.0 and vitals.ok.breech and ammo.get(shell, 0) > 0 and vitals.staffed("gunner")


func try_fire() -> bool:
	if not can_fire(): return false
	reload = vitals.reload_time
	reload_total = reload
	ammo[shell] -= 1
	var g := gun_transform()
	var spread := dispersion
	var round := {
		"pos": muzzle(), "dir": Tank.scatter(rng, g.basis.z, spread), "shell": spec.shells[shell], "type": shell,
		"shooter": self, "bore": g.basis.z,
	}
	kick()
	_breech = 0.5 + 0.08 * rng.randf()
	shake = minf(0.02, shake + spread * 0.35)
	fired.emit(round)
	return true


## A direction somewhere inside the cone, denser towards the middle.
static func scatter(r: RandomNumberGenerator, dir: Vector3, spread: float) -> Vector3:
	if spread <= 0.0: return dir.normalized()
	var a := dir.cross(Vector3.RIGHT if absf(dir.y) > 0.9 else Vector3.UP).normalized()
	var b := dir.cross(a).normalized()
	var m := tan(spread) * sqrt(r.randf()) * (0.55 + r.randf() * 0.6)
	var t := r.randf() * TAU
	return (dir + a * cos(t) * m + b * sin(t) * m).normalized()


# ---- machine guns

func _machine_guns(dt: float) -> void:
	_coax_t -= dt
	_bow_t -= dt
	_coax_heat = maxf(0.0, _coax_heat - 8.0 * dt)
	_bow_heat = maxf(0.0, _bow_heat - 8.0 * dt)
	if mg_ammo <= 0: return
	if orders.coax and _coax_t <= 0.0 and vitals.staffed("gunner") and spec.mgMounts.has("coax"):
		var m: Dictionary = spec.mgMounts.coax
		var type := Spec.mg(m.type)
		_coax_t = 1.0 / type.rof
		var g := gun_transform()
		_bullet(g * Vector3(m.x, m.y, m.z), g.basis.z, type, _coax_heat, 0.0, "coax")
		_coax_heat += 1.0
	if orders.bow and _bow_t <= 0.0 and vitals.staffed("radio") and spec.mgMounts.has("hull"):
		var dir := bow_dir(orders.bow_aim)
		if dir == Vector3.ZERO: return
		var m: Dictionary = spec.mgMounts.hull
		var type := Spec.mg(m.type)
		_bow_t = 1.0 / type.rof
		_bullet(transform * Vector3(m.x, m.y, m.z), dir, type, _bow_heat, 1.5, "bow")
		_bow_heat += 1.0


func _bullet(at: Vector3, dir: Vector3, type: Dictionary, heat: float, extra: float, gun: String) -> void:
	mg_ammo -= 1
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

## The nearest plate a segment meets: {t, point, turret, zone, p, dir, hp, hdir, yaw, normal}, or empty.
func struck(a: Vector3, b: Vector3) -> Dictionary:
	var best := {}
	var n := [Vector3.ZERO]
	for part in 2:
		var t := turret_transform() if part == 1 else transform
		var inv := t.affine_inverse()
		var box: Array = spec.turretBox if part == 1 else spec.hullBox
		var la := inv * a
		var lb := inv * b
		var s := Armour.segment_box(la, lb, Spec.v3(box[0]), Spec.v3(box[1]), n)
		if s < 0.0 or not best.is_empty() and s >= best.t: continue
		var hull := transform.affine_inverse()
		best = {
			"t": s, "point": a.lerp(b, s), "turret": part == 1, "zone": Armour.zone_of(n[0]), "p": la.lerp(lb, s),
			"dir": (lb - la).normalized(), "hp": hull * a.lerp(b, s), "hdir": (hull.basis * (b - a)).normalized(),
			"yaw": turret_yaw, "normal": t.basis * n[0], "nl": n[0],
		}
	return best


## A round has come: what it does, and the shove it gives.
func take(hit: Dictionary, with: Dictionary, dir: Vector3) -> Dictionary:
	var res := vitals.apply_hit(hit, with)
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
	marks.append({
		"turret": hit.turret, "p": hit.p, "n": n, "lie": lie, "kind": kind, "caliber": caliber,
		"bite": acos(clampf(absf(lie.dot(n)), 0, 1)), "at": Time.get_ticks_msec() * 0.001,
	})
	if marks.size() > 96: marks = marks.slice(marks.size() - 96)


## A burst of bullets or splinters scars the paint without doing anything else.
func scuff(hit: Dictionary, caliber: float) -> void:
	_mark(hit, "mg", caliber, hit.dir)


func blast(at: Vector3, r: float) -> Dictionary:
	if position.distance_to(at) > r + radius: return {"result": "none", "events": [], "modules": []}
	var res := vitals.apply_blast(transform.affine_inverse() * at, r)
	if res.result != "none" and res.result != "dead": add_shake(1.0 + 2.0 * (1.0 - minf(1.0, position.distance_to(at) / (r + radius))))
	return res
