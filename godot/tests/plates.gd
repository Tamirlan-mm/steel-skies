extends SceneTree
## Where rounds land on the tanks: on the plates one sees, not on a box about them.
##   godot --headless --path . --script res://tests/plates.gd
var bad := 0


func ok(what: String, yes: bool) -> void:
	if not yes: bad += 1
	print("%s %s" % ["  ок  " if yes else " МИМО ", what])


func _initialize() -> void: _run()


func _run() -> void:
	await process_frame
	var tanks := {}
	for id: String in ["tiger", "t34"]:
		var t := Tank.new().setup(id, Ground.flat(0.0), 1)
		t.freeze = true
		root.add_child(t)
		t.place(300.0 if id == "t34" else 0.0, 0, 0.7)
		t.set_physics_process(false)
		tanks[id] = t
	var shot := func(id: String, from: Vector3, to: Vector3) -> Dictionary:
		var t: Tank = tanks[id]
		return t.struck(t.transform * from, t.transform * to)
	var h: Dictionary = shot.call("tiger", Vector3(1.72, 1.5, 30), Vector3(1.72, 1.5, -30))
	ok("снаряд над полкой рядом с бортом «Тигра» пролетает мимо", h.is_empty())
	h = shot.call("tiger", Vector3(30, 1.5, -0.4), Vector3(-30, 1.5, -0.4))
	ok("борт надстройки: x = %.3f м, зона %s, через гусеницу %s" % [h.p.x, h.zone, h.gear], absf(h.p.x - 1.57) < 0.02 and h.zone == "side" and not h.gear)
	h = shot.call("tiger", Vector3(30, 0.75, 0.1), Vector3(-30, 0.75, 0.1))
	ok("ниже полки: сквозь катки в нижний борт, x = %.3f м, через гусеницу %s" % [h.p.x, h.gear], absf(h.p.x - 0.96) < 0.02 and h.zone == "side" and h.gear)
	h = shot.call("tiger", Vector3(1.4, 0.3, 30), Vector3(1.4, 0.3, -30))
	ok("спереди в гусеницу мимо корпуса: %s" % h.zone, h.zone == "gear")
	h = shot.call("tiger", Vector3(0.9, 1.65, 30), Vector3(0.9, 1.65, -30))
	ok("лист механика: z = %.3f м, зона %s" % [h.p.z, h.zone], h.zone == "front" and absf(h.p.z - 2.45) < 0.12)
	h = shot.call("tiger", Vector3(0.1, 4.0, 30), Vector3(0.1, 1.35, 2.75))
	ok("скос перед механиком — это лоб, а не крыша: %s" % h.get("zone", "мимо"), h.get("zone", "") == "front")
	h = shot.call("tiger", Vector3(0.5, 30, -1.2), Vector3(0.5, 0, -1.2))
	ok("сверху в крышу над двигателем: %s, y = %.2f м" % [h.zone, h.p.y], h.zone == "top" and absf(h.p.y - 1.84) < 0.1)
	h = shot.call("tiger", Vector3(-30, 2.3, 0.2), Vector3(30, 2.3, 0.2))
	ok("борт башни: %s, башня %s" % [h.zone, h.turret], h.turret and h.zone == "side")
	h = shot.call("t34", Vector3(30, 1.4, -0.8), Vector3(-30, 1.4, -0.8))
	ok("наклонный борт Т-34: наклон %.0f°, x = %.2f м" % [rad_to_deg(asin(h.nl.y)), h.p.x], h.zone == "side" and h.nl.y > 0.5)
	h = shot.call("t34", Vector3(0.0, 1.2, 30), Vector3(0.0, 1.2, -30))
	ok("лоб Т-34: %s, наклон %.0f°" % [h.zone, rad_to_deg(asin(h.nl.y))], h.zone == "front" and h.nl.y > 0.8)
	var t: Tank = tanks.tiger
	ok("внутри: место наводчика — да, над полкой — нет, под днищем — нет", t.encloses(Vector3(0.5, 1.9, 0.5)) and t.encloses(Vector3(0.5, 1.0, 0.5)) and not t.encloses(Vector3(1.75, 1.4, 0.0)) and not t.encloses(Vector3(0, 0.3, 0)))
	var z := Time.get_ticks_usec()
	for i in 1000: t.struck(t.transform * Vector3(30, 1.5, sin(i) * 2.0), t.transform * Vector3(-5, 1.2, 0))
	var us := (Time.get_ticks_usec() - z) / 1000.0
	ok("одна проверка попадания — %.0f мкс" % us, us < 400.0)
	print("мимо: %d" % bad)
	quit(1 if bad else 0)
