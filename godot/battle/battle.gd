class_name Battle extends Node3D
## One fight on the Bocage map: our tank and those on its side (Roster) against the others. It tells the player only what
## a crew could see, hear or feel; what happened inside the enemy he has to guess.

signal said(text: String, tone: String)
signal ended(won: bool)
signal filmed(which: int)    ## a tank is done for and there is something to show of it: reel[which]
signal mourned(i: int)           ## the man who is played has died and it has been dark long enough: this film shows why
signal crushed(t: Tank)          ## bushes or fences have gone down under it where it stands now

var world: World
var effects: Effects
var sound: Sound
var havoc: Havoc            ## houses and trees under fire
var shells := Shells.new()
var own: Tank
var foe: Tank               ## the first of them, for the tests; nobody has come yet: null
var foes: Array[Tank] = []
var gone: Array[Tank] = []      ## those who have got away
var friends: Array[Tank] = []   ## those on our side besides us
var tanks: Array[Tank] = []     ## all of them, in the order they came; the same list as Shells has
var sides := [[], []]           ## the same by team
var coming: Array[int] = [0, 0] ## how many of each side are still on their way (reinforce): a side is not beaten while there are any
var mates := {}                 ## tank with people in it -> Mates
var views := {}             ## tank -> how it is drawn
var own_view: Node3D        ## TigerView or T34View; what they have in common has the same names
var player: Player
var bots: Array[Bot] = []
var crew: Crew              ## the men of our tank whose seats are empty
var manned := true          ## a person is at the keys; the tests take the chair away
var mirror := false         ## the fight goes on in another game (net/): here it is seen and heard, nothing is decided
var far: Object             ## people play together: who knows them and asks for the seats (Host or Guest of net/); alone: null
var over := false
var reel: Array = []         ## the last telling hit on every tank, for the kill cam (Replay)
var _his := ""                ## the seat of the man who is played and has just been killed
var _his_film := {}           ## and the hit that did it, whatever comes after
var _telling := false         ## what is told of now came of the last hit itself, not of fire or blood later
var won := false
var clock := 0.0
var tally := {"shots": 0, "hits": 0, "pens": 0, "taken": 0}
var onlooker: Onlooker      ## the eye outside, once our own tank is lost
var fires := {}
var running: Array = []     ## per tank: dust, exhaust, motor
var _step_at := {}
var _vents: Array = []
var indoor: Indoor
var _smokes: Array = []     ## [point, seconds left]
var _pots: Array = []       ## smoke canisters burning on a stern: [tank, seconds left, until the next cloud]
var _bullets: Array = []
var _inside_was := 0        ## 2: behind the armour, 1: head out of a hatch
var _visited: Node3D         ## the enemy whose inside a free camera has got into
var _ahead := 0.0           ## s between the last tick and what is drawn
var filming := false        ## a film is shown while the fight goes on (among several nobody can stop it): it has the tank to itself
var watcher: Camera3D       ## a free camera that is looked through instead of a man's eyes
var crews: Array = []       ## every Crew at work, each correcting by the fall of its own rounds
var _taken: Array[Vector2] = []
var _starts := [Vector2.ZERO, Vector2.ZERO]    ## where each side has begun
var _ended := false
var made := {}              ## Roster.Entry -> Tank
var chapter: Chapter        ## the course of the day, when the fight is one of the campaign's
var change: Switch          ## and how he goes over into another tank; null: he has only the one
var voices := Voices.new()
var skill := 1              ## how good the crews on the other side are, 0..2 (Crew.LEVEL)
var rumour := 90.0          ## m by which they are out, who are told where the others have come up
var bosses := {}            ## tank -> Boss, its commander when he stands in the hatch
var _rain := {}             ## tank -> when bullets last told on its men
var _rained := -99.0        ## when he was last told of them
var _near := -99.0          ## when a round last came down beside our tank and they called it out
var _doubt := 0.0           ## s till his men make up their minds whether to stay without him
var flashed := {}           ## tank -> when its gun last went off
var _lids := {}             ## how each lid stood a frame ago
var _rustled := -10.0
var _ticks := 0
var _after: Array = []        ## what a round did to us, till it has been told that it came

const APART := [850.0, 1450.0]     ## m between two sides that come on: nearer than that the first shots fall before anybody has got to his place
const CRIES := {"engine": "engine", "stall": "engine", "fuel": "engine", "drive": "transmission", "side_l": "tracks", "side_r": "tracks", "ring": "traverse", "elev": "elevation", "gun": "breech"}      ## what does not work -> what is called out
const LEFT := ["lame", "mute", "useless", "nerves", "changed"]      ## why they get out of a tank that is not lost to the enemy in that moment
const OUT := 1.6             ## s after his tank is lost that he looks at it from outside: there is nothing left to do in it
const POT := 25.0             ## s a canister on the stern smokes: by feel, the manual only says how it is lit
const FLIES := 16              ## tenths of a second a bullet is followed: some 1200 m
const PARTS := {
	"engine": "двигатель", "transmission": "трансмиссия", "radiator": "радиатор", "breech": "затвор", "barrel": "ствол", "traverse": "поворот башни",
	"elevation": "наводка вверх-вниз", "tracks": "гусеница", "ammoRack": "боеукладка",
}
const CUPOLA := {"tiger": Vector3(0.545, 0.0, -0.422), "t34": Vector3(0.371, 0.0, -0.537)}      ## its middle, in the frame of the turret
const OWNER := {"lid_driver": "мехвода", "lid_radio": "радиста", "loader_lid": "заряжающего", "cupola_lid": "командира", "deck_hatch": "моторного отделения"}
const HOURS := ["12 часов", "1 час", "2 часа", "3 часа", "4 часа", "5 часов", "6 часов", "7 часов", "8 часов", "9 часов", "10 часов", "11 часов"]
const MEN := {"commander": "командир", "gunner": "наводчик", "loader": "заряжающий", "driver": "мехвод", "radio": "радист"}


## In a T-34-85 the man by the driver has the bow gun only: the radio is the commander's.
func man(role: String) -> String:
	return "пулемётчик" if role == "radio" and own.id == "t34" else String(MEN.get(role, role))


## A fight without a chapter: neither side knows more of the other than whence he is expected.
func setup(w: World, seed_n := 0, many := 1, id := "tiger", rounds := {}) -> Battle:
	rumour = 300.0
	return setup_roster(w, seed_n, Roster.duel(id, many, rounds))


func setup_roster(w: World, seed_n: int, r: Roster) -> Battle:
	for p: Callable in parts(w, seed_n, r): p.call()
	return self


## The same bit by bit, for whoever wants to show how far it is.
func parts(w: World, seed_n: int, r: Roster) -> Array[Callable]:
	var rng := RandomNumberGenerator.new()
	if seed_n: rng.seed = seed_n
	else: rng.randomize()
	# ours comes first, then the others in their order: whoever starts a fight from a known seed gets the same one
	var order: Array = range(r.tanks.size())
	order.erase(r.mine)
	order.push_front(r.mine)
	var plan := {}
	var by := {}
	var out: Array[Callable] = [func() -> void:
		world = w
		coming = r.coming.duplicate()
		effects = Effects.new().setup(w)
		add_child(effects)
		sound = Sound.new()
		add_child(sound)
		havoc = Havoc.new().setup(self)
		add_child(havoc)
		add_child(voices)
		voices.shut = func() -> bool: return player.dead >= 0.0 or own != null and not own.alive()
		plan.merge(_line_up(r, order, rng))]
	for i: int in order: out.append(func() -> void:
		by[i] = _tank(r.tanks[i], plan[i][0], plan[i][1])
		made[r.tanks[i]] = by[i]
		_dress(by[i]))
	out.append(func() -> void:
		own = by[r.mine]
		own_view = views[own]
		for i in r.tanks.size(): _enlist(by[i])
		if not foes.is_empty(): foe = foes[0]
		shells.ground = w.ground
		shells.scenery = w.scenery
		shells.tanks = tanks
		shells.ears = own
		shells.impact.connect(_on_impact)
		shells.passed.connect(func(p: Vector3, miss: float) -> void: sound.play("whiz", p, 4.0 - miss * 0.4, 1.0, 200.0, false))
		for t: Tank in tanks: _run_up(t)
		live_in(true))
	out.append(func() -> void: effects.warm(own_view))
	out.append(Replay.warm)
	out.append(func() -> void:
		var warm := {own.id: true}
		for t: Tank in foes + friends: if not warm.has(t.id):
			warm[t.id] = true
			effects.warm(views[t]))
	out.append(func() -> void:
		player = Player.new().setup(own, own_view, self)
		indoor = Indoor.new().setup(player.cam)
		add_child(player))
	out.append(func() -> void:
		for t: Tank in foes + friends: _man(t, made.find_key(t))
		crew = Crew.new(own, foes, self)
		crew.trade = Crew.TRADE[(made.find_key(own) as Roster.Entry).trade]
		crew.fear.trade = (made.find_key(own) as Roster.Entry).trade
		mates[own] = Mates.new(crew, self)
		mates[own].people = [player]
		if r.seat != player.seat: player.take(r.seat as Player.Seat)
		for e: Roster.Entry in r.tanks: if e.later:
			var late: Tank = made[e]
			coming[e.team] += 1
			late.set_off(true))
	return out


