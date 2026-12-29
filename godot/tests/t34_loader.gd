extends SceneTree
## The loader of the T-34-85: every round is somewhere, the time is that of the trials, what
## he can reach goes with the turret; and, with a folder, pictures of his place.
## godot --headless --path godot --fixed-fps 120 --script res://tests/t34_loader.gd
## godot --path godot --fixed-fps 60 --script res://tests/t34_loader.gd -- <folder> <moment...>
const DT := 1.0 / 60.0
var bad := 0
var t: Tank
var v: T34View
var p: Player

func _initialize() -> void: _run()

func ok(what: String, yes: bool, more := "") -> void:
	if not yes: bad += 1
	print("ok   " if yes else "BAD  ", what, " ", more)

func sum(k: String) -> int:
	return t.loader.racks.total(k) + (1 if t.loader.chamber == k else 0) + (1 if t.loader.hands == k else 0)

func same(when: String) -> void:
	for k: String in t.ammo: ok("%s: %s" % [when, k], sum(k) == int(t.ammo[k]), "%d in the tank, %d counted" % [t.ammo[k], sum(k)])

func run(s: float) -> void:
	for i in int(round(s * 120.0)): t._physics_process(1.0 / 120.0)

func fresh(seed_: int) -> void:
	if t != null: t.free()
	t = Tank.new().setup("t34", Ground.flat(0.0), seed_)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.set_physics_process(false)

func _run() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	if a.size() > 1:
		await _pictures(a)
		quit()
		return
	_places()
	_times()
	_by_hand()
	await _reach()
	print("BAD: %d" % bad if bad else "the T-34's loader does his work")
	quit(1 if bad else 0)


## The rounds stand where the workshop put them, and none lies in another.
func _places() -> void:
	fresh(5)
	var r: StowageT34 = t.loader.racks
	same("at the start")
	ok("sixty places", r.cells.size() == 60 and r.count("bustle") + r.count("wall") == 19, "%d, in the turret %d" % [r.cells.size(), r.count("bustle") + r.count("wall")])
	var least := INF
	for i in r.cells.size(): for j in i:
		var c := r.cells[i].at
		var o := r.cells[j].at
		var q := Geometry3D.get_closest_points_between_segments(c.origin, c * Vector3(0, 0, 0.985), o.origin, o * Vector3(0, 0, 0.985))
		least = minf(least, q[0].distance_to(q[1]))
	ok("none lies in another", least > 0.100, "nearest axes %.3f m" % least)
	# the model's own rounds
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(T34View.DIR + "museum.json"))
	var far := 0.0
	var turn_ := 0.0
	for k: String in ["round_tur_ap", "round_tur_he", "round_hull_ap", "round_hull_he"]:
		for q: Array in m.parts[k].at:
			var w := TigerView._place(q)
			var best: Stowage.Cell = null
			for c: Stowage.Cell in r.cells: if best == null or c.at.origin.distance_to(w.origin) < best.at.origin.distance_to(w.origin): best = c
			far = maxf(far, best.at.origin.distance_to(w.origin))
			turn_ = maxf(turn_, rad_to_deg(best.at.basis.z.angle_to(-w.basis.z)))
	ok("where the model has them", far < 0.006 and turn_ < 1.0, "%.4f m, %.2f degrees" % [far, turn_])
	for k: String in ["AP", "HE", "APHE"]:
		t.shell = k
		var s := StowageT34.new(t.ammo, k)
		ok("with %s in the gun" % k, s.total(k) == int(t.ammo[k]) - 1 and s.total("AP") + s.total("HE") + s.total("APHE") == 59)


