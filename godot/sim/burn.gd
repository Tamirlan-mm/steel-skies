class_name Burn extends RefCounted
## How a tank dies by fire, and how long that takes. A fire starts where the fuel is, gets
## through the bulkhead to where the men sat, heats the rounds until their powder catches: they
## go off one by one, flame stands out of every opening. The big burst comes, or does not: that
## hangs on how many high explosive rounds are still in there. It goes on after the crew is out.
## Nobody has measured the times: these lie within what the crews of T-34s and the reports on
## Tigers tell (first cartridges from at once to some minutes, the burst from two seconds to
## minutes after, or never; of 72 destroyed T-34s 68 of a hundred only burnt).
## Its own dice, so that those of the damage fall as they always did.

signal event(kind: String, data: Dictionary)

const BY_FUEL := 22.0        ## s till a fuel fire has taken its room
const THROUGH := {"tiger": 75.0, "t34": 45.0}     ## s from a full engine bay to a fire among the men: the T-34's tanks stand on both sides of the bulkhead
const COOK := {"tiger": 60.0, "t34": 45.0}        ## s of full fire till the first cartridge goes
const POPS := 0.8            ## s between two cartridges at the start, faster later
const FALLS := {"tiger": 0.7, "t34": 0.12}        ## share of the burnt out or burst tanks whose gun comes down: the Tiger's is heavier in front and hangs on a spring, the T-34's stands on a worm that holds it. No barrel was found bent by fire
const FLIES := {"tiger": 0.45, "t34": 0.8}        ## share of the big bursts that throw the turret off; else it is lifted and stays askew
const CATCH := {"tiger": 0.35, "t34": 0.45}       ## share of the abandoned tanks without a fire that take fire afterwards all the same
## how many high explosive rounds make a burst likely (1 - 1/e): when a round has gone through the
## racks, and the share of those that go within seconds; when a fire has crept up to them
const STRUCK := {"tiger": [73.0, 0.4], "t34": [39.0, 0.75]}
const CREPT := 215.0

var tank: Tank
var id: String
var alight := false
var bay := 0.0               ## 0..1 fire about the engine
var room := 0.0              ## 0..1 fire where the men sat
var cook := 0.0              ## 0..1 how hot the rounds are
var jet := 0.0               ## 0..1 the powder burning now: flame stands out of the openings
var left := 0                ## cartridges that have not gone yet
var he := 0                  ## high explosive rounds among them
var burst := 0               ## 0 whole; 1 blown open, the lids are gone; 2 the turret is off
var soot := 0.0              ## 0..1 how far the paint has burnt
var sag := 0.0               ## 0..1 how far the gun has come down
var rims := 0.0              ## 0..1 how much of the rubber on the wheels has burnt
var since := 0.0             ## s since it caught fire
var popping := false
var belts := 40              ## bursts of small cartridges still to crackle
var _crack := 0.0
var _pop := 0.0
var _at := INF               ## how many cartridges are left when it bursts
var _all := 1
var _gap := POPS
var _wait := -1.0            ## s till an abandoned tank takes fire
var _slow := 1.0
var _falls := false
var _hot := 0.0
var _rng := RandomNumberGenerator.new()


func _init(t: Tank) -> void:
	tank = t
	id = "t34" if String(t.spec.id).begins_with("t34") else "tiger"
	_rng.seed = randi()
	_slow = _rng.randf_range(0.65, 1.6)
	_falls = _rng.randf() < float(FALLS[id])


## The first flame; `seat` "bay" or "room".
func start(seat: String) -> void:
	if not alight: since = 0.0
	alight = true
	if seat == "room": room = maxf(room, 0.12)
	else: bay = maxf(bay, 0.12)


func out() -> void:
	alight = false


## The crew is out of it. `rack`: a round went into the ammunition.
func left_alone(rack: bool) -> void:
	_count()
	if rack:
		start("room")
		room = 1.0
		cook = 1.0
		_catch(true)
	elif bay + room > 0.05: alight = true
	elif _rng.randf() < float(CATCH[id]): _wait = _rng.randf_range(1.5, 14.0)


