extends SceneTree
## Close pictures of the instruments and the belts at work: the tank is on its way, the
## turret stands aside and both machine guns have fired.
## godot --path godot --fixed-fps 60 --script res://tests/panel.gd -- <folder> [names]
const SHOTS := {
	# frame, eye, what it looks at, field
	"panel": ["hull", Vector3(0.60, 1.52, 2.17), Vector3(0.22, 1.435, 2.16), 50.0],
	"gyro": ["hull", Vector3(0.86, 1.66, 2.08), Vector3(1.0, 1.59, 2.30), 55.0],
	"clock": ["turret", Vector3(0.61, 2.075, 0.66), Vector3(0.775, 2.046, 0.868), 50.0],
	"ring": ["turret", Vector3(0.545, 2.36, 0.0), Vector3(0.545, 2.59, 0.19), 70.0],
	"slide": ["gun", Vector3(0.02, 2.40, -0.42), Vector3(0.262, 2.155, -0.2), 50.0],
	"coax": ["gun", Vector3(-0.66, 2.42, 0.72), Vector3(-0.41, 2.25, 0.98), 60.0],
	"bow": ["hull", Vector3(-0.30, 1.66, 1.78), Vector3(-0.565, 1.54, 2.14), 60.0],
}
## The same as the man sees them from his own place: seat, frame, what he looks at.
const LOOKS := {
	"driver": [Player.Seat.DRIVER, "hull", Vector3(0.22, 1.435, 2.16)],
	"chief": [Player.Seat.COMMANDER, "turret", Vector3(0.545, 2.59, 0.19)],
	"layer": [Player.Seat.GUNNER, "turret", Vector3(0.775, 2.046, 0.868)],
	"feeder": [Player.Seat.LOADER, "gun", Vector3(-0.41, 2.25, 0.98)],
	"radio": [Player.Seat.RADIO, "hull", Vector3(-0.565, 1.62, 2.14)],
}
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	# no picture until the moment is set; needs --fixed-fps
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 1
	m.menu.tank = "tiger"
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	b.manned = false
	m.hud.help = false
	m.hud.visible = false
	var t := b.own
	var v := b.own_view
	b.player.take(Player.Seat.DRIVER)
	var sp := b._clear_spot(Vector2(-60, -20))
	t.place(sp.x, sp.y, 0.6)
	t.orders.hold_gun = true
	for i in 120: await process_frame
	t.turret_yaw = -0.6
	t.orders.coax = true
	t.orders.bow = true
	t.orders.fire = true
	for i in 60 * 9:
		t.orders.throttle = 1.0
		t.orders.bow_aim = t.transform * Vector3(-0.6, 1.4, 100.0)
		if i > 20: t.orders.fire = false
		if i > 60 * 2:
			t.orders.coax = false
			t.orders.bow = false
		await process_frame
	print("км/ч ", t.speed * 3.6, " об ", t.revs, " вода ", t.gauges.water, " масло ", t.gauges.oil, " курс ", t.gauges.course(t), " откат ", v.dials.slide)
	for k: String in LOOKS:
		if a.size() > 1 and not k in a.slice(1): continue
		var l: Array = LOOKS[k]
		b.player.take(l[0])
		b.player.sight = false
		b.player.up = false
		if l[0] == Player.Seat.COMMANDER: t.hatches.open("commander", false)
		for i in 150:
			t.orders.throttle = 1.0
			var to: Vector3 = ((v.nodes[l[1]] as Node3D).global_transform * (l[2] as Vector3) - b.player.cam.global_position).normalized()
			b.player.yaw = atan2(to.x, to.z)
			b.player.pitch = asin(to.y) if l[0] != Player.Seat.COMMANDER or i > 90 else 0.8       # he looks up and sinks under the ring
			await process_frame
		await _shot(a[0], k)
	paused = true
	var cam := Camera3D.new()
	cam.near = 0.02
	cam.cull_mask = b.player.cam.cull_mask
	root.add_child(cam)
	for k: String in SHOTS:
		if a.size() > 1 and not k in a.slice(1): continue
		var s: Array = SHOTS[k]
		var f: Transform3D = (v.nodes[s[0]] as Node3D).global_transform
		cam.fov = s[3]
		cam.global_transform = Transform3D(Basis.IDENTITY, f * s[1]).looking_at(f * s[2], f.basis.y)
		cam.make_current()
		await _shot(a[0], k)
	quit()


func _shot(folder: String, k: String) -> void:
	root.disable_3d = false
	RenderingServer.render_loop_enabled = true
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/panel_%s.png" % [folder, k])
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	print("shot ", k)
