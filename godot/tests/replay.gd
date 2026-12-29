extends SceneTree
## The kill cam against the reckoning, and pictures of it.
##   godot --headless --path . --fixed-fps 60 --script res://tests/replay.gd
##   godot --path . --fixed-fps 60 --script res://tests/replay.gd -- <folder> <target: t34|tiger> <seed> <moments...>
## A moment is a name out of Replay.marks_at with an offset: burst+0.3
const AT := {"t34": [[Vector3(-60, 2.6, 34), Vector3(-0.9, 2.1, 0.7)], [Vector3(-90, 2.6, 60), Vector3(-1.4, 1.2, -1.2)], [Vector3(30, 2.6, 110), Vector3(0.5, 2.1, 1.8)], [Vector3(70, 2.4, -20), Vector3(1.4, 1.1, 1.6)]],
	"tiger": [[Vector3(-70, 2.3, 30), Vector3(-1.5, 1.4, 0.4)], [Vector3(60, 2.3, -30), Vector3(1.0, 2.2, 0.2)], [Vector3(-40, 2.3, -70), Vector3(-1.5, 1.3, -1.6)]]}


var worst := 0.0
var most := 0                 ## lines the longest list takes below the picture


func _initialize() -> void: _go()


func _go() -> void:
	RenderingServer.render_loop_enabled = false      # needs --fixed-fps
	root.disable_3d = true
	var a := OS.get_cmdline_user_args()
	var z := Time.get_ticks_msec()
	seed(int(a[2]) if a.size() > 2 else 5)
	var m: Node = load("res://main.gd").new()
	m.menu.quality = 1
	m.menu.tank = "tiger"
	m.straight = true
	m.rehearsal = false
	root.add_child(m)
	while m.battle == null or m._busy: await process_frame
	var b: Battle = m.battle
	m.menu.films = 2
	print("готово за ", (Time.get_ticks_msec() - z) / 1000, " с")
	for i in 20: await physics_frame
	if a.size() > 1: await create_timer(1.0).timeout         # the sheet of the loading is off the screen
	paused = true
	var bad := 0
	var shown := 0
	var kinds := {}
	for id: String in ["t34", "tiger"] if a.size() < 2 else [a[1]]:
		var rounds := 40 if a.size() < 2 else 1
		for k in rounds:
			var t: Tank = b.foe if id == "t34" else b.own
			var v := Vitals.new(t.spec, RandomNumberGenerator.new())
			v.rng.seed = (int(a[2]) if a.size() > 2 else 0) * 100 + k
			t.fit(v)
			if t.loader != null: t.loader.racks = t.loader._stow()
			var way: Array = AT[id][(k + (int(a[2]) if a.size() > 2 else 0)) % AT[id].size()]
			var from: Vector3 = t.transform * (way[0] as Vector3)
			var to: Vector3 = t.transform * ((way[1] as Vector3) + (Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * 0.5 if a.size() < 2 else Vector3.ZERO))
			var who: Tank = b.own if id == "t34" else b.foe
			var type := "AP" if k % 3 else ("APHE" if who.spec.shells.has("APHE") else "AP")
			var shell: Dictionary = who.spec.shells[type].duplicate()
			shell.pen = 400.0      # it is what comes after the plate that is looked at here
			var s := {"life": Shells.LIFE - 14.0 / 120.0, "pos": to, "vel": (to - from).normalized() * shell.speed, "shell": shell, "type": type, "kind": shell.kind, "shooter": who, "path": PackedVector3Array(), "bounces": 0, "origin": from}
			for i in 14: s.path.append(from.lerp(to, i / 14.5))
			var hit := t.struck(from, to + s.vel * 0.002)
			if hit.is_empty(): continue
			hit.dist = from.distance_to(hit.point)
			hit.pen_mul = 1.0
			var before: Dictionary = v.record()
			var res := t.take(hit, shell, s.vel.normalized())
			var had: Variant = b.reel[-1] if not b.reel.is_empty() else null
			b._on_impact("tank", {"shell": s, "target": t, "hit": hit, "result": res, "point": hit.point, "normal": hit.normal, "dir": s.vel.normalized()})
			if b.reel.is_empty() or is_same(b.reel[-1], had):
				print("  фильма нет: ", hit.get("part", ""), " ", res.get("kind", res.get("result", res)))
				continue
			var f: Dictionary = b.reel[-1]
			m.replay.by_hand = true
			m.roll(b.reel.size() - 1)
			shown += 1
			bad += _check(m.replay, f, before, v, hit, s.vel.normalized()) + _words(m.words, m.replay)
			for n: Dictionary in m.replay.notes: kinds[n.key] = true
			if a.size() < 2:
				m._reel_ends()
				paused = true
				continue
			for what in a.slice(3):
				var part := what.split("+")
				var at: float = m.replay.marks_at[part[0]] + (float(part[1]) if part.size() > 1 else 0.0)
				while m.replay.t < at - 0.03: m.replay.step(0.03)
				for i in 2: await process_frame
				root.disable_3d = false
				RenderingServer.render_loop_enabled = true
				for i in 2: await process_frame
				root.get_texture().get_image().save_png("%s/reel_%s_%s_%s.png" % [a[0], id, a[2], what])
				RenderingServer.render_loop_enabled = false
				print("снято: ", what, " на ", (Time.get_ticks_msec() - z) / 1000, " с")
	print("показано попаданий: %d, видов поражённого: %d, расхождений с расчётом: %d, пробоина вдоль брони от точки попадания не дальше %.0f мм, строк в списке до %d" % [shown, kinds.size(), bad, worst * 1000.0, most])
	quit(1 if bad else 0)


