extends SceneTree
## Pictures of the map alone, no tanks. godot --path godot --fixed-fps 30 --script res://tests/land.gd -- <folder> <look> ...
## look: x,z,up,turn,nod[,angle] : metres on the map, the eye over the ground, degrees (turn 0 looks to +z, 90 to +x), the angle of view
func _initialize() -> void: _run()

func _run() -> void:
	var a := PackedStringArray()      # --data=: the packs of a finished game
	for q in OS.get_cmdline_user_args():
		if not q.begins_with("--data="): a.append(q)
		else: for f: String in DirAccess.get_files_at(q.trim_prefix("--data=")):
			if f.ends_with(".pck"): ProjectSettings.load_resource_pack(q.trim_prefix("--data=").path_join(f), false)
	RenderingServer.render_loop_enabled = false          # no picture until the place is set; needs --fixed-fps
	root.disable_3d = true
	await process_frame
	var t0 := Time.get_ticks_msec()
	var w := World.new()
	root.add_child(w)
	w.setup(1.0)
	print("map ready in %d ms" % (Time.get_ticks_msec() - t0))
	root.msaa_3d = Viewport.MSAA_2X
	var cam := Camera3D.new()
	cam.far = 6000.0
	cam.near = 0.05
	root.add_child(cam)
	cam.current = true
	for i in range(1, a.size()):
		var q := a[i].split_floats(",")
		var at := Vector3(q[0], w.ground.height(q[0], q[1]) + q[2], q[1])
		cam.fov = q[5] if q.size() > 5 else 60.0
		cam.global_transform = Transform3D(Basis.looking_at(Vector3(0, 0, 1).rotated(Vector3.UP, deg_to_rad(q[3])), Vector3.UP) * Basis(Vector3.RIGHT, deg_to_rad(q[4])), at)
		w.follow(at)
		await process_frame
		await process_frame
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for k in 4: await process_frame
		root.get_texture().get_image().save_jpg("%s/land_%02d.jpg" % [a[0], i], 0.9)
		print(a[i], "  draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), "  triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, " k")
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
	quit()
