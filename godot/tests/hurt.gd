extends SceneTree
## Our own tank after a few rounds: the plate that tells what is broken and what is left to do.
## godot --path godot --fixed-fps 30 --script res://tests/hurt.gd -- <folder> <seat 0..4> <rounds> <seed> [--t34]
func _initialize() -> void: _run()


func _run() -> void:
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	var a := OS.get_cmdline_user_args()
	seed(int(a[3]))
	var m: Node = load("res://main.gd").new()
	m.menu.quality = 0
	m.straight = true
	m.rehearsal = false
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	b.manned = false
	for q: Tank in b.foes: q.orders = Orders.new()
	m.menu.films = 0
	m.hud.help = false
	b.own.orders.hold_gun = true
	b.said.connect(func(t: String, tone: String) -> void: print("  %-5s %s" % [tone, t]))
	b.player.take(int(a[1]) as Player.Seat)
	for i in 20: await process_frame
	var t := b.own
	t.vitals.rng.seed = int(a[3])
	t.rng.seed = int(a[3])
	var shell: Dictionary = b.foe.spec.shells.AP.duplicate()
	shell.pen = 400.0
	if a[2].contains(","):               # those very parts instead of rounds
		for u: String in a[2].split(","): print(u, " ", t.vitals.works.smash(u))
		t.vitals.works.reckon()
		t.vitals.wound("loader", "arm_l", 0.6)
		t.vitals.wound("gunner", "leg_l", 0.1)
	for k in (0 if a[2].contains(",") else int(a[2])):
		if not t.alive(): break
		var way := Vector3(1.0 if k % 2 else -1.0, 0.0, randf_range(-0.5, 1.0)).normalized()
		var to := t.transform * Vector3(0.0, randf_range(1.1, 2.3), randf_range(-1.5, 1.6))
		var from := to + t.basis * way * 50.0
		var h := t.struck(from, to)
		if h.is_empty() or h.zone == "gear": continue
		h.dist = 60.0
		h.pen_mul = 1.0
		var v := (to - from).normalized()
		var res := t.take(h, shell, v)
		var s := {"life": Shells.LIFE - 0.12, "pos": to, "vel": v * shell.speed, "shell": shell, "type": "AP", "kind": shell.kind, "shooter": b.foe, "path": PackedVector3Array([from, from.lerp(to, 0.5)]), "bounces": 0, "origin": from}
		b._on_impact("tank", {"shell": s, "target": t, "hit": h, "result": res, "point": h.point, "normal": h.normal, "dir": v})
		for i in 60: await process_frame
	for i in 90: await process_frame
	print("жив ", t.alive(), "  потери: ")
	for l: Dictionary in t.vitals.works.losses(): print("   ", l.bad, "  ", l.text, "  /  ", l.do)
	if a[0] == "-":
		quit()
		return
	root.disable_3d = false
	RenderingServer.render_loop_enabled = true
	for i in 3: await process_frame
	root.get_texture().get_image().save_png("%s/hurt_%s_%s.png" % [a[0], a[1], a[3]])
	quit()
