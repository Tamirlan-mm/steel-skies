class_name Village extends Node3D
## What people have built: houses, sheds, fences, wells and poles, out of village.glb and its kit.json,
## each where the place's own list puts it; and the same things as walls for rounds and tanks.

const DIR := "res://assets/village/"

var world: World
var kit := {}
var _mesh := {}
var _skin := {}
var _fence := {}           ## 4 m cell -> [[key, Transform3D, half length], ...]: what a tank breaks
var _slots := {}
var _keys := 0


func setup(w: World) -> Village:
	world = w
	if not FileAccess.file_exists(DIR + "kit.json"): return self
	kit = JSON.parse_string(FileAccess.get_file_as_string(DIR + "kit.json"))
	var n: Node = (load(DIR + "village.glb") as PackedScene).instantiate()
	for c: Node in n.find_children("*", "MeshInstance3D", true, false): _mesh[String(c.name)] = (c as MeshInstance3D).mesh
	n.free()
	# [model, x, z, turn, scale, sink]
	var by := {}
	for q: Array in w.data.built:
		var name_: String = q[0]
		var m: Dictionary = kit.models[name_]
		var at := Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * float(q[4])), Vector3(q[1], w.ground.height(q[1], q[2]) + float(q[5]), q[2]))
		var key := 0
		if m.role == "fence":
			_keys -= 1
			key = _keys
			_slots[key] = []
			# a stretch of fence goes with the slope
			var e := at.basis.x.normalized()
			var up := w.ground.height(at.origin.x + e.x * 1.4, at.origin.z + e.z * 1.4) - w.ground.height(at.origin.x - e.x * 1.4, at.origin.z - e.z * 1.4)
			at.basis.x += Vector3.UP * up / 2.8 * at.basis.x.length()
			var cell := Vector2i(floori(at.origin.x / 4.0), floori(at.origin.z / 4.0))
			if not _fence.has(cell): _fence[cell] = []
			_fence[cell].append([key, at, true])
		else:
			for b: Array in m.boxes:
				var frame := at * Transform3D(Basis(), Vector3(b[0], b[1], b[2]))
				var size := Vector3(b[3], b[4], b[5]) * float(q[4])
				if b[6] != "thin": wall(Transform3D(frame.basis.orthonormalized(), frame.origin), size)
				world.scenery.add_solid(frame, Vector3(b[3], b[4], b[5]), b[6] == "stone")
		if not by.has(name_): by[name_] = []
		by[name_].append([at, Color.WHITE, key])
	for name_: String in by:
		var m: Dictionary = kit.models[name_]
		var small: bool = m.role in ["fence", "pole", "small"]
		for part: String in m.parts:
			var levels: Array = []
			var far: Array = m.far
			for l in 3:
				var id := "%s__%s__%d" % [name_, part, l]
				if not _mesh.has(id): continue
				levels.append([_mesh[id], skin(part), 0.0 if l == 0 else float(far[l - 1]), float(far[l]) if l < far.size() else 0.0, l < 2])
			Growth.scatter(self, w.ground, by[name_], levels, 64.0 if small else 32.0, _slots)
	return self


func skin(part: String) -> StandardMaterial3D:
	if _skin.has(part): return _skin[part]
	var k: Dictionary = kit.materials[part]
	var m := StandardMaterial3D.new()
	var t: String = DIR + String(k.tex)
	m.albedo_texture = load(t + "_c.png")
	m.normal_enabled = true
	m.normal_texture = load(t + "_n.png")
	m.normal_scale = k.get("normal", 1.0)
	m.roughness_texture = load(t + "_arm.png")
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.ao_enabled = true
	m.ao_texture = load(t + "_arm.png")
	m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness = k.get("rough", 1.0)
	var c: Array = k.get("tint", [1, 1, 1])
	m.albedo_color = Color(c[0], c[1], c[2])
	m.uv1_scale = Vector3.ONE / float(k.get("size", 1.0))
	m.vertex_color_use_as_albedo = true
	m.metallic_specular = 0.3
	if k.get("two_sided", false): m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if k.get("alpha", false):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.4
	_skin[part] = m
	return m


## A box for the tanks to run into.
func wall(at: Transform3D, half: Vector3) -> void:
	var b := StaticBody3D.new()
	b.collision_layer = 4
	b.collision_mask = 0
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = half * 2.0
	c.shape = s
	b.add_child(c)
	b.transform = at
	add_child(b)


## A tank goes through a fence: the stretch under it lies down. How many.
func crush(at: Transform3D, half: Vector2, ahead := 1.0) -> int:
	var n := 0
	var inv := at.affine_inverse()
	var c := Vector2i(floori(at.origin.x / 4.0), floori(at.origin.z / 4.0))
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for f: Array in _fence.get(c + Vector2i(dx, dz), []):
				if not f[2]: continue
				var t: Transform3D = f[1]
				var hit := false
				for s: float in [-1.4, -0.7, 0.0, 0.7, 1.4]:
					var q: Vector3 = inv * (t * Vector3(s, 0.4, 0))
					if absf(q.x) < half.x + 0.05 and absf(q.z) < half.y + 0.1: hit = true
				if not hit: continue
				f[2] = false
				n += 1
				# flat on the ground, the way the tank goes, a little askew
				var way := (at.basis.z * ahead).normalized()
				var fall := Basis(t.basis.x, way * t.basis.y.length() * 0.96 + Vector3.UP * 0.06, Vector3.UP * t.basis.z.length() * 0.6).rotated(Vector3.UP, randf_range(-0.12, 0.12))
				for s: Array in _slots[f[0]]: s[0].set_instance_transform(s[1], Transform3D(fall, t.origin + Vector3.UP * 0.05 - s[2]))
	return n
