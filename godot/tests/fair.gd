extends SceneTree
## Whether whoever begins a free fight has the time to get to his place: he sits still where he has been put,
## and it is written down when each of the others could see him first, when he did, and when he fired.
## godot --headless --path godot --fixed-fps 30 --script res://tests/fair.gd -- <seed> <seconds> <how many of them> <tiger|t34: ours> [drives] [skill 0..2]

func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var secs := float(a[1])
	await process_frame
	Player.bind()
	seed(int(a[0]))
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	var b := Battle.new()
	root.add_child(b)
	if "skill" in b and a.size() > 5: b.set("skill", int(a[5]))
	b.setup(w, int(a[0]), int(a[2]), a[3])
	b.manned = false
	var mine: Bot = Bot.new(b.own, b.foes, b) if a.size() > 4 and a[4] == "drives" else null
	var line := {}
	var known := {}
	var shots := {}
	var ours := [INF]
	var end := [INF, ""]
	b.own.fired.connect(func(_r: Dictionary) -> void: ours[0] = minf(ours[0], b.clock))
	for f: Tank in b.foes: f.fired.connect(func(_r: Dictionary) -> void: (shots.get_or_add(f, []) as Array).append(b.clock))
	var eye := b.own.turret_transform() * Vector3(0, 1.1, 0)
	var at_start := b.foes.filter(func(f: Tank) -> bool: return b.sees(eye, Crew.middle(f))).size()
	var far: Array = b.foes.map(func(f: Tank) -> int: return int(f.position.distance_to(b.own.position)))
	var next := 0.0
	while b.clock < secs and end[0] == INF:
		await physics_frame
		if mine != null and not b.over: mine.step(1.0 / 120.0)
		if not b.own.alive(): end = [b.clock, b.own.vitals.why]
		elif b.over: end = [b.clock, "won"]
		if b.clock < next: continue
		next += 0.25
		for q: Bot in b.bots:
			if not q.me.alive(): continue
			var s: Crew.Sight = q.crew.sights[b.own]
			if s.seen and not line.has(q.me): line[q.me] = [b.clock, int(q.me.position.distance_to(b.own.position))]
			if s.known() and not known.has(q.me): known[q.me] = [b.clock, int(q.me.position.distance_to(b.own.position))]
	var firsts: Array = shots.values().map(func(l: Array) -> float: return l[0])
	firsts.sort()
	var salvo := 0
	for t: float in firsts: if t - float(firsts[0]) < 8.0: salvo += 1
	print("FAIR ", JSON.stringify({"seed": int(a[0]), "own": a[3], "foes": b.foes.size(), "far": far, "inview": at_start, "line": line.values(), "known": known.values(), "fired": firsts.map(func(t: float) -> float: return snappedf(t, 0.1)), "salvo": salvo, "ours": ours[0] if ours[0] < INF else -1.0, "end": end[0] if end[0] < INF else -1.0, "why": end[1]}))
	quit()
