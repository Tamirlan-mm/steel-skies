extends SceneTree
## Filling the racks himself: what the page does, what the tank then has, and what the fight makes of it.
## godot --headless --path godot --fixed-fps 60 --script res://tests/stow.gd -- <tiger|t34> [folder bin,bin,...]
## With a folder (and without --headless) it takes pictures of the page at those racks instead.
func _initialize() -> void: _run()

var bad := 0


func ok(what: String, yes: bool) -> void:
	if not yes: bad += 1
	print("  ok   " if yes else "  <<<  ", what)


func click(b: StowBoard, p: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	for down: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = button
		e.pressed = down
		e.position = p
		b._on_field(e)


func move(b: StowBoard, p: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = p
	b._on_field(e)


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var id := a[0]
	if a.size() > 1: root.disable_3d = true
	await process_frame
	var m: Node = load("res://main.gd").new()
	m.menu.tank = id
	m.menu.racks = {}
	if a.size() > 1: m.menu.quality = 0
	root.add_child(m)
	while m._busy or m.hangar == null or m.desk == null: await process_frame
	var h: Hangar = m.hangar
	h.touched = true
	var d: HangarUi = m.desk
	d.stow(true)
	var b := d.board
	if a.size() > 1:
		h.hall.env.volumetric_fog_enabled = false
		for q in a[2].split(";"):
			var parts := q.split("@")
			if parts.size() > 1:
				var e := parts[1].split_floats(",")
				h.probe_eye = Vector3(e[0], e[1], e[2])
			var i := 0
			while b._cells[i].bin != parts[0]: i += 1
			move(b, b.spot(b._cells[i]))
			RenderingServer.render_loop_enabled = false      # needs --fixed-fps
			for n in 60: await process_frame
			RenderingServer.render_loop_enabled = true
			root.disable_3d = false
			for n in 2: await process_frame
			root.get_texture().get_image().save_png("%s/stow_%s_%s.png" % [a[1], id, q.replace("@", "_").replace(",", "_")])
			root.disable_3d = true
		quit()
		return
	var t := h.tank
	var sum := func() -> int:
		var n := 0
		for k: String in t.ammo: n += int(t.ammo[k])
		return n
	var usual := t.ammo.duplicate()
	ok("as usual at first: %s" % usual, sum.call() == b._cells.size() and b.total("HE") == int(usual.HE))
	# every place on the page is its own, and none lies on another
	var clear := true
	for i in b._cells.size():
		if b.at(b.spot(b._cells[i])) != i: clear = false
		if not Rect2(Vector2.ZERO, b._field.custom_minimum_size).has_point(b.spot(b._cells[i])): clear = false
	ok("%d places, each to be hit by itself and on the page" % b._cells.size(), clear)
	b._all({"gun": "AP"})
	ok("all empty: nothing to fire, nothing in the gun", sum.call() == 0 and t.loader.chamber == "" and not t.can_fire())
	b._take("HE")
	var one: String = "rf" if id == "tiger" else "bustle"
	click(b, Vector2(StowBoard.PLACE[id][one][0] + 8, StowBoard.PLACE[id][one][1] + 10))
	ok("a click on the name fills %s with HE: %s, one of them in the gun" % [one, t.ammo], int(t.ammo.HE) == 16 and t.loader.chamber == "HE" and t.loader.racks.count(one) == 15 and t.shell == "HE")
	var box: String = "bf" if id == "tiger" else "f1"
	var high := -1
	for i in b._cells.size(): if b._cells[i].bin == box and (high < 0 or b._cells[i].row > b._cells[high].row): high = i
	if id == "tiger":
		click(b, b.spot(b._cells[high]))
		ok("HE does not go into a box", b.total("HE") == 16)
	b._take("AP")
	click(b, b.spot(b._cells[high]))
	ok("a round put into the top of an empty box sinks to its floor", b.plan[box][0] == "AP" and (b.plan[box] as Array).count("AP") == 1)
	click(b, b.spot(b._cells[high]), MOUSE_BUTTON_RIGHT)
	click(b, b.spot(b._cells[_low(b, box)]), MOUSE_BUTTON_RIGHT)
	ok("the right button takes it out", (b.plan[box] as Array).count("AP") == 0)
	b._next_gun()
	b._take("AP")
	click(b, Vector2(StowBoard.PLACE[id][box][0] + 8, StowBoard.PLACE[id][box][1] + 10))
	var mine := t.ammo.duplicate()
	while t.loader.chamber != "AP": b._next_gun()
	ok("AP in the gun, %s in all" % mine, t.shell == "AP")
	b.done()
	ok("the menu has it", m.menu.racks.has(id) and m.menu.racks[id][one].count("HE") == 16)
	var again := ConfigFile.new()
	again.load(Menu.FILE)
	ok("and so has the file", again.get_value("a", "racks", {}).get(id, {}).get("gun", "") == "AP")
	d.stow(false)
	for i in 20: await process_frame
	ok("the page is gone, he stands outside", h.bin == "" and h.seat == Hangar.OUTSIDE and not b.visible)
	var films: int = m.menu.films
	m.menu.films = 2                   # none: should he happen to hit somebody, time must not stand still for it
	m.begin()
	for i in 10: await process_frame
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var own: Tank = m.battle.own
	ok("the fight begins with it: %s, %s in the gun" % [own.ammo, own.loader.chamber], own.ammo == mine and own.loader.chamber == "AP" and own.orders.shell == "AP")
	ok("the enemy has his usual ones", int(m.battle.foe.ammo.HE) == int(m.battle.foe.spec.shells.HE.count))
	var inside: Array = own.spec.inside if own.spec.has("inside") else []
	var full := 0
	var none := 0
	var bins := {}
	for c: Dictionary in own.cartridges(): bins[c.bin] = true
	full = own.cartridges().size()
	none = own.loader.racks.cells.filter(func(c: Stowage.Cell) -> bool: return c.kind == "").size()
	ok("a hit finds %d rounds in %d of the racks, %d places are empty" % [full, bins.size(), none], full >= 1 and none >= 3)
	# he fires them all off, the crew loads by itself
	m.battle.bots.clear()
	for q: Tank in m.battle.foes: q.orders = Orders.new()
	var shots := [0]
	var told: Array[String] = []
	var clock_ := [0.0]
	var clock := 0.0
	var last := [0.0]
	own.fired.connect(func(_r: Dictionary) -> void:
		shots[0] += 1
		last[0] = 0.0)
	own.event.connect(func(kind: String, _d: Dictionary) -> void: told.append("%d:%s" % [int(clock_[0]), kind]))
	while clock < 330.0 and shots[0] < 22 and own.alive():
		await physics_frame
		clock += 1.0 / 120.0
		clock_[0] = clock
		last[0] += 1.0 / 120.0
		if last[0] > 60.0: break          # no round takes that long
		if own.can_fire(): own.try_fire()
		if int(own.ammo.AP) == 0: own.orders.shell = "HE"
	if shots[0] < mine.AP + mine.HE: print("  почему: жив %s, осталось %.2f с, орудие %s, снаряд %s, в стволе «%s», в руках «%s», люди %s, бой окончен %s, стоит %s, время x%s, огонь %.2f\n  %s" % [own.alive(), own.reload, own.vitals.works.gun_ok, own.shell, own.loader.chamber, own.loader.hands, own.vitals.crew, m.battle.over, paused, Engine.time_scale, own.vitals.blaze, told.slice(-25)])
	ok("%d shots in %d s, left %s, in the racks %d" % [shots[0], int(clock), own.ammo, own.loader.racks.total("AP") + own.loader.racks.total("HE")], shots[0] == mine.AP + mine.HE and own.loader.racks.total("HE") == 0)
	m.menu.films = films
	# and back to the usual
	await m.enter()
	while m._busy or m.desk == null: await process_frame
	m.desk.stow(true)
	ok("the hangar still has his own racks", int(m.hangar.tank.ammo.HE) == 16)
	m.desk.board._all(m.desk.board._usual)
	ok("back to the usual: %s" % m.hangar.tank.ammo, m.hangar.tank.ammo == usual and not m.menu.racks.has(id))
	m.menu.save()
	print(id, ": bad ", bad)
	quit()


func _low(b: StowBoard, box: String) -> int:
	for i in b._cells.size(): if b._cells[i].bin == box: return i
	return 0
