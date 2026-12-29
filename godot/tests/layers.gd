extends SceneTree
## Surfaces that lie in each other and can be seen: there the picture flickers. Random points
## on every plate, a short ray straight at each: two faces within a tenth of a millimetre,
## looking the same way, are a pair.
## godot --headless --path godot --script res://tests/layers.gd -- tiger|t34|inside|houses [points]
const NEAR := 0.0001

func _initialize() -> void: _run()

func _meshes(top: Node, inner: bool) -> Array:
	var out := []
	for o: Node in top.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = o
		if m.mesh == null or not m.is_visible_in_tree() or ((m.layers & 4) != 0) != inner and not inner: continue
		out.append([String(m.name), m.global_transform, m.mesh])
	for o: Node in top.find_children("*", "MultiMeshInstance3D", true, false):
		var m: MultiMeshInstance3D = o
		if not m.is_visible_in_tree() or m.multimesh.mesh == null: continue
		# without a picture the engine keeps no places of copies: one of each, against itself only
		var n := m.multimesh.visible_instance_count if m.multimesh.visible_instance_count >= 0 else m.multimesh.instance_count
		for i in mini(n, 1): out.append(["%s#%d" % [m.name, i], m.global_transform * m.multimesh.get_instance_transform(i), m.multimesh.mesh])
	return out

func _run() -> void:
	await process_frame
	Player.bind()
	var a := OS.get_cmdline_user_args()
	var what := a[0]
	var many := int(a[1]) if a.size() > 1 else 60000
	var list := []
	if what == "houses":
		var scene: Node3D = (load("res://assets/village/village.glb") as PackedScene).instantiate()
		root.add_child(scene)
		await process_frame
		list = _meshes(scene, false)
	else:
		var h := Hangar.new()
		root.add_child(h)
		h.setup()
		if what == "t34": h.stand("t34")
		await process_frame
		if what == "inside": (h.view as TigerView).set_inside(true)
		list = _meshes(h.view, what == "inside")
	var things := []
	var had := {}
	for l: Array in list:
		var id: int = (l[2] as Mesh).get_instance_id()
		if not had.has(id): had[id] = [(l[2] as Mesh).generate_triangle_mesh(), (l[2] as Mesh).get_faces()]
		if (had[id][1] as PackedVector3Array).is_empty(): continue
		things.append([l[0], l[1], (l[1] as Transform3D).affine_inverse(), had[id][0], had[id][1], (l[1] as Transform3D) * (l[2] as Mesh).get_aabb()])
	# points by area
	var sum := 0.0
	var areas := []
	for t: Array in things:
		var f: PackedVector3Array = t[4]
		var run := PackedFloat32Array()
		var s := 0.0
		for i in range(0, f.size(), 3):
			s += (f[i + 1] - f[i]).cross(f[i + 2] - f[i]).length() * 0.5
			run.append(s)
		areas.append(run)
		sum += s
	seed(1)
	var pairs := {}
	var tried := 0
	var seen_n := 0
	for ti in things.size():
		var t: Array = things[ti]
		var run: PackedFloat32Array = areas[ti]
		var f: PackedVector3Array = t[4]
		var g: Transform3D = t[1]
		for k in int(many * run[-1] / sum) + 1:
			var i := mini(run.bsearch(randf() * run[-1]), run.size() - 1) * 3
			var u := randf()
			var w := randf()
			if u + w > 1.0:
				u = 1.0 - u
				w = 1.0 - w
			var cr := (f[i + 2] - f[i]).cross(f[i + 1] - f[i])
			if cr.length() < 1e-9: continue
			var p := g * (f[i] + (f[i + 1] - f[i]) * u + (f[i + 2] - f[i]) * w)
			var n := (g.basis * cr).normalized()
			tried += 1
			var from := p + n * 0.0005
			var mates := []
			for q: Array in things:
				if not (q[5] as AABB).grow(0.001).has_point(p) or (String(q[0]) + String(t[0])).contains("#") and not is_same(q, t): continue
				var o := from
				for again in 3:
					var hit := (q[3] as TriangleMesh).intersect_ray((q[2] as Transform3D) * o, ((q[2] as Transform3D).basis * -n).normalized())
					if hit.is_empty(): break
					var at: Vector3 = (q[1] as Transform3D) * (hit.position as Vector3)
					if (at - p).dot(n) < -0.0005: break
					var fi: int = int(hit.face_index) * 3
					var qf: PackedVector3Array = q[4]
					var qn := ((q[1] as Transform3D).basis * (qf[fi + 2] - qf[fi]).cross(qf[fi + 1] - qf[fi])).normalized()
					if qn.dot(n) > 0.98 and absf((at - p).dot(n)) < NEAR and not (is_same(q, t) and fi == i): mates.append([q[0], fi, at])
					o = at - n * 0.00002
			if mates.is_empty(): continue
			# only what an eye can get at
			var free_ := false
			for c in 5:
				var d := (n + Vector3(randfn(0, 0.5), randfn(0, 0.5), randfn(0, 0.5))).normalized()
				if d.dot(n) < 0.2: d = n
				var shut := false
				for q: Array in things:
					if (q[5] as AABB).intersects_ray(p + n * 0.002, d) == null: continue
					var hit := (q[3] as TriangleMesh).intersect_ray((q[2] as Transform3D) * (p + n * 0.002), ((q[2] as Transform3D).basis * d).normalized())
					if not hit.is_empty() and (what != "inside" or ((q[1] as Transform3D) * (hit.position as Vector3)).distance_to(p) < 0.25):
						shut = true
						break
				if not shut:
					free_ = true
					break
			if not free_: continue
			seen_n += 1
			var key := "%s | %s" % [String(t[0]).get_slice("#", 0), String(mates[0][0]).get_slice("#", 0)]
			if not pairs.has(key): pairs[key] = []
			pairs[key].append(p)
	print("%s: %d points on %d things, %.1f m2; in one another and in sight: %d (%.1f cm2 of %.0f)" % [what, tried, things.size(), sum, seen_n, sum * 1e4 * seen_n / tried, sum * 1e4])
	var keys := pairs.keys()
	keys.sort_custom(func(x: String, y: String) -> bool: return pairs[x].size() > pairs[y].size())
	for k: String in keys.slice(0, 14):
		var l: Array = pairs[k]
		print("  %5d  %s   e.g. %s" % [l.size(), k, ", ".join(l.slice(0, 4).map(func(v: Vector3) -> String: return "(%.3f %.3f %.3f)" % [v.x, v.y, v.z]))])
	quit()
