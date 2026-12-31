extends SceneTree
## The papers of those who play together: the door and the room, by mouse and by keys, over the real wire of this machine
## and with a room made up here. Nothing of a fight.
##   godot --headless --path godot --script res://tests/room.gd
## Pictures: xvfb-run ... godot --path godot --resolution 1920x1080 --fixed-fps 60 --script res://tests/room.gd -- <folder> [which ...]
## With _de or _ru behind it only that side's.
const ALL := ["door", "found", "wrong", "help", "knock", "new", "host", "guest", "full", "duel", "late", "shut", "advice", "lean", "typing", "seat", "ask", "wait"]
const LONG := 280.0               ## s, more than all of it takes
const SCREENS := [Vector2i(1920, 1080), Vector2i(3440, 1440), Vector2i(1280, 720)]
const NAMES := ["Вася", "Танкист 3", "Очень длинное имя 20", "Коля", "Петя", "Шурик", "Wolfgang", "Катя", "Механик Ваня", "Дядя Фёдор", "KV-2 forever", "Лёха", "Серый", "Михалыч из Твери", "Аня"]

var menu: Menu
var t: TablePages
var net: Online
var lobby: Lobby
var bad := 0
var n := 0
var heard: Array = []
var at := "the start"             ## what is being looked at, for the message if it breaks


func _initialize() -> void: _run()


## A script that breaks in the middle leaves whoever waits for it waiting for ever, and a page may break again in every
## picture: the first error of a script ends the run, with its words.
class Guard extends Logger:
	var test: SceneTree
	var many := 0

	func _log_error(function: String, file: String, line: int, code: String, rationale: String, _notify: bool, type: int, _back: Array[ScriptBacktrace]) -> void:
		if type != ERROR_TYPE_SCRIPT: return
		many += 1
		if many == 1: test.call_deferred("_broke", "%s (%s:%d, %s)" % [rationale if rationale != "" else code, file, line, function])
		elif many == 400: OS.kill(OS.get_process_id())         # it never comes back out of a loop


func _broke(what: String) -> void:
	bad += 1
	printerr("STOPPED at \"%s\": %s" % [at, what])
	quit(1)


## By the wall clock: with --fixed-fps a fast machine lives through minutes in a second.
func _limit() -> void:
	var end := Time.get_ticks_msec() + int(LONG * 1000.0)
	while Time.get_ticks_msec() < end: await process_frame
	_broke("not through after %d s" % int(LONG))


func _run() -> void:
	await process_frame            # before that nothing is ready that is put into the tree
	var guard := Guard.new()
	guard.test = self
	OS.add_logger(guard)
	Port.mute = true               # the router of whoever runs this is not to be bothered
	Finder.near = true
	_limit()
	menu = Menu.new()
	root.add_child(menu)
	menu.visible = false
	t = TablePages.new().setup(menu)
	root.add_child(t)
	t.went.connect(func(w: String) -> void: heard.append(w))
	net = _online()
	lobby = More.new().setup(net, "Сергей")
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: await _shots(a[0], a.slice(1) if a.size() > 1 else PackedStringArray(ALL))
	else: await _checks()
	OS.remove_logger(guard)
	quit(1 if bad else 0)


func _online() -> Online:
	var o := Online.new()
	root.add_child(o)
	return o


# ---- a room made up here

func _call(key: String, name_: String, people: int, fight := false, version := "") -> void:
	net.finder.rooms[key] = {"address": "192.168.1.7", "port": 27341, "protocol": Link.PROTOCOL, "version": Link.game() if version == "" else version, "name": name_, "people": people, "fight": fight, "at": Time.get_ticks_msec() + 100000000, "key": hash(key)}
	net.finder.changed.emit()


