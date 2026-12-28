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
	l.did.connect(func(w: String, _at: Vector3) -> void: log_.append(w))
	var run := func(s: float) -> void:
		for i in int(s * 120.0): t._physics_process(1.0 / 120.0)
	run.call(2.0)
	same(t, "at the start")
	var n: int = t.ammo.AP
	for k in 9:
		t.try_fire()
		run.call(t.reload_total + 0.3)
	ok("nine rounds gone", t.ammo.AP == n - 9 and t.reload == 0.0 and l.chamber == "AP")
	same(t, "after nine rounds")
	print("     ", log_.slice(0, 8))
	t.orders.shell = "HE"
	run.call(1.0)
	run.call(t.reload + 0.2)
	ok("HE in the gun", l.chamber == "HE" and t.can_fire())
	same(t, "after the change to HE")
	# by hand
	l.sit(true)
	t.try_fire()
	run.call(3.0)
	ok("no round in by itself", not t.can_fire() and l.chamber == "" and l.wedge == 0.0)
	var c := l.racks.nearest("APCR", Vector3(-0.9, 1.4, 0.2))
	l.racks.open(c.bin, true)
	run.call(1.6)
	ok("cover open", l.racks.bins[c.bin].k == 1.0, c.bin)
	ok("taken", l.take(c) and not l.load_gun())
	run.call(1.0)
	ok("rammed", l.load_gun())
	run.call(1.2)
	ok("APCR ready", t.can_fire() and t.shell == "APCR" and l.wedge == 1.0)
	same(t, "by hand")
	ok("out again", l.unload())
	run.call(1.2)
	l.sit(false)
	run.call(2.4)
	ok("the man finishes it", t.can_fire(), l.chamber)
	same(t, "after the man")
	# all of them
	var shots := 0
	while shots < 95:
		var k := ""
		for s: String in t.ammo: if int(t.ammo[s]) > 0: k = s
		if k == "": break
		t.orders.shell = k
		run.call(0.1)
		run.call(t.reload + 0.1)
		if not t.try_fire(): break
		shots += 1
	ok("fired to the last round", t.ammo.values().max() == 0 and l.racks.total("AP") + l.racks.total("HE") + l.racks.total("APCR") == 0, "%d shots" % shots)
	print("BAD: %d" % bad if bad else "all good")
	quit(bad)
