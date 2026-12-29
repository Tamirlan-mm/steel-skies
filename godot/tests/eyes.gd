extends SceneTree
## Beside the houses: is a free spot free, do the roofs lie as they are drawn, and does the replay show the tank?
## What stands in the way is asked of the houses' own drawn triangles, not of the boxes the game reckons with.
##   godot --headless --path . --fixed-fps 60 --script res://tests/eyes.gd -- [cases] [seed]
var homes: Array = []        ## [into its frame, its triangles, its name, half its foot]


func _initialize() -> void: _go()


func _go() -> void:
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	var a := OS.get_cmdline_user_args()
	var cases := int(a[0]) if a.size() > 0 else 120
	var rng := RandomNumberGenerator.new()
	rng.seed = int(a[1]) if a.size() > 1 else 3
	seed(rng.seed)
	var m: Node = load("res://main.gd").new()
	m.menu.quality = 1
	m.menu.tank = "tiger"
	m.straight = true
	m.rehearsal = false
	root.add_child(m)
	while m.battle == null or m._busy: await process_frame
	var b: Battle = m.battle
	m.menu.films = 2
	for i in 20: await physics_frame
	paused = true
	var w: World = m.world
	var bad := _houses(w)
	bad += _spots(b, w, rng)
	bad += _films(m, b, w, rng, cases)
	print("у домов: плохо ", bad)
	quit(1 if bad else 0)


func _houses(w: World) -> int:
	var bad := 0
	var mesh := {}
	var kit: Dictionary = w.village.kit.models
	for q: Array in w.data.built:
		var k: Dictionary = kit[q[0]]
		if Village.small_(k): continue
		if not mesh.has(q[0]):
			var tri: Array = []
			var top := AABB()
			for part: String in k.parts:
				var id := "%s__%s__0" % [q[0], part]
				if not w.village._mesh.has(id): continue
				var one: Mesh = w.village._mesh[id]
				tri.append(one.generate_triangle_mesh())
				for v: Vector3 in one.get_faces():
					if k.role == "church" or v.y < k.ridge - 0.25 or v.y > k.ridge + 0.1: continue
					top = AABB(v, Vector3.ZERO) if top.size == Vector3.ZERO and top.position == Vector3.ZERO else top.expand(v)
			mesh[q[0]] = tri
			# which way the ridge runs in the picture, and in the game's own reckoning
			var half := Vector2(k.boxes[0][3], k.boxes[0][5])
			if k.role != "church" and (top.size.x > top.size.z) != (half.x > half.y):
				bad += 1
				print("  конёк не туда: ", q[0], " ", top.size, " ", half)
		var at := Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * float(q[4])), Vector3(q[1], w.ground.height(q[1], q[2]) + float(q[5]), q[2]))
		homes.append([at, at.affine_inverse(), mesh[q[0]], q[0], Vector2(k.foot[0], k.foot[1]) * 0.5])
	print("домов: ", homes.size(), ", крыш в расчёте: ", w.scenery.roofs.size(), ", плохо ", bad)
	return bad


## How far the spot is from the nearest house, m.
func _from_home(p: Vector2) -> float:
	var best := INF
	for h: Array in homes:
		if Vector2(h[0].origin.x, h[0].origin.z).distance_to(p) > 40.0: continue
		var q: Vector3 = h[1] * Vector3(p.x, h[0].origin.y, p.y)
		best = minf(best, Vector2(maxf(0.0, absf(q.x) - h[4].x), maxf(0.0, absf(q.z) - h[4].y)).length())
	return best


## What of the houses the line goes through: the name, or "".
func _meets(p: Vector3, q: Vector3) -> String:
	for h: Array in homes:
		if h[0].origin.distance_to(p) > 45.0: continue
		var a: Vector3 = h[1] * p
		var c: Vector3 = h[1] * q
		for t: TriangleMesh in h[2]: if not t.intersect_segment(a, c).is_empty(): return h[3]
	return ""


func _spots(b: Battle, w: World, rng: RandomNumberGenerator) -> int:
	var bad := 0
	var least := INF
	b._taken = []
	for i in 1500:
		var h: Array = homes[rng.randi() % homes.size()]
		var p := Vector2(h[0].origin.x, h[0].origin.z) + Vector2(rng.randf_range(-12, 12), rng.randf_range(-12, 12))
		if not w.inside(p.x, p.y, 90.0): continue
		var far := _from_home(b._clear_spot(p))
		least = minf(least, far)
		if far < 3.5: bad += 1
	print("мест у домов: 1500, ближе 3,5 м к дому: %d, ближайшее %.1f м" % [bad, least])
	return bad


