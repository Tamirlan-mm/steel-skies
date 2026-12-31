extends SceneTree
## A player who cannot sit still: pauses, flies, skips films, changes seats, dies, starts
## again, goes home and comes back, at moments drawn from a seed. Now and then he lets go of
## everything, and then the game has to be as it always is.
## godot --headless --path godot --fixed-fps 60 --script res://tests/restless.gd -- <seed> [acts] [enemies] [t34]

class Ears extends Logger:
	var heard: Array[String] = []
	func _log_error(function: String, file: String, line: int, code: String, rationale: String, _editor_notify: bool, error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		var s := "%s %s:%d %s %s %s" % [["ERROR", "WARNING", "SCRIPT ERROR", "SHADER ERROR"][error_type], file, line, function, code, rationale]
		if not heard.has(s): heard.append(s)

const HOLD := [KEY_W, KEY_S, KEY_A, KEY_D, KEY_SPACE, KEY_Q, KEY_E, KEY_SHIFT, KEY_R, KEY_F]
var ears := Ears.new()
var rng := RandomNumberGenerator.new()
var m: Node
var bad := 0
var checks := 0
var held := {}
var done := {}
var trail: Array[String] = []
var homes := 0
var fights := 0
var worst := 0.0

func _initialize() -> void: _run()

func _press(k: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = k
	e.keycode = k
	e.pressed = down
	Input.parse_input_event(e)

func _button(k: MouseButton, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = k
	e.pressed = down
	Input.parse_input_event(e)

func tap(k: Key, frames := 2) -> void:
	_press(k, true)
	for i in frames: await process_frame
	_press(k, false)
	await process_frame

func ready_() -> void:
	var since := Time.get_ticks_msec()
	while m._busy or (m.battle == null and m.hangar == null):
		if Time.get_ticks_msec() - since > 90000:
			print("МИМО: загрузка не кончается")
			quit(1)
			return
		await process_frame

## One round straight into the plate, past everything that could stand in its way.
func strike(t: Tank, who: Tank, a: Vector3, to: Vector3) -> void:
	var b: Battle = m.battle
	var shell: Dictionary = who.spec.shells.AP.duplicate()
	shell.pen = 400.0
	var s := {"life": Shells.LIFE - 0.12, "pos": to, "vel": (to - a).normalized() * shell.speed, "shell": shell, "type": "AP", "kind": shell.kind, "shooter": who, "path": PackedVector3Array([a, a.lerp(to, 0.3), a.lerp(to, 0.6), a.lerp(to, 0.9)]), "bounces": 0, "origin": a}
	var h := t.struck(a, to + s.vel * 0.002)
	if h.is_empty(): return
	h.dist = a.distance_to(h.point)
	h.pen_mul = 1.0
	var res := t.take(h, shell, s.vel.normalized())
	if res.result in ["none", "dead"]: return        # as the shells themselves do
	b._on_impact("tank", {"shell": s, "target": t, "hit": h, "result": res, "point": h.point, "normal": h.normal, "dir": s.vel.normalized()})

func shoot_at(t: Tank, who: Tank) -> void:
	var y := rng.randf() * TAU
	var from := t.transform * Vector3(sin(y) * 60.0, 2.4, cos(y) * 60.0)
	strike(t, who, from, t.transform * Vector3(0, rng.randf_range(0.9, 2.3), rng.randf_range(-1.0, 1.0)))

func act() -> String:
	if m._busy: await ready_()
	var r := rng.randf()
	if m.hangar:
		if m.menu.visible:
			if r < 0.7: await tap(KEY_ESCAPE); return "меню прочь"
			m.menu.go_on.emit(); return "дальше"
		if r < 0.35: await tap(KEY_0 + rng.randi_range(0, 5)); return "место в ангаре"
		if r < 0.45: await tap(KEY_O, rng.randi_range(1, 30)); return "голова в ангаре"
		if r < 0.55: await tap(KEY_L); return "люки в ангаре"
		if r < 0.65: await tap(KEY_P); return "полёт в ангаре"
		if r < 0.72: await tap(KEY_T); return "другой танк"
		if r < 0.80: await tap(KEY_ESCAPE); return "меню в ангаре"
		if r < 0.86: await tap(KEY_EQUAL if rng.randf() < 0.5 else KEY_MINUS); return "число врагов"
		await tap(KEY_ENTER); await ready_(); return "в бой из ангара"
	var b: Battle = m.battle
	if m.menu.visible:
		if r < 0.35: await tap(KEY_ESCAPE); return "меню прочь"
		if r < 0.55: m.menu.go_on.emit(); return "дальше"
		if r < 0.70: m.menu.free.emit(); return "полёт из меню"
		if r < 0.80: m.menu.again.emit(); await process_frame; await ready_(); return "новый бой из меню"
		if r < 0.86: m.menu.home.emit(); await process_frame; await ready_(); homes += 1; return "в ангар"
		if r < 0.93: shoot_at(b.own, b.foe); return "попадание при меню"
		m.menu.shake = rng.randf(); m.menu.changed.emit(); return "ползунок"
	if m.replay.on:
		var film: Dictionary = m.replay.film
		var off: float = (b.views[film.target] as Node3D).global_position.distance_to((film.film.pose.at as Transform3D).origin)
		ok("в фильме танк там, где его поразили (%.2f м)" % off, off < 0.01)
		if r < 0.2: await tap(KEY_SPACE); return "фильм: пробел"
		if r < 0.35: _button(MOUSE_BUTTON_LEFT, true); await process_frame; _button(MOUSE_BUTTON_LEFT, false); return "фильм: кнопка мыши"
		if r < 0.45: await tap(KEY_ESCAPE); return "фильм: Esc"
		if r < 0.55: await tap(KEY_K); return "фильм: K"
		if r < 0.65: await tap(KEY_RIGHT); return "фильм: вправо"
		if r < 0.70: await tap(KEY_P); return "фильм: P"
		if r < 0.75: await tap(KEY_T); return "фильм: T"
		if r < 0.80:
			m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
			for i in 900: if m.replay.on: await process_frame
			ok("ушёл в другое окно во время фильма: бой его ждёт", m.menu.visible and paused)
			return "фильм: другое окно"
		if r < 0.86: m.begin(); await process_frame; await ready_(); return "новый бой в фильме"
		if r < 0.90: m.enter(); await process_frame; await ready_(); homes += 1; return "в ангар из фильма"
		return "фильм идёт"
	if m.wing.on:
		if r < 0.25: await tap(KEY_T); return "полёт: время"
		if r < 0.45: await tap(KEY_P); return "полёт: назад"
		if r < 0.52: await tap(KEY_ESCAPE); return "полёт: меню"
		if r < 0.60: await tap(KEY_K); return "полёт: K"
		if r < 0.70:
			m.wing.at = b.own.transform * Vector3(rng.randf_range(-0.5, 0.5), 1.4, rng.randf_range(-1.0, 1.5))
			return "полёт: внутрь"
		if r < 0.78: shoot_at(b.own, b.foe); return "полёт: попадание в нас"
		if r < 0.86: shoot_at(b.foes[rng.randi() % b.foes.size()], b.own); return "полёт: попадание в них"
		if r < 0.90: m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT); return "полёт: другое окно"
		if r < 0.94: m.begin(); await process_frame; await ready_(); return "полёт: новый бой"
		return "полёт"
	if r < 0.22: await tap(KEY_1 + rng.randi_range(0, 4)); return "место"
	if r < 0.32: await tap(KEY_O, rng.randi_range(1, 40)); return "люк"
	if r < 0.38: _button(MOUSE_BUTTON_RIGHT, not Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)); return "бинокль, прицел"
	if r < 0.42: await tap(KEY_SHIFT); return "к прицелу"
	if r < 0.50: _button(MOUSE_BUTTON_LEFT, true); for i in 3: await process_frame; _button(MOUSE_BUTTON_LEFT, false); return "огонь"
	if r < 0.55: await tap([KEY_Z, KEY_X, KEY_V][rng.randi() % 3]); return "снаряд"
	if r < 0.68: await tap(KEY_P); return "полёт"
	if r < 0.76: await tap(KEY_ESCAPE); return "меню"
	if r < 0.80: await tap(KEY_K); return "K"
	if r < 0.83: await tap(KEY_ENTER); await process_frame; await ready_(); return "Enter"
	if r < 0.86: m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT); return "другое окно"
	if r < 0.94: shoot_at(b.foes[rng.randi() % b.foes.size()], b.own); return "попадание в них"
	if r < 0.975: shoot_at(b.own, b.foe); return "попадание в нас"
	await tap(KEY_T); return "показать"

