extends SceneTree
## What a fight with many tanks costs, piece by piece, µs a tick.
## godot --headless --path godot --fixed-fps 30 --script res://tests/cost.gd -- <chapter> <side> [seconds]
func _initialize() -> void: _run()

func _took(what: Callable, times := 40) -> float:
	var t := Time.get_ticks_usec()
	for i in times: what.call()
	return float(Time.get_ticks_usec() - t) / times

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	Player.bind()
	seed(1)
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var c := Chapter.new().setup(a[0], a[1])
	var b := Battle.new()
	root.add_child(b)
	b.setup_roster(w, 1, c.roster(w))
	b.manned = false
	c.begin(b)
	var t0 := Time.get_ticks_msec()
	while b.clock < (float(a[2]) if a.size() > 2 else 6.0): await physics_frame
	print("мс на такт: %.2f, танков на поле %d" % [(Time.get_ticks_msec() - t0) / (b.clock * 120.0), b.tanks.filter(func(t: Tank) -> bool: return not t.off).size()])
	var dt := 1.0 / 120.0
	var on := b.tanks.filter(func(t: Tank) -> bool: return not t.off)
	print("tank._physics_process, все  %6.0f" % _took(func() -> void: for t: Tank in on: t._physics_process(dt)))
	for part: Array in [["works", func(t: Tank) -> void: t.vitals.works.step(dt, 0.5, true)], ["vitals", func(t: Tank) -> void: t.vitals.step(dt, t.orders)], ["burn", func(t: Tank) -> void: t.burn.step(dt)],
			["normal", func(t: Tank) -> void: t.ground.normal(t.position.x, t.position.z, 2.5)], ["height", func(t: Tank) -> void: t.ground.height(t.position.x, t.position.z)], ["surface", func(t: Tank) -> void: t.ground.surface(t.position.x, t.position.z)]]:
		print("  %-10s %6.0f" % [part[0], _took(func() -> void: for t: Tank in on: (part[1] as Callable).call(t))])
	print("bots                        %6.0f" % _took(func() -> void: for q: Bot in b.bots: q.step(dt), 120))
	var q0: Bot = b.bots[0]
	print("  одно sees                 %6.0f" % _took(func() -> void: b.sees(q0.crew.eye(), Crew.middle(b.own))))
	print("    look                    %6.0f" % _took(func() -> void: w.ground.look(q0.crew.eye(), Vector3(0.7, 0, 0.7), 800.0)))
	print("    blocked                 %6.0f" % _took(func() -> void: w.scenery.blocked(q0.crew.eye(), Crew.middle(b.own))))
	print("    hedged                  %6.0f" % _took(func() -> void: w.hedged(q0.crew.eye(), Crew.middle(b.own))))
	print("    leaves                  %6.0f" % _took(func() -> void: w.leaves(q0.crew.eye(), Crew.middle(b.own))))
	print("    veiled                  %6.0f" % _took(func() -> void: w.ground.veiled(q0.crew.eye(), Crew.middle(b.own))))
	print("  одно free_way             %6.0f" % _took(func() -> void: b.free_way(q0.me, 1.0, 1.0)))
	print("_brush                      %6.0f" % _took(func() -> void: for t: Tank in b.tanks: b._brush(t, dt)))
	print("battle._process             %6.0f" % _took(func() -> void: b._process(0.03)))
	print("battle._physics_process     %6.0f" % _took(func() -> void: b._physics_process(dt)))
	print("shells.step                 %6.0f" % _took(func() -> void: b.shells.step(dt)))
	for part: Array in [["_springs", func(t: Tank) -> void: t._springs(dt)], ["_drive", func(t: Tank) -> void: t._drive(dt, t.ground.surface(t.position.x, t.position.z))], ["_lay_gun", func(t: Tank) -> void: t._lay_gun(dt)], ["_air", func(t: Tank) -> void: t._air(dt)], ["gauges", func(t: Tank) -> void: t.gauges.step(t, dt)], ["loader", func(t: Tank) -> void: if t.loader: t.loader.step(dt)], ["_mg", func(t: Tank) -> void: t._machine_guns(dt)]]:
		print("  %-10s %6.0f" % [part[0], _took(func() -> void: for t: Tank in on: (part[1] as Callable).call(t))])
	for t: Tank in b.tanks: t.set_physics_process(false)
	b.set_physics_process(false)
	var before := Time.get_ticks_msec()
	for i in 120: await physics_frame
	print("без нас, мс на такт: %.2f" % ((Time.get_ticks_msec() - before) / 120.0))
	for t: Tank in b.tanks: t.set_off(true)
	before = Time.get_ticks_msec()
	for i in 120: await physics_frame
	print("и без тел: %.2f" % ((Time.get_ticks_msec() - before) / 120.0))
	print("views                       %6.0f" % _took(func() -> void: for t: Tank in on: b.views[t]._process(0.03)))
	print("Performance: физика %.1f мс, кадр %.1f мс" % [Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0])
	quit()
