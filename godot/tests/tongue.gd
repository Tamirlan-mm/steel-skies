extends "res://tests/sheets.gd"
## Everything the player reads, in both languages: what still has Russian letters in English is written down, and in
## Russian nothing may come out otherwise than it went in. The sheets must hold the English words too.
## The papers of the table, of the rooms and of the hall:
##   godot --headless --path godot --fixed-fps 60 --script res://tests/tongue.gd
## A fight: every seat, the report, the keys, the hints, the end and the film, after many hits:
##   godot --headless --path godot --fixed-fps 60 --script res://tests/tongue.gd -- fight <tiger|t34> <how many> <seed>
## Pictures of all papers (no --headless):
##   godot --path godot --resolution 1920x1080 --fixed-fps 30 --script res://tests/tongue.gd -- pics <folder> [front settings ...]

const Papers := ["front", "free", "settings", "note", "folders", "order", "report", "wait", "door", "host", "guest", "full", "advice"]
const Hall := preload("res://tests/hall.gd")
## made up by the tests, or names people have given themselves
const MADE_UP := ["Проверка записки от руки", "несколько строк подряд", "чтобы их сложить", "Вася", "Сергей", "Очень длинное имя", "Роутер молчит", "Петя"]

var left := {}                   ## Russian that came out in English mode -> how it came out
var heard_ := 0
var changed := 0                 ## what came out otherwise in Russian mode


func _run() -> void:
	Tongue.heard = _hear
	var a := OS.get_cmdline_user_args()
	await process_frame
	if a.size() > 3 and a[0] == "fight": await _fight(a[1], int(a[2]), int(a[3]))
	else:
		_table()
		if a.size() > 1 and a[0] == "pics": await _pictures(a[1], a.slice(2) if a.size() > 2 else PackedStringArray(Papers))
		else:
			await _papers()
			await _switched()
			for id: String in ["tiger", "t34"]: await _hall(id)
	for s: String in left: ok(false, "still Russian: %s\t(%s)" % [s.c_escape(), left[s].c_escape()])
	ok(changed == 0, "%d texts are not the same in Russian" % changed)
	Tongue.heard = Callable()
	Tongue.to = Tongue.RU
	print("tongue: %s, %d checks, %d texts heard" % ["all right" if bad == 0 else "%d wrong" % bad, n, heard_])
	quit(1 if bad else 0)


func _hear(from: String, out: String) -> void:
	heard_ += 1
	if Tongue.to == Tongue.RU:
		if from != out: changed += 1
	elif Tongue.has_russian(out) and not _may(out): left[from] = out


## What stays Russian on purpose, or was not written by the game.
func _may(s: String) -> bool:
	if Tongue.stays(s) != "": return true
	for q: String in MADE_UP: s = s.replace(q, "")
	for q: String in ["Язык/Language", "Язык / Language", "Русский"]: s = s.replace(q, "")
	return not Tongue.has_russian(s)


func _table() -> void:
	Menu.drives = true
	menu = Menu.new()
	root.add_child(menu)
	t = TablePages.new().setup(menu)
	root.add_child(t)
	net = Online.new()
	root.add_child(net)
	lobby = Lobby.new().setup(net, "Сергей")


## The rules of a typed form are typed over, and what is empty lies nowhere.
func _page(p: Page, what: String) -> void:
	for f: String in p.faults(): ok(f.begins_with("\"\"") or "\"____" in f, "%s: %s" % [what, f])


func _faults(all: Array, what: String) -> void:
	for s: Sheet in all: if s.page and s.page.name != "Chart": _page(s.page, what)


# ---- the table

