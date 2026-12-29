class_name Vitals extends RefCounted
## The men and the machinery of one tank: who is hurt, what is broken, what burns,
## and what a round does once it is through the plate. All in the tank's own frame.
## A one to one move of the damage half of the old game's tankEntity.js.

signal event(kind: String, data: Dictionary)

## seconds; INF is work for the workshop, not for a crew under fire
const REPAIR := {"tracks": INF, "engine": INF, "transmission": INF, "breech": 40.0, "barrel": INF, "traverse": 60.0, "elevation": 60.0, "radiator": INF}
const REPAIR_ORDER := ["tracks", "breech", "engine", "transmission", "traverse", "elevation", "radiator", "barrel"]
const BY_IMPORTANCE := ["driver", "gunner", "loader", "commander", "radio"]
const HEAL_CAP := 0.7
const HEAL_RATE := 0.035
const SWAP_TIME := 5.0        ## s to pull a dead man aside and get into his place, within the turret or within the hull
const SWAP_FAR := 9.0         ## and from the one into the other, past the gun and the floor of the turret: both by feel
const HULL := ["driver", "radio"]
const STUN := 15.0            ## s till a hand is steady again after a start (tests on pilots)
const FIRE_SMOTHER := 25.0
const FIRE_TICK := 3.2
const BLAST_PEN := 9.0

var spec: Dictionary
var rng: RandomNumberGenerator
var alive := true
var holes := 0             ## rounds that came through
var exploded := false
var crew := {}          ## role -> 0..1
var roles: Array
var swaps: Array = []   ## {from, to, t}
var gone := {}          ## role -> "dead": he was killed there; "left": he went to another's place
var mine := ""          ## the man a person plays: nobody but that person sends him anywhere
var patience := 0.0     ## s the crew wait for that person's word before they fill a place themselves
var _wait := 0.0
var ok := {}            ## module -> bool
var left := {}          ## module -> seconds of repair still to do
var kit := {"repair": 3, "fpe": 1, "firstAid": 1, "smoke": 1}
var burning := false
var burn_tick := 0.0
var smother := 0.0
var repairing := ""
var repair_t := 0.0
var speed := 0.0        ## the tank tells: a crew mends only what stands still
## What the last round did in here, step by step, for whoever wants to see it again. Written
## down on the way; it throws no dice and changes nothing.
var film := {}
var hands := 1.0        ## how well the men can work: fouled air takes it down
var fittings: Fittings  ## the sight, the glass, the lamps, the radio
var blaze_at := "bay"   ## and where
var blaze := 0.0        ## 0..1 how big the fire is, as Burn has it
var stun := 0.0         ## 0..1: a blow on the armour has knocked the wits out of them for a while

# what the crew and the machinery leave of the tank's abilities
var command := 1.0
var traverse := 0.0     ## 0..1 of what the drive gives
var pitch_speed := 0.0  ## 0..1 of what a fit gunner winds
var load_time := 8.0    ## s this round takes a fit loader
var reload_time := 0.0
var can_drive := true
var drive := 1.0


func _init(s: Dictionary, r: RandomNumberGenerator) -> void:
	spec = s
	rng = r
	roles = Internals.crew_of(s)
	fittings = Fittings.new(s)
	for role: String in roles: crew[role] = 1.0
	for k: String in REPAIR: ok[k] = true
	ok["ammoRack"] = true
	for k: String in kit: kit[k] = int(s.consumables.get(k, kit[k]))
	recount()


func men() -> int:
	var n := 0
	for r: String in roles: if crew[r] > 0.0: n += 1
	return n


func fitness() -> float:
	var s := 0.0
	for r: String in roles: s += crew[r]
	return s / roles.size()


func _swap(field: String, seat: String) -> Dictionary:
	for s: Dictionary in swaps: if s[field] == seat: return s
	return {}


func staffed(role: String) -> bool:
	if not role in roles: return true
	return crew[role] > 0.0 and _swap("from", role).is_empty()


func seat_health(role: String) -> float:
	return crew.get(role, 1.0) if staffed(role) else 0.0


func swap_left(s: Dictionary) -> float:
	return maxf(0.0, (1.0 - s.t) * _swap_time(s))


func _swap_time(s: Dictionary) -> float:
	return (SWAP_TIME if (s.from in HULL) == (s.to in HULL) else SWAP_FAR) * (1.0 + 0.6 * (1.0 - clampf(crew[s.from], 0, 1)))


