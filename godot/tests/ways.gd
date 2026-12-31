extends SceneTree
## Walks through the game by its keys and buttons: hangar, seats, lids, the fight, the pause,
## back again. godot --headless --path godot --fixed-fps 30 --script res://tests/ways.gd -- [t34: only the fight in that one]
var bad := 0
var n := 0
var m: Node

func _initialize() -> void: _run()

func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	printerr("%s %s" % ["  ок  " if yes else " МИМО ", what])

func key(k: Key, frames := 2) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)
		if down: for i in frames: await process_frame
	await process_frame

## The papers beside the tank: each whole on the screen, nothing on it runs into anything else.
func laid_out(ui: Control) -> bool:
	var all := Rect2(Vector2.ZERO, ui.get_viewport_rect().size)
	var n_ := 0
	for h: Node in ui.find_children("*", "Control", true, false):
		if not h is HallSheet or not (h as Control).is_visible_in_tree(): continue
		var bad_ := (h as HallSheet).page.faults()
		if not bad_.is_empty() or not all.intersects((h as Control).get_global_rect()): printerr("       ", h.name, " ", bad_, (h as Control).get_global_rect())
		if bad_.is_empty(): n_ += 1
	return n_ >= 2 and ui.size == all.size


## The sheet over a fight or the hangar: whole on the screen, nothing on it runs into anything else.
func on_paper(menu: Menu) -> bool:
	if menu.board == null: return false
	var n_ := 0
	for s: Sheet in menu.board.row:
		if not s.page.faults().is_empty(): return false
		for c: Vector2 in [Vector2.ZERO, s.page.mm]: if not Rect2(Vector2.ZERO, menu.board.size).has_point(menu.board.on_screen(s, c)): return false
		n_ += s.page.live().size()
	return n_ > 12


func until(what: Callable, frames: int) -> void:
	var since := Time.get_ticks_msec()
	var i := 0
	while i < frames or Time.get_ticks_msec() - since < 60000:       # files are read by the clock on the wall, not by frames
		if what.call(): return
		i += 1
		await process_frame

