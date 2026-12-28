class_name Battle extends Node3D
## One fight: Tiger 131 against a T-34-85 on the Bocage map. It tells the player only what
## a crew could see, hear or feel; what happened inside the enemy he has to guess.

signal said(text: String, tone: String)
signal ended(won: bool)

var world: World
var effects: Effects
var sound: Sound
var shells := Shells.new()
var tiger: Tank
var foe: Tank
var tiger_view: TigerView
var foe_view: T34View
var player: Player
var bot: Bot
var crew: Crew              ## the men of the Tiger whose seats are empty
var manned := true          ## a person is at the keys; the tests take the chair away
var over := false
var won := false
var clock := 0.0
var tally := {"shots": 0, "hits": 0, "pens": 0, "taken": 0}
var fires := {}
var running: Array = []     ## per tank: dust, exhaust, motor
var _step_at := {}
var _vents: Array = []
var indoor: Indoor
var _smokes: Array = []     ## [point, seconds left]
var _bullets: Array = []
var _inside_was := 0        ## 2: behind the armour, 1: head out of a hatch
var crews: Array = []       ## every Crew at work, each correcting by the fall of its own rounds
var _masked := -100.0
var _told := -100.0         ## when the commander last called the enemy out
var _told_hour := 0
var _had := false
var _fire_order := 0.0      ## s an order to fire stands
var voices := Voices.new()
var _lids := {}             ## how each lid stood a frame ago
var _called_for := false    ## the commander has named the round he wants
var _rustled := -10.0

const PLACES := [[Vector2(-300, -20), Vector2(300, 30)], [Vector2(-250, 170), Vector2(290, -160)], [Vector2(-60, -300), Vector2(120, 290)], [Vector2(-320, 90), Vector2(250, 150)]]
const PARTS := {
	"engine": "двигатель", "transmission": "трансмиссия", "radiator": "радиатор", "breech": "затвор", "barrel": "ствол", "traverse": "поворот башни",
	"elevation": "наводка вверх-вниз", "tracks": "гусеница", "ammoRack": "боеукладка",
}
const OWNER := {"lid_driver": "мехвода", "lid_radio": "радиста", "loader_lid": "заряжающего", "cupola_lid": "командира", "deck_hatch": "моторного отделения"}
const HOURS := ["12 часов", "1 час", "2 часа", "3 часа", "4 часа", "5 часов", "6 часов", "7 часов", "8 часов", "9 часов", "10 часов", "11 часов"]
const MEN := {"commander": "командир", "gunner": "наводчик", "loader": "заряжающий", "driver": "мехвод", "radio": "радист"}


func setup(w: World, seed_n := 0) -> Battle:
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
	tiger = _tank("tiger", a, b)
	foe = _tank("t34", b, a)
	tiger_view = TigerView.new().setup(tiger)
	tiger.add_child(tiger_view)
	foe_view = T34View.new().setup(foe)
	foe.add_child(foe_view)
	tiger.team = 0
	foe.team = 1
	shells.ground = w.ground
	shells.scenery = w.scenery
	shells.tanks = [tiger, foe]
	shells.ears = tiger
	shells.impact.connect(_on_impact)
	shells.passed.connect(func(p: Vector3, miss: float) -> void: sound.play("whiz", p, 4.0 - miss * 0.4, 1.0, 200.0, false))
	for t: Tank in [tiger, foe]:
		var v: Node3D = tiger_view if t == tiger else foe_view
		var gauge := 1.4 if t == tiger else 1.25
		running.append({"tank": t, "motor": sound.motor(v, "tiger" if t == tiger else "t34"), "smoke": effects.engine_smoke(v.frames.hull, TigerView.EXHAUST if t == tiger else T34View.EXHAUST, Vector3(0, 1, -0.25) if t == tiger else Vector3(0, -0.15, -1), t != tiger),
			"dust": [effects.track_dust(v, Vector3(gauge, 0.25, -2.6)), effects.track_dust(v, Vector3(-gauge, 0.25, -2.6))], "gauge": gauge, "wide": 0.72 if t == tiger else 0.5})
	_vents = [effects.vent(tiger_view.frames.turret, Vector3(-0.55, 0.96, -0.76), 0.10), effects.vent(tiger_view.frames.turret, Vector3(0.545, 1.12, -0.39), 0.16), effects.vent(tiger_view.frames.turret, Vector3(-0.65, 0.94, 0.33), 0.18)]
	tiger.breech_open.connect(func() -> void: effects.breech_smoke(tiger_view.frames.gun, Vector3(0, 0, -1.2)))
	if tiger.loader != null: tiger.loader.did.connect(_on_loader)
	effects.warm(tiger_view)
	effects.warm(foe_view)
	player = Player.new().setup(tiger, tiger_view, self)
	indoor = Indoor.new().setup(player.cam)
	add_child(player)
	bot = Bot.new(foe, tiger, self)
	crew = Crew.new(tiger, foe, self)
	return self


