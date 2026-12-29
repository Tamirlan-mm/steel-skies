extends SceneTree
## The commander's map: the key, the sheet under the mouse, the pencils, the rubber, the squares, the dead man and the hurt arm.
## godot --headless --path godot --script res://tests/chart.gd [-- --t34]
## With a folder it draws instead: godot --path godot --fixed-fps 30 --script res://tests/chart.gd -- <folder> <looks, by comma: i inside, o head out, nN how near 0..8, tN turned by degrees, g glancing up, m marks, lN:N the place on the land, x and z in hundreds of metres> [--t34] [--sharp]
func _initialize() -> void: _run()

var bad := 0


func ok(what: bool, name_: String) -> void:
	print("  ok   " if what else "  BAD  ", name_)
	if not what: bad += 1


func key(p: Player, name_: String, down := true) -> void:
	var e: InputEvent
	for q: InputEvent in InputMap.action_get_events(name_):
		e = q.duplicate()
		break
	e.pressed = down
	p.input(e)


func button(p: Player, b: MouseButton, down := true) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = b
	e.pressed = down
	p.input(e)


func move(p: Player, by: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.relative = by
	p.input(e)


func wait(n: int) -> void: for i in n: await process_frame


func _run() -> void:
	var a: Array = Array(OS.get_cmdline_user_args()).filter(func(s: String) -> bool: return not s.begins_with("--"))
	var draw := not a.is_empty()
	if draw:
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.straight = true
	m.rehearsal = false
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	var c: Chart = p.chart
	if "--sharp" in OS.get_cmdline_user_args():          # as a good graphics card draws it, the land still thin
		root.scaling_3d_scale = 1.0
		root.msaa_3d = Viewport.MSAA_2X
		root.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
		m.world.env.ssao_enabled = true
	b.bots.clear()
	b.manned = false
	for q: Tank in b.foes: q.orders = Orders.new()
	m.hud.help = false
	b.own.orders.hold_gun = true
	c._ready_to_hold(true)
	if draw: await _pictures(a, m, b, p, c)
	else: await _checks(b, p, c)
	print("chart: ", "all well" if bad == 0 else "%d BAD" % bad)
	quit(bad)


func _checks(b: Battle, p: Player, c: Chart) -> void:
	await wait(20)
	var side := c.army
	print("army ", side)
	# places
	for q: Vector2 in [Vector2.ZERO, Vector2(-1200, 900), Vector2(3300, -2750)]: ok(Chart.on_land(Chart.on_paper(q, side), side).distance_to(q) < 0.05, "there and back %s" % q)
	ok(absf(Chart.on_paper(Vector2(1000, 0), side).distance_to(Chart.on_paper(Vector2.ZERO, side)) - (20.0 if side == "rkka" else 10.0)) < 0.02, "a kilometre is as long as the scale says")
	print("  ", Chart.square(0, 0, false, "rkka"), " | ", Chart.square(0, 0, true, "rkka"), " | ", Chart.square(0, 0, false, "heer"), " | ", Chart.square(0, 0, true, "heer"))
	ok(Chart.square(0, 0, false, "rkka") == "квадрат 0680", "the square of the village, read up and then right")
	ok(Chart.square(0, 0, false, "heer") == "квадрат 80/06", "the Planquadrat, right and then up")
	ok(Chart.square(0, 0) == Chart.square(0, 0, false, side), "ours without asking")
	var corner := Chart.grid(Vector2.ZERO, "rkka")
	ok(corner.distance_to(Vector2(5480882.7, 6206866.9)) < 1.0, "the grid of the sheet")
	ok(Chart.named("Танки, {-500,860}!", "ru") == "Танки, %s!" % Chart.square(-500, 860, false, "rkka"), "a place in a message: " + Chart.named("«Танки на шоссе, {-500,860}!»", "ru"))
	for of: String in ["ru", "de"]:
		var t0 := Time.get_ticks_msec()
		var line := PackedVector2Array([Vector2(-600, -400), Vector2(600, 500)])
		var flat := Chart.picture(of, [{"colour": "red", "points": line}, {"colour": "blue", "points": PackedVector2Array([Vector2(900, 0)])}])
		var im := flat.get_image()
		var mid_ := Chart.on_paper((line[0] + line[1]) * 0.5, Chart.SIDE[of]) * im.get_width() / float(Chart.sheet(Chart.SIDE[of]).mm[0])
		var on_ := im.get_pixelv(Vector2i(mid_))
		ok(im.get_width() == 2048 and on_.r > on_.b + 0.2, "the sheet lying flat with a red line on it, %d ms" % (Time.get_ticks_msec() - t0))
		if OS.has_environment("FLAT"): im.save_png(OS.get_environment("FLAT") + "/flat_%s.png" % of)
	# up and down
	p.take(Player.Seat.COMMANDER)
	ok(not c.on, "he begins without it")
	ok(c.marks.size() == 1 and c.marks[0].points.size() == 25, "a ring where the others are expected")
	c.lay([])
	key(p, "chart")
	ok(c.on, "M: he takes it")
	await wait(60)
	ok(c.k > 0.99 and c.visible, "it is up")
	p._pressed = 0.0
	button(p, MOUSE_BUTTON_RIGHT)
	await wait(3)
	ok(not p.glasses() and not p.zoom, "no field glasses with the map in his hands")
	button(p, MOUSE_BUTTON_RIGHT, false)
	# sheet and wheel
	c.at = Chart.on_paper(Vector2.ZERO, side)
	var was := c.at
	move(p, Vector2(50, 20))
	ok(c.at.x < was.x and c.at.y < was.y, "the sheet goes with the mouse")
	var yaw := p.yaw
	move(p, Vector2(-50, -20))
	ok(c.at.distance_to(was) < 0.01 and p.yaw == yaw, "and back, and his head stays")
	c.near = 0.0
	await wait(60)
	var far := c.reach()
	for i in 12: button(p, MOUSE_BUTTON_WHEEL_UP)
	await wait(60)
	ok(c.near == 1.0 and c.reach() < far * 0.3, "the wheel brings it to his nose")
	for i in 20: move(p, Vector2(4000, 4000))
	ok(c.at.x >= 0.0 and c.at.y >= 0.0, "it does not slide out of the case")
	c.at = Chart.on_paper(Vector2.ZERO, side)
	# pencils
	ok(c.colour != Chart.CASE[side].foe, "the right button has changed the pencil")
	button(p, MOUSE_BUTTON_RIGHT)
	ok(c.colour == Chart.CASE[side].foe, "and changes it back")
	button(p, MOUSE_BUTTON_LEFT)
	for i in 40: move(p, Vector2(9, 0))
	button(p, MOUSE_BUTTON_LEFT, false)
	ok(c.marks.size() == 1 and c.marks[0].colour == Chart.CASE[side].foe and c.marks[0].points.size() > 10, "a line of %d points" % c.marks[0].points.size())
	ok((c.marks[0].points as PackedVector2Array)[0].distance_to(Vector2.ZERO) < 1.0, "it begins at the village, in metres of the game")
	ok(not b.own.orders.fire and p.shown == Vector3.INF, "and nobody has been told to fire")
	await wait(40)
	var mid: Vector2 = c.marks[0].points[c.marks[0].points.size() / 2]
	c.at = Chart.on_paper(mid, side)
	button(p, MOUSE_BUTTON_MIDDLE)
	button(p, MOUSE_BUTTON_MIDDLE, false)
	ok(c.marks.size() == 2, "the rubber leaves two pieces")
	key(p, "chart")
	await wait(60)
	ok(not c.on and not c.visible and c.marks.size() == 2, "M again: it is away, the marks stay")
	# turning
	key(p, "chart")
	await wait(30)
	Input.action_press("up")
	await wait(20)
	Input.action_release("up")
	ok(absf(c.turn) > 0.02, "E turns it")
	key(p, "chart_up")
	ok(c.turn == 0.0, "N sets it straight")
	# whose it is
	p.choose(Player.Seat.LOADER)
	ok(not c.on, "he leaves the seat: the map stays there")
	key(p, "chart")
	ok(c.on, "the loader is handed it as well")
	ok(c._own != null and c._own.mesh != null, "it says where they are")
	ok(c.at.distance_to(Chart.on_paper(Vector2(b.own.position.x, b.own.position.z), c.army)) < 0.1, "and opens there")
	key(p, "chart")
	p.take(Player.Seat.COMMANDER)
	b.own.vitals.wounds["commander"] = [{"limb": "arm", "how": 1}]
	key(p, "chart")
	ok(c.on, "a scratch on the arm does not matter")
	b.own.vitals.wounds["commander"] = [{"limb": "arm", "how": 2}]
	await wait(3)
	ok(not c.on, "a bad wound in the arm: he drops it")
	key(p, "chart")
	ok(not c.on, "and cannot take it again")
	b.own.vitals.wounds["commander"] = []
	key(p, "chart")
	await wait(10)
	p.killed()
	ok(not c.on and not c.visible, "the dead hold no map")
	key(p, "chart")
	ok(not c.on, "nor take one")


func _pictures(a: Array, m: Node, b: Battle, p: Player, c: Chart) -> void:
	var sp := b._clear_spot(Vector2(-60, -20))
	b.own.place(sp.x, sp.y, 0.6)
	for i in 150: await physics_frame
	print("stands, s ", Time.get_ticks_msec() / 1000)
	var no := 0
	for what: String in a[1].split(","):
		p.take(Player.Seat.COMMANDER)
		p.pitch = 0.0
		var out := "o" in what
		p.up = out
		b.own.hatches.open("commander", out)
		b.own.hatches.k[b.own.hatches.of.commander] = 1.0 if out else 0.0
		b.own.hatches.out.commander = out
		c.take_up()
		c.near = 0.0
		c.turn = 0.0
		c.at = Vector2(Chart.sheet(c.army).mm[0], Chart.sheet(c.army).mm[1]) * 0.5
		var by := RegEx.create_from_string("n(\\d)").search(what)
		if by != null: c.near = by.get_string(1).to_int() / 8.0
		by = RegEx.create_from_string("t(-?\\d+)").search(what)
		if by != null: c.turn = deg_to_rad(by.get_string(1).to_int())
		by = RegEx.create_from_string("l(-?\\d+):(-?\\d+)").search(what)
		if by != null: c.at = Chart.on_paper(Vector2(by.get_string(1).to_int(), by.get_string(2).to_int()) * 100.0, c.army)
		if "m" in what: _drawing(c)
		if "g" in what: Input.action_press("sight")
		for i in 105: await process_frame
		print("head out ", p.head_out())
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/chart_%s_%02d_%s.png" % [a[0], c.army, no, what.replace(":", "_")])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		Input.action_release("sight")
		no += 1
		print("picture ", what, " s ", Time.get_ticks_msec() / 1000)


## As a commander would mark it: the enemy by the wood, his own way round the village.
func _drawing(c: Chart) -> void:
	var own: String = Chart.CASE[c.army].own
	var foe: String = Chart.CASE[c.army].foe
	var arc := PackedVector2Array()
	for i in 25: arc.append(Vector2(1500, -900) + Vector2(cos(i * 0.12 + 2.0), sin(i * 0.12 + 2.0)) * Vector2(420, 620) + Vector2(sin(i * 2.1), cos(i * 1.7)) * 9.0)
	var way := PackedVector2Array()
	for i in 40: way.append(Vector2(-850 + i * 26, 1500 - i * 34 + 90 * sin(i * 0.16)) + Vector2(sin(i * 1.9), cos(i * 2.3)) * 5.0)
	var end := way[-1]
	c.lay([{"colour": foe, "points": arc}, {"colour": foe, "points": PackedVector2Array([Vector2(1060, -760), Vector2(820, -700)])}, {"colour": own, "points": way},
		{"colour": own, "points": PackedVector2Array([end + Vector2(-90, 40), end, end + Vector2(-10, 110)])}, {"colour": foe, "points": PackedVector2Array([Vector2(1300, -250)])}])
