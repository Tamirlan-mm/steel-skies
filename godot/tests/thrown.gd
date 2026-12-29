extends SceneTree
## Where a turret comes down when the rounds burst: how far, how it lies, and whether it comes to rest.
## godot --headless --path godot --fixed-fps 60 --script res://tests/thrown.gd -- <tiger|t34> [times]
func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	seed(3)
	var m: Node = load("res://main.gd").new()
	m.menu.tank = a[0]
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	b.over = true
	for q: Tank in b.foes: q.orders = Orders.new()
	var sp := b._clear_spot(Vector2(-60, -20))
	b.own.place(sp.x, sp.y, 0.6)
	for i in 60: await physics_frame
	var t := b.own
	t.vitals.destroy(false)
	t.burn.alight = false
	t.burn._wait = -1.0
	var far: Array = []
	var under := 0
	var bad := 0
	var n := int(a[1]) if a.size() > 1 else 12
	var py := b.pyre(t)
	var rest: Transform3D = b.own_view.frames.turret.transform
	for i in n:
		t.burn.burst = 2
		py.burst(2)
		for k in 120 * 7: await physics_frame
		var q := py.turret
		var d := Vector2(q.position.x - t.position.x, q.position.z - t.position.z).length()
		far.append(snappedf(d, 0.1))
		if q.global_basis.y.y < 0.0: under += 1
		var low := q.global_position.y - t.ground.height(q.global_position.x, q.global_position.z)
		var ok := q.linear_velocity.length() < 0.3 and low > -1.2 and low < 3.5
		if not ok: bad += 1
		print("  %.1f m off, up %.2f, its origin %.2f m over the ground, %.2f m/s%s, %d pieces" % [d, q.global_basis.y.y, low, q.linear_velocity.length(), "" if ok else "  <<<", py._bits.size()])
		py.whole(true)
		if not b.own_view.frames.turret.transform.is_equal_approx(rest): print("  not back in its place")
		for o in py._bits: o.queue_free()
		py._bits.clear()
		py.gone.clear()
		py.process_mode = Node.PROCESS_MODE_INHERIT
	far.sort()
	print(a[0], ": ", far, "  upside down %d of %d, bad %d" % [under, n, bad])
	quit()
