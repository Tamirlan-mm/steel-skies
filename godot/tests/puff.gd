extends SceneTree
## What the smoke of one's own gun costs the card: a tank that stands, a shot, and one thing of the picture changed after another; ms a frame.
## many.py, "draw 3440x1440 0 puff <level 1..5> <sight|eye>"
func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.straight = true
	seed(11)
	if m.menu.has_method("take"):
		m.menu.take(int(a[0]))
		m.menu.auto = false
		m.menu.vsync = false
	else: m.menu.quality = 2
	m.menu.own_film = false
	m.menu.foes = 1
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var b: Battle = m.battle
	b.bots.clear()
	b.manned = false
	b.player.take(Player.Seat.GUNNER if a[1] == "sight" else Player.Seat.COMMANDER)
	b.player.sight = a[1] == "sight"
	var v := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(v, true)
	var end := Time.get_ticks_msec() + 3000
	while Time.get_ticks_msec() < end: await process_frame
	# the same moment with one thing changed after another, twice round: the card changes its pace from run to run
	var focus: CameraAttributes = b.player.cam.attributes
	var smoke: Shader = b.effects._smoke_mat.shader
	var heavy := Shader.new()
	heavy.code = smoke.code.replace("if (thick * tone.a < 0.002) discard;", "").replace("if (tone.a < 0.003)", "if (false)")
	var ways := {
		"as it is": func() -> void: pass,
		"every point of a puff": func() -> void: b.effects._smoke_mat.shader = heavy,
		"no blur near by": func() -> void: b.player.cam.attributes = null,
		"blur, low": func() -> void: RenderingServer.camera_attributes_set_dof_blur_quality(RenderingServer.DOF_BLUR_QUALITY_LOW, false),
		"blur, very low": func() -> void: RenderingServer.camera_attributes_set_dof_blur_quality(RenderingServer.DOF_BLUR_QUALITY_VERY_LOW, false),
		"blur, box": func() -> void: RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_BOX),
		"blur, circle": func() -> void: RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_CIRCLE),
		"edges twice": func() -> void: root.msaa_3d = Viewport.MSAA_2X,
		"no shade": func() -> void: m.world.env.ssao_enabled = false,
	}
	var was := {}
	var back := func() -> void:
		b.effects._smoke_mat.shader = smoke
		b.player.cam.attributes = focus
		RenderingServer.camera_attributes_set_dof_blur_quality(int(ProjectSettings.get_setting("rendering/camera/depth_of_field/depth_of_field_bokeh_quality")) as RenderingServer.DOFBlurQuality, bool(ProjectSettings.get_setting("rendering/camera/depth_of_field/depth_of_field_use_jitter")))
		RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(int(ProjectSettings.get_setting("rendering/camera/depth_of_field/depth_of_field_bokeh_shape")) as RenderingServer.DOFBokehShape)
		m.settle()
	for turn in 2:
		for w: String in ways:
			back.call()
			(ways[w] as Callable).call()
			for i in 40:
				b.player._nod(1.0 / 60.0)
				await process_frame
			var clean := 0.0
			for i in 40:
				await process_frame
				clean += RenderingServer.viewport_get_measured_render_time_gpu(v) / 40.0
			var mz: Vector3 = b.own.muzzle()
			b.effects.shot(mz, b.own.gun_transform().basis.z.normalized(), 88.0, true)
			var t0 := Time.get_ticks_usec()
			var sum := 0.0
			var n := 0
			var peak := 0.0
			var photo := turn == 1
			while Time.get_ticks_usec() - t0 < 4300000:
				b.player._nod(1.0 / 60.0)
				await process_frame
				var g := RenderingServer.viewport_get_measured_render_time_gpu(v)
				sum += g
				n += 1
				peak = maxf(peak, g)
				if photo and Time.get_ticks_usec() - t0 > 1500000:
					photo = false
					if OS.get_environment("TEMP") != "": root.get_texture().get_image().save_jpg(OS.get_environment("TEMP").path_join("puff_%s_%s_%s.jpg" % [a[0], a[1], w.replace(" ", "_").replace(",", "")]), 0.92)
			var hush := Time.get_ticks_msec() + 900
			while Time.get_ticks_msec() < hush: await process_frame
			was[w] = was.get(w, []) + [[clean, sum / n, peak]]
	for w: String in ways:
		var line := "puff level %s %s, %-22s" % [a[0], a[1], w]
		for q: Array in was[w]: line += "  clean %5.1f  smoke %5.1f  peak %5.1f |" % q
		print(line)
	quit()