func _papers() -> void:
	for to: int in [Tongue.RU, Tongue.EN]:
		Tongue.to = to
		for side: String in ["de", "ru"]:
			menu.tank = "tiger" if side == "de" else "t34"
			menu.whose = side
			menu.racks = {menu.tank: {"gun": "AP"}}
			menu.done = {"malinava": {"de": "won", "ru": "lost"}}
			for what: String in Papers:
				await _lay(what, side)
				await _wait(0.5)
				_faults(t.desk.sheets, "%s %s %s" % [["ru", "en"][to], what, side])
			for where: String in ["fight", "among", "host", "hangar", "table"]:
				for p: Page in SettingsPage.pages(side, menu, where, func(_w: String) -> void: pass):
					_page(p, "%s settings over %s, %s" % [["ru", "en"][to], where, side])
					p.free()
			for how: String in Chapter.read("malinava").sides[side].ends:
				var c := Chapter.new().setup("malinava", side)
				c.end = how
				var b := Battle.new()
				b.clock = 3700.0
				for p: Page in [ReportPages.report(c, b, Callable(self, "_wait"), Callable(self, "_wait"), Callable(self, "_wait")), ReportPages.truth(c, b)]:
					_page(p, "%s report %s %s" % [["ru", "en"][to], side, how])
					p.free()
				b.free()
		net.leave()


## At once, with the settings open or not, and on the sheet over a fight.
func _switched() -> void:
	Tongue.to = Tongue.RU
	menu.tongue = Tongue.RU
	menu.whose = "de"
	await t.front()
	t._chosen("tongue")
	await _wait(0.6)
	ok(Tongue.to == Tongue.EN and "Campaign" in t.main_.page.words(20), "the first page does not change to English: " + t.main_.page.words(20))
	t._chosen("settings")
	await _wait(0.6)
	menu.put("tongue", Tongue.RU)
	await _wait(0.6)
	ok(t.tops.size() == 2 and "Громкость" in t.tops[0].page.words(30), "the settings do not change back, or are gone")
	menu.show_for(true, "de")
	menu.visible = true
	await _wait(0.3)
	menu.put("tongue", Tongue.EN)
	await _wait(0.3)
	ok(menu.pages.size() == 2 and "Volume" in menu.pages[0].words(30), "the sheet over the fight does not change")
	menu.visible = false
	ok(Menu.new().tongue == Tongue.EN, "it is not remembered")
	menu.put("tongue", Tongue.RU)
	t.put_away()


# ---- the hall

func _hall(id: String) -> void:
	Player.bind()
	var h: Hangar = Hall.Still.new()
	root.add_child(h)
	h.setup(id)
	var u := HangarUi.new().setup(h)
	root.add_child(u)
	for to: int in [Tongue.RU, Tongue.EN]:
		Tongue.to = to
		var what := "%s hall %s " % [["ru", "en"][to], id]
		for s in range(-1, 5):
			u.go(s)
			for up: bool in [false, true]:
				h.up = up
				h.lids = up
				await _wait(0.05)
				for p: Page in [u.card.page, u.list.page]: _page(p, "%s%d" % [what, s])
		u.stow(true)
		for b: String in u.board._rows:
			u.board._go_to(b)
			u.board._over = u.board._cells.find_custom(func(c: Stowage.Cell) -> bool: return c.bin == b)
			for k: String in u.board._kinds:
				u.board._take(k)
				u.board._tell()
			await _wait(0.03)
			_page(u.board.page, "%sracks %s" % [what, b])
		u.stow(false)
		u.fly(true)
		for time in range(-1, 3):
			u._air.time = time
			await _wait(0.05)
			_page(u._air.sheet.page, "%sfly" % [what])
		u.fly(false)
		for s: String in ["Люк мехвода не закрывается: мешает ствол. Отведи башню", "Внутри Т-34-85 пусто: нет файла с его нутром"]:
			h.said.emit(s)
			await _wait(0.05)
			_page(u._tell.page, "%sslip" % [what])
	u.queue_free()
	h.queue_free()
	await process_frame


# ---- a fight

