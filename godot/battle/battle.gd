class_name Battle extends Node3D
## One fight: Tiger 131 against one T-34-85 or several on the Bocage map, or the T-34 against Tigers. It tells the player only what
## a crew could see, hear or feel; what happened inside the enemy he has to guess.

signal said(text: String, tone: String)
signal ended(won: bool)
signal filmed(which: int)    ## a tank is done for and there is something to show of it: reel[which]
signal mourned(i: int)           ## the man who is played has died and it has been dark long enough: this film shows why

var world: World
var effects: Effects
var sound: Sound
var shells := Shells.new()
var own: Tank
var foe: Tank               ## the first of them, for the tests
var foes: Array[Tank] = []
var views := {}             ## tank -> how it is drawn
var own_view: Node3D        ## TigerView or T34View; what they have in common has the same names
var player: Player
var bots: Array[Bot] = []
var crew: Crew              ## the men of our tank whose seats are empty
var manned := true          ## a person is at the keys; the tests take the chair away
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
var watcher: Camera3D       ## a free camera that is looked through instead of a man's eyes
var crews: Array = []       ## every Crew at work, each correcting by the fall of its own rounds
var _slow := -99.0         ## when the gunner last asked for the hull to be turned
var _masked := -100.0
var _told := {}             ## enemy -> [when the commander last called him out, the hour he gave]
var _spoke := -100.0
var _taken: Array[Vector2] = []
var _fire_order := 0.0      ## s an order to fire stands
var voices := Voices.new()
var _lids := {}             ## how each lid stood a frame ago
var _called_for := false    ## the commander has named the round he wants
var _rustled := -10.0
var _after: Array = []        ## what a round did to us, till it has been told that it came

const POT := 25.0             ## s a canister on the stern smokes: by feel, the manual only says how it is lit
const FLIES := 16              ## tenths of a second a bullet is followed: some 1200 m
const PLACES := [[Vector2(-300, -20), Vector2(300, 30)], [Vector2(-250, 170), Vector2(290, -160)], [Vector2(-60, -300), Vector2(120, 290)], [Vector2(-320, 90), Vector2(250, 150)]]
const PARTS := {
	"engine": "двигатель", "transmission": "трансмиссия", "radiator": "радиатор", "breech": "затвор", "barrel": "ствол", "traverse": "поворот башни",
	"elevation": "наводка вверх-вниз", "tracks": "гусеница", "ammoRack": "боеукладка",
}
const OWNER := {"lid_driver": "мехвода", "lid_radio": "радиста", "loader_lid": "заряжающего", "cupola_lid": "командира", "deck_hatch": "моторного отделения"}
const HOURS := ["12 часов", "1 час", "2 часа", "3 часа", "4 часа", "5 часов", "6 часов", "7 часов", "8 часов", "9 часов", "10 часов", "11 часов"]
const MEN := {"commander": "командир", "gunner": "наводчик", "loader": "заряжающий", "driver": "мехвод", "radio": "радист"}


## In a T-34-85 the man by the driver has the bow gun only: the radio is the commander's.
func man(role: String) -> String:
	return "пулемётчик" if role == "radio" and own.id == "t34" else String(MEN.get(role, role))


