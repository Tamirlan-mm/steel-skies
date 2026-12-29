extends SceneTree
## Pictures of the hangar. godot --path godot --fixed-fps 60 --script res://tests/hall.gd -- <folder> <look> ...
func _initialize() -> void: _run()

func _run() -> void:
	var a := PackedStringArray()      # --data=: where the project has no models, the packs of a finished game
	for q in OS.get_cmdline_user_args():
		if q == "--clean": continue
		if not q.begins_with("--data="): a.append(q)
		else: Packs.mount([q.trim_prefix("--data=")])
	root.disable_3d = true          # nothing is drawn until the picture is set; needs --fixed-fps
	await process_frame
	Player.bind()
	var h := Hangar.new()
	root.add_child(h)
	h.setup()
	root.msaa_3d = Viewport.MSAA_2X
	h.touched = true
	h.hall.settle(2 if a.size() > 2 and a[2] != "nofog" else 1)
	var page := HangarUi.new().setup(h)
	var glass := CanvasLayer.new()
	root.add_child(glass)
	glass.add_child(page)
	var what: String = a[1]
	var own := ""
	if "--clean" in OS.get_cmdline_user_args(): glass.visible = false          # the tank alone
	if what.begins_with("t34_"):      # the same looks at the other tank
		own = "t34_"
		what = what.trim_prefix("t34_")
		h.stand("t34")
		page._card_for()
	match what:
		"back": h.yaw = 3.6; h.pitch = -0.35; h.away = 6.0
		"kit_l": h.yaw = 1.15; h.pitch = -0.42; h.away = 3.4; h.aim = Vector3(0.6, 1.3, -0.3)
		"kit_r": h.yaw = -1.15; h.pitch = -0.42; h.away = 3.4; h.aim = Vector3(-0.6, 1.3, -0.3)
		"kit_b": h.yaw = 3.5; h.pitch = -0.4; h.away = 3.4; h.aim = Vector3(0, 1.3, -1.6)
		"side": h.yaw = 1.62; h.pitch = -0.05; h.away = 6.5
		"near": h.yaw = 0.35; h.pitch = -0.2; h.away = 1.2; h.aim = Vector3(0.4, 1.6, 2.0)
		"jam":
			h.yaw = 0.9
			h.pitch = -0.5
			h.away = 2.0
			h.aim = Vector3(0.5, 2.0, 1.2)
			h.open_lids(true)
		"right":
			h.yaw = -0.8
			h.pitch = -0.45
			h.away = 1.4
			h.aim = Vector3(-0.4, 2.1, 1.0)
			h.open_lids(true)
		"mask": h.yaw = 0.25; h.pitch = -0.72; h.away = 0.9; h.aim = Vector3(0.0, 2.45, 1.45)
		"collar": h.yaw = 0.2; h.pitch = 0.06; h.away = 1.6; h.aim = Vector3(0.0, 1.95, 1.4)
		"under": h.yaw = 0.35; h.pitch = -0.03; h.away = 0.35; h.aim = Vector3(0.0, 1.98, 1.5)
		"end": h.yaw = -0.9; h.pitch = -0.6; h.away = 0.3; h.aim = Vector3(-0.72, 2.45, 1.45)
		"corner": h.yaw = 0.75; h.pitch = -0.25; h.away = 0.45; h.aim = Vector3(0.8, 2.4, 1.35)
		"seam": h.yaw = 1.2; h.pitch = -0.7; h.away = 0.5; h.aim = Vector3(0.95, 2.55, 0.9)
		"open": h.yaw = 2.2; h.pitch = -0.75; h.away = 2.2; h.aim = Vector3(0, 2.4, 0); h.open_lids(true)
		"stern": h.yaw = 3.75; h.pitch = -0.12; h.away = 1.9; h.aim = Vector3(0, 1.15, -2.9); h.open_lids(true)
		"gate": h.yaw = 3.14; h.pitch = -0.02; h.away = 5.0
		"rounds": h.yaw = 1.2; h.pitch = -0.25; h.away = 0.4; h.aim = Vector3(1.8, 1.0, 1.0)
		"t34":
			h.stand("t34")
			page._card_for()
		"commander": page.go(0)
		"gunner": page.go(1)
		"slit", "slit0":
			page.go(0)
			h._look.y = 0.0
			h._want_fov = 26.0
			if what == "slit0": for q: Array in (h.view as TigerView).slits: for c: Node3D in q[0].get_children(): c.visible = false
		"loader": page.go(2)
		"driver": page.go(3)
		"radio": page.go(4)
		"out": page.go(0); h.look_out(true)
		"ui": pass
		"driver_out": page.go(3); h.look_out(true)
	if a.size() > 2: h.hall.env.volumetric_fog_enabled = a[2] != "nofog"
	if a.size() > 4:          # another place for the eye, to try it: x,y,z,turn
		var q := a[4].split_floats(",")
		h.probe_eye = Vector3(q[0], q[1], q[2])
		h._look.x += q[3]
	if what.begins_with("fly"):      # fly:x,y,z,turn,nod in the hull's frame
		var q := what.trim_prefix("fly:").split_floats(",")
		page.fly(true)
		h.wing.at = Vector3(q[0], q[1], q[2])
		h.wing.yaw = q[3]
		h.wing.pitch = q[4]
		if what.ends_with(",open"): h.open_lids(true)
		if what.ends_with(",aside"):      # the turret out of the way of the engine hatch
			h.tank.turret_yaw = PI * 0.5
			h.open_lids(true)
		what = "fly_" + what.trim_prefix("fly:").replace(",", "_")
	for i in 120:
		if what == "jam" and i > 50: h.turn_gun(1.0 / 60.0, 0.0)
		await process_frame
	root.disable_3d = false
	for i in (5 if a.size() < 4 else int(a[3])): await process_frame
	root.get_texture().get_image().save_png("%s/hall_%s.png" % [a[0], own + what])
	print("done ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	quit()
