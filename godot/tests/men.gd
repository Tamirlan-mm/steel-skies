extends SceneTree
## Who may be played and who not, whose lid is whose, and the wheel in the hatch: by the keys, in
## a fight without enemies' shots. godot --headless --path godot --fixed-fps 30 --script res://tests/men.gd -- [t34]
var bad := 0
var n := 0
var m: Node
var said: Array = []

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

func wheel(up: bool, notches: int) -> void:
	for i in notches:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_WHEEL_UP if up else MOUSE_BUTTON_WHEEL_DOWN
		e.pressed = true
		Input.parse_input_event(e)
		await process_frame
	await wait(30)

func wait(frames: int) -> void: for i in frames: await process_frame

func until(what: Callable, frames: int) -> void:
	var since := Time.get_ticks_msec()
	var i := 0
	while i < frames or Time.get_ticks_msec() - since < 60000:       # files are read by the clock on the wall, not by frames
		if what.call(): return
		i += 1
		await process_frame

func last() -> String: return "" if said.is_empty() else said[-1]

func _run() -> void:
	await process_frame
	var id := "t34" if "t34" in OS.get_cmdline_user_args() else "tiger"
	m = load("res://main.tscn").instantiate()
	m.menu.tank = id
	m.opens = "hangar"
	root.add_child(m)
	await until(func() -> bool: return m.hangar != null and not m._busy, 6000)
	await _hangar(id)
	await key(KEY_ENTER)
	await until(func() -> bool: return m.battle != null and not m._busy, 500)
	var b: Battle = m.battle
	var p := b.player
	var v := b.own.vitals
	var h := b.own.hatches
	b.bots.clear()
	b.said.connect(func(t: String, _tone: String) -> void: said.append(t))
	await wait(40)

	# the wheel: the commander stands in his hatch
	var y := func() -> float: return (b.own_view.frames.turret as Node3D).global_transform.affine_inverse().basis.y.length() * ((b.own_view.frames.turret as Node3D).to_local(p.cam.global_position).y)
	var mean: float = y.call()
	ok("командир высунут, глаз на %.2f м над погоном" % mean, p.head_out())
	await wheel(true, 3)
	ok("колесо вверх на 3: выше на %.2f" % (y.call() - mean), y.call() - mean > 0.10 and y.call() - mean < 0.20)
	await wheel(true, 9)
	ok("выше упора не идёт: +%.2f" % (y.call() - mean), y.call() - mean < Climb.MORE + 0.03)
	await wheel(false, 13)
	ok("колесо вниз: глаза у края люка, +%.2f" % (y.call() - mean), p.inside() or y.call() < mean - 0.2)
	await wheel(false, 14)
	ok("до конца вниз: сидит, люк открыт", p.inside() and not p.up and p.way == 0.0 and h.k.cupola_lid == 1.0)
	await wheel(true, 5)
	ok("вверх на 5: глаз у края (%.2f из %.2f), высунут: %s" % [p.way, p.climb.rim, h.out.get("commander", false)], p.up and p.way > 0.15 and p.way < 0.35 and h.out.get("commander", false) == (p.rise[0] > p.climb.rim))
	await key(KEY_O, 40)
	await key(KEY_O, 45)
	ok("O и O: снова во весь рост, %.2f" % y.call(), absf(y.call() - mean) < 0.03 and p.head_out())
	await key(KEY_O, 45)
	ok("O: сел, люк закрыт", p.inside() and h.k.cupola_lid == 0.0)
	await wheel(true, 4)
	ok("колесо при закрытом люке: «%s»" % last(), p.way == 0.0 and h.want.cupola_lid == 0.0 and "Люк закрыт" in last())

	# whose lid
	var others := func(own: String) -> bool: return h.want.keys().all(func(l: String) -> bool: return l == own or h.want[l] < 0.5)
	for i in 5:
		await key(KEY_1 + i)
		await key(KEY_L, 30)
		var own: String = h.of.get(Player.ROLES[i], "")
		if own == "": ok("%s, L: «%s»" % [Player.ROLES[i], last()], others.call("") and "Своего люка" in last())
		else:
			ok("%s, L: открыт только его люк" % Player.ROLES[i], h.want[own] > 0.5 and others.call(own))
			await key(KEY_L, 30)
			ok("   L ещё раз: закрыт", h.want[own] < 0.5)

	# the dead: the loader falls while the player lays the gun
	await key(KEY_2)
	v.kill_man("loader")
	await wait(3)
	await key(KEY_3)
	ok("заряжающий убит, 3: «%s»" % last(), p.seat == Player.Seat.GUNNER and "убит" in last())
	ok("экипаж ждёт слова игрока", v.swaps.is_empty())
	await key(KEY_C)
	ok("C: мимо мёртвого, к %s" % Player.ROLES[p.seat], p.seat == Player.Seat.DRIVER)
	await key(KEY_1)
	await key(KEY_3)
	await key(KEY_3)
	ok("3 дважды: командир пошёл на место заряжающего, темно", not v.swaps.is_empty() and v.swaps[0].from == "commander" and not p.able())
	await wait(40)
	ok("в пути темно (%.2f), рук нет" % p.dark(), p.dark() > 0.95 and not p.works())
	await key(KEY_2)
	ok("в пути не пересесть: «%s»" % last(), p.seat == Player.Seat.COMMANDER)
	await until(func() -> bool: return p.seat == Player.Seat.LOADER, 400)
	await wait(40)
	ok("дошёл: он заряжающий, руки его, светло", p.seat == Player.Seat.LOADER and p.able() and p.works() and p.dark() == 0.0 and v.crew.loader > 0.0 and v.crew.commander == 0.0)
	ok("место командира пустое, не «убит»", v.gone.get("commander", "") == "left" and not v.gone.has("loader"))
	await key(KEY_1)
	ok("1: «%s»" % last(), p.seat == Player.Seat.LOADER)

	# he himself falls
	v.crew.gunner = 1.0
	v.kill_man("loader")
	await process_frame
	p.night = 5.0        # whatever the profile says
	b._doubt = 0.0      # three are left, and they would leave the tank now (tests/death.gd): here they stay
	await wait(48)
	ok("убит сам: темно (%.2f), клавиши молчат" % p.dark(), p.dark() > 0.95 and not p.able())
	await key(KEY_4)
	ok("   и не пересесть", p.seat == Player.Seat.LOADER)
	await wait(140)
	ok("очнулся за %s, светло" % Player.ROLES[p.seat], p.seat == Player.Seat.GUNNER and p.able() and p.dark() < 0.05)
	await wait(300)
	ok("дальше экипаж пересел сам, наводчика не тронул: %s" % str(v.swaps.map(func(s: Dictionary) -> String: return s.from + "→" + s.to)), v.staffed("gunner") and p.seat == Player.Seat.GUNNER)
	b.own.orders.fire = false
	printerr("мимо: %d из %d" % [bad, n])
	quit(1 if bad else 0)


func _hangar(id: String) -> void:
	var g: Hangar = m.hangar
	var h := g.tank.hatches
	await key(KEY_L, 40)
	ok("ангар, снаружи L: открыты все", h.k.values().min() == 1.0)
	await key(KEY_L, 40)
	ok("ещё раз L: закрыты все", h.k.values().max() == 0.0)
	for i in 5:
		await key(KEY_1 + i)
		await key(KEY_L, 40)
		var own: String = h.of.get(Player.ROLES[i], "")
		var open_: Array = h.k.keys().filter(func(l: String) -> bool: return h.k[l] > 0.5)
		ok("ангар, место %d, L: %s, кнопка «%s»" % [i + 1, open_, m.desk._lids.text], open_ == ([] if own == "" else [own]))
		if own == "": continue
		var from: float = g.cam.global_position.y
		await wheel(true, 12)
		ok("   колесо вверх: глаз выше на %.2f" % (g.cam.global_position.y - from), g.cam.global_position.y - from > (0.05 if id == "t34" and i == 3 else 0.3))
		await wheel(false, 14)
		ok("   колесо вниз: сел", not g.up and g.way_out == 0.0 and not g.head_out())
		await key(KEY_L, 40)
	await key(KEY_0)
