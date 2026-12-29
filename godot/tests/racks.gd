extends SceneTree
## The loader's place in pictures: the covers, a round in his arms, the breech; and what
## his hand finds where he looks, turret straight and turned.
## godot --path godot --fixed-fps 60 --script res://tests/racks.gd -- <folder or -> <moment...>
## And the form on which the racks are filled in the hall, by mouse, wheel and keys, for both tanks:
## godot --headless --path godot --fixed-fps 60 --script res://tests/racks.gd -- form
const HallTest := preload("res://tests/hall.gd")
const DT := 1.0 / 60.0
var t: Tank
var v: TigerView
var p: Player

func _initialize() -> void: _run()

func turn(sec: float) -> void:
	for i in int(sec / DT):
		for j in 2: t.loader.step(DT * 0.5)
		p._process(DT)
		v.loading._process(DT)

## Looks at a place in the hull's own frame.
func at(q: Vector3, sec := 1.0) -> void:
	for i in int(sec / DT):
		var d: Vector3 = ((v.nodes.hull.global_transform as Transform3D) * q - p.cam.global_position).normalized()
		p.yaw = atan2(d.x, d.z)
		p.pitch = asin(d.y)
		turn(DT)

func _run() -> void:
	await process_frame
	Player.bind()
	var a := OS.get_cmdline_user_args()
	if a.size() > 0 and a[0] == "form":
		root.size = Vector2i(1920, 1080)
		for k: String in ["tiger", "t34"]: await _form(k)
		print("the form of the racks: ", "all right" if bad == 0 else "%d wrong" % bad)
		quit(1 if bad else 0)
		return
	t = Tank.new().setup("tiger", Ground.flat(0.0), 5)
	root.add_child(t)
	t.place(0, 0, 0)
	t.set_physics_process(false)
	t.freeze = true
	v = TigerView.new().setup(t)
	root.add_child(v)
	p = Player.new().setup(t, v, null)
	root.add_child(p)
	p.set_process(false)
	p.set_physics_process(false)
	v.loading.set_process(false)
	for i in 3: await process_frame
	p.take(Player.Seat.LOADER)
	v.set_inside(true)
	v.light_inside(1.0, 0.0, 0.0)
	var l := t.loader
	var h := p.hands
	if a.is_empty() or a[0] == "-":
		# what he reaches: turret straight ahead and turned
		for deg: int in [0, 20, 45, 90, 135, 180, -45, -90, -135]:
			t.turret_yaw = deg_to_rad(deg)
			for i in 4: await process_frame
			p.take(Player.Seat.LOADER)
			var found := {}
			for b: String in l.racks.bins: l.racks.bins[b].want = 1.0 if b in ["k", "lf", "lr"] else 0.0
			turn(2.4)
			for hi: String in ["rf", "rr", "bf", "br", "lf", "lr", "gf", "gr", "floor", "k", "gun"]:
				var aims: Array[Vector3] = []
				var side: float = Stowage.SIDE.get(hi[0], 0.0)
				if hi == "gun": aims.append(l.mouth())
				elif hi == "k": aims.append(Hands.DRIVER)
				elif hi == "floor": aims.append(Stowage.MIDDLE + Basis(Vector3.UP, t.turret_yaw) * Vector3(-0.50, Stowage.HATCH_Y, 0.10))
				elif Stowage.COVER.has(hi): aims.append(Vector3(0.978 * side, 1.5, (Stowage.COVER[hi][2] + Stowage.COVER[hi][3]) * 0.5))
				elif Stowage.LID.has(hi): aims.append(Vector3(0.8 * side, Stowage.LID[hi][0], (Stowage.LID[hi][1] + Stowage.LID[hi][2]) * 0.5))
				if aims.size() > 0:
					at(aims[0], 1.5)
					found[hi] = h.what
					if h.what == "open":
						h.press()
						turn(2.4)
				if hi in ["gun", "k"]: continue
				var n := 0
				for c: Stowage.Cell in l.racks.cells:
					if c.bin != hi or c.kind == "" or not l.racks.loose(c): continue
					at(c.at * Vector3(0, 0, 0.3), 0.5)
					if h.what == "take" and h.cell == c: n += 1
				found[hi] = "%s rounds %d" % [found.get(hi, ""), n]
			print(deg, "  ", found)
		quit()
		return
	RenderingServer.render_loop_enabled = false      # needs --fixed-fps
	for what: String in a.slice(1):
		l.racks = Stowage.new(t.ammo, "AP")
		l.hands = ""
		l.chamber = "AP"
		v.loading._drawn = -1
		t.turret_yaw = 0.0
		l.passing = null
		p.take(Player.Seat.LOADER)
		match what:
			"sit": at(Vector3(-0.2, 2.1, 0.6))
			"shut": at(Vector3(-0.978, 1.5, 0.6), 1.5)
			"half", "open", "rear", "close":
				var b := "rr" if what == "rear" else "rf"
				l.racks.open(b, true)
				at(Vector3(-0.978, 1.5, 0.75 if b == "rf" else -0.1), 0.45 if what == "half" else 2.0)
			"box":
				l.racks.open("bf", true)
				at(Vector3(-0.82, 1.1, 0.7), 2.0)
			"left", "leftbox", "leftshut", "leftrear":
				# the turret looks back, he stands on the other side
				t.turret_yaw = PI * (0.75 if what != "leftrear" else 1.0)
				for i in 4: await process_frame
				p.take(Player.Seat.LOADER)
				if what == "leftbox": l.racks.open("gf", true)
				if what == "leftshut": l.racks.open("lf", false)
				if what == "leftrear": l.racks.open("lr", false)
				at(Vector3(0.88, 1.2 if what == "leftbox" else 1.4, 0.8 if what != "leftrear" else -0.3), 0.45 if what == "leftshut" else 3.0)
			"hatch", "floor", "under":
				if what != "hatch": l.racks.open("floor", true)
				at(Vector3(-0.50, 1.0, 0.36), 2.0)
				if what == "under":
					for c: Stowage.Cell in l.racks.cells: if c.bin == "floor" and l.hands == "" and l.racks.loose(c): l.take(c)
					turn(0.35)
			"driver", "given":
				at(Hands.DRIVER, 1.6)
				if what == "given":
					h.press()
					turn(3.2)
			"draw", "hold":
				l.racks.open("rf", true)
				at(Vector3(-0.978, 1.6, 0.6), 2.0)
				for c: Stowage.Cell in l.racks.cells: if c.bin == "rf" and c.kind == "AP" and l.hands == "" and l.racks.loose(c): l.take(c)
				if what == "draw": turn(0.4)
				else: at(l.mouth() + Vector3(0, 0.1, 0.3), 1.6)
			"ram", "breech":
				l.fired()
				l.breech_open()
				turn(1.0)
				if what == "ram":
					l.hands = "HE"
					at(l.mouth(), 1.0)
					l.load_gun()
					turn(0.36)
				else: at(l.mouth(), 1.0)
			"case":
				at(l.mouth() + Vector3(0, -0.1, -0.3), 1.0)
				l.fired()
				l.breech_open()
				turn(0.1)
		RenderingServer.render_loop_enabled = true
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/racks_%s.png" % [a[0], what])
		RenderingServer.render_loop_enabled = false
		print(what, ": ", h.what, " / ", h.hint, " eye ", p.cam.global_position)
	quit()


