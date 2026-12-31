extends SceneTree
## The commander's map: the key, the sheet that lies still, the two steps of the wheel, the pencils, the rubber, his own tank and
## the way it has come, the names in three languages, the squares, the dead man and the hurt arm.
## godot --headless --path godot --script res://tests/chart.gd [-- --t34]
## With a folder it draws instead: godot --path godot --fixed-fps 30 --script res://tests/chart.gd -- <folder> <looks, by comma: i inside,
## o head out, n near, g glancing up, m marks, w after a way driven, W the same into the wood, and ru, de or en> [--t34] [--sharp]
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
	# the sheet lies still, the mouse has the pencil
	var middle := Chart.on_paper(Vector2.ZERO, side)
	ok(c.at.distance_to(middle) < 0.01 and c.sees == Chart.SEES[0], "it opens with the village in the middle")
	var half := c.half()
	ok(half.y > 40.0, "far enough from his eyes: he sees %.0f x %.0f mm of it" % [half.x * 2.0, half.y * 2.0])
	for q: Vector2 in [Vector2(-1024, -1024), Vector2(1024, -1024), Vector2(-1024, 1024), Vector2(1024, 1024)]:
		var off := (Chart.on_paper(q, side) - c.at).abs()
		ok(off.x < half.x * 0.9 and off.y < half.y * 0.9, "the corner of the field %s is before his eyes" % q)
	var yaw := p.yaw
	var seen := _lies(c)
	var tip := c.tip
	move(p, Vector2(50, 20))
	await wait(30)
	ok(c.tip.x > tip.x and c.tip.y > tip.y, "the pencil goes with the mouse")
	ok(c.at.distance_to(middle) < 0.001 and _still(c, seen) and p.yaw == yaw, "the sheet and his head stay")
	for i in 20: move(p, Vector2(4000, 4000))
	await wait(30)
	ok(c.at.distance_to(middle) < 0.001 and _still(c, seen), "nor does a wild mouse push it")
	ok(absf(c.tip.x - c.at.x) <= half.x and absf(c.tip.y - c.at.y) <= half.y, "and the pencil stays in sight")
	Input.action_press("up")
	await wait(20)
	Input.action_release("up")
	ok(_still(c, seen), "E does not turn it")
	# the wheel
	c.tip = Chart.on_paper(Vector2(300, -200), side)
	var far := c.reach()
	var on_ := (c.tip - c.at) / half
	button(p, MOUSE_BUTTON_WHEEL_UP)
	ok(absf(far / c.reach() - Chart.NOTCH) < 0.001, "the wheel brings it nearer, notch by notch")
	ok(((c.tip - c.at) / c.half()).distance_to(on_) < 0.1 or c.at.distance_to(middle) < 0.01, "towards the pencil")
	for i in 30: button(p, MOUSE_BUTTON_WHEEL_DOWN)
	ok(c.half().y > Chart.CASE[side].size.y * 0.5 and c.half().y < Chart.CASE[side].size.y * 0.7 and c.at.distance_to(middle) < 0.01, "at the farthest he sees the whole case")
	for i in 30: button(p, MOUSE_BUTTON_WHEEL_UP)
	ok(is_equal_approx(c.sees, Chart.SEES[1]), "and there is a nearest")
	ok(0.985 + 0.003 * p.cam.near / (c.reach() * 0.6) < 1.0, "neither the sheet nor the pencil over it is cut off before his eye, %.0f mm" % (c.reach() * 1000.0))      # chart.gdshaderinc
	c.sees = Chart.FIELD
	c.at = middle
	c.tip = Chart.on_paper(Vector2(300, -200), side)
	on_ = (c.tip - c.at) / c.half()
	button(p, MOUSE_BUTTON_WHEEL_UP)
	ok(((c.tip - c.at) / c.half()).distance_to(on_) < 0.001, "what is under the pencil stays there")
	c.tip = c.at + c.half() * 0.95
	for i in 9: button(p, MOUSE_BUTTON_WHEEL_DOWN)
	ok(c.at.distance_to(middle) < 0.01, "and back to the whole of it")
	c.sees = Chart.FIELD
	half = c.half()
	c.tip = middle + c.half() * 0.94
	button(p, MOUSE_BUTTON_WHEEL_UP)
	ok((c.at - middle + c.half()).x <= half.x + 0.01 and (c.at - middle + c.half()).y <= half.y + 0.01, "near he sees nothing that lies outside of the whole")
	c.sees = Chart.SEES[0]
	c.at = middle
	await wait(60)
	c.tip = middle
	# pencils
	ok(c.colour != Chart.CASE[side].foe, "the right button has changed the pencil")
	button(p, MOUSE_BUTTON_RIGHT)
	ok(c.colour == Chart.CASE[side].foe, "and changes it back")
	button(p, MOUSE_BUTTON_LEFT)
	for i in 40: move(p, Vector2(9, 0))
	button(p, MOUSE_BUTTON_LEFT, false)
	ok(c.marks.size() == 1 and c.marks[0].colour == Chart.CASE[side].foe and c.marks[0].points.size() > 5, "a line of %d points" % c.marks[0].points.size())
	ok((c.marks[0].points as PackedVector2Array)[0].distance_to(Vector2.ZERO) < 1.0, "it begins at the village, in metres of the game")
	ok(not b.own.orders.fire and p.shown == Vector3.INF, "and nobody has been told to fire")
	await wait(40)
	var mid: Vector2 = c.marks[0].points[c.marks[0].points.size() / 2]
	c.tip = Chart.on_paper(mid, side)
	button(p, MOUSE_BUTTON_MIDDLE)
	button(p, MOUSE_BUTTON_MIDDLE, false)
	ok(c.marks.size() == 2, "the rubber leaves two pieces")
	key(p, "chart")
	await wait(60)
	ok(not c.on and not c.visible and c.marks.size() == 2, "M again: it is away, the marks stay")
	await _names(b, p, c)
	await _own_way(b, p, c)
	# whose it is
	p.choose(Player.Seat.LOADER)
	ok(not c.on, "he leaves the seat: the map stays there")
	key(p, "chart")
	ok(c.on, "the loader is handed it as well")
	ok(c._own[3].mesh != null and c.at.distance_to(middle) < 0.01, "it says where they are, and lies as it always does")
	ok(c.tip.distance_to(Chart.on_paper(Vector2(b.own.position.x, b.own.position.z), side)) < Chart.CASE[side].sign * 2.0, "the pencil beside them")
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


