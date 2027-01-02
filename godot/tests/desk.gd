extends SceneTree
## The commander's table.
## Pictures: xvfb-run ... godot --path godot --resolution 1920x1080 --script res://tests/desk.gd -- shot <de|ru> <out.png> [lean|hover N|all [N]|flat]
## Without a picture, all checks: godot --headless --path godot --script res://tests/desk.gd

var bad := 0
var said: Array = []


func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 2 and a[0] == "shot": await _shot(a)
	else:
		for side: String in ["de", "ru"]: await _check(side)
		await _pieces()
		print("desk: ", "all right" if bad == 0 else "%d wrong" % bad)
	quit(1 if bad else 0)


func _main(d: Desk) -> Sheet:
	for s: Sheet in d.sheets: if s.page and s.page.name != "Chart": return s
	return null


# ---- pictures

func _shot(a: PackedStringArray) -> void:
	var how := a[3] if a.size() > 3 else ""
	var t := Time.get_ticks_msec()
	var d: Desk = null
	if how == "flat":
		var back := ColorRect.new()
		back.color = Color(0.22, 0.25, 0.21)
		back.set_anchors_preset(Control.PRESET_FULL_RECT)
		root.add_child(back)
		var f := FrontPage.page(a[1], func(w: String) -> void: print("chosen ", w)).flat()
		f.position = Vector2(80, 40)
		f.size = Vector2(760, 1000)
		root.add_child(f)
		var g := everything(a[1]).flat()
		g.position = Vector2(920, 40)
		g.size = Vector2(900, 1000)
		root.add_child(g)
	elif how == "all":
		d = Desk.new(a[1])
		d.lean(d.put(everything(a[1]), Vector2.ZERO, -0.8), 0.0, true)
		root.add_child(d)
		await process_frame
		if a.size() > 4:                         # its lower half, the pencil on something there
			d.slide(500.0)
			(_main(d).page.live()[int(a[4])] as Control).grab_focus()
			await create_timer(0.6).timeout
	else:
		d = FrontPage.desk(a[1], func(w: String) -> void: print("chosen ", w))
		root.add_child(d)
	print("made in ", Time.get_ticks_msec() - t, " ms")
	for i in 3: await process_frame
	if how == "lean": d.lean(_main(d), 0.0, true)
	if how == "hover":
		_main(d).page.live()[int(a[4])].grab_focus()
		await create_timer(0.4).timeout
	for i in 4: await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(a[2])


## One sheet with every piece on it.
func everything(side: String) -> Page:
	var p := Page.new(Page.A4 if side == "de" else Page.RU, "de_form" if side == "de" else "ru_form")
	var no := func(v: Variant = null) -> void: said.append(v)
	var x1 := p.mm.x - 18.0
	if side == "de": p.head(20, 18, "s.Panzer-Abteilung 502", "2. Kompanie", "O.U., den\n22.7.1944", x1)
	else: p.typed(20, 18, "41 танковая бригада\n3 танковый батальон")
	p.printed(20, 44, "Боевая ведомость" if side == "ru" else "Einsatzmeldung", 9.0, "title")
	p.printed(20, 51, "печатная строка бланка, книжный шрифт", 4.4, "book_slant")
	p.printed(120, 44, "Узкий шрифт бланка", 5.0, "form")
	p.printed(120, 51, "ОН ЖЕ ЖИРНЫЙ", 5.0, "block")
	p.typed(20, 62, "Напечатано на машинке, две строки.\nВторая: 1234567890 № 131, 88 мм.")
	p.choice(20, 77, "Строка на выбор", "точки ведут", no, x1)
	p.choice(20, 86, "Уже выбрана", "подчёркнута", no, x1).pick()
	p.typed(20, 98, "Нужное обвести:")
	p.strike(76, 98, ["лето", "осень", "зима"], 0, no)
	p.typed(20, 109, "Одно из трёх:")
	p.pick(62, 109, ["легко", "как было", "тяжело"], 1, no)
	p.printed(20, 119, "То же в бланке:", 4.6)
	p.pick(62, 119, ["да", "нет"], 0, no, 4.8)
	p.typed(20, 130, "Громкость:")
	p.scale(58, 130, 0.0, 1.0, 0.7, no)
	p.typed(20, 146, "Врагов:")
	p.number(44, 146, 3, 1, 5, no)
	p.typed(146, 146, "Имя:")
	p.field(158, 146, "", 30.0, no, 12)
	p.typed(76, 146, "было и стало:")
	p.number(114, 146, 2, 1, 5, no).put(4)
	p.table(20, 154, [46.0, 30.0, 30.0], [9.0, 8.0, 8.0], "=-", true)
	for i in 3: p.printed([24, 70, 100][i], 160, ["Снаряд", "Взято", "Осталось"][i], 4.2, "book_bold")
	for i in 2: for k in 3: p.typed([24, 70, 100][k], 168.5 + i * 8.0, [["Бронебойный", "46", "31"], ["Осколочный", "40", "38"]][i][k])
	p.photo(134, 152, load(Sheet.TEX + "photo_%s.webp" % side), 54.0, 2.0)
	p.tape(20, 196, "У ВЪЕЗДА ДВОЕ ТЧК ОНИ ТВОИ ТЧК")
	p.note(22, 212, "Записка от руки,\nещё строка", 7.0, Mark.LEAD)
	p.note(80, 212, "чернилами", 7.0, Mark.NAVY)
	p.note(120, 212, "другая рука", 8.0, Mark.VIOLET, -2.0, "quick")
	p.sign(20, 240, 3)
	p.sign(20, 262, 8, 42.0, Mark.VIOLET)
	p.stamp(120, 240, "В БОЙ", no, 10.0)
	p.seal(76, 264, "3 танковый батальон\n41 танковой бригады", 3.7)
	p.draw([Vector2(140, 268), Vector2(158, 262), Vector2(170, 270), Vector2(186, 262)], 1.4, Mark.BLUE)
	return p


