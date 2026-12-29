extends SceneTree
## Everything inside that can be broken is broken; a picture from each place.
## godot --path godot --fixed-fps 30 --script res://tests/broken.gd -- <folder> <places as in seats.gd: 0..4, f from the sight, +N/-N degrees aside, vN down, c: the sight only cracked> [--t34]
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false          # no picture until the moment is set; needs --fixed-fps
	root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	b.manned = false
	for q: Tank in b.foes: q.orders = Orders.new()
	var sp := b._clear_spot(Vector2(-60, -20))
	b.own.place(sp.x, sp.y, 0.6)
	b.own.orders.hold_gun = true
	m.hud.help = false
	for i in 60: await physics_frame
	var f := b.own.vitals.fittings
	for k: String in f.of:
		if f.of[k][0] != "lamp" or k == "lamp_front": f.state[k] = 2 if f.of[k][0] != "glass" or k.to_int() % 2 == 0 else 1
	for box: Internals.Box in Internals.build(b.own.spec):
		if box.kind in ["breech", "traverse", "elevation", "transmission", "ammo"]:
			b.own.vitals.film = {"yaw": 0.0, "at": box.pos, "dir": Vector3(0.7 if box.pos.x < 0.0 else -0.7, -0.2, -0.3).normalized(), "rays": []}
			f.scar(box.pos + Vector3(-signf(box.pos.x + 0.01) * box.half.x, box.half.y * 0.4, 0.0), Vector3(signf(box.pos.x + 0.01), -0.2, 0.2), box.turret, 0.2, box.kind)
	for k: String in ["radio", "board", "gyro"]:
		if f.of.has(k): f.scar(f.of[k][2], Vector3(0.5, -0.1, 0.8), f.of[k][1], 0.18, k)
	var no := 0
	for what: String in a[1].split(","):
		p.take(int(what[0]) as Player.Seat)
		p.up = false
		if "f" in what: p.sight = false
		f.state.sight = 1 if "c" in what else 2
		for i in 60: await process_frame
		var by := RegEx.create_from_string("[+-]\\d+").search(what)
		if by != null: p.yaw -= deg_to_rad(by.get_string().to_int())
		by = RegEx.create_from_string("v\\d+").search(what)
		if by != null: p.pitch = -deg_to_rad(by.get_string().substr(1).to_int())
		for i in 40: await process_frame
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/broken_%02d_%s.png" % [a[0], no, what])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		no += 1
		print("picture ", what, " s ", Time.get_ticks_msec() / 1000, " scars ", f.scars.size(), " lamps ", b.own_view.ruin.lamps())
	quit()