func setup(w: World, seed_n := 0, many := 1, id := "tiger", rounds := {}) -> Battle:
	world = w
	effects = Effects.new().setup(w)
	add_child(effects)
	sound = Sound.new()
	add_child(sound)
	add_child(voices)
	var rng := RandomNumberGenerator.new()
	if seed_n: rng.seed = seed_n
	else: rng.randomize()
	var pair: Array = PLACES[rng.randi() % PLACES.size()]
	if rng.randf() < 0.5: pair = [pair[1], pair[0]]
	var a := _clear_spot(pair[0])
	var b := _clear_spot(pair[1])
	own = _tank(id, a, b, rng.randi())
	own.stow(rounds)
	_taken = [a, b]
	own_view = _dress(own)
	own.team = 0
	var across := (b - a).normalized().orthogonal()
	for i in many:
		# they come on in a line, some sixty metres apart, the first in the middle
		var spot := b
		if i > 0:
			spot = _clear_spot(b + across * 60.0 * ceilf(i * 0.5) * (1.0 if i % 2 else -1.0) + (b - a).normalized() * rng.randf_range(0.0, 35.0))
			_taken.append(spot)
		var t := _tank("t34" if id == "tiger" else "tiger", spot, a, rng.randi())
		_dress(t)
		t.team = 1
		foes.append(t)
	foe = foes[0]
	shells.ground = w.ground
	shells.scenery = w.scenery
	shells.tanks = [own] + foes
	shells.ears = own
	shells.impact.connect(_on_impact)
	shells.passed.connect(func(p: Vector3, miss: float) -> void: sound.play("whiz", p, 4.0 - miss * 0.4, 1.0, 200.0, false))
	for t: Tank in shells.tanks:
		var v: Node3D = views[t]
		var gauge: float = v.TRACK[0]
		running.append({"tank": t, "motor": sound.motor(v, t.id), "smoke": effects.engine_smoke(v.frames.hull, v.EXHAUST, v.BLOW, t.id == "t34"),
			"dust": [effects.track_dust(v, Vector3(gauge, 0.25, -2.6)), effects.track_dust(v, Vector3(-gauge, 0.25, -2.6))], "gauge": gauge, "wide": v.TRACK[1]})
	for q: Array in own_view.VENTS: _vents.append(effects.vent(own_view.frames.turret, q[1], q[2]))
	own.breech_open.connect(func() -> void: effects.breech_smoke(own_view.frames.gun, own_view.BREECH))
	if own.loader != null: own.loader.did.connect(_on_loader)
	effects.warm(own_view)
	Replay.warm()
	effects.warm(views[foe])
	player = Player.new().setup(own, own_view, self)
	indoor = Indoor.new().setup(player.cam)
	add_child(player)
	for t: Tank in foes:
		bots.append(Bot.new(t, [own], self))
		bots[-1].place = bots.size() - 1
	crew = Crew.new(own, foes, self)
	return self


func _dress(t: Tank) -> Node3D:
	var v: Node3D = TigerView.new().setup(t) if t.id == "tiger" else T34View.new().setup(t)
	t.add_child(v)
	views[t] = v
	return v


func _tank(id: String, at: Vector2, to: Vector2, seed_n: int) -> Tank:
	var t := Tank.new().setup(id, world.ground, seed_n)
	add_child(t)
	t.place(at.x, at.y, atan2(to.x - at.x, to.y - at.y))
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
	return t


func _clear_spot(near: Vector2) -> Vector2:
	for i in 220:
		var r := sqrt(float(i)) * 6.0
		var p := near + Vector2(cos(i * 2.4), sin(i * 2.4)) * r
		if maxf(absf(p.x), absf(p.y)) > 390.0: continue
		if world.ground.normal(p.x, p.y, 3.0).y < 0.985: continue
		if _taken.any(func(o: Vector2) -> bool: return o.distance_to(p) < 22.0): continue
		var y := world.ground.height(p.x, p.y)
		var free_ := true
		for k in 6:
			var d := Vector3(cos(k * PI / 3.0), 0, sin(k * PI / 3.0)) * 13.0
			var a := Vector3(p.x, y + 1.0, p.y)
			if not world.scenery.wall_hit(a, a + d).is_empty() or not world.scenery.tree_hit(a, a + d).is_empty() or world.hedge_at(a + d) or world.hedge_at(a + d * 0.5): free_ = false
		if free_: return p
	return near


# ---- what can be seen and shot

