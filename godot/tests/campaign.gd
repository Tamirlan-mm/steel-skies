extends SceneTree
## From the table to the papers of a side, into the day, to its end and back, as a player does it:
## with the pointer on the sheets and with the keys. Nothing of a round may stay behind.
## godot --headless --path godot --fixed-fps 60 --script res://tests/campaign.gd
## The papers without land and fight, and pictures of them: tests/papers.gd
var bad := 0
var n := 0
var m: Node
var t: TablePages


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


func click(at: Vector2) -> void:
	var o := InputEventMouseMotion.new()
	o.position = at
	o.global_position = at
	root.push_input(o, true)
	await process_frame
	for down: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.position = at
		e.global_position = at
		e.pressed = down
		root.push_input(e, true)
		await process_frame


## What stands on the sheet with these words, by the pointer or by the keys.
func take(s: Sheet, text: String, keys := false) -> bool:
	for c: Control in s.page.live():
		if not String(c.call("says")).to_lower().contains(text.to_lower()): continue
		if keys:
			c.grab_focus()
			await press(KEY_ENTER)
		else: await click(t.desk.on_screen(s, (c.position + c.size * Vector2(0.4, 0.5)) / Mark.U))
		return true
	return false


func at(scene: String) -> bool:
	for i in 300:
		if t.scene == scene and not m._busy: break
		await process_frame
	await wait(1.0)
	return t.scene == scene


func fight(other: Battle = null) -> void:
	await process_frame
	while m._busy or m.battle == null or m.battle == other: await process_frame
	await wait(0.6)


