extends Node
## The commander's table first; from there into a fight, to the hangar, and back.

var world: World
var land: GDScript = World  ## some tests stand on less
var battle: Battle
var hud: Hud
var hangar: Hangar
var desk: HangarUi
var menu := Menu.new()
var glass := CanvasLayer.new()
var replay := Replay.new()
var words: Reel
var wing := Fly.new()       ## the free camera of a pause
var wing_cam := Camera3D.new()
var air: AirHint
var gramophone := Gramophone.new()
var chapter: Chapter        ## the day of the campaign that is being fought; null: a fight by itself
var table: TablePages       ## the papers: what lies there and what is chosen on them
var flow := 0               ## how time goes under it: 0 stands, 1 ten times slower, 2 as ever
var rehearsal := true       ## the tests can leave it out
var _busy := false
var straight := false       ## past the table and the hangar into the fight, for the pictures
var opens := ""             ## where it opens: "table" or "hangar"; nothing: the game at the table, a test beside the tank
var net := Online.new()     ## playing with others; net.room is null while he plays alone
var lobby: Lobby            ## what there is to see and to do of that before the fight
var box: BlackBox           ## what he did last, for the day the video driver falls over
var measuring := OS.get_cmdline_user_args().has("--bench")


## The packs lie in data beside the program, or in data of a folder beside its own
## (two archives unpacked each to a place of its own).
func _init() -> void:
	Sound.homes = Packs.homes()
	Packs.mount(Sound.homes)


## The way to the video card is chosen before the first picture: the game starts itself anew with the other one.
func _drive() -> bool:
	if OS.get_name() != "Windows" or DisplayServer.get_name() == "headless" or OS.has_feature("editor"): return false
	var want: String = ["vulkan", "d3d12"][menu.driver]
	if RenderingServer.get_current_rendering_driver_name() == want or OS.get_cmdline_user_args().size() > 0: return false
	OS.set_restart_on_exit(true, ["--rendering-driver", want])
	get_tree().quit()
	return true


func _ready() -> void:
	if not "--rendering-driver" in OS.get_cmdline_args() and _drive(): return
	var lack := ["res://assets/places/malinava/ground_a.png", "res://assets/tiger/hull.glb", "res://assets/tiger/bay.glb"].filter(func(f: String) -> bool: return not ResourceLoader.exists(f))
	if not FileAccess.file_exists("res://assets/extra/puff_a.bin"): lack.append("extra")
	if not lack.is_empty():
		OS.alert(Tongue.say("Не нахожу модели или карту.\nРаспакуй оба архива целиком, лучше в одну папку, и запусти игру снова."), "Tiger 131")
		get_tree().quit()
		return
	Player.bind()
	process_mode = Node.PROCESS_MODE_ALWAYS
	if DisplayServer.get_name() != "headless" or OS.get_cmdline_user_args().has("--box"):
		box = BlackBox.new().setup(self)
		add_child(box)
	add_child(glass)
	add_child(gramophone)
	glass.add_child(menu)
	menu.go_on.connect(pause.bind(false))
	menu.again.connect(begin)
	menu.home.connect(func() -> void:
		if net.room == null: enter()
		elif net.hosting(): net.home()              # nobody can fight on without him
		else:
			net.leave()
			front())
	menu.table.connect(front)
	menu.changed.connect(settle)
	menu.free.connect(fly.bind(true))
	menu.other.connect(_drive)
	add_child(wing)
	wing_cam.near = 0.02
	wing_cam.far = 7000.0
	wing_cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(wing_cam)
	air = AirHint.new().setup(wing, [["W A S D", "лететь, куда смотришь"], ["мышь", "смотреть"], ["Пробел, Ctrl", "вверх, вниз"], ["Shift", "быстрее"], ["колесо", ""], ["правая кнопка", "приблизить"],
		["T", "время: стоит, медленно, как обычно"], ["P", "назад на своё место, бой продолжится"], ["Esc", "меню"]])
	air.visible = false
	glass.add_child(air)
	table = TablePages.new().setup(menu)
	glass.add_child(table)
	glass.move_child(menu, -1)
	table.went.connect(_went)
	table.go.connect(func(which: String, side: String) -> void:
		chapter = Chapter.new().setup(which, side)
		begin())
	table.home.connect(func() -> void:
		if hangar: papers(false)
		else: front())
	add_child(replay)
	replay.visible = false
	replay.done.connect(_reel_ends)
	words = Reel.new().setup(replay)
	words.visible = false
	glass.add_child(words)
	add_child(net)
	net.wanted.connect(func(r: Roster) -> void:
		while _busy: await get_tree().process_frame
		if net.wish == r: begin(r))
	net.go.connect(_goes)
	net.back.connect(func() -> void: if battle != null and not _busy: together())
	net.changed.connect(func() -> void: if net.battle != null and table.scene == "wait" and not _busy: table.waits(net.waits()))
	net.closed.connect(func(_why: String) -> void: if battle != null and not _busy: together())
	lobby = Lobby.new().setup(net, menu.nick)
	lobby.named.connect(func(s: String) -> void: menu.put("nick", s))
	for a in OS.get_cmdline_user_args(): if a.begins_with("--drill="): add_child(Drill.new().setup(self, a.trim_prefix("--drill=")))
	if opens == "": opens = "table" if get_tree().get_script() == null and not Array(OS.get_cmdline_user_args()).any(func(q: String) -> bool: return q.begins_with("--drill=")) else "hangar"
	settle()
	if measuring or straight: begin()
	elif opens == "table": front()
	else: enter()