func sees(a: Vector3, b: Vector3) -> bool:
	var d := b - a
	var far := d.length()
	var n := d / far
	if world.ground.look(a, n, far) < far - 1.0: return false
	if world.scenery.blocked(a, b): return false
	for s: Array in _smokes:
		if Geometry3D.get_closest_point_to_segment(s[0], a, b).distance_to(s[0]) < 9.0: return false
	return world.hedged(a, b) < 1.2 and world.leaves(a, b) < 3.0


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
	for k: float in [0.0, 0.3, -0.3, 0.6, -0.6, 0.95, -0.95, 1.35, -1.35, 1.8, -1.8]:
		var y := yaw + k * side
		var d := Vector3(sin(y), 0, cos(y))
		var s := Vector3(d.z, 0, -d.x) * 1.9
		var ok := true
		for o: float in [-1.0, 0.0, 1.0]:
			var a := t.position + s * o + Vector3.UP * 1.0
			var b := a + d * 24.0
			b.y = world.ground.height(b.x, b.z) + 1.0
			if not world.scenery.wall_hit(a, b).is_empty() or not world.scenery.tree_hit(a, b).is_empty(): ok = false
		for o_: Tank in shells.tanks:
			# round his own, and round what burns
			if o_ == t or o_.team != t.team and o_.alive(): continue
			var near := Geometry3D.get_closest_point_to_segment(o_.position, t.position + d * 4.0, t.position + d * 22.0).distance_to(o_.position)
			if near < 5.5 and near < t.position.distance_to(o_.position) - 1.0: ok = false
		var p := t.position + d * 13.0
		if world.ground.normal(p.x, p.z, 2.0).y < 0.88: ok = false
		if absf(p.x) > 405.0 or absf(p.z) > 405.0: ok = false
		if ok: return y
	return yaw + PI * side * 0.7


func clear_behind(t: Tank) -> bool:
	var a := t.position + Vector3.UP
	return world.scenery.wall_hit(a, a - t.basis.z * 12.0).is_empty()


# ---- the rest of our crew

## What is said is written on the screen and spoken over the intercom.
func tell(text: String, tone: String, keys: Array = [], weight := -1) -> void:
	said.emit(text, tone)
	voices.say(keys, weight)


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


## The bearing of a place as the crew calls it: the hull is the clock face, its bow twelve.
func hour(at: Vector3) -> int:
	var d := at - own.position
	return posmod(roundi(-wrapf(atan2(d.x, d.z) - own.heading(), -PI, PI) / (PI / 6.0)), 12)


## What the men do whose seats the player has not taken.
func _mates(dt: float) -> void:
	if over or not own.alive(): return
	var seat := player.seat
	var v := own.vitals
	_fire_order = maxf(0.0, _fire_order - dt)
	# the commander looks out unless the player does; buttoned up he sees half as well
	crew.watch(dt, 1.0 if v.staffed("commander") else 0.35)
	var commands := seat == Player.Seat.COMMANDER and not player.away and player.able()      # who looks on from outside has left it to his men
	if not commands and v.staffed("commander"):
		for f: Tank in foes: _call_out(f)
	# the player loads: the commander names the round once the breech is empty
	if own.loader != null and own.loader.by_hand and own.loader.chamber == "" and own.loader.hands == "":
		if not _called_for and own.loader.spent > 0.7:
			_called_for = true
			var kind := "HE"
			for k: String in Spec.rounds(own.id): if k != "HE" and int(own.ammo[k]) > 0 and kind == "HE": kind = k
			tell("Командир: %s!" % Spec.ROUNDS[kind], "warn", ["want_" + spoken(kind)])
	else: _called_for = false
	crew.choose(player.shown if commands else Vector3.INF)
	if seat == Player.Seat.GUNNER and not player.away and player.able(): return
	# the gunner lays on what he is shown; he fires on the commander's word
	var o := own.orders
	o.fire = false
	if not v.staffed("gunner"): return
	var shown: Vector3 = player.shown
	var on_him := crew.knows()
	if commands:
		on_him = on_him and shown != Vector3.INF and _off(shown, crew.foe.position) < 0.2
	if on_him:
		var ready := crew.lay(dt)
		if ready and (not commands or _fire_order > 0.0):
			o.fire = true
			_fire_order = 0.0
		if crew.masked > 2.0 and clock - _masked > 12.0:
			_masked = clock
			tell("Наводчик: орудием не достаю, смени место", "warn", ["masked"])
	elif shown != Vector3.INF and commands: crew.point(shown)
	else: o.hold_gun = true
	# the Tigerfibel's own advice: a turret that slow is helped with the hull
	var far := own.to_go()
	if absf(far) > 0.7 and v.ok.traverse and clock - _slow > 20.0:
		_slow = clock
		tell("Наводчик: башне идти ещё %d с. Доверни корпус %s!" % [roundi(absf(far) / maxf(0.02, own.traverse_top())), "влево" if far > 0.0 else "вправо"], "warn", [])


