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
	m.menu.tank = "tiger"
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	print("loaded ", Time.get_ticks_msec() - z)
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	for q0: Tank in b.foes: q0.orders = Orders.new()
	b.manned = false
	physics_frame.connect(func() -> void: p._nod(1.0 / 120.0))     # the head still hangs on its neck
	m.hud.help = what == "help"
	m.hud.bare = "--clean" in a          # the glasses and the tank, not a word
	var t := b.own
	var far := {"marks": 16.0, "burst": 60.0, "end": 60.0, "sight": 300.0, "mg": 400.0, "kick": 300.0, "still": 300.0, "glare": 300.0, "edge": 300.0, "lean": 300.0, "glass": 300.0, "ride": 300.0, "near": 300.0}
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
			if b.world.inside(c.x, c.z, 60.0) and b.sees(home + Vector3.UP * 2.4, c + Vector3.UP * 0.4) and b.world.leaves(home + Vector3.UP * 2.4, c + Vector3.UP * 1.5) == 0.0 and b.world.scenery.wall_hit(c + Vector3(-6, 1, -6), c + Vector3(6, 1, 6)).is_empty():
				q = c
				face = y
				break
	t.place(home.x, home.z, face)
	b.foe.place(q.x, q.z, face + 1.9)
	for i in 100:
		await process_frame
		if i % 20 == 0: print("settle ", i, " ", Time.get_ticks_msec() - z, " proc ", Performance.get_monitor(Performance.TIME_PROCESS), " phys ", Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS))
	var seats := {"commander": 0, "glass": 0, "closed": 0, "gunner": 1, "sight": 1, "mg": 1, "kick": 1, "still": 1, "glare": 1, "edge": 1, "lean": 1, "loader": 2, "driver": 3, "radio": 4, "bow": 4, "shot": 1, "ride": 1, "near": 1, "fumes": 0, "candle": 0, "bush": 2, "hedge": 0, "inwards": 2, "blast": 0, "help": 2}
	p.take(int(seats.get(what, 0)) as Player.Seat)
	if what in ["gunner", "radio"]: p.sight = false
	if what == "closed": b.own.hatches.open("commander", false)
	if what == "closed": p.up = false
	if what in ["lean", "glass", "near"]: Input.action_press("zoom")
	var aim := Bot.middle(b.foe)
	t.orders.by_hand = false
	t.orders.hold_gun = false
	p.hand = snappedf(t.position.distance_to(b.foe.position), 50.0)
	b.crew.wrong = 0.0
	if what == "mg":
		p.on_mg = true
		p.mg_hand = snappedf(t.position.distance_to(b.foe.position), 25.0)
	t.turret_yaw = t.lay_solution(aim, 800.0).yaw        # a turn of the turret takes a minute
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
	var from_side := func(at: Vector3, to: Vector3, fov: float) -> void:
		m.hud.visible = false
		p.set_process(false)
		p.head_out()
		p.cam.fov = fov
		p.cam.look_at_from_position(b.own_view.global_transform * at, b.own_view.global_transform * to)
	match what:
		"mg":
			# a burst with the triangle on the target: how far off its middle goes by
			var ends: Array = []
			t.mg_fired.connect(func(_r: Dictionary) -> void: ends.append(b._bullets[-1].at if not b._bullets.is_empty() else Vector3.INF))
			for i in 240:
				t.orders.coax = true
				await physics_frame
			t.orders.coax = false
			var sum := Vector3.ZERO
			for e: Vector3 in ends: sum += p.cam.global_basis.inverse() * (e - p.cam.global_position) / ends.size()
			var mid := p.cam.global_basis.inverse() * (aim - p.cam.global_position)
			print("burst of %d, %.0f m: off the point aimed at by %.2f m right, %.2f m up" % [ends.size(), mid.length(), sum.x / sum.z * mid.z - mid.x, sum.y / sum.z * mid.z - mid.y])
		"fumes", "candle", "inwards":
			t.fumes.haze = 0.8
			t.hatches.open("loader", true)
			if what == "candle": t.orders.smoke = true
			else:
				t.reload = 0.0
				t.try_fire()
			for i in 6: await process_frame
			# smoke lives only on drawn frames: draw them small, with the land put away
			var seen: Array = b.world.get_children().filter(func(o: Node) -> bool: return o is Node3D and o.visible and not o is Light3D)
			for o: Node3D in seen: o.visible = false
			root.scaling_3d_scale = 0.1
			root.disable_3d = false
			RenderingServer.render_loop_enabled = true
			Engine.time_scale = 2.0 if what == "candle" else 1.0
			var t1 := Time.get_ticks_msec()
			for i in {"fumes": 95, "inwards": 70, "candle": 200}[what]:
				t.orders.throttle = 0.9 if i > 30 and what == "fumes" else 0.0
				await process_frame
			print("smoke frames ", Time.get_ticks_msec() - t1)
			Engine.time_scale = 1.0
			for o: Node3D in seen: o.visible = true
			root.scaling_3d_scale = 1.0
			if what == "inwards":
				p.yaw += PI * 0.5
			else: from_side.call(Vector3(7.5, 3.0, -6.0) if what == "fumes" else Vector3(16, 6, -14), Vector3(0, 2.0, -0.5) if what == "fumes" else Vector3(0, 1.5, 10), 45.0)
		"bush", "hedge":
			# into the nearest hedge, and stop half way
			var best: Dictionary = {}
			for c: Vector2i in b.world.growth._bushes:
				for q2: Dictionary in b.world.growth._bushes[c]:
					if b.world.inside(q2.at.origin.x, q2.at.origin.z, 60.0) and (best.is_empty() or q2.at.origin.distance_to(t.position) < best.at.origin.distance_to(t.position)): best = q2
			var way := Vector3(sin(face), 0, cos(face))
			var to: Vector3 = best.at.origin
			b.world.scenery.set_block_signals(true)
			t.place(to.x - way.x * 1.0, to.z - way.z * 1.0, face)
			for i in 30: await physics_frame
			b.world.crush(t.transform, Vector2(1.75, 3.0), 1.0)
			for i in 12: await process_frame
			if what == "hedge": from_side.call(Vector3(6.5, 3.2, 7.5), Vector3(0, 1.2, 0.5), 50.0)
			else:
				await process_frame
				p.yaw += 0.9
				p.pitch = -0.25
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
		"shot", "blast":
			t.reload = 0.0
			t.try_fire()
			for i in 6: await physics_frame
		"glare", "edge":
			# the sun brought down into the field, or just over its rim
			var f := p.cam.global_basis
			var by := deg_to_rad(12.0) * (Vector2(-0.42, 0.55) if what == "glare" else Vector2(-0.5, 1.12))
			var to_sun := (-f.z + f.x * tan(by.x) + f.y * tan(by.y)).normalized()
			b.world.sun.global_basis = Basis.looking_at(-to_sun, Vector3.UP)
			for i in 30: await process_frame
		"still":
			# time stopped with a round on its way, seen from the free camera beside it
			t.reload = 0.0
			t.try_fire()
			while b.shells.live.is_empty() or float(b.shells.live[0].travel) < 90.0: await physics_frame
			m.fly(true)
			var s0: Dictionary = b.shells.live[0]
			var n0: Vector3 = s0.vel.normalized()
			var side := n0.cross(Vector3.UP).normalized()
			var drawn: Vector3 = s0.pos + s0.vel * b._ahead        # it is drawn between two steps of the reckoning
			m.wing.look_from(drawn + n0 * 1.1 + side * 1.2 + Vector3.UP * 0.35, drawn - n0 * 0.6)
			for i in 3: await process_frame
		"kick":
			# his own shot in the glass, frame by frame
			RenderingServer.render_loop_enabled = true
			root.disable_3d = false
			await process_frame
			t.reload = 0.0
			t.try_fire()
			# smoke lives only on drawn frames: between the pictures they are drawn small, without the land
			var land: Array = b.world.get_children().filter(func(o: Node) -> bool: return o is Node3D and o.visible and not o is Light3D)
			for i in 22:
				var keep := i in [1, 3, 6, 11, 21]
				for o: Node3D in land: o.visible = keep
				root.scaling_3d_scale = 0.35 if keep else 0.06
				await process_frame
				if keep: root.get_texture().get_image().save_png("%s/kick_%02d.png" % [a[0], i])
			print("kicked ", Time.get_ticks_msec() - z)
		"menu": m.pause(true)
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
