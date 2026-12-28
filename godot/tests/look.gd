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
	m.menu.quality = 1
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	print("loaded ", Time.get_ticks_msec() - z)
	var b: Battle = m.battle
	var p: Player = b.player
	b.bot = null
	b.manned = false
	m.hud.help = what == "help"
	var t := b.tiger
	var far := {"marks": 16.0, "burst": 60.0, "end": 60.0, "sight": 300.0, "lean": 300.0, "glass": 300.0, "ride": 300.0, "near": 300.0}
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
			var c := home + Vector3(sin(y), 0, cos(y)) * float(far.get(what, 200.0))
			c.y = b.world.ground.height(c.x, c.z)
			if maxf(absf(c.x), absf(c.z)) < 390.0 and b.sees(home + Vector3.UP * 2.4, c + Vector3.UP * 0.4) and b.world.leaves(home + Vector3.UP * 2.4, c + Vector3.UP * 1.5) == 0.0 and b.world.scenery.wall_hit(c + Vector3(-6, 1, -6), c + Vector3(6, 1, 6)).is_empty():
				q = c
				face = y
				break
	t.place(home.x, home.z, face)
	b.foe.place(q.x, q.z, face + 1.9)
	for i in 100:
		await process_frame
		if i % 20 == 0: print("settle ", i, " ", Time.get_ticks_msec() - z, " proc ", Performance.get_monitor(Performance.TIME_PROCESS), " phys ", Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS))
	var seats := {"commander": 0, "glass": 0, "closed": 0, "gunner": 1, "sight": 1, "lean": 1, "loader": 2, "driver": 3, "radio": 4, "bow": 4, "shot": 1, "ride": 1, "near": 1}
	p.take(int(seats.get(what, 0)) as Player.Seat)
	if what in ["gunner", "radio"]: p.sight = false
	if what == "closed": b.tiger.hatches.open("commander", false)
	if what == "closed": p.up = false
	if what in ["lean", "glass", "near"]: Input.action_press("zoom")
	var aim := Bot.middle(b.foe)
	t.orders.by_hand = false
	t.orders.hold_gun = false
	p.hand = snappedf(t.position.distance_to(b.foe.position), 50.0)
	b.crew.wrong = 0.0
	for i in 700:
		await physics_frame
		t.orders.aim = aim
	if what in ["commander", "glass", "closed"]:
		for i in 4:
			await process_frame
			var d := (aim - p.cam.global_position).normalized()
			p.yaw = atan2(d.x, d.z)
			p.pitch = asin(d.y) - (0.05 if what == "commander" else 0.0)
	# the gun as a gunner would have it: the tip of the triangle on the middle of the target
	if p.sight and p.seat == Player.Seat.GUNNER:
		for i in 60:
			await physics_frame
			await process_frame
			var off := p.cam.unproject_position(aim) - p.cam.unproject_position(p.fall)
			var per := root.get_visible_rect().size.y / deg_to_rad(p.cam.fov)
			t.orders.by_hand = true
			t.orders.lay = Vector2(t.turret_yaw, t.gun_pitch) + Vector2(-off.x, -off.y) / per
			p.lay = t.orders.lay
	match what:
		"ride":
			# as the hull throws him half way through a bump
			p.set_physics_process(false)
			p._off = p.cam.global_basis * Vector3(0.0030, 0.0014, 0.001)
			p._off_was = p._off
			b.set_physics_process(false)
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
	print("range set %.0f, true %.0f" % [p.hand, t.position.distance_to(b.foe.position)])
	root.get_texture().get_image().save_png("%s/look_%s.png" % [a[0], what])
	# where he is on it, and a close look there
	var mid := Bot.middle(b.foe)
	var at := p.cam.unproject_position(mid)
	print("foe on screen %s, behind %s, sees %s, eye %s, foe %s" % [at, p.cam.is_position_behind(mid), b.sees(p.cam.global_position, mid), p.cam.global_position, mid])
	at *= root.size.x / root.get_visible_rect().size.x
	var near := Rect2i(Vector2i(at) - Vector2i(80, 45), Vector2i(160, 90)).intersection(Rect2i(Vector2i.ZERO, root.size))
	if near.has_area():
		var im := root.get_texture().get_image().get_region(near)
		im.resize(near.size.x * 6, near.size.y * 6, Image.INTERPOLATE_NEAREST)
		im.save_png("%s/near_%s.png" % [a[0], what])
	print("done")
	quit()
