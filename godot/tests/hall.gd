extends SceneTree
## Pictures of the hangar. godot --path godot --fixed-fps 60 --script res://tests/hall.gd -- <folder> <look> ...
## The papers alone over a picture of the hall, without hall and tank (quick and small):
##   godot --path godot --fixed-fps 30 --script res://tests/hall.gd -- still <folder> <picture.png> <tiger|t34> <what...>
##   what: a seat -1..4, away, say, point, racks[:bin], racks_mine, fly, film
## Without words, all checks of the papers: godot --headless --path godot --script res://tests/hall.gd
var bad := 0
var said: Array = []


## The hall without its walls and the tank without its looks: enough for the papers.
class Still extends Hangar:
	var got := 0                 ## what the papers have let through

	func setup(first := "tiger") -> Hangar:
		add_child(wing)
		stand(first)
		return self

	func stand(k: String) -> void:
		kind = k
		if tank: tank.queue_free()
		tank = Tank.new().setup(k, Ground.flat(0.0), 1)
		tank.freeze = true
		tank.stow(racks.get(k, {}))
		add_child(tank)
		tank.set_physics_process(false)
		seat = OUTSIDE
		up = false
		lids = false
		bin = ""

	func has_inside() -> bool: return true
	func can_look_out() -> bool: return seat in ([0, 2, 3, 4] if kind == "tiger" else [0, 2, 3])
	func fly(on: bool) -> void: free = on
	func show_bin(b: String) -> void: bin = b
	func input(_e: InputEvent) -> void: got += 1
	func _process(_dt: float) -> void: pass

	func look_out(on: bool) -> void:
		up = on
		tank.hatches.want[own_lid()] = 1.0 if on else 0.0

	func go(s: int) -> void:
		free = false
		up = false
		seat = s


## A film with nothing in it but its words.
class Words extends Replay:
	func facts() -> PackedStringArray: return ["Бронебойный, 88 мм", "640 м, в полёте 0,83 с, у цели 741 м/с", "Вход: левый борт корпуса, угол от нормали 24°"]
	func headline() -> String: return "Т-34-85 подбит"
	func outcome() -> String: return "Огонь добрался до снарядов, боекомплект взорвался"

func _initialize() -> void: _run()