## A room with so many people in it, he as its host or as the third of them.
func _fill(many: int, tanks := [1, 1], host := true, duel := false) -> Room:
	net.leave()
	net.create("Сергей")
	net.port.close()                # the router of whoever runs this is not to be bothered
	net.finder.stop()
	var r := net.room
	for i in many - 1:
		var p := Room.Person.new()
		p.id = i + 2
		p.name = NAMES[i]
		p.ready = i % 3 != 1
		r.people.append(p)
	if duel: r.set_mode(Room.Mode.DUEL)
	for side in 2: r.set_many(side, tanks[side])
	r.distribute()
	if not host:
		net.link.hosting = false
		net.link.me = 3
	return r


## His lobby, and what others are adding to it: struck out by the host, more advice, the addresses of this computer.
class More extends Lobby:
	var out := 0
	func kick(id: int) -> void:
		out = id
		net.link.kick(id)

	func state() -> Dictionary:
		var s := super()
		if s.get("phase", "") == "fight" and s.sides[1].tanks.size() == 3: s.sides[1].tanks[2].merge({"out": true, "open": false}, true)
		if s.has("way") and not s.way.is_empty():
			s.way.home = ["192.168.100.117", "26.104.211.9", "25.11.7.201"]
			s.way.tips = [
				"Зайди в настройки роутера, открой порт UDP %d на этот компьютер (192.168.100.117) и дай друзьям свой внешний адрес с портом, вот так: адрес:%d." % [s.way.port, s.way.port],
				"Или заведи с друзьями общую виртуальную сеть, например Radmin VPN или Hamachi, и дай им свой адрес в ней: 26.104.211.9:%d." % s.way.port,
				"Когда Windows спросит, пускать ли игру в сеть, разреши и частные, и общедоступные сети. Если уже отказал, разреши ей доступ в настройках брандмауэра Windows."]
		return s


func _way(state: Port.State, address: String, why := "") -> void:
	net.port.state = state
	net.port.address = address
	net.port.why = why


func _show(name_: String) -> void:
	at = "%s %s" % [name_, menu.table_side()]
	net.leave()
	net.link.me = 1
	lobby._try()
	match name_:
		"door", "found", "wrong", "knock", "help", "typing":
			await t.together(lobby)
			net.finder.stop()
			if name_ != "door":
				_call("a", "Танкист 1", 3)
				_call("b", "Вася Пупкин", 5, true)
				_call("c", "Старая игра", 1, false, "0.0.9")
			if name_ == "wrong":
				var f: RoomPages.Form = t.others.sheets[2].page
				f.line.write("EYNN-ZGHU-W58Z")
				lobby.join("EYNN-ZGHU-W58Z")
			if name_ == "help":         # what a lobby can add to that
				var q := lobby.state()
				q.word = "Никто не ответил. Проверь код, и открыта ли ещё комната"
				q.help = "Адрес верный, а ответа нет? Попроси хозяина разрешить игре доступ в брандмауэре Windows и посмотреть на листе комнаты, что делать, если друг не может войти."
				t.others._show(q)
			if name_ == "typing":
				var w: RoomPages.Form = t.others.sheets[2].page
				w.line.write("EYNN-ZGHU")
				t.others._to(w.line)
			if name_ == "knock":
				net.tries = true
				net.changed.emit()
		"new":
			_fill(1)
			await t.together(lobby)
		"host", "seat", "ask":
			_fill(6, [2, 3])
			_way(Port.State.OPEN, "93.184.216.34")
			await t.together(lobby)
			if name_ == "seat": t.others._to(_page(RoomPages.CrewList).get("seats")[1][2])
			if name_ == "ask":
				t.others._to(_page(RoomPages.People).get("men")[1])
				_press(KEY_ENTER)
		"guest":
			_fill(6, [2, 3], false)
			await t.together(lobby)
		"full":
			_fill(16, [5, 5])
			_way(Port.State.OPEN, "93.184.216.34")
			await t.together(lobby)
		"duel", "shut", "advice", "lean":
			_fill(16, [5, 5], true, true)
			_way(Port.State.SHUT, "" if name_ != "shut" else "93.184.216.34", "Роутер не отвечает на просьбу открыть порт: UPnP в нём выключен или его нет")
			await t.together(lobby)
			if name_ == "advice": t.others.advise(lobby.state().way)
			if name_ == "lean": t.desk.lean(t.others._zones[t.others.sheets[0]], 0.0, true)
		"late":
			var r := _fill(9, [3, 3], false, true)
			r.phase = Room.Phase.FIGHT
			for p in r.people: p.here = p.id == 3
			r._clear(r.person(3))
			r.tanks[1].lost = true
			r.tanks[4].lost = true
			await t.together(lobby)
		"wait":
			_fill(3)
			await t.wait(menu.tank, "МАЛИНОВКА", ["Вместе по сети", "", "Твой танк: «Тигр»"], "Загружаю карту.\nБой начнётся сам")
			t.waits("Ждём: Вася, Танкист 3, Очень длинное имя 20")