## What is heard and seen of our own tank only, by those who sit in it: its breech, its loader, the smoke that leaves it.
func live_in(on: bool) -> void:
	if on:
		for q: Array in own_view.VENTS: _vents.append(effects.vent(own_view.frames.turret, q[1], q[2]))
		own.breech_open.connect(_on_breech)
		if own.loader != null: own.loader.did.connect(_on_loader)
		return
	for p: GPUParticles3D in _vents: p.queue_free()
	_vents.clear()
	own.breech_open.disconnect(_on_breech)
	if own.loader != null: own.loader.did.disconnect(_on_loader)


func _on_breech() -> void:
	effects.breech_smoke(own_view.frames.gun, own_view.BREECH)


## One of those who were to come later comes up now, at the place of his entry.
func bring(e: Roster.Entry) -> void:
	var t: Tank = made[e]
	if not t.off: return
	coming[e.team] = maxi(0, coming[e.team] - 1)
	t.set_off(false)
	# somebody may have stopped there meanwhile, or have been left there burnt out
	_taken.assign(tanks.filter(func(o: Tank) -> bool: return o != t and not o.off).map(func(o: Tank) -> Vector2: return Vector2(o.position.x, o.position.z)))
	var spot := e.at
	if _taken.any(func(o: Vector2) -> bool: return o.distance_to(spot) < 9.0): spot = _clear_spot(spot)
	t.place(spot.x, spot.y, e.face)
	for r: Dictionary in running: if r.tank == t: r.erase("was")
	for b: Bot in bots:
		if b.me.team != t.team: b.hear_of(t)
		elif b.me == t: b.told(e.hint)


## He has got away: over the edge of the field, and out of the fight alive.
func leave(t: Tank) -> void:
	if t.off or not t.alive(): return
	t.set_off(true)
	gone.append(t)
	if over: return
	if t == own: finish(true)
	elif (sides[t.team] as Array).all(func(f: Tank) -> bool: return not f.alive()) and coming[t.team] == 0: finish(t.team != own.team)


## It is decided, though both sides still have tanks.
func finish(ours: bool) -> void:
	if over: return
	over = true
	won = ours
	_end()


## The places of all of them. Those that are free are drawn till the two sides stand far enough apart and nobody
## has one of the others before his gun as he comes on: there has to be time to take up a position.
func _line_up(r: Roster, order: Array, rng: RandomNumberGenerator) -> Dictionary:
	var ends: Array[Vector2] = []
	for q: Array in world.data.starts: ends.append_array([Vector2(q[0], q[1]), Vector2(q[2], q[3])])
	var free := r.tanks.any(func(e: Roster.Entry) -> bool: return e.at == Roster.FREE)
	var best := {}
	var least := INF
	for i in 14 if free else 1:
		var a: Vector2 = ends[rng.randi() % ends.size()]
		var far: Array = ends.filter(func(q: Vector2) -> bool: return q.distance_to(a) > APART[0] and q.distance_to(a) < APART[1])
		if far.is_empty(): continue
		var b: Vector2 = far[rng.randi() % far.size()]
		# a second lot of them comes from elsewhere
		var c: Vector2 = far[rng.randi() % far.size()]
		_starts = [_clear_spot(a), _clear_spot(b), _clear_spot(c) if c.distance_to(b) > 250.0 else Vector2(INF, INF)]
		_taken = [_starts[0], _starts[1]]
		if _starts[2].x < INF: _taken.append(_starts[2])
		for e: Roster.Entry in r.tanks: if e.at != Roster.FREE: _taken.append(e.at)
		var many := [0, 0]
		var plan := {}
		for k: int in order:
			var e := r.tanks[k]
			plan[k] = [_place(e, many[e.team], rng), rng.randi()]
			many[e.team] += 1
		var cost := 0.0
		if free: for k: int in order: for o: int in order:
			if r.tanks[k].team != 0 or r.tanks[o].team != 1: continue
			var p: Vector3 = plan[k][0]
			var q: Vector3 = plan[o][0]
			var from := Vector3(p.x, world.ground.height(p.x, p.z) + 2.6, p.z)
			var to := Vector3(q.x, world.ground.height(q.x, q.z) + 2.6, q.z)
			if shown(from, to) > 0.0: cost += 10.0
			cost += maxf(0.0, (APART[0] - from.distance_to(to)) / 100.0)
		if cost < least:
			least = cost
			best = {"plan": plan, "starts": _starts, "taken": _taken}
		if cost <= 0.0: break
	_starts = best.starts
	_taken = best.taken
	return best.plan


## Where the tank starts, and which way it looks. A side comes on in a line, some sixty metres
## apart, the first in the middle, the rest a little behind; more than three bots come from two sides.
func _place(e: Roster.Entry, n: int, rng: RandomNumberGenerator) -> Vector3:
	var a: Vector2 = _starts[e.team]
	var b: Vector2 = _starts[1 - e.team]
	if e.team == 1 and e.men.is_empty() and n > 2 and _starts[2].x < INF:
		n -= 3
		a = _starts[2]
	var spot := a
	if e.at != Roster.FREE: spot = e.at
	elif n > 0:
		var on := (b - a).normalized()
		spot = _clear_spot(a + on.orthogonal() * 60.0 * ceilf(n * 0.5) * (1.0 if n % 2 else -1.0) - on * rng.randf_range(0.0, 35.0))
		_taken.append(spot)
	return Vector3(spot.x, e.face if e.face != INF else atan2(b.x - spot.x, b.y - spot.y), spot.y)


## One more tank on the field, whichever side it is on.
func _enlist(t: Tank) -> void:
	tanks.append(t)
	sides[t.team].append(t)
	if t.team != own.team: foes.append(t)
	elif t != own: friends.append(t)


## Who works in it: a Bot, or, where people play, the men they have not relieved.
func _man(t: Tank, e: Roster.Entry) -> void:
	if mirror: return
	var with: Array = sides[1 - t.team]
	if not e.men.is_empty():
		mates[t] = Mates.new(Crew.new(t, with, self), self)
		mates[t].crew.trade = Crew.TRADE[e.trade]
		mates[t].crew.fear.trade = e.trade
		return
	var trade := Crew.skilled(e.trade, skill) if t.team != own.team else Crew.TRADE[e.trade] as Dictionary
	bots.append(Bot.new(t, with, self))
	bots[-1].place = (foes if t.team != own.team else friends).find(t)
	bots[-1].crew.trade = trade
	bots[-1].crew.fear.trade = e.trade
	bots[-1].told(e.hint)


## Where the others are expected, as our people have been told before a fight without a chapter: out by some two hundred metres.
func expected() -> Vector2:
	var p := Vector2.ZERO
	for f: Tank in foes: p += Vector2(f.position.x, f.position.z) / foes.size()
	return p + Vector2.from_angle(randf() * TAU) * randf_range(60.0, 200.0)


## A tank that comes later. It is one of those `coming`, if any were promised.
func reinforce(e: Roster.Entry) -> Tank:
	_taken.assign(tanks.map(func(o: Tank) -> Vector2: return Vector2(o.position.x, o.position.z)))
	coming[e.team] = maxi(0, coming[e.team] - 1)
	var rng := RandomNumberGenerator.new()
	rng.seed = randi()
	var t := _tank(e, _place(e, maxi(1, (sides[e.team] as Array).size()), rng), rng.randi())
	_dress(t)
	_enlist(t)
	if foe == null and not foes.is_empty(): foe = foes[0]
	_run_up(t)
	for c: Crew in crews: if c.me.team != t.team: c.meet(t)
	for b: Bot in bots: if b.me.team != t.team: b.hear_of(t)
	_man(t, e)
	return t


## People have sat down in a tank or have all left it: `people` as Mates has them, nobody: a Bot goes on with it.
func crewed(t: Tank, people: Array) -> void:
	if mates.has(t):
		var m: Mates = mates[t]
		m.people = people
		if t == own or not people.is_empty(): return
		# what the last of them had in his hands, and that he was waited for
		if t.loader != null: t.loader.sit(false)
		t.orders.bow = false
		t.vitals.patience = 0.0
		mates.erase(t)
		bots.append(Bot.new(t, sides[1 - t.team], self, m.crew))
		bots[-1].place = (sides[t.team] as Array).find(t)
	elif not people.is_empty():
		for b: Bot in bots: if b.me == t:
			mates[t] = Mates.new(b.crew, self)
			mates[t].people = people
			bots.erase(b)
			t.orders.throttle = 0.0
			t.orders.steer = 0.0
			break