## Everything stands still for the papers that come next.
func _stop() -> void:
	_busy = true
	if wing.on: _land()
	if replay.on: _reel_ends()
	menu.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Clear away what was there; the papers lie over it by now.
func _clear() -> void:
	for o: Node in [battle, hud, world, desk, hangar]: if o: o.queue_free()
	battle = null
	World.stand([])
	hud = null
	world = null
	desk = null
	hangar = null
	get_tree().paused = false
	for i in 2: await get_tree().process_frame


## The records of the side whose papers lie on the table.
func _records() -> void: gramophone.play(menu.table_side())


## The table with the first page.
func front() -> void:
	if _busy: return
	_stop()
	chapter = null
	_records()
	await table.front()
	await _clear()
	settle()
	_busy = false
	if box and box.fell:
		box.fell = false
		table.tell("В прошлый раз игра вылетела. Если повторится: Настройки → «Настроить картинку» → DirectX 12." if Menu.can_drive() else "В прошлый раз игра вылетела.")


## What was chosen on the table.
func _went(what: String) -> void:
	match what:
		"fight":
			chapter = null
			begin()
		"hangar": enter()
		"quit": get_tree().quit()
		"net": together()
		"leave":                    # the others are not waited for any longer
			while _busy: await get_tree().process_frame
			if net.room == null or table.scene != "wait": return
			lobby.leave()
			together()


## The papers of those who play together: the door, or the room he is in.
func together() -> void:
	while _busy: await get_tree().process_frame
	if table.scene in ["door", "room"]: return
	_stop()
	chapter = null
	_records()
	await table.together(lobby)
	await _clear()
	settle()
	_busy = false


func enter() -> void:
	if _busy: return
	_stop()
	_records()
	await table.wait(menu.tank, "TIGER 131" if menu.tank == "tiger" else "Т-34-85", ["Осмотр танка"], "Открываю ангар")
	await _clear()
	var steps := Steps.new(self)
	Gfx.screen(get_viewport(), menu)
	await steps.fetch([menu.tank, "extra"], 0.0, 0.8)
	await steps.at(0.8, 3)
	hangar = Hangar.new()
	hangar.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(hangar)
	hangar.racks = menu.racks
	hangar.setup(menu.tank)
	desk = HangarUi.new().setup(hangar)
	desk.process_mode = Node.PROCESS_MODE_PAUSABLE
	glass.add_child(desk)
	desk.fight.connect(func() -> void:
		chapter = null
		begin())
	desk.shown.connect(func(k: String) -> void:
		menu.choose_tank(k)
		_records())
	desk.stowed.connect(func(k: String, plan: Dictionary) -> void:
		if plan.is_empty(): menu.racks.erase(k)
		else: menu.racks[k] = plan
		menu.save())
	desk.menu.connect(pause.bind(true))
	desk.campaign.connect(papers.bind(true))
	desk.foes_chosen.connect(func(n: int) -> void: menu.choose_foes(n))
	if desk.has_signal("desk"): desk.connect("desk", front)
	steps.done()
	table.got(1.0, 6)
	glass.move_child(table, -1)
	glass.move_child(menu, -1)
	table.put_away()
	settle()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_busy = false
	if box and box.fell:
		box.fell = false
		hangar.say("В прошлый раз игра вылетела. Если повторится: Esc → «Настроить картинку» → DirectX 12")


