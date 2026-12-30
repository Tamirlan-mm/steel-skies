extends SceneTree
## What a machine gun does, and that it does the same to everybody: nothing to armour, cracks to the glass behind a
## slit, a wound to a head out of the hatch; whoever is under it ducks and comes up again; every hit is heard, on what
## it struck; and the others fire at a head as one may fire at theirs.
## godot --headless --path godot --fixed-fps 60 --script res://tests/bullets.gd -- <tiger|t34, one's own> [seed]
var bad := 0
var b: Battle
var heard := {}

func ok(what: String, yes: bool) -> void:
	print("  ", "ok  " if yes else "BAD ", what)
	if not yes: bad += 1

func _initialize() -> void: _run()

func wait(s: float) -> void:
	for i in int(s * 120.0): await physics_frame

## One bullet that comes to `at` along `d`, from 40 m off; as if out of that tank's gun.
func bullet(by: Tank, at: Vector3, d: Vector3) -> void:
	b._on_bullet({"pos": at - d * 40.0 + Vector3.UP * 0.5 * 9.8 * pow(40.0 / 800.0, 2.0), "dir": d, "speed": 800.0, "shooter": by, "gun": "coax"})

func _count(n: Node) -> void:
	if not n is AudioStreamPlayer3D: return
	for k: String in b.sound._bank:
		if (n as AudioStreamPlayer3D).stream in b.sound._bank[k]: heard[k] = int(heard.get(k, 0)) + 1

func sum(t: Tank) -> float:
	var s := 0.0
	for r: String in t.vitals.crew: s += float(t.vitals.crew[r])
	return s

