extends SceneTree
## The player goes over into another tank of his side: from a whole one, a burning one, a lost one, after his own death,
## from every seat, with the hatch open, over the map and at the sight; as often as he has allowed himself and no more. After
## each change the eye, the hands and the instruments are those of the new tank, and the old one fights on by itself.
## godot --headless --path godot --fixed-fps 60 --audio-driver Dummy --script res://tests/switch.gd -- <de|ru> [seats|harm|limit]
## The levers and the trigger are tried only where the pointer can be caught: instead of --headless,
## xvfb-run -a godot --rendering-method dummy ...
## Pictures instead of checks (needs a screen): -- <de|ru> pic <folder> [list after crew lost]
var bad := 0
var n := 0
var m: Node
var side := "de"
var said: Array = []


func _initialize() -> void: _run()


func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	print("%s %s" % ["  ок  " if yes else " МИМО ", what])


func wait(s: float) -> void: for i in roundi(s * 60.0): await process_frame


func press(k: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)
		await process_frame


## A day from its beginning. Those of the other side stand still and do not shoot: here it is not about them.
func day(changes: int) -> void:
	m.menu.changes = changes
	m.menu.night = 5.0
	m.chapter = Chapter.new().setup("malinava", side)
	m.table.chapter = "malinava"
	paused = false
	var old: Battle = m.battle
	m.begin()
	while m._busy or m.battle == null or m.battle == old or m.hud == null: await process_frame
	var b: Battle = m.battle
	for q: Bot in b.bots.duplicate(): if q.me in b.foes: b.bots.erase(q)
	for q: Tank in b.foes: q.orders = Orders.new()
	for k: Roster.Entry in b.made: if b.made[k].off and b.made[k] in b.friends: b.bring(k)
	said.clear()
	b.said.connect(func(t: String, _tone: String) -> void: said.append(t))
	await wait(1.0)


## By the keys, to the nearest that is whole; then everything that has to belong to the new tank is looked at.
func over(what: String) -> void:
	var b: Battle = m.battle
	var s := b.change
	var from := b.own
	var men: Crew = b.mates[from].crew
	var lived := from.alive()
	var used := s.used
	await press(KEY_U)
	ok("%s: список, в нём %d" % [what, s.list.size()], s.open and s.list.size() == s.others().size() and not from in s.list)
	if not s.open: return
	var i := 0
	while i < s.list.size() - 1 and s.state_of(s.list[i])[1] > 0: i += 1
	var to := s.list[mini(i, 8)]
	await press((KEY_1 + mini(i, 8)) as Key)
	await wait(1.6)
	ok("%s: теперь мы в «%s», темнота %.2f, смен %d" % [what, s.name_of(to), s.k, s.used], b.own == to and s.used == used + 1 and s.k == 0.0 and not s.open)
	if b.own != to: return
	var p := b.player
	ok("  глаз внутри него", p.tank == to and p.view == b.views[to] and p.cam.current and p.cam.global_position.distance_to(to.global_position) < 5.0 and b.onlooker == null and p.dead < 0.0)
	ok("  приборы и уши его", b.own_view == p.view and m.hud.player == p and m.hud._glass.player == p and m.hud.report.player == p and m.hud.tips.player == p and b.shells.ears == to and b.mates.has(to) and b.mates[to].people == [p] and m.chapter.tank("me") == to)
	ok("  команда своя, прежнего игрока нет", b.mates.size() == 1 and b.crew == b.mates[to].crew and not b.bots.any(func(q: Bot) -> bool: return q.me == to) and b.get_children().filter(func(c: Node) -> bool: return c is Player).size() == 1)
	ok("  в списках порядок", b.friends.count(to) == 0 and b.friends.count(from) == 1 and b.friends.all(func(t: Tank) -> bool: return b.tanks.has(t)))
	var led := b.bots.filter(func(q: Bot) -> bool: return q.me == from)
	if lived and from.alive(): ok("  прежний ведёт бот, экипаж тот же", led.size() == 1 and (led[0] as Bot).crew == men and not from.loader.by_hand)
	elif not lived: ok("  у потерянного никого", led.is_empty())
	await drives(b)


