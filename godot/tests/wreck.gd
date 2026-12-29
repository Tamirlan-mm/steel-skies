extends SceneTree
## Pictures of a tank that burns, bursts and has burnt out, with the eye outside.
## godot --path godot --fixed-fps 30 --script res://tests/wreck.gd -- <folder> <tiger|t34> <state>[,state...] [x,y,z of the eye in the frame of the tank]
## states: bay early fire, full, jet powder burning, burst1, burst2 (turret off), cold burnt out, inside
func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	await process_frame
	seed(7)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 1
	m.menu.tank = a[1]
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	for q: Tank in b.foes: q.orders = Orders.new()
	var sp := b._clear_spot(Vector2(-60, -20))
	b.own.place(sp.x, sp.y, 0.6)
	m.hud.visible = false
	m.menu.films = 2
	for i in 60: await physics_frame
	var t := b.own
	var u := t.burn
	t.vitals.destroy(false)
	u.belts = 0
	u._wait = -1.0
	b.go_out()
	m.fly(true)
	m.time_goes(2)
	m.air.visible = false
	var eye := Vector3(-7.5, 3.0, 6.5)
	for w: String in a: if w.count(",") == 2 and w[0] in "-0123456789": eye = Vector3(float(w.get_slice(",", 0)), float(w.get_slice(",", 1)), float(w.get_slice(",", 2)))
	for w: String in a[2].split(","):
		match w:
			"bay":
				u.start("bay")
				u.bay = 0.9
			"full":
				u.start("bay")
				u.bay = 1.0
				u.room = 1.0
				u.cook = -99.0
				u.soot = 0.45
				u.rims = 0.3
			"jet":
				u.start("room")
				u.room = 1.0
				u.left = 60
				u.cook = 1.0
				u._catch(true)
				u._at = -1.0
			"burst1", "burst2":
				u.start("room")
				u.room = 1.0
				u.he = 30
				u._go()
				var how := int(w[5])
				if u.burst != how: print("the dice said ", u.burst)
			"cold", "inside":
				u.alight = false
				u.popping = false
				u.jet = 0.0
				u.soot = 1.0
				u.rims = 1.0
		for i in (30 if w == "jet" else 180): await physics_frame
		if w == "jet":
			u.jet = 1.0
			for i in 3: await process_frame
		var py := b.pyre(t)
		print(w, "  bay %.2f room %.2f jet %.2f soot %.2f rims %.2f sag %.2f burst %d  lids %s off %s" % [u.bay, u.room, u.jet, u.soot, u.rims, u.sag, u.burst, t.hatches.k, py.gone.keys()])
		if py.turret: print("   turret lies %.1f m off, %.1f m up, its up points %.2f up, speed %.2f" % [Vector2(py.turret.position.x - t.position.x, py.turret.position.z - t.position.z).length(), py.turret.position.y - t.position.y, py.turret.global_basis.y.y, py.turret.linear_velocity.length()])
		if DisplayServer.get_name() == "headless": continue
		for p: Node in t.find_children("*", "GPUParticles3D", true, false) + b.views[t].find_children("*", "GPUParticles3D", true, false):
			if p.one_shot: continue
			var going: bool = p.emitting
			p.preprocess = p.lifetime * 0.98 if going else 0.0
			p.restart()
			p.emitting = going
		var at := t.global_transform * eye
		m.wing.look_from(at, t.position + Vector3.UP * (1.4 if w != "inside" else 1.7))
		if w == "inside": m.wing.look_from(t.turret_transform() * Vector3(0.2, 0.55, -0.55), t.turret_transform() * Vector3(-0.3, 0.1, 1.0))
		RenderingServer.render_loop_enabled = true
		root.disable_3d = false
		for i in 4: await process_frame
		root.get_texture().get_image().save_png("%s/wreck_%s_%s.png" % [a[0], a[1], w])
		RenderingServer.render_loop_enabled = false
		root.disable_3d = true
	quit()
