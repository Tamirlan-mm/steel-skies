class_name Bot extends RefCounted
## The other tank's mind: its crew sees, notices, judges and lays as people do (Crew); this
## one drives. It halts to fire, keeps its bow to the gun, goes round houses and trees, and
## backs off when it is hurt. It only writes `Orders`, as a player does.

var me: Tank
var foe: Tank:
	get: return crew.foe
var place := 0              ## his number among his own: each takes a wider way round
var battle: Battle
var crew: Crew
var rng := RandomNumberGenerator.new()
var seen := false
var _halt := 0.0
var _move := 0.0
var _back := 0.0
var _stuck := 0.0
var _stuck_at := Vector3.INF
var _tries := 0             ## how often he has been stuck in this same place
var _ahead := 0.0
var _turn := 1.0
var _side := 1.0
var _way := 0.0
var _way_t := 0.0
var _shaken := 0.0
var _smoked := 0.0
var _blind := 0.0


func _init(tank: Tank, enemies: Array, b: Battle) -> void:
	me = tank
	battle = b
	crew = Crew.new(tank, enemies, b)
	rng.seed = randi()      # so that a fight started from a known seed can be run again
	_side = 1.0 if rng.randf() < 0.5 else -1.0
	for f: Tank in enemies: crew.sights[f].last = f.position + Vector3(rng.randf_range(-90, 90), 0, rng.randf_range(-90, 90))


static func middle(t: Tank) -> Vector3:
	return Crew.middle(t)


## A round struck home: they fall back, or pop smoke.
func struck(result: String) -> void:
	_shaken = 6.0 if result == "pen" else maxf(_shaken, 1.5)
	crew.noticed = 1.0
	crew.last_seen = foe.position


func step(dt: float) -> void:
	var o := me.orders
	o.fire = false
	o.coax = false
	crew.choose()
	if not me.alive() or not foe.alive():
		o.throttle = 0.0
		o.steer = 0.0
		return
	_shaken = maxf(0.0, _shaken - dt)
	_smoked = maxf(0.0, _smoked - dt)
	crew.watch(dt)
	seen = crew.seen
	var d := me.position.distance_to(foe.position)
	o.shell = "AP"
	if crew.knows(): o.fire = crew.lay(dt)
	else: crew.point(crew.last_seen + Vector3.UP * 1.4)
	_drive(dt, d)
	var v := me.vitals
	if v.burning and me.burn.since > 3.5: o.extinguish = true       # till somebody has the bottle in his hands
	if _shaken > 0.0 and v.fitness() < 0.75: o.first_aid = true
	if _shaken > 3.0 and v.kit.smoke > 0 and _smoked <= 0.0 and v.fitness() < 0.7:
		o.smoke = true
		_smoked = 30.0
	# a tank that cannot move and has nobody to shoot at is left
	var lame: bool = not v.ok.tracks or not v.ok.engine or not v.ok.transmission
	_blind = _blind + dt if lame and (not seen or not v.ok.barrel or crew.masked > 0.0) else 0.0
	if _blind > 45.0: v.destroy(false)


func _drive(dt: float, d: float) -> void:
	var o := me.orders
	_halt = maxf(0.0, _halt - dt)
	_back = maxf(0.0, _back - dt)
	_move -= dt
	var v := me.vitals
	if not v.ok.tracks or not seen and v.broken().any(func(k: String) -> bool: return v.REPAIR[k] < INF):
		# the crew only works on a tank that stands
		o.throttle = _brake()
		o.steer = 0.0
		return
	var known := crew.knows()
	var last_seen := crew.last_seen
	var bear := atan2(foe.position.x - me.position.x, foe.position.z - me.position.z)
	_ahead = maxf(0.0, _ahead - dt)
	if _back > 0.0:
		o.throttle = -1.0
		o.steer = _turn * 0.7 if _tries % 3 != 2 else 0.0
		return
	if _ahead > 0.0:
		o.throttle = 1.0
		o.steer = 0.0
		return
	if known and _shaken > 0.0:
		# back out of it with the bow towards him
		o.throttle = -0.9 if battle.clear_behind(me) else 0.0
		o.steer = _steer(bear)
		return
	if known and _halt <= 0.0 and me.reload < 2.5 and _move <= 0.0 and d < 900.0:
		_halt = rng.randf_range(7.0, 11.0)      # to stop, lay and fire takes that long
		_move = _halt + rng.randf_range(3.5, 7.0)
	if crew.masked > 2.5:
		# the gun cannot reach him from here: drive on
		crew.masked = 0.0
		_halt = 0.0
		_move = rng.randf_range(4.0, 8.0)
	if _halt > 0.0 and known:
		# bring the bow round while the gun is empty; dead still while the gunner lays
		o.throttle = _brake()
		o.steer = clampf(_steer(bear + _side * 0.42), -0.8, 0.8) if me.reload > 3.5 and absf(wrapf(bear + _side * 0.42 - me.heading(), -PI, PI)) > 0.2 else 0.0
		# a turret that takes a minute for the circle wants the hull's help
		var far := me.to_go()
		if absf(far) > 0.3 and me.traverse_top() < 0.2: o.steer = clampf(far * 2.6, -1.0, 1.0)
		if _halt < 0.5 and crew.on_target > 0.5 and me.can_fire(): _halt = 0.5
		return
	# where to: towards where he was last, on a curve that comes out beside him
	var to := last_seen
	if d < 520.0 and known:
		var flank := Vector3(cos(bear), 0, -sin(bear)) * _side
		to = foe.position + flank * (130.0 + 45.0 * place) - Vector3(sin(bear), 0, cos(bear)) * 40.0
	if me.position.distance_to(last_seen) < 40.0 and not seen:
		crew.last_seen = foe.position + Vector3(rng.randf_range(-120, 120), 0, rng.randf_range(-120, 120))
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
		# a trunk at his tail lets him neither back nor swing round: then straight out ahead
		_tries = _tries + 1 if me.position.distance_to(_stuck_at) < 3.0 else 0
		_stuck_at = me.position
		if _tries % 3 == 1: _ahead = 3.0
		else:
			_back = 2.4
			_turn = -_turn


## The foot on the brakes: with the pedal merely let go fifty tons roll on down any slope.
func _brake() -> float:
	return -signf(me.speed) if absf(me.speed) > 0.5 else 0.0      # slower than that the brakes stay on by themselves


func _steer(yaw: float) -> float:
	return clampf(wrapf(yaw - me.heading(), -PI, PI) * 2.6, -1.0, 1.0)
