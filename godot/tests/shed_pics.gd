extends SceneTree
## Pictures of a track being shot off in a battle, one after the other; and of the feet of the Tiger's driver.
## godot --path godot --fixed-fps 30 --script res://tests/shed_pics.gd -- <folder> <cases> [--t34]
## A case is <side|three|back|near|hatch|feet> and after it, with dots between: still, astern, right, y=95, z=140
## (cm: where it is hit), mend (it is mended at the end)
var m: Node
var b: Battle
var cam := Camera3D.new()
var passed := 0.0


func _initialize() -> void: _run()


func wait(s: float) -> void:
	while passed < s:
		await process_frame
		passed += 1.0 / 30.0


func take(path: String) -> void:
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	root.disable_3d = false
	for i in 2:
		await process_frame
		passed += 1.0 / 30.0
	root.get_texture().get_image().save_png(path)
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	print("picture ", path.get_file(), " ", Time.get_ticks_msec() / 1000, " s")


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	await process_frame
	seed(4)
	m = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	if "--t34" in a: m.menu.tank = "t34"
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	b = m.battle
	b.bots.clear()
	b.manned = false
	for q: Tank in b.foes: q.orders = Orders.new()
	m.hud.help = false
	m.hud.visible = false
	cam.near = 0.03
	cam.far = 4000.0
	b.add_child(cam)
	print("ready ", Time.get_ticks_msec() / 1000, " s")
	for c: String in a[1].split(","):
		if c.begins_with("feet"): await _feet(a[0])
		else: await _case(a[0], c)
	quit()


func _case(folder: String, what: String) -> void:
	var how := what.split(".")
	cam.reparent(b)
	var t := b.own
	var v: Node3D = b.own_view
	t.orders.throttle = 0.0
	for u: String in t.vitals.works.state.keys(): t.vitals.works.mend(u)
	t.vitals.recount()
	v.tracks._forget(v.tracks.sides[0])
	v.tracks._forget(v.tracks.sides[1])
	v.tracks.sides = [null, null] as Array[ThrownTrack.Half]
	var sp := b._clear_spot(Vector2(-60, -20))
	t.linear_velocity = Vector3.ZERO
	t.angular_velocity = Vector3.ZERO
	t.place(sp.x, sp.y, 0.6)
	t.orders.hold_gun = true
	for i in 60: await physics_frame
	var s := 1 if "right" in how else 0
	var at := Vector3(1.3 if s == 0 else -1.3, 0.95, 1.4)
	for h in how:
		if h.begins_with("y="): at.y = float(h.substr(2)) * 0.01
		if h.begins_with("z="): at.z = float(h.substr(2)) * 0.01
	if not "still" in how:
		t.orders.throttle = -1.0 if "astern" in how else 1.0
		for i in 540: await physics_frame
	var out := t.basis.x * (1.0 if s == 0 else -1.0)
	var mid := t.position + Vector3(t.linear_velocity.x, 0, t.linear_velocity.z) * 0.4
	var far := {"side": out * 8.0 + Vector3.UP * 1.3, "three": out * 5.0 + t.basis.z * 5.0 + Vector3.UP * 2.3, "back": out * 5.0 - t.basis.z * 5.5 + Vector3.UP * 2.6, "near": out * 5.6 - t.basis.z * 0.5 + Vector3.UP * 0.9, "hatch": Vector3.ZERO}
	var unit: String = (["track_l", "track_r"] if t.id == "tiger" else ["track_lower_l", "track_lower_r"])[s]
	t.vitals.film = {"hits": [{"key": unit, "kind": ["track_l", "track_r"][s], "at": at, "out": true}]}
	t.vitals.works.smash(unit)
	t.vitals.works.reckon()
	t.vitals.recount()
	passed = 0.0
	var no := 0
	var times := [0.07, 0.25, 0.5, 0.9, 1.6, 4.0]
	if "mend" in how: times.append_array([4.8, 5.8, 7.0, 9.0])
	for when: float in times:
		if when > 1.0: t.orders.throttle = 0.0
		if when == 4.8:
			t.vitals.works.mend(unit)
			t.vitals.recount()
		await wait(when)
		if how[0] == "hatch":
			cam.fov = 70.0
			_ride(v.frames.hull, Vector3(1.15 if s == 0 else -1.15, 3.35, -0.5), Vector3(2.3 if s == 0 else -2.3, 0.0, 3.2))
		else:
			cam.fov = 42.0
			var p: Vector3 = mid + (far[how[0]] as Vector3)
			p.y = maxf(p.y, b.world.ground.height(p.x, p.z) + 0.5)
			cam.global_position = p
			cam.look_at(Vector3(mid.x, b.world.ground.height(mid.x, mid.z) + 0.7, mid.z))
		await take("%s/%s_%d.png" % [folder, what.replace(".", "_"), no])
		no += 1
	print("  speed ", t.speed, " rolled ", t.shed.ran)


## The eye goes along with the tank.
func _ride(on: Node3D, from: Vector3, to: Vector3) -> void:
	cam.reparent(on)
	cam.transform = Transform3D(Basis.looking_at(to - from, Vector3.UP), from)


func _feet(folder: String) -> void:
	var t := b.own
	var v: Node3D = b.own_view
	for u: String in t.vitals.works.state.keys(): t.vitals.works.mend(u)
	t.vitals.recount()
	b.player.take(Player.Seat.DRIVER)
	for i in 60: await process_frame
	var no := 0
	for what: Array in [[0.0, 2.0], [1.0, 0.25], [1.0, 4.0], [-1.0, 0.35], [-1.0, 4.0], [0.0, 3.0]]:
		t.orders.throttle = what[0]
		passed = 0.0
		await wait(what[1])
		cam.fov = 58.0
		_ride(v.nodes.hull, Vector3(0.50, 1.16, 2.02), Vector3(0.47, 0.80, 2.45))
		print("  ", what, " ", v.driver.at if "driver" in v else {})
		await take("%s/feet_%d.png" % [folder, no])
		no += 1
	t.orders.throttle = 0.0