## The man's own time is what the tank was given, to the hundredth: quick, spread, later.
func _times() -> void:
	fresh(5)
	run(2.0)
	var l: Dictionary = t.spec.load
	var log_ := []
	t.loader.did.connect(func(w: String, _at: Vector3) -> void: log_.append(w))
	var out := []
	for i in 28:
		if i == 15: t.orders.shell = "HE"
		var fired_ := t.try_fire()
		var want := t.reload
		var s := 0.0
		while not t.can_fire() and s < 60.0:
			run(1.0 / 120.0)
			s += 1.0 / 120.0
		out.append([fired_, want, s, t.loader.chamber, t.shell])
	var worst := 0.0
	for q: Array in out: worst = maxf(worst, absf(float(q[2]) - float(q[1])))
	ok("as long as the tank is told", worst < 0.03, "at worst %.3f s off" % worst)
	ok("every one fired and the right one in", out.all(func(q: Array) -> bool: return q[0] and q[3] == q[4]))
	var early := out.slice(0, 19).map(func(q: Array) -> float: return q[2])
	var late := out.slice(19).map(func(q: Array) -> float: return q[2])
	ok("the first ones", early.min() > float(l.quick) - 0.1 and early.max() < float(l.quick) + float(l.spread) + 0.4, "%.1f to %.1f s" % [early.min(), early.max()])
	ok("the later ones", late.min() > float(l.quick) + float(l.later) - 0.1, "%.1f to %.1f s" % [late.min(), late.max()])
	print("     ", log_.slice(0, 8), " ... ", log_.slice(-6))
	same("after 28 rounds")
	ok("and then a box was opened", log_.has("open"))
	var r: StowageT34 = t.loader.racks
	ok("the turret's own went first", r.count("wall") == 0 and r.count("bustle") <= 1, "wall %d, bustle %d" % [r.count("wall"), r.count("bustle")])

	# and just what it was before anyone counted his rounds, shot for shot
	fresh(5)
	t.loader = null
	run(2.0)
	var before := []
	for i in 28:
		if i == 15: t.orders.shell = "HE"
		t.try_fire()
		var s := 0.0
		while not t.can_fire() and s < 60.0:
			run(1.0 / 120.0)
			s += 1.0 / 120.0
		before.append(s)
	var apart := 0.0
	for i in 28: apart = maxf(apart, absf(float(out[i][2]) - float(before[i])))
	ok("no longer and no shorter than without him", apart < 0.01, "at most %.3f s apart" % apart)

func _by_hand() -> void:
	fresh(7)
	var l: LoaderT34 = t.loader
	var r: StowageT34 = l.racks
	run(2.0)
	l.sit(true)
	t.try_fire()
	run(0.8)
	ok("the breech stands open", l.wedge == 0.0 and l.chamber == "" and l.spent < 0.5)
	var c := r.nearest("AP", l._cost)
	ok("out of the bustle", c.bin == "bustle" and l.take(c), c.bin)
	run(l.draw + 0.05)
	if l.spent < LoaderT34.CLEAR: ok("the case is still in the way", not l.load_gun())
	run(maxf(0.0, LoaderT34.CLEAR - l.spent) + 0.05)
	ok("rammed", l.load_gun())
	run(1.0)
	ok("ready", t.can_fire() and l.wedge == 1.0 and l.chamber == "AP")
	same("by hand")
	ok("nobody hands him any", not l.ask())
	# a box: the mat, the lid, layer by layer
	var low: Stowage.Cell
	var top: Stowage.Cell
	for q: Stowage.Cell in r.cells: if q.bin == "f2" and q.col == 0:
		if q.row == 0: low = q
		if q.row == 2: top = q
	r.open("f2", true)
	run(1.5)
	ok("the box is open", r.bins.f2.k == 1.0)
	ok("not from under another", not l.take(low))
	ok("the upper one", l.take(top) and l.hands == "HE")
	run(l.draw + 0.05)
	r.open("f4", true)
	run(1.0)
	ok("the first lid shuts before the next one opens", r.bins.f2.k < 0.4 and r.bins.f4.k < 0.3, "%.2f %.2f" % [r.bins.f2.k, r.bins.f4.k])
	ok("put back", l.put_back(top) and l.hands == "")
	same("after the box")
	# the turret goes round and takes its rounds along; the far box he cannot reach
	var in_t: Stowage.Cell = r.cells[0]
	var was := l.where(in_t).origin
	t.turret_yaw = PI * 0.5
	var is_ := l.where(in_t).origin
	ok("the bustle goes with the turret", absf(is_.distance_to(StowageT34.AXIS) - was.distance_to(StowageT34.AXIS)) < 1e-4 and is_.distance_to(was) > 1.0)
	var m := l.mouth()
	var g := t.gun_transform()
	var off := (t.transform * (m + Vector3(T34View.OFFSET.hull)) - g.origin).cross(g.basis.z).length()
	ok("the breech lies on the bore", off < 0.01, "%.4f m off" % off)
	for deg: int in [0, 45, 90, 135, 180, -135, -90, -45]:
		t.turret_yaw = deg_to_rad(deg)
		var can := []
		for b: String in StowageT34.BOX: if l.near_box(b): can.append(b)
		for b: String in StowageT34.STAND: for q: Stowage.Cell in r.cells: if q.bin == b and q.col == 0 and l.near(q): can.append(b)
		print("     turret ", deg, ": ", can)
		ok("something of the floor within reach at %d" % deg, can.size() >= 2)
	t.turret_yaw = 0.0
	# he gets up: the man goes on where the person left off
	t.try_fire()
	run(1.2)
	l.sit(false)
	run(9.0)
	ok("the man finishes it", t.can_fire() and l.chamber != "", l.chamber)
	same("after the man")


