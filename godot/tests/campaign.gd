extends SceneTree
## From the hangar to the papers, into the day, to its end and back. With a folder (and without
## --headless) it takes pictures of the pages.
## godot --headless --path godot --fixed-fps 60 --script res://tests/campaign.gd -- [folder] [only: pages]
const FEW := 4                ## Tigers that come later
var bad := 0
var n := 0
var m: Node
var to := ""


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


func shot(name_: String) -> void:
	if to == "": return
	RenderingServer.render_loop_enabled = true
	root.disable_3d = OS.get_cmdline_user_args().size() > 1      # the pages alone: the land behind them takes minutes here
	for i in 3: await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg("%s/%s.jpg" % [to, name_], 0.92)
	root.disable_3d = true
	RenderingServer.render_loop_enabled = false


func buttons(at: Node) -> Array:
	var got: Array = []
	for c in at.get_children():
		if c is Button: got.append(c)
		got.append_array(buttons(c))
	return got


func push(at: Node, text: String) -> bool:
	for b: Button in buttons(at): if b.text.begins_with(text):
		b.pressed.emit()
		return true
	return false


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: to = a[0]
	if to != "":
		root.disable_3d = true
		RenderingServer.render_loop_enabled = false
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	m.menu.tank = "tiger"
	m.menu.films = 2
	m.menu.done = {}
	m.rehearsal = false
	root.add_child(m)
	while m._busy or m.hangar == null: await process_frame
	ok("кнопка «Кампания» есть", push(m.desk, "K  Кампания"))
	await wait(0.1)
	ok("бумаги на столе, ангар закрыт", m.page.visible and not m.desk.visible)
	await shot("brief_de")
	ok("можно взять другую сторону", push(m.page, "СССР") and m.page.side == "ru")
	await wait(0.1)
	await shot("brief_ru")
	await press(KEY_ESCAPE)
	ok("Esc: назад в ангар, а не в меню", not m.page.visible and m.desk.visible and not m.menu.visible)
	push(m.desk, "K  Кампания")
	push(m.page, "Германия")
	push(m.page, "В бой")
	await process_frame
	while m._busy or m.battle == null: await process_frame
	await wait(0.6)
	var b: Battle = m.battle
	var c: Chapter = m.chapter
	ok("наш танк на месте Кершера", b.own == b.made[c.men.kerscher] and b.own.id == "tiger" and b.own.position.z > 940.0)
	ok("задача сказана: %s" % m.hud.task, m.hud.task != "")
	ok("на поле %d, ждут %s" % [b.tanks.filter(func(t: Tank) -> bool: return not t.off).size(), b.coming], b.coming == [FEW, 0] and b.friends.size() == 5 and b.foes.size() == 15)
	ok("ждущих никто не видит и не заденет", not (b.made[c.men.fourth] as Tank).alive() and not b.over)
	await shot("start_de")
	b.bring(c.men.fourth)
	await wait(0.5)
	var late: Tank = b.made[c.men.fourth]
	ok("подошедший стоит на земле и едет: %.1f м/с" % late.speed, late.alive() and absf(late.position.y - b.world.ground.height(late.position.x, late.position.z)) < 0.5 and b.coming == [FEW - 1, 0])
	b.leave(b.made[c.men.z2])
	ok("ушедший не потерян", b.gone.size() == 1 and Battle.lost(b.foes) == 0 and not b.over)
	for t: Tank in b.foes: if t.alive(): t.vitals.destroy(false)
	await wait(4.0)
	ok("всех нет: «%s»" % m.hud.result, b.over and b.won and m.hud.result == "Село за тобой")
	await press(KEY_ENTER)
	await wait(0.1)
	ok("итог на экране, бой стоит, запомнено: %s" % m.menu.done, m.page.visible and paused and m.menu.done.malinava.de == "won")
	await shot("after_de")
	if a.size() > 1: return _bye()

	# the other side from that very page; the way out to the east is an end of its own
	push(m.page, "Сыграть за другую")
	push(m.page, "В бой")
	await process_frame
	while m._busy or m.battle == b or m.battle == null: await process_frame
	await wait(0.5)
	b = m.battle
	c = m.chapter
	ok("теперь мы на Т-34-85 к северо-востоку", b.own.id == "t34" and b.own.position.x > 500.0 and b.foes.size() == 6 and not paused)
	b.bots.clear()
	b.own.place(952.0, -500.0, PI * 0.5)
	await wait(0.4)
	ok("за краем поля: «%s»" % m.hud.result, b.over and b.won and c.end == "away")
	await press(KEY_ENTER)
	await wait(0.1)
	await shot("after_ru")
	push(m.page, "Ещё раз")
	await process_frame
	while m._busy or m.battle == b or m.battle == null: await process_frame
	await wait(0.4)
	b = m.battle
	ok("ещё раз: с начала", m.chapter.end == "" and m.chapter.time < 2.0 and b.own.position.x < 700.0)
	b.own.vitals.destroy(false)
	await wait(4.0)
	ok("свой танк потерян, остальные дерутся", b.done() and not b.over and m.hud.next.begins_with("Enter"))
	await press(KEY_ENTER)
	await wait(0.1)
	ok("итог: %s; прежняя удача не стёрта: %s" % [m.chapter.result().title, m.menu.done], m.chapter.end == "lost" and m.menu.done.malinava.ru == "away")
	await press(KEY_ESCAPE)
	await process_frame
	while m._busy or m.hangar == null: await process_frame
	ok("и в ангар", not m.page.visible and m.desk.visible and not paused)
	push(m.desk, "В бой")
	await process_frame
	while m._busy or m.battle == null: await process_frame
	ok("«В бой» из ангара — обычный бой", m.chapter == null and m.battle.foes.size() == m.menu.foes)
	_bye()


func _bye() -> void:
	print("мимо %d из %d" % [bad, n])
	quit(1 if bad else 0)