## The commander calls out whom he has picked out, and again when that one has gone round.
func _call_out(f: Tank) -> void:
	var s: Crew.Sight = crew.sights[f]
	if s.known():
		var h := hour(f.position)
		var new_ := not _told.has(f)
		if not new_:
			var was: int = _told[f][1]
			if f != crew.foe or clock - float(_told[f][0]) <= 14.0 or mini(posmod(h - was, 12), posmod(was - h, 12)) < 2: return
		elif clock - _spoke < 2.5: return
		var far := crew.called(f)
		var one := "Цель" if not new_ else "Танк" if _told.is_empty() else "Ещё танк"
		tell("%s! На %s, метров %d" % [one, HOURS[h], far], "warn", ["tank" if new_ else "target", "h%d" % (h if h > 0 else 12), "d%d" % clampi(roundi(far / 100.0), 1, 10)])
		_told[f] = [clock, h]
		_spoke = clock
	elif _told.has(f) and s.noticed <= 0.0:
		_told.erase(f)
		if f.alive(): tell("Потерял его из виду", "plain", ["lost"])


func _off(a: Vector3, b: Vector3) -> float:
	var p := a - own.position
	var q := b - own.position
	return absf(wrapf(atan2(p.x, p.z) - atan2(q.x, q.z), -PI, PI))


## The commander shows the gunner where to lay.
func show_place(at: Vector3) -> void:
	var h := hour(at)
	tell("Наводчик, на %s!" % HOURS[h], "plain", ["gunner", "h%d" % (h if h > 0 else 12)])


func order_fire() -> void:
	if _fire_order <= 0.0: tell("Огонь!", "plain", ["fire"])
	_fire_order = 8.0


# ---- the step

func _physics_process(dt: float) -> void:
	clock += dt
	if not _after.is_empty(): _tell_rest()          # those of tanks we do not see
	if manned:
		player.command()
		_mates(dt)
	if not over: for b: Bot in bots: b.step(dt)
	for t: Tank in shells.tanks: _brush(t, dt)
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
			effects.bullet(b.at, b.n, b.tank != null)
			if b.tank:
				var before: int = b.tank.marks.size()
				b.tank.scuff(b.hit, 7.9)
				if b.tank.marks.size() > before or before >= 96: effects.mark(_view(b.tank), b.tank.marks[-1])
				if randf() < 0.4: sound.play("clang", b.at, -16.0, 1.7, 200.0)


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
	if v > 0.2 and world.crush(t.transform, half, signf(t.speed)) > 0 and clock - _rustled > 0.35:
		_rustled = clock
		sound.play("branch", t.position + t.basis.z * half.y * signf(t.speed), 2.0 + 4.0 * minf(1.0, v / 6.0), 0.95, 250.0, false)


func eye() -> Vector3:
	return (watcher if watcher != null else player.cam).global_position


## What has to follow the eye, whether time goes on or not: the grass, and which side of the
## armour is drawn.
func look_round() -> void:
	var at := eye()
	world.follow(at)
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
	for t: Tank in foes: if t.position.distance_squared_to(at) < near.position.distance_squared_to(at): near = t
	World.stand([own_view, views[near]].map(func(v: Node3D) -> Array: return [v.frames, v.BOX_HULL, v.BOX_TURRET]))


## A free camera may go through the armour of the others as well and see their men's needles at work.
func _visit(at: Vector3) -> void:
	var in_: Node3D = null
	if watcher != null and not own_view.holds(at) and not own_view.room(at):
		for t: Tank in foes: if t.position.distance_squared_to(at) < 25.0 and (views[t].holds(at) or views[t].room(at)): in_ = views[t]
	if in_ != _visited:
		if _visited != null: _visited.set_inside(false)
		if in_ != null: in_.set_inside(true)
		_visited = in_
	if in_ != null: in_.light_inside(1.0, minf(1.0, in_.tank.hatches.count() * 0.7), in_.tank.fumes.haze)