## He gets up and goes to a place where nobody is left.
func move(from: String, to: String) -> bool:
	if not alive or crew.get(from, 0.0) <= 0.0 or crew.get(to, 1.0) > 0.0 or not _swap("from", from).is_empty(): return false
	var other := _swap("to", to)
	if not other.is_empty(): swaps.erase(other)
	swaps.append({"from": from, "to": to, "t": 0.0})
	event.emit("swap", {"from": from, "to": to})
	recount()
	return true


## He is on his way to another place: 0..1, or -1.
func moving(role: String) -> float:
	var s := _swap("from", role)
	return -1.0 if s.is_empty() else float(s.t)


## Somebody can put a round into the gun: the loader, or for want of him whoever else is in the turret.
func can_load() -> bool:
	return staffed("loader") or staffed("gunner") or staffed("commander")


func recount() -> void:
	command = (1.0 - 0.2 * (1.0 - seat_health("commander"))) * hands
	if staffed("gunner"):
		var g: float = crew.gunner
		traverse = (0.55 + 0.45 * g) * command * (1.0 if ok.traverse else 0.0)
		pitch_speed = (0.6 + 0.4 * g) * command * (1.0 if ok.elevation else 0.15)
	else:
		traverse = 0.0
		pitch_speed = 0.0
	reload_time = load_time / maxf(0.5, hands) * (1.0 / (0.55 + 0.45 * crew.get("loader", 1.0)) if staffed("loader") else 2.0)
	can_drive = alive and staffed("driver")
	drive = 0.62 + 0.38 * crew.driver if can_drive else 0.0


func step(dt: float, orders: Orders) -> void:
	if not alive: return
	for r: String in roles:
		if crew[r] > 0.0 and crew[r] < HEAL_CAP:
			crew[r] = minf(HEAL_CAP, crew[r] + dt * HEAL_RATE * (0.45 if burning else 1.0))
	_wait = maxf(0.0, _wait - dt)
	stun = maxf(0.0, stun - dt / STUN)
	_plan_swaps()
	for s: Dictionary in swaps.duplicate():
		s.t += dt / _swap_time(s)
		if s.t >= 1.0:
			crew[s.to] = crew[s.from]
			crew[s.from] = 0.0
			gone.erase(s.to)
			gone[s.from] = "left"
			swaps.erase(s)
			event.emit("swap_done", {"from": s.from, "to": s.to})
	_plan_swaps()
	recount()
	if not burning:
		for k: String in fittings.mend(dt, men()): event.emit("fitted", {"key": k, "what": fittings.of[k][0]})
	if orders.extinguish: use_extinguisher()
	if orders.first_aid: use_first_aid()
	_step_repair(dt)
	_step_fire(dt)


func _plan_swaps() -> void:
	for s: Dictionary in swaps.duplicate():
		if crew[s.from] <= 0.0 or crew[s.to] > 0.0: swaps.erase(s)
	if _wait > 0.0: return
	for i in BY_IMPORTANCE.size():
		var seat: String = BY_IMPORTANCE[i]
		if not seat in roles or crew[seat] > 0.0 or not _swap("to", seat).is_empty(): continue
		for k in range(BY_IMPORTANCE.size() - 1, i, -1):
			var r: String = BY_IMPORTANCE[k]
			if r == mine or not r in roles or crew[r] <= 0.0 or not _swap("from", r).is_empty(): continue
			swaps.append({"from": r, "to": seat, "t": 0.0})
			event.emit("swap", {"from": r, "to": seat})
			break


func hurt(role: String, amount: float) -> String:
	if not role in roles or crew[role] <= 0.0: return ""
	if crew[role] - amount <= 0.02:
		kill_man(role)
		return "killed"
	crew[role] -= amount
	recount()
	return "wounded"


func kill_man(role: String) -> bool:
	if not role in roles or crew[role] <= 0.0: return false
	crew[role] = 0.0
	gone[role] = "dead"
	_wait = patience
	event.emit("killed", {"role": role})
	if men() <= 2:          # two men cannot fight a tank: they get out
		destroy(false)
		return true
	_plan_swaps()
	recount()
	return true


func _some_man() -> String:
	var up: Array = roles.filter(func(r: String) -> bool: return crew[r] > 0.0)
	return "" if up.is_empty() else up[rng.randi_range(0, up.size() - 1)]


