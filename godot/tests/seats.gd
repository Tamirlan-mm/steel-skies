extends SceneTree
## One battle, a picture from each seat of the player's tank: what he sees as he sits down there.
## godot --path godot --fixed-fps 30 --script res://tests/seats.gd -- <folder> <places, by comma: 0 1 2 3 4, o = lid open, z = leaning in, g = glasses, f = from the sights, l r = the drive turning the turret, +N/-N degrees aside, vN down> [--t34] [--best]
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false          # no picture until the moment is set; needs --fixed-fps
	root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 2 if "--best" in a else 0
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	b.manned = false
	physics_frame.connect(func() -> void: p._nod(1.0 / 120.0))     # the head still hangs on its neck: or it stays thrown aside, and the sight is black
	for q: Tank in b.foes: q.orders = Orders.new()
	var sp := b._clear_spot(Vector2(-60, -20))
	b.own.place(sp.x, sp.y, 0.6)
	b.own.orders.hold_gun = true
	m.hud.help = false
	for i in 200: await physics_frame
	var no := 0
	for what: String in a[1].split(","):
		var s := int(what[0])
		for r: String in b.own.hatches.of: b.own.hatches.open(r, false)
		p.take(s as Player.Seat)
		p._near = "z" in what or "g" in what
		if "f" in what: p.sight = false
		p.up = "o" in what
		if "o" in what:
			b.own.hatches.open(Player.ROLES[s], true)
			b.own.hatches.k[b.own.hatches.of[Player.ROLES[s]]] = 1.0
			b.own.hatches.out[Player.ROLES[s]] = true
		for i in 60: await process_frame
		var by := RegEx.create_from_string("[+-]\\d+").search(what)
		if by != null: p.yaw -= deg_to_rad(by.get_string().to_int())
		by = RegEx.create_from_string("v\\d+").search(what)
		if by != null: p.pitch = -deg_to_rad(by.get_string().substr(1).to_int())
		for i in 45: await process_frame
		# l, r: his foot on the pedal of the turret's drive
		if "l" in what or "r" in what:
			b.own.orders.hold_gun = false
			b.own.orders.by_hand = true
		for i in (40 if "l" in what or "r" in what else 0):
			p.lay.x = b.own.turret_yaw + (0.29 if "l" in what else -0.29)
			b.own.orders.lay = p.lay
			await process_frame
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/seat_%02d_%s.png" % [a[0], no, what])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		no += 1
		print("picture ", what, " eye ", (b.own_view.global_transform.affine_inverse() * p.cam.global_position).snapped(Vector3.ONE * 0.001), " turret ", snappedf(b.own.turret_vel, 0.001), " foot ", b.own_view.get("_foot"), " s ", Time.get_ticks_msec() / 1000)
	quit()