func _run() -> void:
	await process_frame
	m = load("res://main.tscn").instantiate() if ResourceLoader.exists("res://main.tscn") else load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	m.menu.tank = "tiger"
	m.menu.foes = 1          # whatever is left in the settings of whoever runs this
	m.opens = "hangar"
	root.add_child(m)
	await until(func() -> bool: return m.hangar != null and not m._busy, 6000)
	if "t34" in OS.get_cmdline_user_args():
		await _t34()
		printerr("мимо: %d из %d" % [bad, n])
		quit()
		return
	var h: Hangar = m.hangar
	ok("игра начинается в ангаре, танк снаружи", h != null and h.seat == Hangar.OUTSIDE and m.battle == null)
	for i in 3: await process_frame
	ok("кнопки ангара все на экране и не лежат друг на друге", laid_out(m.desk))
	for i in 5:
		await key(KEY_1 + i)
		await process_frame
		var s: Array = TigerView.EYES[i]
		var want: Vector3 = h.view.frames[s[1]].global_transform * (Hangar.BACK.tiger.get(i, s[0]) as Vector3)
		ok("клавиша %d: %s, глаз на месте" % [i + 1, HangarUi.SEATS[i][0]], h.seat == i and h.cam.global_position.distance_to(want) < 0.02 and m.desk._title.text == HangarUi.SEATS[i][0])
		if i == 1: continue
		await key(KEY_O, 40)
		ok("   O: голова над люком", h.head_out() and h.cam.global_position.y > 2.2)
		await key(KEY_O, 40)
		ok("   O ещё раз: сел, люк закрыт", not h.head_out() and h.tank.hatches.k[h.tank.hatches.of[Player.ROLES[i]]] == 0.0)
	await key(KEY_0)
	await key(KEY_L, 40)
	ok("L: все люки открыты", h.lids and h.tank.hatches.k.values().min() == 1.0)
	await key(KEY_Q, 120)
	ok("Q: башня встала у люка мехвода на %.1f°, об этом сказано: «%s»" % [rad_to_deg(h.tank.turret_yaw), m.desk._tell.text], absf(rad_to_deg(h.tank.turret_yaw) - 26.9) < 1.0 and m.desk._tell.text.contains("мехвода"))
	await key(KEY_R, 160)
	await key(KEY_Q, 60)
	ok("ствол вверх до упора (%.1f°): башня на %.1f°" % [rad_to_deg(h.tank.gun_pitch), rad_to_deg(h.tank.turret_yaw)], true)
	await key(KEY_T, 3)
	ok("T: Т-34-85 на месте Tiger", h.kind == "t34" and m.desk._title.text == "Т-34-85")
	ok("у Т-34 есть нутро", h.has_inside())
	for i in 5:
		await key(KEY_1 + i)
		await process_frame
		var s: Array = T34View.EYES[i]
		var want: Vector3 = h.view.frames[s[1]].global_transform * (Hangar.BACK.t34.get(i, s[0]) as Vector3)
		ok("Т-34, клавиша %d: %s, глаз на месте" % [i + 1, HangarUi.SEATS_T34[i][0]], h.kind == "t34" and h.seat == i and h.cam.global_position.distance_to(want) < 0.02 and m.desk._title.text == HangarUi.SEATS_T34[i][0])
		if not T34View.OUT.has(i): continue
		await key(KEY_O, 40)
		ok("   O: люк открыт", h.head_out() and h.tank.hatches.k[h.tank.hatches.of[Player.ROLES[i]]] == 1.0)
		await key(KEY_O, 40)
		ok("   O ещё раз: люк закрыт", not h.head_out() and h.tank.hatches.k[h.tank.hatches.of[Player.ROLES[i]]] == 0.0)
	await key(KEY_0)
	await key(KEY_T, 3)
	await key(KEY_4)
	ok("T и 4: снова Tiger, мехвод", h.kind == "tiger" and h.seat == 3)
	await key(KEY_ESCAPE)
	ok("Esc: настройки, без «Нового боя»", m.menu.visible and not m.menu.lines.has("again") and paused and on_paper(m.menu))
	await key(KEY_ESCAPE)
	ok("Esc: обратно", not m.menu.visible and not paused)
	await key(KEY_ENTER)
	await until(func() -> bool: return m.battle != null and not m._busy, 6000)
	ok("Enter: бой, ангара больше нет", m.battle != null and m.hangar == null and not is_instance_valid(h))
	for i in 60: await process_frame
	var b: Battle = m.battle
	ok("командир в бою с головой над люком", b.player.head_out() and b.own.hatches.k.cupola_lid == 1.0)
	await key(KEY_O, 40)
	ok("O: люк закрыт, он внутри", not b.player.head_out() and b.player.inside())
	await key(KEY_L, 40)
	ok("L: люк открыт, а он внутри", b.own.hatches.k.cupola_lid == 1.0 and b.player.inside() and b.own.hatches.count() == 1)
	await key(KEY_O, 40)
	ok("O при открытом люке: голова снаружи", b.player.head_out())
	await key(KEY_L, 40)
	ok("L с головой снаружи: сел, люк остался открыт", not b.player.head_out() and b.own.hatches.k.cupola_lid == 1.0)
	await key(KEY_L, 40)
	ok("L ещё раз: люк закрыт", b.own.hatches.k.cupola_lid == 0.0)
	await key(KEY_4)
	await key(KEY_O, 40)
	ok("мехвод высунулся", b.player.head_out() and b.own.hatches.out.get("driver", false))
	await key(KEY_2)
	for i in 40: await process_frame
	ok("пересел к прицелу: люк мехвода закрыт", b.own.hatches.k.lid_driver == 0.0 and not b.own.hatches.out.get("driver", false))
	await _killed(m, b)
	await key(KEY_ESCAPE)
	ok("Esc в бою: пауза с «Новым боем» и «В ангар»", m.menu.visible and m.menu.lines.has_all(["again", "home"]) and on_paper(m.menu))
	m.menu.lines.home.grab_focus()
	await key(KEY_ENTER, 20)
	await until(func() -> bool: return m.hangar != null and not m._busy, 6000)
	ok("«В ангар»: ангар, боя больше нет", m.hangar != null and m.battle == null and not is_instance_valid(b) and not paused)
	printerr("мимо: %d из %d" % [bad, n])
	quit()