func turn(sec: float) -> void:
	for i in maxi(1, int(sec / DT)):
		for j in 2: t.loader.step(DT * 0.5)
		p._process(DT)
		v._process(DT)
		v.dials._process(DT)
		v.loading._process(DT)


## Looks at a place in the hull's own frame.
func at(q: Vector3, sec := 1.0) -> void:
	for i in maxi(1, int(sec / DT)):
		var d: Vector3 = ((v.nodes.hull.global_transform as Transform3D) * q - p.cam.global_position).normalized()
		p.yaw = atan2(d.x, d.z)
		p.pitch = asin(d.y)
		turn(DT)


func _sit() -> void:
	Player.bind()
	fresh(5)
	t.freeze = true
	v = T34View.new().setup(t)
	root.add_child(v)
	p = Player.new().setup(t, v, null)
	p.hands = Hands.of(t)
	root.add_child(p)
	for n: Node in [v, v.dials, v.loading, p]: n.set_process(false)
	p.set_physics_process(false)
	for i in 3: await process_frame
	p.take(Player.Seat.LOADER)
	v.set_inside(true)
	v.light_inside(1.0, 0.0, 0.0)


## What a person finds where he looks, turret straight and turned.
func _reach() -> void:
	await _sit()
	var l: LoaderT34 = t.loader
	var h := p.hands
	ok("hands that know this tank", h is HandsT34)
	for deg: int in [0, 90, 180, -90]:
		t.turret_yaw = deg_to_rad(deg)
		v._snap()
		v._snap()
		p.take(Player.Seat.LOADER)
		turn(0.5)
		var found := {}
		for b: String in StowageT34.TITLES:
			var n := 0
			var all := 0
			if StowageT34.BOX.has(b):
				if not l.near_box(b): continue
				var q: Array = StowageT34.BOX[b]
				for x: float in [0.5, 0.2, 0.8, 0.05, 0.95]:
					at(Vector3(lerpf(q[0], q[1], x), StowageT34.TOP, (float(q[2]) + float(q[3])) * 0.5), 1.0)
					if h.what == "open" and h.bin == b: break
				if h.what != "open" or h.bin != b:
					found[b] = "shut to him"
					continue
				h.press()
				turn(2.6)
			for c: Stowage.Cell in l.racks.cells:
				if c.bin != b or c.kind == "" or not l.racks.loose(c) or not l.near(c): continue
				all += 1
				for z: float in [0.15, 0.45, 0.75, 0.02, 0.9]:
					at(l.where(c) * Vector3(0, 0, z), 0.5)
					if h.what == "take" and h.cell == c: break
				if h.what == "take" and h.cell == c: n += 1
			if all > 0: found[b] = "%d of %d" % [n, all]
			if StowageT34.BOX.has(b):
				l.racks.open(b, false)
				turn(1.4)
		at(l.mouth(0.02), 1.0)
		found.gun = h.hint
		print("     ", deg, "  ", found)
		ok("the turret's own at %d" % deg, found.get("bustle", "") == "4 of 4" and found.get("wall", "") == "4 of 4")
		ok("a box of the floor at %d" % deg, StowageT34.BOX.keys().any(func(b: String) -> bool: return String(found.get(b, "")).begins_with("2 of")))