func _shots(to: String, which: PackedStringArray) -> void:
	TablePages.still = true
	for what: String in which:
		for side: String in ["de", "ru"]:
			var name_ := what
			if what.ends_with("_de") or what.ends_with("_ru"):
				if not what.ends_with(side): continue
				name_ = what.left(-3)
			menu.tank = "tiger" if side == "de" else "t34"
			menu.whose = side
			await _show(name_)
			RenderingServer.render_loop_enabled = false          # only what is kept has to be drawn; needs --fixed-fps
			await create_timer(1.2).timeout
			RenderingServer.render_loop_enabled = true
			t.desk.stir()
			for i in 4: await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s_%s_%d.png" % [to, name_, side, root.size.x])
			for s: Sheet in t.desk.sheets: for f: String in _faults(s.page): print(name_, " ", side, ": ", f)
			print(name_, " ", side)


# ---- the checks

## What the page itself finds wrong, without the lines of the machine and what is empty just now.
func _faults(p: Page) -> Array:
	if p == null or p.name == "Chart": return []
	var none := p.body.get_children().filter(func(m: Node) -> bool: return m is Mark and (m as Mark).visible and (m as Mark).says() == "" and not (m as Mark).focus_mode)
	for m: Mark in none: m.visible = false
	var out := Array(p.faults()).filter(func(f: String) -> bool: return not f.contains("\"____"))
	for m: Mark in none: m.visible = true
	return out


func ok(yes: bool, what: String) -> void:
	n += 1
	if yes: return
	bad += 1
	printerr("BAD: ", what)


func _wait(s: float) -> void: await create_timer(s).timeout


func _until(what: Callable, s := 6.0) -> bool:
	var end := Time.get_ticks_msec() + int(s * 1000.0)
	while Time.get_ticks_msec() < end:
		if what.call(): return true
		await process_frame
	return what.call()


func _press(code: Key, letter := 0, ctrl := false, shift := false) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.unicode = letter if down else 0
		e.ctrl_pressed = ctrl
		e.shift_pressed = shift
		e.pressed = down
		root.push_input(e, true)


func _type(what: String) -> void: for i in what.length(): _press(KEY_NONE, what.unicode_at(i))


