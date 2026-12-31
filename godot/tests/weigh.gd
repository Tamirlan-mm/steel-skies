extends SceneTree
## What every part of the picture costs on the card it runs on: the same stretch of a fight is driven again and again,
## each time with one thing left out. Needs a screen and a real card.
## godot --path godot --resolution 3440x1440 --script res://tests/weigh.gd -- <tiger|t34> <sight|eye|glass> [foes] [x z yaw] [level 1..5]
var m: Node
var b: Battle
var at := Vector3(-110.0, -34.0, 3.05)
var seat := "sight"


func _initialize() -> void: _run()


func _wait(s: float) -> void:
	var t := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t < s * 1e6: await process_frame


## ms a frame, on the card, of the tick; and draw calls.
func _look() -> Array:
	b.own.place(at.x, at.y, at.z)
	await _wait(0.45)
	var v := root.get_viewport_rid()
	var t0 := Time.get_ticks_usec()
	var f0 := Engine.get_frames_drawn()
	var gpu := 0.0
	var cpu := 0.0
	var k0 := Engine.get_physics_frames()
	var n := 0
	while Time.get_ticks_usec() - t0 < 900000:
		await process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(v)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(v) + RenderingServer.get_frame_setup_time_cpu()
		n += 1
	var s := Time.get_ticks_usec() - t0
	return [s / 1000.0 / maxi(1, Engine.get_frames_drawn() - f0), gpu / n, cpu / n, float(Engine.get_physics_frames() - k0) / n, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6]


func _say(what: String, a: Array, base: Array) -> void:
	print("%-22s кадр %6.1f мс  карта %6.2f  процессор %5.2f  тактов %.1f  вызовов %5d  млн %5.2f   выигрыш: кадр %5.1f карта %5.2f" % [what, a[0], a[1], a[2], a[3], a[4], a[5], base[0] - a[0], base[1] - a[1]])


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	await process_frame
	m = load("res://main.gd").new()
	m.opens = "none"
	m.straight = true
	m.measuring = false
	m.menu.tank = a[0]
	m.menu.foes = int(a[2]) if a.size() > 2 else 3
	if a.size() > 5: at = Vector3(float(a[3]), float(a[4]), float(a[5]))
	m.menu.quality = 2
	if a.size() > 6: m.menu.take(int(a[6]))
	m.menu.sound = 0.0
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	b = m.battle
	b.manned = false
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var p := b.player
	p.take(Player.Seat.GUNNER if a[1] == "sight" else Player.Seat.COMMANDER)
	for q: Bot in b.bots: q.me.freeze = true          # they stay whole and do not come to him, but are reckoned as ever
	physics_frame.connect(func() -> void:
		b.own.orders.throttle = 1.0
		b.own.vitals.crew.driver = maxf(1.0, b.own.vitals.crew.driver))
	print("%s, %s, %s, сглаживание %d" % [RenderingServer.get_video_adapter_name(), RenderingServer.get_current_rendering_driver_name(), root.size, root.msaa_3d])
	await _wait(1.5)
	var w: World = b.world
	var hide := func(o: Node3D) -> Array: return [func() -> void: o.visible = false, func() -> void: o.visible = true]
	var grass := func(yes: bool) -> void: for g: Array in w.grass: for t: Array in g[1]: t[0].visible = yes
	var smoke := func(yes: bool) -> void: for q: Node in root.find_children("*", "GPUParticles3D", true, false): (q as Node3D).visible = yes
	var still := [false]
	process_frame.connect(func() -> void: if still[0]: for r: Dictionary in b.running: r.was = (r.tank as Tank).position)
	var all: Array = [
		["как есть", func() -> void: pass, func() -> void: pass],
		["без следов гусениц", func() -> void: still[0] = true, func() -> void: still[0] = false],
		["без дыма и пыли", smoke.bind(false), smoke.bind(true)],
		["без травы", grass.bind(false), grass.bind(true)],
		["без хлебов"] + hide.call(w.carpet), ["без сорняков"] + hide.call(w.weeds), ["без деревьев"] + hide.call(w.growth), ["без деревни"] + hide.call(w.village),
		["без тени солнца", func() -> void: w.sun.shadow_enabled = false, func() -> void: w.sun.shadow_enabled = true],
		["без SSAO", func() -> void: w.env.ssao_enabled = false, func() -> void: w.env.ssao_enabled = true],
		["без свечения", func() -> void: w.env.glow_enabled = false, func() -> void: w.env.glow_enabled = true],
		["без тумана", func() -> void: w.env.fog_enabled = false, func() -> void: w.env.fog_enabled = true],
		["без сглаживания", func() -> void: root.msaa_3d = Viewport.MSAA_DISABLED, func() -> void: root.msaa_3d = Viewport.MSAA_4X],
		["половинный размер", func() -> void: root.scaling_3d_scale = 0.5, func() -> void: root.scaling_3d_scale = 1.0],
		["без экрана поверх", func() -> void: m.glass.visible = false, func() -> void: m.glass.visible = true],
		["без своего танка"] + hide.call(b.own_view),
		["без чужих танков", func() -> void: for t: Tank in b.foes: b.views[t].visible = false, func() -> void: for t: Tank in b.foes: b.views[t].visible = true],
	]
	var base: Array = await _look()
	for q: Array in all:
		(q[1] as Callable).call()
		var got: Array = await _look()
		(q[2] as Callable).call()
		var after: Array = await _look()
		var mid: Array = []
		for i in base.size(): mid.append((float(base[i]) + float(after[i])) * 0.5)
		_say(q[0], got, mid)
		base = after
	paused = true
	await _wait(0.4)
	_say("всё стоит", await _look(), base)
	quit()
