extends SceneTree
## The papers of the game on the commander's table and the sheet of a pause, without land or fight.
## All checks: godot --headless --path godot --script res://tests/papers.gd
## Pictures: xvfb-run ... godot --path godot --resolution 1920x1080 --fixed-fps 30 --script res://tests/papers.gd -- <folder> [which ...]

const ALL := ["front_de", "front_ru", "free_de", "free_ru", "folders", "order_de", "order_ru", "map_de", "map_ru", "report_de", "report_ru", "settings_de", "settings_ru", "pause_de", "pause_ru", "wait_de", "wait_ru", "note_de", "note_ru", "archive_de", "archive_ru", "shelf_de", "days_ru", "file_de", "part_de", "look_de", "near_de", "film_de"]
const SCREENS := [Vector2i(1920, 1080), Vector2i(2560, 1440), Vector2i(3440, 1440)]
var menu: Menu
var t: TablePages
var bad := 0
var n := 0
var heard: Array = []


func _initialize() -> void: _run()


## The end of a day without the fight before it: only the figures of a report.
static func after(side: String, how: String) -> Array:
	var c := Chapter.new().setup("malinava", side)
	c.end = how
	var b := Battle.new()
	b.clock = 700.0
	b.tally = {"shots": 14, "hits": 9, "pens": 6, "taken": 3}
	Switch.new().setup(b, 3).used = 2
	return [c, b]


func _run() -> void:
	await process_frame
	menu = Menu.new()
	root.add_child(menu)
	t = TablePages.new().setup(menu)
	root.add_child(t)
	root.move_child(menu, -1)
	var a := PackedStringArray(Array(OS.get_cmdline_user_args()).filter(func(w: String) -> bool: return not w.begins_with("--")))
	if a.size() > 0: await _shots(a[0], a.slice(1) if a.size() > 1 else PackedStringArray(ALL))
	else: await _checks()
	quit(1 if bad else 0)


# ---- pictures

func _shots(to: String, which: PackedStringArray) -> void:
	TablePages.still = true
	Menu.drives = true
	var back := ColorRect.new()
	back.color = Color(0.45, 0.5, 0.42)
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(back)
	root.move_child(back, 0)
	menu.done = {"malinava": {"de": "won", "ru": "away", "stars": {"de": 4, "ru": 2}}}
	for what: String in which:
		var side := "ru" if what.ends_with("ru") else "de"
		var name_ := what.trim_suffix("_" + side)
		menu.tank = "tiger" if side == "de" else "t34"
		menu.whose = side
		menu.visible = false
		var ms := Time.get_ticks_msec()
		await _show(name_, side)
		print(what, " laid in ", Time.get_ticks_msec() - ms, " ms")
		await create_timer(1.0).timeout
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s_%d.png" % [to, what, root.size.x])


func _show(name_: String, side: String) -> void:
	match name_:
		"front": await t.front()
		"free", "settings", "note", "picture":
			await t.front()
			if name_ == "note": t.tell("Вместе по сети пока нельзя: эту часть ещё делают. Остальное на столе готово.")
			else: t._chosen("fight" if name_ == "free" else "settings")
			if name_ == "picture":
				await create_timer(0.8).timeout
				t._turn_over()
		"folders":
			await t.folders()
			t.row[0].page.first()
		"archive": await t.archive()
		"shelf", "days":
			await t._shelf("tanks" if name_ == "shelf" else "days")
			t.row[0].page.first()
		"file", "part", "look", "near", "film":              # needs --archive=<folder>
			await t._file(side, "tiger" if side == "de" else "t34", "\"ТИГР\"" if side == "de" else "Т-34-85")
			if name_ == "file": return
			await create_timer(0.6).timeout
			var k := 0
			for i in t._parts.size(): if t._parts[i].key == ("moving" if name_ == "film" else "outside"): k = i
			await t._inside(k)
			if name_ == "part": return
			await create_timer(1.0).timeout
			t._take_up(0)
			while not t.loupe.fetched(): await process_frame
			if name_ == "near": for i in 6: t.loupe.zoom(Loupe.STEP, t.size * Vector2(0.55, 0.4))
		"order": await t.order(side)
		"map":
			await t.order(side)
			await create_timer(0.3).timeout
			t._bend()
			await create_timer(0.6).timeout
		"report":
			var f := after(side, "won" if side == "de" else "away")
			await t.report(f[0], f[1])
			(f[1] as Battle).free()
		"wait": await t.wait(menu.tank, "МАЛИНОВКА", ["Кампания", "", "Латвия, шоссе Двинск — Резекне"], "Загружаю карту.\nБой начнётся сам")
		"pause":
			t.put_away()
			menu.show_for(true, side)
			menu.visible = true


