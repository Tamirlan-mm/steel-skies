extends SceneTree
## Lets every kind of house fall down once, out of its real pieces, and writes down how: godot/data/ruins.bin.
## To be run again whenever the models of the village or view/timber.gd change:
## godot --headless --path godot --fixed-fps 120 --script ../tools/godot/ruins.gd -- [model,model] [out=file]

const RATE := 24.0
const LONG := 5.0            ## s
const APART := 60.0

var _all: Array = []         ## {name, timber, bodies: [[number, body, centre, release]], rows}
var _s := 0.0
var _frame := 0
var _out := "res://data/ruins.bin"


func _initialize() -> void:
	var only: PackedStringArray = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): _out = a.substr(4)
		else: only = a.split(",")
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/village/kit.json"))
	var glb: Node = (load("res://assets/village/village.glb") as PackedScene).instantiate()
	var by := {}
	for c: Node in glb.find_children("*", "MeshInstance3D", true, false): by[String(c.name)] = (c as MeshInstance3D).mesh
	for name_: String in kit.models:
		var m: Dictionary = kit.models[name_]
		if Village.small_(m) or not only.is_empty() and name_ not in only: continue
		var arrays := {}
		for part: String in m.parts:
			if part != "far" and by.has("%s__%s__0" % [name_, part]): arrays[part] = (by["%s__%s__0" % [name_, part]] as Mesh).surface_get_arrays(0)
		_build(name_, Timber.make(name_, m, arrays))
	glb.free()
	physics_frame.connect(_tick)


func _build(name_: String, t: Timber) -> void:
	var o := Vector3(_all.size() * APART, 0, 0)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(name_)
	_still(BoxShape3D.new(), Vector3(APART - 2.0, 2, APART - 2.0), o + Vector3(0, -1, 0))
	if t.floor_ > 0.05: _still(BoxShape3D.new(), Vector3(t.foot.size.x - 0.5, t.floor_, t.foot.size.y - 0.5), o + Vector3(t.foot.get_center().x, t.floor_ * 0.5, t.foot.get_center().y))
	# so high the walls stay, on every side otherwise
	var stay := {}
	for side in 4: stay[side] = t.floor_ + rng.randf_range(0.0, 0.6)
	# they go over as walls do: long ones inwards, and one of the gables out
	var lean := {}
	var out := rng.randi() % 4
	for side in 4: lean[side] = 1.0 if side == out else -1.0
	var u := 0 if t.along_x else 2
	var first := -1.0 if rng.randf() < 0.5 else 1.0
	var half := maxf(t.foot.size.x, t.foot.size.y) * 0.5
	var mid := t.foot.get_center()
	var rows: Array = []
	for i in t.bits.size():
		var b := t.bits[i]
		var c := b.box.get_center()
		var side := _side(t, c)
		var low: bool = (b.kind == Timber.Kind.LOG or b.kind == Timber.Kind.BOARD) and b.box.end.y < float(stay[side]) + 0.35
		if b.kind == Timber.Kind.FAST or low:
			if b.box.size.length() > 0.5 and not (b.kind == Timber.Kind.FAST and b.box.end.y <= t.floor_ + 0.06): _stand(b, o)
			continue
		var body := RigidBody3D.new()
		var form := CollisionShape3D.new()
		form.shape = _form(b, c)
		body.add_child(form)
		var size := b.box.size
		body.mass = clampf(b.r * b.r * 4.0 * size[size.max_axis_index()] * 550.0, 2.0, 400.0) if b.kind != Timber.Kind.SLAB else 160.0
		body.physics_material_override = PhysicsMaterial.new()
		body.physics_material_override.friction = 0.85
		body.physics_material_override.bounce = 0.02
		body.linear_damp = 0.45 if b.kind == Timber.Kind.SLAB else 0.12
		body.angular_damp = 0.9
		body.freeze = true
		body.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
		root.add_child(body)
		body.position = o + c
		# it begins at one end under the ridge and runs through the house
		var along := ((c[u] - (mid.x if u == 0 else mid.y)) / half * first + 1.0) * 0.5
		var when := 0.45 * along + 0.10 * rng.randf()
		match b.kind:
			Timber.Kind.SLAB: when += 0.12
			Timber.Kind.LOG, Timber.Kind.BOARD: when += 0.30 + 0.16 * clampf((t.top - c.y) / t.top, 0.0, 1.0)
			Timber.Kind.CEILING: when += 0.18
		var push := Vector3.ZERO
		if b.kind == Timber.Kind.LOG or b.kind == Timber.Kind.BOARD:
			var n: Vector3 = [Vector3.RIGHT, Vector3.LEFT, Vector3.BACK, Vector3.FORWARD][side]
			push = n * float(lean[side]) * (0.5 + 1.5 * clampf((c.y - t.floor_) / t.top, 0.0, 1.4)) + Vector3(rng.randfn(0, 0.25), 0, rng.randfn(0, 0.25))
		var spin := Vector3(rng.randfn(0, 0.35), rng.randfn(0, 0.35), rng.randfn(0, 0.35))
		rows.append([i, body, c, when, push, spin, Quaternion.IDENTITY])
	_all.append({"name": name_, "timber": t, "o": o, "rows": rows, "frames": []})


