extends SceneTree
## Do they fire at a head with their machine guns, and only at a head? The other tank stands 220 m off with its gun
## unloaded for good, so that nothing but the machine guns speaks. And the same men in one's own tank do the same.
## godot --headless --path godot --fixed-fps 60 --script res://tests/heads.gd -- <tiger|t34> [seed]
func _initialize() -> void: _run()

func _run() -> void:
	await process_frame
	Player.bind()
	var a := OS.get_cmdline_user_args()
	var kind: String = a[0] if a.size() > 0 else "tiger"
	seed(int(a[1]) if a.size() > 1 else 4)
	var w: World = load("res://tests/bare.gd").new()
	root.add_child(w)
	w.setup()
	var b := Battle.new()
	root.add_child(b)
	b.setup(w, 5, 1, kind)
	var bot: Bot = b.bots[0]
	var foe := bot.me
	var own := b.own
	# a place from which both see each other
	for i in 4000:
		var p := Vector2(randf_range(-400, 400), randf_range(-400, 400))
		var y := randf() * TAU
		var q := p + Vector2(sin(y), cos(y)) * 220.0
		var e := Vector3(p.x, w.ground.height(p.x, p.y) + 2.0, p.y)
		var f := Vector3(q.x, w.ground.height(q.x, q.y) + 2.0, q.y)
		if w.ground.look(e, (f - e).normalized(), e.distance_to(f)) < e.distance_to(f) - 1.0 or not w.scenery.wall_hit(e, f).is_empty() or w.ground.veiled(e, f) > 1.0: continue
		own.place(p.x, p.y, y)
		foe.place(q.x, q.y, y + PI)
		break
	var bad := 0
	b.player.take(Player.Seat.COMMANDER)
	var n := {"foe": 0, "own": 0}
	foe.mg_fired.connect(func(_x: Dictionary) -> void: n.foe += 1)
	own.mg_fired.connect(func(_x: Dictionary) -> void: n.own += 1)
	for t: Tank in [own, foe]: t.vitals.event.connect(func(k: String, _d: Dictionary) -> void: if k in ["shot", "killed", "down"]: fell[t] = str(fell.get(t, "")) + " %s at %.0f s" % [k, b.clock])
	physics_frame.connect(func() -> void:
		foe.reload = 5.0
		own.reload = 5.0
		for t: Tank in [foe, own]:
			t.orders.throttle = 0.0
		bot.asleep = 0.0
		bot._halt = 5.0)
	bot.crew.sights[own].noticed = 1.0
	var c := b.crew_of(own)
	if c.sights.has(foe): c.sights[foe].noticed = 1.0
	for act in 2:
		var out := act == 0
		n.foe = 0
		n.own = 0
		own.hatches.open("commander", out)
		if out: b.player.up = true
		else: b.player.up = false
		var ducked := 0
		var first := -1.0
		for i in 120 * 25:
			own.hatches.k.cupola_lid = 1.0 if out else 0.0
			own.hatches.out.commander = out
			bot.crew.rides = out
			if not out: foe.hatches.open("commander", false)
			await physics_frame
			if n.foe > 0 and first < 0.0: first = i / 120.0
			if not foe.hatches.out.get("commander", false): ducked += 1
		var good: bool = n.foe > 20 and n.own > 5 if out else n.foe == 0 and n.own == 0
		if not good: bad += 1
		print("  ", "ok  " if good else "BAD ", "head ", "out" if out else "in ", ": 25 s, the other fired %d bullets (first after %.1f s, he kept his head in %.0f s), our gunner %d; ours:%s; theirs:%s" % [n.foe, first, ducked / 120.0, n.own, fell.get(own, " none"), fell.get(foe, " none")])
	quit(1 if bad else 0)

var fell := {}