func destroy(blown: bool) -> void:
	if not alive: return
	alive = false
	exploded = blown
	burning = false
	repairing = ""
	swaps.clear()
	recount()
	event.emit("destroyed", {"exploded": blown})


## Another round has come in. A crew that is hit through and through and cannot move does
## not sit and wait for the next one.
func pierced() -> void:
	holes += 1
	if holes >= 3 and not (ok.tracks and ok.engine and ok.transmission): destroy(false)


## The blow of a round on the plates is felt by everyone inside, more when it came through.
func shaken(result: String, caliber: float) -> void:
	stun = minf(1.0, stun + {"ricochet": 0.08, "nonpen": 0.22, "pen": 0.7, "kill": 0.7}.get(result, 0.0) * clampf(caliber / 88.0, 0.3, 1.2))


func break_module(key: String) -> void:
	if not ok.has(key): return
	ok[key] = false
	left[key] = REPAIR.get(key, 0.0)
	repairing = ""


# ---- mending and fire

func repair_rate() -> float:
	if not alive: return 0.0
	var hands := float(maxi(0, men() - swaps.size())) / roles.size()
	return (0.4 + 0.6 * hands) * (1.0 if kit.repair > 0 else 0.45) * command


func repair_seconds() -> float:
	var r := repair_rate()
	return left.get(repairing, 0.0) / r if repairing != "" and r > 0.02 else 0.0


func broken() -> Array:
	return REPAIR_ORDER.filter(func(k: String) -> bool: return not ok[k])


func _step_repair(dt: float) -> void:
	if absf(speed) > 0.6:
		if repairing != "": repairing = ""
		return
	if repairing == "":
		var b := broken().filter(func(k: String) -> bool: return REPAIR[k] < INF)
		if b.is_empty(): return
		repairing = b[0]
		left[repairing] = REPAIR[repairing]
	left[repairing] -= dt * repair_rate()
	if left[repairing] <= 0.0:
		ok[repairing] = true
		if kit.repair > 0: kit.repair -= 1
		event.emit("repaired", {"module": repairing})
		repairing = ""


func ignite(seat := "bay") -> void:
	burning = true
	smother = 0.0
	burn_tick = 2.0
	event.emit("fire", {"seat": seat})


func use_extinguisher() -> bool:
	if not alive or not burning or kit.fpe <= 0: return false
	kit.fpe -= 1
	if blaze > 0.55:
		# one bottle does not put out a fire that has taken its room, it only holds it down
		smother = maxf(smother, 0.4)
		event.emit("fire_held", {})
		return true
	burning = false
	event.emit("fire_out", {})
	return true


func use_first_aid() -> String:
	if not alive or kit.firstAid <= 0: return ""
	var worst := ""
	var h := 1.0
	for r: String in roles:
		if crew[r] > 0.0 and crew[r] < h:
			h = crew[r]
			worst = r
	if worst != "":
		kit.firstAid -= 1
		crew[worst] = 1.0
		recount()
		event.emit("healed", {"role": worst})
	return worst


func _step_fire(dt: float) -> void:
	if not burning: return
	burn_tick -= dt
	if burn_tick <= 0.0:
		burn_tick = FIRE_TICK
		hurt(_some_man(), 0.42)
		if not alive: return
		if ok.engine and rng.randf() < 0.22 and blaze_at != "room": break_module("engine")
	var rate := (1.0 if absf(speed) < 1.2 else 0.22) * fitness()
	smother += dt / FIRE_SMOTHER * rate
	if smother >= 1.0:
		burning = false
		event.emit("fire_out", {})


# ---- hits