func _tank(id: String, at: Vector2, to: Vector2) -> Tank:
	var t := Tank.new().setup(id, world.ground, 0)
	add_child(t)
	t.place(at.x, at.y, atan2(to.x - at.x, to.y - at.y))
	t.fired.connect(_on_fired.bind(t))
	t.mg_fired.connect(_on_bullet)
	t.smoke_laid.connect(func(p: Vector3, _d: Vector3) -> void:
		effects.smoke_screen(t.turret_transform(), p)
		if t == tiger: voices.say(["smoke"])
		get_tree().create_timer(3.0).timeout.connect(func() -> void: _smokes.append([p, 18.0])))
	t.event.connect(_on_event.bind(t))
	return t


func _clear_spot(near: Vector2) -> Vector2:
	for i in 220:
		var r := sqrt(float(i)) * 6.0
		var p := near + Vector2(cos(i * 2.4), sin(i * 2.4)) * r
		if maxf(absf(p.x), absf(p.y)) > 390.0: continue
		if world.ground.normal(p.x, p.y, 3.0).y < 0.985: continue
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
	# and where the bore points now, while the round still flies flat
	var bore := t.gun_transform().basis.z
	var flat := minf(far - 4.0, 250.0)
	return flat < 5.0 or world.ground.look(a, bore, flat) >= flat


## What lies under a look: metres to it, and whether it is the enemy.
func under(eye: Vector3, d: Vector3, skip: float, own: Tank) -> Dictionary:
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
		if t == own: continue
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
		var p := t.position + d * 13.0
		if world.ground.normal(p.x, p.z, 2.0).y < 0.88: ok = false
		if absf(p.x) > 405.0 or absf(p.z) > 405.0: ok = false
		if ok: return y
	return yaw + PI * side * 0.7


func clear_behind(t: Tank) -> bool:
	var a := t.position + Vector3.UP
	return world.scenery.wall_hit(a, a - t.basis.z * 12.0).is_empty()


# ---- the rest of the Tiger's crew

## What is said is written on the screen and spoken over the intercom.
func tell(text: String, tone: String, keys: Array = [], weight := -1) -> void:
	said.emit(text, tone)
	voices.say(keys, weight)


## The loader at his work, heard where it happens. Places come in the hull's own frame.
func _on_loader(what: String, at: Vector3) -> void:
	var on: Node3D = tiger_view.nodes.hull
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


## The bearing of a place as the crew calls it: the hull is the clock face, its bow twelve.
func hour(at: Vector3) -> int:
	var d := at - tiger.position
	return posmod(roundi(-wrapf(atan2(d.x, d.z) - tiger.heading(), -PI, PI) / (PI / 6.0)), 12)


