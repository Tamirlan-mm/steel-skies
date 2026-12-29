extends SceneTree
## A round strikes our own tank: what the man in a seat sees after it, and what he hears.
## godot --path godot --fixed-fps 30 --script res://tests/blow.gd -- <folder> <seat 0..4><f from the sight><o head out> <pen|held|he> <seconds after, by comma; x: then from outside, time stopped> [--t34]
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false          # no picture until the moment is set; needs --fixed-fps
	root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	for q: Tank in b.foes: q.orders = Orders.new()
	var sp := b._clear_spot(Vector2(-60, -20))
	b.own.place(sp.x, sp.y, 0.6)
	m.hud.help = false
	m.menu.films = 2
	for i in 60: await physics_frame
	p.take(int(a[1][0]) as Player.Seat)
	if "f" in a[1]: p.sight = false
	if not "o" in a[1]:
		p.up = false
		for r: String in b.own.hatches.of: b.own.hatches.open(r, false)
	for i in 60: await process_frame
	var held := b._inside_was
	b.own.vitals.rng.seed = 11
	b.own.fumes.haze = 0.35 if "x" in a[3] else b.own.fumes.haze
	# from the right front, a little above, at the side of the turret
	var to := b.own.turret_transform() * Vector3(-0.9, 0.45, 0.1)
	var from := to + b.own.turret_transform().basis * Vector3(-9.0, 1.4, 2.5)
	var shell: Dictionary = b.foe.spec.shells.AP.duplicate()
	shell.pen = 400.0 if a[2] == "pen" else 20.0
	if a[2] == "he": shell = b.foe.spec.shells.HE.duplicate()
	b.shells.fire({"pos": from, "dir": (to - from).normalized(), "shell": shell, "type": "HE" if a[2] == "he" else "AP", "shooter": b.foe})
	var k := p.shock
	while k._since > 5.0: await physics_frame
	print("inside before ", held, "  ears %.2f daze %.2f blaze %.2f  stun %.2f  crew %s alive %s" % [k.ears, k.daze, k.blaze, b.own.vitals.stun, b.own.vitals.crew, b.own.alive()])
	var t := 0.0
	for w: String in a[3].split(","):
		if w == "x":
			m.fly(true)
			m.wing.look_from(b.own.global_transform * Vector3(-7.0, 3.2, 6.0), b.own.position + Vector3.UP * 1.4)
		else:
			while t < float(w):
				await process_frame
				t += 1.0 / 30.0
		var s: Sound = b.sound
		print("%4s s  ears %.2f daze %.2f lids %.2f dim %.2f  mute %.2f after %.2f  2 kHz %.0f dB, ringing %s at %.0f dB" % [w, k.ears, k.daze, k.lids, k.dim, k.mute, k.after,
			(AudioServer.get_bus_effect(AudioServer.get_bus_index("Outside"), 1) as AudioEffectEQ10).get_band_gain_db(6) if AudioServer.is_bus_effect_enabled(AudioServer.get_bus_index("Outside"), 1) else 0.0, s._ringing != null and s._ringing.playing, s._ringing.volume_db if s._ringing else 0.0])
		if DisplayServer.get_name() == "headless": continue
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 3:
			await process_frame
			t += 1.0 / 30.0
		root.get_texture().get_image().save_png("%s/blow_%s_%s_%s.png" % [a[0], a[1], a[2], w])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
	quit()
