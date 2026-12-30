extends SceneTree
## Fear builds up, wears off, tells on the work and is heard. What a crew goes through is played to it in a real battle.
## godot --headless --path godot --fixed-fps 30 --script res://tests/afraid.gd
var bad := 0
var said: Array = []
var waited := 0

func ok(what: String, yes: bool) -> void:
	print("  ", "ok  " if yes else "BAD ", what)
	if not yes: bad += 1

func _initialize() -> void: _run()

func _run() -> void:
	await process_frame
	Player.bind()
	seed(4)
	# the model by itself
	var f := Fear.new().setup(["commander", "gunner", "loader", "driver", "radio"], "", 7)
	var calm := [f.toll("loader", "load"), f.toll("gunner", "hand")]
	f.stir("tank")
	var first := f.most(["loader"])
	f.stir("nonpen")
	var second := f.most(["loader"])
	f.stir("pen")
	var third := f.most(["loader"])
	ok("fear of the loader: sees a tank %.2f, held hit %.2f, pierced %.2f" % [first, second, third], first < second and second < third and first > 0.0)
	ok("work at first %.2f/%.2f, then %.2f/%.2f times as long" % (calm + [f.toll("loader", "load"), f.toll("gunner", "hand")]), calm == [1.0, 1.0] and f.toll("loader", "load") > 1.15)
	for i in 60 * 90: f.step(1.0 / 60.0)
	ok("after 90 s of quiet %.2f" % f.most(["loader"]), f.most(["loader"]) < third * 0.3)
	var old := Fear.new().setup(["loader"], "old", 7)
	var new_ := Fear.new().setup(["loader"], "new", 7)
	for x: Fear in [old, new_]: x.stir("pen")
	ok("the same hit: old hand %.2f, first fight %.2f" % [old.of("loader"), new_.of("loader")], old.of("loader") < new_.of("loader") * 0.6)
	# in the battle
	var w: World = load("res://tests/bare.gd").new()
	root.add_child(w)
	w.setup()
	var b := Battle.new()
	root.add_child(b)
	b.setup(w, 5, 1, "t34")
	b.said.connect(func(t: String, _tone: String) -> void: said.append(t))
	for x: Bot in b.bots: x.asleep = 1e9
	for i in 30: await physics_frame
	var v := b.own.vitals
	var load0 := v.reload_time
	b._fright(b.own, "pen", 1.0)
	b._fright(b.own, "nonpen", 1.0)
	for i in 120 * 14: await physics_frame
	var heard := said.filter(func(t: String) -> bool: return Battle.cries().values().any(func(q: Array) -> bool: return q[1].any(func(z: Array) -> bool: return t.ends_with(z[2]))))
	ok("cries in 14 s: %s" % [heard], heard.size() >= 2)
	var mine: String = Battle.first_up(b.man(Player.ROLES[b.player.seat])) + ": "
	ok("nobody speaks for the one who plays (%s)" % mine, not heard.any(func(t: String) -> bool: return t.begins_with(mine)))
	b._fright(b.own, "pen", 1.0)
	for i in 5: await physics_frame
	ok("loading %.1f s, afraid %.1f s" % [load0, v.reload_time], v.reload_time > load0 * 1.1 and v.reload_time < load0 * 1.5)
	b._calm(b.own, "dead")
	b._calm(b.own, "dead")
	for i in 120 * 80: await physics_frame
	ok("in the quiet again %.1f s" % v.reload_time, v.reload_time < load0 * 1.03)
	said.clear()
	b._fright(b.own, "pen", 1.0)
	b.own.vitals.hurt("commander", 9.0)
	while b.player.dead < 0.0: await physics_frame
	said.clear()
	while b.player.dead >= 0.0 and b.own.alive() and waited < 1200:
		waited += 1
		await physics_frame
	heard = said.filter(func(t: String) -> bool: return Battle.cries().values().any(func(q: Array) -> bool: return q[1].any(func(z: Array) -> bool: return t.ends_with(z[2]))))
	ok("the man who is played is dead, dark for %.1f s: no cries (%s)" % [waited / 120.0, heard], heard.is_empty())
	print("afraid: bad ", bad)
	quit(bad)