## What the men do whose seats the player has not taken.
func _mates(dt: float) -> void:
	if over or not tiger.alive(): return
	var seat := player.seat
	var v := tiger.vitals
	_fire_order = maxf(0.0, _fire_order - dt)
	# the commander looks out unless the player does; buttoned up he sees half as well
	crew.watch(dt, 1.0 if v.staffed("commander") else 0.35)
	var commands := seat == Player.Seat.COMMANDER
	if not commands and v.staffed("commander"):
		if crew.knows():
			var h := hour(foe.position)
			var turned := mini(posmod(h - _told_hour, 12), posmod(_told_hour - h, 12))
			if not _had or clock - _told > 14.0 and turned >= 2:
				var far := crew.called()
				tell("%s! На %s, метров %d" % ["Танк" if not _had else "Цель", HOURS[h], far], "warn", ["target" if _had else "tank", "h%d" % (h if h > 0 else 12), "d%d" % clampi(roundi(far / 100.0), 1, 10)])
				_told = clock
				_told_hour = h
			_had = true
		elif _had and crew.noticed <= 0.0:
			_had = false
			tell("Потерял его из виду", "plain", ["lost"])
	# the player loads: the commander names the round once the breech is empty
	if tiger.loader != null and tiger.loader.by_hand and tiger.loader.chamber == "" and tiger.loader.hands == "":
		if not _called_for and tiger.loader.spent > 0.7:
			_called_for = true
			var kind := "AP" if int(tiger.ammo.AP) > 0 else "APCR" if int(tiger.ammo.APCR) > 0 else "HE"
			tell("Командир: %s!" % {"AP": "бронебойный", "HE": "осколочный", "APCR": "подкалиберный"}[kind], "warn", ["want_" + kind.to_lower()])
	else: _called_for = false
	if seat == Player.Seat.GUNNER: return
	# the gunner lays on what he is shown; he fires on the commander's word
	var o := tiger.orders
	o.fire = false
	if not v.staffed("gunner"): return
	var shown: Vector3 = player.shown
	var on_him := crew.knows()
	if commands:
		on_him = on_him and shown != Vector3.INF and _off(shown, foe.position) < 0.2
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


func _off(a: Vector3, b: Vector3) -> float:
	var p := a - tiger.position
	var q := b - tiger.position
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
	if manned:
		player.command()
		_mates(dt)
	if bot and not over: bot.step(dt)
	for t: Tank in [tiger, foe]: _brush(t, dt)
	shells.listener = player.cam.global_position
	shells.step(dt)
	for i in range(_smokes.size() - 1, -1, -1):
		_smokes[i][1] -= dt
		if _smokes[i][1] <= 0.0: _smokes.remove_at(i)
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
	return tiger_view if t == tiger else foe_view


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


func _process(dt: float) -> void:
	var f := Engine.get_physics_interpolation_fraction() - 1.0
	effects.tracers(shells.live, f / Engine.physics_ticks_per_second)
	var eye := player.cam.global_position
	sound.ears = eye
	world.follow(eye)
	var in_ := player.inside()
	var how := 2 if in_ else 1 if player.head_out() else 0
	if how != _inside_was:
		_inside_was = how
		if how == 1: tiger_view.open_up(true)
		else: tiger_view.set_inside(in_)
	sound.muffle(in_ or player.sight)
	sound.hum(tiger_view.frames.turret, tiger.turret_vel if tiger.alive() else 0.0)
	for l: String in tiger.hatches.k:
		var k: float = tiger.hatches.k[l]
		if _lids.has(l) and _lids[l] != k and (k <= 0.0 or k >= 1.0):
			sound.near("hatch", tiger_view.frames.hull, tiger_view.frames.hull.to_local(tiger_view.frames.turret.global_position) if l in ["cupola_lid", "loader_lid"] else Hatches.PLATES[l].mid if Hatches.PLATES.has(l) else Vector3(0, 1.8, 0), -3.0 if k <= 0.0 else -8.0)
		_lids[l] = k
	if how: tiger_view.light_inside(1.0, minf(1.0, tiger.hatches.count() * 0.7), 0.0 if in_ else tiger.fumes.haze)
	indoor.step(dt, in_, tiger, tiger_view)
	World.stand([[tiger_view.frames, TigerView.BOX_HULL, TigerView.BOX_TURRET], [foe_view.frames, T34View.BOX_HULL, T34View.BOX_TURRET]])
	var fume := tiger.fumes.haze + tiger.fumes.plume
	for i in 3:
		var open_ := 1.0 if i == 0 and tiger.fumes.fan else float(tiger.hatches.k["cupola_lid" if i == 1 else "loader_lid"]) if i > 0 else 0.0
		_vents[i].emitting = fume * open_ > 0.03
		_vents[i].amount_ratio = clampf(fume * open_ * 1.6, 0.05, 1.0)
	for r: Dictionary in running:
		var t: Tank = r.tank
		var alive := t.alive()
		var v := absf(t.speed)
		sound.drive(r.motor, t.revs, absf(t.orders.throttle), t.speed, alive and t.vitals.ok.engine)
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
	effects.shot(r.pos, r.bore, r.shell.caliber, t == tiger)
	effects.barrel_smoke(_view(t).frames.recoil, Spec.v3(t.spec.at.muzzle), r.shell.caliber / 88.0)
	var near := t == tiger
	sound.play("cannon_near" if near or r.pos.distance_to(sound.ears) < 160.0 else "cannon_far", r.pos, 10.0 if near else 8.0, 1.0 if near else 1.08, 3000.0)
	if near: tally.shots += 1