## The papers of the campaign, asked for beside the tank: which day, which side.
func papers(on: bool) -> void:
	if _busy or hangar == null: return
	if on:
		desk.fly(false)
		table.folders(true)
	else:
		menu.choose_tank(hangar.kind)      # a folder of the other side may have been open: "В бой" here is for the tank that stands here
		table.put_away()
	desk.visible = not on


## The day is over: his fight beside the real one.
func tell_how_it_was() -> void:
	if not battle.over: battle.finish(false)      # his tank is lost; whatever the others still do
	chapter.result()
	var ends: Dictionary = chapter.mine().ends
	var before: String = (menu.done.get(table.chapter, {}) as Dictionary).get(chapter.side, "")
	var fine: bool = ends[chapter.end].get("won", false)
	menu.result(table.chapter, chapter.side, chapter.end, (ends.get(before, {}) as Dictionary).get("won", false), fine, battle.change.earned(fine))
	glass.move_child(table, -1)
	glass.move_child(menu, -1)
	hud.visible = false
	get_tree().paused = true
	gramophone.play(chapter.side)
	table.report(chapter, battle)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Every seat and every kind of smoke and fire is drawn once behind the folder. Without it the
## first shot of a fight stopped the picture for more than a second.
func _rehearse(steps: Steps) -> void:
	await steps.at(0.86, 5)
	table.let_through()
	hud.visible = false
	var p := battle.player
	var first := p.seat
	battle.indoor.rehearse = true
	p.chart.rehearse = true
	for s: Player.Seat in [Player.Seat.GUNNER, Player.Seat.LOADER, Player.Seat.DRIVER, Player.Seat.RADIO, first]:
		p.take(s)
		for i in 3: await get_tree().process_frame
		await steps.at(0.87 + 0.02 * int(s), 5)
	battle.indoor.rehearse = false
	p.chart.rehearse = false
	p.chart.put_down(true)
	battle.havoc.rehearse(p.cam)
	await battle.effects.rehearse(p.cam)
	hud.visible = true


## The tanks one after another, and those in them.
func _build(steps: Steps, seed_n: int, r: Roster) -> void:
	var all := battle.parts(world, seed_n, r)
	for i in all.size():
		await steps.at(0.68 + 0.18 * i / all.size(), 3 if i <= r.tanks.size() else 4)
		var t := Time.get_ticks_msec()
		all[i].call()
		if OS.has_environment("WITH_TEST"): print("     part %d of the fight: %d ms" % [i, Time.get_ticks_msec() - t])
		if i > 0 and i <= r.tanks.size(): await steps.hand_over(battle)
	battle.process_mode = Node.PROCESS_MODE_PAUSABLE


## The first fight on a machine: the picture is measured behind the folder, and a level that is too much for the card gives
## way to the one below. Whoever sets something himself has the last word (Menu.put).
func _suit() -> void:
	var v := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(v, true)
	while true:
		settle()
		for i in 6: await get_tree().process_frame
		var ms := 0.0
		for i in 10:
			await get_tree().process_frame
			ms += RenderingServer.viewport_get_measured_render_time_gpu(v) / 10.0
		if box: box.note("level %d: the card takes %.1f ms" % [menu.level, ms])
		if ms < Gfx.ENOUGH * 0.45 and menu.level == 4: menu.take(5)
		elif ms > Gfx.ENOUGH and menu.level > 1:
			menu.take(menu.level - 1)
			continue
		break
	RenderingServer.viewport_set_measure_render_time(v, box != null)
	menu.auto = false
	menu.save()