func _dress(t: Tank) -> Node3D:
	var v: Node3D = TigerView.new().setup(t) if t.id == "tiger" else T34View.new().setup(t)
	t.add_child(v)
	views[t] = v
	bosses[t] = Boss.new().setup(t, v.frames.turret)
	return v


## `at`: x and z, and in between the way it looks.
func _tank(e: Roster.Entry, at: Vector3, seed_n: int) -> Tank:
	var t := Tank.new().setup(e.id, world.ground, seed_n)
	t.team = e.team
	t.mirror = mirror
	t.bound = world.half - 44.0
	add_child(t)
	t.place(at.x, at.z, at.y)
	t.fired.connect(_on_fired.bind(t))
	t.mg_fired.connect(_on_bullet)
	t.smoke_laid.connect(func(p: Vector3, _d: Vector3) -> void:
		if t == own: voices.say(["smoke"])
		if t.spec.get("smoke", "") == "stern":
			effects.smoke_pot(views[t].frames.hull, Tank.STERN)
			_pots.append([t, POT, 1.0])
			return
		effects.smoke_screen(t.turret_transform(), p)
		get_tree().create_timer(3.0, false).timeout.connect(func() -> void: _smokes.append([p, 18.0])))
	t.event.connect(_on_event.bind(t))
	if not e.men.is_empty() or not e.racks.is_empty(): t.stow(e.racks)
	return t


## What is heard and seen of it on the move.
func _run_up(t: Tank) -> void:
	var v: Node3D = views[t]
	var gauge: float = v.TRACK[0]
	running.append({"tank": t, "motor": sound.motor(v, t.id), "smoke": effects.engine_smoke(v.frames.hull, v.EXHAUST, v.BLOW, t.id == "t34"),
		"dust": [effects.track_dust(v, Vector3(gauge, 0.25, -2.6)), effects.track_dust(v, Vector3(-gauge, 0.25, -2.6))], "gauge": gauge, "wide": v.TRACK[1]})


func _clear_spot(near: Vector2) -> Vector2:
	for i in 220:
		var r := sqrt(float(i)) * 6.0
		var p := near + Vector2(cos(i * 2.4), sin(i * 2.4)) * r
		if not world.inside(p.x, p.y, 70.0): continue
		if world.ground.normal(p.x, p.y, 3.0).y < 0.985: continue
		if _taken.any(func(o: Vector2) -> bool: return o.distance_to(p) < 22.0): continue
		var y := world.ground.height(p.x, p.y)
		if world.scenery.holds(Vector3(p.x, y + 1.0, p.y), 5.0): continue
		var free_ := true
		for k in 6:
			var d := Vector3(cos(k * PI / 3.0), 0, sin(k * PI / 3.0)) * 13.0
			var a := Vector3(p.x, y + 1.0, p.y)
			if not world.scenery.wall_hit(a, a + d).is_empty() or not world.scenery.tree_hit(a, a + d).is_empty() or world.hedge_at(a + d) or world.hedge_at(a + d * 0.5): free_ = false
		if free_: return p
	return near


# ---- what can be seen and shot

func sees(a: Vector3, b: Vector3) -> bool:
	return shown(a, b) > 0.0


## How much of what stands there he can see past leaves and corn: 0, or 0.2..1.
func shown(a: Vector3, b: Vector3) -> float:
	var d := b - a
	var far := d.length()
	var n := d / far
	if world.ground.look(a, n, far) < far - 1.0: return 0.0
	if world.scenery.blocked(a, b): return 0.0
	for s: Array in _smokes:
		if Geometry3D.get_closest_point_to_segment(s[0], a, b).distance_to(s[0]) < 9.0: return 0.0
	# leaves in the way: where less than some four parts in ten of him show through, he is not made out
	var green := world.hedged(a, b) + world.leaves(a, b)
	var corn := world.ground.veiled(a, b)
	if green >= 0.84 or corn >= 7.0: return 0.0
	return maxf(0.2, (1.0 - green) * (1.0 - corn / 9.0))


const SEEN := 0.15         ## the least share of a tank that must show for it to be made out at all
const GREEN := 1.2        ## how fast leaves shut him off, and metres of corn: fitted to pictures of the field (tests/veil.gd),
const CORN := 14.0          ## so that nobody sees by the numbers what a person would not see on the screen


## The places of a tank that are looked for: turret, and three along the hull as it stands to the eye: [point, its share of him].
static func spots(from: Vector3, foot: Transform3D, wide: float, long: float, deck: float, top: float) -> Array:
	var on := ((foot.origin - from) * Vector3(1, 0, 1)).normalized()
	var fore := absf(on.dot(foot.basis.z))
	var half := 0.36 * (wide * fore + long * sqrt(maxf(0.0, 1.0 - fore * fore)))
	var side := Vector3(-on.z, 0, on.x) * half
	var hull := foot.origin + foot.basis.y * deck
	return [[foot.origin + foot.basis.y * top, 0.34], [hull, 0.26], [hull + side, 0.20], [hull - side, 0.20]]


## How much of a tank shows from there past the ground, walls, smoke, leaves and corn: 0..1, or 0 where that is too little
## to make him out. It is the same for whoever looks, a person's crew or the others'.
func clear(from: Vector3, t: Tank) -> float:
	var h: Dictionary = t.spec.hull
	var k := open_share(from, spots(from, t.global_transform, h.w, h.len, float(h.trackH) + float(h.h) * 0.5, float(h.trackH) + float(h.h) + 0.45))
	return k if k >= SEEN else 0.0


func open_share(from: Vector3, places: Array) -> float:
	var got := 0.0
	var left := 1.0
	var bushes: Variant = null
	for q: Array in places:
		left -= q[1]
		var p: Vector3 = q[0]
		var d := p - from
		var far := d.length()
		var free := world.ground.look(from, d / far, far) >= far - 1.0 and not world.scenery.blocked(from, p)
		if free: for s: Array in _smokes: if Geometry3D.get_closest_point_to_segment(s[0], from, p).distance_to(s[0]) < 9.0: free = false
		if free and bushes == null: bushes = world.growth.along(from, places[0][0]) if world.growth != null else ([] as Array[Dictionary])
		if free: got += float(q[1]) * exp(-GREEN * ((world.growth.through(bushes, from, p, 1.0) if world.growth != null else 0.0) + world.leaves(from, p) + world.reeds(from, p)) - world.ground.veiled(from, p) / CORN)
		if got + left < SEEN: return 0.0
	return got


func clear_shot(t: Tank, at: Vector3) -> bool:
	var a := t.muzzle()
	var d := (at - a).normalized()
	var far := a.distance_to(at)
	if world.ground.look(a, d, far) < far - 2.0 or not world.scenery.wall_hit(a, at).is_empty(): return false
	# nor through one of his own
	for o: Tank in shells.tanks:
		if o != t and o.team == t.team and Geometry3D.get_closest_point_to_segment(o.position + Vector3.UP * 1.3, a, at).distance_to(o.position + Vector3.UP * 1.3) < 3.4: return false
	# and where the bore points now, while the round still flies flat
	var bore := t.gun_transform().basis.z
	var flat := minf(far - 4.0, 250.0)
	return flat < 5.0 or world.ground.look(a, bore, flat) >= flat


## What lies under a look: metres to it, and whether it is the enemy.
func under(eye: Vector3, d: Vector3, skip: float, mine: Tank) -> Dictionary:
	var a := eye + d * skip
	var far := 1800.0
	var g := world.ground.look(a, d, far)
	if g < far: far = g
	var b := a + d * far
	var w := world.scenery.wall_hit(a, b)
	if not w.is_empty():
		b = w.point
		far = a.distance_to(b)
	for t: Tank in shells.tanks:
		if t == mine: continue
		var h := t.struck(a, b)
		if not h.is_empty(): return {"dist": skip + far * float(h.t), "foe": t.alive()}
	return {"dist": skip + far, "foe": false}


