extends SceneTree
## The fight of --bench runs up to the middle of its look through the sight, then stands still, and one thing after another is left
## out of the picture: what every one of them costs the card, ms. many.py, "draw 3440x1440 0 spot <level 1..5> <s after the start>"
func _initialize() -> void: _run()


func _gpu() -> float:
	var v := root.get_viewport_rid()
	for i in 12: await process_frame
	var all: Array[float] = []
	for i in 30:
		await process_frame
		all.append(RenderingServer.viewport_get_measured_render_time_gpu(v))
	all.sort()
	return all[15]


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.measuring = true
	m.menu.take(int(a[0]))
	m.menu.auto = false
	m.menu.vsync = false
	root.add_child(m)
	while m._busy or m.battle == null or m.get_node_or_null("bench") == null: await process_frame
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var end := Time.get_ticks_msec() + int(float(a[1]) * 1000.0)
	while Time.get_ticks_msec() < end: await process_frame
	m.get_node("bench").free()
	paused = true
	var b: Battle = m.battle
	var w: World = b.world
	var hide := func(o: Node3D) -> Callable: return func(yes: bool) -> void: o.visible = not yes
	var grass := func(yes: bool) -> void: for g: Array in w.grass: for t: Array in g[1]: t[0].visible = not yes
	var smoke := func(yes: bool) -> void: for q: Node in root.find_children("*", "GPUParticles3D", true, false): (q as Node3D).visible = not yes
	var aa := root.msaa_3d
	var ways := {
		"grass": grass, "corn": hide.call(w.carpet), "weeds": hide.call(w.weeds), "trees": hide.call(w.growth), "village": hide.call(w.village), "smoke": smoke,
		"own tank": hide.call(b.own_view), "shadow of the sun": func(yes: bool) -> void: w.sun.shadow_enabled = not yes,
		"shade": func(yes: bool) -> void: w.env.ssao_enabled = not yes, "smooth edges": func(yes: bool) -> void: root.msaa_3d = Viewport.MSAA_DISABLED if yes else aa,
		"paper and glass": func(yes: bool) -> void: m.glass.visible = not yes, "fog": func(yes: bool) -> void: w.env.fog_enabled = not yes,
		"glow": func(yes: bool) -> void: w.env.glow_enabled = not yes,
	}
	if OS.get_environment("TEMP") != "": root.get_texture().get_image().save_jpg(OS.get_environment("TEMP").path_join("spot_%s_%s.jpg" % [a[0], a[1]]), 0.92)
	var line := "spot level %s at %s s:" % [a[0], a[1]]
	for n: String in ways:
		var before := await _gpu()
		(ways[n] as Callable).call(true)
		var without := await _gpu()
		(ways[n] as Callable).call(false)
		line += "\n   %-18s %6.1f of %5.1f" % [n, before - without, before]
	print(line)
	quit()
