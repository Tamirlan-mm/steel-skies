extends SceneTree
## The loader's work without a picture: every round is somewhere, the gun fires what he
## put in, and what he took is missing from its place.
## godot --headless --path godot --fixed-fps 120 --script res://tests/loader.gd
var bad := 0

func _initialize() -> void: _run()

func ok(what: String, yes: bool, more := "") -> void:
	if not yes: bad += 1
	print("ok   " if yes else "BAD  ", what, " ", more)

func sum(t: Tank, k: String) -> int:
	return t.loader.racks.total(k) + (1 if t.loader.chamber == k else 0) + (1 if t.loader.hands == k else 0)

func same(t: Tank, when: String) -> void:
	for k: String in t.ammo: ok("%s: %s" % [when, k], sum(t, k) == int(t.ammo[k]), "%d in the tank, %d counted" % [sum(t, k), t.ammo[k]])

func _run() -> void:
	await process_frame
	var t := Tank.new().setup("tiger", Ground.flat(0.0), 5)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.set_physics_process(false)
	var l := t.loader
	var log_: Array = []
	t.event.connect(func(w: String, q: Dictionary) -> void: if w not in ["loaded"]: print("     event ", w, " ", q))
	l.did.connect(func(w: String, _at: Vector3) -> void: log_.append(w))
	var run := func(s: float) -> void:
		for i in int(s * 120.0): t._physics_process(1.0 / 120.0)
	run.call(2.0)
	same(t, "at the start")
	var n: int = t.ammo.AP
	for k in 9:
		t.try_fire()
		run.call(0.2)
		while not t.can_fire() and t.alive(): run.call(0.1)
	ok("nine rounds gone", t.ammo.AP == n - 9 and t.reload == 0.0 and l.chamber == "AP")
	same(t, "after nine rounds")
	print("     ", log_.slice(0, 8))
	# another kind is called for with a round in the gun: it stays, and the other comes next
	for k: String in ["HE", "APCR", "HE"]:
		t.orders.shell = k
		run.call(4.0)
		ok("AP stays in the gun when %s is called for" % k, l.chamber == "AP" and t.shell == "AP" and t.can_fire() and l.wedge == 1.0)
	same(t, "after the calls")
	n = t.ammo.HE
	ok("AP goes out", t.try_fire() and int(t.ammo.HE) == n)
	run.call(4.0)
	run.call(t.reload + 0.2)
	ok("HE in the gun", l.chamber == "HE" and t.can_fire())
	same(t, "after the change to HE")
	# with the gun still empty he may be sent for another kind, and not once it is on its way in
	t.try_fire()
	run.call(1.0)
	t.orders.shell = "APCR"
	run.call(0.1)
	ok("sent for another", t.shell == "APCR" and not t.chambered())
	run.call(2.5)                # by then he knows how long this one will take him
	run.call(t.reload - 0.45)
	var held := t.shell
	if l.ram < 0.0: run.call(0.1)
	t.orders.shell = "AP"
	run.call(0.1)
	ok("too late", t.shell == held and t.chambered(), "ram %.2f, chamber '%s'" % [l.ram, l.chamber])
	run.call(1.5)
	ok("APCR in the gun", l.chamber == "APCR" and t.can_fire())
	same(t, "after the change on the way")
	# by hand
	l.sit(true)
	t.try_fire()
	run.call(3.0)
	ok("no round in by itself", not t.can_fire() and l.chamber == "" and l.wedge == 0.0)
	var c := l.racks.nearest("APCR", l._cost)
	l.racks.open(c.bin, true)
	run.call(1.6)
	ok("cover open", l.racks.bins[c.bin].k == 1.0, c.bin)
	ok("taken", l.take(c) and not l.load_gun())
	run.call(l.draw + 0.1)
	ok("rammed", l.load_gun())
	run.call(1.2)
	ok("APCR ready", t.can_fire() and t.shell == "APCR" and l.wedge == 1.0)
	same(t, "by hand")
	var shut_ := l.racks.nearest("HE", l._cost)
	l.racks.open(shut_.bin, true)
	run.call(1.6)
	ok("another in his arms", l.take(shut_))
	run.call(l.draw + 0.1)
	ok("no second one into a loaded gun", not l.load_gun() and l.chamber == "APCR")
	t.try_fire()
	run.call(1.2)
	l.sit(false)
	run.call(2.4)
	ok("the man finishes it", t.can_fire() and l.chamber == "HE", l.chamber)
	same(t, "after the man")
	# the far places by hand: the left box, the box under the floor, the driver's
	l.sit(true)
	run.call(0.5)
	t.try_fire()
	l.racks.open("lf", true)
	run.call(2.0)
	l.racks.open("gf", true)
	run.call(0.6)
	ok("the cover makes way first", l.racks.bins.lf.k < 0.5 and l.racks.bins.gf.k < 0.4, "%.2f %.2f" % [l.racks.bins.lf.k, l.racks.bins.gf.k])
	run.call(1.5)
	ok("left box open", l.racks.bins.gf.k == 1.0 and l.racks.bins.lf.k == 0.0)
	var beside := l.racks.count("k")
	ok("asked", l.ask() and not l.ask(), "%d" % beside)
	run.call(Loader.HANDED + 1.2)
	ok("handed", l.hands == "AP" and l.racks.count("k") == beside - 1)
	same(t, "from the driver")
	ok("only with free hands", not l.ask())
	ok("rammed", l.load_gun())
	run.call(1.2)
	t.speed = 3.0
	ok("not on the move", not l.ask())
	t.speed = 0.0
	ok("standing again", l.driver_free() and l.chamber == "AP")
	for deg: int in [0, 10, -10, 20, 45, 90, 180, -20, -45]:
		var n_ := 0
		for q: Stowage.Cell in l.racks.cells: if q.bin == "floor" and Stowage.under(Stowage.grip(q), deg_to_rad(deg)): n_ += 1
		ok("hatch at %d" % deg, (n_ > 0) == (absi(deg) <= 15), "%d of 6 under it" % n_)
	# the time a round takes a person to draw out, by how deep it lies
	run.call(1.0)
	t.try_fire()
	run.call(1.0)
	l.racks.open("rf", false)
	l.racks.open("bf", true)
	run.call(2.0)
	for row: int in [3, 2, 1, 0]:
		for q: Stowage.Cell in l.racks.cells:
			if q.bin != "bf" or q.row != row or q.kind == "": continue
			ok("draws round %d of the box" % (4 - row), l.take(q))
			var s := 0.0
			while l.taking > 0.0:
				run.call(1.0 / 120.0)
				s += 1.0 / 120.0
			ok("in the time of the trials", absf(s / (Loader.TAKE + maxf(0.0, Loader.BOX[3 - row])) - 1.0) < 0.07, "%.1f s" % s)       # the air is not clean
			if row > 0: l.put_back(q)
			q.kind = ""
			if row > 0: t.ammo.AP -= 1
	ok("rammed", l.load_gun())
	run.call(1.2)
	same(t, "after the box")
	l.sit(false)
	run.call(1.0)
	# all of them, with the hatches open: shut in with the gas of eighty rounds the crew dies
	for who: String in ["commander", "loader"]: t.hatches.open(who, true)
	var shots := 0
	var longest := [0.0, "", 0]
	while shots < 95:
		var k := ""
		for s: String in t.ammo: if int(t.ammo[s]) > 0: k = s
		if k == "": break
		t.orders.shell = k
		var took := 0.0
		while took < 60.0 and not t.can_fire():
			run.call(0.1)
			took += 0.1
		if took > longest[0]: longest = [took, k, shots]
		if not t.try_fire(): break
		shots += 1
	ok("fired to the last round", t.ammo.values().max() == 0 and l.racks.total("AP") + l.racks.total("HE") + l.racks.total("APCR") == 0, "%d shots" % shots)
	var left := []
	for q: Stowage.Cell in l.racks.cells: if q.kind != "": left.append([q.bin, q.row, q.col, q.kind, snappedf(l.extra(q), 0.1)])
	print("     left ", left, " ammo ", t.ammo, " hands '", l.hands, "' chamber '", l.chamber, "' step ", l._step, " reload ", t.reload, " passing ", l.passing, " ram ", l.ram, " wedge ", l.wedge, " taking ", l.taking, " alive ", t.alive(), " at ", t.position)
	print("     the longest wait %.1f s, %s, shot %d" % longest)
	print("BAD: %d" % bad if bad else "all good")
	quit(bad)
