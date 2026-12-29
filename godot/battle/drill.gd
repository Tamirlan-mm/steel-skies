class_name Drill extends Node
## Hands that cannot sit still, for hunting down what makes the video driver fall over: the commander
## works his lid, the wheel and the glasses as fast as fingers go, rounds come in, tanks are lost, one fight
## follows another. "Tiger 131.exe" -- --drill=<tiger|t34>,<seed>,<seconds>,<foes>[,<s between hits>][,smoke][,home]

var main: Node
var rng := RandomNumberGenerator.new()
var secs := 60.0
var hits := 0.0
var smoke := false
var home := false
var _t0 := 0
var _next := 0.0
var _lost := -1.0


func setup(m: Node, how: String) -> Drill:
	main = m
	process_mode = Node.PROCESS_MODE_ALWAYS
	var a := how.split(",")
	m.menu.tank = a[0]
	rng.seed = int(a[1])
	seed(rng.seed)
	secs = float(a[2])
	m.menu.foes = int(a[3])
	m.menu.films = 2
	for q in a.slice(4):
		if q == "smoke": smoke = true
		elif q == "home": home = true
		else: hits = float(q)
	_run.call_deferred()
	return self


func _note(s: String) -> void:
	if main.box: main.box.note(s)
	print(s)


func _key(k: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = k
	e.keycode = k
	e.pressed = down
	Input.parse_input_event(e)


func _button(b: MouseButton, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = b
	e.pressed = down
	Input.parse_input_event(e)


func _move(by: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.relative = by
	Input.parse_input_event(e)


## One round into our own tank from wherever it may come.
func _strike() -> String:
	var b: Battle = main.battle
	var t := b.own
	var y := rng.randf() * TAU
	var a := t.transform * Vector3(sin(y) * 60.0, 2.4, cos(y) * 60.0)
	var to := t.transform * Vector3(0, rng.randf_range(0.9, 2.3), rng.randf_range(-1.0, 1.0))
	var shell: Dictionary = b.foe.spec.shells.AP
	var s := {"life": Shells.LIFE - 0.12, "pos": to, "vel": (to - a).normalized() * float(shell.speed), "shell": shell, "type": "AP", "kind": shell.kind, "shooter": b.foe, "path": PackedVector3Array([a, a.lerp(to, 0.5)]), "bounces": 0, "origin": a}
	var h := t.struck(a, to + s.vel * 0.002)
	if h.is_empty(): return "past"
	h.dist = a.distance_to(h.point)
	h.pen_mul = 1.0
	var res := t.take(h, shell, s.vel.normalized())
	if not res.result in ["none", "dead"]: b._on_impact("tank", {"shell": s, "target": t, "hit": h, "result": res, "point": h.point, "normal": h.normal, "dir": s.vel.normalized()})
	return res.result


func _ready_() -> void:
	while main._busy or (main.battle == null and main.hangar == null) or (main.battle != null and main.hud == null): await get_tree().process_frame


func _again() -> void:
	if home and rng.randf() < 0.5:
		main.enter()
		await get_tree().process_frame
		await _ready_()
		for i in 60: await get_tree().process_frame
	main.begin()
	await get_tree().process_frame
	await _ready_()
	_note("drill: fight")


func _run() -> void:
	await _ready_()
	if main.battle == null: await _again()
	_t0 = Time.get_ticks_msec()
	_next = hits * rng.randf_range(0.6, 1.4)
	while Time.get_ticks_msec() - _t0 < secs * 1000.0:
		await _act((Time.get_ticks_msec() - _t0) * 0.001)
		for i in rng.randi_range(1, 60): await get_tree().process_frame
	_note("drill: over, frames %d" % Engine.get_frames_drawn())
	get_tree().quit()


func _act(now: float) -> void:
	if main._busy or main.battle == null: return
	var b: Battle = main.battle
	if smoke and b.own.fumes.haze < 0.4:
		b.own.fumes.haze = rng.randf_range(0.2, 0.9)
		b.own.fumes.plume = rng.randf_range(0.0, 0.6)
	if hits > 0.0 and now > _next and b.own.alive():
		_next = now + hits * rng.randf_range(0.6, 1.4)
		_note("drill: struck, %s" % _strike())
	if b.over:
		if _lost < 0.0: _lost = now
		elif now - _lost > 12.0:
			_lost = -1.0
			await _again()
			return
	var r := rng.randf()
	if r < 0.34:
		_key(KEY_O, true)
		_key(KEY_O, false)
	elif r < 0.58:
		_key(KEY_L, true)
		_key(KEY_L, false)
	elif r < 0.70:
		var up := MOUSE_BUTTON_WHEEL_UP if rng.randf() < 0.5 else MOUSE_BUTTON_WHEEL_DOWN
		for i in rng.randi_range(1, 6):
			_button(up, true)
			_button(up, false)
	elif r < 0.80:
		_button(MOUSE_BUTTON_RIGHT, true)
		for i in rng.randi_range(1, 30): await get_tree().process_frame
		_button(MOUSE_BUTTON_RIGHT, false)
	elif r < 0.92:
		var way := Vector2(rng.randf_range(-60, 60), rng.randf_range(-20, 20))
		for i in rng.randi_range(3, 40):
			_move(way)
			await get_tree().process_frame
	elif r < 0.96:
		_button(MOUSE_BUTTON_LEFT, true)
		await get_tree().process_frame
		_button(MOUSE_BUTTON_LEFT, false)
	elif r < 0.98: _key(KEY_W, true)
	else: _key(KEY_W, false)