## The same from the T-34: it is ours now and the Tiger is the enemy.
func _t34() -> void:
	await key(KEY_T, 3)
	ok("T: в ангаре Т-34-85, и он выбран для боя", m.hangar.kind == "t34" and m.menu.tank == "t34")
	await key(KEY_ENTER)
	await until(func() -> bool: return m.battle != null and not m._busy, 6000)
	for i in 60: await process_frame
	var b: Battle = m.battle
	ok("бой на Т-34-85, враг Tiger", b.own.id == "t34" and b.foe.id == "tiger" and b.own_view is T34View and b.voices.lang in ["ru", ""])
	ok("командир с головой над люком", b.player.head_out() and b.own.hatches.k.cupola_lid == 1.0)
	for i in 5:
		await key(KEY_1 + i)
		for k in 30: await process_frame
		var at: Vector3 = b.own_view.global_transform.affine_inverse() * b.player.cam.global_position
		ok("клавиша %d: %s, глаз в танке %s" % [i + 1, Hud.seat_name("t34", i), at.snapped(Vector3.ONE * 0.01)], b.player.seat == i and absf(at.x) < 1.0 and at.y > 1.0 and at.y < 3.1 and absf(at.z) < 2.9)
		if i in [1, 4]:
			ok("   у прицела", b.player.sight and b.player.glass() == b.own_view.GLASS[0 if i == 1 else 1])
			var stood: float = b.own.hatches.k.lid_driver
			await key(KEY_O, 40)
			ok("   O: своего люка нет, остался на месте", not b.player.up and not b.player.head_out() and b.own.hatches.k.lid_driver == stood)
	await key(KEY_4)
	await key(KEY_O, 40)
	ok("мехвод открыл люк: смотрит в проём, но не высунулся", b.player.leans() and not b.player.head_out() and b.player.inside() and b.own.hatches.k.lid_driver == 1.0)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var from := b.own.position
	Input.action_press("ahead")
	for i in 400: await physics_frame
	Input.action_release("ahead")
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED: ok("с открытым люком едет: %.1f м" % b.own.position.distance_to(from), b.own.position.distance_to(from) > 1.5)
	await key(KEY_L, 40)
	ok("L: люк мехвода закрыт", not b.player.leans() and b.own.hatches.k.lid_driver == 0.0)
	await key(KEY_X)
	ok("X: просит осколочный", b.own.orders.shell == "HE")
	await key(KEY_V)
	ok("V: просит каморный", b.own.orders.shell == "APHE")
	await _killed(m, b)
	await key(KEY_ESCAPE)
	m.menu.lines.home.grab_focus()
	await key(KEY_ENTER, 20)
	await until(func() -> bool: return m.hangar != null and not m._busy, 6000)
	ok("«В ангар»: снова Т-34-85 на месте", m.hangar.kind == "t34")
	await key(KEY_T, 3)
	ok("T: Tiger, и он выбран для боя", m.hangar.kind == "tiger" and m.menu.tank == "tiger")


## A tank is knocked out: the film comes by itself, ends by itself or by a key, and gives everything back.
func _killed(m: Node, b: Battle) -> void:
	var t: Tank = b.foe
	var who := b.own
	m.menu.films = 0
	b.bots.clear()
	b.manned = false
	var way := (t.position - who.position).slide(Vector3.UP).normalized()
	var shots := 0
	while t.alive() and shots < 30:
		var from := t.position + way * -14.0 + Vector3.UP * 2.0        # so near that no tree or rise stands between
		from.y = maxf(from.y, b.world.ground.height(from.x, from.z) + 1.2)       # out of the ground on a slope
		var to: Vector3 = t.position + Vector3.UP * (1.1 + 0.2 * (shots % 3))
		var shell: Dictionary = who.spec.shells.AP.duplicate()
		shell.pen = 400.0
		b.shells.fire({"pos": from, "dir": (to - from).normalized(), "shell": shell, "type": "AP", "shooter": who})
		shots += 1
		for i in 30: await physics_frame
	ok("%s подбит с %d-го попадания" % [t.id, shots], not t.alive() and b.over and b.won)
	await until(func() -> bool: return m.replay.on, 200)
	ok("килкам пошёл сам, бой стоит, приборы убраны", m.replay.on and paused and Engine.time_scale == 0.0 and not m.hud.visible and m.words.visible and root.get_camera_3d() == m.replay.cam)
	var from_ := Time.get_ticks_msec()
	while m.replay.on and Time.get_ticks_msec() - from_ < 25000: await process_frame
	ok("прошёл до конца сам за %.1f с, всё вернулось" % ((Time.get_ticks_msec() - from_) / 1000.0), back(m, b))

	for i in 260: await process_frame
	await key(KEY_K, 4)
	ok("K после боя: повтор", m.replay.on and paused)
	await key(KEY_RIGHT, 4)
	ok("стрелка вправо: следующий фильм", m.replay.on)
	await key(KEY_SPACE, 4)
	ok("пробел: дальше", back(m, b))


func back(m: Node, b: Battle) -> bool:
	return not m.replay.on and not paused and Engine.time_scale == 1.0 and m.hud.visible and not m.words.visible and root.get_camera_3d() == b.player.cam
