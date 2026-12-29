extends SceneTree
## What the other crew makes of a crippled tank: it lays with the hull when the turret is stuck, gets
## away when the gun is gone, loads what is left, and does not sit for ever in what is good for nothing.
##   godot --headless --path . --fixed-fps 30 --script res://tests/maimed.gd -- <case> [tiger: ours is the T-34 then]
const CASES := ["stuck", "sector", "gun", "elev", "empty", "wreck"]


func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var case_ := a[0]
	await process_frame
	Player.bind()
	seed(3)
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var b := Battle.new()
	root.add_child(b)
	b.setup(w, 3, 1, "t34" if "tiger" in a else "tiger")
	b.manned = false
	var f := b.foe
	var t := b.own
	# a place from where they see each other
	var far := 260.0
	for i in 400:
		var p := Vector2(randf_range(-250, 250), randf_range(-250, 250))
		var q := p + Vector2.from_angle(randf() * TAU) * far
		if absf(q.x) > 300 or absf(q.y) > 300: continue
		t.place(p.x, p.y, 0.0)
		f.place(q.x, q.y, atan2(p.x - q.x, p.y - q.y) + 0.9)
		await physics_frame
		if b.sees(b.bots[0].crew.eye(), Crew.middle(t)) and b.clear_shot(f, Crew.middle(t)): break
	t.orders.hold_gun = true
	var works := f.vitals.works
	var tiger := works.tiger
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	match case_:
		"stuck":
			works.jam_ring(0.0, rng, 2)
			works.sector = Vector2.ZERO
		"sector":
			works.jam_ring(0.0, rng, 2)
			works.sector = Vector2(-0.1, 0.15)
		"gun": works.smash("barrel" if tiger else "gun_barrel")
		"elev": works.smash("elev_worm")
		"empty": f.ammo["AP"] = 1
		"wreck":
			works.smash("track_l" if tiger else "track_lower_l")
			works.smash("track_r" if tiger else "track_lower_r")
			works.jam_ring(0.0, rng, 2)
			works.sector = Vector2.ZERO
	works.reckon()
	f.vitals.recount()
	b.bots[0].crew.noticed = 1.0
	b.bots[0].crew.last_seen = t.position
	var shots: Array = []
	f.fired.connect(func(_r: Dictionary) -> void: shots.append([snappedf(b.clock, 0.1), f.shell]))
	var hits := [0]
	b.shells.impact.connect(func(kind: String, i: Dictionary) -> void:
		if kind == "tank" and i.target == t: hits[0] += 1)
	var from := f.position
	var hidden := -1.0
	while b.clock < 110.0 and f.alive():
		await physics_frame
		# ours is a target that cannot be hurt
		if not t.alive(): break
		if OS.has_environment("SAY") and int(b.clock * 120.0) % 1200 == 0: print("   %3.0f с: видит %s, знает %s, сзади свободно %s, газ %.1f, v %.1f, чинят «%s», корпусу довернуть %.4f, ведёт к цели %.1f с, закрыт %.1f, перезарядка %.1f, стоит %s, руль %.2f" % [b.clock, b.bots[0].seen, b.bots[0].crew.knows(), b.clear_behind(f), f.orders.throttle, f.speed, works.job(), f.hull_owes(), b.bots[0].crew.on_target, b.bots[0].crew.masked, f.reload, f.steady(), f.orders.steer])
		if hidden < 0.0 and b.clock > 3.0 and not b.bots[0].seen: hidden = b.clock
	print("%s %s: выстрелов %d %s, попаданий %d, наш жив %s | он жив %s (%s) на %.0f с, ушёл на %d м, скрылся на %.0f с" % [f.id, case_, shots.size(), shots.slice(0, 4), hits[0], t.alive(), f.alive(), f.vitals.why, b.clock, f.position.distance_to(from), hidden])
	quit()
