extends SceneTree
## Our tank is lost: the shot, the film, the view from outside, the fire and the burst, a film again
## at the end, and a new fight. Prints what comes when; every "<<<" is a fault.
## godot --headless --path godot --fixed-fps 60 --script res://tests/lost.gd -- <tiger|t34> <seed> [now|late|never] [folder]
## With a folder (and without --headless) two pictures: from outside half a minute after, and the film.
func _initialize() -> void: _run()

var bad := 0


func _fault(s: String) -> void:
	bad += 1
	print("  <<< ", s)


func _photo(to: String) -> void:
	RenderingServer.render_loop_enabled = true
	for p: GPUParticles3D in root.find_children("*", "GPUParticles3D", true, false):
		if p.emitting and p.is_visible_in_tree():
			p.preprocess = p.lifetime * 0.98
			p.restart(true)
	for i in 4: await process_frame
	root.get_texture().get_image().save_png(to)
	RenderingServer.render_loop_enabled = false


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = a.size() < 4      # needs --fixed-fps
	await process_frame
	seed(int(a[1]))
	var m: Node = load("res://main.gd").new()
	m.menu.tank = a[0]
	m.straight = true
	m.rehearsal = false
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	m.menu.films = 0
	var b: Battle = m.battle
	var t := b.own
	b.bots.clear()
	for q: Tank in b.foes: q.orders = Orders.new()
	for i in 60: await physics_frame
	var clock := [0.0]
	t.event.connect(func(kind: String, d: Dictionary) -> void:
		if kind not in ["pop", "crackle", "scratch"]: print("  %5.1f s  %s %s" % [clock[0], kind, str(d).left(90)]))
	var to := t.turret_transform() * Vector3(-0.9, 0.45, 0.1)
	var from := to + t.turret_transform().basis * Vector3(-9.0, 1.4, 2.5)
	var shell: Dictionary = b.foe.spec.shells.AP.duplicate()
	shell.pen = 400.0
	b.shells.fire({"pos": from, "dir": (to - from).normalized(), "shell": shell, "type": "AP", "shooter": b.foe})
	for i in 20: await physics_frame
	if t.alive(): t.vitals.destroy(true)
	var u := t.burn
	if not u.popping: u._catch(true)
	match a[2] if a.size() > 2 else "now":
		"now": u._at = u.left
		"late": u._at = u.left - 6
		"never": u._at = -1.0
	var was := ""
	var films := 0
	var pics := a[3] if a.size() > 3 else ""
	while clock[0] < (30.0 if pics == "" else 7.0):
		await process_frame
		if not paused: clock[0] += 1.0 / 60.0
		var cam := root.get_camera_3d()
		var now := "film" if m.replay.on else "outside" if b.onlooker != null and cam == b.onlooker.cam else "seat"
		if now != was:
			print("  %5.1f s  he sees: %s, turret %s" % [clock[0], now, "away" if u.burst > 1 else "tipped" if u.burst == 1 else "on"])
			was = now
			if now == "film" and b.own_view.off: _fault("the film shows a torn turret")
			if now == "outside" and b.own_view.off != (u.burst > 0): _fault("the turret is not where the burst left it")
		if now == "film":
			for o: Array in (b.fires[t]._open if b.fires.has(t) else []): if o[1].is_visible_in_tree() or o[2].is_visible_in_tree(): _fault("the film shows the fire that came after")
			for l: String in b.own_view.lids: if absf(b.own_view.lids[l].k - float(t.vitals.film.pose.lids[l])) > 0.01: _fault("the film shows the lid %s as it is now" % l)
			films += 1
			if films == 90: m.replay.finish()
	if was != "outside": _fault("he is not outside")
	if pics != "": await _photo("%s/lost_%s_out.png" % [pics, a[0]])
	if not b.reel.is_empty():
		var before: Vector3 = b.own_view.frames.turret.global_position
		m.roll(b.reel.size() - 1)
		for i in 30: await process_frame
		if pics != "":
			for i in 60: await process_frame
			await _photo("%s/lost_%s_film.png" % [pics, a[0]])
			quit()
			return
		if b.own_view.frames.turret.global_position.distance_to(t.turret_transform().origin) > 0.6: _fault("in the film the turret is %.1f m from its hull" % b.own_view.frames.turret.global_position.distance_to(t.turret_transform().origin))
		m.replay.finish()
		for i in 3: await process_frame
		if b.own_view.frames.turret.global_position.distance_to(before) > 0.3: _fault("after the film the turret lies elsewhere")
	else: print("  no film: nothing was fired")
	m.fly(true)
	for i in 5: await process_frame
	m.fly(false)
	for i in 5: await process_frame
	if root.get_camera_3d() != b.onlooker.cam: _fault("after flying he is not back outside")
	m.begin()
	for i in 10: await process_frame
	while m._busy or m.battle == null or m.hud == null: await process_frame
	for i in 30: await process_frame
	if m.battle.onlooker != null or root.get_camera_3d() != m.battle.player.cam: _fault("the new fight does not start in the seat")
	print(a[0], " ", a.slice(1), "  faults ", bad)
	quit()
