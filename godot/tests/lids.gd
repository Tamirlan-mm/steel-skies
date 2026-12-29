extends SceneTree
## Lids shut and opened again as fast as fingers go, from every seat, in the fight and in the
## hangar: the game must go on, and once the keys are let go every lid must come to rest.
## godot --headless --path godot --fixed-fps 60 --script res://tests/lids.gd -- <tiger|t34> <seed> [presses]

var rng := RandomNumberGenerator.new()
var m: Node
var worst := 0
var bad := 0

func _initialize() -> void: _run()

func _key(k: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)

func _frames(n: int) -> void:
	for i in n:
		var t := Time.get_ticks_usec()
		await process_frame
		worst = maxi(worst, Time.get_ticks_usec() - t)

func ok(what: String, good: bool) -> void:
	if good: return
	bad += 1
	print("BAD: ", what)

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var id := a[0] if a.size() > 0 else "tiger"
	rng.seed = int(a[1]) if a.size() > 1 else 1
	seed(rng.seed)
	var n := int(a[2]) if a.size() > 2 else 160
	var kept := FileAccess.get_file_as_string(Menu.FILE) if FileAccess.file_exists(Menu.FILE) else ""      # his own settings are not ours to change
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	if DisplayServer.get_name() == "headless": m.menu.quality = 0
	m.menu.tank = id
	m.menu.films = 0
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	for q: Tank in b.foes: q.orders = Orders.new()
	await _frames(10)
	for i in n:
		var r := rng.randf()
		var what := "O"
		if r < 0.42: _key(KEY_O)
		elif r < 0.84:
			what = "L"
			_key(KEY_L)
		elif r < 0.94:
			what = str(rng.randi_range(1, 5))
			_key((KEY_0 + int(what)) as Key)
		elif r < 0.97:
			what = "P"
			_key(KEY_P)
			await _frames(rng.randi_range(1, 8))
			_key(KEY_P)
		else:
			b.own.turret_yaw = rng.randf_range(-0.6, 0.6)
			what = "turn"
		var w := rng.randi_range(0, 14) if rng.randf() < 0.8 else rng.randi_range(20, 60)
		printraw("%s:%d " % [what, w])
		await _frames(w)
	print("")
	await _frames(240)
	var h := b.own.hatches
	for l: String in h.lids: ok("fight: %s is at %.2f, wanted %.0f, stuck '%s'" % [l, h.k[l], h.want[l], h.stuck], h.k[l] == h.want[l] or h.stuck == l)
	ok("time goes on", not paused and Engine.time_scale == 1.0)
	print("fight done, longest frame %.0f ms" % (worst / 1000.0))
	worst = 0
	m.enter()
	while m._busy or m.hangar == null: await process_frame
	await _frames(20)
	for i in n:
		var r := rng.randf()
		var what := "O"
		if r < 0.42: _key(KEY_O)
		elif r < 0.84:
			what = "L"
			_key(KEY_L)
		elif r < 0.97:
			what = str(rng.randi_range(0, 5))
			_key((KEY_0 + int(what)) as Key)
		else:
			what = "P"
			_key(KEY_P)
		var w := rng.randi_range(0, 14) if rng.randf() < 0.8 else rng.randi_range(20, 60)
		printraw("%s:%d " % [what, w])
		await _frames(w)
	print("")
	await _frames(240)
	h = m.hangar.tank.hatches
	for l: String in h.lids: ok("hangar: %s is at %.2f, wanted %.0f, stuck '%s'" % [l, h.k[l], h.want[l], h.stuck], h.k[l] == h.want[l] or h.stuck == l)
	print("hangar done, longest frame %.0f ms" % (worst / 1000.0))
	if kept != "": FileAccess.open(Menu.FILE, FileAccess.WRITE).store_string(kept)
	print("all good" if bad == 0 else "%d bad" % bad)
	quit(1 if bad else 0)