func _count() -> void:
	left = 0
	he = 0
	for k: String in tank.ammo:
		left += int(tank.ammo[k])
		if k == "HE": he += int(tank.ammo[k])
	_all = maxi(1, left)


## Does it all go up in the very moment the rack is hit?
func at_once() -> bool:
	return burst > 0 or popping and _at >= float(left)


## The powder has caught. Will the filling of the high explosive go with it?
func _catch(at_once: bool) -> void:
	if popping or left <= 0: return
	popping = true
	_pop = _rng.randf_range(0.0, 2.5) if at_once else 0.0
	_gap = POPS if at_once else POPS * 2.0 * _slow
	event.emit("cooks", {})
	var many: float = STRUCK[id][0] if at_once else CREPT
	if _rng.randf() < 1.0 - exp(-he / many):
		_at = float(left) if at_once and _rng.randf() < float(STRUCK[id][1]) else float(left) * _rng.randf_range(0.25, 0.85)
	else: _at = -1.0


func _go() -> void:
	popping = false
	burst = 2 if he >= 8 and _rng.randf() < float(FLIES[id]) else 1
	left = 0
	he = 0
	cook = 0.0
	jet = 1.0
	room = maxf(room, 0.7)
	soot = maxf(soot, 0.55)
	if _falls: sag = maxf(sag, 0.7)
	event.emit("burst", {"how": burst})


func step(dt: float) -> void:
	var manned := tank.alive()
	if manned and not alight:
		bay = maxf(0.0, bay - dt / 5.0)
		room = maxf(0.0, room - dt / 5.0)
		cook = maxf(0.0, cook - dt / 60.0)
		return
	if _wait > 0.0:
		_wait -= dt
		if _wait <= 0.0:
			start("bay" if _rng.randf() < 0.6 else "room")
			event.emit("caught", {})
	if not alight: return
	since += dt
	# men who fight it keep it down; a tank that is left burns as it likes
	var free := 0.55 if manned else 1.0
	if bay > 0.0: bay = minf(1.0, bay + dt / BY_FUEL * free * (0.3 + bay))
	if bay > 0.6: room = minf(1.0, room + dt / (float(THROUGH[id]) * _slow) * free)
	if room > 0.0: room = minf(1.0, room + dt / BY_FUEL * free * room)
	if manned and room > 0.8:
		event.emit("bail", {})          # nobody stays in there
		manned = tank.alive()
	# the belts and drums of the machine guns go first
	if room > 0.45 and belts > 0:
		_crack -= dt
		if _crack <= 0.0:
			_crack = _rng.randf_range(0.8, 5.0)
			belts -= 1
			event.emit("crackle", {})
	if room > 0.5 and not popping and burst == 0 and left_now() > 0:
		cook = minf(1.0, cook + dt * room / (float(COOK[id]) * _slow))
		if cook >= 1.0:
			if manned: event.emit("too_hot", {})
			else: _catch(false)
	if popping:
		_pop -= dt
		if _pop <= 0.0:
			left -= 1
			if he > 0 and _rng.randf() < float(he) / (left + 1): he -= 1
			_pop = _gap * _rng.randf_range(0.2, 1.8) * (0.35 + 0.65 * float(left) / _all)
			jet = minf(1.0, jet + 0.35)
			event.emit("pop", {"left": left})
			if left <= _at: _go()
			elif left <= 0:
				popping = false
	jet = maxf(0.0, jet - dt * (0.45 if popping else 0.25))
	var heat := clampf(maxf(room, bay * 0.6) + jet, 0.0, 1.4)
	soot = minf(1.0, soot + dt * heat / 100.0)
	_hot += dt * maxf(room, jet)
	if _falls and _hot > 45.0: sag = minf(1.0, sag + dt / 18.0)
	# the wheels stand in what runs down burning
	if room + bay > 0.7: rims = minf(1.0, rims + dt / 90.0)


func left_now() -> int:
	if left == 0 and burst == 0 and tank.alive(): _count()
	return left


## 0..1: how much fire is to be seen at all.
func shows() -> float:
	return clampf(maxf(bay, room), 0.0, 1.0) if alight else 0.0