## The heading nearest to `yaw` that has no house, thick tree or cliff on it.
func free_way(t: Tank, yaw: float, side: float) -> float:
	var mired := world.ground.heaped(t.position.x, t.position.z) > 0.25
	for k: float in [0.0, 0.3, -0.3, 0.6, -0.6, 0.95, -0.95, 1.35, -1.35, 1.8, -1.8]:
		var y := yaw + k * side
		var d := Vector3(sin(y), 0, cos(y))
		var s := Vector3(d.z, 0, -d.x) * 1.9
		var ok := true
		for o: float in [-1.0, 0.0, 1.0]:
			var a := t.position + s * o + Vector3.UP * 1.0
			var b := a + d * 24.0
			b.y = world.ground.height(b.x, b.z) + 1.0
			if not world.scenery.wall_hit(a, b).is_empty() or not world.scenery.tree_hit(a, b).is_empty():
				ok = false
				break
		if not ok: continue
		for o_: Tank in shells.tanks:
			# round every other tank, whoever's it is and whether it burns: twenty-five tons are not to be pushed aside
			if o_ == t or o_.off: continue
			var near := Geometry3D.get_closest_point_to_segment(o_.position, t.position + d * 4.0, t.position + d * 22.0).distance_to(o_.position)
			if near < 5.5 and near < t.position.distance_to(o_.position) - 1.0: ok = false
		if not ok: continue
		# round a fallen house too: its stove still stands in there. Who is on the heap already gets down as he can
		if not mired:
			for far: float in [7.0, 13.0, 19.0]:
				for o: float in [-1.0, 0.0, 1.0]:
					var q := t.position + d * far + s * o
					if world.ground.heaped(q.x, q.z) > 0.25: ok = false
		var p := t.position + d * 13.0
		if world.ground.normal(p.x, p.z, 2.0).y < 0.88: ok = false
		if not world.inside(p.x, p.z, 55.0): ok = false
		if ok: return y
	return yaw + PI * side * 0.7


func clear_behind(t: Tank) -> bool:
	var a := t.position + Vector3.UP
	return world.scenery.wall_hit(a, a - t.basis.z * 12.0).is_empty()


# ---- their nerves

const FULL := {"tank": "commander", "near": "radio", "us_bounced": "driver", "us_held": "driver", "us_pierced": "driver"}      ## who calls out what, that a frightened man calls out otherwise
static var _cries: Dictionary = {}


func crew_of(t: Tank) -> Crew:
	for c: Crew in crews: if c.me == t: return c
	return null


func s_of(info: Dictionary) -> float: return clampf(float(info.shell.shell.caliber) / 88.0, 0.5, 1.3)


func _fright(t: Tank, what: String, k := 1.0) -> void:
	var c := crew_of(t)
	if c != null and Fear.BLOW.has(what): c.fear.stir(what, clampf(k, 0.5, 1.3))


func _calm(t: Tank, what: String) -> void:
	var c := crew_of(t)
	if c != null: c.fear.ease(what)


static func cries() -> Dictionary:
	if _cries.is_empty(): _cries = JSON.parse_string(FileAccess.get_file_as_string("res://data/cries.json"))
	return _cries


## The way a thing is said when the one who says it is afraid.
func _voice(key: String) -> String:
	return key + "_f" if crew != null and crew.fear.of(FULL[key]) >= Fear.LOUD and Voices.has(key + "_f", voices.lang) else key


## It passes slowly, tells on their work, and in our own tank it is heard.
func _nerves(dt: float) -> void:
	for c: Crew in crews:
		if not c.me.alive(): continue
		c.fear.step(dt)
		c.me.vitals.fumble = c.fear.toll("loader", "load")
	if over or own == null or not own.alive() or player.dead >= 0.0 or onlooker != null: return
	var me: String = Player.ROLES[player.seat]
	var c := crew.fear.cry(own.vitals.roles.filter(func(r: String) -> bool: return r != me and own.vitals.staffed(r)))
	if c.is_empty(): return
	# the commander, if he keeps his own head, brings them to themselves
	if c.role != "commander" and c.wild and me != "commander" and own.vitals.staffed("commander") and crew.fear.of("commander") < 0.6 and randf() < 0.3:
		cry_out("steady", "commander")
		crew.fear.ease("word")
	else: cry_out(("cry_" if c.wild else "curse_") + String(c.role), c.role)


var _cried := {}             ## key -> which way the last time
func cry_out(key: String, role: String) -> void:
	var ways: Array = range(cries()[key][1].size())
	ways.erase(_cried.get(key, -1))
	var n: int = ways.pick_random()
	_cried[key] = n
	tell("%s: %s" % [first_up(man(role)), cries()[key][1][n][2]], "bad", [key + ("" if n == 0 else "_%d" % (n + 1))], 2)


# ---- the rest of our crew

## What is said is written on the screen and spoken over the intercom.
func tell(text: String, tone: String, keys: Array = [], weight := -1) -> void:
	said.emit(text, tone)
	voices.say(keys, weight)


## Something from outside the tank, that all on our side hear: by the wireless, or from the campaign.
func word(text: String, tone := "plain") -> void:
	said.emit(text, tone)
	if far is Host: (far as Host).line(text, tone, [], -1, own.team)


## The loader at his work, heard where it happens. Places come in the hull's own frame.
func _on_loader(what: String, at: Vector3) -> void:
	var on: Node3D = own_view.nodes.hull
	match what:
		"breech_open": sound.near("breech_open", on, at, -1.0)
		"block": sound.near("shut", on, at, 1.0)
		"take": sound.near("round_out", on, at, -5.0)
		"pass":
			sound.near("round_out", on, at, -5.0)
			voices.say(["pass"])
		"back": sound.near("round_back", on, at, -6.0)
		"ram": sound.near("ram", on, at, -2.0)
		"open": sound.near("lid_open", on, at, -5.0)
		"shut": sound.near("lid_shut", on, at, -5.0)


## By which word the crew calls a round: both kinds of solid shot are one to them.
static func spoken(shell: String) -> String:
	return "ap" if shell == "APHE" else shell.to_lower()


static func first_up(s: String) -> String:
	return s.left(1).to_upper() + s.substr(1)


## Our men have that tank before their eyes now.
func seen(t: Tank) -> bool:
	if crew.sights.has(t): return crew.sights[t].seen
	return t != own and own.alive() and clear(crew.eye(), t) > 0.0


## How far apart two places lie as `from` sees them, ours if nobody is named.
func _off(a: Vector3, b: Vector3, from: Tank = null) -> float:
	if from == null: from = own
	var p := a - from.position
	var q := b - from.position
	return absf(wrapf(atan2(p.x, p.z) - atan2(q.x, q.z), -PI, PI))


## The commander shows the gunner where to lay.
func show_place(at: Vector3) -> void:
	mates[own].show_place(at)


func order_fire() -> void:
	mates[own].order_fire()


# ---- the step

func _physics_process(dt: float) -> void:
	clock += dt
	if not _after.is_empty(): _tell_rest()          # those of tanks we do not see
	if _doubt > 0.0:
		_doubt -= dt
		if _doubt <= 0.0: _leave()
	if manned:
		player.command()
		for t: Tank in mates: mates[t].step(dt)
	_ticks += 1
	if _ticks % 8 == 1: _strides()
	if not over: for b: Bot in bots:
		b.owed += dt
		if not b.me.due(): continue
		var s := b.owed
		b.owed = 0.0
		b.step(s)
	if _ticks % 6 == 0:
		_nerves(dt * 6.0)
		if chapter != null: chapter.step(dt * 6.0)
	if not mirror:
		for t: Tank in tanks: _brush(t, dt)
		shells.listener = eye()
		shells.step(dt)
	for i in range(_smokes.size() - 1, -1, -1):
		_smokes[i][1] -= dt
		if _smokes[i][1] <= 0.0: _smokes.remove_at(i)
	for i in range(_pots.size() - 1, -1, -1):
		var q: Array = _pots[i]
		q[1] -= dt
		q[2] -= dt
		if q[2] <= 0.0:
			q[2] = 1.2
			_smokes.append([q[0].transform * (Tank.STERN + Vector3(0, 0, -5.0)), 14.0])
		if q[1] <= 0.0: _pots.remove_at(i)
	for i in range(_bullets.size() - 1, -1, -1):
		var b: Dictionary = _bullets[i]
		b.t -= dt
		if b.t <= 0.0:
			_bullets.remove_at(i)
			if b.has("by"): sound.play("whiz", b.at, -9.0, 1.7, 120.0, false)
			else: _bullet_strikes(b)


## Those in which no person sits are reckoned every other tick, the dead ones every fourth: seventeen tanks at every
## tick are more than a processor has time for, and then a picture brings the next one still more ticks to catch up with.
func _strides() -> void:
	for i in tanks.size():
		var t: Tank = tanks[i]
		t.phase = i
		t.stride = 1 if t == own or not t.vitals.held.is_empty() else 2 if t.vitals.alive else 4