# ---- checks

func ok(yes: bool, what: String) -> void:
	n += 1
	if yes: return
	bad += 1
	print("WRONG: ", what)


func _wait(s: float) -> void: await create_timer(s).timeout


func _press(code: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = down
		root.push_input(e, true)


func _move(at: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at
	e.global_position = at
	root.push_input(e, true)


func _click(at: Vector2) -> void:
	_move(at)
	for down: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.position = at
		e.global_position = at
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		root.push_input(e, true)


## Where a thing on a sheet of the table is on the screen.
func _on_table(s: Sheet, m: Control, share := Vector2(0.4, 0.5)) -> Vector2: return t.desk.on_screen(s, m.get_transform() * (m.size * share) / Mark.U)


## The same on the sheets of the pause.
func _on_board(m: Control, share := Vector2(0.4, 0.5)) -> Vector2:
	for s: Sheet in menu.board.sheets: if s.page and s.page.live().has(m): return menu.board.on_screen(s, m.get_transform() * (m.size * share) / Mark.U)
	return Vector2(-1, -1)


## All that can be chosen on a page is come to by the arrows, and the pointer finds it.
func _reached(what: String, p: Page, where: Callable) -> void:
	var all := p.live()
	var had := {p.gui_get_focus_owner(): true}
	for i in all.size() + 2:
		_press(KEY_DOWN)
		await process_frame
		had[p.gui_get_focus_owner()] = true
	for m: Control in all:
		ok(had.has(m), "%s: the keys do not come to \"%s\"" % [what, m.call("says")])
		_move(Vector2(3, 3))
		_move(where.call(m))
		await process_frame
		ok(m.get("hot"), "%s: the pointer does not find \"%s\"" % [what, m.call("says")])


## What has to be read is large enough and on the screen, whichever of the three it is.
func _readable(what: String) -> void:
	for f: String in t.main_.page.faults(): if not f.begins_with("\"____"): ok(false, "%s: %s" % [what, f])       # a ruled line of the machine
	for screen: Vector2i in SCREENS:
		root.size = screen
		await _wait(0.05)
		for s: Sheet in t.desk.sheets:
			if s.page == null or s.page.name == "Chart" or s.page.live().is_empty(): continue
			for c: Control in s.page.live():
				for at: Vector2 in [Vector2.ZERO, Vector2.ONE]:
					ok(Rect2(Vector2.ZERO, t.desk.size).has_point(_on_table(s, c, at)), "%s: \"%s\" is off a screen of %s" % [what, c.call("says"), screen])
			var o := s.page.mm * 0.5
			var px := (t.desk.on_screen(s, o + Vector2(0, 5)) - t.desk.on_screen(s, o - Vector2(0, 5))).length() / 10.0 * 1080.0 / t.desk.size.y
			if t.scene == "part" and s in t._bits: continue            # those are read in the hands
			for m: Node in s.page.body.get_children(): if m is Pieces.Typed:
				ok((m as Pieces.Typed).pitch * 1.03 * px >= 14.8, "%s: \"%s\" has capitals of %.1f px" % [what, (m as Pieces.Typed).says().left(20), (m as Pieces.Typed).pitch * 1.03 * px])
	root.size = SCREENS[0]
	await _wait(0.05)


func _find(p: Page, text: String) -> Control:
	for m: Control in p.live(): if String(m.call("says")).to_lower().contains(text.to_lower()): return m
	return null


func _filed(key: String) -> Variant:
	var c := ConfigFile.new()
	c.load(Menu.FILE)
	return c.get_value("a", Menu.KEYS.get(key, key))


func _same(key: String) -> bool: return str(_filed(key)) == str(menu.get(key))


func _checks() -> void:
	var kept := FileAccess.get_file_as_bytes(Menu.FILE)
	menu.done = {}
	Menu.drives = true              # as Windows shows the settings: one row more than elsewhere
	t.went.connect(func(w: String) -> void: heard.append(w))
	t.go.connect(func(c: String, s: String) -> void: heard.append(c + " " + s))
	t.home.connect(func() -> void: heard.append("home"))
	for what: String in ["go_on", "again", "home", "table", "free"]: menu.connect(what, func() -> void: heard.append(what))
	for side: String in ["de", "ru"]:
		menu.choose_tank("tiger" if side == "de" else "t34")
		await _first(side)
		await _day(side)
		for where: String in ["fight", "hangar"]: await _pause(side, where)
		await _settings(side)
		await _archive(side)
	await _nothing_left()
	if kept.is_empty(): DirAccess.remove_absolute(ProjectSettings.globalize_path(Menu.FILE))
	else: FileAccess.open(Menu.FILE, FileAccess.WRITE).store_buffer(kept)
	print("papers: %s, %d checks" % ["all right" if bad == 0 else "%d wrong" % bad, n])


## The first page and what is laid on it.
func _first(side: String) -> void:
	await t.front()
	await _wait(0.4)
	ok(t.desk.side == side, "the table is not that of the tank: " + side)
	var p := t.main_.page
	var lines := p.live()
	ok(lines.size() == 8, "%s: %d lines on the first page" % [side, lines.size()])
	for w: String in ["net", "hangar", "quit"]:
		heard.clear()
		_click(_on_table(t.main_, lines[FrontPage.NAMES.find(w)]))
		await _wait(0.3)
		ok(heard == [w], "%s: the line %s gave %s" % [side, w, heard])
	_press(KEY_ESCAPE)
	await _wait(0.1)
	ok(t.scene == "front" and p.gui_get_focus_owner() == lines[7], side + ": Esc on the first page does not show the way out")
	t.tell("Проверка записки от руки, несколько строк подряд, чтобы их сложить.")
	await _wait(0.6)
	await _reached(side + " note", t.top.page, func(m: Control) -> Vector2: return _on_table(t.top, m))
	_press(KEY_ESCAPE)
	await _wait(0.2)
	ok(t.top == null and t.scene == "front", side + ": the note does not go away")
	# a fight by itself
	_click(_on_table(t.main_, lines[1]))
	await _wait(0.8)
	ok(t.top != null, side + ": no sheet for a fight by itself")
	if t.top == null: return
	await _readable(side + " free")
	var f := t.top.page
	await _reached(side + " free", f, func(m: Control) -> Vector2: return _on_table(t.top, m))
	var box: Pieces.Pick = f.live().filter(func(m: Control) -> bool: return m is Pieces.Pick)[0]
	_click(_on_table(t.top, box, Vector2(0.98, 0.5)))
	ok(menu.foes == 5 and _filed("foes") == 5, "%s: five of them, the file says %s" % [side, _filed("foes")])
	box.grab_focus()
	_press(KEY_LEFT)
	ok(menu.foes == 4 and _filed("foes") == 4, side + ": the keys do not change their number")
	heard.clear()
	_find(f, "В БОЙ").grab_focus()
	_press(KEY_ENTER)
	await _wait(0.8)
	ok(heard == ["fight"], "%s: the stamp gave %s" % [side, heard])
	var strike: Pieces.Strike = f.live().filter(func(m: Control) -> bool: return m is Pieces.Strike)[0]
	strike.grab_focus()
	_press(KEY_RIGHT)
	ok(_filed("tank") == ("t34" if side == "de" else "tiger"), side + ": the other tank is not kept")
	_press(KEY_ESCAPE)
	await _wait(1.0)
	ok(t.scene == "front" and t.top == null and t.desk.side != side, side + ": the table did not become that of the other tank")
	menu.choose_tank("tiger" if side == "de" else "t34")
	await t.front()
	await _wait(0.4)
	# the settings
	_click(_on_table(t.main_, t.main_.page.live()[5]))
	await _wait(1.0)
	ok(t.top != null, side + ": no settings")
	await _readable(side + " settings")
	ok(t.tops.size() == 2, side + ": the settings are %d sheets" % t.tops.size())
	for s: Sheet in t.tops:
		for q: String in s.page.faults(): ok(false, side + " settings: " + q)
		t.desk.keys(s)
		await _reached(side + " settings", s.page, func(m: Control) -> Vector2: return _on_table(s, m))
	_click(_on_table(t.top, _find(t.top.page, "Обратно")))
	await _wait(1.0)
	ok(t.top == null and t.scene == "front", side + ": the settings do not go away")


## Tanks or campaign, whose folder, what is in it. With --archive=<folder> it is opened and every piece looked at.
func _archive(side: String) -> void:
	await t.front()
	await _wait(0.4)
	_click(_on_table(t.main_, t.main_.page.live()[FrontPage.NAMES.find("archive")]))
	await _wait(1.0)
	ok(t.scene == "archive" and t.row.size() == 2, side + ": no archive")
	for which: String in ["days", "tanks"]:
		await _readable("%s archive, %s" % [side, which])
		for s: Sheet in t.row: for f: String in s.page.faults(): ok(false, "archive: " + f)
		_click(_on_table(t.row[1 if which == "days" else 0], t.row[1 if which == "days" else 0].page.live()[0]))
		await _wait(1.0)
		ok(t.scene == "shelf" and t.row[0].page.side == "de" and t.row[1].page.side == "ru", side + ": not a folder of each side for " + which)
		await _readable("%s shelf, %s" % [side, which])
		await _one_meant("%s shelf, %s" % [side, which])
		for s: Sheet in t.row: for f: String in s.page.faults(): ok(false, "shelf: " + f)
		for i in 2:
			if which == "tanks" and ArchivePages.parts(["tiger", "t34"][i]).size() > 0: continue
			_click(_on_table(t.row[i], t.row[i].page.live()[0]))
			await _wait(0.8)
			ok(t.scene == "shelf" and t.top != null, side + ": an empty folder says nothing")
			_uncovered("%s empty folder %d, %s" % [side, i, which])
			_press(KEY_ESCAPE)
			await _wait(0.6)
			ok(t.scene == "shelf" and t.top == null, side + ": the note does not go away")
		if which == "days":
			_press(KEY_ESCAPE)
			await _wait(1.0)
			ok(t.scene == "archive", side + ": Esc does not lead back to the archive")
	for k in 2:
		var tank: String = ["tiger", "t34"][k]
		if ArchivePages.parts(tank).is_empty(): continue
		_click(_on_table(t.row[k], t.row[k].page.live()[0]))
		await _wait(1.0)
		ok(t.scene == "file" and t.desk.side == ["de", "ru"][k] and t.row.size() == ArchivePages.parts(tank).size(), "%s: the folder of %s does not open" % [side, tank])
		await _readable("%s file of %s" % [side, tank])
		await _one_meant("%s file of %s" % [side, tank])
		for i in t.row.size():
			for f: String in t.row[i].page.faults(): ok(false, "a small folder: " + f)
			for j in i: ok(not _lies(t.row[i]).intersects(_lies(t.row[j])), "%s: the folders %d and %d lie on one another" % [side, j, i])
		for i in t._parts.size():
			_click(_on_table(t.row[i], t.row[i].page.live()[0], Vector2(0.5, 0.5)))
			await _wait(1.0)
			await _part("%s, %s" % [side, tank], i)
			_press(KEY_ESCAPE)
			await _wait(1.0)
			ok(t.scene == "file", "%s: Esc does not lead back to the folders of %s" % [side, tank])
		_press(KEY_ESCAPE)
		await _wait(1.0)
	ok(t.scene == "shelf", side + ": Esc does not lead back to the two folders")
	for i in 2:
		_press(KEY_ESCAPE)
		await _wait(1.0)
	ok(t.scene == "front", side + ": Esc does not lead back to the table")


## Of the folders on the table only the one that is meant comes up, and only it is underlined; be it by the pointer or by the keys.
func _one_meant(what: String) -> void:
	for i in t.row.size() * 2:
		var s: Sheet = t.row[i / 2]
		if i % 2 == 0: _move(_on_table(s, s.page.live()[0], Vector2(0.5, 0.5)))
		else: _press(KEY_RIGHT)            # the keys go on while the pointer lies there
		await _wait(0.45)
		var meant := t.row.filter(func(q: Sheet) -> bool: return q.page.gui_get_focus_owner() != null)
		var up := t.row.filter(func(q: Sheet) -> bool: return q.position.y > q.base * Desk.MM + 0.0005)
		ok(meant.size() <= 1 and up == meant and (i % 2 == 1 or meant == [s]), "%s, step %d: %d are meant, %d come up" % [what, i, meant.size(), up.size()])


## Nothing lies over the note.
func _uncovered(what: String) -> void:
	for p: Vector2 in [Vector2(0.03, 0.05), Vector2(0.97, 0.05), Vector2(0.5, 0.5), Vector2(0.03, 0.95), Vector2(0.97, 0.95)]:
		var u := t.desk.under(t.desk.on_screen(t.top, t.top.mm * p))
		ok(not u.is_empty() and u[0] == t.top, "%s: something lies over the note at %s" % [what, p])


func _lies(s: Sheet) -> Rect2:
	var r := Rect2(t.desk.on_screen(s, Vector2.ZERO), Vector2.ZERO)
	for c: Vector2 in [Vector2(s.page.mm.x, 0), s.page.mm, Vector2(0, s.page.mm.y)]: r = r.expand(t.desk.on_screen(s, c))
	return r.grow(-4.0)


## One folder inside the folder: every leaf of it, and its first and last piece in the hands.
func _part(side: String, i: int) -> void:
	var items: Array = t._parts[i].items
	var what := "%s, %s" % [side, t._parts[i].key]
	ok(t.scene == "part" and t._part == i, what + ": it does not open")
	var seen_ := 0
	var leaves := (items.size() - 1) / 6 + 1
	for leaf in leaves:
		ok(t._from == leaf * 6 and t._bits.size() == mini(6, items.size() - t._from), "%s: leaf %d is not the right one" % [what, leaf])
		for s: Sheet in t._bits + ([t.main_] as Array[Sheet]): for f: String in s.page.faults(): ok(false, "%s, leaf %d: %s" % [what, leaf, f])
		for s: Sheet in t._bits: ok(Rect2(Vector2.ZERO, t.desk.size).encloses(_lies(s)), "%s: a piece of leaf %d is not all on the screen" % [what, leaf])
		seen_ += t._bits.size()
		if leaf == 0: await _readable(what)
		if leaves > 1:
			_press(KEY_PAGEDOWN)
			await _wait(0.9)
	ok(seen_ == items.size() and t._from == 0, what + ": not every piece is come to")
	var b := t._bits[0]
	_click(_on_table(b, b.page.live()[0], Vector2(0.5, 0.4)))
	await _wait(0.6)
	ok(t.loupe != null and t.loupe.i == 0, what + ": the piece is not taken up")
	if t.loupe == null: return
	await _hands(what)
	_press(KEY_LEFT)                        # from the first to the last of all
	await _wait(0.5)
	ok(t.loupe.i == items.size() - 1, what + ": the arrows do not lead on")
	await _hands(what)
	_press(KEY_ESCAPE)
	await _wait(1.0)
	ok(t.loupe == null and t.scene == "part" and t._from == (leaves - 1) * 6, what + ": it is not put back among its own")
	ok(AudioServer.get_bus_index(Gramophone.BUS) < 0 or not AudioServer.is_bus_mute(AudioServer.get_bus_index(Gramophone.BUS)), what + ": the gramophone stays silent")


## What can be done with a piece in the hands.
func _hands(what: String) -> void:
	var l := t.loupe
	while not l.fetched(): await process_frame
	await _wait(0.5)
	var a: Dictionary = l.all[l.i]
	what += ", \"%s\"" % a.title
	var screen := Rect2(Vector2.ZERO, l.size)
	for f: String in l._words.faults(): ok(false, what + ": " + f)
	ok(screen.encloses(l.shown()) and screen.encloses(l._slip.get_rect()) and not l.shown().intersects(l._slip.get_rect()), what + ": it is not all on the screen")
	ok(l._slip.size.x / l._words.mm.x * 2.54 * 1.03 * 1080.0 / l.size.y >= 13.4, what + ": what is written is small")
	if a.kind == "film":
		await _wait(0.5)
		ok(l.run.is_playing() and l.run.stream_position > 0.0 and l.picture == l.run.get_video_texture(), what + ": the film does not run")
		_press(KEY_SPACE)
		await _wait(0.2)
		var was := l.run.stream_position
		await _wait(0.4)
		ok(absf(l.run.stream_position - was) < 0.05, what + ": it does not stop")
		var r := l.line()
		_click(Vector2(r.position.x + r.size.x * 0.5, r.get_center().y))
		await _wait(0.3)
		ok(absf(l.run.stream_position / l.long() - 0.5) < 0.15, "%s: the line leads to %.1f of %.1f s" % [what, l.run.stream_position, l.long()])
		_press(KEY_SPACE)
		await _wait(0.2)
		ok(not l.halted and not l.run.paused, what + ": it does not go on")
	else:
		ok(l.picture.get_width() == Image.load_from_file(a.file).get_width(), what + ": not all its points are shown")
	var at := l.size * Vector2(0.5, 0.35)
	var on := (at - l.shown().position) / l.shown().size
	for i in 5: _wheel(at, MOUSE_BUTTON_WHEEL_UP)
	await _wait(0.8)
	ok(l.near() > 2.2, what + ": the wheel does not bring it nearer")
	ok((l.shown().position + l.shown().size * on).distance_to(at) < 3.0, what + ": it moves away under the pointer")
	var c := l.shown().position
	_drag(at, at + Vector2(-90, 30))
	await _wait(0.3)
	ok((l.shown().position - c).distance_to(Vector2(-90, 30)) < 3.0, "%s: the hand does not move it: %s" % [what, l.shown().position - c])
	for i in 40: _drag(at, at + Vector2(500, 300))
	await _wait(0.3)
	ok(l.shown().intersects(screen.grow(-60.0)), what + ": it can be lost beyond the edge")
	for i in 9: _wheel(at, MOUSE_BUTTON_WHEEL_DOWN)
	await _wait(0.9)
	ok(is_equal_approx(l.near(), 1.0) and screen.encloses(l.shown()), what + ": it does not go back to its size")


func _wheel(at: Vector2, way: MouseButton) -> void:
	for down: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = way
		e.pressed = down
		e.position = at
		e.global_position = at
		root.push_input(e, true)


func _drag(from: Vector2, to_: Vector2) -> void:
	for down: bool in [true, false]:
		if not down:
			var m := InputEventMouseMotion.new()
			m.position = to_
			m.global_position = to_
			m.relative = to_ - from
			m.button_mask = MOUSE_BUTTON_MASK_LEFT
			root.push_input(m, true)
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = from if down else to_
		e.global_position = e.position
		root.push_input(e, true)


## Folders, order, the map, off; the report and where one goes from it.
func _day(side: String) -> void:
	var k := 0 if side == "de" else 1
	_click(_on_table(t.main_, t.main_.page.live()[0]))
	await _wait(1.0)
	ok(t.scene == "folders" and t.row.size() == 2, side + ": no folders")
	await _readable(side + " folders")
	for s: Sheet in t.row: for f: String in s.page.faults(): ok(false, "folder: " + f)
	for i in 2:
		_move(_on_table(t.row[i], t.row[i].page.live()[0]))
		await _wait(0.2)
		ok(t.row[i].page.live()[0].get("hot") and not t.row[1 - i].page.live()[0].get("hot"), "the pointer does not take folder %d" % i)
	_move(Vector2(3, 3))
	for way: Array in [[KEY_RIGHT, 1], [KEY_LEFT, 0]]:
		for i in 2: _press(way[0])
		await _wait(0.2)
		if way[1] == 1: _press(KEY_LEFT)
		ok(t.row[way[1]].page.live()[0].get("hot"), "the arrows do not take folder %d" % way[1])
	_press(KEY_ESCAPE)
	ok(heard[-1] == "home", side + ": Esc beside the folders")
	_click(_on_table(t.row[k], t.row[k].page.live()[0]))
	await _wait(1.5)
	ok(t.scene == "order" and t.side == side and _filed("whose") == side, side + ": the folder is not opened")
	if t.scene != "order": return
	await _readable(side + " order")
	for s: Sheet in t.desk.sheets: if s.page and s.page.name != "Chart": for f: String in s.page.faults(): ok(false, "%s order: %s" % [side, f])
	await _reached(side + " order", t.main_.page, func(m: Control) -> Vector2: return _on_table(t.main_, m))
	# how often he may change his tank: the mouse, the keys, and the file remembers
	var slip: Sheet = t.desk.row[0]
	var many: Stars.Allowed = slip.page.live()[0]
	for i: int in [3, 0]:
		var spot: Rect2 = many._spots[i]
		_click(t.desk.on_screen(slip, many.get_transform() * spot.get_center() / Mark.U))
		ok(menu.changes == i and _filed("changes") == i, "%s: change %d of tank, the file says %s" % [side, i, _filed("changes")])
	many.grab_focus()
	_press(KEY_LEFT)
	ok(menu.changes == 4 and _filed("changes") == 4, side + ": the keys do not choose how often")
	_press(KEY_RIGHT)
	ok(menu.changes == 0, side + ": the keys do not go round")
	_press(KEY_DOWN)
	ok(t.desk._keys == t.main_, side + ": from the slip the keys do not come to the order")
	var map: Sheet = t.desk.sheets.filter(func(s: Sheet) -> bool: return s.page and s.page.name == "Chart")[0]
	for by: String in ["mouse", "key"]:
		if by == "mouse": _click(t.desk.size * Vector2(0.3, 0.35))
		else: _press(KEY_M)
		await _wait(0.8)
		ok(t.desk.on == map, "%s: he does not bend over the map by %s" % [side, by])
		var back: Control = _find(t._scrap.page, "назад") if t._scrap else null
		ok(back != null and Rect2(Vector2.ZERO, t.desk.size).has_point(_on_table(t._scrap, back)), side + ": over the map nothing says how to come back")
		if by == "key": break
		_click(_on_table(t._scrap, back))
		await _wait(0.8)
		ok(t.desk.on != map, side + ": the scrap does not lead back")
	_press(KEY_ESCAPE)
	await _wait(0.8)
	ok(t.desk.on != map and t.scene == "order", side + ": he does not look up again")
	heard.clear()
	_click(_on_table(t.main_, _find(t.main_.page, "В БОЙ")))
	await _wait(0.8)
	ok(heard == ["malinava " + side], "%s: the stamp gave %s" % [side, heard])
	_click(_on_table(t.main_, _find(t.main_.page, "назад")))
	await _wait(1.0)
	ok(t.scene == "folders", side + ": not back at the folders")
	await t.wait(menu.tank, "МАЛИНОВКА", ["Кампания"], "Загружаю карту")
	await _wait(0.4)
	_press(KEY_ESCAPE)
	ok(t.scene == "wait", side + ": the closed folder can be put away")
	for end: String in Chapter.new().setup("malinava", side).mine().ends:
		var g := after(side, end)
		await t.report(g[0], g[1])
		(g[1] as Battle).free()
		await _wait(0.4)
		for s: Sheet in t.desk.sheets: if s.page: for f: String in s.page.faults(): if not f.begins_with("\"____"): ok(false, "%s report %s: %s" % [side, end, f])
	await _readable(side + " report")
	await _reached(side + " report", t.main_.page, func(m: Control) -> Vector2: return _on_table(t.main_, m))
	heard.clear()
	_click(_on_table(t.main_, _find(t.main_.page, "ЕЩ")))
	await _wait(0.8)
	ok(heard == ["malinava " + side], "%s: again gave %s" % [side, heard])
	_click(_on_table(t.main_, _find(t.main_.page, "К столу")))
	await _wait(0.4)
	ok(heard[-1] == "home", side + ": the way to the table")
	_click(_on_table(t.main_, _find(t.main_.page, "за другую")))
	await _wait(1.0)
	ok(t.scene == "order" and t.side != side, side + ": not the order of the other side")


## The sheet over a fight that stands still: every line does what it says, every setting is kept in the file.
func _pause(side: String, where: String) -> void:
	t.put_away()
	await _wait(0.4)
	ok(not t.visible and t.get_child_count() == 1, "the table is not put away")
	paused = true
	var names: Array = ["go_on", "free", "again", "home", "table"] if where == "fight" else ["go_on", "table"]
	for screen: Vector2i in SCREENS:
		root.size = screen
		menu.show_for(where == "fight", side)
		menu.visible = true
		await _wait(0.05)
		for s: Sheet in menu.board.sheets:
			if s.page == null: continue
			for c: Vector2 in [Vector2.ZERO, Vector2(s.page.mm.x, 0), s.page.mm, Vector2(0, s.page.mm.y)]: ok(Rect2(Vector2.ZERO, menu.size).has_point(menu.board.on_screen(s, c)), "%s %s: a sheet is off a screen of %s" % [side, where, screen])
			var o := s.page.mm * 0.5
			var px := s.page.pitch * 1.03 * (menu.board.on_screen(s, o + Vector2(0, 5)) - menu.board.on_screen(s, o - Vector2(0, 5))).length() / 10.0 * 1080.0 / menu.size.y
			ok(px >= 14.8, "%s %s: capitals of %.1f px on %s" % [side, where, px, screen])
		menu.visible = false
	root.size = SCREENS[0]
	menu.visible = true
	await _wait(Desk.DEAF + 0.1)          # a new table hears no click at first; the hangar has too few lines to pass that time by itself
	for s: Sheet in menu.board.row:
		for f: String in s.page.faults(): ok(false, "%s %s: %s" % [side, where, f])
		menu.board.keys(s)
		await _reached("%s %s" % [side, where], s.page, func(m: Control) -> Vector2: return _on_board(m))
	ok(menu.lines.keys() == names + ["picture", "quit"], "%s %s: lines %s" % [side, where, menu.lines.keys()])
	for w: String in names:
		var c: Pieces.Choice = menu.lines[w]
		for by: String in ["mouse", "keys"]:
			heard.clear()
			if by == "mouse": _click(_on_board(c))
			else:
				c.grab_focus()
				_press(KEY_ENTER)
			await _wait(0.3)
			ok(heard == [w], "%s %s: %s by %s gave %s" % [side, where, w, by, heard])
			c.pick(false)
	heard.clear()
	_press(KEY_ESCAPE)
	ok(heard == ["go_on"], "Esc over a fight gave %s" % [heard])
	var want := ["sens", "sound", "speech", "shake", "ring", "night", "flash", "own_film", "films", "level", "show_fps", "foes"]
	var two := ["sharp", "upscale", "smooth", "shade", "shadows", "plants", "trees", "textures", "cap", "vsync"]
	if Menu.can_drive(): two.append("driver")
	for w: String in want + two:
		if w == two[0]:
			menu.turn_over()
			await _wait(Desk.DEAF + 0.1)
			for s: Sheet in menu.board.row: for f: String in s.page.faults(): ok(false, "%s, the picture: %s" % [side, f])
		ok(menu.pieces.has(w), "%s %s: %s cannot be set" % [side, where, w])
		if not menu.pieces.has(w): continue
		var c: Control = menu.pieces[w]
		var was: Variant = menu.get(w)
		for s: Sheet in menu.board.sheets: if s.page and s.page.live().has(c): menu.board.keys(s)
		c.grab_focus()
		_press(KEY_LEFT)
		if menu.get(w) == was: _press(KEY_RIGHT)
		ok(menu.get(w) != was and _same(w), "%s %s: %s by keys: %s, was %s, in the file %s" % [side, where, w, menu.get(w), was, _filed(w)])
		var had := []
		for share: float in [0.03, 0.12, 0.5, 0.65, 0.95]:
			_click(_on_board(c, Vector2(share, 0.5)))
			if not menu.get(w) in had: had.append(menu.get(w))
			ok(_same(w), "%s: %s is not in the file" % [w, menu.get(w)])
		ok(had.size() > 1, "%s %s: %s does not hear the mouse" % [side, where, w])
	menu.put("level", 3)
	await _wait(0.05)
	ok(menu.level == 3 and menu.sharp == Gfx.LEVELS[3].sharp and is_equal_approx((menu.pieces.sharp as Pieces.Scale).value, menu.sharp), "a level brings all its parts")
	menu.put("shade", 0)
	await _wait(0.05)
	ok(menu.level == 0 and (menu.pieces.level as Pieces.Among).index == -1, "a part of one's own is no level")
	_press(KEY_ESCAPE)
	await _wait(0.1)
	ok(not menu.picture and menu.lines.has("go_on"), "Esc goes back to the other settings")
	var again := Menu.new()
	for w: String in want + two: ok(str(again.get(w)) == str(menu.get(w)), "%s is not read back: %s, not %s" % [w, again.get(w), menu.get(w)])
	again.queue_free()
	menu.visible = false
	await _wait(0.1)
	ok(menu.board == null and menu.get_child_count() == 2, "the sheet of the pause stays behind")
	paused = false


## The two sheets of the settings in every place where they can lie, on every screen, with the row that only Windows has
## and without it.
func _settings(side: String) -> void:
	for turn in 3:
		var windows := turn < 2
		menu.picture = turn > 0
		Menu.drives = windows
		for where: String in ["fight", "among", "host", "hangar", "table"]:
			var what := "%s settings, %s%s" % [side, where, ", Windows" if windows else ""]
			var pieces := {}
			var d := Desk.new(side, where != "table")
			var all := SettingsPage.lay(d, SettingsPage.pages(side, menu, where, func(_w: String) -> void: pass, {}, pieces))
			root.add_child(d)
			ok(pieces.has("driver") == (turn == 1), what + ": the row of the driver")
			for screen: Vector2i in SCREENS + [Vector2i(1280, 720)]:
				root.size = screen
				await _wait(0.03)
				for s: Sheet in all:
					for f: String in s.page.faults(): ok(false, "%s: %s" % [what, f])
					for c: Vector2 in [Vector2.ZERO, Vector2(s.page.mm.x, 0), s.page.mm, Vector2(0, s.page.mm.y)]: ok(Rect2(Vector2.ZERO, d.size).has_point(d.on_screen(s, c)), "%s: a sheet is off a screen of %s" % [what, screen])
			d.queue_free()
	root.size = SCREENS[0]
	Menu.drives = true
	menu.picture = false
	await process_frame


## Round after round of papers: nothing of them stays.
func _nothing_left() -> void:
	var had := []
	var g := after("de", "won")
	for i in 3:
		await t.front()
		t._chosen("settings")
		await _wait(0.5)
		t.tell("Записка")
		await t.folders()
		await t.order("de")
		await t.order("ru")
		await t.report(g[0], g[1])
		await t.wait("t34", "МАЛИНОВКА", [], "Гружу")
		t.put_away()
		menu.visible = true
		await _wait(0.1)
		menu.visible = false
		await _wait(0.8)
		had.append([Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)])
	ok(had[1] == had[2] and had[0] == had[1], "nodes, loose nodes, round after round: %s" % [had])
	(g[1] as Battle).free()
	if had[1] != had[2]: Node.print_orphan_nodes()
	ok(not root.disable_3d, "the world is not given back")