## The levers and the trigger are those of the tank he sits in.
func drives(b: Battle) -> void:
	if DisplayServer.get_name() == "headless": return            # without a pointer that can be caught nothing is steered
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var t := b.own
	Input.action_press("back")
	for i in 80:                          # it may still roll ahead, as its bot has driven it
		if t.speed < -0.3 or not t.vitals.works.can_go(): break
		await wait(0.1)
	ok("  едет по рычагам: %.1f м/с" % t.speed, t.speed < -0.3 or not t.vitals.works.can_go())
	Input.action_release("back")
	var p := b.player
	if not t.vitals.staffed("gunner"): return
	p.take(Player.Seat.GUNNER)
	await wait(1.2)
	for i in 30:
		if t.can_fire(): break
		await wait(1.0)
	var shots: int = b.tally.shots
	if not p.sight: await press(KEY_SHIFT)
	Input.action_press("fire")
	for i in 20:
		if b.tally.shots > shots: break
		await wait(0.1)
	Input.action_release("fire")
	ok("  стреляет его пушка", b.tally.shots == shots + 1)
	await wait(0.3)


func stars() -> void:
	ok("звёзды: сколько перемен, столько и меньше", [0, 1, 2, 3, Switch.ALWAYS].map(func(k: int) -> int: return Switch.stars(k)) == [5, 4, 3, 2, 1])
	var q := Menu.new()
	q.done = {"malinava": {"de": "won", "ru": "lost"}}          # as an older game has left it
	q.result("malinava", "de", "won", true, true, 2)
	q.result("malinava", "ru", "away", false, true, 4)
	q.result("malinava", "ru", "won", true, true, 1)
	q.result("malinava", "ru", "lost", true, false, 0)
	ok("лучшее остаётся: %s" % q.done, q.done.malinava == {"de": "won", "ru": "away", "stars": {"de": 2, "ru": 4}})
	q.result("malinava", "ru", "won", true, true, 5)
	ok("лучше прежнего — на его место", q.done.malinava.ru == "won" and q.done.malinava.stars.ru == 5)
	q.queue_free()


## Pieces of a tank that has burst meanwhile are not counted.
func nodes() -> Array: return [m.battle.get_children().filter(func(q: Node) -> bool: return not q is PhysicsBody3D).size(), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)]


## From every seat, over the map, out of the hatch, at the sight; and the one he has left goes on by itself.
func seats() -> void:
	await day(4)
	var b: Battle = m.battle
	var first := b.own
	var at := first.position
	var goes: Dictionary = m.chapter.goes_on(first)
	await over("с места командира")
	var had := []
	for s: Array in [["наводчик у прицела", Player.Seat.GUNNER, KEY_SHIFT], ["заряжающий", Player.Seat.LOADER, 0], ["водитель", Player.Seat.DRIVER, 0], ["радист", Player.Seat.RADIO, 0], ["над картой", Player.Seat.COMMANDER, KEY_M], ["из люка", Player.Seat.COMMANDER, KEY_O]]:
		b.player.take(s[1])
		await wait(1.0)
		if s[2] != 0:
			await press(s[2])
			await wait(1.2)
		await over(s[0])
		had.append(nodes())
	ok("узлы не копятся: %s" % [had], had[-1] == had[0])
	if goes.get("do", "") == "run" or goes.has("to"): ok("первый танк идёт дальше сам: %.0f м" % at.distance_to(first.position), at.distance_to(first.position) > 15.0 or not first.alive())
	else: print("       первому приказано: ", goes)


func harm() -> void:
	await day(4)
	var b: Battle = m.battle
	var t := b.own
	t.vitals.ignite("engine")
	await wait(0.5)
	ok("наш горит", t.vitals.burning)
	await over("из горящего")
	t = b.own
	t.vitals.destroy(false)
	await wait(0.3)
	await press(KEY_U)
	await press(KEY_U)
	for i in 100:
		if b.done(): break
		await wait(0.1)
	ok("танк потерян, но день не кончен", not b.over and b.onlooker != null and m.chapter.end == "")
	await over("из потерянного")
	ok("прежний потерян, исход открыт", not b.over and not b.done() and m.chapter.end == "")
	# the tank is lost, he goes over at once, and the look at it from outside must not come after him
	b.own.vitals.destroy(false)
	b.change.over_to(b.change.others()[0])
	await wait(3.0)
	ok("взгляд снаружи не догоняет", b.onlooker == null and b.own.alive() and b.player.cam.current)
	# his own man is killed: dark, then he is another of them, and then he may go
	b.own.vitals.kill_man("commander")
	b.player.killed()
	await wait(0.3)
	await press(KEY_U)
	ok("в темноте списка нет", not b.change.open)
	for i in 120:
		if b.player.dead < 0.0: break
		if m.replay.on: await press(KEY_ENTER)
		await wait(0.1)
	await wait(0.5)
	ok("очнулся другим, клавиша показана", b.player.dead < 0.0 and b.change.offer > 0.0)
	await over("после своей смерти")


