class_name Bot extends RefCounted
## The other tank's mind: its crew sees, notices, judges and lays as people do (Crew); this
## one drives. It halts to fire, keeps its bow to the gun, goes round houses and trees, and
## backs off when it is hurt. It only writes `Orders`, as a player does.

var owed := 0.0             ## s since he last thought (Battle)
var me: Tank
var foe: Tank:
	get: return crew.foe
var place := 0              ## his number among his own: each takes a wider way round
var hold := false           ## he waits where he stands till he has somebody before him (Roster)
var goal := Vector3.INF     ## where he is to go as long as he has not; there he waits
var way: Array[Vector3] = []   ## and where from there
var run := false            ## he goes there whatever he meets
var asleep := 0.0           ## s his crew is still busy with other things: a shot close by rouses them
var hears := 260.0          ## m from which it does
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
var _kept := 0.0            ## s till fright may drive him back once more
var _refuge := Vector3.INF  ## where he hides without a gun
var _laid: Tank             ## whom that order was about
var _beaten := 0            ## how many places he has searched in vain
var _lost := 0.0            ## s since he last saw the one he is after
var _called := 0.0          ## s since the one he is after was picked out: the order takes its time
var _dwell := 0.0           ## s he has gone on standing for a shot that does not come


## `had`: the men who have worked in this tank so far, with what they know.
func _init(tank: Tank, enemies: Array, b: Battle, had: Crew = null) -> void:
	me = tank
	battle = b
	crew = had if had != null else Crew.new(tank, enemies, b)
	crew.rides = true
	if had == null:           # he has come here standing in his cupola, like the commander of the player's tank
		me.hatches.open("commander", true)
		me.hatches.k[me.hatches.of.commander] = 1.0
		me.hatches.climb("commander", 0.0, 0.0)
	rng.seed = randi()      # so that a fight started from a known seed can be run again
	_side = 1.0 if rng.randf() < 0.5 else -1.0
	for f: Tank in enemies: if had == null or crew.sights[f].last == Vector3.INF: hear_of(f)


## He is told roughly where one of them has come up.
func hear_of(f: Tank) -> void:
	crew.meet(f)
	crew.sights[f].last = f.position + _about(battle.rumour)


func _about(r: float) -> Vector3:
	return Vector3(rng.randf_range(-r, r), 0, rng.randf_range(-r, r))


## What he is to do (Roster.Entry.hint): {"do": "hunt" (or nothing), "hold", "go", "run"; "to": Vector2 or a row of them;
## "look": Vector2, where he expects them to come from; "late": s before his crew is ready; "hears": m from which a
## shot rouses them all the same}.
func told(hint: Dictionary) -> void:
	hold = hint.get("do", "") == "hold"
	run = hint.get("do", "") == "run"
	goal = Vector3.INF
	way.clear()
	if hint.get("do", "") in ["go", "run"] and hint.has("to"):
		for p: Vector2 in hint.to if hint.to is Array else [hint.to]: way.append(Vector3(p.x, 0, p.y))
		goal = way.pop_front()
	asleep = hint.get("late", 0.0)
	hears = hint.get("hears", 260.0)
	if hint.has("look"):
		for f: Tank in crew.sights:
			crew.sights[f].noticed = 0.0
			crew.sights[f].last = Vector3(hint.look.x + rng.randf_range(-25, 25), 0, hint.look.y + rng.randf_range(-25, 25))
			crew.sights[f].last.y = battle.world.ground.height(crew.sights[f].last.x, crew.sights[f].last.z)


## A gun has gone off close by, or he has been hit.
func wake(within: float) -> void:
	asleep = minf(asleep, within)


static func middle(t: Tank) -> Vector3:
	return Crew.middle(t)


## A round struck home: they fall back, or pop smoke.
func struck(result: String, by: Tank = null) -> void:
	wake(rng.randf_range(2.0, 5.0))
	_shaken = 6.0 if result == "pen" else maxf(_shaken, 1.5)
	if by == null or by.team == me.team: by = foe
	if by == null or not crew.sights.has(by): return
	# the flash has shown him where it came from; he turns to that one, if he has not another before him
	if by != foe and not crew.knows(): crew.turn_to(by)
	crew.sights[by].noticed = 1.0
	crew.sights[by].last = by.position