func _run() -> void:
	await process_frame
	Player.bind()
	var a := OS.get_cmdline_user_args()
	var kind: String = a[0] if a.size() > 0 else "tiger"
	seed(int(a[1]) if a.size() > 1 else 4)
	var w: World = load("res://tests/bare.gd").new()
	root.add_child(w)
	w.setup()
	b = Battle.new()
	root.add_child(b)
	b.setup(w, 5, 1, kind)
	b.sound.child_entered_tree.connect(_count)
	b.own_view.frames.hull.child_entered_tree.connect(_count)
	for x: Bot in b.bots: x.asleep = 1e9
	await wait(0.5)
	var bot: Bot = b.bots[0]
	var own := b.own
	for g: String in ["plate", "in", "glass", "earth", "wood"]: ok("recordings of bullet_%s: %d" % [g, b.sound._bank.get("bullet_" + g, []).size()], b.sound._bank.has("bullet_" + g))
	ok("both commanders ride with their heads out", own.head() != Vector3.INF and bot.me.head() != Vector3.INF)
	var told := []
	physics_frame.connect(func() -> void: bot.asleep = 1e9)      # he is roused by the first bullet, but is to stand still here
	for t: Tank in [own, bot.me]:
		var by: Tank = bot.me if t == own else own
		var name_ := "own" if t == own else "the other"
		print(name_, " (", t.id, ")")
		if t == own: b.player.take(Player.Seat.GUNNER)
		# armour: low on the sides and all round the hull
		var before := sum(t)
		heard.clear()
		var n := 0
		var c := t.position + Vector3.UP * 1.15
		for i in 240:
			var d := Vector3(sin(i * 0.37), 0.0, cos(i * 0.37))
			bullet(by, c + Vector3(0, 0.35 * sin(i * 1.7), 0), d)
			n += 1
			if i % 20 == 19: await wait(0.15)
		await wait(4.0)          # from far off it takes its time
		var outside := int(heard.get("bullet_plate", 0)) + int(heard.get("bullet_glass", 0)) / (2 if t == own else 1) + int(heard.get("bullet_earth", 0))
		ok("%d bullets on the hull: the crew %.2f of %.2f, broken %s, all of it goes: %s" % [n, sum(t), before, t.vitals.fittings.state, t.vitals.works.can_go()], sum(t) == before and t.vitals.works.can_go() and t.vitals.works.gun_ok)
		ok("each one heard: %s" % [heard], outside <= n and outside >= n - 8)      # a few go by over the low hull
		ok("inside as well only in one's own tank", (int(heard.get("bullet_in", 0)) >= n * 0.9) == (t == own))
		ok("he has ducked, afraid %.2f" % b.crew_of(t).fear.most(t.vitals.roles), t.head() == Vector3.INF and b.crew_of(t).fear.most(t.vitals.roles) > 0.05 and b.crew_of(t).fear.most(t.vitals.roles) < 0.5)
		var s := 0
		while t.head() == Vector3.INF and s < 60:
			s += 1
			await wait(1.0)
		ok("and is up again after %d s of quiet" % s, s > 5 and s < 40)
		# the slits: from which side can each one be found, and does it break?
		var got := {}
		var f := t.vitals.fittings
		for key: String in f.of:
			var q: Array = f.of[key]
			if not q[0] in ["glass", "sight"]: continue
			var spot: Vector3 = t.transform * (t.vitals.a.pivot + (q[2] as Vector3).rotated(Vector3.UP, t.turret_yaw) if q[1] else q[2])
			got[key] = 0
			for i in 48:
				var y := TAU * i / 24.0
				var d := Vector3(sin(y), -0.06 if i > 23 else 0.0, cos(y)).normalized()
				var h := t.struck(spot - d * 40.0, spot + d * 8.0)
				if not h.is_empty() and f.behind(h) == key: got[key] += 1
		ok("ways of 48 that lead to each glass: %s" % [got], got.values().all(func(x: int) -> bool: return x > 0 and x <= 28))
		f.state.clear()
		var key0 := "glass_0"
		var g: Array = f.of[key0]
		var at: Vector3 = t.transform * (t.vitals.a.pivot + (g[2] as Vector3).rotated(Vector3.UP, t.turret_yaw) if g[1] else g[2])
		var way := Vector3.ZERO
		for i in 48:
			var y := TAU * i / 48.0
			var h := t.struck(at - Vector3(sin(y), 0, cos(y)) * 40.0, at)
			if not h.is_empty() and f.behind(h) == key0: way = Vector3(sin(y), 0, cos(y))
		heard.clear()
		var shots := 0
		while f.how(key0) < 2 and shots < 40:
			shots += 1
			bullet(by, at, way)
			await wait(0.1)
		await wait(5.0)
		ok("glass broken after %d bullets, heard %s" % [shots, heard], f.how(key0) == 2 and int(heard.get("bullet_glass", 0)) >= shots)
		# a head
		s = 0
		while t.head() == Vector3.INF and s < 60:
			s += 1
			await wait(1.0)
		var was: float = t.vitals.crew.commander
		var man_: int = t.vitals.fallen
		bullet(by, t.head(), -t.turret_transform().basis.x)
		await wait(0.2)
		ok("one bullet at the head: the commander %.2f, before %.2f" % [t.vitals.crew.commander, was], t.vitals.crew.commander < was or t.vitals.fallen > man_)
		# how many of a burst that strays find him, from far off
		var hits := 0
		var r := RandomNumberGenerator.new()
		r.seed = 9
		t.vitals.crew.commander = 1.0
		t.hatches.out.commander = true
		var hd := t.head()
		for i in 4000:
			var d := Vector3(sin(i * 0.7), 0, cos(i * 0.7))
			var p := hd + d.cross(Vector3.UP) * r.randfn(0.0, 0.5) + Vector3.UP * r.randfn(0.0, 0.5)
			var m := t.bared(p - d * 30.0, p + d * 5.0)
			var h := t.struck(p - d * 30.0, p + d * 5.0)
			if m.get("role", "") != "" and (h.is_empty() or m.t < h.t): hits += 1
		told.append(hits / 40.0)
	ok("a burst that strays half a metre finds him with %.1f%% of its bullets here, %.1f%% there" % told, told[0] > 1.0 and told[1] > 1.0)
	# his lid
	var tp := own.turret_transform()
	own.hatches.out.commander = true
	own.vitals.crew.commander = 1.0
	own.hatches.k.cupola_lid = 1.0
	var lid: Array = Hatches.SHIELD[own.id]
	var ahead := (tp.basis * (lid[2] as Vector3 * Vector3(1, 0, 1))).normalized()
	var o2 := own.head() - Vector3.UP * 0.05
	ok("a man behind his open lid: from %s" % [["ahead", "astern"].map(func(k: String) -> String: return k + " " + str(own.bared(o2 + ahead * (20.0 if k == "ahead" else -20.0), o2).get("role", "nobody")))], own.bared(o2 + ahead * 20.0, o2).get("role", "x") == "" and own.bared(o2 - ahead * 20.0, o2).get("role", "") == "commander")
	# earth
	heard.clear()
	for i in 10: bullet(own, w.at(own.position.x + 30 + i, own.position.z) if w.has_method("at") else Vector3(own.position.x + 30 + i, w.ground.height(own.position.x + 30 + i, own.position.z), own.position.z), Vector3(0.0, -0.3, 0.95).normalized())
	await wait(0.6)
	ok("into the ground: %s" % [heard], int(heard.get("bullet_earth", 0)) == 10)
	print("  bad: ", bad)
	quit(1 if bad else 0)