## Where the case is held, against his eye.
func _lies(c: Chart) -> Transform3D:
	return c.player.cam.global_transform.affine_inverse() * c.global_transform


## There, but for his breath.
func _still(c: Chart, was: Transform3D) -> bool:
	var now := _lies(c)
	return now.origin.distance_to(was.origin) < 0.0006 and now.basis.get_rotation_quaternion().angle_to(was.basis.get_rotation_quaternion()) < 0.006


## Every name that is printed stands there in the two other languages, and there is ink where it should be.
func _names(b: Battle, p: Player, c: Chart) -> void:
	for of: String in ["heer", "rkka"]:
		var w := Chart.written(of)
		var ink: Image = (load(Chart.DIR + "chart_%s_hand.png" % of) as Texture2D).get_image()
		var wrong: Array = []
		var there := 0
		for n: Dictionary in w.names:
			for l: String in Chart.tongues(of): if str(n.get(l, "")).strip_edges() == "": wrong.append([n, l])
			for k in 2:
				var px := Rect2i(Vector2i((Vector2(n.at[0], n.at[1] - 1.5) - Vector2(w.rect[0], w.rect[1])) * ink.get_width() / float(w.rect[2] - w.rect[0])), Vector2i(60, 40))
				if not Rect2i(Vector2i.ZERO, ink.get_size()).encloses(px): continue
				there += 1
				var most := 0.0
				for y in px.size.y: for x in px.size.x: most = maxf(most, ink.get_pixelv(px.position + Vector2i(x, y))[k])
				if most < 0.5: wrong.append([n, w.words[k], "no ink"])
		ok(Chart.tongues(of).size() == 3 and w.names.size() > 40 and there > 30 and wrong.is_empty(), "%s: %d names in three languages, %d words of them on the strip %s" % [of, w.names.size(), there, wrong])
		# the number of a square is written in that square: at its lower left corner
		var bare := 0
		for x in range(-900, 901, 300): for z in range(-900, 901, 300):
			var g := (Chart.grid(Vector2(x, z), of) / float(Chart.sheet(of).km)).floor() * float(Chart.sheet(of).km)
			var o := Chart.grid(Vector2.ZERO, of)
			var gx := Chart.grid(Vector2(1000, 0), of) - o
			var gz := Chart.grid(Vector2(0, 1000), of) - o
			var q := Transform2D(gx / 1000.0, gz / 1000.0, o).affine_inverse() * g
			var at := (Chart.on_paper(q, of) - Vector2(w.rect[0], w.rect[1])) * ink.get_width() / float(w.rect[2] - w.rect[0])
			var most := 0.0
			for i in 400: for j in range(8, 160, 4): most = maxf(most, ink.get_pixelv((Vector2i(at) + Vector2i(i, -j)).clamp(Vector2i.ZERO, ink.get_size() - Vector2i.ONE)).b)
			if most < 0.5: bare += 1
		ok(bare == 0, "%s: every square of the field has its number, %d have none" % [of, bare])
	key(p, "chart")
	Chart.letters = ""
	var told := [0]
	c.lettered.connect(func() -> void: told[0] += 1)
	var had: Array = [c.reads()]
	for i in 3:
		key(p, "chart_names")
		had.append(c.reads())
	ok(had == ["de", "ru", "en", "de"] if c.army == "heer" else had == ["ru", "de", "en", "ru"], "N goes through them: %s" % [had])
	ok(told[0] == 3 and Chart.letters == "", "each time it is told, and the print alone is what it begins with")
	key(p, "chart_names")
	await wait(30)
	ok(c._hand == Vector2(1, 0) and "русские" in c.words() or c.army == "rkka" and "немецкие" in c.words(), "it is to be seen, and said at the top")
	var kept: Menu = (b.get_parent() as Node).get("menu")
	ok(kept != null and kept.letters == Chart.letters and Menu.new().letters == Chart.letters, "and the settings have it")
	Chart.letters = ""
	c.lettered.emit()
	key(p, "chart")