func _run() -> void:
	var kept := FileAccess.get_file_as_bytes(Menu.FILE)
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	m.menu.tank = "tiger"
	m.menu.whose = "de"
	m.menu.films = 2
	m.menu.done = {}
	m.menu.racks = {}
	m.rehearsal = false
	m.opens = "table"
	root.add_child(m)
	t = m.table
	root.size = Vector2i(1920, 1080)
	ok("игра открывается на столе, ангара нет", await at("front") and m.hangar == null and m.battle == null and t.side == "de")

	# there and back a few times, and what is left of it
	var had := []
	for i in 3:
		await take(t.main_, "Кампания", i == 1)
		await at("folders")
		await press(KEY_ESCAPE)
		await at("front")
		had.append([root.get_child_count(), t.get_child_count(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)])
	ok("к папкам и назад: ничего не остаётся %s" % [had], had[1] == had[2])
	var was := m.find_children("*", "", true, false)
	await take(t.main_, "Вместе по сети")
	await wait(0.6)
	ok("«Вместе по сети» никто не слушает: записка", t.top != null and t.scene == "front")
	await press(KEY_ESCAPE)
	await wait(0.6)
	var got := [0]
	var hear := func() -> void: got[0] += 1
	m.net.connect(hear)
	await take(t.main_, "Вместе по сети")
	await wait(0.4)
	ok("кто-то слушает: сигнал net, записки нет", got[0] == 1 and t.top == null)
	m.net.disconnect(hear)

	await take(t.main_, "Кампания")
	ok("две папки", await at("folders") and t.row.size() == 2)
	await click(t.desk.on_screen(t.row[1], Vector2(60, 100)))
	ok("взял советскую: распоряжение на советском столе", await at("order") and t.side == "ru" and m.menu.whose == "ru")
	await press(KEY_ESCAPE)
	ok("Esc: назад к папкам, а не в меню", await at("folders") and not m.menu.visible)
	await press(KEY_LEFT)
	await press(KEY_LEFT)
	await press(KEY_ENTER)
	ok("немецкая папка с клавиш", await at("order") and t.side == "de")
	await take(t.main_, "В БОЙ")
	await fight()
	var b: Battle = m.battle
	var c: Chapter = m.chapter
	ok("стол убран, бой идёт", t.scene == "" and not t.visible and not paused and not root.disable_3d)
	ok("наш танк на месте Кершера", b.own == b.made[c.men.kerscher] and b.own.id == "tiger" and b.own.position.z > 940.0)
	ok("задача сказана: %s" % m.hud.task, m.hud.task != "")
	ok("на поле %d, ждут %s" % [b.tanks.filter(func(q: Tank) -> bool: return not q.off).size(), b.coming], b.coming == [4, 0] and b.friends.size() == 5 and b.foes.size() == 15)
	ok("ждущих никто не видит и не заденет", not (b.made[c.men.fourth] as Tank).alive() and not b.over)
	b.bring(c.men.fourth)
	await wait(0.5)
	var late: Tank = b.made[c.men.fourth]
	ok("подошедший стоит на земле и едет: %.1f м/с" % late.speed, late.alive() and absf(late.position.y - b.world.ground.height(late.position.x, late.position.z)) < 0.5 and b.coming == [3, 0])
	b.leave(b.made[c.men.z2])
	ok("ушедший не потерян", b.gone.size() == 1 and Battle.lost(b.foes) == 0 and not b.over)
	for q: Tank in b.foes: if q.alive(): q.vitals.destroy(false)
	await wait(4.0)
	ok("всех нет: «%s»" % m.hud.result, b.over and b.won and m.hud.result == "Село за тобой")
	await press(KEY_ENTER)
	ok("донесение на столе, бой стоит, запомнено: %s" % m.menu.done, await at("report") and paused and m.menu.done.malinava.de == "won")

	# the other side from that very sheet; the way out to the east is an end of its own
	await take(t.main_, "за другую сторону")
	ok("приказ другой стороны", await at("order") and t.side == "ru")
	await take(t.main_, "В БОЙ", true)
	await fight(b)
	b = m.battle
	c = m.chapter
	ok("теперь мы на Т-34-85 к северо-востоку", b.own.id == "t34" and b.own.position.x > 500.0 and b.foes.size() == 6 and not paused)
	b.bots.clear()
	b.own.place(952.0, -500.0, PI * 0.5)
	await wait(0.4)
	ok("за краем поля: «%s»" % m.hud.result, b.over and b.won and c.end == "away")
	await press(KEY_ENTER)
	await at("report")
	await take(t.main_, "ЕЩ")
	await fight(b)
	b = m.battle
	ok("ещё раз: с начала", m.chapter.end == "" and m.chapter.time < 2.0 and b.own.position.x < 700.0)
	b.own.vitals.destroy(false)
	await wait(4.0)
	ok("свой танк потерян, остальные дерутся", b.done() and not b.over and m.hud.next.begins_with("Enter"))
	await press(KEY_ENTER)
	await at("report")
	ok("итог: %s; прежняя удача не стёрта: %s" % [m.chapter.result().title, m.menu.done], m.chapter.end == "lost" and m.menu.done.malinava.ru == "away")
	await take(t.main_, "к столу")
	ok("и к столу: боя больше нет", await at("front") and m.battle == null and m.world == null and not paused and not is_instance_valid(b))
	for q: Node in m.find_children("*", "", true, false): if not q in was: print("       новый узел: ", m.get_path_to(q), " ", q.get_class(), " ", q.get_script().resource_path if q.get_script() else "")
	var now := [root.get_child_count(), t.get_child_count(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)]
	ok("после трёх боёв узлов столько же: было %s, стало %s" % [had[-1], now], now == had[-1])

	# a fight by itself, to the pause, back to the table, and to the hangar
	await take(t.main_, "Свободный бой")
	await wait(1.0)
	m.menu.choose_foes(2)
	await take(t.top, "В БОЙ")
	await fight()
	ok("свободный бой: двое против нас", m.chapter == null and m.battle.foes.size() == 2 and t.scene == "")
	await press(KEY_ESCAPE)
	ok("Esc: пауза листом поверх боя", paused and m.menu.visible and m.menu.page != null)
	m.menu.lines.table.grab_focus()
	await press(KEY_ENTER)
	ok("к столу из паузы", await at("front") and m.battle == null and not m.menu.visible and not paused)
	await take(t.main_, "Осмотр танка")
	while m._busy or m.hangar == null: await process_frame
	await wait(0.6)
	ok("осмотр танка: ангар, стол убран", t.scene == "" and m.desk.visible and not root.disable_3d)
	m.desk.campaign.emit()
	ok("кампания из ангара: папки поверх него", await at("folders") and m.hangar != null and not m.desk.visible)
	await press(KEY_ESCAPE)
	await wait(0.6)
	ok("Esc: снова ангар, а не меню", t.scene == "" and m.desk.visible and not m.menu.visible and m.hangar != null)
	m.desk.fight.emit()
	await fight()
	ok("«В бой» из ангара — обычный бой", m.chapter == null and m.battle.foes.size() == m.menu.foes)
	if kept.is_empty(): DirAccess.remove_absolute(ProjectSettings.globalize_path(Menu.FILE))
	else: FileAccess.open(Menu.FILE, FileAccess.WRITE).store_buffer(kept)
	print("мимо %d из %d" % [bad, n])
	quit(1 if bad else 0)