func step(dt: float) -> void:
	var o := me.orders
	o.fire = false
	o.coax = false
	o.bow = false
	crew.head(dt)
	asleep = maxf(0.0, asleep - dt)
	if asleep > 0.0:
		o.throttle = 0.0
		o.steer = 0.0
		return
	crew.choose()
	if not me.alive() or foe == null or not foe.alive():
		o.throttle = 0.0
		o.steer = 0.0
		if me.alive() and goal != Vector3.INF and me.vitals.ok.tracks: _travel(dt)
		return
	_shaken = maxf(0.0, _shaken - dt)
	_smoked = maxf(0.0, _smoked - dt)
	crew.watch(dt)
	seen = crew.seen
	crew.guns(dt)
	var d := me.position.distance_to(foe.position)
	o.shell = "AP"
	for k: String in ["AP", "APHE", "APCR", "HE"]:
		if int(me.ammo.get(k, 0)) > 0:
			o.shell = k
			break
	# a commander beside himself pulls back, whether he has been hit or not
	_kept = maxf(0.0, _kept - dt)
	if _kept <= 0.0 and crew.knows() and crew.fear.of("commander") > Fear.WILD + 0.1:
		_kept = 30.0
		_shaken = maxf(_shaken, 4.0)
	if foe != _laid:
		_laid = foe
		_called = 0.0
	_called = _called + dt if crew.knows() else maxf(0.0, _called - dt)
	if crew.knows() and _called < Crew.ORDER * float(crew.trade.first): crew.point(Crew.middle(foe))
	elif crew.knows(): o.fire = crew.lay(dt) and d < reach() * 1.2      # nobody spends his rounds and shows himself at what he cannot hurt
	else: crew.point(_watched(dt))
	_drive(dt, d)
	var v := me.vitals
	if v.burning and me.burn.since > 3.5: o.extinguish = true       # till somebody has the bottle in his hands
	if _shaken > 0.0 and v.fitness() < 0.75: o.first_aid = true
	if _shaken > 3.0 and v.kit.smoke > 0 and _smoked <= 0.0 and v.fitness() < 0.7:
		o.smoke = true
		_smoked = 30.0
	# a tank that cannot move and has nobody to shoot at is left; so is one that has got away without its gun
	var lame: bool = not v.works.can_go()
	var mute := toothless()
	_blind = _blind + dt if v.works.job() == "" and (lame and (not seen or mute or crew.masked > 0.0 or absf(me.hull_owes()) > 0.05) or mute and not seen) else 0.0
	if _blind > 45.0: v.give_up("lame" if lame else "mute")


## Where the gun looks while there is nobody to lay on: for a while still where the last one went out of sight; then,
## on the way somewhere, ahead along it. A turret left pointing back needs half a minute for whoever comes up in front.
func _watched(dt: float) -> Vector3:
	_lost = 0.0 if seen else _lost + dt
	if goal == Vector3.INF or _lost < 6.0 or absf(me.speed) < 1.0: return crew.last_seen + Vector3.UP * 1.4
	var ahead := (goal - me.position) * Vector3(1, 0, 1)
	if ahead.length() < 40.0 and not way.is_empty(): ahead = (way[0] - me.position) * Vector3(1, 0, 1)
	var p := me.position + ahead.normalized() * 300.0
	p.y = battle.world.ground.height(p.x, p.z) + 1.4
	return p


## Something is being mended for which it is worth standing in the open: what the gun needs. The rest is
## done on the way, though it takes twice as long.
func _mends() -> bool:
	var w := me.vitals.works
	var unit := w.job()
	return unit != "" and (goal == Vector3.INF or w.fn_of(unit) in ["firing", "breech", "ring", "gear_lever"])


## There is nothing left in there that could hurt a tank.
func toothless() -> bool:
	var w := me.vitals.works
	return not w.gun_ok or w.elev == 0.0 or int(me.ammo.get(me.orders.shell, 0)) <= 0