func ok(what: String, yes: bool) -> void:
	checks += 1
	if yes: return
	bad += 1
	print("МИМО: %s; до этого: %s" % [what, ", ".join(trail.slice(-7))])

## He lets go of everything.
func rest() -> void:
	if m._busy: await ready_()
	for k: Key in held: _press(k, false)
	held.clear()
	_button(MOUSE_BUTTON_LEFT, false)
	_button(MOUSE_BUTTON_RIGHT, false)
	for i in 6:
		await process_frame
		if m.replay.on: await tap(KEY_SPACE)
		if m.menu.visible: await tap(KEY_ESCAPE)
		if m.wing.on: await tap(KEY_P)
	if m.hangar and m.desk.free: await tap(KEY_P)
	for i in 4: await process_frame
	if m.replay.on: await tap(KEY_SPACE)
	ok("время идёт", not paused and Engine.time_scale == 1.0 and AudioServer.playback_speed_scale == 1.0)
	ok("ни меню, ни фильма, ни полёта", not m.menu.visible and not m.replay.on and not m.wing.on and not m.words.visible and not m.air.visible and not m.replay.visible)
	if m.hangar:
		ok("ангар: глаз ангара", root.get_camera_3d() == m.hangar.cam)
		ok("ангар: боя нет", m.battle == null and m.hud == null and m.world == null)
		return
	var b: Battle = m.battle
	var p := b.player
	var lost := b.onlooker != null        # his tank is gone: he looks at it from outside
	if lost: ok("глаз снаружи у потерянного танка", root.get_camera_3d() == b.onlooker.cam and p.away)
	else: ok("глаз в танке", root.get_camera_3d() == p.cam and b.watcher == null and not p.away)
	ok("приборы на месте", m.hud.visible)
	if not lost: ok("дым внутри едет с глазом", b.indoor.get_parent() == p.cam)
	ok("тени как всегда", m.menu.shadows == 0 or is_equal_approx(m.world.sun.directional_shadow_max_distance, Gfx.SUN[m.menu.shadows][1]))
	for i in 3: await process_frame
	if m.replay.on: return      # a tank that died a moment ago: its film has just begun, the next rest will see
	for t: Tank in b.views:
		var v: Node3D = b.views[t]
		ok("%s нарисован там, где стоит (%.2f м)" % [t.spec.id, v.global_position.distance_to(t.position)], v.global_position.distance_to(t.position) < 0.4)
		ok("%s: слой фильма снят" % t.spec.id, v.find_children("*", "GeometryInstance3D", true, false).all(func(o: GeometryInstance3D) -> bool: return o.material_overlay == null))
		ok("%s: броня цела на вид" % t.spec.id, v.mats.all(func(q: ShaderMaterial) -> bool: var w: Variant = q.get_shader_parameter("bare"); return w == null or w == Vector4.ZERO))
		ok("%s: ход времени обычный" % t.spec.id, v.process_mode == Node.PROCESS_MODE_INHERIT and v.is_physics_processing())
	if not lost: ok("нутро своего танка видно, когда глаз внутри", b.own_view.within == (b._inside_was > 0))
	for w: Node3D in ([b.own_view.parts.hull_inner, b.own_view.parts.turret_inner] if b.own.id != "t34" else []): ok("стены внутри на месте", w.visible == b.own_view.within)
	if b.own.alive(): ok("лампа фильма погашена", b.own_view.inside_mats.all(func(q: ShaderMaterial) -> bool: var w: Variant = q.get_shader_parameter("study"); return w == null or w == 0.0))

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var number := int(a[0]) if a.size() > 0 else 1
	var acts := int(a[1]) if a.size() > 1 else 250
	rng.seed = number
	seed(number)
	OS.add_logger(ears)
	var kept := FileAccess.get_file_as_string(Menu.FILE) if FileAccess.file_exists(Menu.FILE) else ""      # his own settings are not ours to change
	await process_frame
	m = load("res://main.tscn").instantiate()
	m.menu.films = 0
	m.menu.foes = int(a[2]) if a.size() > 2 else 5
	m.menu.tank = "t34" if a.has("t34") else "tiger"
	m.opens = "hangar"
	root.add_child(m)
	await ready_()
	var was: Object = null
	for i in acts:
		if m.battle != was and m.battle:
			fights += 1
			if a.size() > 2: m.menu.foes = int(a[2])
		was = m.battle
		var t := await act()
		trail.append(t)
		done[t] = done.get(t, 0) + 1
		if rng.randf() < 0.4:
			var k: Key = HOLD[rng.randi() % HOLD.size()]
			if held.has(k): held.erase(k); _press(k, false)
			else: held[k] = true; _press(k, true)
		for j in rng.randi_range(0, 45 if rng.randf() < 0.8 else 200): await process_frame
		if i % 12 == 11: await rest()
	# home and back three times
	await rest()
	# counted in the hangar: no two fights have the same number of things in them
	var nodes: Array[int] = []
	var lost: Array[int] = []
	for i in 3:
		m.enter()
		await process_frame
		await ready_()
		await rest()
		nodes.append(int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)))
		lost.append(int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)))
		m.begin()
		await process_frame
		await ready_()
		for j in 90: await process_frame
		await rest()
	ok("узлов после трёх кругов не прибавилось: %s, потерянных %s" % [nodes, lost], nodes[2] - nodes[1] < 20 and lost[2] - lost[1] < 5)
	ok("брошенных узлов нет: %d" % int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT) < 40)
	for s in ears.heard: print("  ", s)
	ok("ошибок в журнале нет", ears.heard.is_empty())
	print("семя %d: действий %d, боёв %d, в ангар %d, узлы %s, брошенных %d; мимо %d из %d" % [number, acts, fights, homes, nodes, int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)), bad, checks])
	print("  ", done)
	if kept == "": DirAccess.remove_absolute(ProjectSettings.globalize_path(Menu.FILE))
	else: FileAccess.open(Menu.FILE, FileAccess.WRITE).store_string(kept)
	quit(1 if bad else 0)
