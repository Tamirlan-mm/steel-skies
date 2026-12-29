extends SceneTree
## The smoke inside the turret at set moments after a shot, from the men's seats.
## godot --path godot --fixed-fps 60 --script res://tests/air.gd -- <folder> <moment,moment>
## moments: clean, one, four, fifteen (seconds after one shot), five (the fifth in 40 s),
## lid (the same with the loader's lid open), commander, driver
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false      # needs --fixed-fps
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
	var b: Battle = m.battle
	var p: Player = b.player
	var t := b.own
	b.bots.clear()
	b.manned = false
	m.hud.visible = false
	for i in 60: await process_frame
	for what: String in a[1].split(","):
		var seat: int = {"commander": 0, "gunner": 1, "driver": 3}.get(what, 2)
		t.hatches.open("commander", false)
		t.hatches.open("loader", what == "lid")
		p.take(seat as Player.Seat)
		if seat == 1: p.sight = false
		for i in 150: await physics_frame
		p.yaw = {"commander": 0.2, "driver": 0.4}.get(what, 0.15 if what != "lid" else 0.6)
		p.pitch = {"commander": -0.55, "lid": 0.25}.get(what, -0.1)
		await process_frame
		t.set_physics_process(false)
		t.fumes = Fumes.new()
		t.fumes.hatches = 1 if what == "lid" else 0
		var shots: int = {"clean": 0, "one": 1, "four": 1, "fifteen": 1}.get(what, 5)
		for i in shots:
			t.fumes.shot(88.0)
			var wait: float = 8.0 if i < shots - 1 else {"one": 1.0, "four": 4.0, "fifteen": 15.0}.get(what, 3.0)
			for k in int(wait * 60): t.fumes.step(1.0 / 60.0)
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 3: await process_frame
		var im := root.get_texture().get_image()
		im.save_png("%s/air_%s.png" % [a[0], what])
		print("%s: haze %.2f, plume %.3f, %d ppm" % [what, t.fumes.haze, t.fumes.plume, int(t.fumes.co)])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		t.set_physics_process(true)
	quit()
