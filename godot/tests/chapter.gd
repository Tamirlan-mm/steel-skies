extends SceneTree
## A chapter of the campaign from end to end, nobody at the keys: a Bot has our tank as well.
## godot --headless --path godot --fixed-fps 30 --script res://tests/chapter.gd -- <name> <de|ru> <seed> <seconds> [plan: only say where everybody stands]
var bad := 0


func _initialize() -> void: _run()


func no(s: String) -> void:
	bad += 1
	print("  <<< ", s)


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	Player.bind()
	seed(int(a[2]))
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var c := Chapter.new().setup(a[0], a[1])
	for s: Dictionary in c.data.course:            # what the file speaks of is there
		for k: String in s.get("bring", []) + s.get("leave", []) + (s.get("order", {}) as Dictionary).keys(): if not c.data.units.has(k): no("нет машины %s" % k)
	var r := c.roster(w)
	var b := Battle.new()
	root.add_child(b)
	var t0 := Time.get_ticks_msec()
	b.setup_roster(w, int(a[2]), r)
	b.manned = false
	c.begin(b)
	print("расставлены за %d мс" % (Time.get_ticks_msec() - t0))
	for k: String in c.men:
		var e: Roster.Entry = c.men[k]
		var u: Dictionary = c.data.units[k]
		var off := e.at.distance_to(Vector2(u.at[0], u.at[1]))
		if off > 14.0: no("%s сдвинут на %.0f м: занято" % [k, off])
	if a.size() > 4:
		quit(bad)
		return
	var me: Dictionary = c.data.units[c.mine().me]
	b.bots.append(Bot.new(b.own, b.foes, b))
	b.bots[-1].told(Chapter.order(me.does if a[1] == "de" else {"do": "go", "to": [[300, -745], [240, -690]], "look": [47, -399]}))
	b.said.connect(func(t: String, _tone: String) -> void: print("%6.1f  %s" % [b.clock, t]))
	c.tasked.connect(func(t: String) -> void: print("%6.1f  ЗАДАЧА: %s" % [b.clock, t]))
	b.ended.connect(func(_won: bool) -> void: print("%6.1f  КОНЕЦ: %s" % [b.clock, c.result().title]))
	var next := 0.0
	var real := Time.get_ticks_msec()
	while b.clock < float(a[3]) and not b.over and Time.get_ticks_msec() - real < (95000 if not OS.has_environment("LONG") else 1500000):
		await physics_frame
		if b.clock >= next:
			next += 30.0
			print("%6.1f  %s" % [b.clock, "  ".join(c.men.keys().map(func(k: String) -> String:
				var t: Tank = b.made[c.men[k]]
				return "%s%s" % [k, "×" if not t.vitals.alive else "~" if t.off else ":%d,%d" % [t.position.x, t.position.z]]))])
	var lost := {"de": 0, "ru": 0}
	for k: String in c.men: if not (b.made[c.men[k]] as Tank).vitals.alive: lost[c.data.units[k].side] += 1
	print("потеряно %s, ушли %d, конец «%s», %.0f с боя за %.0f с, мимо %d" % [lost, b.gone.size(), c.end, b.clock, (Time.get_ticks_msec() - real) / 1000.0, bad])
	quit(bad)