## A bullet at the end of its way: every one is heard, on what it struck. Armour it does nothing to; glass behind a slit
## it breaks, and a man with his head out it wounds or kills, whoever sits in that tank. On another's machine (mirror)
## only what is seen and heard: what it did is told from there.
func _bullet_strikes(b: Dictionary) -> void:
	var t: Tank = b.tank
	if t == null:
		effects.bullet(b.at, b.n, false)
		if b.wood: sound.play("bullet_wood", b.at, -5.0, 1.0, 400.0)
		else: sound.play("bullet_earth", b.at, -10.0, 1.0, 300.0)
		for c: Crew in crews: if c.me.team != b.shooter.team and c.me.alive() and c.me.position.distance_to(b.at) < 7.0: _under_fire(c.me, b.shooter, false)
		return
	var v := t.vitals
	if not b.man.is_empty() and b.man.role == "":
		effects.bullet(b.at, b.n, true)
		sound.play("bullet_plate", b.at, -4.0, 1.0, 700.0)
		if t.alive(): _under_fire(t, b.shooter, true)
		return
	if not b.man.is_empty():
		sound.play("bullet_earth", b.at, -12.0, 0.8, 120.0)
		if not mirror and t.alive():
			var his: bool = t == own and b.man.role == Player.ROLES[player.seat]
			if his: player.shock.blow("ricochet", 0.7, 0.0, true)
			v.shot(b.man.role, b.man.limb)
			_under_fire(t, b.shooter, true)
		return
	var key: String = v.fittings.behind(b.hit)
	if key != "" and b.hit.deep < 0.0: b.at += (t.basis * (b.hit.hdir as Vector3)) * float(b.hit.deep)
	else:
		var before: int = t.marks.size()
		t.scuff(b.hit, 7.9)
		if t.marks.size() > before or before >= 96: effects.mark(_view(t), t.marks[-1])
	effects.bullet(b.at, b.n, true)
	sound.play("bullet_glass" if key != "" else "bullet_plate", b.at, -4.0, 1.0, 700.0)
	if t == own and player.inside() or t == own and player.sight:
		var hull: Node3D = own_view.frames.hull
		var there := hull.to_local(b.at)
		var loud := linear_to_db(maxf(0.25, Shock.close_to(player.cam.global_position.distance_to(b.at))))
		sound.near("bullet_in", hull, there, 2.0 + loud)
		if key != "": sound.near("bullet_glass", hull, there, 3.0 + loud)
	if not t.alive(): return
	if key != "" and not mirror:
		var news := v.fittings.shot(key)
		if not news.is_empty(): v.event.emit("broke", {"keys": news})
	_under_fire(t, b.shooter, true)


## They hear it on their armour; what a burst does to a crew is reckoned once in a while, not bullet by bullet.
func _under_fire(t: Tank, by: Tank, hit: bool) -> void:
	if clock - float(_rain.get(t, -9.0)) < 0.6: return
	_rain[t] = clock
	var c := crew_of(t)
	if c != null and not mirror: c.rained(by, hit)
	for b: Bot in bots: if b.me == t: b.wake(b.rng.randf_range(3.0, 7.0))
	if t == own and by.team != own.team and clock - _rained > 25.0:
		_rained = clock
		tell("По нам пулемёт! Голову вниз!" if own.hatches.out.values().has(true) else "По нам пулемёт!", "warn", [])


func _view(t: Tank) -> Node3D:
	return views[t]


## Hedges, fences and young trees give way; a thick trunk holds a tank up.
func _brush(t: Tank, dt: float) -> void:
	if absf(t.speed) < 0.2 and not _step_at.has(t): return
	_step_at[t] = true
	var half := Vector2(t.spec.hull.w * 0.5 + 0.05, t.spec.hull.len * 0.5)
	var v := absf(t.speed)
	var heavy: float = t.mass / 57000.0
	var strong := clampf(0.12 + v * 0.085 * heavy, 0.12, 0.55)
	var got := world.scenery.shove(t.transform, half, strong)
	for key: int in got.fell:
		var s := world.scenery.find_tree(key)
		var r: float = s.r
		world.scenery.fell(key, t.basis.z * signf(t.speed), 1e6)
		t.apply_central_impulse(-t.linear_velocity * t.mass * clampf(r * r * 2.6 / heavy, 0.0, 0.6))
		sound.play("clang", s.pos, -14.0, 0.5, 200.0)
	if got.stop:
		var s: Scenery.Stem = got.stop
		var q := t.transform.affine_inverse() * s.pos
		var way := signf(q.z) if absf(q.z) > absf(q.x) * 1.4 else 0.0
		var out := -t.basis.z * way if way != 0.0 else -t.basis.x * signf(q.x)
		var into := -t.linear_velocity.dot(out)
		if into > 0.0: t.apply_central_impulse(out * into * t.mass)
		t.apply_central_force(out * t.mass * 6.0)
	if v > 0.2 and world.crush(t.transform, half, signf(t.speed)) > 0:
		crushed.emit(t)
		rustle(t)


func rustle(t: Tank) -> void:
	if clock - _rustled <= 0.35: return
	_rustled = clock
	sound.play("branch", t.position + t.basis.z * float(t.spec.hull.len) * 0.5 * signf(t.speed), 2.0 + 4.0 * minf(1.0, absf(t.speed) / 6.0), 0.95, 250.0, false)


func eye() -> Vector3:
	return (watcher if watcher != null else player.cam).global_position


## What has to follow the eye, whether time goes on or not: the grass, and which side of the
## armour is drawn.
func look_round() -> void:
	var at := eye()
	world.follow(at)
	if filming: return
	var how := 2 if player.inside() else 1 if player.head_out() else 0
	if watcher != null: how = 2 if own_view.holds(at) or own_view.room(at) else 1 if own.hatches.count() > 0 else 0
	if not own.alive() and how < 2 and watcher != null: how = 0          # the fire lights it up (Pyre)
	if how != _inside_was:
		_inside_was = how
		if how == 1: own_view.open_up(true)
		else: own_view.set_inside(how == 2)
	if how: own_view.light_inside(1.0, minf(1.0, own.hatches.count() * 0.7), 0.0 if how == 2 else own.fumes.haze, 0.9 * (1.0 - 0.93 * player.shock.dim))
	_visit(at)
	# leaves give way to two tanks at a time: ours, and of the others the one nearest to the eye
	var near := foe
	for t: Tank in tanks: if t != own and (near == null or t.position.distance_squared_to(at) < near.position.distance_squared_to(at)): near = t
	world.carpet_afar(at, tanks)
	World.stand(([own_view, views[near]] if near != null else [own_view]).map(func(v: Node3D) -> Array: return [v.frames, v.BOX_HULL, v.BOX_TURRET]))


## A free camera may go through the armour of the others as well and see their men's needles at work.
func _visit(at: Vector3) -> void:
	var in_: Node3D = null
	if watcher != null and not own_view.holds(at) and not own_view.room(at):
		for t: Tank in tanks: if t != own and t.position.distance_squared_to(at) < 25.0 and (views[t].holds(at) or views[t].room(at)): in_ = views[t]
	if in_ != _visited:
		if _visited != null: _visited.set_inside(false)
		if in_ != null: in_.set_inside(true)
		_visited = in_
	if in_ != null: in_.light_inside(1.0, minf(1.0, in_.tank.hatches.count() * 0.7), in_.tank.fumes.haze)


## The commanders who stand in their hatches. Whose eyes one looks through is not seen, nor who stands above one inside.
func _men(dt: float) -> void:
	for t: Tank in bosses:
		if not is_instance_valid(bosses[t]): continue
		var out: bool = t.hatches.out.get("commander", false) and float(t.vitals.crew.commander) > 0.0 and t.alive()
		var mine := t == own and watcher == null and (_inside_was == 2 or player.seat == Player.Seat.COMMANDER)
		var c := crew_of(t)
		var to := 0.0
		if c != null and c.last_seen != Vector3.INF:
			var d := t.turret_transform().basis.inverse() * (c.last_seen - t.position)
			to = clampf(atan2(d.x, d.z), -1.8, 1.8)
		bosses[t].step(dt, out, mine, float(t.hatches.k[t.hatches.of.commander]), to, CUPOLA[t.id])


## The same while time stands still: nothing moves but the eye.
func hold_still() -> void:
	_men(0.0)
	effects.tracers(shells.live, _ahead)
	look_round()
	indoor.step(0.0, _inside_was == 2, own, own_view)      # the eye may have gone out through the armour


## The tank is lost, there is no seat to go back to: from now on he looks at it from outside.
func go_out() -> void:
	if onlooker != null: return
	onlooker = Onlooker.new().setup(own, -own.global_basis.x)
	add_child(onlooker)
	if watcher == null: watch_from(null)


## The same some time after his tank was lost: by then he may sit in another.
func _step_out(of: Tank) -> void:
	if of == own and not own.alive(): go_out()


## A free camera takes over, or (null) the man in the seat looks again.
func watch_from(c: Camera3D) -> void:
	if c == null and onlooker != null: c = onlooker.cam
	watcher = c
	player.away = c != null
	indoor.reparent(c if c != null else player.cam, false)
	indoor.visible = false
	(c if c != null else player.cam).make_current()
	_inside_was = -1
	_visit(eye())
	if c == null: player.back()


