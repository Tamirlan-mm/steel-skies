extends SceneTree
## What the smoke of one's own gun costs the card: a tank that stands, the eye in the sight, three shots; ms a frame by quarters of a second.
## Runs with an older pack too. many.py, "draw 3440x1440 0 puff <level 1..5> <sight|eye>"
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
	var clean := 0.0
	for i in 60:
		await process_frame
		clean += RenderingServer.viewport_get_measured_render_time_gpu(v) / 60.0
	var sum: Array[float] = []
	var num: Array[int] = []
	sum.resize(20)
	num.resize(20)
	sum.fill(0.0)
	num.fill(0)
	var peak := 0.0
	for shot in 3:
		var mz := b.own.muzzle()
		b.effects.shot(mz, b.own.gun_transform().basis.z.normalized(), 88.0, true)
		var t0 := Time.get_ticks_usec()
		var photo := shot == 2
		while Time.get_ticks_usec() - t0 < 5000000:
			await process_frame
			var q := clampi(int((Time.get_ticks_usec() - t0) / 250000.0), 0, 19)
			var g := RenderingServer.viewport_get_measured_render_time_gpu(v)
			sum[q] += g
			num[q] += 1
			peak = maxf(peak, g)
			if photo and q == 5:
				photo = false
				if OS.get_environment("TEMP") != "": root.get_texture().get_image().save_jpg(OS.get_environment("TEMP").path_join("puff_%s_%s_%d.jpg" % [a[0], a[1], int(m.menu.has_method("take"))]), 0.92)
		var wait := Time.get_ticks_msec() + 1500
		while Time.get_ticks_msec() < wait: await process_frame
	var all: Array[String] = []
	for i in 20: all.append("%.1f" % (sum[i] / maxi(1, num[i])))
	print("puff level %s %s: gpu clean %.1f ms, with smoke %.1f, peak %.1f | by quarters of a second %s" % [a[0], a[1], clean, sum.reduce(func(x: float, y: float) -> float: return x + y, 0.0) / maxi(1, num.reduce(func(x: int, y: int) -> int: return x + y, 0)), peak, " ".join(all)])
	quit()