## The same while time stands still: nothing moves but the eye.
func hold_still() -> void:
	effects.tracers(shells.live, _ahead)
	look_round()
	indoor.step(0.0, _inside_was == 2, own, own_view)      # the eye may have gone out through the armour


## The tank is lost, there is no seat to go back to: from now on he looks at it from outside.
func go_out() -> void:
	if onlooker != null: return
	onlooker = Onlooker.new().setup(own, -own.global_basis.x)
	add_child(onlooker)
	if watcher == null: watch_from(null)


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
		var road: bool = t.ground.surface(t.position.x, t.position.z) == Spec.SURFACES.dirt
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
	shells.fire(r)
	effects.shot(r.pos, r.bore, r.shell.caliber, t == own)
	effects.barrel_smoke(_view(t).frames.recoil, Spec.v3(t.spec.at.muzzle), r.shell.caliber / 88.0)
	var near := t == own
	sound.play("cannon_near" if near or r.pos.distance_to(sound.ears) < 160.0 else "cannon_far", r.pos, 10.0 if near else 8.0, 1.0 if near else 1.08, 3000.0)
	if near: tally.shots += 1


func _on_bullet(b: Dictionary) -> void:
	# it falls on its way like any other: a chain of short straight pieces, a tenth of a second each
	var a: Vector3 = b.pos
	var v := (b.dir as Vector3) * float(b.speed)
	var at := a
	var n := Vector3.UP
	var hit := {}
	var who: Tank = null
	var met := false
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
			met = true
		for t: Tank in shells.tanks:
			if t == b.shooter: continue
			var h := t.struck(from, at)
			if h.is_empty(): continue
			hit = h
			who = t
			at = h.point
			n = h.normal
			met = true
		if met: break
	var d := a.distance_to(at)
	effects.mg_shot(a, b.dir)
	effects.streak(a, at, b.speed)
	sound.play("mg", a, -6.0, 1.0, 900.0)
	if met: _bullets.append({"t": d / float(b.speed), "at": at, "n": n, "tank": who, "hit": hit})


func _on_impact(kind: String, info: Dictionary) -> void:
	if kind == "blast":
		if info.result.result in ["pen", "kill"]: _film("blast", info)
		if info.target == own and info.result.result != "none": _tell(own, "blast", info.result)
		return
	effects.impact(kind, info)
	var at: Vector3 = info.point
	var s: Dictionary = info.shell
	for c: Crew in crews:
		if c.me == s.shooter and c.seen and (kind == "tank" or kind in ["ground", "wall"] and s.bounces == 0): c.fell(kind == "tank")
	if s.shooter == own and kind in ["ground", "wall"] and s.bounces == 0: _fall(at)
	if kind == "ground" or kind == "wall":
		sound.play("explosion" if s.kind == "HE" else "bomb", at, 4.0 if s.kind == "HE" else -8.0, 1.0 if s.kind == "HE" else 1.5, 1800.0)
		if s.kind == "HE":
			world.scenery.blast(at, 5.0, 60.0)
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
		tally.hits += 1
		if r == "pen" or r == "kill": tally.pens += 1
		for b: Bot in bots: if b.me == t: b.struck(r)
	_tell(t, r, info.result)
	if r == "pen": t.vitals.pierced()


## Put by what a round did. Only the last one that told on a tank is kept.
func _film(via: String, info: Dictionary, hole: Breach = null) -> void:
	var t: Tank = info.target
	var s: Dictionary = info.shell
	reel = reel.filter(func(f: Dictionary) -> bool: return f.target != t or is_same(f, _his_film))
	var path: PackedVector3Array = s.path.duplicate()
	path.append(info.point)
	reel.append({"target": t, "film": t.vitals.film, "path": path, "dir": info.get("dir", s.vel.normalized()), "normal": info.get("normal", Vector3.UP), "via": via, "hole": hole,
		"hit": info.get("hit", {}), "caliber": float(s.shell.caliber), "speed": s.vel.length(), "time": Shells.LIFE - float(s.life), "why": t.vitals.why, "shooter": s.shooter})