## `hit`: {turret, zone, p, dir (frame of the part that was struck), hp, hdir (hull frame),
## yaw (turret), dist, pen_mul}. Returns {result, events, modules, impact, deflect?}.
func apply_hit(hit: Dictionary, shell: Dictionary) -> Dictionary:
	if not alive: return {"result": "dead", "events": [], "modules": [], "impact": 0.0}
	_open_film(shell.kind, shell.caliber)
	var ev: Array = []
	var fresh: bool = hit.pen_mul >= 1.0
	if hit.zone == "gear":        # through the track and the wheels, and past the hull
		ev.append("nonpen")
		_track_hit(hit, ev)
		if ev.has("tracks"): repairing = ""
		if shell.kind == "HE" and fresh: return _overpressure(hit, shell, spec.armor.hull.side, ev)
		return {"result": "nonpen", "events": ev, "modules": [], "impact": 0.0}
	var s := Armour.solve(spec, hit.turret, hit.zone, hit.p, hit.dir, shell, hit.dist, rng.randf() * 2.0 - 1.0, hit.get("nl", Vector3.ZERO))
	var kind: String = s.kind
	if s.ricochet > 0.0 and rng.randf() < s.ricochet:
		ev.append("ricochet")
		_track_hit(hit, ev)
		repairing = ""
		var skid := _deflect(hit.dir, s.normal, s.impact)
		if kind == "HE" and fresh:
			var res := _overpressure(hit, shell, s.eff_armor, ev)
			res.impact = s.impact
			if res.result == "nonpen":
				res.result = "ricochet"
				res.deflect = skid
			return res
		return {"result": "ricochet", "events": ev, "modules": [], "impact": s.impact, "deflect": skid}
	if s.eff_pen < s.eff_armor:
		ev.append("nonpen")
		_track_hit(hit, ev)
		repairing = ""
		if kind == "HE" and fresh:
			var res := _overpressure(hit, shell, s.eff_armor, ev)
			res.impact = s.impact
			return res
		return {"result": "nonpen", "events": ev, "modules": [], "impact": s.impact}
	ev.append("pen")
	_track_hit(hit, ev)
	repairing = ""
	var r := _inside(hit, s.eff_pen - s.eff_armor, kind, ev, shell.caliber)
	r.impact = s.impact
	return r


func _open_film(kind: String, caliber: float) -> void:
	film = {"kind": kind, "caliber": caliber, "rays": [], "hits": [], "near": [], "burst": false, "reach": 0.0, "before": {"crew": crew.duplicate(), "ok": ok.duplicate(), "burning": burning}}


func _track_hit(hit: Dictionary, ev: Array) -> void:
	if not hit.get("gear", false) or not ok.tracks or rng.randf() > 0.6: return
	break_module("tracks")
	ev.append("tracks")


## Where a skidding round goes, in the frame of the struck part, and what speed it keeps.
func _deflect(dir: Vector3, n: Vector3, impact: float) -> Dictionary:
	var d := dir - n * 2.0 * dir.dot(n)
	return {"dir": Tank.scatter(rng, d, 0.12), "energy": clampf(0.35 + (impact - 1.0) * 1.1, 0.3, 0.85)}


func _overpressure(hit: Dictionary, shell: Dictionary, armor: float, ev: Array) -> Dictionary:
	var pen := float(shell.get("splash", maxf(2.0, shell.caliber * 0.05))) * BLAST_PEN
	if pen >= armor:
		ev.append("overpressure")
		return _inside(hit, pen - armor, "HE", ev, shell.caliber)
	var shock := clampf((pen / armor - 0.4) * 1.2, 0.0, 0.55)
	if shock > 0.0 and rng.randf() < shock:
		var o := hurt(_some_man(), 0.4)
		if not alive:
			ev.append("crew_out")
			return {"result": "kill", "events": ev, "modules": []}
		if o != "": ev.append("man_killed" if o == "killed" else "man_wounded")
	return {"result": "nonpen", "events": ev, "modules": []}


## Is this place, in the hull's frame, still inside? (Set by the tank, which has the plates.)
var within: Callable
var stocked: Callable        ## how full the rack behind that place still is, 0 to 1

func _behind_armour(p: Vector3, _yaw: float) -> bool:
	return within.is_valid() and within.call(p)