func _side(t: Timber, p: Vector3) -> int:
	var c := t.foot.get_center()
	var x := absf(p.x - c.x) - t.foot.size.x * 0.5
	var z := absf(p.z - c.y) - t.foot.size.y * 0.5
	return (0 if p.x > c.x else 1) if x > z else (2 if p.z > c.y else 3)


func _still(form: BoxShape3D, size: Vector3, at: Vector3) -> void:
	form.size = size
	var body := StaticBody3D.new()
	var f := CollisionShape3D.new()
	f.shape = form
	body.add_child(f)
	root.add_child(body)
	body.position = at


func _stand(b: Timber.Bit, o: Vector3) -> void:
	var size := b.box.size
	# stove and chimney are one piece of bricks: two boxes
	if b.parts.has("brick") and b.parts.has("lime") and size.y > 2.0:
		var at := Vector3(b.box.get_center().x, b.box.position.y, b.box.get_center().z)
		_still(BoxShape3D.new(), Vector3(size.x, 1.8, size.z), o + at + Vector3.UP * 0.9)
		_still(BoxShape3D.new(), Vector3(0.5, size.y, 0.5), o + at + Vector3.UP * size.y * 0.5)
	else: _still(BoxShape3D.new(), size.max(Vector3.ONE * 0.05), o + b.box.get_center())


## A little less than the piece: logs lie notched into each other, and nothing may start wedged.
func _form(b: Timber.Bit, c: Vector3) -> Shape3D:
	if b.kind == Timber.Kind.LOG or b.kind == Timber.Kind.CEILING:
		var box := BoxShape3D.new()
		var size := b.box.size * 0.86
		var long := size.max_axis_index()
		size[long] = maxf(size[long] - 0.55, size[long] * 0.5)
		box.size = size.max(Vector3.ONE * 0.04)
		return box
	var far := {}
	for x in [-1, 0, 1]:
		for y in [-1, 0, 1]:
			for z in [-1, 0, 1]:
				var d := Vector3(x, y, z)
				var best := -INF
				var at := Vector3.ZERO
				for s: Timber.Soup in b.parts.values():
					for p in s.v:
						if d.dot(p) > best:
							best = d.dot(p)
							at = p
				far[at] = true
	var points := PackedVector3Array()
	for p: Vector3 in far: points.append((p - c) * 0.88)
	var hull := ConvexPolygonShape3D.new()
	hull.points = points
	return hull


func _tick() -> void:
	while _s >= _frame / RATE - 1e-4: _write_down()
	var dt := 1.0 / Engine.physics_ticks_per_second
	for a: Dictionary in _all:
		for r: Array in a.rows:
			var body: RigidBody3D = r[1]
			if body.freeze and _s >= r[3]:
				body.freeze = false
				body.linear_velocity = r[4]
				body.angular_velocity = r[5]
			elif not body.freeze and _s > 2.6:
				# dust and splinters fill the gaps: a heap comes to rest sooner than bare boxes
				var k := exp(-dt * 3.5 * (_s - 2.6))
				body.linear_velocity *= k
				body.angular_velocity *= k
	_s += dt
	if _s > LONG: _end()


func _write_down() -> void:
	_frame += 1
	for a: Dictionary in _all:
		var to := PackedByteArray()
		to.resize(a.rows.size() * 14)
		var at := 0
		for r: Array in a.rows:
			var body: RigidBody3D = r[1]
			var p := body.global_position - (a.o as Vector3)
			var q := body.global_basis.get_rotation_quaternion()
			if q.dot(r[6]) < 0.0: q = -q
			var turn := [q.x, q.y, q.z, q.w]
			for k in 3: to.encode_s16(at + k * 2, clampi(roundi(p[k] * 512.0), -32767, 32767))
			for k in 4: to.encode_s16(at + 6 + k * 2, roundi(float(turn[k]) * 32767.0))
			r[6] = q
			at += 14
		a.frames.append(to)


func _end() -> void:
	physics_frame.disconnect(_tick)
	var f := FileAccess.open_compressed(_out, FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD)
	f.store_16(_all.size())
	for a: Dictionary in _all:
		var rows: Array = a.rows
		var t: Timber = a.timber
		f.store_pascal_string(a.name)
		f.store_16(t.bits.size())
		f.store_16(_frame)
		f.store_float(RATE)
		f.store_16(rows.size())
		var high := 0.0
		var wide := 0.0
		for r: Array in rows:
			f.store_16(r[0])
			var p: Vector3 = (r[1] as RigidBody3D).global_position - (a.o as Vector3)
			high = maxf(high, p.y)
			wide = maxf(wide, maxf(absf(p.x) - t.foot.size.x * 0.5, absf(p.z) - t.foot.size.y * 0.5))
		for i in _frame:
			var raw: PackedByteArray = a.frames[i].duplicate()
			if i > 0:
				var before: PackedByteArray = a.frames[i - 1]
				for k in range(0, raw.size(), 2): raw.encode_s16(k, raw.decode_s16(k) - before.decode_s16(k))
			f.store_buffer(raw)
		print("%-12s %3d of %3d pieces fall, the heap %.1f m high, %.1f m out from the walls" % [a.name, rows.size(), t.bits.size(), high, wide])
	f.close()
	print("written ", _out, " ", FileAccess.get_file_as_bytes(_out).size())
	quit()