## Why the turret does not go on.
static func blocked(by: String) -> String:
	if by == "deck_hatch": return "Ствол упёрся в открытую крышку моторного отделения"
	if by.begins_with("lid"): return "Ствол упёрся в открытый люк %s: закрой люк" % OWNER[by]
	return "Башня стоит: %s высунулся из люка" % MEN[by]


## Where our round came down beside the enemy, for whoever is laying.
func _fall(at: Vector3) -> void:
	if over: return
	var foe_: Tank
	var least := 0.12
	for f: Tank in foes:
		var a := _off(at, f.position)
		if f.alive() and crew.sights[f].seen and a < least:
			least = a
			foe_ = f
	if foe_ == null: return
	var to := foe_.position - own.position
	var far := Vector2(to.x, to.z).length()
	var n := Vector3(to.x, 0, to.z) / far
	var d := at - foe_.position
	var along := d.dot(n)
	var aside := d.dot(Vector3(n.z, 0, -n.x))       # to the left, as he looks
	var words: PackedStringArray = []
	var keys: Array = []
	if absf(along) > 6.0:
		words.append("недолёт" if along < 0.0 else "перелёт")
		keys.append("short" if along < 0.0 else "over")
	if absf(aside) * far / maxf(20.0, far + along) > 2.5:
		words.append("левее" if aside > 0.0 else "правее")
		keys.append("left" if aside > 0.0 else "right")
	if words.is_empty():
		words.append("рядом")
		keys.append("close")
	var text := ", ".join(words)
	tell(first_up(text), "plain", keys)


func _tell(t: Tank, r: String, res: Dictionary) -> void:
	if t != own:
		# from here one sees a flash and the round flying off, not what it did inside
		if not crew.sights[t].seen: return
		tell("Рикошет!" if r == "ricochet" else "Попадание!", "plain", ["bounced" if r == "ricochet" else "hit"])
		_tell_rest()
		return
	var keys: Array = [{"ricochet": "us_bounced", "nonpen": "us_held", "blast": "us_held"}.get(r, "us_pierced")]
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
		else: hurt_.append("%s: %s" % [man(role), v.ails(role)])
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


