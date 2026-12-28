extends SceneTree
## The loader's place in pictures: the covers, a round in his arms, the breech; and what
## his hand finds where he looks, turret straight and turned.
## godot --path godot --fixed-fps 60 --script res://tests/racks.gd -- <folder or -> <moment...>
const DT := 1.0 / 60.0
var t: Tank
var v: TigerView
var p: Player

func _initialize() -> void: _run()

func turn(sec: float) -> void:
	for i in int(sec / DT):
		for j in 2: t.loader.step(DT * 0.5)
		p._process(DT)
		v.loading._process(DT)

## Looks at a place in the hull's own frame.
func at(q: Vector3, sec := 1.0) -> void:
	for i in int(sec / DT):
		var d: Vector3 = ((v.nodes.hull.global_transform as Transform3D) * q - p.cam.global_position).normalized()
		p.yaw = atan2(d.x, d.z)
		p.pitch = asin(d.y)
		turn(DT)

func _run() -> void:
	await process_frame
	Player.bind()
	var a := OS.get_cmdline_user_args()
	t = Tank.new().setup("tiger", Ground.flat(0.0), 5)
	root.add_child(t)
	t.place(0, 0, 0)
	t.set_physics_process(false)
	t.freeze = true
	v = TigerView.new().setup(t)
	root.add_child(v)
	p = Player.new().setup(t, v, null)
	root.add_child(p)
	p.set_process(false)
	p.set_physics_process(false)
	v.loading.set_process(false)
	for i in 3: await process_frame
	p.take(Player.Seat.LOADER)
	v.set_inside(true)
	v.light_inside(1.0, 0.0, 0.0)
	var l := t.loader
	var h := p.hands
	if a.is_empty() or a[0] == "-":
		# what he reaches: turret straight ahead and turned
		for deg: int in [0, 20, 45, 90, 135, 180, -45, -90, -135]:
			t.turret_yaw = deg_to_rad(deg)
			for i in 4: await process_frame
			p.take(Player.Seat.LOADER)
			var found := {}
			for b: String in l.racks.bins: if l.racks.bins[b].lid: l.racks.open(b, false)
			turn(2.0)
			for hi: String in ["rf", "rr", "bf", "br", "lf", "lr", "gun"]:
				var aims: Array[Vector3] = []
				if hi == "gun": aims.append(l.mouth())
				elif Stowage.COVER.has(hi): aims.append(Vector3(-0.978, 1.5, (Stowage.COVER[hi][2] + Stowage.COVER[hi][3]) * 0.5))
				elif Stowage.LID.has(hi): aims.append(Vector3(-0.8, Stowage.LID[hi][0], (Stowage.LID[hi][1] + Stowage.LID[hi][2]) * 0.5))
				if aims.size() > 0:
					at(aims[0], 1.5)
					found[hi] = h.what
					if h.what == "open":
						h.press()
						turn(1.8)
				if hi == "gun": continue
				var n := 0
				for c: Stowage.Cell in l.racks.cells:
					if c.bin != hi or c.kind == "" or not l.racks.loose(c): continue
					at(c.at * Vector3(0, 0, 0.3), 0.5)
					if h.what == "take" and h.cell == c: n += 1
				found[hi] = "%s rounds %d" % [found.get(hi, ""), n]
			print(deg, "  ", found)
		quit()
		return
	RenderingServer.render_loop_enabled = false      # needs --fixed-fps
	for what: String in a.slice(1):
		l.racks = Stowage.new(t.ammo, "AP")
		l.hands = ""
		l.chamber = "AP"
		v.loading._drawn = -1
		p.take(Player.Seat.LOADER)
		match what:
			"sit": at(Vector3(-0.2, 2.1, 0.6))
			"shut": at(Vector3(-0.978, 1.5, 0.6), 1.5)
			"half", "open", "rear", "close":
				var b := "rr" if what == "rear" else "rf"
				l.racks.open(b, true)
				at(Vector3(-0.978, 1.5, 0.75 if b == "rf" else -0.1), 0.45 if what == "half" else 2.0)
			"box":
				l.racks.open("bf", true)
				at(Vector3(-0.82, 1.1, 0.7), 2.0)
			"draw", "hold":
				l.racks.open("rf", true)
				at(Vector3(-0.978, 1.6, 0.6), 2.0)
				for c: Stowage.Cell in l.racks.cells: if c.bin == "rf" and c.kind == "AP" and l.hands == "" and l.racks.loose(c): l.take(c)
				if what == "draw": turn(0.4)
				else: at(l.mouth() + Vector3(0, 0.1, 0.3), 1.6)
			"ram", "breech":
				l.fired()
				l.breech_open()
				turn(1.0)
				if what == "ram":
					l.hands = "HE"
					at(l.mouth(), 1.0)
					l.load_gun()
					turn(0.36)
				else: at(l.mouth(), 1.0)
			"case":
				at(l.mouth() + Vector3(0, -0.1, -0.3), 1.0)
				l.fired()
				l.breech_open()
				turn(0.1)
		RenderingServer.render_loop_enabled = true
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/racks_%s.png" % [a[0], what])
		RenderingServer.render_loop_enabled = false
		print(what, ": ", h.what, " / ", h.hint, " eye ", p.cam.global_position)
	quit()