func _on_bullet(b: Dictionary) -> void:
	var a: Vector3 = b.pos
	var far := 900.0
	var g := world.ground.look(a, b.dir, far)
	var at: Vector3 = a + (b.dir as Vector3) * minf(g, far)
	var n := Vector3.UP
	var w := world.scenery.wall_hit(a, at)
	if not w.is_empty():
		at = w.point
		n = w.normal
	var hit := {}
	var who: Tank = null
	for t: Tank in shells.tanks:
		if t == b.shooter: continue
		var h := t.struck(a, at)
		if h.is_empty(): continue
		hit = h
		who = t
		at = h.point
		n = h.normal
	var d := a.distance_to(at)
	effects.mg_shot(a, b.dir)
	effects.streak(a, at, b.speed)
	sound.play("mg", a, -6.0, 1.0, 900.0)
	if g < INF or not w.is_empty() or who: _bullets.append({"t": d / float(b.speed), "at": at, "n": n, "tank": who, "hit": hit})


func _on_impact(kind: String, info: Dictionary) -> void:
	if kind == "blast": return
	effects.impact(kind, info)
	var at: Vector3 = info.point
	var s: Dictionary = info.shell
	for c: Crew in crews:
		if c.me == s.shooter and c.seen and (kind == "tank" or kind in ["ground", "wall"] and s.bounces == 0): c.fell(kind == "tank")
	if s.shooter == tiger and kind in ["ground", "wall"] and s.bounces == 0: _fall(at)
	if kind == "ground" or kind == "wall":
		sound.play("explosion" if s.kind == "HE" else "bomb", at, 4.0 if s.kind == "HE" else -8.0, 1.0 if s.kind == "HE" else 1.5, 1800.0)
		if s.kind == "HE": world.scenery.blast(at, 5.0, 60.0)
		return
	if kind != "tank": return
	var t: Tank = info.target
	var r: String = info.result.result
	sound.play({"ricochet": "ricochet", "nonpen": "clang"}.get(r, "pen"), at, 8.0, 1.0, 1500.0)
	if not t.marks.is_empty():
		effects.mark(_view(t), t.marks[-1])
		if s.kind == "HE":
			var soot: Dictionary = t.marks[-1].duplicate()
			soot.kind = "blast"
			effects.mark(_view(t), soot)
	if t == tiger:
		tally.taken += 1
		var hull: Node3D = tiger_view.frames.hull
		var weight := clampf(float(s.shell.caliber) / 88.0, 0.5, 1.2)
		sound.near("hit_in", hull, hull.to_local(at), 5.0 * weight, 1.0 / weight)
		if r == "pen" or r == "kill": sound.near("pen_in", hull, hull.to_local(at), 6.0)
		player.shake = 1.4 if r == "pen" or r == "kill" else 0.9
	else:
		tally.hits += 1
		if r == "pen" or r == "kill": tally.pens += 1
		if bot: bot.struck(r)
	_tell(t, r, info.result.events, s.type)
	if r == "pen": t.vitals.pierced()


## Why the turret does not go on.
static func blocked(by: String) -> String:
	if by == "deck_hatch": return "Ствол упёрся в открытую крышку моторного отделения"
	if by.begins_with("lid"): return "Ствол упёрся в открытый люк %s: закрой люк" % OWNER[by]
	return "Башня стоит: %s высунулся из люка" % MEN[by]