func _shoot(b: Battle, at: Tank, by: Tank) -> bool:
	var az := wrapf(randfn(0.0, 1.0) * 0.95, -PI, PI)
	var way := (at.basis * Vector3(sin(az), 0.02, cos(az))).normalized()
	var to := at.transform * Vector3(randfn(0.0, 0.75), clampf(randfn(1.55, 0.6), 0.35, 2.75), randfn(0.3, 1.35))
	var h := at.struck(to + way * 50.0, to - way * 6.0)
	if h.is_empty() or h.zone == "gear": return false
	h.dist = 60.0
	h.pen_mul = 1.0
	var shell: Dictionary = by.spec.shells.AP.duplicate()
	shell.pen = 400.0
	var res := at.take(h, shell, -way)
	var s := {"life": Shells.LIFE - 0.12, "pos": to, "vel": -way * shell.speed, "shell": shell, "type": "AP", "kind": shell.kind, "shooter": by, "path": PackedVector3Array([to + way * 50.0, to]), "bounces": 0, "origin": to + way * 50.0}
	b._on_impact("tank", {"shell": s, "target": at, "hit": h, "result": res, "point": h.point, "normal": h.normal, "dir": -way})
	return res.result == "pen" or res.result == "kill"


func _fight(id: String, many: int, from: int) -> void:
	seed(from)
	Player.bind()
	Tongue.to = Tongue.EN
	root.size = Vector2i(1920, 1080)
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	for i in many:
		var b := Battle.new()
		root.add_child(b)
		b.setup(w, 100 + i, 1 + i % 3, id)
		var hud := Hud.new().setup(b)
		root.add_child(hud)
		b.bots.clear()
		b.said.connect(func(text: String, _tone: String) -> void:
			for q: String in Hud.teller(text): Tongue.say(q))
		Hud.always = i % 2 == 0
		b.player.take(i % 5 as Player.Seat)
		hud.order(["Село за тобой", "Найди и подбей «Тигр»"][i % 2])
		await _show(hud, 4)
		hud.help = true
		await _show(hud, 14)
		hud.help = false
		var at := b.own if i % 4 != 3 else b.foe
		for k in 60: if _shoot(b, at, b.foe if at == b.own else b.own): break
		await _show(hud, 6)
		# the report with what is broken, then what everybody can do about it
		Input.action_press("report")
		await _show(hud, 14)
		Input.action_release("report")
		for l: Dictionary in b.own.vitals.works.losses(): for key: String in l: if l[key] is String: Tongue.say(l[key])
		for s in 5:
			for twice in 2: b.player.choose(s as Player.Seat)
			await _show(hud, 3)
		if not b.reel.is_empty():
			var r := Replay.new()
			root.add_child(r)
			r.start(b, b.reel[-1])
			var words := Reel.new().setup(r)
			words.many = 2
			root.add_child(words)
			for note: Dictionary in r.notes: for key: String in ["text", "sub"]: Tongue.say(note[key])
			Tongue.say(r.whose())
			for f: String in r.facts(): Tongue.say(f)
			await _show(words, 2)
			r.stop()
			words.free()
			r.free()
		b.clock += 75.0
		hud.result = ["Победа", "Поражение", "Танк потерян"][i % 3]
		await _show(hud, 4)
		n += 1
		hud.free()
		b.free()
		Engine.time_scale = 1.0
	Hud.always = false


func _show(c: Control, frames: int) -> void:
	for i in frames:
		c.queue_redraw()
		if c is Hud: for k: String in c._up:
			c._left[k] = 1.0
		await process_frame


# ---- pictures

func _pictures(to: String, which: PackedStringArray) -> void:
	menu.tongue = Tongue.EN
	Tongue.to = Tongue.EN
	TablePages.still = true
	RenderingServer.render_loop_enabled = false
	for what: String in which: for side: String in ["de", "ru"]:
		menu.tank = "tiger" if side == "de" else "t34"
		menu.whose = side
		await _lay(what, side)
		RenderingServer.render_loop_enabled = false
		for i in 24: await process_frame
		RenderingServer.render_loop_enabled = true
		for i in 4: await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s_%s.png" % [to, what, side])
	RenderingServer.render_loop_enabled = true
