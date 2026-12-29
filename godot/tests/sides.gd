extends SceneTree
## Two sides with several tanks each, nobody at the keyboard. Holds: every one of them has somebody of the
## other side to look for, none shoots at his own or drives into them, the fight ends when one side is gone
## (not when our tank is), and tanks that come later join in.
## godot --headless --path godot --fixed-fps 30 --script res://tests/sides.gd -- <seed> <seconds> <ours: t34,tiger,...> <theirs> [later: how many come after 40 s] [quiet: ours sits still]
var bad := 0


func _initialize() -> void: _run()


func _fault(s: String) -> void:
	bad += 1
	print("  <<< ", s)


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var secs := float(a[1])
	await process_frame
	Player.bind()
	seed(int(a[0]))
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var r := Roster.new()
	for id: String in a[2].split(","): r.add(id, 0)
	for id: String in a[3].split(","): r.add(id, 1)
	r.tanks[0].men = {"commander": "me", "gunner": "other"}
	var later := int(a[4]) if a.size() > 4 else 0
	r.coming[1] = later
	var b := Battle.new()
	root.add_child(b)
	b.setup_roster(w, int(a[0]), r)
	b.manned = false
	var mine: Bot = null if a.size() > 5 else Bot.new(b.own, b.foes, b)
	var ended := [0, false]
	b.ended.connect(func(won: bool) -> void:
		ended[0] += 1
		ended[1] = won)
	b.said.connect(func(t: String, _tone: String) -> void: print("%6.1f  %s" % [b.clock, t]))
	b.shells.impact.connect(func(kind: String, i: Dictionary) -> void:
		if kind != "tank" or not (i.shell.shell as Dictionary).has("caliber"): return
		var by: Tank = i.shell.shooter
		print("%6.1f    %d (%s) -> %d (%s): %s" % [b.clock, b.tanks.find(by), by.id, b.tanks.find(i.target), i.target.id, i.result.result])
		if by.team == i.target.team and i.shell.bounces == 0: _fault("по своему"))
	for i in b.tanks.size(): print("  %d %s, сторона %d, %s, смотрит %.2f" % [i, b.tanks[i].id, b.tanks[i].team, Vector2i(b.tanks[i].position.x, b.tanks[i].position.z), b.tanks[i].heading()])
	var close := {}
	var next := 0.0
	var stop := secs
	var t0 := Time.get_ticks_msec()
	while b.clock < stop:
		await physics_frame
		if b.over: stop = minf(stop, b.clock + 5.0)
		elif mine != null: mine.step(1.0 / 120.0)
		if later > 0 and b.clock > 40.0:
			later -= 1
			var e := Roster.Entry.new()
			e.id = "t34" if later % 2 else "tiger"
			e.team = 1
			e.at = b._clear_spot(Vector2(0, -330 + 60 * later))
			e.hint = {"do": "go", "to": Vector2(0, 0)}
			var ms := Time.get_ticks_msec()
			var t := b.reinforce(e)
			print("%6.1f  подошёл %s на %s за %d мс" % [b.clock, t.id, Vector2i(t.position.x, t.position.z), Time.get_ticks_msec() - ms])
			if t.position.distance_to(Vector3(e.at.x, t.position.y, e.at.y)) > 0.1: _fault("стоит не там")
			if not b.shells.tanks.has(t) or b.bots[-1].me != t: _fault("не в бою")
			for c: Crew in b.crews: if c.me.team == 0 and not c.sights.has(t): _fault("о нём не знают")
		for t: Tank in b.tanks: for o: Tank in b.tanks:
			if b.tanks.find(t) >= b.tanks.find(o) or t.team != o.team or not t.alive() or not o.alive(): continue
			if t.position.distance_to(o.position) < 6.0 and absf(t.speed) + absf(o.speed) > 0.5:
				var k := [t, o]
				close[k] = float(close.get(k, 0.0)) + 1.0 / 120.0
		if b.clock >= next:
			next += 30.0
			print("%6.1f  %s" % [b.clock, "  ".join(b.tanks.map(func(t: Tank) -> String: return "%d:%s%s" % [b.tanks.find(t), Vector2i(t.position.x, t.position.z), "" if t.alive() else "x"]))])
	for k: Array in close: print("  свои рядом: %d и %d, %.1f с" % [b.tanks.find(k[0]), b.tanks.find(k[1]), close[k]])
	var left := [0, 0]
	for t: Tank in b.tanks: if t.alive(): left[t.team] += 1
	print("осталось %s, over %s, won %s, ended %s, done %s, %.0f s, %s, real %.0f s" % [left, b.over, b.won, ended, b.done(), b.clock, b.tally, (Time.get_ticks_msec() - t0) / 1000.0])
	if b.over != (left[0] == 0 or left[1] == 0 and b.coming[1] == 0): _fault("конец не тот")
	if b.over and (ended[0] != 1 or ended[1] != (left[1] == 0)): _fault("об исходе сказано не так: %s" % [ended])
	print("ошибок ", bad)
	quit()