# ---- checks

func ok(yes: bool, what: String) -> void:
	if yes: return
	bad += 1
	print("WRONG: ", what)


func _wait(s: float) -> void: await create_timer(s).timeout


func _point(d: Desk, s: Sheet, m: Control, share := Vector2(0.5, 0.5)) -> Vector2:
	return d.on_screen(s, m.get_transform() * (m.size * share) / Mark.U)


func _move(at: Vector2, held := false) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at
	e.global_position = at
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if held else 0 as MouseButtonMask
	root.push_input(e, true)


func _button(at: Vector2, down: bool, which := MOUSE_BUTTON_LEFT) -> void:
	var e := InputEventMouseButton.new()
	e.position = at
	e.global_position = at
	e.button_index = which
	e.pressed = down
	root.push_input(e, true)


func _click(at: Vector2, which := MOUSE_BUTTON_LEFT) -> void:
	_move(at)
	_button(at, true, which)
	_button(at, false, which)


func _press(code: Key, letter := 0) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.unicode = letter if down else 0
		e.pressed = down
		root.push_input(e, true)


## The front page of one side: every line by mouse and by keys, all of it readable on three screens, nothing drawn at rest.
func _check(side: String) -> void:
	said.clear()
	paused = side == "ru"                       # it also lies over a fight that stands still
	var d := FrontPage.desk(side, func(w: String) -> void: said.append(w))
	var gone := [0]
	d.back.connect(func() -> void: gone[0] += 1)
	root.add_child(d)
	await _wait(0.1)
	var s := _main(d)
	var p := s.page
	var lines := p.live()
	ok(lines.size() == 8, "%s: eight lines, not %d" % [side, lines.size()])
	for f: String in p.faults(): ok(false, side + ": " + f)
	for screen: Vector2i in [Vector2i(1920, 1080), Vector2i(2560, 1440), Vector2i(3440, 1440)]:
		root.size = screen
		await _wait(0.05)
		ok(d.view.size == screen, "%s: the table is %s on a screen of %s" % [side, d.view.size, screen])
		for c: Vector2 in [Vector2.ZERO, Vector2(p.mm.x, 0), p.mm, Vector2(0, p.mm.y)]:
			ok(Rect2(Vector2.ZERO, d.size).encloses(Rect2(d.on_screen(s, c), Vector2.ZERO)), "%s: a corner of the sheet is off a screen of %s" % [side, screen])
		var px := (d.on_screen(s, p.mm * 0.5 + Vector2(0, 5)) - d.on_screen(s, p.mm * 0.5 - Vector2(0, 5))).length() / 10.0 * 1080.0 / d.size.y
		for m: Node in p.body.get_children(): if m is Pieces.Typed:
			ok((m as Pieces.Typed).pitch * 1.03 * px >= 14.9, "%s: \"%s\" has capitals of %.1f px" % [side, (m as Pieces.Typed).says().left(20), (m as Pieces.Typed).pitch * 1.03 * px])
	root.size = Vector2i(1920, 1080)
	await _wait(0.05)
	for i in lines.size():
		var c := lines[i] as Pieces.Choice
		_move(_point(d, s, c, Vector2(0.3, 0.6)))
		await _wait(0.25)
		ok(c.hot and c._line_ != null and c._line_.grown > 0.99, "%s: the pointer is on \"%s\" and no line is under it" % [side, c.says()])
		for o: Control in lines: ok(o == c or (o as Pieces.Choice)._line_ == null or (o as Pieces.Choice)._line_.grown < 0.01, "%s: \"%s\" is still underlined" % [side, o.call("says")])
		_click(_point(d, s, c, Vector2(0.3, 0.6)))
		await _wait(0.25)
		ok(said.size() == i + 1 and said[i] == FrontPage.NAMES[i], "%s: a click on \"%s\" gave %s" % [side, c.says(), said])
		c.pick(false)
	_move(Vector2(5, 5))
	await _wait(0.1)
	said.clear()
	lines[7].release_focus()
	for i in lines.size():
		_press(KEY_DOWN)
		await _wait(0.2)
		ok(p.gui_get_focus_owner() == lines[i] and lines[i].get("hot"), "%s: the arrow did not come to line %d" % [side, i + 1])
		_press(KEY_ENTER)
		await _wait(0.2)
		ok(said.size() == i + 1 and said[i] == FrontPage.NAMES[i], "%s: Enter on line %d gave %s" % [side, i + 1, said])
		(lines[i] as Pieces.Choice).pick(false)
	_press(KEY_UP)
	ok(p.gui_get_focus_owner() == lines[6], side + ": the arrow does not go up")
	_press(KEY_ESCAPE)
	ok(gone[0] == 1, side + ": Esc is not heard")
	await _wait(0.4)
	var before := d.redrawn
	await _wait(0.6)
	ok(d.redrawn == before, "%s: drawn %d times at rest" % [side, d.redrawn - before])
	# bending over a sheet: half a second, and what is pressed on the way counts
	said.clear()
	d.lean(s)
	await _wait(0.1)
	ok(d.moving(), side + ": the eye does not move")
	_click(_point(d, s, lines[2], Vector2(0.3, 0.6)))
	await _wait(0.25)
	ok(said == [FrontPage.NAMES[2]], "%s: a click on the way gave %s" % [side, said])
	(lines[2] as Pieces.Choice).pick(false)
	d.rest()
	await _wait(0.8)
	ok(not d.moving(), side + ": the eye does not come to rest")
	ok(root.disable_3d, side + ": the world behind the table is still drawn")
	d.free()
	ok(not root.disable_3d, side + ": the world is not given back")
	paused = false
	await process_frame