func _inside(hit: Dictionary, budget: float, kind: String, ev: Array, caliber: float) -> Dictionary:
	var o: Vector3 = hit.hp
	var dir: Vector3 = hit.hdir
	var yaw: float = hit.yaw
	var fuse: Array = Internals.FUSE.get(kind, [])
	var armed: bool = not fuse.is_empty() and budget > fuse[1]
	var far: float = fuse[0] if armed else INF
	var seen := {}
	var collect := func(list: Array) -> void:
		for h: Dictionary in list:
			if not seen.has(h.key) or h.energy > seen[h.key].energy: seen[h.key] = h
	var ray := func(a: Vector3, d: Vector3, power: float, reach: float) -> void:
		var list := Internals.trace(spec, a, d, yaw, power, reach)
		for h: Dictionary in list: h.ray = film.rays.size()
		film.rays.append({"o": a, "d": d, "power": power, "far": reach, "met": list})
		collect.call(list)
	ray.call(o, dir, budget, far)
	var at := o
	film.merge({"o": o, "dir": dir, "yaw": yaw, "at": o}, true)
	if armed:
		at = o + dir * far
		film.at = at
		film.burst = true
		if not _behind_armour(at, yaw):
			film.hits = seen.values()
			return _wreck(seen.values(), ev, kind)
		if kind == "APHE": ev.append("burst")
	var sp: Array = Internals.SPALL.get(kind, Internals.SPALL.AP)
	for d: Vector3 in Internals.cone(rng, dir, sp[0], sp[1]):
		ray.call(at, d, budget * sp[2], sp[3])
	if armed and Internals.FILLER.has(kind):
		var f: Array = Internals.FILLER[kind]
		var reach: float = f[0] + caliber * f[1]
		var near: Array = []
		for c: Dictionary in Internals.burst(spec, at, yaw, reach):
			c.energy = caliber * f[2] * (1.0 - c.d / reach)
			if c.energy >= f[3]: near.append(c)
		collect.call(near)
		film.reach = reach
		film.near = near
	film.hits = seen.values()
	return _wreck(seen.values(), ev, kind)


## The place in the machinery where a splinter went home.
func _scar(h: Dictionary) -> void:
	var box: Internals.Box
	for b: Internals.Box in Internals.build(spec): if b.key == h.key: box = b
	if box == null or not film.has("yaw"): return
	var p: Vector3 = film.at
	var d: Vector3 = film.dir
	if h.has("ray"):
		var r: Dictionary = film.rays[h.ray]
		d = r.d
		p = r.o + d * (float(h.t) + 0.03)
	if box.turret:
		p = Internals.to_turret(p - Internals.pivot(spec), film.yaw)
		d = Internals.to_turret(d, film.yaw)
	p = p.clamp(box.pos - box.half, box.pos + box.half)
	fittings.scar(p, d, box.turret, {"engine": 0.34, "transmission": 0.30, "radiator": 0.30, "breech": 0.17, "fuel": 0.26, "ammo": 0.20}.get(h.kind, 0.18), h.kind)


func _wreck(hits: Array, ev: Array, kind: String) -> Dictionary:
	for h: Dictionary in hits: if h.kind != "crew" and h.kind != "barrel": _scar(h)
	var lost_: Array = fittings.pierced(film)
	if not lost_.is_empty(): event.emit("broke", {"keys": lost_})
	var mods: Array = hits.map(func(h: Dictionary) -> String: return h.key)
	var before := ev.size()
	var lost := 0
	var hurt_n := 0
	var fuel := false
	var eng := false
	var seat := "bay"
	for h: Dictionary in hits:
		var e: float = h.energy
		match h.kind:
			"engine", "transmission", "radiator", "breech":
				if h.kind == "engine": eng = true
				if ok[h.kind] and rng.randf() < clampf(e / 10.0, 0.3, 1.0):
					break_module(h.kind)
					ev.append(h.kind)
			"traverse", "elevation":
				if ok[h.kind] and rng.randf() < clampf(e / 18.0, 0.35, 1.0):
					break_module(h.kind)
					ev.append(h.kind)
			"barrel":
				if ok.barrel and rng.randf() < clampf(e / 90.0, 0.1, 0.55):
					break_module("barrel")
					ev.append("barrel")
			"fuel":
				fuel = true
				for b: Internals.Box in Internals.build(spec): if b.key == h.key and b.pos.z > -0.55: seat = "room"
			"ammo":
				# through a rack three or four rounds deep: past the gaps where some are gone already
				var gaps := 1.0 - float(stocked.call(h.key)) if stocked.is_valid() else 0.0
				if gaps > 0.0 and rng.randf() < gaps * gaps * gaps:
					mods.erase(h.key)
					continue
				if _rack(ev, kind, e): return {"result": "kill", "events": ev, "modules": mods}
			"crew":
				var role: String = h.key.substr(5)
				var sev := clampf(e / 22.0, 0.15, 1.0)
				var o := ""
				if rng.randf() < sev: o = "killed" if kill_man(role) else ""
				else: o = hurt(role, 0.3 + sev * 0.5)
				if o == "killed": lost += 1
				elif o == "wounded": hurt_n += 1
				if not alive:
					ev.append("crew_out")
					return {"result": "kill", "events": ev, "modules": mods}
	var chance := 0.55 if fuel else 0.2 if eng else 0.0
	if chance > 0.0 and not burning and rng.randf() < chance:
		ignite(seat)
		ev.append("fire")
	if ev.size() == before and lost == 0 and hurt_n == 0 and rng.randf() < 0.25:
		var o := hurt(_some_man(), 0.35)
		if o == "killed": lost = 1
		elif o == "wounded": hurt_n = 1
	for i in lost: ev.append("man_killed")
	for i in hurt_n: ev.append("man_wounded")
	if not alive:
		ev.append("crew_out")
		return {"result": "kill", "events": ev, "modules": mods}
	if hits.is_empty() and lost == 0 and hurt_n == 0: ev.append("nothing")
	return {"result": "pen", "events": ev, "modules": mods}