func _on_event(kind: String, data: Dictionary, t: Tank) -> void:
	if kind in ["killed", "down", "broke", "fire", "cooks", "burst", "fled", "dazed", "burnt"] and not t.vitals.film.is_empty() and not t.vitals.film.has("after"):
		_after.append([kind, data, t])       # the round comes first, then what it did
		return
	match kind:
		"fled":           # comes with "destroyed", once it is known who got out
			if t == own and Player.ROLES[player.seat] in data.dead:
				_his = Player.ROLES[player.seat]
				player.killed()
			_dies(t, data)
		"fire":
			pyre(t)
			if t != own and crew.sights[t].seen: tell("Горит!", "good", ["burns"])
		"caught": pyre(t)
		"cooks":
			pyre(t).force(0.75)
			sound.play("powder", t.position, 8.0, 1.0, 900.0)
			if t == own: said.emit("В танке рвутся снаряды", "bad")
			elif crew.sights[t].seen: said.emit("У него рвутся снаряды!", "good")
		"crackle": sound.play("crack", t.position + Vector3.UP * 1.5, -4.0, randf_range(0.9, 1.1), 400.0)
		"pop":
			pyre(t).pop()
			sound.play("cook", t.position, 4.0, randf_range(0.85, 1.15), 1500.0)
		"burst":
			if t == own:
				if player.dead < 0.0: go_out()
				else: player.shock.boom()
			pyre(t).burst(data.how)
			sound.play("blast" if t.position.distance_to(sound.ears) < 350.0 else "blast_far", t.position, 8.0, 1.0, 5000.0)
			for near: Tank in shells.tanks: if near != t and near.position.distance_to(t.position) < 25.0: near.add_shake(1.6)
			if t != own and crew.sights[t].seen: said.emit("Боекомплект взорвался!", "good")
	if t != own: return
	match kind:
		"in_the_way":
			if data.gun != "" and not (data.shut and data.gun == data.lid): tell(blocked(data.gun), "warn", ["blocked"])
			else: said.emit("Люк %s не %s: мешает ствол. Отведи башню" % [OWNER.get(data.lid, ""), "закрывается" if data.shut else "открывается"], "warn")
		"loaded":
			if not over: tell("%s готов!" % first_up(Spec.ROUNDS[data.shell]), "plain", [spoken(data.shell)])
		"hot": tell("Вода выше %d°: мотор перегрет. Встань и дай ему остыть" % int(t.spec.engine.hot), "bad", [])
		"cool": tell("Мотор остыл", "good", [])
		"lost": _lost(data.losses)
		"started": said.emit("Мотор снова работает", "good")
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
				# his ears are dead for the first moment: the others are heard calling out after it
				get_tree().create_timer(2.6, false).timeout.connect(func() -> void: voices.say(["no_" + String(data.role)], -1))
			else: tell(("Убит %s" if kind == "killed" else "Тяжело ранен %s, работать не может") % man(data.role), "bad", ["no_" + String(data.role)])
		"swap": tell("%s пересаживается на место: %s" % [first_up(man(data.from)), man(data.to)], "plain", ["swap"])
		"swap_done":
			tell("%s на месте" % first_up(man(data.to)), "good", [])
			if data.from == Player.ROLES[player.seat]: player.arrive(Player.ROLES.find(data.to) as Player.Seat)
		"healed":
			if data.lies: said.emit("Раненого перевязали, кровь остановлена. Работать он не сможет", "good")
			else: tell("%s: перевязан и снова работает" % first_up(man(data.role)), "good", ["back"])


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
	pyre(t)
	var dead := t == own and player.dead >= 0.0
	var at := _reel_of(t)
	if at >= 0: reel[at].why = t.vitals.why
	if over:                                      # it was decided before
		if t != own: return
		tell("Экипаж покидает машину" if t.vitals.living() > 0 else "Экипаж погиб", "bad", [])
		if not dead: get_tree().create_timer(3.0, false).timeout.connect(go_out)
		return
	get_tree().create_timer(1.5, false).timeout.connect(func() -> void:
		var i := _reel_of(t)
		if i < 0: return
		reel[i].why = t.vitals.why
		if not dead: filmed.emit(i))
	var left := foes.filter(func(f: Tank) -> bool: return f.alive()).size()
	if t != own and left > 0:
		# the smoke of a burning tank stands over the trees for all to see
		if crew.sights[t].seen: tell(("Готов! " if not blown else "Горит боеукладка! ") + "Осталось %d" % left, "good")
		else: said.emit("Подбит %s. Осталось %d" % [views[t].NAME, left], "good")
		return
	over = true
	won = t != own
	if not won:
		tell("Экипаж покидает машину" if t.vitals.living() > 0 else "Экипаж погиб", "bad")
		if t.vitals.living() > 0 and not (data.dead + data.lay as Array).is_empty(): said.emit("Не успели выбраться: %s" % ", ".join(PackedStringArray((data.dead as Array).map(func(r: String) -> String: return man(r)) + (data.lay as Array).map(func(_r: String) -> String: return "раненый товарищ"))), "bad")
	if won and crew.sights[t].seen: tell(("Готов!" if not blown else "Горит боеукладка!") + (" Экипаж бросает машину" if t.vitals.living() > 0 else ""), "good")
	if dead: return                               # the rest when it has been dark long enough: passed()
	if not won: get_tree().create_timer(3.0, false).timeout.connect(go_out)
	get_tree().create_timer(3.2, false).timeout.connect(func() -> void: ended.emit(won))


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
		if not won: get_tree().create_timer(0.4, false).timeout.connect(func() -> void: ended.emit(false))
	elif _his_film.is_empty(): i = -1             # he died of the fire or of older wounds
	if not _his_film.is_empty():
		i = -1
		for k in reel.size(): if is_same(reel[k], _his_film): i = k
	_his_film = {}
	if i >= 0: mourned.emit(i)