func _process(dt: float) -> void:
	_ahead = (Engine.get_physics_interpolation_fraction() - 1.0) * Engine.time_scale / Engine.physics_ticks_per_second
	effects.tracers(shells.live, _ahead)
	sound.ears = eye()
	look_round()
	_men(dt)
	var in_ := _inside_was == 2 or _visited != null
	var his := player.ring if watcher == null else 0.0
	sound.deaf = player.shock.ears * his
	sound.mute = player.shock.mute * his
	sound.sings = player.shock.ring * his
	sound.muffle(in_ or watcher == null and player.sight)
	sound.hum(own_view.frames.turret, own.turret_vel if own.alive() else 0.0, 1.0 if own.spec.lay.kind == "hydraulic" else 0.35, 1.0 if own.spec.lay.kind == "hydraulic" else 1.5)
	for l: String in own.hatches.k:
		var k: float = own.hatches.k[l]
		if _lids.has(l) and _lids[l] != k and (k <= 0.0 or k >= 1.0):
			sound.near("hatch", own_view.frames.hull, own_view.frames.hull.to_local(own_view.frames.turret.global_position) if l in ["cupola_lid", "loader_lid"] else own.hatches.plates[l].mid if own.hatches.plates.has(l) else Vector3(0, 1.8, 0), -3.0 if k <= 0.0 else -8.0)
		_lids[l] = k
	indoor.step(dt, _inside_was == 2, own, own_view)
	var fume := own.fumes.haze + own.fumes.plume
	for i in _vents.size():
		var way: String = own_view.VENTS[i][0]
		var open_ := (1.0 if own.fumes.fan else 0.0) if way == "fan" else float(own.hatches.k[way])
		_vents[i].emitting = fume * open_ > 0.03
		_vents[i].amount_ratio = clampf(fume * open_ * 1.6, 0.05, 1.0)
	for r: Dictionary in running:
		var t: Tank = r.tank
		var alive := t.alive()
		var v := absf(t.speed)
		sound.drive(r.motor, t.revs, t.effort, t.speed, alive and t.vitals.ok.engine, dt)
		r.smoke.breathe(dt, t.rpm, t.orders.throttle, alive and t.vitals.ok.engine)
		var road: bool = t.ground.way(t.position.x, t.position.z)
		for d: GPUParticles3D in r.dust: d.amount_ratio = clampf(v / 9.0, 0.0, 1.0) * (1.0 if road else 0.45)
		var side := t.basis.x
		var at: Vector3 = t.position
		if r.has("was") and at.distance_to(r.was) > 0.3:
			for s: float in [1.0, -1.0]:
				var a: Vector3 = (r.was as Vector3) + (r.side as Vector3) * s * float(r.gauge)
				world.trail.press(a, at + side * s * float(r.gauge), side, r.wide)
			r.was = at
			r.side = side
		elif not r.has("was"):
			r.was = at
			r.side = side


# ---- what happened

func _on_fired(r: Dictionary, t: Tank) -> void:
	flashed[t] = clock
	shells.fire(r)
	effects.shot(r.pos, r.bore, r.shell.caliber, t == own)
	effects.barrel_smoke(_view(t).frames.recoil, Spec.v3(t.spec.at.muzzle), r.shell.caliber / 88.0)
	var near := t == own
	sound.play("cannon_near" if near or r.pos.distance_to(sound.ears) < 160.0 else "cannon_far", r.pos, 10.0 if near else 8.0, 1.0 if near else 1.08, 3000.0)
	if near: tally.shots += 1
	for b: Bot in bots: if b.asleep > 0.0 and b.me.team != t.team and b.me.position.distance_to(t.position) < b.hears: b.wake(b.rng.randf_range(4.0, 9.0))


func _on_bullet(b: Dictionary) -> void:
	# it falls on its way like any other: a chain of short straight pieces, a tenth of a second each
	var a: Vector3 = b.pos
	var v := (b.dir as Vector3) * float(b.speed)
	var at := a
	var n := Vector3.UP
	var hit := {}
	var who: Tank = null
	var met := false
	var wood := false
	var near := false           # it goes by close to his ears
	var man_ := {}
	for i in FLIES:
		var from := at
		var s := (i + 1) * 0.1
		at = a + v * s + Vector3.DOWN * 0.5 * 9.8 * s * s
		var way := (at - from).normalized()
		var long := from.distance_to(at)
		var g := world.ground.look(from, way, long)
		if g < long:
			at = from + way * g
			n = Vector3.UP
			met = true
		var w := world.scenery.wall_hit(from, at)
		if not w.is_empty():
			at = w.point
			n = w.normal
			wood = true
			met = true
		for t: Tank in shells.tanks:
			if t == b.shooter: continue
			var h := t.struck(from, at)
			var m := t.bared(from, h.point if not h.is_empty() else at)
			if h.is_empty() and m.is_empty(): continue
			hit = h
			man_ = m
			who = t
			at = m.point if not m.is_empty() else h.point
			n = -way if not m.is_empty() else h.normal
			met = true
		if not near and b.shooter != own:
			var c := Geometry3D.get_closest_point_to_segment(sound.ears, from, at)
			if c.distance_to(sound.ears) < 5.0 and c.distance_to(at) > 1.0:
				near = true
				_bullets.append({"t": a.distance_to(c) / float(b.speed), "at": c, "by": true})
		if met: break
	var d := a.distance_to(at)
	effects.mg_shot(a, b.dir)
	effects.streak(a, at, b.speed)
	sound.play("mg", a, -6.0, 1.0, 900.0)
	if met: _bullets.append({"t": d / float(b.speed), "at": at, "n": n, "tank": who, "hit": hit, "man": man_, "wood": wood and who == null, "shooter": b.shooter})


func _on_impact(kind: String, info: Dictionary) -> void:
	if kind == "blast":
		if info.result.result != "none": _fright(info.target, "blast", s_of(info))
		if info.result.result in ["pen", "kill"]: _film("blast", info)
		if info.target == own and info.result.result != "none": _tell(own, "blast", info.result)
		return
	effects.impact(kind, info)
	havoc.impact(kind, info)
	var at: Vector3 = info.point
	var s: Dictionary = info.shell
	for c: Crew in crews:
		if c.me == s.shooter and c.seen and (kind == "tank" or kind in ["ground", "wall"] and s.bounces == 0): c.fell(kind == "tank")
	if mates.has(s.shooter) and kind in ["ground", "wall"] and s.bounces == 0: mates[s.shooter].fall(at)
	if kind == "wood": sound.play("bomb", at, -14.0, 2.1, 900.0)
	if kind in ["ground", "wall", "wood"] and s.shooter != null:
		for c: Crew in crews: if c.me.team != s.shooter.team and c.me.alive() and c.me.position.distance_to(at) < 50.0: c.fear.stir("near", 1.4 - c.me.position.distance_to(at) / 50.0)
	if kind in ["ground", "wall", "wood"] and s.shooter != null and s.shooter.team != own.team and own.position.distance_to(at) < 45.0 and clock - _near > 14.0:
		_near = clock
		tell("По нам бьют!", "bad", [_voice("near")])
	if kind == "ground" or kind == "wall":
		sound.play("explosion" if s.kind == "HE" else "bomb", at, 4.0 if s.kind == "HE" else -8.0, 1.0 if s.kind == "HE" else 1.5, 1800.0)
		if s.kind == "HE":
			var near := 1.0 - own.position.distance_to(at) / 16.0
			if near > 0.0:
				player.knock(own.position + Vector3.UP - at, 0.8 * near)
				var heavy := clampf(float(s.shell.caliber) / 88.0, 0.5, 1.3)
				if near > 0.25:
					player.shock.blow("blast", heavy, 1.0 + 3.0 * (1.0 - near), player.head_out())
					sound.near("burst", own_view.frames.hull, own_view.frames.hull.to_local(at).limit_length(2.0), lerpf(-8.0, 6.0, near), 1.0 / sqrt(heavy))
		return
	if kind != "tank": return
	var t: Tank = info.target
	var r: String = info.result.result
	sound.play({"ricochet": "ricochet", "nonpen": "clang"}.get(r, "pen"), at, 8.0, 1.0, 1500.0)
	if not t.marks.is_empty():
		var hole: Breach = effects.mark(_view(t), t.marks[-1], s.kind != "HE") if info.hit.zone != "gear" else null
		if r == "pen" or r == "kill": _film("hit", info, hole)
		if s.kind == "HE" and info.hit.zone != "gear":
			var soot: Dictionary = t.marks[-1].duplicate()
			soot.kind = "blast"
			effects.mark(_view(t), soot)
	_fright(t, r, float(s.shell.caliber) / 88.0)
	if s.shooter != null and s.shooter.team != t.team: _calm(s.shooter, "hit")
	if t == own:
		tally.taken += 1
		var hull: Node3D = own_view.frames.hull
		var weight := clampf(float(s.shell.caliber) / 88.0, 0.5, 1.2)
		var through: bool = r == "pen" or r == "kill"
		var there := hull.to_local(at)
		var far := player.cam.global_position.distance_to(at)
		var loud := Shock.close_to(far)            # at the other end of the tank it is a thud, hardly heard over the engine
		var how := "blast" if s.kind == "HE" and not through else "pen" if through else r
		sound.near("hit_in", hull, there, (lerpf(-7.0, 5.0, loud) if not through else 5.0) * weight, 1.0 / weight)
		if how == "blast": sound.near("burst", hull, there, lerpf(0.0, 8.0, loud))
		else: sound.near("bell", hull, there, linear_to_db(loud) + {"ricochet": 5.0, "nonpen": 9.0}.get(r, 6.0) * weight, 1.0 / sqrt(weight))
		if through:
			sound.near("pen_in", hull, there, 6.0)
			sound.near("rip", hull, there, 11.0)
		player.flash_at(at)
		player.shock.blow(how, weight, far, player.head_out())
		if (player.inside() or player.sight) and (through or loud > 0.3): effects.inside_hit(own_view, at, info.dir, r, weight)
		player.knock(info.dir, {"ricochet": 0.65, "nonpen": 1.15}.get(r, 1.6) * weight)
	else:
		if s.shooter == own and t.team != own.team:
			tally.hits += 1
			if r == "pen" or r == "kill": tally.pens += 1
		for b: Bot in bots: if b.me == t: b.struck(r, s.shooter)
	_tell(t, r, info.result, s.shooter)
	if r == "pen" and not mirror: t.vitals.pierced()


