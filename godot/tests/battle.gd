extends SceneTree
## A whole fight with nobody at the keyboard: a second bot takes the Tiger. Shows that the
## two sides find each other, shoot, leave marks and come to an end.
## godot --headless --path godot --fixed-fps 30 --script res://tests/battle.gd -- [seed] [seconds]

func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var seed_n := int(a[0]) if a.size() > 0 else 1
	var secs := float(a[1]) if a.size() > 1 else 300.0
	await process_frame
	Player.bind()
	seed(seed_n)
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var b := Battle.new()
	root.add_child(b)
	b.setup(w, seed_n)
	var mine := Bot.new(b.tiger, b.foe, b)
	b.manned = false
	b.said.connect(func(t: String, _tone: String) -> void: print("%6.1f  %s" % [b.clock, t]))
	b.foe.fired.connect(func(_r: Dictionary) -> void: print("%6.1f  Т-34 стреляет, до цели %d м" % [b.clock, b.foe.position.distance_to(b.tiger.position)]))
	b.tiger.fired.connect(func(_r: Dictionary) -> void: print("%6.1f  Тигр стреляет" % b.clock))
	b.shells.impact.connect(func(kind: String, i: Dictionary) -> void:
		if not i.shell.get("shell", i.shell).has("caliber") and kind != "tree": return
		var who: Tank = b.tiger if i.shell.shooter == b.foe else b.foe
		print("%6.1f    -> %s, до цели %s" % [b.clock, kind, (who.position - (i.point as Vector3)).snapped(Vector3.ONE * 0.1)]))
	print("start %.0f m apart" % b.tiger.position.distance_to(b.foe.position))
	var next := 0.0
	var t0 := Time.get_ticks_msec()
	var stop := secs
	while b.clock < stop:
		await physics_frame
		if not b.over: mine.step(1.0 / 120.0)
		else: stop = minf(stop, b.clock + 4.0) if stop == secs else stop
		if b.clock >= next:
			next += 20.0
			print("%6.1f  Тигр %s %.1f м/с | Т-34 %s %.1f м/с, видит %s, внимание %.2f, наводка %.1f" % [b.clock, Vector2i(b.tiger.position.x, b.tiger.position.z), b.tiger.speed, Vector2i(b.foe.position.x, b.foe.position.z), b.foe.speed, b.bot.seen, b.bot.crew.noticed, b.bot.crew.on_target])
	print("over %s, won %s, %.0f s, tally %s, marks %d / %d, real %.0f s" % [b.over, b.won, b.clock, b.tally, b.tiger.marks.size(), b.foe.marks.size(), (Time.get_ticks_msec() - t0) / 1000.0])
	quit()