func _run() -> void:
	var how := OS.get_cmdline_user_args()
	if how.is_empty() or how[0] == "still":
		if how.is_empty(): await _check()
		else: await _papers(how)
		quit(1 if bad else 0)
		return
	var a := PackedStringArray()      # --data=: where the project has no models, the packs of a finished game
	for q in OS.get_cmdline_user_args():
		if q == "--clean": continue
		if not q.begins_with("--data="): a.append(q)
		else: Packs.mount([q.trim_prefix("--data=")])
	root.disable_3d = true          # nothing is drawn until the picture is set; needs --fixed-fps
	await process_frame
	Player.bind()
	var h := Hangar.new()
	root.add_child(h)
	h.setup()
	root.msaa_3d = Viewport.MSAA_2X
	h.touched = true
	h.hall.settle(2 if a.size() > 2 and a[2] != "nofog" else 1)
	var page := HangarUi.new().setup(h)
	var glass := CanvasLayer.new()
	root.add_child(glass)
	glass.add_child(page)
	var what: String = a[1]
	var own := ""
	if "--clean" in OS.get_cmdline_user_args(): glass.visible = false          # the tank alone
	if what.begins_with("t34_"):      # the same looks at the other tank
		own = "t34_"
		what = what.trim_prefix("t34_")
		h.stand("t34")
		page._dress()
	match what:
		"back": h.yaw = 3.6; h.pitch = -0.35; h.away = 6.0
		"kit_l": h.yaw = 1.15; h.pitch = -0.42; h.away = 3.4; h.aim = Vector3(0.6, 1.3, -0.3)
		"kit_r": h.yaw = -1.15; h.pitch = -0.42; h.away = 3.4; h.aim = Vector3(-0.6, 1.3, -0.3)
		"kit_b": h.yaw = 3.5; h.pitch = -0.4; h.away = 3.4; h.aim = Vector3(0, 1.3, -1.6)
		"side": h.yaw = 1.62; h.pitch = -0.05; h.away = 6.5
		"near": h.yaw = 0.35; h.pitch = -0.2; h.away = 1.2; h.aim = Vector3(0.4, 1.6, 2.0)
		"jam":
			h.yaw = 0.9
			h.pitch = -0.5
			h.away = 2.0
			h.aim = Vector3(0.5, 2.0, 1.2)
			h.open_lids(true)
		"right":
			h.yaw = -0.8
			h.pitch = -0.45
			h.away = 1.4
			h.aim = Vector3(-0.4, 2.1, 1.0)
			h.open_lids(true)
		"mask": h.yaw = 0.25; h.pitch = -0.72; h.away = 0.9; h.aim = Vector3(0.0, 2.45, 1.45)
		"collar": h.yaw = 0.2; h.pitch = 0.06; h.away = 1.6; h.aim = Vector3(0.0, 1.95, 1.4)
		"under": h.yaw = 0.35; h.pitch = -0.03; h.away = 0.35; h.aim = Vector3(0.0, 1.98, 1.5)
		"end": h.yaw = -0.9; h.pitch = -0.6; h.away = 0.3; h.aim = Vector3(-0.72, 2.45, 1.45)
		"corner": h.yaw = 0.75; h.pitch = -0.25; h.away = 0.45; h.aim = Vector3(0.8, 2.4, 1.35)
		"seam": h.yaw = 1.2; h.pitch = -0.7; h.away = 0.5; h.aim = Vector3(0.95, 2.55, 0.9)
		"open": h.yaw = 2.2; h.pitch = -0.75; h.away = 2.2; h.aim = Vector3(0, 2.4, 0); h.open_lids(true)
		"stern": h.yaw = 3.75; h.pitch = -0.12; h.away = 1.9; h.aim = Vector3(0, 1.15, -2.9); h.open_lids(true)
		"gate": h.yaw = 3.14; h.pitch = -0.02; h.away = 5.0
		"rounds": h.yaw = 1.2; h.pitch = -0.25; h.away = 0.4; h.aim = Vector3(1.8, 1.0, 1.0)
		"t34":
			h.stand("t34")
			page._dress()
		"commander": page.go(0)
		"gunner": page.go(1)
		"slit", "slit0":
			page.go(0)
			h._look.y = 0.0
			h._want_fov = 26.0
			if what == "slit0": for q: Array in (h.view as TigerView).slits: for c: Node3D in q[0].get_children(): c.visible = false
		"loader": page.go(2)
		"driver": page.go(3)
		"radio": page.go(4)
		"out": page.go(0); h.look_out(true)
		"ui": pass
		"racks": page.stow(true)
		"driver_out": page.go(3); h.look_out(true)
	if a.size() > 2: h.hall.env.volumetric_fog_enabled = a[2] != "nofog"
	if a.size() > 4:          # another place for the eye, to try it: x,y,z,turn
		var q := a[4].split_floats(",")
		h.probe_eye = Vector3(q[0], q[1], q[2])
		h._look.x += q[3]
	if what.begins_with("fly"):      # fly:x,y,z,turn,nod in the hull's frame
		var q := what.trim_prefix("fly:").split_floats(",")
		page.fly(true)
		h.wing.at = Vector3(q[0], q[1], q[2])
		h.wing.yaw = q[3]
		h.wing.pitch = q[4]
		if what.ends_with(",open"): h.open_lids(true)
		if what.ends_with(",aside"):      # the turret out of the way of the engine hatch
			h.tank.turret_yaw = PI * 0.5
			h.open_lids(true)
		what = "fly_" + what.trim_prefix("fly:").replace(",", "_")
	for i in 120:
		if what == "jam" and i > 50: h.turn_gun(1.0 / 60.0, 0.0)
		await process_frame
	root.disable_3d = false
	for i in (5 if a.size() < 4 else int(a[3])): await process_frame
	root.get_texture().get_image().save_png("%s/hall_%s.png" % [a[0], own + what])
	print("done ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	quit()


# ---- the papers alone

func _page(kind: String) -> HangarUi:
	var h := Still.new()
	root.add_child(h)
	h.setup(kind)
	var u := HangarUi.new().setup(h)
	root.add_child(u)
	u.foes_chosen.connect(func(n: int) -> void: u.count(clampi(n, 1, 5)))
	u.stowed.connect(func(k: String, plan: Dictionary) -> void:
		if plan.is_empty(): h.racks.erase(k)
		else: h.racks[k] = plan)
	return u


func _papers(a: PackedStringArray) -> void:
	await process_frame
	Player.bind()
	var back := TextureRect.new()
	back.texture = ImageTexture.create_from_image(Image.load_from_file(a[2]))
	back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(back)
	RenderingServer.render_loop_enabled = false
	var u := _page(a[3])
	for what: String in a.slice(4):
		var t := Time.get_ticks_msec()
		u.card.put_away(what == "away")
		u.fly(false)
		u.stow(false)
		u.visible = what != "film"
		if what.is_valid_int(): u.go(int(what))
		if what == "say": u.hangar.said.emit("Люк мехвода не закрывается: мешает ствол. Отведи башню")
		if what == "fly":
			u.fly(true)
			u._air.time = 0 if a[3] == "t34" else -1
		if what.begins_with("racks"):
			u.stow(false)
			u.stow(true)
			if ":" in what: u.board._go_to(what.get_slice(":", 1))
			if what == "racks_mine":
				for i in 5: u.board.turn("rf" if a[3] == "tiger" else "bustle", "HE", 1)
				u.board.turn("lr" if a[3] == "tiger" else "f2", "AP", -1)
				u.board.turn("k" if a[3] == "tiger" else "f2", "AP", 1)
				u.board._take("HE")
		var film: Reel = null
		if what == "film": film = _film()
		print(what, " in ", Time.get_ticks_msec() - t, " ms")
		RenderingServer.render_loop_enabled = false      # needs --fixed-fps
		for i in 24:
			if what == "point" and i == 4: point(u.list.spot_of(u.list.lines.campaign))
			await process_frame
		RenderingServer.render_loop_enabled = true
		for i in 4: await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s_%s.png" % [a[1], a[3], what.replace(":", "_")])
		if film:
			film.show_.queue_free()
			film.queue_free()


func _film() -> Reel:
	var w := Words.new()
	root.add_child(w)
	w.set_process(false)
	w.cam.position = Vector3(5.5, 2.2, 5.5)
	w.cam.look_at(Vector3(0, 1.2, 0))
	w.on = true
	w.t = 9.0
	w.marks_at = {"touch": 3.0, "last": 6.0, "end": 14.0}
	for q: Array in [[Vector3(1.2, 1.0, 1.4), "Мехвод: убит", "попало в грудь", Replay.RED, 2], [Vector3(0.9, 1.3, -0.4), "Снаряд: вспыхнул порох", "ящик у правого борта", Replay.RED, 2], [Vector3(-0.8, 1.9, 0.2), "Заряжающий: ранен", "осколок в плечо", Replay.AMBER, 1],
			[Vector3(0.2, 2.3, 0.3), "Прицел цел", "", Replay.PALE, 0], [Vector3(-0.4, 1.0, -2.2), "Двигатель: не заводится", "пробит блок", Replay.RED, 2]]:
		w.notes.append({"at": q[0], "text": q[1], "sub": q[2], "tone": q[3], "bad": q[4], "born": 3.2, "key": ""})
	var r := Reel.new().setup(w)
	r.many = 3
	root.add_child(r)
	return r


# ---- checks

func ok(yes: bool, what: String) -> void:
	if yes: return
	bad += 1
	print("WRONG: ", what)


func hear(u: HangarUi) -> void:
	for n: String in ["fight", "menu", "campaign", "desk"]: u.connect(n, func() -> void: said.append(n))
	u.foes_chosen.connect(func(n: int) -> void: said.append("foes %d" % n))
	u.shown.connect(func(k: String) -> void: said.append("shown " + k))
	u.stowed.connect(func(_k: String, plan: Dictionary) -> void: said.append("stowed %d" % plan.size()))


func press(p: Vector2, which := MOUSE_BUTTON_LEFT, down := true) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = which
	e.pressed = down
	e.position = p
	e.global_position = p
	root.push_input(e, true)


func point(p: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = p
	e.global_position = p
	root.push_input(e, true)


func click(p: Vector2, which := MOUSE_BUTTON_LEFT) -> void:
	point(p)
	press(p, which)
	press(p, which, false)
	await process_frame


func tap(u: HangarUi, k: Key, echo := false) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = k
	e.keycode = k
	e.pressed = true
	e.echo = echo
	root.push_input(e, true)                 # the hall must not have the focus: then the turret would not turn
	u.input(e)
	await process_frame


func clean(p: Page, what: String) -> void:
	for f: String in p.faults(): ok(false, "%s: %s" % [what, f])


## The capitals of all that is typed, printed or written there, px of a screen 1080 high.
func letters(s: HallSheet, what: String) -> void:
	for n: Node in s.page.body.get_children():
		if n is Pieces.Typed: ok((n as Pieces.Typed).pitch * 1.03 * s.close >= 14.95, "%s: small letters in \"%s\"" % [what, (n as Mark).says()])
		elif n is Pieces.Choice: ok((n as Pieces.Choice).pitch * 1.03 * s.close >= 14.95, "%s: small letters in \"%s\"" % [what, (n as Mark).says()])
		elif n is Pieces.Printed:
			var em := (n as Pieces.Printed).tall
			var face := (n as Pieces.Printed).face
			ok(em * {"form": 0.655, "block": 0.655, "title": 0.70}.get(face, 0.712) * s.close >= 14.95, "%s: small letters in \"%s\", %s %.2f" % [what, (n as Mark).says(), face, em])


func _check() -> void:
	await process_frame
	Player.bind()
	root.size = Vector2i(1920, 1080)
	for k: String in ["tiger", "t34"]:
		var u := _page(k)
		hear(u)
		var h := u.hangar as Still
		await process_frame
		await process_frame
		_all_whole(u, k)
		await _slip(u, h, k)
		await _keys(u, h, k)
		await _leaves(u, h, k)
		await _free(u, h, k)
		u.queue_free()
		h.queue_free()
		await process_frame
	print("the papers of the hall: ", "all right" if bad == 0 else "%d wrong" % bad)


## All sheets on the screen, at each of his screens; the tank stays free in the middle.
func _all_whole(u: HangarUi, k: String) -> void:
	for room: Vector2 in [Vector2(1920, 1080), Vector2(2580, 1080)]:
		u.set_anchors_preset(Control.PRESET_TOP_LEFT)
		u.size = room
		u._place()
		u.card._up = -1.0
		u.card._process(0.0)
		var all := Rect2(Vector2.ZERO, room)
		var l := u.list.get_global_rect()
		ok(all.encloses(l), "%s: the slip hangs over the edge at %s" % [k, room])
		ok(u.card.position.x > 0.0 and u.card.position.y > 200.0, "%s: the card is too high at %s: %s" % [k, room, u.card.position])
		ok(l.position.x - (u.card.position.x + u.card.size.x) > room.x * 0.45, "%s: no room for the tank between the papers at %s" % [k, room])
		u.board.fill()
		u._place()
		ok(all.encloses(Rect2(u.board.position, u.board.size)) and u.board.position.x + u.board.size.x < Hangar.PAGE, "%s: the list of rounds does not fit at %s: %s %s" % [k, room, u.board.position, u.board.size])
	u.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	u.hangar.show_bin("")
	clean(u.list.page, k + " slip")
	letters(u.list, k + " slip")
	ok(root.gui_get_focus_owner() == null, k + ": a paper has taken the keys")


## Every line of the slip under the mouse.
func _slip(u: HangarUi, h: Still, k: String) -> void:
	var other := "tiger" if k == "t34" else "t34"
	var l := u.list
	for q: Array in [["campaign", "campaign"], ["menu", "menu"], ["desk", "desk"]]:
		said.clear()
		await click(l.spot_of(l.lines[q[0]]))
		ok(said == [q[1]], "%s: the line %s says %s" % [k, q[0], said])
	u.count(2)
	said.clear()
	await click(l.spot_of(l.lines.more))
	ok(said == ["foes 3"] and l.foes.value == 3, "%s: one enemy more: %s" % [k, said])
	await click(l.spot_of(l.lines.less))
	await click(l.spot_of(l.foes))
	await click(l.spot_of(l.foes), MOUSE_BUTTON_RIGHT)
	await click(l.spot_of(l.foes), MOUSE_BUTTON_WHEEL_UP)
	await click(l.spot_of(l.foes), MOUSE_BUTTON_WHEEL_DOWN)
	ok(said == ["foes 3", "foes 2", "foes 3", "foes 2", "foes 3", "foes 2"] and l.foes.value == 2, "%s: the number of enemies: %s" % [k, said])
	point(l.spot_of(l.lines.racks))
	await process_frame
	ok(l.lines.racks.hot and not l.lines.fly.hot, k + ": no pencil under the line he points at")
	await click(l.spot_of(l.lines.racks))
	ok(u.board.visible and not u.card.visible and l.lines.racks.picked, k + ": the list of rounds has not come")
	await click(l.spot_of(l.lines.racks))
	ok(not u.board.visible and u.card.visible and not l.lines.racks.picked, k + ": the list of rounds has not gone")
	await click(l.spot_of(l.lines.fly))
	ok(h.free and u.free and not l.visible and not u.card.visible and u._air.visible, k + ": he does not fly")
	u.fly(false)
	ok(not h.free and l.visible and u.card.visible and not u._air.visible, k + ": he has not come back")
	await click(l.spot_of(l.lines.lids))
	ok(h.lids and h.tank.hatches.want.values().min() == 1.0, k + ": the lids do not open")
	await process_frame
	ok(l.lines.lids.left == "Закрыть люки", k + ": the line of the lids says " + l.lines.lids.left)
	await click(l.spot_of(l.lines.lids))
	ok(not h.lids, k + ": the lids do not shut")
	await click(l.spot_of(l.lines.out))
	ok(not h.up and l.lines.out.out, k + ": out of a lid from outside the tank")
	u.go(0)
	await process_frame
	ok(not l.lines.out.out and l.lines.out._blue == null and l.lines.out.usable, k + ": the lid is struck out for the commander")
	await click(l.spot_of(l.lines.out))
	await process_frame
	ok(h.up and l.lines.out.left == "Сесть вниз" and l.lines.lids.left == "Сесть, люк открыт", "%s: up through the lid: %s, %s" % [k, l.lines.out.left, l.lines.lids.left])
	await click(l.spot_of(l.lines.lids))
	await process_frame
	ok(not h.up and l.lines.lids.left == "Закрыть свой люк", "%s: down again, the lid open: %s" % [k, l.lines.lids.left])
	if k == "t34":
		u.go(1)
		await process_frame
		ok(l.lines.lids.left == "Своего люка нет" and not l.lines.lids.usable and not l.lines.out.usable, "t34: the gunner has a lid: " + l.lines.lids.left)
		u.go(3)
		await process_frame
		ok(l.lines.out.left == "Открыть люк", "t34: the driver: " + l.lines.out.left)
		await click(l.spot_of(l.lines.out))
		await process_frame
		ok(h.up and l.lines.out.left == "Закрыть люк", "t34: the driver, open: " + l.lines.out.left)
	u.go(-1)
	said.clear()
	await click(l.spot_of(l.lines.other))
	ok(said == ["shown " + other] and h.kind == other and u.card.kind == other and l.page.side == ("de" if other == "tiger" else "ru"), "%s: the other tank: %s" % [k, said])
	await click(l.spot_of(l.lines.other))
	ok(h.kind == k and u.card.title.get("text") == ("Tiger 131" if k == "tiger" else "Т-34-85"), k + ": and back")
	said.clear()
	await click(l.spot_of(l.stamp))
	for i in 60: await process_frame
	ok(said == ["fight"], "%s: the stamp says %s" % [k, said])
	# what the hand does beside the lines is for the tank
	var bare := l.get_global_transform() * Vector2(4.0, 12.0)
	h.got = 0
	press(bare)
	point(bare + Vector2(20, 0))
	press(bare, MOUSE_BUTTON_LEFT, false)
	await click(bare, MOUSE_BUTTON_WHEEL_UP)
	ok(h.got >= 5, "%s: bare paper keeps the mouse from the tank: %d" % [k, h.got])
	# a drag that has begun in the hall goes on over the papers
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = true
	u.input(e)
	ok(HallSheet.dragging, k + ": the hall does not know that it is being turned")
	e.pressed = false
	u.input(e)
	ok(not HallSheet.dragging, k + ": the hall is still being turned")


func _keys(u: HangarUi, h: Still, k: String) -> void:
	for q: Array in [[KEY_K, "campaign"], [KEY_TAB, "desk"], [KEY_MINUS, "foes 1"], [KEY_EQUAL, "foes 2"], [KEY_KP_ADD, "foes 3"], [KEY_KP_SUBTRACT, "foes 2"]]:
		said.clear()
		await tap(u, q[0])
		ok(said == [q[1]], "%s: key %s says %s" % [k, OS.get_keycode_string(q[0]), said])
	for i in 6:
		await tap(u, KEY_0 + i)
		ok(h.seat == i - 1 and u.card.seat == i - 1, "%s: key %d, seat %d, leaf %d" % [k, i, h.seat, u.card.seat])
	await tap(u, KEY_1)
	await tap(u, KEY_O)
	ok(h.up, k + ": O")
	await tap(u, KEY_O)
	await tap(u, KEY_L)
	ok(not h.up and h.tank.hatches.want[h.own_lid()] == 1.0, k + ": L from a seat")
	await tap(u, KEY_0)
	await tap(u, KEY_L)
	ok(h.lids, k + ": L from outside")
	await tap(u, KEY_L)
	await tap(u, KEY_T)
	ok(h.kind != k, k + ": T")
	await tap(u, KEY_T)
	await tap(u, KEY_P)
	ok(h.free, k + ": P")
	await tap(u, KEY_P)
	ok(not h.free, k + ": P again")
	await tap(u, KEY_P)
	await tap(u, KEY_2)
	ok(not h.free and h.seat == 1, k + ": a seat out of the free flight")
	await tap(u, KEY_C)
	ok(HallCard.away, k + ": C")
	await tap(u, KEY_C)
	ok(not HallCard.away, k + ": C again")
	await tap(u, KEY_B)
	ok(u.board.visible, k + ": B")
	await tap(u, KEY_3)
	ok(not u.board.visible and h.seat == 2, k + ": a seat out of the list of rounds")
	await tap(u, KEY_0)
	await tap(u, KEY_B)
	said.clear()
	await tap(u, KEY_ENTER)
	for i in 60: await process_frame
	ok(said == ["fight"] and not u.board.visible, "%s: Enter over the list of rounds: %s" % [k, said])
	said.clear()
	await tap(u, KEY_P)
	await tap(u, KEY_ENTER)
	ok("fight" in said, "%s: Enter out of the free flight: %s" % [k, said])
	u.fly(false)
	h.got = 0
	await tap(u, KEY_W, true)
	ok(h.got == 1, k + ": the hall does not hear what is held down")


## The leaves of the card: every seat by its tab, nothing cut, nothing on anything else, all that was said before.
func _leaves(u: HangarUi, h: Still, k: String) -> void:
	var c := u.card
	var seats: Array = HangarUi.SEATS if k == "tiger" else HangarUi.SEATS_T34
	for i in range(5, -1, -1):
		c._up = -1.0
		c._process(0.0)
		await click(c.spot_of(c.tabs[i]))
		ok(h.seat == i - 1 and c.seat == i - 1, "%s: tab %d leads to seat %d" % [k, i, h.seat])
		clean(c.page, "%s leaf %d" % [k, i])
		letters(c, "%s leaf %d" % [k, i])
		ok(c.need < HallCard.HIGH and (c.need + HallCard.TAB) * c.close < 860.0, "%s leaf %d is %d mm long" % [k, i, c.need])
		if i == 0: continue
		var there := ""
		for m: Mark in c.text: there += m.says() + " "
		there = " ".join(there.replace("\n", " ").split(" ", false))
		for q: String in [seats[i - 1][1], seats[i - 1][2]] + Array(Hud.hands(k, i - 1).split("·")):
			var want := HallSheet.typeable(q.strip_edges()) if k == "tiger" else q.strip_edges()
			ok(want in there, "%s leaf %d has lost: %s" % [k, i, want])
	# put away by its line, taken out by its edge
	c._up = -1.0
	c._process(0.0)
	await click(c.spot_of(c._hide))
	ok(HallCard.away, k + ": the card is not put away")
	c._up = -1.0
	c._process(0.0)
	var y := c.get_global_rect().position.y
	ok(y > 940.0 and y < 1010.0, "%s: put away, the card begins at %d" % [k, y])
	await click(Vector2(c.position.x + 300.0, 1070.0))
	ok(not HallCard.away, k + ": the edge does not take the card out")


func _free(u: HangarUi, h: Still, k: String) -> void:
	u.fly(true)
	for t in [0, -1]:
		u._air.time = t
		await process_frame
		await process_frame
		clean(u._air.sheet.page, k + " free flight")
		letters(u._air.sheet, k + " free flight")
	ok(u._air._speed.says() == "скорость 7,0 м/с", "%s: speed \"%s\"" % [k, u._air._speed.says()])
	var there := ""
	for m: Node in u._air.sheet.page.body.get_children(): there += (m as Mark).says().replace("\n", " ") + "|"
	for q: Array in HangarUi.AIR: for w: String in q: if w != "": ok(HallSheet.typeable(w) in there, "%s: free flight has lost: %s" % [k, w])
	# in the fight the clock of the game stands still under it
	Engine.time_scale = 0.0
	u.set_process(false)             # it would take the note away again
	u._air.note = "Внутри пусто"
	var c := InputEventKey.new()
	c.physical_keycode = KEY_C
	c.pressed = true
	root.push_input(c, true)
	for i in 200: await process_frame
	Engine.time_scale = 1.0
	ok(u._air.away and u._air.sheet.position.y < -200.0 and u._air.slip.visible, "%s: with the time standing the card stays at %d" % [k, u._air.sheet.position.y])
	u.set_process(true)
	u._air.note = ""
	u._air.away = false
	await process_frame
	u.fly(false)
	var long := "Люк мехвода не закрывается: мешает ствол. Отведи башню"
	h.said.emit(long)
	await process_frame
	ok(u._tell.text == long and u._tell.visible, k + ": nothing is said")
	clean(u._tell.page, k + " said")
	letters(u._tell, k + " said")
	u._tell.left = 0.0
	for i in 60: await process_frame