func _move(at: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at
	e.global_position = at
	root.push_input(e, true)


func _click(at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	_move(at)
	for down: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.position = at
		e.global_position = at
		e.button_index = button
		e.pressed = down
		root.push_input(e, true)


func _page(kind: Script, nth := 0) -> RoomPages.Paper:
	var all := t.others.sheets.filter(func(s: Sheet) -> bool: return s.page.get_script() == kind)
	return all[nth].page if nth < all.size() else null


## A new table hears no click at first.
func _listens() -> void: await _until(func() -> bool: return t.desk != null and t.desk.deaf <= 0.0)


func _at(m: Control, share := Vector2(0.4, 0.5)) -> Vector2: return t.desk.on_screen(t.others._sheet_of(m), m.get_transform() * (m.size * share) / Mark.U)


func _hit(m: Control) -> void:
	await _listens()
	_click(_at(m))
	await _wait(0.35)


func _held() -> Control: return t.others._owner()


## Every sheet of every state: nothing over anything, the keys and the pointer come to all that can be done, all of it on
## each screen, and typed large enough.
func _whole(what: String) -> void:
	for s: Sheet in t.desk.sheets: for f: String in _faults(s.page): ok(false, "%s: %s" % [what, f])
	var all: Array = []
	for r: Array in t.others._rows(): all.append_array(r)
	var tab := {}
	for i in all.size() + 2:
		_press(KEY_TAB)
		tab[_held()] = true
	var to := {}                                   # from each thing the four arrows
	for m: Control in all:
		to[m] = []
		for k: Key in [KEY_DOWN, KEY_UP, KEY_LEFT, KEY_RIGHT]:
			if m is Pieces.Live and k in [KEY_LEFT, KEY_RIGHT]: continue       # these change it
			t.others._to(m)
			_press(k)
			to[m].append(_held())
	var had := {all[0]: true}
	var open_: Array = [all[0]]
	while not open_.is_empty(): for m: Control in to[open_.pop_back()]: if m and not had.has(m):
		had[m] = true
		open_.append(m)
	for m: Control in all:
		ok(tab.has(m), "%s: Tab does not come to \"%s\"" % [what, m.call("says")])
		ok(had.has(m), "%s: the arrows do not come to \"%s\"" % [what, m.call("says")])
	for m: Control in all:
		_move(Vector2(3, 3))
		_move(_at(m))
		ok(m.get("hot"), "%s: the pointer does not find \"%s\"" % [what, m.call("says")])
	for screen: Vector2i in SCREENS:
		root.size = screen
		await _wait(0.05)
		for m: Control in all: for at: Vector2 in [Vector2.ZERO, Vector2.ONE]:
			ok(Rect2(Vector2.ZERO, t.desk.size).has_point(_at(m, at)), "%s: \"%s\" is off a screen of %s" % [what, m.call("says"), screen])
		for s: Sheet in t.others.sheets:
			var o := s.page.mm * 0.5
			var px := (t.desk.on_screen(s, o + Vector2(0, 5)) - t.desk.on_screen(s, o - Vector2(0, 5))).length() / 10.0 * 1080.0 / t.desk.size.y
			for m: Node in s.page.body.get_children(): if m is Pieces.Typed:
				ok((m as Pieces.Typed).pitch * 1.03 * px >= 14.6, "%s: \"%s\" has capitals of %.1f px" % [what, (m as Pieces.Typed).says().left(20), (m as Pieces.Typed).pitch * 1.03 * px])
	root.size = SCREENS[0]
	await _wait(0.05)


## The state is told again and again: no sheet is drawn anew, the keys stay, the bent view stays.
func _calm(what: String) -> void:
	var m := _held()
	var on := t.desk.on
	await _wait(0.8)
	for s: Sheet in t.others.sheets: s.page.render_target_update_mode = SubViewport.UPDATE_DISABLED
	for i in 10: net.changed.emit()
	var again := t.others.sheets.filter(func(s: Sheet) -> bool: return s.page.render_target_update_mode != SubViewport.UPDATE_DISABLED)
	ok(again.is_empty(), "%s: drawn again although nothing is new: %s" % [what, again.map(func(s: Sheet) -> String: return (s.page.get_script() as Script).get_global_name() + str(s.page.mm))])
	ok(_held() == m and t.desk.on == on, "%s: the keys or the view jump" % what)


func _checks() -> void:
	Engine.max_fps = 500
	root.size = SCREENS[0]
	TablePages.still = true
	for side: String in ["de", "ru"]:
		menu.tank = "tiger" if side == "de" else "t34"
		menu.whose = side
		for what: String in ALL:
			if what in ["wait", "advice", "lean", "typing", "seat", "ask"]: continue
			await _show(what)
			await _wait(0.05)
			await _whole(what + " " + side)
			await _calm(what + " " + side)
	print("every sheet: %d checks, bad %d" % [n, bad])
	net.leave()
	for part: Callable in [_door_, _host, _guest]:
		at = part.get_method()
		await part.call()
	print("room: %d checks, bad %d" % [n, bad])


func _door_() -> void:
	await _show("door")
	var line: RoomPages.Line = _page(RoomPages.Name_).get("line")
	line.write("")
	await _hit(line)
	ok(_held() == line, "a click on the name does not take the pencil there")
	_type("Вася Bob")
	ok(line.text == "Вася Bob", "typed: \"%s\"" % line.text)
	for i in 3: _press(KEY_BACKSPACE)
	_type("ёЯ")
	ok(line.text == "Вася ёЯ", "with backspace: \"%s\"" % line.text)
	_press(KEY_HOME)
	_press(KEY_DELETE)
	_type("В")
	_press(KEY_RIGHT)
	_press(KEY_LEFT)
	ok(line.text == "Вася ёЯ" and line.at == 1, "in the middle: \"%s\" %d" % [line.text, line.at])
	_press(KEY_END)
	_type("1234567890123456789")
	ok(line.text.length() == Link.NAME_LONG, "a name may be %d long" % line.text.length())
	line.write("Вася")
	_press(KEY_DOWN)
	ok(lobby.nick == "Вася", "the name is not taken over: " + lobby.nick)
	var form: RoomPages.Form = _page(RoomPages.Form)
	var long := "Ж".repeat(100)
	RoomPages.clip_get = func() -> String: return "  " + long + "\nвторая строка"
	await _hit(form.line)
	_press(KEY_V, 118, true)
	ok(form.line.text == long.left(80), "Ctrl+V: %d letters" % form.line.text.length())
	RoomPages.clip_get = func() -> String: return " EYNN-ZGHU-W58Z \n"
	await _hit(form.paste)
	ok(form.line.text == "EYNN-ZGHU-W58Z", "\"вставить\": \"%s\"" % form.line.text)
	ok(form.line._pitch() * form.line.text.length() < 200.0, "the code does not fit")
	form.line.write("")
	t.others._to(form.go)
	_press(KEY_V, 118, true)
	ok(form.line.text == "EYNN-ZGHU-W58Z", "Ctrl V beside the line: \"%s\"" % form.line.text)
	form.line.write("ABCD")
	await _hit(form.go)
	await _wait(0.5)
	ok(t.others._scrap != null and "ошибка" in lobby.state().word, "a wrong code: nothing is said")
	ok(form.line.text == "ABCD", "a wrong code: what he wrote is gone")
	# leaning by the wheel, and Esc
	_click(t.desk.on_screen(t.others.sheets[1], Vector2(200, 100)), MOUSE_BUTTON_WHEEL_UP)
	await _wait(1.0)
	ok(t.desk.on != null, "the wheel does not lean")
	_press(KEY_ESCAPE)
	await _wait(1.0)
	ok(t.scene == "door" and t.desk.on == null, "Esc from near does not straighten up")
	_press(KEY_ESCAPE)
	ok(await _until(func() -> bool: return t.scene == "front"), "Esc at the door does not go to the first page")


func _host() -> void:
	await t.together(lobby)
	net.finder.stop()
	var name_: RoomPages.Name_ = _page(RoomPages.Name_)
	await _hit(name_.make)
	ok(await _until(func() -> bool: return t.scene == "room"), "no room is created")
	net.port.close()
	await _wait(0.4)
	var a := Lobby.new().setup(_online(), "Петя")
	a.join("127.0.0.1:%d" % net.link.port)
	ok(await _until(func() -> bool: return lobby.state().people.size() == 2), "nobody comes in over the wire")
	await _wait(0.2)
	var list: RoomPages.CrewList = _page(RoomPages.CrewList)
	await _hit(list.seats[0][1])
	ok(lobby.state().me.seat == 1 and list.seats[0][1].who == lobby.nick, "a click does not take the seat")
	await _hit(list.seats[0][1])
	ok(lobby.state().me.tank == -1, "a second click does not give it up")
	t.others._to(list.seats[0][1])
	_press(KEY_ENTER)
	await _wait(0.2)
	ok(lobby.state().me.seat == 1, "Enter does not take the seat")
	a.sit(0, 0)
	ok(await _until(func() -> bool: return list.seats[0][0].who == "Петя"), "the other's name does not appear")
	ok(_held() == list.seats[0][1], "the keys jump when somebody else sits down")
	var order: RoomPages.Order = _page(RoomPages.Order)
	ok(not order.go.on and lobby.state().lacks in order.lacks.text.replace("\n", " "), "why it cannot start is not said: \"%s\"" % order.lacks.text)
	await _hit(order.go)
	ok(net.room.phase == Room.Phase.ROOM, "it starts although he is not ready")
	# the rules
	t.others._to(list.many)
	_press(KEY_RIGHT)
	await _wait(0.2)
	ok(lobby.state().sides[0].many == 2, "the number of tanks")
	t.others._to(order.mode)
	_press(KEY_RIGHT)
	await _wait(0.2)
	ok(lobby.state().mode == "duel", "duel")
	t.others._to(order.bots)
	_press(KEY_RIGHT)
	await _wait(0.2)
	ok(not lobby.state().bots, "without bots")
	await _hit(order.spread)
	await _wait(0.4)
	ok(lobby.state().people.all(func(p: Dictionary) -> bool: return p.seated), "all are given seats")
	var was: Array = lobby.state().sides.map(func(s: Dictionary) -> String: return s.nation)
	t.others._to(list.land)
	_press(KEY_RIGHT)
	await _wait(0.6)
	was.reverse()
	ok(lobby.state().sides.map(func(s: Dictionary) -> String: return s.nation) == was, "the nations do not change")
	ok(t.others._lists.map(func(s: Sheet) -> String: return (s.page as RoomPages.CrewList).nation) == was, "the lists do not follow")
	for s: Sheet in t.others._lists: ok((s.page as RoomPages.CrewList).land.index == (s.page as RoomPages.CrewList)._own(), "a list calls itself another nation's")
	ok(t.desk.sheets.slice(-t.others.sheets.size()) == t.others.sheets, "after the change of sides they do not lie on each other in order")
	await _calm("after the change of sides")
	# the dead stamp bent him over the sheet that says why; Esc straightens him up
	ok(t.desk.on != null, "a click on the dead stamp does not show why")
	_press(KEY_ESCAPE)
	await _wait(0.6)
	ok(t.desk.on == t.desk.get_meta("frame"), "Esc in the room does not straighten him up")
	# struck out by the host: never by one click
	var people_: RoomPages.People = _page(RoomPages.People)
	var man: RoomPages.Man = people_.men[1]
	_click(_at(man))
	_click(_at(man))
	await _wait(0.3)
	ok(man._asked > 0 and man._what.text == "точно?", "he is not asked again")
	ok(lobby.state().people.size() == 2 and (lobby as More).out == 0, "a double click throws him out")
	order.out.grab_focus()
	await _wait(0.1)
	ok(man._asked == 0, "the question stays when he goes elsewhere")
	_click(_at(man))
	var asked := Time.get_ticks_msec()
	while Time.get_ticks_msec() - asked < 500: await process_frame       # his patience goes by the wall clock, the test's by frames
	_click(_at(man))
	ok(await _until(func() -> bool: return lobby.state().people.size() == 1 and a.state().page == "door"), "he is not thrown out")
	ok((lobby as More).out == 2 and man.id != 2, "somebody else was thrown out, or his line stays")
	# the code can be taken along
	_way(Port.State.OPEN, "93.184.216.34")
	net.changed.emit()
	var slip: RoomPages.Invitation = _page(RoomPages.Invitation)
	var got: Array = []
	RoomPages.clip_set = func(s: String) -> void: got.append(s)
	await _hit(slip.copy)
	ok(got == [lobby.state().way.code] and slip.code.text == got[0] and Invite.read(got[0]).size() > 0, "the code: %s" % [got])
	ok(slip.copy.right == "готово", "that it is copied is not said")
	got.clear()
	t.others._to(order.out)
	_press(KEY_C, 99, true)
	ok(got == [lobby.state().way.code], "Ctrl C: %s" % [got])
	_way(Port.State.SHUT, "", "Роутер не отвечает")
	net.changed.emit()
	await _wait(0.1)
	await _hit(slip.help)
	await _wait(0.5)
	ok(t.top != null, "no advice")
	_press(KEY_ESCAPE)
	await _wait(0.5)
	ok(t.top == null and t.scene == "room", "Esc does not put the advice away")
	_press(KEY_F1)
	await _wait(0.1)
	ok(t.top != null, "F1 brings no advice")
	_press(KEY_ESCAPE)
	await _wait(0.5)
	# the way out: not by accident
	_press(KEY_ESCAPE)
	await _wait(0.1)
	_press(KEY_ESCAPE)
	await _wait(0.4)
	ok(t.scene == "room" and _held() == order.out, "Esc in the room must only lead to the way out")
	_press(KEY_ENTER)
	ok(await _until(func() -> bool: return t.scene == "door"), "the way out does not lead out")
	a.leave()                       # not freed: that would wait here for the thread that asks the router


func _guest() -> void:
	var h := Lobby.new().setup(_online(), "Хозяин Коля")
	h.create()
	h.net.port.close()
	lobby.look()
	var calls: RoomPages.Calls = _page(RoomPages.Calls)
	var mine := func() -> Array: return calls.lines.filter(func(c: RoomPages.Call) -> bool: return c._name.text == "Хозяин Коля")
	if await _until(func() -> bool: return not (mine.call() as Array).is_empty()): await _hit(mine.call()[0])
	else:
		ok(false, "a room in this network is not heard: %s %s" % [net.finder.rooms, lobby.state()])
		lobby.join("127.0.0.1:%d" % h.net.link.port)
	ok(await _until(func() -> bool: return t.scene == "room"), "a click on what is heard does not go in")
	await _wait(0.5)
	var order: RoomPages.Order = _page(RoomPages.Order)
	var list: RoomPages.CrewList = _page(RoomPages.CrewList)
	ok(not order.go.on and order.mode.focus_mode == Control.FOCUS_NONE and _page(RoomPages.Invitation) == null, "a guest is shown what only the host may do")
	await _hit(list.seats[0][3])
	ok(await _until(func() -> bool: return lobby.state().me.seat == 3 and order.go.on), "a guest cannot sit down")
	await _hit(order.go)
	ok(await _until(func() -> bool: return lobby.state().me.ready), "\"готов\" does not arrive")
	await _wait(0.5)
	await _hit(order.go)
	ok(await _until(func() -> bool: return not lobby.state().me.ready), "\"готов\" cannot be taken back")
	h.leave()
	ok(await _until(func() -> bool: return t.scene == "door"), "the room is closed, he still sits there")
	await _wait(0.4)
	ok(t.others._scrap != null, "why he stands at the door again is not said")
	# while the fight is made ready
	heard.clear()
	await _show("wait")
	ok(not t.desk._things.any(func(o: Node3D) -> bool: return o.visible and t.desk._touches(o, t._note)), "the pencil lies across the note of who is waited for")
	for f: String in t._note.page.faults(): ok(false, "wait: " + f)
	t.waits("")
	ok(t.desk._things.all(func(o: Node3D) -> bool: return o.visible), "the pencil does not come back when nobody is waited for")
	_press(KEY_ESCAPE)
	ok(heard == ["leave"], "Esc does not leave while waiting: %s" % [heard])