## m at which he stops to shoot at a tank: the long gun with the better glass begins farther off. (The Tigerfibel
## has the 88 open at T-34s from the front at 800 m and from the side at 1500; the 85 was told to wait for 800-1000.)
func reach() -> float:
	return 1300.0 if me.spec.id == "tiger" else 900.0


func _drive(dt: float, d: float) -> void:
	var o := me.orders
	_halt = maxf(0.0, _halt - dt)
	_back = maxf(0.0, _back - dt)
	_move -= dt
	var v := me.vitals
	if not v.ok.tracks or not v.works.can_go() or not seen and _mends():
		# the crew only works on a tank that stands; and without an engine it stands anyway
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
	if run and goal != Vector3.INF:
		_travel(dt)
		return
	if toothless():
		_leave(dt, known)
		return
	if known and _shaken > 0.0:
		# back out of it with the bow towards him
		o.throttle = -0.9 if battle.clear_behind(me) else 0.0
		o.steer = _steer(bear)
		return
	if known and _halt <= 0.0 and me.reload < 2.5 and _move <= 0.0 and d < reach():
		_halt = rng.randf_range(7.0, 11.0)      # to stop, lay and fire takes that long
		_move = _halt + rng.randf_range(3.5, 7.0)
	if hold and known and _move <= 0.0: _halt = maxf(_halt, 1.0)       # from an ambush one shoots till one is shot at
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
		var w := v.works
		if w.jam > 0 or not w.trav_hand and not w.trav_power: o.steer = _nudge(me.hull_owes(), 0.5 / maxf(d, 1.0))
		elif absf(far) > 0.3 and me.traverse_top() < 0.2: o.steer = clampf(far * 2.6, -1.0, 1.0)
		if _halt < 0.5 and (crew.on_target > 0.5 or w.jam > 0 and absf(me.hull_owes()) < 0.3) and me.can_fire() and _dwell < 12.0:
			_halt = 0.5
			_dwell += dt
		return
	_dwell = 0.0
	# where to: towards where he was last, on a curve that comes out beside him
	var to := last_seen
	if d < 520.0 and known:
		var flank := Vector3(cos(bear), 0, -sin(bear)) * _side
		to = foe.position + flank * (130.0 + 45.0 * place) - Vector3(sin(bear), 0, cos(bear)) * 40.0
	if goal != Vector3.INF:       # who has been sent somewhere goes there between his shots; only one who hunts works his way round
		_reached()
		if goal != Vector3.INF: to = goal
	if hold and not known:
		o.throttle = _brake()
		o.steer = 0.0
		return
	if me.position.distance_to(last_seen) < 40.0 and not seen:
		# nobody here: he goes on looking, and what he hears brings him nearer each time
		_beaten += 1
		crew.last_seen = foe.position + _about(maxf(120.0, battle.rumour * (1.0 - 0.25 * _beaten)))
	var edge := battle.world.half - 65.0
	to.x = clampf(to.x, -edge, edge)
	to.z = clampf(to.z, -edge, edge)
	_way_t -= dt
	if _way_t <= 0.0:
		_way_t = 0.3
		_way = battle.free_way(me, atan2(to.x - me.position.x, to.z - me.position.z), _side)
	o.steer = _steer(_way)
	var off := absf(wrapf(_way - me.heading(), -PI, PI))
	o.throttle = 1.0 if off < 0.5 else 0.45
	_wedged(dt)


## On to the next place on his way once he has come to this one; at the last he stays.
func _reached() -> void:
	if Vector2(goal.x - me.position.x, goal.z - me.position.z).length() > 15.0: return
	goal = Vector3.INF if way.is_empty() else way.pop_front()
	if goal == Vector3.INF:
		hold = true
		run = false


func _travel(dt: float) -> void:
	_reached()
	if goal == Vector3.INF:
		me.orders.throttle = _brake()
		return
	_way_t -= dt
	if _way_t <= 0.0:
		_way_t = 0.3
		_way = battle.free_way(me, atan2(goal.x - me.position.x, goal.z - me.position.z), _side)
	me.orders.steer = _steer(_way)
	# with the steering gear gone one brake pulls him round, and only while he rolls
	me.orders.throttle = 1.0 if absf(wrapf(_way - me.heading(), -PI, PI)) < 0.5 or not me.vitals.works.wheel_ok else 0.45
	_wedged(dt)


