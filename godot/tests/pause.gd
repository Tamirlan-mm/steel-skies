extends SceneTree
## The free camera of a pause: while time stands still nothing in the fight may move by a
## hair, and the fight afterwards has to be the very one it would have been without it.
## godot --headless --path godot --fixed-fps 60 --script res://tests/pause.gd -- [seed] [how many of them], or: sheet (only the sheet of the pause)
var bad := 0

func _initialize() -> void: _run()

func ok(what: String, yes: bool, more := "") -> void:
	if not yes: bad += 1
	print("ok   " if yes else "BAD  ", what, " ", more)

func state(b: Battle) -> PackedFloat64Array:
	var s: PackedFloat64Array = [b.clock]
	for t: Tank in b.shells.tanks:
		for v: Vector3 in [t.position, t.linear_velocity, t.angular_velocity, t.basis.x, t.basis.z]: s.append_array([v.x, v.y, v.z])
		s.append_array([t.turret_yaw, t.gun_pitch, t.reload, t.recoil_z, t.revs, t.belt_l, t.mg_ammo, t.marks.size(), t.fumes.co])
	for q: Dictionary in b.shells.live: s.append_array([q.pos.x, q.pos.y, q.pos.z, q.vel.x, q.life])
	return s

func fight(seed_n: int, many: int, stops: Array, secs: float) -> Array:
	seed(seed_n)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.menu.tank = "tiger"
	m.menu.foes = many
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	# the same fight both times: main gives every fight a chance start of its own
	m.battle.free()
	m.hud.free()
	seed(seed_n)
	var b := Battle.new()
	b.process_mode = Node.PROCESS_MODE_PAUSABLE
	m.battle = b
	m.add_child(b)
	b.setup(m.world, seed_n, many)
	m.hud = Hud.new().setup(b)
	m.glass.add_child(m.hud)
	var mine := Bot.new(b.own, b.foes, b)
	b.manned = false
	var ticks := [0]
	var step := func() -> void:
		if paused or b.over: return
		mine.step(1.0 / 120.0)
		ticks[0] += 1
		# a round in the air for the second pause
		if ticks[0] == 2400: b.own.try_fire()
	physics_frame.connect(step)
	var next := 0
	var at := []
	while b.clock < secs:
		await process_frame
		if next < stops.size() and b.clock >= float(stops[next]):
			next += 1
			var before := state(b)
			var smoke := b.effects.get_child_count()
			m.fly(true)
			ok("the camera is free", m.wing.on and paused and Engine.time_scale == 0.0 and root.get_camera_3d() == m.wing_cam, "at %.1f s, rounds in the air %d" % [b.clock, b.shells.live.size()])
			# far off, through the armour of both, and a good while of it
			for p: Vector3 in [b.own.transform * Vector3(0.2, 1.4, 1.0), b.foe.transform * Vector3(0, 1.2, 0), Vector3(200, 60, 200), b.own.transform * Vector3(0, 2.3, 0.2), b.own.position + Vector3(8, 3, 8)]:
				m.wing.at = p
				for i in 40:
					m.wing.go(Vector3(0, 0, 1), false, false, 1.0 / 60.0)
					await process_frame
				if p == b.own.transform * Vector3(0.2, 1.4, 1.0): ok("inside is drawn when he is inside", b._inside_was == 2 or m.wing.at.distance_to(p) > 1.4, "%d" % b._inside_was)
			ok("nothing has moved", state(b) == before and b.effects.get_child_count() == smoke)
			m.fly(false)
			ok("back in the seat", not paused and Engine.time_scale == 1.0 and root.get_camera_3d() == b.player.cam and b.watcher == null)
		at.append(b.clock)
	var got := state(b)
	physics_frame.disconnect(step)
	m.free()
	await process_frame
	return [got, at.size()]

func press(k: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)
		await process_frame

## The sheet that lies over the fight: by its keys to every way out of it, and the fight stands still beneath.
func sheet() -> void:
	var kept := FileAccess.get_file_as_bytes(Menu.FILE)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.menu.tank = "tiger"
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	for i in 60: await process_frame
	var b: Battle = m.battle
	await press(KEY_ESCAPE)
	var before := state(b)
	ok("Esc: the sheet lies over the fight", paused and m.menu.visible and m.menu.board != null and m.menu.side == "de" and m.menu.where == "fight")
	var sens: float = m.menu.sens
	m.menu.pieces.sens.grab_focus()
	await press(KEY_RIGHT if sens < 2.0 else KEY_LEFT)
	ok("a setting goes to the fight at once", m.menu.sens != sens and b.player.sens == m.menu.sens)
	for i in 60: await process_frame
	ok("nothing has moved", state(b) == before)
	await press(KEY_P)
	ok("P on the sheet: the free camera", m.wing.on and not m.menu.visible and paused)
	await press(KEY_ESCAPE)
	ok("Esc from the air: the sheet", m.menu.visible and not m.wing.on and paused and root.get_camera_3d() == b.player.cam)
	await press(KEY_ESCAPE)
	ok("Esc: on with the fight", not paused and not m.menu.visible and m.menu.board == null and Engine.time_scale == 1.0)
	await press(KEY_ESCAPE)
	m.menu.lines.free.grab_focus()
	await press(KEY_ENTER)
	for i in 30: await process_frame
	ok("the line of the free camera", m.wing.on and not m.menu.visible)
	await press(KEY_P)
	await press(KEY_ESCAPE)
	m.menu.lines.again.grab_focus()
	await press(KEY_ENTER)
	for i in 30: await process_frame
	while m._busy: await process_frame
	ok("a new fight", m.battle != null and not is_instance_valid(b) and not paused and m.table.scene == "")
	await press(KEY_ESCAPE)
	m.menu.lines.home.grab_focus()
	await press(KEY_ENTER)
	for i in 30: await process_frame
	while m._busy: await process_frame
	ok("to the hangar", m.battle == null and m.hangar != null and not paused and m.table.scene == "")
	await press(KEY_ESCAPE)
	ok("Esc there: the same sheet without the fight", m.menu.visible and m.menu.where == "hangar" and not m.menu.lines.has("again"))
	m.menu.lines.table.grab_focus()
	await press(KEY_ENTER)
	for i in 30: await process_frame
	while m._busy: await process_frame
	ok("to the table", m.hangar == null and m.table.scene == "front" and not paused and not m.menu.visible)
	m.free()
	if kept.is_empty(): DirAccess.remove_absolute(ProjectSettings.globalize_path(Menu.FILE))
	else: FileAccess.open(Menu.FILE, FileAccess.WRITE).store_buffer(kept)
	await process_frame

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var n := int(a[0]) if a.size() > 0 else 3
	var many := int(a[1]) if a.size() > 1 else 2
	await process_frame
	await sheet()
	if "sheet" in a:
		print("BAD: %d" % bad if bad else "all good")
		quit(bad)
		return
	var one: Array = await fight(n, many, [], 60.0)
	var two: Array = await fight(n, many, [12.0, 20.05, 20.6, 40.0], 60.0)
	ok("the fight is the same with the pauses and without", one[0] == two[0], "%d numbers at 60 s" % one[0].size())
	if one[0] != two[0]:
		for i in mini(one[0].size(), two[0].size()):
			if one[0][i] != two[0][i]:
				print("     first apart at ", i, ": ", one[0][i], " and ", two[0][i])
				break
	print("BAD: %d" % bad if bad else "all good")
	quit(bad)