## The sign lies where the tank is, and goes with it; the line behind it goes through every place it has been at.
func _own_way(b: Battle, p: Player, c: Chart) -> void:
	var sp := b._clear_spot(Vector2(650, 350))
	b.own.place(sp.x, sp.y, 0.6)
	for i in 60: await physics_frame
	key(p, "chart")
	var o := b.own.orders
	var been: Array[Vector2] = []
	var worst := 0.0
	var worst_way := 0.0
	for i in 3600:
		o.throttle = 1.0
		o.steer = 0.6 if i % 900 > 700 else -0.6 if i % 900 in range(300, 500) else 0.0
		await physics_frame
		if i % 10: continue
		been.append(Vector2(b.own.position.x, b.own.position.z))
		await process_frame
		var now := Vector2(b.own.position.x, b.own.position.z)
		var mark := _middle(c._own[3].mesh)
		worst = maxf(worst, mark.distance_to(Chart.on_paper(now, c.army)))
	o.throttle = 0.0
	o.steer = 0.0
	var gone := 0.0
	for i in range(1, been.size()): gone += been[i].distance_to(been[i - 1])
	ok(gone > 50.0, "driven %.0f m" % gone)
	ok(worst < 0.03, "the sign lies on the tank within %.3f mm of the sheet, all the way" % worst)
	var line := c.track.duplicate()
	line.append(been[-1])
	for q in been:
		var d := INF
		for k in range(1, line.size()): d = minf(d, q.distance_to(Geometry2D.get_closest_point_to_segment(q, line[k - 1], line[k])))
		worst_way = maxf(worst_way, d)
	ok(worst_way < 6.0 and c.track[0].distance_to(been[0]) < 20.0 and line.size() > 2 and c._own[1].mesh != null, "the line behind it passes every place within %.1f m, %d points" % [worst_way, line.size()])
	await wait(240)
	var n := c.track.size()
	var last := c.track[-1]
	await wait(240)
	ok(c.track.size() == n and c.track[-1] == last, "while it stands nothing is added")
	key(p, "chart")


## Of the body of the sign: its first four corners, back in mm of the sheet.
func _middle(m: Mesh) -> Vector2:
	var v: PackedVector3Array = m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var q := (v[0] + v[1] + v[2] + v[3]) * 250.0
	return Vector2(q.x, -q.y)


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
		if "w" in what or "W" in what: _driven(b, c, "W" in what)
		for l: String in ["ru", "de", "en"]: if l in what: Chart.letters = l
		c.put_down()
		c.take_up()
		c.sees = Chart.SEES[0]
		c.bring(9.0 if "n" in what.replace("en", "") else -9.0 if "f" in what else 0.0)
		if "m" in what: _drawing(c)
		if "g" in what: Input.action_press("sight")
		for i in 105: await process_frame
		print("head out ", p.head_out())
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/chart_%s_%02d_%s.png" % [a[0], c.army, no, what])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		Input.action_release("sight")
		no += 1
		print("picture ", what, " s ", Time.get_ticks_msec() / 1000)


## As if he had come this way: up the road through the village, or over the fields into the wood.
func _driven(b: Battle, c: Chart, wood: bool) -> void:
	var way := [Vector2(-560, 990), Vector2(-385, 598), Vector2(-231, 256), Vector2(-116, -24), Vector2(-40, -170), Vector2(130, -190), Vector2(330, -330), Vector2(420, -480)]
	if wood: way = [Vector2(-116, -24), Vector2(-300, -60), Vector2(-430, 40), Vector2(-560, 210), Vector2(-740, 260), Vector2(-890, 420)]
	c.track.clear()
	for i in range(1, way.size()): for k in 6: c.track.append((way[i - 1] as Vector2).cubic_interpolate(way[i], way[maxi(i - 2, 0)], way[mini(i + 1, way.size() - 1)], k / 6.0))
	var on_: Vector2 = way[-1] - way[-2]
	b.own.place(way[-1].x, way[-1].y, atan2(on_.x, on_.y))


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
