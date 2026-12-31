extends SceneTree
## A round strikes our own tank: how loud it is to the man in it against what he heard before, and how long nobody aboard can
## do anything. In real time, for the sound goes by the clock.
##   godot --headless --path godot --script res://tests/thud.gd -- <seat 0..4> <pen|held> [t34]

const PARTS := [[-1.0, 0.0], [0.0, 0.15], [0.15, 0.6], [0.6, 1.5], [1.5, 3.0]]      ## s from the blow


func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.straight = true
	m.rehearsal = false
	root.add_child(m)
	m.menu.tank = a[2] if a.size() > 2 else "tiger"
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	for q: Tank in b.foes: q.orders = Orders.new()
	p.take(int(a[0]) as Player.Seat)
	p.sight = false
	for r: String in b.own.hatches.of: b.own.hatches.open(r, false)
	if OS.has_environment("BARE"):                  # as it comes, before it is held down
		for i in AudioServer.get_bus_effect_count(0): if AudioServer.get_bus_effect(0, i) is AudioEffectHardLimiter: AudioServer.set_bus_effect_enabled(0, i, false)
	var tap := AudioEffectCapture.new()
	tap.buffer_length = 8.0
	AudioServer.add_bus_effect(0, tap)
	var until := Time.get_ticks_msec() + 3000
	while Time.get_ticks_msec() < until: await process_frame
	b.own.vitals.rng.seed = 11
	var to := b.own.turret_transform() * Vector3(-0.9, 0.45, 0.1)
	var from := to + b.own.turret_transform().basis * Vector3(-9.0, 1.4, 2.5)
	var shell: Dictionary = b.foe.spec.shells.AP.duplicate()
	shell.pen = 400.0 if a[1] == "pen" else 20.0
	tap.clear_buffer()
	until = Time.get_ticks_msec() + 1100
	while Time.get_ticks_msec() < until: await process_frame
	b.shells.fire({"pos": from, "dir": (to - from).normalized(), "shell": shell, "type": "AP", "shooter": b.foe})
	while p.shock._since > 5.0: await process_frame
	var hit := tap.get_frames_available()
	var t0 := Time.get_ticks_msec()
	var numb := 0.0
	while Time.get_ticks_msec() - t0 < 6000:
		await process_frame
		if b.own.vitals.get("numb") and b.own.vitals.numb > 0.0: numb = (Time.get_ticks_msec() - t0) * 0.001
	var got := tap.get_buffer(tap.get_frames_available())
	var rate := AudioServer.get_mix_rate()
	var line := ""
	for q: Array in PARTS:
		var i0 := clampi(hit + int(q[0] * rate), 0, got.size() - 1)
		var i1 := clampi(hit + int(q[1] * rate), i0 + 1, got.size())
		var sum := 0.0
		var top := 0.0
		for i in range(i0, i1):
			sum += got[i].length_squared() * 0.5
			top = maxf(top, maxf(absf(got[i].x), absf(got[i].y)))
		line += "  %.2f..%.2f s: %.1f dB, peak %.2f |" % [q[0], q[1], 10.0 * log(maxf(1e-9, sum / (i1 - i0))) / log(10.0), top]
	print("thud %s: numb %.1f s, daze %.2f alive %s%s" % [" ".join(a), numb, p.shock.daze, b.own.alive(), line])
	quit()