## `r`: a fight with others (Online); else the plain one of the hangar.
func begin(r: Roster = null) -> void:
	if _busy: return
	var mine: String = r.tanks[r.mine].id if r != null else "t34" if "--t34" in OS.get_cmdline_user_args() else "tiger" if measuring else menu.tank
	if measuring or r != null: chapter = null
	if chapter != null: mine = chapter.data.units[chapter.mine().me].tank
	if mine == "t34" and not T34View.has_inside():
		var why := "Нет файла data/t34.pck с Т-34-85 внутри: в бой на нём не сесть"
		chapter = null
		mine = "tiger"
		if r != null:                   # nobody shall wait for him
			net.leave("У хозяина нет файлов Т-34-85")
			net.why = why
			together()
			return
		if table.scene != "":
			table.tell(why)
			return
		if hangar:
			hangar.say(why)
			return
	if r == null: net.leave()
	if chapter != null: chapter = Chapter.new().setup(table.chapter, chapter.side)      # from the beginning again
	var about: PackedStringArray = ["Кампания", "", chapter.data.where] if chapter != null else ["Вместе по сети", "", "Твой танк: %s" % CampaignPages.TANK[mine]] if r != null else ["Свободный бой", "", "Твой танк: %s" % CampaignPages.TANK[mine], "Врагов: %d" % (1 if measuring else menu.foes)]
	_stop()
	gramophone.play("")
	await table.wait(mine, "МАЛИНОВКА", about, "Загружаю карту.\nБой начнётся сам")
	await _clear()
	if _off(r): return
	var steps := Steps.new(self)
	Gfx.screen(get_viewport(), menu)          # before the first picture is read: how large they come goes by it
	var kinds := {mine: true}
	if chapter != null: for u: String in chapter.data.units: kinds[chapter.data.units[u].tank] = true
	elif r != null: for e: Roster.Entry in r.tanks: kinds[e.id] = true
	else: kinds = {"tiger": true, "t34": true}
	if land == World: await steps.fetch(["flora", "tex", "village", "places/malinava"] + kinds.keys(), 0.0, 0.32)
	await steps.paint(0.32, 0.38)
	world = land.new()
	world.process_mode = Node.PROCESS_MODE_DISABLED        # nothing half made shall move
	add_child(world)
	if land == World:
		var all := world.parts(Gfx.THICK[menu.plants])
		for i in all.size():
			await steps.at(0.38 + 0.30 * i / all.size(), {"land": 0, "growth": 1, "fields": 1, "village": 2}[all[i][0]])
			(all[i][1] as Callable).call()
	else: world.setup(Gfx.THICK[menu.plants])
	world.process_mode = Node.PROCESS_MODE_PAUSABLE
	if _off(r): return
	battle = Battle.new()
	battle.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(battle)
	battle.skill = 1 if measuring else menu.skill
	if measuring: seed(Bench.FIGHT)
	if r != null:
		net.takes(battle)
		await _build(steps, 0, r)
		if _off(r): return
	elif chapter == null:
		battle.rumour = 300.0
		await _build(steps, Bench.FIGHT if measuring else 0, Roster.duel(mine, 1 if measuring else menu.foes, {} if measuring else menu.racks.get(mine, {})))
	else:
		var day := chapter.roster(world)
		day.tanks[day.mine].racks = menu.racks.get(mine, {})
		await _build(steps, 0, day)
		Switch.new().setup(battle, Switch.CHOICES[menu.changes]).moved.connect(settle)
	hud = Hud.new().setup(battle)
	glass.add_child(hud)
	if r != null: hud.next = net.onward()
	if net.guest != null: net.guest.tasked.connect(hud.order)
	if chapter != null:
		hud.next = "Enter — итог и как было"
		chapter.tasked.connect(hud.order)
	battle.player.chart.lettered.connect(func() -> void: menu.put("letters", Chart.letters))
	battle.ended.connect(func(won: bool) -> void: if hud: hud.result = chapter.result().title if chapter != null else "Победа" if won else "Поражение" if battle.own.alive() else "Танк потерян")
	battle.filmed.connect(_filmed)
	battle.mourned.connect(func(i: int) -> void: if menu.own_film and not measuring and not wing.on and not get_tree().paused: roll(i, not battle.over))
	glass.move_child(words, -1)
	glass.move_child(table, -1)
	glass.move_child(menu, -1)
	settle()
	if rehearsal and DisplayServer.get_name() != "headless": await _rehearse(steps)
	steps.done()
	table.got(1.0, 6)
	if menu.auto and not measuring and DisplayServer.get_name() != "headless": await _suit()
	if r != null:
		if _off(r): return
		_busy = false
		table.waits(net.waits())
		net.stands()
		return
	table.put_away()
	if chapter != null: chapter.begin(battle)
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var them := "Т-34-85" if battle.foe.id == "t34" else "«Тигр»" if battle.foes.size() == 1 else "«Тигры»"
	if chapter == null: battle.tell("Найди и подбей %s" % them if battle.foes.size() == 1 else "Найди и подбей все %s, их %d" % [them, battle.foes.size()], "plain", ["begin"])
	if chapter == null:
		# he starts with a place on the map to begin with: a ring round where they are expected
		var there := battle.expected()
		var ring := PackedVector2Array()
		for i in 25: ring.append(there + Vector2.from_angle(TAU * i / 24.0) * 230.0)
		battle.player.chart.marks.append({"colour": Chart.CASE[Chart.mine].foe, "points": ring})
		battle.player.chart.redraw()
		battle.word(Chart.named("Командир: их ждут отсюда: {%d,%d}. На карте обведено, M" % [there.x, there.y]))
	_busy = false
	if measuring and get_node_or_null("bench") == null:
		var m := Bench.new()
		m.name = "bench"
		add_child(m)
		m.setup(self)