## The list below the picture: no line runs into its neighbour or off the screen, on any screen.
func _words(w: Reel, r: Replay) -> int:
	var bad := 0
	var all := r.notes.filter(func(n: Dictionary) -> bool: return n.text != "")
	var was := w._u
	for screen: Vector2 in [Vector2(1920, 1080), Vector2(3440, 1440), Vector2(1280, 720), Vector2(1920, 1200)]:
		w._u = screen.y / 1080.0
		var room := screen.x - 120.0 * w._u
		var cols := w._columns(all, room)
		most = maxi(most, ceili(all.size() / float(cols.size())))
		for i in all.size():
			var n: Dictionary = all[i]
			var x := cols[i % cols.size()] + 44.0 * w._u + w._wide(n.text, 26, "book_bold" if n.bad > 0 else "book") + (w._wide(", " + n.sub, 25, "book") if n.sub != "" else 0.0)
			if x + 30.0 * w._u <= (cols[i % cols.size() + 1] if i % cols.size() + 1 < cols.size() else room + 30.0 * w._u): continue
			bad += 1
			print("  строка наезжает: ", n.text, ", ", n.sub, " на ", screen)
	w._u = was
	return bad


## Everything that is drawn is worked out once more from what the tank says about itself.
func _check(r: Replay, f: Dictionary, before: Dictionary, v: Vitals, hit: Dictionary, way: Vector3) -> int:
	var bad := 0
	var say := func(s: String) -> void: print("  расхождение: ", s)
	var pose: Transform3D = f.target.transform
	# the round: comes to the very point it struck, goes on along the same line
	var gap: float = (r.round_at(r.marks_at.touch - 0.0001)[0] as Vector3).distance_to(hit.point)
	if gap > 0.02:
		bad += 1
		say.call("снаряд у брони в %.0f мм от точки попадания" % (gap * 1000.0))
	for q: float in [0.2, 0.8, 1.4]:
		var p: Array = r.round_at(lerpf(r.marks_at.touch, r.marks_at.burst, q / 1.5))
		if p.is_empty(): continue
		var off: float = ((p[0] as Vector3) - hit.point).slide(way).length()
		if off > 0.003:
			bad += 1
			say.call("снаряд сошёл со своей прямой на %.1f мм" % (off * 1000.0))
	if r._hole:
		# it sits on the steel that is seen: the casting of the T-34's turret is up to 45 mm off the plate reckoned with
		var d: Vector3 = r._hole.global_position - hit.point
		var deep := absf(d.dot(hit.normal))
		worst = maxf(worst, d.slide(hit.normal).length())
		if d.slide(hit.normal).length() > 0.03 or deep > 0.045:
			bad += 1
			say.call("пробоина в %.0f мм от точки попадания, поперёк брони %.0f мм (%s, %s)" % [d.slide(hit.normal).length() * 1000.0, deep * 1000.0, f.target.id, hit.get("zone", "")])
	# every splinter ends on or in what it is said to have struck
	var stands: Dictionary = r._stand
	var a := v.a
	var named := {}
	for n: Dictionary in r.notes: named[n.key] = n
	for h: Dictionary in f.film.hits:
		var key: String = "crew_" + Anatomy.role_of(h.key) if h.kind == "crew" else h.key
		if not named.has(key):
			if h.kind == "crew" or int(v.works.state.get(h.key, 0)) > int(before.state.get(h.key, 0)):
				bad += 1
				say.call("не подписано: " + key)
			continue
		if not h.has("ray"): continue
		var at: Vector3 = pose.affine_inverse() * (named[key].at as Vector3)
		var ray: Dictionary = r._rays[h.ray]
		if not a.of.has(h.key) or h.gap > 0.0 or h.kind == "crew": continue
		var in_ := pose.affine_inverse() * ((ray.o as Vector3) + (ray.d as Vector3) * (float(h.t) + 0.004))
		var past := INF
		for q: Anatomy.Part in a.of[h.key]:
			var p := a.into(q.frame, in_, stands)
			if q.shape == Anatomy.Shape.BOX: past = minf(past, ((q.turn * (p - q.a)).abs() - q.b).max(Vector3.ZERO).length())
			else: past = minf(past, maxf(0.0, Anatomy.near(p, Vector3.UP, 0.0, q.a, q.b).y - q.r))
		if past > 0.01:
			bad += 1
			say.call("%s: точка в %.0f мм от него" % [h.key, past * 1000.0])
	# and nothing is left out or put in: men and machines as they are now
	var now: Dictionary = f.film.after
	for role: String in before.crew:
		var lost: bool = now.crew[role] <= 0.0 and before.crew[role] > 0.0
		var told: int = named["crew_" + role].bad if named.has("crew_" + role) else 0
		if (told > 0) != (now.crew[role] < before.crew[role]) or (told == 2) != lost:
			bad += 1
			say.call("%s: было %.2f, стало %.2f, написано %d" % [role, before.crew[role], now.crew[role], told])
	for u: String in now.state:
		if int(now.state[u]) <= int(before.state.get(u, 0)): continue
		if not named.has(u) or named[u].bad == 0:
			bad += 1
			say.call("не сказано, что разбито: " + u)
	return bad
