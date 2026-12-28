extends SceneTree
## The real game, main scene and all, held still in set moments for a picture.
## godot --path godot --script res://tests/look.gd -- <folder> <moment>
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var what: String = a[1]
	var z := Time.get_ticks_msec()
	# no picture until the moment is set; needs --fixed-fps
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	root.add_child(m)
	m.menu.quality = 1
	while m.battle == null or m.hud == null: await process_frame
	print("loaded ", Time.get_ticks_msec() - z)
	var b: Battle = m.battle
	var p: Player = b.player
	b.bot = null
	b.manned = false
	m.hud.help = what == "help"
	var t := b.tiger
	var far := {"sight": 420.0, "outside": 170.0, "marks": 16.0, "shot": 300.0, "driver": 200.0, "commander": 200.0, "help": 200.0, "gunner": 200.0, "burst": 60.0, "zoom": 420.0, "end": 60.0}
	# somewhere at that range that can be seen from the turret
	var face := 2.4
	var q := Vector3.ZERO
	var home := Vector3(-60, 0, -20)
	for k in 400:
		if k > 0: home = Vector3(randf_range(-300, 300), 0, randf_range(-300, 300)) if q == Vector3.ZERO else home
		if q != Vector3.ZERO: break
		var spot := b._clear_spot(Vector2(home.x, home.z))
		home = Vector3(spot.x, b.world.ground.height(spot.x, spot.y), spot.y)
		for i in 24:
			var y := i * TAU / 24.0
			var c := home + Vector3(sin(y), 0, cos(y)) * float(far[what])
			c.y = b.world.ground.height(c.x, c.z)
			if maxf(absf(c.x), absf(c.z)) < 390.0 and b.sees(home + Vector3.UP * 2.4, c + Vector3.UP * 0.8) and b.world.scenery.wall_hit(c + Vector3(-6, 1, -6), c + Vector3(6, 1, 6)).is_empty():
				q = c
				face = y
				break
	t.place(home.x, home.z, face)
	b.foe.place(q.x, q.z, face + 1.9)
	for i in 100:
		await process_frame
		if i % 20 == 0: print("settle ", i, " ", Time.get_ticks_msec() - z, " proc ", Performance.get_monitor(Performance.TIME_PROCESS), " phys ", Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS))
	p.yaw = t.heading()
	p.pitch = -0.1
	match what:
		"sight", "zoom", "shot":
			p.sight = true
			p.zoom = what == "zoom"
			if what == "zoom": Input.action_press("zoom")
		"driver": p.seat = Player.Seat.DRIVER
		"gunner": p.seat = Player.Seat.GUNNER
		"commander": p.seat = Player.Seat.COMMANDER
	var aim := Bot.middle(b.foe)
	for i in 4:
		await process_frame
		var d := (aim - p.cam.global_position).normalized()
		p.yaw = atan2(d.x, d.z)
		p.pitch = asin(d.y)
	b.manned = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	for i in 3: await process_frame
	b.manned = false
	t.orders.aim = p.target
	t.orders.hold_gun = false
	for i in 400:
		await physics_frame
		t.orders.aim = aim
	match what:
		"marks", "burst":
			for k in 5:
				var from := t.position + Vector3(randf_range(-2, 2), 2.0, randf_range(-2, 2))
				var to := b.foe.position + b.foe.basis * Vector3(randf_range(-0.8, 0.8), randf_range(0.9, 2.2), randf_range(-2.0, 2.0))
				b.foe.vitals.rng.seed = k
				var r := {"pos": from, "dir": (to - from).normalized(), "shell": t.spec.shells[["AP", "HE", "AP", "AP", "APCR"][k]], "type": "AP", "shooter": t, "bore": (to - from).normalized()}
				b.shells.fire(r)
			for i in (30 if what == "burst" else 60): await physics_frame
			if what == "marks":
				m.hud.visible = false
				for c: Node in b.effects.get_children(): if c is GPUParticles3D: c.queue_free()
				var d := (b.foe.position + Vector3.UP * 1.4 - (t.position + Vector3.UP * 3.0)).normalized()
				p.yaw = atan2(d.x, d.z)
				p.pitch = asin(d.y)
				p.set_process(false)
				p.cam.fov = 40
				p.cam.look_at_from_position(b.foe.position + b.foe.basis * Vector3(6.0, 2.2, 1.0), b.foe.position + Vector3.UP * 1.3)
		"shot":
			t.reload = 0.0
			t.try_fire()
			for i in 6: await physics_frame
		"end":
			b.over = true
			b.won = true
			b.tally = {"shots": 5, "hits": 3, "pens": 2, "taken": 1}
			m.hud.result = "Победа"
	print("set ", Time.get_ticks_msec() - z)
	RenderingServer.render_loop_enabled = true
	root.disable_3d = false
	for i in (5 if what in ["shot", "burst"] else 2):     # the clouds move only on drawn frames
		await process_frame
		print("drawn ", Time.get_ticks_msec() - z)
	var t0 := Time.get_ticks_msec()
	await process_frame
	print("frame ", Time.get_ticks_msec() - t0, " ms, draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), ", tris ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	print("range %.0f, foe under the cross %s, target %s, foe %s, yaw err %.4f" % [p.range_now(), p.over_foe, p.target, b.foe.position, 0.0])
	root.get_texture().get_image().save_png("%s/look_%s.png" % [a[0], what])
	print("done")
	quit()
