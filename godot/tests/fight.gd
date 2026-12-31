extends SceneTree
## One and the same fight of the campaign on a real card, nobody at the keys: how many pictures a second, and how long the longest take.
## The same file runs with an older pack, to compare: tools/godot/many.py, "draw 3440x1440 0 fight <de|ru> <level 1..5> <seat: sight|eye> <seconds>".

func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var level := int(a[1])
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.straight = true
	seed(11)
	if m.menu.has_method("take"):
		m.menu.take(level)
		m.menu.auto = false
		m.menu.vsync = false
	else: m.menu.quality = 2
	m.menu.own_film = false
	m.chapter = Chapter.new().setup("malinava", a[0])
	root.add_child(m)
	var t0 := Time.get_ticks_msec()
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var loading := Time.get_ticks_msec() - t0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var b: Battle = m.battle
	seed(11)
	b.manned = false
	var me: Dictionary = b.chapter.data.units[b.chapter.mine().me] if "chapter" in b and b.chapter != null else m.chapter.data.units[m.chapter.mine().me]
	b.bots.append(Bot.new(b.own, b.foes, b))
	b.bots[-1].told(Chapter.order(me.does if a[0] == "de" else {"do": "go", "to": [[300, -745], [240, -690]], "look": [47, -399]}))
	b.player.take(Player.Seat.GUNNER if a[2] == "sight" else Player.Seat.COMMANDER)
	b.player.sight = a[2] == "sight"
	var v := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(v, true)
	var end := Time.get_ticks_msec() + 4000
	while Time.get_ticks_msec() < end: await process_frame
	var all := PackedFloat32Array()
	var gpu := 0.0
	var long: Array = []
	var cpu := 0.0
	var ticks := 0.0
	var last := Time.get_ticks_usec()
	var from := last
	end = Time.get_ticks_msec() + int(a[3]) * 1000
	var c0 := b.clock
	while Time.get_ticks_msec() < end:
		await process_frame
		var now := Time.get_ticks_usec()
		all.append((now - last) / 1000.0)
		long.append([all[-1], (now - from) / 1e6])
		last = now
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(v)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(v)
		ticks += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0
	var n := all.size()
	var secs := (last - from) / 1e6
	all.sort()
	var worst := 0.0
	var k := maxi(1, n / 100)
	for i in k: worst += all[n - 1 - i] / k
	print("fight %s level %d %s: %.0f avg, %.0f worst 1%%, longest %.0f ms | gpu %.1f cpu draw %.1f, a tick %.2f ms | clock %.2f of real | %d tanks | loading %.1f s | VRAM %.2f GB, textures %.2f, buffers %.2f | %d calls, %.1f M tris" % [a[0], level, a[2], n / secs, 1000.0 / worst, all[n - 1],
		gpu / n, cpu / n, ticks / n, (b.clock - c0) / secs, b.tanks.size(), loading / 1000.0, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e9, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1e9,
		Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1e9, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
	long.sort_custom(func(p: Array, q: Array) -> bool: return p[0] > q[0])
	print("   the longest: ", ", ".join(long.slice(0, 8).map(func(q: Array) -> String: return "%.0f ms at %.2f s" % [q[0], q[1]])))
	var pic := root.get_texture().get_image()
	if OS.get_environment("TEMP") != "": pic.save_jpg(OS.get_environment("TEMP").path_join("fight_%s_%d_%s.jpg" % [a[0], level, a[2]]), 0.92)
	quit()
