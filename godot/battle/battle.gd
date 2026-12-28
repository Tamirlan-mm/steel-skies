class_name Battle extends Node3D
## One fight: Tiger 131 against a T-34-85 on the Bocage map.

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
var manned := true          ## a person is at the keys; the tests take the chair away
var over := false
var won := false
var clock := 0.0
var tally := {"shots": 0, "hits": 0, "pens": 0, "taken": 0}
var fires := {}
var running: Array = []     ## per tank: dust, exhaust, motor
var _step_at := {}
var _smokes: Array = []     ## [point, seconds left]
var _bullets: Array = []
var _inside_was := false

const PLACES := [[Vector2(-300, -20), Vector2(300, 30)], [Vector2(-250, 170), Vector2(290, -160)], [Vector2(-60, -300), Vector2(120, 290)], [Vector2(-320, 90), Vector2(250, 150)]]
const PARTS := {
	"engine": "двигатель", "transmission": "трансмиссия", "radiator": "радиатор", "breech": "затвор", "barrel": "ствол", "traverse": "поворот башни",
	"elevation": "наводка вверх-вниз", "tracks": "гусеница", "ammoRack": "боеукладка",
}
const MEN := {"commander": "командир", "gunner": "наводчик", "loader": "заряжающий", "driver": "мехвод", "radio": "радист"}


func setup(w: World, seed_n := 0) -> Battle:
	world = w
	effects = Effects.new().setup(w)
	add_child(effects)
	sound = Sound.new()
	add_child(sound)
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
		running.append({"tank": t, "motor": sound.motor(v), "smoke": effects.engine_smoke(v, TigerView.EXHAUST if t == tiger else T34View.EXHAUST),
			"dust": [effects.track_dust(v, Vector3(gauge, 0.25, -2.6)), effects.track_dust(v, Vector3(-gauge, 0.25, -2.6))], "gauge": gauge, "wide": 0.72 if t == tiger else 0.5})
	effects.warm(tiger_view)
	effects.warm(foe_view)
	player = Player.new().setup(tiger, tiger_view, self)
	add_child(player)
	bot = Bot.new(foe, tiger, self)
	return self


func _tank(id: String, at: Vector2, to: Vector2) -> Tank:
	var t := Tank.new().setup(id, world.ground, 0)
	add_child(t)
	t.place(at.x, at.y, atan2(to.x - at.x, to.y - at.y))
	t.fired.connect(_on_fired.bind(t))
	t.mg_fired.connect(_on_bullet)
	t.smoke_laid.connect(func(p: Vector3, _d: Vector3) -> void:
		effects.smoke_screen(p)
		_smokes.append([p, 15.0]))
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
	var wood := 0.0
	var steps := int(far / 3.0)
	for i in steps:
		var p := a + n * (i + 0.5) * 3.0
		if world.hedge_at(p) and i > 1: wood += 1.0
		for s: Array in _smokes: if p.distance_to(s[0]) < 9.0: return false
		if wood >= 1.0: return false
	return world.leaves(a, b) < 3.0


func clear_shot(t: Tank, at: Vector3) -> bool:
	var a := t.muzzle()
	var d := (at - a).normalized()
	var far := a.distance_to(at)
	return world.ground.look(a, d, far) > far - 6.0 and world.scenery.wall_hit(a, at).is_empty()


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


# ---- the step

func _physics_process(dt: float) -> void:
	clock += dt
	if manned: player.command()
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
	if v > 0.4: world.crush(t.transform, half)


func _process(dt: float) -> void:
	var f := Engine.get_physics_interpolation_fraction() - 1.0
	effects.tracers(shells.live, f / Engine.physics_ticks_per_second)
	var eye := player.cam.global_position
	sound.ears = eye
	world.follow(eye)
	var in_ := player.inside()
	if in_ != _inside_was:
		_inside_was = in_
		tiger_view.set_inside(in_)
	sound.muffle(in_ or player.sight)
	tiger_view.set_lid("cupola_lid", 1.0 if player.seat == Player.Seat.COMMANDER else 0.0)
	if in_: tiger_view.light_inside(1.0, 0.0, tiger.fumes.haze)
	for r: Dictionary in running:
		var t: Tank = r.tank
		var alive := t.alive()
		var v := absf(t.speed)
		sound.drive(r.motor, t.rpm if t.vitals.ok.engine else 0.04, t.speed, alive)
		r.smoke.emitting = alive
		r.smoke.amount_ratio = clampf(0.25 + t.rpm * 0.75, 0.0, 1.0)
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
	var near := t == tiger
	sound.play("cannon_near" if near or r.pos.distance_to(sound.ears) < 160.0 else "cannon_far", r.pos, 10.0 if near else 8.0, 1.0 if near else 1.08, 3000.0)
	if near:
		tally.shots += 1
		get_tree().create_timer(0.55).timeout.connect(func() -> void: sound.play("breech", tiger.position + Vector3.UP * 2.0, -4.0, 1.0, 60.0, false))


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
		player.shake = 1.4 if r == "pen" or r == "kill" else 0.9
	else:
		tally.hits += 1
		if r == "pen" or r == "kill": tally.pens += 1
		if bot: bot.struck(r)
	_tell(t, r, info.result.events, s.type)


func _tell(t: Tank, r: String, ev: Array, _type: String) -> void:
	var mine := t == tiger
	var what: String = {"ricochet": "Рикошет", "nonpen": "Не пробил", "pen": "Пробитие", "kill": "Уничтожен"}.get(r, "Попадание")
	var bits: Array = []
	for e: String in ev:
		if PARTS.has(e): bits.append(PARTS[e])
		elif e == "man_killed": bits.append("член экипажа убит")
		elif e == "man_wounded": bits.append("член экипажа ранен")
		elif e == "fire": bits.append("пожар")
		elif e == "rack": bits.append("взрыв боеукладки")
		elif e == "rack_hit": bits.append("задета боеукладка")
	var text := ("По нам: " if mine else "") + (what.to_lower() if mine else what) + (" · " + ", ".join(PackedStringArray(bits)) if bits else "")
	said.emit(text, "bad" if mine and (r == "pen" or r == "kill") else "good" if not mine and (r == "pen" or r == "kill") else "plain")


func _on_event(kind: String, data: Dictionary, t: Tank) -> void:
	match kind:
		"destroyed": _dies(t, data.exploded)
		"fire":
			if not fires.has(t): fires[t] = effects.burn(_view(t).frames.hull, Vector3(0, 1.75, -1.6), false)
		"fire_out":
			if fires.has(t) and t.alive():
				fires[t].queue_free()
				fires.erase(t)
	if t != tiger: return
	match kind:
		"repaired": said.emit("Починили: %s" % PARTS.get(data.module, data.module), "good")
		"fire": said.emit("Пожар! F — огнетушитель", "bad")
		"fire_out": said.emit("Пожар потушен", "good")
		"killed": said.emit("Убит %s" % MEN.get(data.role, data.role), "bad")
		"swap": said.emit("%s пересаживается на место: %s" % [String(MEN.get(data.from, "")).capitalize(), MEN.get(data.to, "")], "plain")
		"healed": said.emit("%s снова в строю" % String(MEN.get(data.role, "")).capitalize(), "good")
		"throttle", "shift": pass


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
	get_tree().create_timer(3.2).timeout.connect(func() -> void: ended.emit(won))