func _films(m: Node, b: Battle, w: World, rng: RandomNumberGenerator, cases: int) -> int:
	var hidden := 0
	var shown := 0
	var closest := 0
	var t: Tank = b.foe
	for k in cases:
		var h: Array = homes[rng.randi() % homes.size()]
		if not w.inside(h[0].origin.x, h[0].origin.z, 90.0): continue
		# side by side with a wall, a metre or two between
		var side := rng.randi() % 4
		var off: float = (h[4].x if side < 2 else h[4].y) + rng.randf_range(2.6, 5.0)
		var in_ := Vector3(off, 0, rng.randf_range(-h[4].y, h[4].y)) if side < 2 else Vector3(rng.randf_range(-h[4].x, h[4].x), 0, off)
		if side % 2: in_ = -in_
		var at: Vector3 = h[0] * in_
		if _from_home(Vector2(at.x, at.z)) < 2.4 or not w.scenery.wall_hit(at + Vector3.UP * 1.5, at + Vector3(0.1, 2.0, 0.1)).is_empty(): continue
		at.y = w.ground.height(at.x, at.z)
		t.transform = Transform3D(Basis(Vector3.UP, h[0].basis.get_euler().y + (0.0 if side < 2 else PI / 2.0) + rng.randf_range(-0.2, 0.2)), at)
		var v := Vitals.new(t.spec, RandomNumberGenerator.new())
		v.rng.seed = k
		t.fit(v)
		if t.loader != null: t.loader.racks = t.loader._stow()
		var turn := rng.randf() * TAU
		var from: Vector3 = at + Vector3(sin(turn) * 90.0, 2.6, cos(turn) * 90.0)
		var to: Vector3 = at + Vector3(0, 1.5 + rng.randf(), 0)
		var shell: Dictionary = b.own.spec.shells.APHE.duplicate() if b.own.spec.shells.has("APHE") else b.own.spec.shells.AP.duplicate()
		shell.pen = 400.0
		var way := (to - from).normalized()
		var s := {"life": Shells.LIFE - 14.0 / 120.0, "pos": to, "vel": way * shell.speed, "shell": shell, "type": "APHE", "kind": shell.kind, "shooter": b.own, "path": PackedVector3Array(), "bounces": 0, "origin": from}
		for i in 14: s.path.append(from.lerp(to, i / 14.5))
		var hit := t.struck(from, to + way * 1.5)
		if hit.is_empty(): continue
		hit.dist = from.distance_to(hit.point)
		hit.pen_mul = 1.0
		var res := t.take(hit, shell, way)
		var had: Variant = b.reel[-1] if not b.reel.is_empty() else null
		b._on_impact("tank", {"shell": s, "target": t, "hit": hit, "result": res, "point": hit.point, "normal": hit.normal, "dir": way})
		if b.reel.is_empty() or is_same(b.reel[-1], had): continue
		m.replay.by_hand = true
		m.roll(b.reel.size() - 1)
		var r: Replay = m.replay
		shown += 1
		var lost := 0
		var by := ""
		for i in 9:
			r.t = lerpf(r.marks_at.burst + 0.2, r.marks_at.end - 0.05, i / 8.0)
			r._eye(r.round_at(r.t))
			var eye := r.cam.global_position
			# the turret, both ends and the middle: seen, if half of them is
			var open := 0
			for q: Vector3 in [Vector3(0, 2.0, 0), Vector3(0, 1.4, 1.6), Vector3(0, 1.4, -1.6), Vector3(0.9, 1.6, 0), Vector3(-0.9, 1.6, 0)]:
				var what := _meets(eye, t.transform * q)
				if what == "": open += 1
				else: by = what
			if open < 3: lost += 1
		if lost > 0:
			hidden += 1
			print("  танка не видно ", lost, " раз из 9: у ", h[3], " закрывает ", by, ", до стены %.1f м, место %v" % [_from_home(Vector2(at.x, at.z)), at])
		closest = maxi(closest, lost)
		m._reel_ends()
		paused = true
	print("повторов у стен: %d, где дом закрывает танк: %d" % [shown, hidden])
	return hidden if hidden > shown * 0.02 else 0
