extends SceneTree
## Does a tank ever get off the ground: onto a house, into one, or over another tank? Whole fights with nobody at the keys, and
## of every tank that is lifted or stands within walls the seconds before it are printed.
##   godot --headless --path godot --fixed-fps 30 --script res://tests/climb.gd -- <malinava_de|malinava_ru|free> <seed> <seconds> [how many of them]

const HIGH := 0.75      ## m over the ground under it: no bump, wreck of a track or heap of a house lifts it so far

var bad := 0


func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	Player.bind()
	seed(int(a[1]))
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var b := Battle.new()
	root.add_child(b)
	if a[0] == "free":
		b.setup(w, int(a[1]), int(a[3]) if a.size() > 3 else 3, "tiger" if int(a[1]) % 2 else "t34")
		b.manned = false
		b.bots.append(Bot.new(b.own, b.foes, b))
	else:
		var c := Chapter.new().setup("malinava", a[0].get_slice("_", 1))
		b.setup_roster(w, int(a[1]), c.roster(w))
		b.manned = false
		c.begin(b)
		b.bots.append(Bot.new(b.own, b.foes, b))
		b.bots[-1].told(Chapter.order(c.data.units[c.mine().me].get("does", {}) if a[0].ends_with("de") else {"do": "go", "to": [[300, -745], [240, -690]], "look": [47, -399]}))
	var log_ := {}
	var said := {}
	var most := 0.0
	var real := Time.get_ticks_msec()
	while b.clock < float(a[2]) and not b.over and Time.get_ticks_msec() - real < 1500000:
		await physics_frame
		for t: Tank in b.tanks:
			if t.off: continue
			var p := t.position
			var up := p.y - w.ground.height(p.x, p.z)
			var within := _housed(w, p)
			most = maxf(most, up)
			if not log_.has(t): log_[t] = []
			if Engine.get_physics_frames() % 12 == 0:
				log_[t].append("%.1f (%.1f %.1f) +%.2f v %s w %.2f up %.2f gas %.1f steer %.1f stride %d%s%s" % [b.clock, p.x, p.z, up, t.linear_velocity.snapped(Vector3.ONE * 0.1), t.angular_velocity.length(), t.basis.y.y,
					t.orders.throttle, t.orders.steer, t.stride, " IN" if within else "", "" if t.vitals.alive else " dead"])
				if (log_[t] as Array).size() > 40: (log_[t] as Array).pop_front()
			if (up > HIGH or within) and not said.has(t):
				said[t] = true
				bad += 1
				print("  <<< %s %s, %s, at %.1f s: +%.2f m, near %s" % [t.id, "ours" if t.team == 0 else "theirs", "in a house" if within else "in the air", b.clock, up, _near(b, t)])
				for l: String in log_[t]: print("        ", l)
	print("climb %s: %.0f s, %d tanks, the highest %.2f m, bad %d" % [" ".join(a), b.clock, b.tanks.size(), most, bad])
	quit(bad)


func _housed(w: World, p: Vector3) -> bool:
	for h: Scenery.House in w.scenery.houses:
		if h.stage >= 3 or h.at.origin.distance_to(p) > 40.0: continue
		var q := h.at.affine_inverse() * p
		if h.foot.has_point(Vector2(q.x, q.z)): return true
	return false


func _near(b: Battle, t: Tank) -> String:
	var s := ""
	for h: Scenery.House in b.world.scenery.houses:
		var q := h.at.affine_inverse() * t.position
		if h.foot.grow(5.0).has_point(Vector2(q.x, q.z)): s += "%s stage %d foot %s at %s; " % [h.model, h.stage, h.foot, Vector2(q.x, q.z)]
	for o: Tank in b.tanks: if o != t and not o.off and o.position.distance_to(t.position) < 9.0: s += "%s at %.1f m%s; " % [o.id, o.position.distance_to(t.position), "" if o.vitals.alive else " dead"]
	return s