## Where our round came down beside the enemy, for whoever is laying.
func _fall(at: Vector3) -> void:
	if over or not crew.seen: return
	var to := foe.position - tiger.position
	var far := Vector2(to.x, to.z).length()
	var n := Vector3(to.x, 0, to.z) / far
	var d := at - foe.position
	var along := d.dot(n)
	var aside := d.dot(Vector3(n.z, 0, -n.x))       # to the left, as he looks
	if _off(at, foe.position) > 0.12: return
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
	tell(text.left(1).to_upper() + text.substr(1), "plain", keys)


func _tell(t: Tank, r: String, ev: Array, _type: String) -> void:
	if t != tiger:
		# from here one sees a flash and the round flying off, not what it did inside
		if not crew.seen: return
		tell("Рикошет!" if r == "ricochet" else "Попадание!", "plain", ["bounced" if r == "ricochet" else "hit"])
		return
	var bits: Array = []
	var keys: Array = [{"ricochet": "us_bounced", "nonpen": "us_held"}.get(r, "us_pierced")]
	for e: String in ev:
		if not PARTS.has(e): continue
		bits.append(PARTS[e])
		if keys.size() < 3: keys.append(e)
	match r:
		"ricochet": tell("По нам! Срикошетил", "plain", keys)
		"nonpen": tell("По нам! Броня выдержала" + (". Повреждено: " + ", ".join(PackedStringArray(bits)) if bits else ""), "plain", keys)
		_: tell("Пробили!" + (" Повреждено: " + ", ".join(PackedStringArray(bits)) if bits else ""), "bad", keys)


func _on_event(kind: String, data: Dictionary, t: Tank) -> void:
	match kind:
		"destroyed": _dies(t, data.exploded)
		"fire":
			if not fires.has(t): fires[t] = effects.burn(_view(t).frames.hull, Vector3(0, 1.75, -1.6), false)
			if t != tiger and crew.seen: tell("Горит!", "good", ["burns"])
		"fire_out":
			if fires.has(t) and t.alive():
				fires[t].queue_free()
				fires.erase(t)
	if t != tiger: return
	match kind:
		"in_the_way":
			if data.gun != "": tell(blocked(data.gun), "warn", ["blocked"])
			else: said.emit("Люк %s не открывается: над ним ствол" % OWNER.get(data.lid, ""), "warn")
		"loaded":
			if not over: tell("%s готов!" % {"AP": "Бронебойный", "HE": "Осколочный", "APCR": "Подкалиберный"}.get(data.shell, "Снаряд"), "plain", [String(data.shell).to_lower()])
		"repaired": tell("Починили: %s" % PARTS.get(data.module, data.module), "good", ["fixed"])
		"fire": tell("Горим! F — огнетушитель", "bad", ["fire_us"])
		"fire_out": tell("Пожар потушен", "good", ["fire_out"])
		"killed": tell("Убит %s" % MEN.get(data.role, data.role), "bad", ["no_" + String(data.role)])
		"swap": tell("%s пересаживается на место: %s" % [String(MEN.get(data.from, "")).capitalize(), MEN.get(data.to, "")], "plain", ["swap"])
		"healed": tell("%s снова в строю" % String(MEN.get(data.role, "")).capitalize(), "good", ["back"])


func _dies(t: Tank, blown: bool) -> void:
	var v := _view(t)
	if fires.has(t): fires[t].queue_free()
	fires[t] = effects.burn(v.frames.hull, Vector3(0, 1.8, 0.1 if blown else -1.4), true)
	v.wreck()
	if blown: effects.blow_up(t.position + Vector3.UP * 1.5)
	sound.play("explosion", t.position, 10.0, 0.8, 3000.0)
	if over: return
	over = true
	won = t == foe
	if not won and not blown: tell("Экипаж покидает машину", "bad", ["bail"])
	if not won and blown: voices.hush()
	if won and crew.seen: tell("Готов! Экипаж бросает машину" if not blown else "Взорвался!", "good", ["dead"])
	get_tree().create_timer(3.2).timeout.connect(func() -> void: ended.emit(won))
