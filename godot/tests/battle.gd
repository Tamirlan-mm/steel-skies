extends SceneTree
## A whole fight with nobody at the keyboard: a second bot takes the Tiger. Shows that the
## two sides find each other, shoot, leave marks and come to an end.
## godot --headless --path godot --fixed-fps 30 --script res://tests/battle.gd -- [seed] [seconds] [how many of them] [t34: ours is that one]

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
	b.setup(w, seed_n, int(a[2]) if a.size() > 2 else 1, a[3] if a.size() > 3 else "tiger")
	var us: String = b.own_view.NAME
	var they: String = b.views[b.foe].NAME
	var mine := Bot.new(b.own, b.foes, b)
	b.manned = false
	b.said.connect(func(t: String, _tone: String) -> void: print("%6.1f  %s" % [b.clock, t]))
	for f: Tank in b.foes: f.fired.connect(func(_r: Dictionary) -> void: print("%6.1f  %s стреляет, до цели %d м" % [b.clock, they, f.position.distance_to(b.own.position)]))
	b.own.fired.connect(func(_r: Dictionary) -> void: print("%6.1f  %s стреляет" % [b.clock, us]))
	b.shells.impact.connect(func(kind: String, i: Dictionary) -> void:
		if not i.shell.get("shell", i.shell).has("caliber") and kind != "tree": return
		var who: Tank = b.own if i.shell.shooter != b.own else mine.foe
		print("%6.1f    -> %s, до цели %s" % [b.clock, kind, (who.position - (i.point as Vector3)).snapped(Vector3.ONE * 0.1)]))
	print("start %.0f m apart" % b.own.position.distance_to(b.foe.position))
	var from := {}
	for f: Tank in b.foes: from[f] = f.position
	var rest := {}
	var worst := [0.0]
	var next := 0.0
	var t0 := Time.get_ticks_msec()
	var stop := secs
	while b.clock < stop:
		await physics_frame
		if not b.over: mine.step(1.0 / 120.0)
		else: stop = minf(stop, b.clock + 4.0) if stop == secs else stop
		for f: Tank in b.foes:
			# the longest any living one of them sat in one place without seeing us
			if not f.alive() or b.over or f.position.distance_to(rest.get(f, [Vector3.INF])[0]) > 4.0 or b.bots[b.foes.find(f)].seen or not f.vitals.broken().is_empty(): rest[f] = [f.position, b.clock]
			elif b.clock - float(rest[f][1]) > float(worst[0]): worst[0] = b.clock - float(rest[f][1])
		if b.clock >= next:
			next += 20.0
			print("%6.1f  мы %s %.1f м/с | враг %s %.1f м/с, видит %s, внимание %.2f, наводка %.1f" % [b.clock, Vector2i(b.own.position.x, b.own.position.z), b.own.speed, Vector2i(b.foe.position.x, b.foe.position.z), b.foe.speed, b.bots[0].seen, b.bots[0].crew.noticed, b.bots[0].crew.on_target])
	for f: Tank in b.foes: print("  враг %s, жив %s, прошёл от начала %d м" % [Vector2i(f.position.x, f.position.z), f.alive(), f.position.distance_to(from[f])])
	print("дольше всего стоял без дела %.0f с" % worst[0])
	print("over %s, won %s, %.0f s, tally %s, marks %d / %d, real %.0f s" % [b.over, b.won, b.clock, b.tally, b.own.marks.size(), b.foe.marks.size(), (Time.get_ticks_msec() - t0) / 1000.0])
	quit()