## Put by what a round did. Only the last one that told on a tank is kept.
func _film(via: String, info: Dictionary, hole: Breach = null) -> void:
	var t: Tank = info.target
	var s: Dictionary = info.shell
	reel = reel.filter(func(f: Dictionary) -> bool: return f.target != t or is_same(f, _his_film))
	var path: PackedVector3Array = s.path.duplicate()
	path.append(info.point)
	reel.append({"target": t, "film": t.vitals.film, "path": path, "dir": info.get("dir", s.vel.normalized()), "normal": info.get("normal", Vector3.UP), "via": via, "hole": hole,
		"hit": info.get("hit", {}), "caliber": float(s.shell.caliber), "speed": s.vel.length(), "time": Shells.LIFE - float(s.life), "why": t.vitals.why, "shooter": s.shooter, "ours": s.shooter == own})


## Why the turret does not go on.
static func blocked(by: String) -> String:
	if by == "deck_hatch": return "Наводчик: ствол упёрся в открытую крышку моторного отделения"
	if by.begins_with("lid"): return "Наводчик: ствол упёрся в открытый люк %s: закрой люк" % OWNER[by]
	return "Наводчик: башня стоит, %s высунулся из люка" % MEN[by]


func _tell(t: Tank, r: String, res: Dictionary, by: Tank = null) -> void:
	if t != own:
		# from here one sees a flash and the round flying off, not what it did inside
		if by != own or not seen(t): return
		if t.team == own.team: tell("Стой! Бьём по своим!", "bad", [])
		else: tell("Рикошет!" if r == "ricochet" else "Попадание!", "plain", ["bounced" if r == "ricochet" else "hit"])
		_tell_rest()
		return
	var keys: Array = [_voice({"ricochet": "us_bounced", "nonpen": "us_held", "blast": "us_held"}.get(r, "us_pierced"))]
	for e: String in res.events: if PARTS.has(e) and keys.size() < 3: keys.append(e)
	var v := t.vitals
	match r:
		"ricochet": tell("По нам! Срикошетил", "plain", keys)
		"nonpen": tell("По нам! Броня выдержала", "plain", keys)
		"blast": tell("Разрыв рядом!", "plain", keys)
		_: if v.alive: tell("Пробили!" + (" Никого не задело, всё цело" if res.losses.is_empty() and v.film.get("men", {}).is_empty() and v.film.get("news", []).is_empty() and not v.burning and v.film.hits.is_empty() else ""), "bad", keys)
	_tell_rest()
	if not v.alive: return
	var torn: int = v.film.hits.filter(func(h: Dictionary) -> bool: return h.kind == "ammo" and not h.get("lit", false)).size()
	if torn > 0: said.emit("Побито снарядов в укладке: %d" % torn, "warn")
	# who is hurt, then what does not work any more: the plate on the left keeps that, with what is left to do
	var hurt_: PackedStringArray = []
	for role: String in v.film.get("men", {}):
		if v.film.men[role] != "wounded": continue
		if role == Player.ROLES[player.seat]: said.emit("Тебя ранило: %s" % v.ails(role), "bad")
		else:
			if hurt_.is_empty(): voices.say(["hurt_" + role])
			hurt_.append("%s: %s" % [man(role), v.ails(role)])
	if hurt_.size() == 1: said.emit("Ранен " + hurt_[0], "warn")
	elif hurt_.size() > 1: said.emit("Ранены " + "; ".join(hurt_), "warn")
	_lost(res.losses)


## What came of the round, now that it has been told of.
func _tell_rest() -> void:
	var list := _after
	_after = []
	_telling = true
	for q: Array in list:
		var film: Dictionary = q[2].vitals.film
		if not film.has("after"): film.after = {}
		_on_event(q[0], q[1], q[2])
		if (film.after as Dictionary).is_empty(): film.erase("after")
	_telling = false


## What has just stopped working, the worst first.
func _lost(list: Array) -> void:
	var worst := list.filter(func(l: Dictionary) -> bool: return l.bad > 0)
	worst.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.bad > b.bad)
	for l: Dictionary in worst.slice(0, 2): said.emit(l.text, "bad" if l.bad > 1 else "warn")
	for l: Dictionary in worst:
		if l.bad < 2 or not CRIES.has(l.key): continue
		voices.say([CRIES[l.key]])
		return


func _on_event(kind: String, data: Dictionary, t: Tank) -> void:
	if kind in ["killed", "down", "broke", "fire", "cooks", "burst", "fled", "dazed", "burnt"] and not t.vitals.film.is_empty() and not t.vitals.film.has("after"):
		_after.append([kind, data, t])       # the round comes first, then what it did
		return
	if kind in ["killed", "down", "fire"]: _fright(t, kind)
	if kind in ["killed", "down"] and not mirror and t.hatches.of.has(data.role):
		t.hatches.out[data.role] = false
		if data.role == "commander" and crew_of(t) != null: crew_of(t).down = 30.0        # the next man does not put his head out at once
	elif kind == "fire_out": _calm(t, "fire_out")
	elif kind == "swap_done" and crew_of(t) != null: crew_of(t).fear.move(data.from, data.to)
	match kind:
		"fled":           # comes with "destroyed", once it is known who got out
			if t == own and Player.ROLES[player.seat] in data.dead:
				_his = Player.ROLES[player.seat]
				player.killed()
			_dies(t, data)
		"fire":
			pyre(t)
			if t != own and seen(t): tell("Горит!" if t.team != own.team else "Наш горит!", "good" if t.team != own.team else "bad", ["burns"])
		"caught": pyre(t)
		"cooks":
			pyre(t).force(0.75)
			sound.play("powder", t.position, 8.0, 1.0, 900.0)
			if t == own: said.emit("В танке рвутся снаряды", "bad")
			elif seen(t): said.emit("У него рвутся снаряды!", "good" if t.team != own.team else "bad")
		"crackle": sound.play("crack", t.position + Vector3.UP * 1.5, -4.0, randf_range(0.9, 1.1), 400.0)
		"pop":
			pyre(t).pop()
			sound.play("cook", t.position, 4.0, randf_range(0.85, 1.15), 1500.0)
		"burst":
			if t == own:
				if player.dead < 0.0 and onlooker == null: player.killed()
				if player.dead >= 0.0: player.shock.boom()
			if far != null: seed(7 + tanks.find(t))      # everywhere the same lids fly
			pyre(t).burst(data.how)
			if far != null: randomize()
			sound.play("blast" if t.position.distance_to(sound.ears) < 350.0 else "blast_far", t.position, 8.0, 1.0, 5000.0)
			for near: Tank in tanks: if near != t and near.position.distance_to(t.position) < 25.0: near.add_shake(1.6)
			if t != own and seen(t): said.emit("Боекомплект взорвался!", "good" if t.team != own.team else "bad")
	if t != own or not t.vitals.alive and not kind in ["killed", "down"]: return      # a lost tank reports nothing
	match kind:
		"in_the_way":
			if data.gun != "" and not (data.shut and data.gun == data.lid): tell(blocked(data.gun), "warn", ["blocked"])
			else: said.emit("Люк %s не %s: мешает ствол. Отведи башню" % [OWNER.get(data.lid, ""), "закрывается" if data.shut else "открывается"], "warn")
		"loaded":
			if not over: tell("Заряжающий: %s готов!" % first_up(Spec.ROUNDS[data.shell]), "plain", [spoken(data.shell)])
		"hot": tell("Мехвод: вода выше %d°: мотор перегрет. Встань и дай ему остыть" % int(t.spec.engine.hot), "bad", [])
		"cool": tell("Мехвод: мотор остыл", "good", [])
		"lost": _lost(data.losses)
		"started": said.emit("Мехвод: мотор снова работает", "good")
		"broke": if t.alive(): _broke(data.keys)
		"fitted": said.emit({"lamp": "Лампу заменили", "glass": "Стекло в смотровой щели заменили"}.get(data.what, ""), "good")
		"repaired": tell("Починили: %s" % t.vitals.works.named_unit(data.unit), "good", ["fixed"])
		"fire": tell("Горим! F — огнетушитель", "bad", ["fire_us"])
		"fire_out": tell("Огнетушитель в моторном отделении потушил пожар" if data.get("auto", false) else "Пожар потушен", "good", ["fire_out"])
		"fire_held": said.emit("Пламя сбили, но ещё горит", "warn")
		"tied": said.emit("%s, кровь остановлена" % ("Раненого перевязали" if data.lies else "Тебя перевязали" if data.role == Player.ROLES[player.seat] else first_up(man(data.role)) + ": перевязан"), "good")
		"bled": said.emit("Раненый товарищ умер от ран" if t.vitals.crew.get(data.role, 0.0) > 0.0 else "Не выжил: %s, умер от ран" % man(data.role), "bad")
		"dazed":
			var others: Array = (data.roles as Array).filter(func(r: String) -> bool: return r != Player.ROLES[player.seat])
			if others.size() < (data.roles as Array).size(): said.emit("Тебя контузило", "bad")
			if not others.is_empty(): said.emit(("Контужен " if others.size() == 1 else "Контужены ") + ", ".join(PackedStringArray(others.map(func(r: String) -> String: return man(r)))), "warn")
		"shot":
			if data.role == Player.ROLES[player.seat]: said.emit("Тебя ранило: %s" % t.vitals.ails(data.role), "bad")
			else:
				voices.say(["hurt_" + String(data.role)])
				said.emit("Ранен %s: %s" % [man(data.role), t.vitals.ails(data.role)], "warn")
		"burnt":
			if data.role == Player.ROLES[player.seat]: said.emit("Тебя сильно обожгло" if data.bad else "Тебя обожгло", "bad")
			else: said.emit("%s %s" % ["Сильно обгорел" if data.bad else "Обгорел", man(data.role)], "warn")
		"killed", "down":
			if own.hatches.of.has(data.role): own.hatches.out[data.role] = false
			if data.role == Player.ROLES[player.seat]:
				_his = data.role
				var i := _reel_of(own)
				if i >= 0 and _telling and is_same(reel[i].film, own.vitals.film): _his_film = reel[i]
				player.killed()
				_doubt = 1.6
			else: tell(("Убит %s" if kind == "killed" else "Тяжело ранен %s, работать не может") % man(data.role), "bad", ["no_" + String(data.role)])
		"swap": tell("%s пересаживается на место: %s" % [first_up(man(data.from)), man(data.to)], "plain", ["swap"])
		"swap_done":
			tell("%s на месте" % first_up(man(data.to)), "good", [])
			if data.from == Player.ROLES[player.seat]: player.arrive(Player.ROLES.find(data.to) as Player.Seat)
		"healed":
			if data.lies: said.emit("Раненого перевязали, кровь остановлена. Работать он не сможет", "good")
			else: tell("%s: перевязан и снова работает" % first_up(man(data.role)), "good", ["back"])