func _rack(ev: Array, kind: String, energy: float) -> bool:
	var base := 0.62 if kind == "APHE" or kind == "HE" else 0.45 if kind == "HEAT" else 0.5
	if rng.randf() < base * clampf(energy / 60.0, 0.12, 1.0):
		ev.append("rack")
		destroy(true)
		return true
	ok.ammoRack = false
	ev.append("rack_hit")
	return false


## A charge that went off beside the tank. `p` in the hull frame, `radius` in metres.
func apply_blast(p: Vector3, radius: float) -> Dictionary:
	if not alive: return {"result": "dead", "events": [], "modules": []}
	_open_film("HE", radius * 14.0)
	var hull: Dictionary = spec.hull
	var c := Vector3(0, hull.trackH + hull.h * 0.5, 0)
	var travel := (c - p).normalized()
	var a := travel.abs()
	var zone := "side"
	if a.y >= a.x and a.y >= a.z: zone = "top"
	elif a.z >= a.x: zone = "rear" if travel.z > 0 else "front"
	var half: float = a.x * hull.w * 0.5 + a.y * (hull.trackH + hull.h) * 0.5 + a.z * absf(spec.hullBox[0 if travel.z > 0 else 1][2])
	var off := maxf(0.0, c.distance_to(p) - half)
	if off >= radius: return {"result": "none", "events": [], "modules": []}
	var k := 1.0 - off / radius
	repairing = ""
	var ev: Array = []
	var mods: Array = []
	var smash := func(key: String, chance: float) -> void:
		if ok[key] and rng.randf() < chance:
			break_module(key)
			ev.append(key)
			mods.append(key)
	var plate := Armour.face(spec, false, zone, Vector3.ZERO, travel, false)
	var wrap := acos(clampf(absf(travel.dot(plate.normal)), 0, 1)) * 0.5
	var face_a: float = plate.thickness / maxf(0.5, cos(wrap))
	var roof_a: float = spec.armor.hull.top
	var engulf := clampf(radius * 0.25 / (hull.trackH + hull.h) - 0.5, 0, 1)
	var wash := 1.0 if zone == "top" and travel.y < 0 else engulf * 0.7
	var pen := radius * BLAST_PEN * pow(k, 2.2)
	var through_roof := pen * wash - roof_a > pen - face_a
	var budget := pen * wash - roof_a if through_roof else pen - face_a
	var shock := clampf((pen * wash if through_roof else pen) / maxf(8.0, roof_a if through_roof else face_a), 0, 2)
	smash.call("tracks", k * 1.7 - 0.12)
	smash.call("radiator", (k - 0.3) * 0.85)
	smash.call("engine", (k - 0.55) * 0.7)
	smash.call("transmission", (k - 0.65) * 0.5)
	smash.call("traverse", (k - 0.5) * 0.6)
	var conc := clampf((shock - 0.5) * 0.55, 0, 0.7)
	for r: String in roles:
		if not alive or crew[r] <= 0.0 or rng.randf() > conc: continue
		var o := hurt(r, 0.12 + shock * 0.28)
		if o != "":
			ev.append("man_killed" if o == "killed" else "man_wounded")
			mods.append("crew_" + r)
	if not alive:
		ev.append("crew_out")
		return {"result": "kill", "events": ev, "modules": mods}
	if budget >= 8.0:
		var h := {"hp": c + travel * -half, "hdir": Vector3.DOWN if through_roof else travel, "yaw": 0.0}
		if through_roof: h.hp = Vector3(0, hull.trackH + hull.h, 0)
		return _inside(h, budget, "HE", ev, radius * 14.0)
	return {"result": "damaged" if not ev.is_empty() else "none", "events": ev, "modules": mods}