## The fight with others that is being built has been called off meanwhile: by the host, or the room is gone. He goes back to them, unless the next one waits already.
func _off(r: Roster) -> bool:
	if r == null or net.wish == r: return false
	_busy = false
	if net.wish == null: together()
	return true


## Everybody is there: the fight with the others begins. Whoever has the menu open, or another window before him, keeps his mouse.
func _goes() -> void:
	table.put_away()
	if DisplayServer.get_name() != "headless":
		if not get_window().has_focus(): pause(true)
		elif not menu.visible: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var foes := battle.foes.filter(func(t: Tank) -> bool: return t.alive()).size()
	battle.tell("Ты %s. Противников: %d" % [battle.man(Player.ROLES[battle.player.seat]), foes], "plain", ["begin"])
	if net.mates() != "": battle.tell("С тобой в танке: %s" % net.mates(), "plain")


func settle() -> void:
	if battle:
		battle.player.sens = menu.sens
		battle.player.jolt = menu.shake
		battle.player.ring = menu.ring
		battle.player.dazzle = menu.flash
		battle.player.night = menu.night
		battle.voices.lang = [battle.own_view.VOICE, "ru", ""][menu.speech]
	wing.sens = menu.sens
	if battle and battle.onlooker: battle.onlooker.sens = menu.sens
	if hangar: hangar.wing.sens = menu.sens
	if hud: hud.show_fps = menu.show_fps
	Hud.always = menu.hud == 1
	Tips.mode = menu.tips
	Chart.letters = menu.letters
	if desk: desk.count(menu.foes)
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, menu.sound)))
	gramophone.set_loud(0.0 if measuring else menu.music)
	Gfx.screen(get_viewport(), menu)
	if battle: for v: Node3D in battle.views.values(): Gfx.keep_shape(v, menu)
	if measuring:
		Engine.max_fps = 0
		if DisplayServer.get_name() != "headless": DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Desk.plain = menu.textures < 2
	# a machine that falls behind has to catch up in the next picture, which then takes longer still: rather let the clock
	# of the fight go slower below 20 pictures a second. Among others it may not
	Engine.max_physics_steps_per_frame = 12 if net.room != null else 6
	if world is World and world.carpet: world.settle(menu)
	if hangar: hangar.hall.settle(menu.shade)


## Leave the seat and look on from anywhere. Time stands still at first.
func fly(on: bool) -> void:
	if _busy or battle == null or measuring or on == wing.on or net.room != null: return      # time does not stand still for one of several
	if not on:
		_land()
		get_tree().paused = false
		return
	menu.visible = false
	hud.visible = false
	air.side = Menu.SIDE[battle.own.id]
	air.visible = true
	wing.floor_ = world.ground.height
	wing.lo = Vector3(-world.half + 10.0, -40.0, -world.half + 10.0)
	wing.hi = Vector3(world.half - 10.0, 260.0, world.half - 10.0)
	wing.slow = func(p: Vector3) -> float: return Fly.near_to(p, battle.shells.tanks)
	wing.start(wing_cam, battle.player.cam.global_transform)
	battle.watch_from(wing_cam)
	time_goes(0)
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _land() -> void:
	wing.stop()
	air.visible = false
	if hud: hud.visible = true
	if battle: battle.watch_from(null)
	Engine.time_scale = 1.0
	AudioServer.playback_speed_scale = 1.0


