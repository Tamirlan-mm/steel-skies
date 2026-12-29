extends SceneTree
## Drives over the field and writes down, frame by frame, where the tank is drawn and where
## the eye is: neither may jump.
## godot --headless --path godot --fixed-fps 170 --script res://tests/smooth.gd -- <seat 0-4> [out] [glass: the commander's field glasses, with a shot at the sixth second]
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.menu.tank = "tiger"
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	b.manned = false
	var t := b.own
	var s := int(a[0])
	p.take(s as Player.Seat)
	if a.has("glass"): p._near = true
	if (a.has("out") or a.has("glass")) and s != 1: t.hatches.open(Player.ROLES[s], true)
	elif s == 0:
		p.up = false
		t.hatches.open("commander", false)
	var sp := b._clear_spot(Vector2(-60, -20))
	t.place(sp.x, sp.y, 0.6)
	for i in 300: await process_frame
	t.orders.hold_gun = true
	t.orders.by_hand = false
	var f: Node3D = b.own_view.frames[b.own_view.EYES[s][1] if s != 1 else "gun"]
	var slip := 0.0          # the eye against the drawn tank, m
	var was: Array = []
	var jump := []           # change of the eye's speed from one frame to the next, m/s
	var turn := []           # and of its turning, rad/s
	var bob := []            # the eye against the hull, m
	var dt := 1.0 / 170.0
	var lift := []
	var nod := []            # the head from its place, mm
	var off := []            # how far the picture's middle is from where he means to look, parts of the picture's height
	var rush := []           # and how fast it goes, the same a second
	var had := Vector2.ZERO
	physics_frame.connect(func() -> void: p._nod(1.0 / 120.0))
	for i in 170 * 14:
		t.orders.throttle = 1.0
		t.orders.steer = 0.6 * sin(i * dt * 0.7) if i > 170 * 7 else 0.0
		await process_frame
		var drawn := t.get_global_transform_interpolated()
		var eye := p.cam.global_transform
		if a.has("glass") and i == 170 * 6: t.try_fire()
		if i < 170 * 2: continue
		var q_ := eye.basis.inverse() * p.look_dir()
		var at := Vector2(q_.x, q_.y) / -q_.z / (2.0 * tan(deg_to_rad(p.cam.fov * 0.5)))
		off.append(at.length())
		if off.size() > 1: rush.append(at.distance_to(had) / dt)
		had = at
		nod.append(p._off.length() * 1000.0)
		var rel := drawn.affine_inverse() * eye.origin
		was.append([eye.origin, eye.basis.get_rotation_quaternion(), rel, drawn])
	for i in range(2, was.size()):
		var v1: Vector3 = (was[i][0] - was[i - 1][0]) / dt
		var v0: Vector3 = (was[i - 1][0] - was[i - 2][0]) / dt
		jump.append((v1 - v0).length())
		var w1: float = (was[i][1] as Quaternion).angle_to(was[i - 1][1]) / dt
		var w0: float = (was[i - 1][1] as Quaternion).angle_to(was[i - 2][1]) / dt
		turn.append(absf(w1 - w0))
		bob.append((was[i][2] - was[i - 1][2]).length())
		var h1: Vector3 = (was[i][3].origin - was[i - 1][3].origin) / dt
		var h0: Vector3 = (was[i - 1][3].origin - was[i - 2][3].origin) / dt
		lift.append((h1 - h0).length())
	for q: Array in [["картинка ушла, доли высоты", off], ["картинка бежит, высот в секунду", rush], ["глаз: скачок скорости, м/с", jump], ["глаз: скачок поворота, рад/с", turn], ["глаз против танка за кадр, мм", bob.map(func(x: float) -> float: return x * 1000.0)], ["сам танк: скачок скорости, м/с", lift], ["голова от своего места, мм", nod]]:
		(q[1] as Array).sort()
		print("%-34s обычно %.4f   99 %% %.4f   самый большой %.4f" % [q[0], q[1][q[1].size() / 2], q[1][int(q[1].size() * 0.99)], q[1][-1]])
	# the right button, as a real one comes in
	for on: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_RIGHT
		e.pressed = on
		Input.parse_input_event(e)
		for i in 170: await process_frame
		print("правая кнопка ", "нажата" if on else "отпущена", ": поле зрения ", snappedf(p.cam.fov, 0.1))
	print("скорость ", snappedf(t.speed * 3.6, 0.1), " км/ч")
	quit()
