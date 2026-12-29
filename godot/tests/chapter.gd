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
	var names := {}
	for k: String in c.men: names[b.made[c.men[k]]] = k
	b.filmed.connect(func(i: int) -> void:
		var f: Dictionary = b.reel[i]
		var by: Tank = f.shooter
		var at: Vector3 = f.target.position
		print("%6.1f  ПОДБИТ %s: %s, %.0f м, %s, стрелял %.1f м/с, цель %.1f м/с, осталось с каждой стороны %s" % [b.clock, names[f.target], names.get(by, "?"), by.position.distance_to(at) if by else -1.0, f.why, by.speed if by else 0.0, (f.target as Tank).speed, [b.friends.filter(func(t: Tank) -> bool: return t.alive()).size() + int(b.own.alive()), b.foes.filter(func(t: Tank) -> bool: return t.alive()).size()]]))
	var next := 0.0
	var watch := OS.get_environment("WATCH")      # one of them: what goes on in his head
	var real := Time.get_ticks_msec()
	while b.clock < float(a[3]) and not b.over and Time.get_ticks_msec() - real < (95000 if not OS.has_environment("LONG") else 1500000):
		await physics_frame
		if watch != "" and Engine.get_physics_frames() % 240 == 0: _spy(b, b.made[c.men[watch]])
		if b.clock >= next:
			next += 30.0
			print("%6.1f  %s" % [b.clock, "  ".join(c.men.keys().map(func(k: String) -> String:
				var t: Tank = b.made[c.men[k]]
				return "%s%s" % [k, "×" if not t.vitals.alive else "~" if t.off else ":%d,%d" % [t.position.x, t.position.z]]))])
	var lost := {"de": 0, "ru": 0}
	for k: String in c.men: if not (b.made[c.men[k]] as Tank).vitals.alive: lost[c.data.units[k].side] += 1
	print("потеряно %s, ушли %d, конец «%s», %.0f с боя за %.0f с, мимо %d" % [lost, b.gone.size(), c.result().title if b.over else "", b.clock, (Time.get_ticks_msec() - real) / 1000.0, bad])
	quit(bad)


func _spy(b: Battle, t: Tank) -> void:
	for o: Bot in b.bots: if o.me == t:
		print("        башня %.2f из %.2f по %.1f°/с, %d об/мин, ствол %.3f, заклинило %d, рядом: %s" % [t.turret_yaw, t.turret_yaw + t.to_go(), rad_to_deg(t.traverse_top()), t.revs, t.gun_pitch, t.vitals.works.jam, ", ".join(b.tanks.filter(func(q: Tank) -> bool: return q != t and not q.off and q.position.distance_to(t.position) < 25.0).map(func(q: Tank) -> String: return "%s %.0f м, %.1f м/с" % [b.made.find_key(q).name, q.position.distance_to(t.position), q.speed]))])
		print("        %5.1f (%.0f, %.0f) %.1f м/с газ %.1f руль %.1f | цель %s видит %s знает %s заслон %.1f навёлся %.1f | стой %.1f езжай %.1f назад %.1f вперёд %.1f | путь %s спит %.0f заряжен %.1f | гусеницы %s пушка %s чинят «%s» потрясён %.1f ждёт %s" % [b.clock, t.position.x, t.position.z, t.speed, t.orders.throttle, t.orders.steer, "%.0f м" % o.foe.position.distance_to(t.position) if o.foe else "нет", o.crew.seen, o.crew.knows(), o.crew.masked, o.crew.on_target, o._halt, o._move, o._back, o._ahead, "%.0f,%.0f" % [o.goal.x, o.goal.z] if o.goal != Vector3.INF else "нет", o.asleep, t.reload, t.vitals.ok.tracks, not o.toothless(), t.vitals.works.job(), o._shaken, o.hold])
