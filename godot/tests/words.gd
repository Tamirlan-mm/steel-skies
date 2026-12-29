extends SceneTree
## Everything the battle's display can show, over a picture of the battle instead of the battle: quick
## enough to look at all of it after every change, at any size of screen.
##   godot --path . --resolution 1920x1080 --fixed-fps 30 --script res://tests/words.gd -- <folder> <tiger|t34> <picture outside> <picture inside> [moments]
var hud: Hud
var b: Battle
var t: Tank
var back := TextureRect.new()
var a: PackedStringArray


func _initialize() -> void: _run()


func shot(name_: String, inside := false) -> void:
	back.texture = pics[1 if inside else 0]
	for i in 2: await process_frame
	RenderingServer.force_draw()
	root.get_texture().get_image().save_png("%s/words_%s_%s.png" % [a[0], a[1], name_])
	print("drawn ", name_)


var pics: Array = []


func wait(s: float) -> void: for i in int(s * 30.0): await process_frame


func _run() -> void:
	a = OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	await process_frame
	for i in 2: pics.append(ImageTexture.create_from_image(Image.load_from_file(a[2 + i])))
	Player.bind()
	seed(3)
	Tips.mode = 2
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	b = Battle.new()
	root.add_child(b)
	b.setup(w, 5, 2, a[1])
	b.bots.clear()
	t = b.own
	var p := b.player
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	root.add_child(back)
	hud = Hud.new().setup(b)
	root.add_child(hud)
	hud.get_node("optic").modulate.a = 0.0
	b.set_physics_process(false)
	t.freeze = true
	var want := a.slice(4)
	var on := func(n: String) -> bool: return want.is_empty() or n in want
	await wait(0.5)
	hud.feed.clear()
	if on.call("quiet"): await shot("quiet")
	if on.call("task"):
		hud.order("Войди в село за Кариусом. Танки у въезда на тебе")
		b.said.emit("Кариус: «Вперёд! Держись в ста пятидесяти метрах за мной»", "plain")
		await wait(0.9)
		await shot("task")
		hud._task_t = 0.0
	if on.call("talk"):
		hud.feed.clear()
		b.said.emit("Командир: танк! На 11 часов, метров 700", "warn")
		await wait(0.8)
		b.said.emit("Заряжающий: бронебойный готов!", "plain")
		await wait(0.5)
		b.said.emit("Наводчик: башне идти ещё 12 с. Доверни корпус влево!", "warn")
		await wait(0.6)
		await shot("talk")
	if on.call("round"):
		hud.feed.clear()
		p._call_for(p.rounds[1])
		await wait(0.7)
		await shot("round", true)
	if on.call("turret"):
		hud.feed.clear()
		for i in 40:
			t.turret_yaw += 0.02
			await process_frame
		await shot("turret")
	if on.call("tip"):
		hud.feed.clear()
		await wait(4.0)
		await shot("tip")
	if on.call("seats"):
		hud.feed.clear()
		p.take(Player.Seat.LOADER)
		await wait(0.8)
		await shot("seats", true)
		p.take(Player.Seat.DRIVER)
		t.gear = 3
		await wait(0.8)
		await shot("gear", true)
		p.take(Player.Seat.GUNNER)
		p.hand = 800.0
		await wait(0.8)
		await shot("range")
		p.take(Player.Seat.COMMANDER)
		await wait(4.5)
	if on.call("report"):
		Input.action_press("report")
		await wait(0.6)
		await shot("report")
		Input.action_release("report")
		await wait(0.4)
	if on.call("keys"):
		hud.help = true
		await wait(0.6)
		await shot("keys")
		hud.help = false
		await wait(0.4)
	if on.call("struck"):
		# a round through the side, then what the crew say of it and what the report shows
		hud.feed.clear()
		var v := t.vitals
		v.wounds.gunner = [{"limb": "arm_l", "how": 2}]
		v.crew.gunner = 0.55
		v.bleeds.gunner = 0.001
		v.crew.driver = 0.0
		v.gone.driver = "dead"
		for u: String in v.works.a.units: if v.works.fn_of(u) in ["track_l", "trav_power"]: v.works.smash(u, 2)
		v.works.reckon()
		b.said.emit("Пробили!", "bad")
		b.said.emit("Ранен наводчик: тяжело в руку", "warn")
		b.said.emit("Убит мехвод", "bad")
		b.said.emit("Левая гусеница перебита", "bad")
		t.turret_yaw = 1.9
		await wait(0.9)
		await shot("struck", true)
		Input.action_press("report")
		await wait(0.6)
		await shot("losses", true)
		Input.action_release("report")
		await wait(0.4)
		v.burning = true
		await wait(1.0)
		await shot("fire", true)
		v.burning = false
	if on.call("end"):
		hud.feed.clear()
		b.over = true
		b.won = true
		b.tally = {"shots": 5, "hits": 3, "pens": 2, "taken": 1}
		hud.result = "Село за тобой"
		await wait(1.0)
		await shot("end")
	quit()
