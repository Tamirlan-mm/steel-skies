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
	# what of the corn it is: the shader with parts of it left out
	var crop: Shader = load("res://shaders/crop.gdshader")
	var other := func(from: Array, to: Array) -> Callable:
		var sh := Shader.new()
		var code := crop.code
		for i in from.size(): code = code.replace(from[i], to[i])
		sh.code = code
		return func(yes: bool) -> void: for q: ShaderMaterial in w.carpet._mat.values(): q.shader = sh if yes else crop
	ways["corn: no coverage"] = other.call([", alpha_to_coverage", "	ALPHA_ANTIALIASING_EDGE = cut * 0.75;", "	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(colour, 0));"], ["", "", ""])
	ways["corn: no light"] = other.call(["render_mode ", "	NORMAL = normalize(mix(face, stand, 0.65));", "	BACKLIGHT = vec3(0.34, 0.33, 0.15) * light;", "	AO = light;", "	AO_LIGHT_AFFECT = 0.5;"], ["render_mode unshaded, ", "", "", "", ""])
	ways["corn: no shadow"] = other.call(["render_mode "], ["render_mode shadows_disabled, "])
	ways["corn: no grain"] = other.call(["fl_cover(t.a, UV, vec2(textureSize(colour, 0)), ux, uy, grain, cut, -0.5, gr)", "float gr;"], ["t.a", "float gr = 0.0;"])
	var tris := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6
	w.carpet.visible = false
	for i in 4: await process_frame
	print("triangles %.2f M, without corn %.2f M" % [tris, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
	w.carpet.visible = true
	for i in 4: await process_frame
	if OS.get_environment("TEMP") != "": root.get_texture().get_image().save_jpg(OS.get_environment("TEMP").path_join("spot_%s_%s.jpg" % [a[0], a[1]]), 0.92)
	var line := "spot level %s at %s s:" % [a[0], a[1]]
	for n: String in ways:
		var before := await _gpu()
		(ways[n] as Callable).call(true)
		var without := await _gpu()
		(ways[n] as Callable).call(false)
		line += "\n   %-18s %6.1f of %5.1f" % [n, before - without, before]
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = 0.5
	var half := await _gpu()
	w.carpet.visible = false
	line += "\n   at half the size: corn %.1f of %.1f" % [half - await _gpu(), half]
	print(line)
	quit()