func limit() -> void:
	for allowed: int in [0, 2]:
		await day(allowed)
		var b: Battle = m.battle
		for i in allowed: await over("смена %d из %d" % [i + 1, allowed])
		said.clear()
		await press(KEY_U)
		ok("больше нельзя: %s" % [said], not b.change.open and said.size() == 1 and b.change.left() == 0)
		m.menu.done = {}
		if side == "ru":
			b.bots.clear()
			b.own.place(952.0, -500.0, PI * 0.5)
		else:
			for q: Tank in b.foes: if q.alive(): q.vitals.destroy(false)
		await wait(3.5)
		ok("победа: «%s»" % m.hud.result, b.over and b.won)
		await press(KEY_ENTER)
		await wait(1.0)
		for i in 200:
			if m.table.scene == "report": break
			await process_frame
		var has: Dictionary = m.menu.done.get("malinava", {})
		ok("звёзд %s" % [has], has.get("stars", {}).get(side, 0) == 5 - allowed)
		ok("в донесении: %s" % b.change.account(), m.table.scene == "report")
		paused = false
	# lost for good: the tank is gone, no change is left
	await day(0)
	m.battle.own.vitals.destroy(false)
	for i in 100:
		if m.battle.done(): break
		await wait(0.1)
	await press(KEY_ENTER)
	await wait(1.0)
	ok("проиграл: звёзд нет", m.chapter.end == "lost" and m.battle.change.earned(false) == 0 and m.menu.done.malinava.stars[side] == 3)


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if "ru" in a: side = "ru"
	var kept := FileAccess.get_file_as_bytes(Menu.FILE)
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	m.menu.tank = "t34" if side == "ru" else "tiger"
	m.menu.whose = side
	m.menu.films = 2
	m.menu.own_film = false
	m.menu.racks = {}
	m.rehearsal = false
	m.opens = "table"
	TablePages.still = true
	if "pic" in a:                       # straight into the fight, and nothing is drawn but what is kept
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		m.straight = true
		m.menu.quality = 1
		m.menu.changes = 2
		m.chapter = Chapter.new().setup("malinava", side)
	root.add_child(m)
	while "pic" not in a and (m._busy or m.table.scene != "front"): await process_frame
	if "pic" in a: await pictures(a[a.find("pic") + 1])
	else:
		stars()
		if a.size() < 2 or "seats" in a: await seats()
		if a.size() < 2 or "harm" in a: await harm()
		if a.size() < 2 or "limit" in a: await limit()
	if kept.is_empty(): DirAccess.remove_absolute(ProjectSettings.globalize_path(Menu.FILE))
	else: FileAccess.open(Menu.FILE, FileAccess.WRITE).store_buffer(kept)
	print("мимо %d из %d" % [bad, n])
	quit(1 if bad else 0)


# ---- pictures

## On both shapes of screen, or on the usual one only.
func shoot(to: String, what: String, wide := false) -> void:
	var only := Array(OS.get_cmdline_user_args()).slice(3)
	if not only.is_empty() and not what in only: return
	for z: Vector2i in [Vector2i(1920, 1080), Vector2i(3440, 1440)] if wide else [Vector2i(1920, 1080)]:
		root.size = z
		for i in 2: await process_frame
		root.disable_3d = false
		RenderingServer.render_loop_enabled = true
		for i in 3: await process_frame
		await RenderingServer.frame_post_draw
		var i := root.get_texture().get_image()
		if i != null: i.save_png("%s/%s_%s_%d.png" % [to, what, side, z.x])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
		print(what, " ", z, " after ", Time.get_ticks_msec() / 1000, " s")


func pictures(to: String) -> void:
	while m._busy or m.battle == null or m.hud == null: await process_frame
	print("in the fight after ", Time.get_ticks_msec() / 1000, " s")
	var b: Battle = m.battle
	for q: Bot in b.bots.duplicate(): if q.me in b.foes: b.bots.erase(q)
	for k: Roster.Entry in b.made: if b.made[k].off and b.made[k] in b.friends: b.bring(k)
	await wait(12.0)
	b.friends[0].vitals.works.engine_ok = false
	b.friends[1].vitals.kill_man("loader")
	await press(KEY_U)
	await wait(0.6)
	await shoot(to, "list", true)
	await press(KEY_2)
	await wait(1.5)
	await shoot(to, "after")
	Input.action_press("report")
	await wait(0.6)
	await shoot(to, "crew")
	Input.action_release("report")
	b.own.vitals.destroy(false)
	for i in 100:
		if b.done(): break
		await wait(0.1)
	await wait(1.0)
	await shoot(to, "lost")
