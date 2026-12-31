extends SceneTree
## Where the time of an ordinary fight goes, as the player has it: the scripts of a tick, the bodies, the scripts of a frame.
## godot --headless --path godot --fixed-fps 40 --script res://tests/pace.gd -- <tiger|t34> <foes> [seconds]
## or a day of the campaign: -- malinava <de|ru> [seconds]
class Watch extends Node:
	var on := {"tick": 0, "frame": 0}
	var got := {"tick": 0, "frame": 0, "ticks": 0, "frames": 0}
	var worst := 0
	var other: Watch
	func _physics_process(_dt: float) -> void:
		if other == null: on.tick = Time.get_ticks_usec()
		else:
			var d: int = Time.get_ticks_usec() - other.on.tick
			got.tick += d
			got.ticks += 1
			worst = maxi(worst, d)
	func _process(_dt: float) -> void:
		if other == null: on.frame = Time.get_ticks_usec()
		else:
			got.frame += Time.get_ticks_usec() - other.on.frame
			got.frames += 1

func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	Player.bind()
	seed(5)
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var b := Battle.new()
	root.add_child(b)
	if a[1].is_valid_int(): b.setup(w, 5, int(a[1]), a[0])
	else:
		var c := Chapter.new().setup(a[0], a[1])
		b.setup_roster(w, 5, c.roster(w))
		c.begin(b)
	b.manned = false
	var mine := Bot.new(b.own, b.foes, b)
	var first := Watch.new()
	first.process_priority = -100000
	first.process_physics_priority = -100000
	root.add_child(first)
	var last := Watch.new()
	last.process_priority = 100000
	last.process_physics_priority = 100000
	last.other = first
	root.add_child(last)
	var long := float(a[2]) if a.size() > 2 else 10.0
	for part in 4:
		last.got = {"tick": 0, "frame": 0, "ticks": 0, "frames": 0}
		last.worst = 0
		var t0 := Time.get_ticks_usec()
		var c0 := b.clock
		while b.clock < c0 + long / 4.0:
			await physics_frame
			mine.step(1.0 / 120.0)
		var g: Dictionary = last.got
		var all := float(Time.get_ticks_usec() - t0)
		print("%5.1f s: на такт скрипты %6.0f мкс (худший %5d), на кадр скрипты %6.0f мкс, всего на такт %6.0f, тактов на кадр %.1f, скорость %.1f" % [b.clock, float(g.tick) / g.ticks, last.worst, float(g.frame) / maxf(1.0, g.frames), all / g.ticks, float(g.ticks) / maxf(1.0, g.frames), absf(b.own.speed)])
	for what: String in ["_process", "_physics_process"]:
		var cost := {}
		for o: Node in root.find_children("*", "", true, false):
			if o is Watch or o.get_script() == null or not o.has_method(what): continue
			if not (o.is_processing() if what == "_process" else o.is_physics_processing()): continue
			var t := Time.get_ticks_usec()
			for i in 10: o.call(what, 0.002)
			var k: String = (o.get_script() as Script).resource_path.get_file()
			cost[k] = [float(cost.get(k, [0.0, 0])[0]) + (Time.get_ticks_usec() - t) / 10.0, int(cost.get(k, [0.0, 0])[1]) + 1]
		var all: Array = cost.keys()
		all.sort_custom(func(x: String, y: String) -> bool: return cost[x][0] > cost[y][0])
		print(what + ": ", "; ".join(all.slice(0, 14).map(func(k: String) -> String: return "%s x%d %.0f" % [k, cost[k][1], cost[k][0]])))
	quit()