func _filmed(i: int) -> void:
	if net.room != null and not battle.over and battle.reel[i].target != battle.own: return      # the others do not wait
	if measuring or menu.films == 2 or menu.films == 1 and not battle.over or wing.on or get_tree().paused or battle.player.dead >= 0.0: return      # not into the darkness; K shows it later
	roll(i, not battle.over)


## The kill cam. The fight stands still while it runs.
func roll(i: int, brief := false) -> void:
	if battle == null or battle.reel.is_empty(): return
	i = posmod(i, battle.reel.size())
	hud.visible = false
	menu.visible = false
	battle.filming = true
	if net.room == null:
		get_tree().paused = true
		Engine.time_scale = 0.0
	replay.start(battle, battle.reel[i], brief)
	battle.watch_from(replay.cam)
	words.which = i
	words.many = battle.reel.size() if battle.over else 1
	words.visible = true


func _reel_ends() -> void:
	replay.stop()
	words.visible = false
	Engine.time_scale = 1.0
	get_tree().paused = false
	if hud: hud.visible = true
	if battle:
		battle.filming = false
		battle.watch_from(null)
	for a: String in ["fire", "coax"]: Input.action_release(a)      # the button that cut the film short


## The tree stops the tanks, shells and sounds; the clock of the engine stops the leaves,
## the smoke and everything else that goes by it.
func time_goes(how: int) -> void:
	flow = how
	air.time = how
	get_tree().paused = how == 0
	Engine.time_scale = [0.0, 0.1, 1.0][how]
	AudioServer.playback_speed_scale = [1.0, 0.1, 1.0][how]


func _process(_dt: float) -> void:
	if wing.on and battle and get_tree().paused: battle.hold_still()


func pause(on: bool) -> void:
	if _busy or (battle == null and hangar == null): return
	if wing.on: _land()
	get_tree().paused = on and net.room == null
	menu.show_for(battle != null, Menu.SIDE[battle.own.id if battle else hangar.kind], net.room != null, net.hosting())
	menu.visible = on
	if hud: hud.visible = not on       # neither the panels of the fight nor the slips of the hall shine through behind the sheet
	if desk: desk.visible = not on
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if on or hangar else Input.MOUSE_MODE_CAPTURED


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not measuring and battle:
		if replay.on:
			replay.finish()
			pause(true)
		elif wing.on: time_goes(0)
		elif not get_tree().paused: pause(true)


func _unhandled_input(e: InputEvent) -> void:
	if _busy or (battle == null and hangar == null): return
	if table.scene != "" and not menu.visible: return
	if replay.on:
		if battle.over and e.is_action_pressed("ui_left"): roll(words.which - 1)
		elif battle.over and e.is_action_pressed("ui_right"): roll(words.which + 1)
		elif e.is_action_pressed("ui_cancel") or e.is_action_pressed("reel") or e is InputEventKey and e.pressed and not e.echo and e.physical_keycode in [KEY_SPACE, KEY_ENTER] or e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT: replay.finish()
	elif wing.on:
		if e.is_action_pressed("ui_cancel"): pause(true)
		elif e.is_action_pressed("free"): fly(false)
		elif e.is_action_pressed("hatch") or e.is_action_pressed("lid"):      # P lies beside O: whoever has slipped is back in his seat with the next key
			fly(false)
			battle.player.input(e)
		elif e.is_action_pressed("show") and e is InputEventKey: time_goes((flow + 1) % 3)
		else: wing.input(e)
	elif battle and battle.change != null and not menu.visible and not get_tree().paused and battle.change.input(e): pass
	elif battle and e.is_action_pressed("free"): fly(true)
	elif e.is_action_pressed("ui_cancel"):
		if hangar and desk.free: desk.fly(false)
		elif hangar and desk.board.visible: desk.stow(false)
		else: pause(not (menu.visible or get_tree().paused))
	elif menu.visible or get_tree().paused: return
	elif hangar: desk.input(e)
	elif e.is_action_pressed("help"): hud.help = not hud.help
	elif e.is_action_pressed("again") and net.room != null:
		if net.hosting() and battle.over: net.home()
	elif e.is_action_pressed("again") and battle.done():
		if chapter != null: tell_how_it_was()
		else: begin()
	elif e.is_action_pressed("reel") and battle.over: roll(battle.reel.size() - 1)
	elif battle.onlooker != null: battle.onlooker.input(e)
	else: battle.player.input(e)