## The man who is played has just been killed. In a tank that cannot go or cannot shoot any more, or with three left
## in it, the others do not stay to be shot at: they get out while it is still dark before his eyes.
func _leave() -> void:
	if mirror or not own.alive() or not mates.has(own) or mates[own].people.size() > 1: return
	var v := own.vitals
	if v.works.can_go() and v.works.gun_ok and v.men() > 3: return
	v.give_up("men" if v.men() <= 3 else "useless")


## What the men say is broken: nobody can miss that the light is out or the sight is black.
func _broke(keys: Array) -> void:
	var f := own.vitals.fittings
	voices.wired = f.how("radio") == 0
	var said_ := {}
	for k: String in keys:
		var what: String = f.of[k][0]
		if what == "lamp" and f.count("lamp") < f.many("lamp"): continue
		said_[{"sight": "прицел разбит" if f.how(k) > 1 else "прицел треснул", "glass": "стекло треснуло", "lamp": "свет погас", "radio": "рация молчит", "board": "щиток приборов разбит", "gyro": "гирокомпас разбит"}[what]] = true
	if not said_.is_empty(): said.emit(first_up(", ".join(PackedStringArray(said_.keys()))), "bad")


## What is to be seen of the fire in a tank.
func pyre(t: Tank) -> Pyre:
	if not fires.has(t): fires[t] = Pyre.new().setup(_view(t), effects, sound)
	return fires[t]


func _dies(t: Tank, data: Dictionary) -> void:
	var blown: bool = data.blown
	voices.hush(INF if t == own else 8.0)         # no word over the end of a tank: only the blow, the fire and the battle
	for c: Crew in crews:
		if c.me == t or not c.me.alive() or c.me.position.distance_to(t.position) > 700.0: continue
		if c.me.team == t.team: c.fear.stir("mate")
		elif c.sights.has(t): c.fear.ease("dead")
	pyre(t)
	# shot or burnt out from under him: that is the end of it for him too, whether he got out or not. He looks on from
	# outside at once only if they left a tank that could do no more
	if t == own and player.dead < 0.0 and onlooker == null and not t.vitals.why in LEFT: player.killed()
	var dead := t == own and player.dead >= 0.0
	var at := _reel_of(t)
	if at >= 0: reel[at].why = t.vitals.why
	if over:                                      # it was decided before
		if t != own: return
		tell("Экипаж покидает машину" if t.vitals.living() > 0 else "Экипаж погиб", "bad", [])
		if not dead: get_tree().create_timer(OUT, false).timeout.connect(_step_out.bind(t))
		return
	get_tree().create_timer(1.5, false).timeout.connect(func() -> void:
		var i := _reel_of(t)
		if i < 0: return
		reel[i].why = t.vitals.why
		if not dead: filmed.emit(i))
	var left := (sides[t.team] as Array).filter(func(f: Tank) -> bool: return f.alive()).size()
	var ours := t.team == own.team
	if t != own and (left > 0 or coming[t.team] > 0):
		# the smoke of a burning tank stands over the trees for all to see
		if ours: said.emit("Потерян свой %s. " % views[t].NAME + ("Остальные ещё на подходе" if coming[t.team] > 0 else "Нас осталось %d" % left if left > 1 else "Своих больше нет"), "bad")
		elif seen(t): tell(("Готов! " if not blown else "Горит боеукладка! ") + ("Осталось %d" % left if left > 0 else ""), "good")
		else: said.emit("Подбит %s. " % views[t].NAME + ("Осталось %d" % left if left > 0 else ""), "good")
		return
	over = left == 0 and coming[t.team] == 0      # those on our side fight on without us
	won = over and not ours
	if t == own:
		tell("Экипаж покидает машину" if t.vitals.living() > 0 else "Экипаж погиб", "bad")
		if t.vitals.living() > 0 and not (data.dead + data.lay as Array).is_empty(): said.emit("Не успели выбраться: %s" % ", ".join(PackedStringArray((data.dead as Array).map(func(r: String) -> String: return man(r)) + (data.lay as Array).map(func(_r: String) -> String: return "раненый товарищ"))), "bad")
	elif ours: said.emit("Потерян последний наш танк: %s" % views[t].NAME, "bad")
	elif seen(t): tell(("Готов!" if not blown else "Горит боеукладка!") + (" Экипаж бросает машину" if t.vitals.living() > 0 else ""), "good")
	if dead: return                               # the rest when it has been dark long enough: passed()
	if t == own: get_tree().create_timer(OUT, false).timeout.connect(_step_out.bind(t))
	if over: get_tree().create_timer(3.2, false).timeout.connect(_end)


## Said once, however it came to it.
func _end() -> void:
	if _ended: return
	_ended = true
	ended.emit(won)


static func lost(of: Array) -> int:
	return of.filter(func(t: Tank) -> bool: return not t.vitals.alive).size()


## There is nothing left here for the man who is played: the fight is decided, or his tank is lost.
func done() -> bool:
	return over or onlooker != null


func _reel_of(t: Tank) -> int:
	for i in range(reel.size() - 1, -1, -1): if reel[i].target == t: return i
	return -1


## The darkness after his death is over: he is shown what killed him, and then he is another man,
## or, if the tank is lost, he looks at it from outside.
func passed() -> void:
	var i := _reel_of(own)
	_his = ""
	if not own.alive():
		go_out()
		if over: get_tree().create_timer(0.4, false).timeout.connect(_end)
	elif _his_film.is_empty(): i = -1             # he died of the fire or of older wounds
	if not _his_film.is_empty():
		i = -1
		for k in reel.size(): if is_same(reel[k], _his_film): i = k
	_his_film = {}
	if i >= 0: mourned.emit(i)