# ---- the form

var bad := 0
var told: Array = []


func ok(yes: bool, what: String) -> void:
	if yes: return
	bad += 1
	print("WRONG: ", what)


func point(at_: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at_
	e.global_position = at_
	root.push_input(e, true)


func press(at_: Vector2, which := MOUSE_BUTTON_LEFT, down := true) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = which
	e.pressed = down
	e.position = at_
	e.global_position = at_
	root.push_input(e, true)


func click(at_: Vector2, which := MOUSE_BUTTON_LEFT) -> void:
	point(at_)
	press(at_, which)
	press(at_, which, false)
	await process_frame


func tap(u: HangarUi, k: Key) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = k
	e.keycode = k
	e.pressed = true
	u.input(e)
	await process_frame


## The numbers on the page are what lies in the tank.
func _true(b: StowBoard, what: String) -> void:
	var tank := b.desk.hangar.tank
	for k: String in b._kinds:
		var n := 0
		for q: String in b._tallies:
			var t_: HallRounds.Tally = b._tallies[q][k]
			ok(t_.value == (b.plan[q] as Array).count(k) and t_.usual == (b._usual[q] as Array).count(k), "%s: %s of %s in %s" % [what, t_.value, k, q])
			n += t_.value
		ok(b._sums[k].value == n and int(tank.ammo.get(k, 0)) == n, "%s: %d of %s on the page, %d at the foot, %d in the tank" % [what, n, k, b._sums[k].value, tank.ammo.get(k, 0)])


func _form(k: String) -> void:
	told.clear()
	var h := HallTest.Still.new()
	root.add_child(h)
	h.setup(k)
	var u := HangarUi.new().setup(h)
	root.add_child(u)
	u.stowed.connect(func(kind: String, plan: Dictionary) -> void:
		told.append(plan)
		h.racks[kind] = plan)
	await process_frame
	await tap(u, KEY_B)
	await process_frame
	var b := u.board
	var tiger := k == "tiger"
	var a: String = "rf" if tiger else "bustle"        # a rack that is full of several, one that is full of one kind
	var c: String = "lr" if tiger else "f2"
	for f: String in b.page.faults(): ok(false, "%s: %s" % [k, f])
	ok(b._rows.size() == StowBoard.PLACE[k].size(), k + ": a line for every rack")
	ok(root.gui_get_focus_owner() == null, k + ": the form has taken the keys")
	_true(b, k + " as usual")
	# numbers by mouse and wheel; in a full rack the new one takes the place of another
	var full: int = b.plan[a].size()
	var he: HallRounds.Tally = b._tallies[a].HE
	var was := he.value
	var all := b.total("AP") + b.total("HE") + b.total(b._kinds[2])
	await click(b.spot_of(he))
	ok(he.value == was + 1 and b.brush == "HE" and b._bin == a and h.bin == a, "%s: a click writes one more: %d, %s, %s" % [k, he.value, b.brush, h.bin])
	await click(b.spot_of(he), MOUSE_BUTTON_WHEEL_UP)
	ok(he.value == was + 2 and (b.plan[a] as Array).count("") == 0 and b.plan[a].size() == full, "%s: the wheel too: %d" % [k, he.value])
	ok(b._sums[""].value == all, k + ": as many as before in all")
	_true(b, k + " exchanged")
	await click(b.spot_of(he), MOUSE_BUTTON_RIGHT)
	await click(b.spot_of(he), MOUSE_BUTTON_WHEEL_DOWN)
	ok(he.value == was and (b.plan[a] as Array).count("") == 2, "%s: the right button and the wheel take away: %d" % [k, he.value])
	ok(told.size() == 4, "%s: every change is told once: %d" % [k, told.size()])
	_true(b, k + " taken out")
	# the whole rack by its name
	await click(b.spot_of(b._brushes.AP))
	ok(b.brush == "AP" and b._brushes.AP.on and not b._brushes.HE.on, k + ": the head of a column chooses the round")
	var before := (b.plan[c] as Array).duplicate()
	point(b.spot_of(b._rows[c]))
	await process_frame
	ok(b._bin == a and h.bin == a, k + ": a pointer that passes over a name opens another rack")
	for m: Control in b._tallies[c].values():
		point(b.spot_of(m))
		await process_frame
	ok(b._bin == a, k + ": and one that passes over its numbers")
	await click(b.spot_of(b._rows[c]))
	ok(b._bin == c and h.bin == c and b.plan[c] == before, k + ": the first click on a name only opens the rack")
	await click(b.spot_of(b._rows[c]))
	ok((b.plan[c] as Array).count("AP") == b.plan[c].size(), k + ": the second fills it")
	await click(b.spot_of(b._rows[c]), MOUSE_BUTTON_RIGHT)
	ok((b.plan[c] as Array).count("") == b.plan[c].size() and h.bin == c, k + ": and empties it")
	_true(b, k + " emptied")
	# the keys
	for q: Array in [[KEY_Z, "AP"], [KEY_X, "HE"], [KEY_V, b._kinds[2]]]:
		await tap(u, q[0])
		ok(b.brush == q[1], "%s: key for %s chooses %s" % [k, q[1], b.brush])
	await tap(u, KEY_DELETE)
	ok(b.brush == "" and b._brushes[""].picked, k + ": Delete")
	await tap(u, KEY_X)
	b._go_to(c)
	await tap(u, KEY_RIGHT)
	await tap(u, KEY_RIGHT)
	await tap(u, KEY_LEFT)
	ok((b.plan[c] as Array).count("HE") == 1, "%s: the arrows write: %d" % [k, (b.plan[c] as Array).count("HE")])
	var names: Array = b._rows.keys()
	await tap(u, KEY_DOWN)
	ok(b._bin == names[(names.find(c) + 1) % names.size()], k + ": down to the next rack")
	await tap(u, KEY_UP)
	ok(b._bin == c, k + ": and up again")
	# single places in the drawing
	var i := 0
	while b._cells[i].bin != c: i += 1
	await tap(u, KEY_Z)
	var f := b._field
	var spot := func(n: int) -> Vector2: return b.spot_of(f, f.place(b.spot(b._cells[n])) / f.size)
	await click(spot.call(i))
	ok(b.plan[c][0] == "AP", "%s: a click on a ring puts a round there: %s" % [k, b.plan[c]])
	await click(spot.call(i), MOUSE_BUTTON_RIGHT)
	ok(b.plan[c][0] == "", "%s: the right button takes it out: %s" % [k, b.plan[c]])
	told.clear()
	point(spot.call(i))
	press(spot.call(i))
	point(spot.call(i + 1))
	press(spot.call(i + 1), MOUSE_BUTTON_LEFT, false)
	await process_frame
	ok((b.plan[c] as Array).count("AP") == 2 and told.size() == 1, "%s: drawn over with the button down: %s, told %d times" % [k, b.plan[c], told.size()])
	_true(b, k + " by places")
	if tiger:
		await click(b.spot_of(b._tallies.k.HE))
		await tap(u, KEY_X)
		for q in 2: await click(b.spot_of(b._rows.k))
		ok((b.plan.k as Array).count("HE") == 0, "tiger: HE in the box of the driver")
		b._go_to("k")
		ok("93 см" in b._word.says(), "tiger: he is not told why: " + b._word.says())
	# the gun, all out, as usual, done
	var gun: String = b.plan.gun
	await click(b.spot_of(b._gun))
	ok(b.plan.gun != gun and h.tank.loader.chamber == b.plan.gun, "%s: another round in the gun: %s" % [k, b.plan.gun])
	await click(b.spot_of(_word(b, "Выложить всё")))
	ok(b._sums[""].value == 0 and h.tank.loader.chamber == "" and "пуст" in b._word.says(), "%s: all out: %d, %s" % [k, b._sums[""].value, b._word.says()])
	_true(b, k + " empty")
	told.clear()
	await click(b.spot_of(_word(b, "Как обычно")))
	ok(b.plan == b._usual and told == [{}], "%s: as usual: %s" % [k, told])
	_true(b, k + " as usual again")
	for n: String in b._rows:
		b._go_to(n)
		await process_frame
		for q: String in b.page.faults(): ok(false, "%s %s: %s" % [k, n, q])
	await click(b.spot_of(_word(b, "Готово (B)")))
	ok(not b.visible and u.card.visible and h.bin == "", k + ": done")
	u.queue_free()
	h.queue_free()
	await process_frame


func _word(b: StowBoard, what: String) -> Control:
	for n: Node in b.page.body.get_children(): if n is HallMarks.Line and (n as HallMarks.Line).left == what: return n
	return null