## A stamp that has been touched says so once, however quick or clumsy the hand is.
func _struck(d: Desk, s: Sheet, be: Pieces.Stamp, side: String) -> void:
	var on := _point(d, s, be)
	for gap: float in [0.0, 0.03, 0.1]:
		be.down = false
		said.clear()
		_click(on)
		if gap > 0.0: await _wait(gap)
		_click(on)
		await _wait(0.7)
		ok(said.size() == 1, "%s: two clicks %.2f s apart gave %d" % [side, gap, said.size()])
	be.down = false
	said.clear()
	be.grab_focus()
	ok(be.tool != null and be.tool.is_inside_tree(), side + ": the stamp has no tool")
	_press(KEY_ENTER)
	await process_frame
	_move(on)
	_move(Vector2(4, 4))
	await _wait(0.7)
	ok(said.size() == 1, "%s: Enter and the pointer gone gave %d" % [side, said.size()])


## All the other pieces: the mouse and the keys change them and they say so.
func _pieces() -> void:
	for side: String in ["de", "ru"]:
		var p := everything(side)
		for f: String in p.faults(): ok(false, "sheet of all pieces, %s: %s" % [side, f])
		var d := Desk.new(side)
		root.add_child(d)
		var s := d.put(p, Vector2.ZERO, 2.0)
		d.lean(s, 0.0, true)
		await _wait(Desk.DEAF + 0.1)      # before that a click belongs to the table that was here
		var of := func(kind: Variant) -> Array: return p.live().filter(func(m: Control) -> bool: return is_instance_of(m, kind))
		var st: Pieces.Strike = of.call(Pieces.Strike)[0]
		var bo: Array = of.call(Pieces.Pick)
		var sc: Pieces.Scale = of.call(Pieces.Scale)[0]
		var nu: Pieces.Number = of.call(Pieces.Number)[0]
		var fi: Pieces.Field = of.call(Pieces.Field)[0]
		var be: Pieces.Stamp = of.call(Pieces.Stamp)[0]
		_click(_point(d, s, st, Vector2(0.95, 0.5)))
		ok(st.says() == "зима", side + ": ringed wrongly: " + st.says())
		_click(_point(d, s, bo[0], Vector2(0.02, 0.5)))
		ok(bo[0].says() == "легко", side + ": ringed wrongly: " + bo[0].says())
		_click(_point(d, s, bo[1], Vector2(0.9, 0.5)))
		ok(bo[1].says() == "нет", side + ": ringed wrongly: " + bo[1].says())
		_press(KEY_LEFT)
		ok(bo[1].says() == "да", side + ": the keys do not change the word")
		var at := Vector2(sc.long * Mark.U * 0.2, sc.rise)
		_move(_point(d, s, sc, at / sc.size))
		_button(_point(d, s, sc, at / sc.size), true)
		ok(absf(sc.value - 0.2) < 0.051, side + ": the scale does not take the click: %f" % sc.value)
		_move(_point(d, s, sc, Vector2(at.x * 4.0, at.y) / sc.size), true)
		_button(_point(d, s, sc, Vector2(at.x * 4.0, at.y) / sc.size), false)
		ok(absf(sc.value - 0.8) < 0.051, side + ": the scale cannot be drawn along: %f" % sc.value)
		_press(KEY_LEFT)
		ok(sc.value < 0.79, side + ": the scale does not hear the keys")
		_click(_point(d, s, nu, Vector2(0.2, 0.5)))
		ok(nu.value == 4, side + ": the number does not go up")
		_click(_point(d, s, nu, Vector2(0.2, 0.5)), MOUSE_BUTTON_RIGHT)
		_press(KEY_LEFT)
		ok(nu.value == 2, side + ": the number does not go down: %d" % nu.value)
		await _wait(0.2)
		d.keys(s)
		fi.grab_focus()
		await _wait(0.3)
		for ch: String in ["М", "и", "ш", "ш"]: _press(KEY_A, ch.unicode_at(0))
		_press(KEY_BACKSPACE)
		said.clear()
		_press(KEY_ENTER)
		ok(fi.text == "Миш" and said == ["Миш"], side + ": written: %s, told: %s" % [fi.text, said])
		for i in 8: if not be.hot: _press(KEY_DOWN)
		ok(be.hot, side + ": the keys do not come to the stamp")
		await _wait(0.3)
		var h := d.on_screen(s, be.position / Mark.U)
		ok(Rect2(Vector2.ZERO, d.size).has_point(h), "%s: the stamp has the keys and is off the screen: %s" % [side, h])
		said.clear()
		_press(KEY_ENTER)
		await _wait(0.6)
		ok(said.size() == 1 and be.down, side + ": the stamp does not strike")
		_press(KEY_ENTER)
		await _wait(0.6)
		ok(said.size() == 1, side + ": the stamp strikes twice")
		await _struck(d, s, be, side)
		d.free()
		await process_frame
	# and the same page without a table
	said.clear()
	var g := FrontPage.page("ru", func(w: String) -> void: said.append(w))
	var f := g.flat()
	f.position = Vector2(300, 60)
	f.size = Vector2(700, 900)
	root.add_child(f)
	await _wait(0.1)
	var r: Rect2 = f.call("place")
	var m := g.live()[3]
	_click(f.position + r.position + (m.position + m.size * 0.5) / Mark.U * r.size.x / g.mm.x)
	await _wait(0.25)
	ok(said == ["hangar"], "flat page: a click gave %s" % [said])
	f.free()
