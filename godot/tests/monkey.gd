extends SceneTree
## Every key of the game struck at random and fast, in a fight that goes on, by someone who is
## in no hurry to read the hints: nothing may stop for good. A thread of its own watches the
## frames, and says what was pressed last if they cease.
## godot --headless --path godot --fixed-fps 60 --script res://tests/monkey.gd -- <tiger|t34> <seed> [presses]

const KEYS := {
	KEY_O: 12, KEY_L: 12, KEY_1: 2, KEY_2: 3, KEY_3: 2, KEY_4: 2, KEY_5: 2, KEY_C: 2, KEY_P: 4, KEY_T: 3, KEY_K: 3, KEY_ESCAPE: 5,
	KEY_ENTER: 1, KEY_F1: 1, KEY_H: 1, KEY_F: 1, KEY_G: 1, KEY_B: 1, KEY_M: 4, KEY_N: 1, KEY_R: 1, KEY_Q: 1, KEY_E: 1, KEY_Z: 1, KEY_X: 1, KEY_V: 1, KEY_SHIFT: 1,
	KEY_W: 4, KEY_A: 2, KEY_D: 2, KEY_S: 1, KEY_SPACE: 2}

var rng := RandomNumberGenerator.new()
var m: Node
var bad := 0
var last := ""
var beat := 0
var done := false

func _initialize() -> void: _run()

func _watch() -> void:
	var was := -1
	var since := 0
	while not done:
		OS.delay_msec(250)
		since = since + 1 if beat == was else 0
		was = beat
		if since == 24: print("BAD: no frame for 6 s after: ", last.right(300))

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

func _frames(n: int) -> void:
	for i in n:
		await process_frame
		beat += 1

func ok(what: String, good: bool) -> void:
	if good: return
	bad += 1
	print("BAD: ", what, "; last keys ", last.right(200))

## Out of whatever he has got into, as a man would: Esc, and Esc again.
func _home(where: String) -> void:
	for k: Key in KEYS: _key(k, false)
	for i in 12:
		await _frames(3)
		if m._busy or m.battle == null and m.hangar == null: continue
		if not paused and not m.menu.visible and not m.wing.on and not m.replay.on: break
		_key(KEY_P if m.wing.on else KEY_ESCAPE, true)
		_key(KEY_P if m.wing.on else KEY_ESCAPE, false)
	await _frames(2)
	ok("%s: stands still for good: paused %s, menu %s, free %s, film %s, clock %.1f" % [where, paused, m.menu.visible, m.wing.on, m.replay.on, Engine.time_scale],
		not paused and not m.menu.visible and Engine.time_scale == 1.0)

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	rng.seed = int(a[1]) if a.size() > 1 else 1
	seed(rng.seed)
	var n := int(a[2]) if a.size() > 2 else 400
	var kept := FileAccess.get_file_as_string(Menu.FILE) if FileAccess.file_exists(Menu.FILE) else ""
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	if DisplayServer.get_name() == "headless": m.menu.quality = 0
	m.menu.tank = a[0] if a.size() > 0 else "tiger"
	m.menu.sound = 0.0
	m.menu.films = 0
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var t := Thread.new()
	t.start(_watch)
	var bag: Array = []
	for k: Key in KEYS: for i: int in KEYS[k]: bag.append(k)
	for i in n:
		var r := rng.randf()
		if r < 0.12:
			var b: MouseButton = [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN][rng.randi() % 4]
			last += " m%d" % b
			_button(b, true)
			await _frames(rng.randi_range(0, 2))
			_button(b, false)
		elif r < 0.2:
			var e := InputEventMouseMotion.new()
			e.relative = Vector2(rng.randfn(0, 200), rng.randfn(0, 60))
			Input.parse_input_event(e)
		elif r < 0.22:
			last += " away"
			m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
		else:
			var k: Key = bag[rng.randi() % bag.size()]
			last += " " + OS.get_keycode_string(k)
			_key(k, true)
			if k not in [KEY_W, KEY_A, KEY_D, KEY_S] or rng.randf() < 0.3: _key(k, false)
		await _frames(rng.randi_range(0, 9) if rng.randf() < 0.9 else rng.randi_range(20, 90))
		if i % 80 == 79:
			await _home("press %d" % i)
			if m.battle and not m._busy:
				var was: float = m.battle.clock
				await _frames(20)
				ok("press %d: the clock of the fight does not go" % i, m.battle == null or m.battle.over or m.battle.clock > was)
	await _home("end")
	done = true
	t.wait_to_finish()
	if kept != "": FileAccess.open(Menu.FILE, FileAccess.WRITE).store_string(kept)
	print("all good" if bad == 0 else "%d bad" % bad)
	quit(1 if bad else 0)