func _pictures(a: PackedStringArray) -> void:
	await _sit()
	var l: LoaderT34 = t.loader
	RenderingServer.render_loop_enabled = false      # needs --fixed-fps
	for what: String in a.slice(1):
		l.racks = StowageT34.new(t.ammo, "AP")
		l.hands = ""
		l.chamber = "AP"
		l.wedge = 1.0
		l.shut = true
		l.spent = INF
		t.turret_yaw = 0.0
		v._snap()
		v._snap()
		p.take(Player.Seat.LOADER)
		var f2 := Vector3(0.10, 0.70, 0.68)
		match what:
			"sit": at(Vector3(-0.1, 2.0, 1.2))
			"bustle": at(Vector3(-0.15, 2.06, -0.45), 1.5)
			"wall": at(Vector3(-0.68, 2.03, 0.05), 1.5)
			"floor": at(f2, 1.5)
			"mat", "open", "taken", "f1", "f3", "f4", "f5", "side":
				var b := what if what in StowageT34.BOX else "f2"
				l.racks.open(b, true)
				var q: Array = StowageT34.BOX[b]
				at(Vector3(clampf(-0.15, q[0], q[1]), 0.72, (float(q[2]) + float(q[3])) * 0.5), 0.6 if what == "mat" else 2.2)
				if what == "taken":
					for c: Stowage.Cell in l.racks.cells: if c.bin == b and c.kind != "" and (c.row == 2 or c.col == 0 and c.row == 1): c.kind = ""
					l.racks.version += 1
					turn(0.1)
			"draw", "swing", "hold":
				at(Vector3(-0.15, 2.06, -0.45), 1.5)
				for c: Stowage.Cell in l.racks.cells: if c.bin == "bustle" and c.row == 2 and c.col == 0: l.take(c)
				if what == "draw": turn(0.36)
				elif what == "swing": turn(0.62)
				else: at(l.mouth() + Vector3(0, 0.1, 0.3), 1.6)
			"lift":
				l.racks.open("f2", true)
				at(f2, 2.2)
				for c: Stowage.Cell in l.racks.cells: if c.bin == "f2" and c.row == 2 and c.col == 0: l.take(c)
				turn(0.8)
			"case", "leans", "breech", "nose", "ram":
				at(l.mouth(), 1.0)
				l.fired()
				l.breech_open()
				if what == "case": turn(0.10)
				elif what == "leans": turn(0.45)
				else: turn(1.5)
				if what in ["nose", "ram"]:
					l.hands = "HE"
					at(l.mouth(), 0.6)
					l.load_gun()
					turn(0.24 if what == "nose" else 0.40)
		RenderingServer.render_loop_enabled = true
		for i in 3: await process_frame
		root.get_texture().get_image().save_png("%s/t34_load_%s.png" % [a[0], what])
		RenderingServer.render_loop_enabled = false
		print(what, ": ", p.hands.what, " / ", p.hands.hint, " eye ", p.cam.global_position)