## Something stands in the way that he did not reckon with.
func _wedged(dt: float) -> void:
	var o := me.orders
	if absf(me.speed) < 0.6 and absf(o.throttle) > 0.3: _stuck += dt
	else: _stuck = maxf(0.0, _stuck - dt * 2.0)
	if _stuck < 2.6: return
	_stuck = 0.0
	# a trunk at his tail lets him neither back nor swing round: then straight out ahead
	_tries = _tries + 1 if me.position.distance_to(_stuck_at) < 3.0 else 0
	_stuck_at = me.position
	if _tries % 3 == 1 or o.throttle < 0.0 and _tries % 3 == 0: _ahead = 3.0
	else:
		_back = 2.4
		_turn = -_turn


## The whole tank laid like a gun: quickly at first, then by touches of the lever.
func _nudge(off: float, near: float) -> float:
	if absf(off) < near: return 0.0
	# the Tiger's wheel turns it as slowly as he likes; the T-34's clutch and brake take hold or do not
	var fine: bool = me.spec.steer.kind == "regenerative" and me.vitals.works.wheel_ok
	return signf(off) * clampf((0.12 if fine else 0.09) + (absf(off) - absf(me.angular_velocity.dot(me.basis.y)) * 0.35) * (5.0 if fine else 1.6), 0.0, 1.0)


## Out of the fight with a tank that has no gun: to the nearest place he cannot see, tail first if it
## lies behind. Out of sight there he stays.
func _leave(dt: float, known: bool) -> void:
	var o := me.orders
	_way_t -= dt
	var there: bool = _refuge != Vector3.INF and me.position.distance_to(_refuge) < 6.0
	if not seen and (there or not known and _refuge == Vector3.INF):
		o.throttle = _brake()
		o.steer = 0.0
		return
	if _refuge == Vector3.INF or there or seen and _way_t < -6.0:
		_way_t = 0.0
		_refuge = _cover()
	var yaw := atan2(_refuge.x - me.position.x, _refuge.z - me.position.z)
	if absf(wrapf(yaw - me.heading(), -PI, PI)) > 1.9 and battle.clear_behind(me):
		o.throttle = -1.0
		o.steer = _steer(yaw + PI)
	else:
		_way = battle.free_way(me, yaw, _side)
		o.steer = _steer(_way)
		o.throttle = 1.0 if absf(wrapf(_way - me.heading(), -PI, PI)) < 0.6 else 0.45
	_wedged(dt)


## The nearest spot hidden from him; if there is none, simply away from him.
func _cover() -> Vector3:
	var eye := foe.position + Vector3.UP * 2.6
	var away := (me.position - foe.position).normalized()
	var best := me.position + away * 200.0
	var least := INF
	for i in 48:
		var far: float = [35.0, 75.0, 130.0][i / 16]
		var p := me.position + Vector3.FORWARD.rotated(Vector3.UP, TAU * i / 16.0) * far
		if not battle.world.inside(p.x, p.z, 70.0): continue
		p.y = battle.world.ground.height(p.x, p.z)
		if battle.sees(eye, p + Vector3.UP * 2.2) or not battle.world.scenery.wall_hit(me.position + Vector3.UP, p + Vector3.UP).is_empty(): continue
		var cost: float = far * (1.6 - (p - me.position).normalized().dot(away) * 0.6)
		if cost < least:
			least = cost
			best = p
	var edge := battle.world.half - 70.0
	best.x = clampf(best.x, -edge, edge)
	best.z = clampf(best.z, -edge, edge)
	return best


## The foot on the brakes: with the pedal merely let go fifty tons roll on down any slope.
func _brake() -> float:
	return -signf(me.speed) if absf(me.speed) > 0.5 else 0.0      # slower than that the brakes stay on by themselves


func _steer(yaw: float) -> float:
	return clampf(wrapf(yaw - me.heading(), -PI, PI) * 2.6, -1.0, 1.0)
