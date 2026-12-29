extends SceneTree
## Crippled tanks driven for real: they do what the plate says is left to them, and stop when they are let go.
##   godot --headless --path . --fixed-fps 120 --script res://tests/limps.gd -- [tiger|t34]
var bad := 0
var n := 0


func _initialize() -> void: _run()


func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	print("%s %s" % ["  ок  " if yes else " МИМО ", what])


func hold(s: float) -> void: for i in int(s * 120.0): await physics_frame


func make(id: String, x: float) -> Tank:
	var g := Ground.flat(0.0)
	g.surface_name = "firm"
	var t := Tank.new().setup(id, g, 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(x, 0, 0)
	t.orders.hold_gun = true
	return t


func turned(t: Tank, s: float) -> float:
	var was := t.heading()
	var sum := 0.0
	for i in int(s * 120.0):
		await physics_frame
		sum += wrapf(t.heading() - was, -PI, PI)
		was = t.heading()
	return rad_to_deg(sum)


func hit(t: Tank, units: Array) -> void:
	for u: String in units: t.vitals.works.smash(u)
	t.vitals.works.reckon()
	t.vitals.recount()


func _run() -> void:
	await process_frame
	var ids := ["tiger", "t34"] if OS.get_cmdline_user_args().is_empty() else [OS.get_cmdline_user_args()[0]]
	var x := 0.0
	for id: String in ids:
		var left: String = "track_l" if id == "tiger" else "track_lower_l"
		for side in [1.0, -1.0]:
			var tr := left if side > 0 else left.trim_suffix("l") + "r"
			var name_ := "%s, порвана %s:" % [id, "левая" if side > 0 else "правая"]
			var t := make(id, x)
			x += 200.0
			await hold(1.0)
			hit(t, [tr])
			t.orders.throttle = 1.0
			var a: float = await turned(t, 5.0)
			ok("%s газ — крутится к порванной (%.0f°)" % [name_, a], a * side > 15.0)
			t.orders.throttle = 0.0
			await hold(2.5)
			a = await turned(t, 2.0)
			ok("%s отпустил — стоит (%.1f° за 2 с, %.2f м/с)" % [name_, a, absf(t.speed)], absf(a) < 1.0 and absf(t.speed) < 0.1)
			for way in [1.0, -1.0]:
				t.orders.steer = way
				await hold(1.0)
				a = await turned(t, 5.0)
				var v := t.speed
				ok("%s поворот %s — идёт туда (%.0f°, %.1f м/с)" % [name_, "влево" if way > 0 else "вправо", a, v], a * way > 15.0 and absf(v) < 2.5)
				t.orders.steer = 0.0
				await hold(2.5)
				a = await turned(t, 1.0)
				ok("%s и встаёт (%.1f°)" % [name_, a], absf(a) < 0.5)
			t.queue_free()
			# at speed, everything let go
			var q := make(id, x)
			x += 200.0
			await hold(0.5)
			q.orders.throttle = 1.0
			for i in 120 * 25:
				await physics_frame
				if q.speed > 6.5: break
			var was := q.speed
			hit(q, [tr])
			q.orders.throttle = 0.0
			a = await turned(q, 6.0)
			var rest: float = await turned(q, 2.0)
			ok("%s на %.0f км/ч, всё отпущено: занесло к ней на %.0f°, потом стоит (%.1f°)" % [name_, was * 3.6, a, rest], a * side > 3.0 and absf(rest) < 1.0 and absf(q.speed) < 0.1)
			q.queue_free()
		if id == "tiger":
			var whole := make(id, x)
			var torn := make(id, x + 200.0)
			x += 400.0
			await hold(1.0)
			hit(torn, ["steering_unit"])
			for t: Tank in [whole, torn]: t.orders.steer = 1.0
			await hold(1.0)
			var a: float = await turned(whole, 4.0)
			var h := torn.heading()
			await hold(3.0)
			var b := rad_to_deg(absf(wrapf(torn.heading() - h, -PI, PI)))
			ok("tiger без механизма поворота на месте не крутится (целый %.0f°, он %.1f°)" % [a, b], absf(a) > 15.0 and b < 0.5)
			torn.orders.throttle = 1.0
			await hold(3.0)
			b = await turned(torn, 5.0)
			ok("tiger на тормозных рычагах: дугой на ходу (%.0f° за 5 с, %.1f м/с)" % [b, torn.speed], b > 10.0 and torn.speed > 0.8)
			whole.queue_free()
			torn.queue_free()
		# one gear left at speed
		var g := make(id, x)
		x += 200.0
		await hold(0.5)
		g.orders.throttle = 1.0
		for i in 120 * 40:
			await physics_frame
			if g.speed > 6.9: break
		var from := g.speed
		hit(g, ["pedal_clutch" if id == "tiger" else g.vitals.works.a.units.keys().filter(func(u: String) -> bool: return g.vitals.works.fn_of(u) in ["clutch_link", "gear_lever"])[0]])
		var most := 0.0
		for i in 120 * 12:
			await physics_frame
			most = maxf(most, g.revs / float(g.spec.engine.max))
		ok("%s одна передача на %.0f км/ч: обороты не выше %.0f %%, едет %.0f км/ч" % [id, from * 3.6, most * 100.0, g.speed * 3.6], most < 1.12 and g.speed > 0.7)
		g.queue_free()
		# a lid jammed open does not hold the turret
		var j := make(id, x)
		x += 200.0
		await hold(0.5)
		j.hatches.want["lid_driver"] = 1.0
		await hold(1.5)
		hit(j, ["hatch_driver" if id == "tiger" else "lid_driver"])
		await hold(0.1)
		j.hatches.want["lid_driver"] = 0.0
		j.orders.hold_gun = false
		j.orders.aim = j.position + Vector3(-300, 2, 0)
		await hold(20.0 if id == "tiger" else 9.0)
		ok("%s люк мехвода заклинило открытым: башня всё равно идёт (%.0f°)" % [id, rad_to_deg(j.turret_yaw)], absf(j.turret_yaw) > 0.25)
		j.queue_free()
	print("мимо %d из %d" % [bad, n])
	quit(1 if bad else 0)
