class_name Bot extends RefCounted
## The other crew. It sees what a man could see from its turret, needs time to notice and
## to lay, halts to fire, keeps its bow to the gun, goes round houses and trees, and backs
## off when it is hurt. It only writes `Orders`, as a player does.

const ERROR := 0.011        ## rad, the first lay on a new target
const SETTLED := 0.0016     ## rad, after a good while on it

var me: Tank
var foe: Tank
var battle: Battle
var rng := RandomNumberGenerator.new()
var seen := false
var noticed := 0.0          ## 0..1
var on_target := 0.0
var last_seen := Vector3.INF
var goal := Vector3.INF
var _look := 0.0
var _err := Vector2.ZERO
var _err_t := 0.0
var _halt := 0.0
var _move := 0.0
var _back := 0.0
var _stuck := 0.0
var _turn := 1.0
var _side := 1.0
var _way := 0.0
var _way_t := 0.0
var _shaken := 0.0
var _smoked := 0.0


func _init(tank: Tank, enemy: Tank, b: Battle) -> void:
	me = tank
	foe = enemy
	battle = b
	rng.randomize()
	_side = 1.0 if rng.randf() < 0.5 else -1.0
	last_seen = enemy.position + Vector3(rng.randf_range(-90, 90), 0, rng.randf_range(-90, 90))


func eye() -> Vector3:
	return me.turret_transform() * Vector3(0, 1.1, 0)


static func middle(t: Tank) -> Vector3:
	return t.position + t.basis.y * (float(t.spec.hull.trackH) + float(t.spec.hull.h) * 0.6)


## A round struck home: they fall back, or pop smoke.
func struck(result: String) -> void:
	_shaken = 6.0 if result == "pen" else maxf(_shaken, 1.5)
	noticed = 1.0
	last_seen = foe.position


func step(dt: float) -> void:
	var o := me.orders
	o.fire = false
	o.coax = false
	if not me.alive() or not foe.alive():
		o.throttle = 0.0
		o.steer = 0.0
		return
	_shaken = maxf(0.0, _shaken - dt)
	_smoked = maxf(0.0, _smoked - dt)
	_look -= dt
	if _look <= 0.0:
		_look = 0.22
		seen = battle.sees(eye(), middle(foe)) or battle.sees(eye(), foe.turret_transform() * Vector3(0, 0.5, 0))
	var d := me.position.distance_to(foe.position)
	if seen:
		# a big thing that moves or fires is picked out sooner than one that sits still
		var rate := clampf(420.0 / maxf(60.0, d), 0.25, 3.0) * (1.6 if absf(foe.speed) > 2.0 else 0.8)
		noticed = minf(1.0, noticed + rate * dt * 0.7)
		if noticed >= 1.0:
			last_seen = foe.position
			on_target += dt
	else:
		noticed = maxf(0.0, noticed - dt * 0.12)
		on_target = maxf(0.0, on_target - dt * 2.0)
	_gun(dt, d)
	_drive(dt, d)
	var v := me.vitals
	if v.burning: o.extinguish = true
	if _shaken > 0.0 and v.fitness() < 0.75: o.first_aid = true
	if _shaken > 3.0 and v.kit.smoke > 0 and _smoked <= 0.0 and v.fitness() < 0.7:
		o.smoke = true
		_smoked = 30.0


func _gun(dt: float, d: float) -> void:
	var o := me.orders
	var known := seen and noticed >= 1.0
	_err_t -= dt
	if _err_t <= 0.0:
		_err_t = rng.randf_range(0.9, 1.6)
		var s := maxf(SETTLED, ERROR * exp(-on_target / 4.5)) * (1.0 + absf(me.speed) * 0.12 + (0.6 if _shaken > 0.0 else 0.0))
		_err = Vector2(rng.randfn(0.0, s), rng.randfn(0.0, s * 0.7))
	o.hold_gun = not known and on_target <= 0.0 and last_seen == Vector3.INF
	var shell: Dictionary = me.spec.shells[me.shell]
	var at := middle(foe) if known else last_seen + Vector3.UP * 1.4
	if known:
		at += foe.linear_velocity * (d / float(shell.speed))
		# the turret's lower half when the hull is hidden
		if not battle.sees(eye(), at): at = foe.turret_transform() * Vector3(0, 0.45, 0)
	var dir := (at - eye()).normalized()
	var side := dir.cross(Vector3.UP).normalized()
	at += side * _err.x * d + Vector3.UP * _err.y * d
	o.aim = at
	o.shell = "AP"
	if not known or not me.can_fire(): return
	var want := me.lay_solution(at, shell.speed)
	var off := Vector2(wrapf(want.yaw - me.turret_yaw, -PI, PI), want.pitch - me.gun_pitch).length()
	if off < 0.0022 and on_target > 0.8 and me.dispersion < 0.0052 and battle.clear_shot(me, at): o.fire = true


func _drive(dt: float, d: float) -> void:
	var o := me.orders
	_halt = maxf(0.0, _halt - dt)
	_back = maxf(0.0, _back - dt)
	_move -= dt
	var v := me.vitals
	if not v.broken().is_empty() and not (seen and _shaken > 0.0 and v.ok.tracks):
		# mend first: the crew only works on a tank that stands
		if "tracks" in v.broken() or not seen:
			o.throttle = 0.0
			o.steer = 0.0
			return
	var known := seen and noticed >= 1.0
	var bear := atan2(foe.position.x - me.position.x, foe.position.z - me.position.z)
	if _back > 0.0:
		o.throttle = -1.0
		o.steer = _turn * 0.7
		return
	if known and _shaken > 0.0:
		# back out of it with the bow towards him
		o.throttle = -0.9 if battle.clear_behind(me) else 0.0
		o.steer = _steer(bear)
		return
	if known and _halt <= 0.0 and me.reload < 0.9 and _move <= 0.0 and d < 900.0:
		_halt = rng.randf_range(3.2, 5.5)
		_move = _halt + rng.randf_range(3.5, 7.0)
	if _halt > 0.0 and known:
		o.throttle = 0.0
		o.steer = clampf(_steer(bear + _side * 0.42), -0.8, 0.8) if absf(wrapf(bear + _side * 0.42 - me.heading(), -PI, PI)) > 0.12 else 0.0
		if o.steer != 0.0: o.throttle = 0.35
		return
	# where to: towards where he was last, on a curve that comes out beside him
	var to := last_seen
	if d < 520.0 and known:
		var flank := Vector3(cos(bear), 0, -sin(bear)) * _side
		to = foe.position + flank * 130.0 - Vector3(sin(bear), 0, cos(bear)) * 40.0
	if me.position.distance_to(last_seen) < 40.0 and not seen:
		last_seen = foe.position + Vector3(rng.randf_range(-120, 120), 0, rng.randf_range(-120, 120))
	to.x = clampf(to.x, -395, 395)
	to.z = clampf(to.z, -395, 395)
	_way_t -= dt
	if _way_t <= 0.0:
		_way_t = 0.3
		_way = battle.free_way(me, atan2(to.x - me.position.x, to.z - me.position.z), _side)
	o.steer = _steer(_way)
	var off := absf(wrapf(_way - me.heading(), -PI, PI))
	o.throttle = 1.0 if off < 0.5 else 0.45
	if absf(me.speed) < 0.6 and o.throttle > 0.3: _stuck += dt
	else: _stuck = maxf(0.0, _stuck - dt * 2.0)
	if _stuck > 2.6:
		_stuck = 0.0
		_back = 2.4
		_turn = -_turn


func _steer(yaw: float) -> float:
	return clampf(wrapf(yaw - me.heading(), -PI, PI) * 2.6, -1.0, 1.0)
