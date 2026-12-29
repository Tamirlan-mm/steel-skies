class_name Havoc extends Node3D
## What shells do to houses and trees, as it is seen and heard. Who breaks and when is reckoned in Scenery, by the host
## of a fight; here every wound told there is shown: a hole torn through the logs, a breach, a part of the roof coming
## down, and in the end the whole house. How a house of each kind falls was reckoned once with its real pieces
## (tools/godot/ruins.gd) and lies in data/ruins.bin, so it falls alike for all who play together.

const TRACKS := "res://data/ruins.bin"
const BREACH := 1.2           ## m from the middle of a breach of an 88 to its edge: by feel
const BURNS := 0.4            ## how many fallen houses burn
const BURNS_FOR := 75.0       ## s
const FRESH := Color(0.60, 0.45, 0.27)
const DUST := Color(0.50, 0.45, 0.37)
const STRAW := Color(0.52, 0.44, 0.27)

var battle: Battle
var world: World
var scenery: Scenery
var effects: Effects
var sound: Sound
var wrecks := {}              ## House.n -> Wreck
var _shown := 0               ## wounds
var _late: Array = []         ## [s left, what to do]
var _timbers := {}            ## model -> Timber
var _work := {}               ## model -> the task that makes it
var _made := {}               ## where that lays it down
var _scars := {}              ## tree key -> what rounds have left on its stem
var _heaps: Array = []        ## those still coming down
static var _tracks := {}
static var _chip: Mesh


func setup(b: Battle) -> Havoc:
	battle = b
	world = b.world
	scenery = b.world.scenery
	effects = b.effects
	sound = b.sound
	if world.growth != null:
		world.growth.broke.connect(_on_break)
		world.growth.landed.connect(_on_fall)
	if world.village != null and not scenery.houses.is_empty(): _prepare()
	return self


## Every model that stands here is taken to pieces beside the game, before the first shot falls.
func _prepare() -> void:
	if _tracks.is_empty() and FileAccess.file_exists(TRACKS): _tracks = read(TRACKS)
	for h in scenery.houses:
		if _work.has(h.model): continue
		var box := [null]          # one for each: the tasks do not touch the same thing
		_made[h.model] = box
		var m: Dictionary = world.village.kit.models[h.model]
		var arrays := {}
		for part: String in m.parts:
			var mesh: Mesh = world.village.meshes().get("%s__%s__0" % [h.model, part])
			if part != "far" and mesh != null: arrays[part] = mesh.surface_get_arrays(0)
		var name_ := h.model
		_work[name_] = WorkerThreadPool.add_task(func() -> void:
			var t := Timber.make(name_, m, arrays)
			if _tracks.has(name_): (_tracks[name_] as Track).unfold()
			box[0] = t)


func timber(name_: String) -> Timber:
	if _work.has(name_):
		WorkerThreadPool.wait_for_task_completion(_work[name_])
		_work.erase(name_)
		if not _timbers.has(name_): _timbers[name_] = _made[name_][0]
	if not _timbers.has(name_):
		var m: Dictionary = world.village.kit.models[name_]
		var arrays := {}
		for part: String in m.parts:
			var mesh: Mesh = world.village.meshes().get("%s__%s__0" % [name_, part])
			if part != "far" and mesh != null: arrays[part] = mesh.surface_get_arrays(0)
		_timbers[name_] = Timber.make(name_, m, arrays)
	return _timbers[name_]


func _exit_tree() -> void:
	for k: String in _work: WorkerThreadPool.wait_for_task_completion(_work[k])
	_work.clear()


## A round has struck something: Battle tells of all of them.
func impact(kind: String, info: Dictionary) -> void:
	var s: Dictionary = info.shell
	var cal: float = s.shell.caliber
	var he: bool = s.kind == "HE"
	if not battle.mirror:
		if kind == "wood" or kind == "wall": scenery.struck(info)
		if he and (kind == "wall" or kind == "ground"): scenery.burst(info.point, cal, info.get("key", 0))
	if kind == "tree":
		var t := scenery.find_tree(info.get("key", 0))
		if t == null: return
		var d: Vector3 = info.get("dir", Vector3.FORWARD)
		chips(info.point, d, 34, 11.0, 26.0, 0.9)
		chips(info.point, -d, 16, 6.0, 40.0, 0.7)
		effects._once(effects._cloud({"n": 12, "life": 1.6, "dir": d, "spread": 34.0, "speed": [1.0, 9.0], "size": [0.25, 0.7], "damp": 6.0, "alpha": 0.42, "colour": Color(0.56, 0.47, 0.34), "g": -0.6}), info.point)
		sound.play("wood_hit", info.point, 4.0, 1.1, 900.0)
		if world.growth != null: world.growth.jolt(t.key, d, cal / 88.0)
		if t.up: _scar(t, info.point, d, cal / 88.0)
		if t.h > 3.0: leaves(t.pos + Vector3.UP * t.h * t.egg.z, Vector3(t.h * t.egg.x, t.h * t.egg.y, t.h * t.egg.x) * 0.6, 90, 6.0)
	elif he and (kind == "wall" or kind == "ground") and world.growth != null:
		var got := world.growth.blown(info.point, cal)
		for i in mini(4, got.size()):
			var t: Scenery.Stem = got[i]
			leaves(t.pos + Vector3.UP * t.h * t.egg.z, Vector3(t.h * t.egg.x, t.h * t.egg.y, t.h * t.egg.x) * 0.7, 260, 7.0, (t.pos - (info.point as Vector3)).normalized() * 3.0)


## Where a round has gone through a stem that still stands: bark off, fibres sticking out, most of them behind.
func _scar(t: Scenery.Stem, at: Vector3, d: Vector3, k: float) -> void:
	var flat := Vector3(d.x, 0, d.z).normalized()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(at)
	var s := Timber.Soup.new()
	var mid := Vector3(t.pos.x, at.y, t.pos.z)
	mid += flat.cross(Vector3.UP) * (at - mid).dot(flat.cross(Vector3.UP))
	var off := mid.distance_to(Vector3(t.pos.x, at.y, t.pos.z))
	var deep := sqrt(maxf(0.0004, t.r * t.r - off * off))
	for way: float in [-1.0, 1.0]:
		var n := flat * way
		var x := n.cross(Vector3.UP)
		var o := mid + n * (deep + 0.004)
		var wide := minf(0.085 * k * (1.0 if way < 0.0 else 1.6), t.r * 0.75)
		var tall := wide * (2.4 if way < 0.0 else 3.4)
		# the bare patch lies round the stem
		var rim: Array = []
		for i in 18:
			var a := TAU * i / 18.0
			var r := rng.randf_range(0.65, 1.1)
			var u := cos(a) * wide * r
			rim.append(o + x * u + Vector3.UP * sin(a) * tall * r - n * (deep - sqrt(maxf(0.0, deep * deep - u * u))) * 0.96)
		var heart := o - n * wide * 0.8
		for i in 18:
			var p: Vector3 = rim[i]
			var q: Vector3 = rim[(i + 1) % 18]
			Timber._face(s, [heart, p, q], n, [Vector2(0, 0), Vector2((p - o).dot(x), p.y - o.y), Vector2((q - o).dot(x), q.y - o.y)], [0.05, 1.0, 1.0])
		for i in (9 if way < 0.0 else 22):
			var p: Vector3 = (rim[rng.randi() % 18] as Vector3).lerp(o, rng.randf_range(0.0, 0.4))
			var up := signf(p.y - o.y)
			Wreck._sliver(s, p, (n * rng.randf_range(0.3, 1.3) + Vector3.UP * up * rng.randf_range(0.4, 1.2) + x * rng.randfn(0.0, 0.3)).normalized(), wide * rng.randf_range(0.06, 0.18), wide * rng.randf_range(0.8, 2.6))
	var m := MeshInstance3D.new()
	m.mesh = Timber.mesh_of(s, PackedFloat32Array())
	m.material_override = Growth.torn_wood()
	m.visibility_range_end = 250.0
	add_child(m)
	if not _scars.has(t.key): _scars[t.key] = []
	_scars[t.key].append(m)


## A stem snaps.
func _on_break(at: Vector3, thick: float) -> void:
	chips(at, Vector3.UP, int(clampf(60.0 * thick / 0.15, 24, 110)), 7.0, 80.0, 1.1)
	sound.play("tree_crack", at, 6.0, clampf(0.2 / thick, 0.75, 1.25), 1100.0)


## A crown comes down: leaves, dust, the crash of the branches.
func _on_fall(at: Vector3, tall: float, way: Vector3) -> void:
	if tall < 2.5: return
	var k := clampf(tall / 14.0, 0.25, 1.3)
	leaves(at + Vector3.UP * 0.8, Vector3(2.2, 0.7, 2.2) * k, int(300 * k), 5.0, Vector3.UP * 2.5 + way)
	effects._once(effects._cloud({"n": int(26 * k), "life": 4.5, "box": Vector3(2.4, 0.2, 2.4) * k, "dir": Vector3.UP, "spread": 75.0, "speed": [0.6, 3.4], "size": [1.0, 2.3], "damp": 2.4, "alpha": 0.24, "colour": Color(0.44, 0.40, 0.29), "g": 0.0}), at)
	sound.play("tree_fall", at, linear_to_db(k) + 7.0, clampf(1.25 - 0.25 * k, 0.85, 1.3), 1200.0)


func _physics_process(dt: float) -> void:
	while _shown < scenery.wounds.size():
		_shown += 1
		_show(scenery.wounds[_shown - 1])
	for key: int in _scars.keys():
		if scenery.find_tree(key).up: continue
		for m: Node in _scars[key]: m.queue_free()
		_scars.erase(key)
	for i in range(_heaps.size() - 1, -1, -1):
		var q: Array = _heaps[i]
		q[3] = minf(1.0, float(q[3]) + dt / 1.6)
		if q[3] >= 1.0: _heaps.remove_at(i)


## All that was done before he came: it is so already.
func catch_up() -> void:
	if world.growth != null: world.growth.settle()
	while _shown < scenery.wounds.size():
		_shown += 1
		_show(scenery.wounds[_shown - 1], true)


func _show(w: Dictionary, late := false) -> void:
	var h := scenery.houses[w.h]
	if not wrecks.has(h.n):
		var r := Wreck.new()
		add_child(r)
		r.setup(self, h, timber(h.model))
		wrecks[h.n] = r
		world.village.hide_house(h.n)
	var k: Wreck = wrecks[h.n]
	var was := k.stage
	k.wound(w, late)
	if w.stage >= 3 and was < 3:
		world.village.open_house(h)
		if not late and not h.heap.is_empty():
			h.heap[3] = 0.0
			_heaps.append(h.heap)


func after(s: float, what: Callable) -> void: _late.append([s, what])


func _process(dt: float) -> void:
	for i in range(_late.size() - 1, -1, -1):
		_late[i][0] -= dt
		if _late[i][0] > 0.0: continue
		var what: Callable = _late[i][1]
		_late.remove_at(i)
		what.call()


## The same as Effects.rehearse, for what is seen only here.
func rehearse(cam: Camera3D) -> void:
	var at := cam.global_position - cam.global_basis.z * 5.0
	chips(at, Vector3.UP, 4, 1.0, 40.0, 0.2)
	leaves(at, Vector3.ONE * 0.2, 4, 0.5)
	var s := Timber.Soup.new()
	Timber.torn(s, Vector3.ZERO, Vector3.UP, 0.1, 0.1, RandomNumberGenerator.new())
	var ids := PackedFloat32Array()
	ids.resize(s.v.size())
	var ruin := ShaderMaterial.new()
	ruin.shader = load("res://shaders/ruin.gdshader")
	for q: Array in [[Timber.mesh_of(s, ids), ruin], [Timber.mesh_of(s, PackedFloat32Array()), Growth.torn_wood()]]:
		var o := MeshInstance3D.new()
		o.mesh = q[0]
		o.material_override = q[1]
		o.custom_aabb = AABB(-Vector3.ONE, Vector3.ONE * 2.0)
		add_child(o)
		o.global_position = at
		after(1.0, o.queue_free)
	if world.growth != null: world.growth.rehearse(self, at)


# ---- what flies about

## Splinters of fresh wood. `long`: m, the longest.
func chips(at: Vector3, d: Vector3, n: int, speed: float, spread: float, long: float, c := FRESH, flat := false) -> void:
	if _chip == null:
		var s := Timber.Soup.new()
		for q: Array in [[Vector3(0, 0, 0.5), Vector3(0.06, 0.015, -0.3), Vector3(-0.05, 0.02, -0.5), Vector3.UP], [Vector3(0, 0, 0.5), Vector3(-0.05, 0.02, -0.5), Vector3(0.0, -0.05, -0.4), Vector3.LEFT], [Vector3(0, 0, 0.5), Vector3(0.0, -0.05, -0.4), Vector3(0.06, 0.015, -0.3), Vector3.RIGHT]]:
			for j in 3: s.add(q[j], q[3], Vector2.ZERO, Color.WHITE)
		_chip = Timber.mesh_of(s, PackedFloat32Array())
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = 2.4
	p.one_shot = true
	p.explosiveness = 0.97
	p.randomness = 0.5
	p.visibility_aabb = AABB(Vector3.ONE * -30.0, Vector3.ONE * 60.0)
	var m := ParticleProcessMaterial.new()
	m.direction = d
	m.spread = spread
	m.initial_velocity_min = speed * 0.2
	m.initial_velocity_max = speed
	m.gravity = Vector3(0, -9.8, 0)
	m.damping_min = 0.5
	m.damping_max = 2.0 if not flat else 5.0
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.12 if not flat else 0.9
	m.scale_min = long * 0.12
	m.scale_max = long * 0.55
	m.particle_flag_rotate_y = true
	m.angle_min = -180.0
	m.angle_max = 180.0
	m.angular_velocity_min = -520.0
	m.angular_velocity_max = 520.0
	m.lifetime_randomness = 0.4
	m.color = c
	p.process_material = m
	p.draw_pass_1 = _chip
	var look := StandardMaterial3D.new()
	look.vertex_color_use_as_albedo = true
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.roughness = 1.0
	p.material_override = look
	effects._once(p, at)


## Leaves shaken out of a crown: they turn and drift down.
func leaves(at: Vector3, r: Vector3, n: int, life: float, push := Vector3.ZERO) -> void:
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 0.75
	p.visibility_aabb = AABB(Vector3.ONE * -30.0, Vector3.ONE * 60.0)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = r
	m.direction = push.normalized() if push != Vector3.ZERO else Vector3.DOWN
	m.spread = 70.0
	m.initial_velocity_min = 0.2
	m.initial_velocity_max = maxf(1.0, push.length() * 2.0)
	m.gravity = Vector3(0.5, -2.2, 0.3)
	m.damping_min = 0.8
	m.damping_max = 1.6
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 1.4
	m.turbulence_noise_scale = 3.0
	m.turbulence_influence_min = 0.04
	m.turbulence_influence_max = 0.12
	m.particle_flag_rotate_y = true
	m.angle_min = -180.0
	m.angle_max = 180.0
	m.angular_velocity_min = -300.0
	m.angular_velocity_max = 300.0
	m.scale_min = 0.5
	m.scale_max = 1.5
	m.lifetime_randomness = 0.4
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.075, 0.055)
	q.orientation = PlaneMesh.FACE_Y
	var look := StandardMaterial3D.new()
	look.albedo_color = Color(0.17, 0.235, 0.065)
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.roughness = 0.7
	q.material = look
	p.draw_pass_1 = q
	effects._once(p, at)


## Dust that rolls out along the ground from under what has come down, and hangs over it.
func roll(at: Vector3, r: float, thick := 1.0) -> void:
	effects._once(effects._cloud({"n": int(46 * thick), "life": 6.0, "ring": r, "out": [3.0 * r * 0.35, 9.0 * r * 0.35], "dir": Vector3.UP, "spread": 60.0, "speed": [0.2, 1.4], "size": [1.8, 3.6], "damp": 3.2, "alpha": 0.26 * minf(1.0, thick), "colour": DUST, "g": 0.05,
		"grow": [Vector2(0, 0.4), Vector2(0.12, 1.0), Vector2(1, 2.6)], "fade": [Vector2(0, 0.0), Vector2(0.03, 0.42), Vector2(0.3, 0.26), Vector2(1, 0.0)]}), at + Vector3.UP * 0.6)
	effects._once(effects._cloud({"n": int(34 * thick), "life": 8.0, "burst": 0.85, "box": Vector3(r * 0.8, 0.8, r * 0.8), "dir": Vector3.UP, "spread": 50.0, "speed": [0.8, 5.5], "size": [2.0, 4.2], "damp": 1.8, "alpha": 0.32, "colour": DUST * 0.8, "g": 0.12,
		"grow": [Vector2(0, 0.4), Vector2(0.15, 1.0), Vector2(1, 2.4)], "fade": [Vector2(0, 0.0), Vector2(0.04, 0.5), Vector2(0.35, 0.32), Vector2(1, 0.0)]}), at + Vector3.UP * 1.0)


## A heap that has caught fire: tongues between the logs and a leaning column over them.
func kindle(at: Array, r: float) -> void:
	var list: Array = []
	for i in at.size():
		var f := effects.open_flame(r * (1.0 - 0.22 * i))
		add_child(f)
		f.global_position = at[i]
		f.emitting = true
		list.append(f)
	var smoke := effects._cloud({"n": 90, "once": false, "burst": 0.0, "life": 11.0, "box": Vector3(r, 0.2, r), "dir": Vector3(0.12, 1, 0.07), "spread": 13.0, "speed": [1.2, 2.6], "size": [1.0, 1.9], "damp": 0.12, "alpha": 0.55, "colour": Color(0.13, 0.125, 0.12), "g": 0.22,
		"grow": [Vector2(0, 0.5), Vector2(0.3, 1.6), Vector2(1, 4.2)], "fade": [Vector2(0, 0.0), Vector2(0.06, 0.55), Vector2(0.5, 0.3), Vector2(1, 0.0)]})
	add_child(smoke)
	smoke.global_position = (at[0] as Vector3) + Vector3.UP * 0.5
	smoke.emitting = true
	list.append(smoke)
	effects.light((at[0] as Vector3) + Vector3.UP, 3.0, 9.0, -1.0)
	var lamp: OmniLight3D = effects._lights[-1][0]
	for i in list.size(): after(BURNS_FOR * (1.0 - 0.15 * i) if i < at.size() else BURNS_FOR + 15.0, func() -> void: list[i].emitting = false)
	after(BURNS_FOR, lamp.queue_free)
	after(BURNS_FOR + 30.0, func() -> void: for p: Node in list: p.queue_free())


# ---- how a house falls, out of data/ruins.bin

class Track:
	var ids := {}                 ## number of a piece -> its row
	var frames := 0
	var rate := 24.0
	var bits := 0                 ## pieces the model had when it was reckoned
	var data := PackedByteArray() ## per frame and row: where its middle is in 1/512 m, its turn in 1/32767, sixteen bits each
	var open := false


	## It is written as what changed since the frame before: a heap that lies still packs to nothing.
	func unfold() -> void:
		if open: return
		var step := ids.size() * 14
		for k in range(step, data.size(), 2): data.encode_s16(k, data.decode_s16(k) + data.decode_s16(k - step))
		open = true


	## `c`: the middle of the piece as it stood.
	func pose(row: int, t: float, c: Vector3) -> Transform3D:
		var f := clampf(t * rate, 0.0, frames - 1.001)
		var i := int(f)
		var a := (i * ids.size() + row) * 14
		var b := a + ids.size() * 14
		var k := f - i
		var p := Vector3(data.decode_s16(a), data.decode_s16(a + 2), data.decode_s16(a + 4)).lerp(Vector3(data.decode_s16(b), data.decode_s16(b + 2), data.decode_s16(b + 4)), k) / 512.0
		var q := Quaternion(data.decode_s16(a + 6), data.decode_s16(a + 8), data.decode_s16(a + 10), data.decode_s16(a + 12)).normalized()
		var r := Quaternion(data.decode_s16(b + 6), data.decode_s16(b + 8), data.decode_s16(b + 10), data.decode_s16(b + 12)).normalized()
		q = q.slerp(r, k)
		return Transform3D(Basis(q), p - q * c)


static func read(path: String) -> Dictionary:
	var out := {}
	var f := FileAccess.open_compressed(path, FileAccess.READ, FileAccess.COMPRESSION_ZSTD)
	if f == null: return out
	for i in f.get_16():
		var t := Track.new()
		var name_ := f.get_pascal_string()
		t.bits = f.get_16()
		t.frames = f.get_16()
		t.rate = f.get_float()
		var many := f.get_16()
		for k in many: t.ids[f.get_16()] = k
		t.data = f.get_buffer(many * 14 * t.frames)
		out[name_] = t
	return out


# ---- one house

class Wreck extends Node3D:
	const WIDE := 512
	const G := 9.8
	var on: Havoc
	var h: Scenery.House
	var t: Timber
	var stage := 0
	var bits: Array = []          ## those of the model, then its halves and splinters
	var pose: Array[Transform3D] = []
	var show_ := PackedFloat32Array()      ## 0: not there; 1, and how burnt it is behind the point
	var from := {}                ## a half -> the piece it was broken from
	var moves := {}               ## number -> how it goes on: {t, wait, ...}
	var down := {}                ## what lies already
	var falls := -1.0             ## s since the whole of it gave way
	var _data := PackedFloat32Array()
	var _poses: ImageTexture
	var _mats := {}
	var _more := {}               ## part -> the mesh of the halves
	var _holes: Array = []
	var _burns: Array = []
	var _gloom := 1.0
	var _stale := false
	var _jobs: Array = []         ## what is still to be worked out
	var _first: Array = []        ## and what the present one wants done before the rest
	var _hidden := {}             ## pieces that are broken, until their halves can be seen
	var _rng := RandomNumberGenerator.new()
	var _track: Track

	func setup(o: Havoc, house: Scenery.House, timber_: Timber) -> void:
		on = o
		h = house
		t = timber_
		transform = h.at
		bits.assign(t.bits)        # its own list: halves are added to it
		for i in bits.size():
			pose.append(Transform3D())
			show_.append(1.0)
		var tr: Track = Havoc._tracks.get(h.model)
		if tr != null and tr.bits == bits.size():
			_track = tr
			_track.unfold()
		elif tr != null: push_warning("ruins.bin was made for another %s" % h.model)
		_poses = ImageTexture.create_from_image(Image.create_empty(WIDE, 8, false, Image.FORMAT_RGBAF))
		_data.resize(WIDE * 8 * 4)
		if t.whole.is_empty():
			var by := {}
			for i in bits.size(): _gather(bits[i], i, by)
			for part: String in by: t.whole[part] = Timber.mesh_of(by[part][0], by[part][1])
		for part: String in t.whole: _hang(part, t.whole[part])
		_send()

	func _gather(b: Timber.Bit, id: int, by: Dictionary) -> void:
		for part: String in b.parts:
			if not by.has(part): by[part] = [Timber.Soup.new(), PackedFloat32Array()]
			var s: Timber.Soup = b.parts[part]
			(by[part][0] as Timber.Soup).take(s)
			var ids := PackedFloat32Array()
			ids.resize(s.v.size())
			ids.fill(id)
			by[part][1].append_array(ids)

	func _hang(part: String, m: Mesh) -> MeshInstance3D:
		var o := MeshInstance3D.new()
		o.mesh = m
		o.material_override = _skin(part)
		o.custom_aabb = AABB(Vector3(-16, -4, -16), Vector3(32, 18, 32))
		add_child(o)
		return o

	func _skin(part: String) -> ShaderMaterial:
		if _mats.has(part): return _mats[part]
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/ruin.gdshader")
		m.set_shader_parameter("poses", _poses)
		if part == "torn": m.set_shader_parameter("torn", true)
		else:
			var k: Dictionary = on.world.village.kit.materials[part]
			var tex: String = Village.DIR + String(k.tex)
			m.set_shader_parameter("colour", load(tex + "_c.png"))
			m.set_shader_parameter("relief", load(tex + "_n.png"))
			m.set_shader_parameter("arm", load(tex + "_arm.png"))
			m.set_shader_parameter("size", float(k.get("size", 1.0)))
			m.set_shader_parameter("rough", float(k.get("rough", 1.0)))
			m.set_shader_parameter("deep", float(k.get("normal", 1.0)))
			var c: Array = k.get("tint", [1, 1, 1])
			m.set_shader_parameter("tint", Vector3(c[0], c[1], c[2]))
			if k.get("alpha", false): m.set_shader_parameter("cut", 0.4)
		_mats[part] = m
		_tell()
		return m

	## Where everything is, for the shader.
	func _send() -> void:
		for i in bits.size():
			var a := (i % WIDE + int(i / float(WIDE)) * 2 * WIDE) * 4
			var p := pose[i].origin
			var q := pose[i].basis.get_rotation_quaternion()
			_data[a] = p.x
			_data[a + 1] = p.y
			_data[a + 2] = p.z
			_data[a + 3] = 1.0 if _hidden.has(i) else show_[i]
			a += WIDE * 4
			_data[a] = q.x
			_data[a + 1] = q.y
			_data[a + 2] = q.z
			_data[a + 3] = q.w
		_poses.update(Image.create_from_data(WIDE, 8, false, Image.FORMAT_RGBAF, _data.to_byte_array()))

	func _tell() -> void:
		var at := PackedVector4Array()
		var way := PackedVector4Array()
		var grain := PackedVector4Array()
		var burnt := PackedVector4Array()
		for q: Array in _holes:
			at.append(Vector4(q[0].x, q[0].y, q[0].z, q[1]))
			way.append(Vector4(q[2].x, q[2].y, q[2].z, q[3]))
			grain.append(Vector4(q[4].x, q[4].y, q[4].z, 0))
		for q: Vector4 in _burns: burnt.append(q)
		at.resize(24)
		way.resize(24)
		grain.resize(24)
		burnt.resize(8)
		for m: ShaderMaterial in _mats.values():
			for q: Array in [["holes", _holes.size()], ["hole", at], ["hole_way", way], ["hole_grain", grain], ["burns", _burns.size()], ["burn", burnt], ["gloom", _gloom], ["dusty", 0.42 * (1.0 - _gloom)]]: m.set_shader_parameter(q[0], q[1])

	# ---- a wound

	func wound(w: Dictionary, late: bool) -> void:
		var at: Vector3 = w.at
		var d: Vector3 = w.d
		var k: float = float(w.cal) / 88.0
		var world_at: Vector3 = h.at * at
		var world_d: Vector3 = (h.at.basis * d).normalized()
		if stage >= 3: return
		# the look of it is worked out over the next few pictures, in its order, so that no blow makes the game stumble
		_jobs.append(func() -> void: _rng.seed = int(w.seed) + h.n * 7919)
		if w.how == "shot":
			_jobs.append(_shot.bind(at, d, k, late))
			if not late:
				on.chips(world_at, -world_d, 30, 8.0, 38.0, 0.6)
				on.sound.play("wood_hit", world_at, 7.0, 0.85, 1100.0)
		else:
			_jobs.append(_breach.bind(at, d, BREACH * k * (1.0 if w.how == "burst" else 0.55), late))
			if not late:
				on.chips(world_at, -world_d + Vector3.UP * 0.4, 90, 17.0, 62.0, 1.3)
				on.chips(world_at, world_d + Vector3.UP * 0.2, 50, 10.0, 50.0, 1.0)
				on.effects._once(on.effects._cloud({"n": 26, "life": 4.5, "dir": -world_d + Vector3.UP * 0.5, "spread": 58.0, "speed": [1.0, 9.0], "size": [1.4, 3.2], "damp": 3.4, "alpha": 0.36, "colour": DUST * 0.85, "g": 0.05, "grow": [Vector2(0, 0.35), Vector2(0.15, 1.0), Vector2(1, 2.4)]}), world_at)
				on.sound.play("timber", world_at, 6.0, 1.15, 1300.0)
		if w.stage >= 2 and stage < 2: _jobs.append(_open_roof.bind(at, late))
		if w.stage >= 3: _jobs.append(_give_way.bind(late))
		stage = maxi(stage, w.stage)
		_jobs.append(_done.bind(late))

	func _done(late: bool) -> void:
		if _stale: _rebuild()
		_hidden.clear()
		_tell()
		if late:
			_step(60.0)
			moves.clear()
		_send()

	func _work_on(ms: float) -> void:
		var end := Time.get_ticks_usec() + int(ms * 1000.0)
		while not _jobs.is_empty() and Time.get_ticks_usec() < end:
			var job: Callable = _jobs.pop_front()
			job.call()
			if not _first.is_empty():
				_jobs = _first + _jobs
				_first = []

	## The way of the wood on that side of the house, and the way out of it.
	func _side(at: Vector3) -> Vector3:
		var c := h.foot.get_center()
		var x := absf(at.x - c.x) - h.foot.size.x * 0.5
		var z := absf(at.z - c.y) - h.foot.size.y * 0.5
		return Vector3(signf(at.x - c.x), 0, 0) if x > z else Vector3(0, 0, signf(at.z - c.y))

	func _shot(at: Vector3, d: Vector3, k: float, late: bool) -> void:
		_hole(at, d, 0.056 * k, 0.17 * k)
		# and out on the other side, where it tears more
		var box := AABB(Vector3(h.foot.position.x, 0, h.foot.position.y), Vector3(h.foot.size.x, h.top, h.foot.size.y))
		var far: Variant = box.intersects_segment(at + d * 40.0, at)
		if far is Vector3 and (far as Vector3).distance_to(at) > 0.6:
			_hole(far, d, 0.085 * k, 0.30 * k)
			if not late:
				on.chips(h.at * (far as Vector3), (h.at.basis * d).normalized(), 44, 15.0, 24.0, 0.8)
				on.effects._once(on.effects._cloud({"n": 20, "life": 3.6, "dir": h.at.basis * d, "spread": 24.0, "speed": [1.0, 9.0], "size": [0.6, 1.5], "damp": 4.0, "alpha": 0.45, "colour": DUST, "g": -0.1}), h.at * (far as Vector3))

	func _hole(at: Vector3, d: Vector3, r: float, bare: float) -> void:
		if _holes.size() >= 24: _holes.pop_front()
		var n := _side(at)
		var grain := Vector3(absf(n.z), 0, absf(n.x)) if at.y < h.top else Vector3.UP
		_holes.append([at, r * _rng.randf_range(0.95, 1.2), d, bare * _rng.randf_range(0.8, 1.2), grain])
		# splinters that stand up round it
		var b := Timber.Bit.new()
		b.kind = Timber.Kind.BOARD
		var s := b.soup("torn")
		var out := n * (1.0 if n.dot(d) > 0.0 else -1.0)          # on the face the round leaves by
		for f: float in [1.0, -1.0]:
			for i in (11 if f > 0.0 else 6):
				var a := _rng.randf() * TAU
				var up := grain.cross(n)
				var ring := grain * cos(a) * 1.7 + up * sin(a)
				var p := at + ring * r * 1.25 + out * f * 0.05
				var lean := (out * f * _rng.randf_range(0.2, 1.0) * (1.0 if f > 0.0 else 0.4) + grain * signf(cos(a)) * _rng.randf_range(0.5, 1.4)).normalized()
				_sliver(s, p, lean, r * _rng.randf_range(0.16, 0.38), bare * _rng.randf_range(0.35, 1.15))
		_add(b, _nearest(at))

	static func _sliver(s: Timber.Soup, p: Vector3, d: Vector3, w: float, long: float) -> void:
		var x := d.cross(Vector3.UP if absf(d.y) < 0.9 else Vector3.RIGHT).normalized() * w
		var y := d.cross(x) * 0.5
		var tip := p + d * long
		for q: Array in [[p - x, p + x, x.cross(d).normalized()], [p + x, p + y, y + x], [p + y, p - x, y - x]]:
			Timber._face(s, [q[0], q[1], tip], (q[2] as Vector3).normalized(), [Vector2(p.x, 0), Vector2(p.x + w, 0), Vector2(p.x + w * 0.5, long)], [0.6, 0.7, 1.0])

	## The piece of a wall a place lies on: what is stuck there falls with it.
	func _nearest(at: Vector3) -> int:
		var best := INF
		var id := 0
		for i in bits.size():
			if show_[i] == 0.0: continue
			var b: Timber.Bit = bits[i]
			if b.kind == Timber.Kind.CEILING or b.kind == Timber.Kind.RAFTER: continue
			var d := (at - at.clamp(b.box.position, b.box.end)).length_squared()
			if d < best:
				best = d
				id = i
		return id

	func _add(b: Timber.Bit, parent := -1) -> int:
		if bits.size() >= WIDE * 4: return -1
		bits.append(b)
		var id := bits.size() - 1
		var root := parent
		while from.has(root): root = from[root]
		pose.append(pose[parent] if parent >= 0 else Transform3D())
		show_.append(1.0)
		if root >= 0: from[id] = root
		_stale = true
		return id

	func _rebuild() -> void:
		_stale = false
		var by := {}
		for i in range(t.bits.size(), bits.size()): if show_[i] > 0.0: _gather(bits[i], i, by)
		for part: String in _more: if not by.has(part): (_more[part] as MeshInstance3D).mesh = null
		for part: String in by:
			var m := Timber.mesh_of(by[part][0], by[part][1])
			if _more.has(part): (_more[part] as MeshInstance3D).mesh = m
			else: _more[part] = _hang(part, m)

	# ---- a breach

	func _breach(at: Vector3, d: Vector3, r: float, late: bool) -> void:
		r *= _rng.randf_range(0.92, 1.12)
		if _burns.size() >= 8: _burns.pop_front()
		_burns.append(Vector4(at.x, at.y, at.z, r * 1.55))
		var flung := [0]
		for i in bits.size():
			var b: Timber.Bit = bits[i]
			if show_[i] == 0.0 or b.kind == Timber.Kind.FAST or down.has(i) or b.parts.has("torn") and b.parts.size() == 1: continue
			var near := (at - at.clamp(b.box.position, b.box.end)).length()
			if near >= r: continue
			if b.kind == Timber.Kind.SLAB:
				if near < r * 0.6: _sag(i, 0.10, 0.12, late)
				continue
			_first.append(_break.bind(i, at, d, r, near, flung, late))

	func _break(i: int, at: Vector3, d: Vector3, r: float, near: float, flung: Array, late: bool) -> void:
		var b: Timber.Bit = bits[i]
		var a := b.axis.abs().max_axis_index()
		var half := sqrt(r * r - near * near)
		var s0 := at[a] - half * _rng.randf_range(0.7, 1.3)
		var s1 := at[a] + half * _rng.randf_range(0.7, 1.3)
		show_[i] = 0.0
		_hidden[i] = true
		var mid := _halve(i, s0, s1, b.box.position[a], b.box.end[a])
		if mid != null and (flung[0] < 9 and b.kind == Timber.Kind.LOG or flung[0] < 14 and _rng.randf() < 0.3):
			flung[0] += 1
			_fling(_add(mid, i), at, d, late)

	## What stands to both sides of a gap in a piece; gives back what was between.
	func _halve(i: int, s0: float, s1: float, lo: float, hi: float) -> Timber.Bit:
		var b: Timber.Bit = bits[i]
		var a := b.axis.abs().max_axis_index()
		var e := Vector3.ZERO
		e[a] = 1.0
		var ends := [Timber.Bit.new(), Timber.Bit.new(), Timber.Bit.new()]
		for part: String in b.parts:
			var one := Timber.split(b.parts[part], e * s0, e)
			var two := Timber.split(one[1], e * s1, e)
			var got := [one[0], two[0], two[1]]
			for k in 3: if not (got[k] as Timber.Soup).v.is_empty(): (ends[k] as Timber.Bit).parts[part] = got[k]
		var out: Timber.Bit = null
		for k in 3:
			var o: Timber.Bit = ends[k]
			if o.parts.is_empty(): continue
			var from_: float = [lo, maxf(s0, lo), s1][k]
			var to: float = [s0, minf(s1, hi), hi][k]
			o.kind = b.kind
			o.axis = b.axis
			o.r = b.r
			o.box = b.box
			o.box.position[a] = from_
			o.box.size[a] = maxf(0.01, to - from_)
			if to - from_ < 0.22: continue
			for q: Array in [[from_, -1.0, k > 0 and s0 > lo or k == 2], [to, 1.0, k < 2 and s1 < hi or k == 0]]:
				if not q[2] or to == hi and float(q[1]) > 0.0 or from_ == lo and float(q[1]) < 0.0: continue
				_tear(o, b, a, q[0], q[1])
			if k == 1:
				out = o
				continue
			var id := _add(o, i)
			# what has lost its hold on one side hangs down from the other
			var free := s0 if k == 0 else s1
			var held := lo if k == 0 else hi
			if b.kind == Timber.Kind.LOG and _rng.randf() < 0.55 and absf(free - held) < 5.0:
				var c := b.box.get_center()
				c[a] = held
				var hang := _rng.randf_range(0.006, 0.035) * signf(free - held)
				var turn := Basis(e.cross(Vector3.DOWN).normalized(), hang) if a != 1 else Basis()
				pose[id] = Transform3D(turn, c - turn * c) * pose[id]
		return out

	func _tear(o: Timber.Bit, b: Timber.Bit, a: int, s: float, way: float) -> void:
		var e := Vector3.ZERO
		e[a] = way
		var c := b.box.get_center()
		c[a] = s
		var size := b.box.size
		size[a] = 0.0
		if b.kind == Timber.Kind.BOARD:
			var w := size.max_axis_index()
			var x := Vector3.ZERO
			x[w] = 1.0
			var thin := size[3 - a - w]
			if size[w] < 0.03 or thin > size[w] * 0.8: return
			Timber.torn(o.soup("torn"), c, e, size[w] * 0.5, _rng.randf_range(0.10, 0.28), _rng, x, clampf(thin / size[w], 0.08, 1.0))
		else: Timber.torn(o.soup("torn"), c, e, b.r * 0.93, _rng.randf_range(0.16, 0.5), _rng)

	func _floor(p: Vector3) -> float:
		if h.foot.grow(-0.2).has_point(Vector2(p.x, p.z)): return t.floor_
		var q := h.at * p
		return (q_height(q) - h.at.origin.y) / h.at.basis.y.length()

	func q_height(q: Vector3) -> float: return on.world.ground.height(q.x, q.z)

	## A piece is thrown: it flies, comes down flat somewhere and stays.
	func _fling(i: int, at: Vector3, d: Vector3, late: bool) -> void:
		if i < 0: return
		var out := -_side(at) if _rng.randf() < 0.45 else _side(at)
		var v := out * _rng.randf_range(1.5, 6.5) + Vector3(_rng.randfn(0, 1.6), _rng.randf_range(0.5, 5.0), _rng.randfn(0, 1.6)) + d * 1.0
		_drop(i, v, _rng.randfn(0.0, 0.035), late, 0.0)

	## A free fall from where it is to the ground there. `tilt`: how far from level it comes to lie.
	func _drop(i: int, v: Vector3, tilt: float, late: bool, wait: float, on_: float = 0.0) -> void:
		var b: Timber.Bit = bits[i]
		var c := b.box.get_center()
		var from_ := pose[i] * c
		var time := 0.8
		var to := from_
		for k in 3:
			to = Vector3(from_.x + v.x * time, 0, from_.z + v.z * time)
			to.y = _floor(to) + minf(b.r, 0.2) + on_
			var deep := maxf(0.02, from_.y - to.y)
			time = (v.y + sqrt(maxf(0.0, v.y * v.y + 2.0 * G * deep))) / G
		var q := pose[i].basis.get_rotation_quaternion()
		var way := q * b.axis
		var flat := Vector3(way.x, 0, way.z)
		if flat.length() < 0.2: flat = Vector3(v.x + 0.01, 0, v.z)
		flat = flat.normalized().rotated(Vector3.UP, _rng.randfn(0.0, 0.12 if b.kind == Timber.Kind.SLAB else 0.7))
		var turned := Quaternion(flat.cross(Vector3.UP).normalized(), tilt) * Quaternion(way, flat) * q
		if way.dot(flat) < -0.99: turned = q
		moves[i] = {"t": 60.0 if late else -wait, "time": time, "c": c, "a": from_, "b": to, "v": v.y, "q": q, "to": turned}
		down[i] = true

	func _sag(i: int, tilt: float, low: float, late: bool, wait := 0.0) -> void:
		if down.has(i) or moves.has(i): return
		var b: Timber.Bit = bits[i]
		var c := b.box.get_center()
		var q := pose[i].basis.get_rotation_quaternion()
		moves[i] = {"t": 60.0 if late else -wait, "time": _rng.randf_range(0.5, 1.1), "c": c, "a": pose[i] * c, "b": pose[i] * c + Vector3.DOWN * low * _rng.randf_range(0.5, 1.3), "sag": true,
			"q": q, "to": Quaternion(b.axis, _rng.randfn(0.0, tilt)) * Quaternion(Vector3(b.axis.z, 0, -b.axis.x).normalized(), _rng.randfn(0.0, tilt)) * q}

	# ---- a part of the roof

	func _open_roof(at: Vector3, late: bool) -> void:
		var u := 0 if t.along_x else 2
		var w := 2 - u
		var mid := h.foot.get_center()
		var c := Vector3(mid.x, 0, mid.y)
		var side := signf(at[w] - c[w])
		var gable := _side(at)[u] != 0.0
		var reach := 1.9
		for i in t.bits.size():
			var b: Timber.Bit = bits[i]
			if show_[i] == 0.0 or down.has(i): continue
			var p := b.box.get_center()
			var along := absf(p[u] - at[u])
			var there := along < reach + b.box.size[u] * 0.25 and (gable or signf(p[w] - c[w]) == side)
			var wait := _rng.randf_range(0.15, 0.5) + along * 0.08
			match b.kind:
				Timber.Kind.SLAB:
					if there:
						# it comes down between the walls, not through them
						var v := Vector3.ZERO
						for k: int in [u, w]:
							var room := maxf(0.0, (h.foot.size.x if k == 0 else h.foot.size.y) * 0.5 - 0.35 - b.box.size[k] * 0.5)
							var off := p[k] - c[k]
							v[k] = (clampf(off, -room, room) * (1.0 if k == u else _rng.randf_range(0.6, 1.0)) - off) / 0.78
						var stay := _rng.randf_range(0.25, 0.7)
						_drop(i, v, _rng.randfn(0.0, 0.16), late, wait, _rng.randf_range(0.15, 0.6))
						# it stays half as steep as it lay: the lower edge leans on the wall
						moves[i].to = moves[i].q.slerp(Quaternion(b.axis, signf(p[w] - c[w]) * stay * (1.0 if u == 2 else -1.0)) * moves[i].q, 1.0)
					elif along < reach + 2.6: _sag(i, 0.035, 0.10, late, wait)
				Timber.Kind.RAFTER:
					if there and _rng.randf() < 0.62: _drop(i, Vector3.ZERO, _rng.randf_range(-0.5, 0.5), late, wait + 0.1, _rng.randf_range(0.1, 0.5))
					elif there: _sag(i, 0.12, 0.10, late, wait)
				Timber.Kind.CEILING:
					if there and _rng.randf() < 0.6: _drop(i, Vector3.ZERO, _rng.randf_range(-0.5, 0.5), late, wait + 0.12, _rng.randf_range(0.0, 0.3))
				Timber.Kind.BOARD:
					if p.y > h.top + 0.1 and there and _rng.randf() < 0.7: _drop(i, Vector3(_rng.randfn(0, 0.6), 0, _rng.randfn(0, 0.6)), 0.1, late, wait)
		_gloom = 0.55
		if late: return
		var over := Vector3(at.x, h.top + 0.4, at.z).lerp(c + Vector3.UP * h.top, 0.4)
		on.sound.play("timber", h.at * over, 9.0, 1.0, 1500.0)
		on.after(0.75, func() -> void:
			on.roll(h.at * Vector3(over.x, 0.5, over.z), 2.2, 0.5)
			on.chips(h.at * over, Vector3.UP, 120, 5.0, 85.0, 0.8, STRAW, true))

	# ---- the whole of it

	func _give_way(late: bool) -> void:
		falls = 60.0 if late else 0.0
		for i in bits.size():
			var b: Timber.Bit = bits[i]
			if show_[i] == 0.0 or b.kind == Timber.Kind.FAST or down.has(i): continue
			var root: int = from.get(i, i)
			if _track != null and _track.ids.has(root): moves[i] = {"row": _track.ids[root], "from": pose[i], "t": falls, "c": (bits[root] as Timber.Bit).box.get_center()}
			elif _track == null: _drop(i, Vector3(_rng.randfn(0, 0.8), 0, _rng.randfn(0, 0.8)), _rng.randfn(0.0, 0.25), late, _rng.randf_range(0.0, 0.5) + maxf(0.0, h.top - b.box.get_center().y) * 0.12, _rng.randf_range(0.0, 0.8))
		if late:
			_gloom = 0.0
			return
		var mid := h.at * Vector3(h.foot.get_center().x, 0, h.foot.get_center().y)
		var r := (h.foot.size.x + h.foot.size.y) * 0.25
		on.sound.play("collapse", mid + Vector3.UP * 2.0, 13.0, 1.0, 2200.0)
		on.after(0.25, func() -> void: on.effects._once(on.effects._cloud({"n": 40, "life": 5.0, "burst": 0.5, "box": Vector3(r, 0.3, r), "dir": Vector3.UP, "spread": 70.0, "speed": [0.3, 2.2], "size": [1.2, 2.6], "damp": 1.5, "alpha": 0.4, "colour": DUST, "g": -0.2}), mid + Vector3.UP * h.top))
		on.after(1.0, func() -> void:
			on.roll(mid, r, 1.5)
			on.chips(mid + Vector3.UP * 1.5, Vector3.UP, 220, 7.0, 80.0, 0.9, STRAW if t.cover == "thatch" else FRESH * 0.8, true))
		on.after(1.7, func() -> void: on.roll(mid + Vector3(0.6, 0, -0.4), r * 0.8, 0.8))
		if _rng.randf() < BURNS and not _burns.is_empty():
			var at: Array = []
			for i in 3: at.append(mid + h.at.basis * Vector3(_rng.randf_range(-0.6, 0.6) * h.foot.size.x * 0.5, 0.9, _rng.randf_range(-0.6, 0.6) * h.foot.size.y * 0.5))
			on.after(3.0, on.kindle.bind(at, 0.55))

	func _process(dt: float) -> void:
		if not _jobs.is_empty(): _work_on(4.0)
		if moves.is_empty() and falls < 0.0: return
		_step(dt)
		_send()
		if falls >= 0.0:
			_gloom = clampf(1.0 - falls / 1.4, 0.0, _gloom)
			_tell()
			if moves.is_empty(): falls = -1.0

	func _step(dt: float) -> void:
		if falls >= 0.0: falls += dt
		for i: int in moves.keys():
			var m: Dictionary = moves[i]
			m.t += dt
			var s: float = m.t
			if m.has("row"):
				var x := _track.pose(m.row, s, m.c)
				# a piece that hung askew already goes over into the common fall
				pose[i] = (m.from as Transform3D).interpolate_with(x, smoothstep(0.0, 0.6, s))
				if s > _track.frames / _track.rate: moves.erase(i)
				continue
			if s <= 0.0: continue
			var time: float = m.time
			var k := minf(1.0, s / time)
			var c: Vector3 = (m.a as Vector3).lerp(m.b, k)
			if m.has("sag"): k = ease(k, 2.4)
			else:
				var st := minf(s, time)
				c.y = m.a.y + m.v * st - G * 0.5 * st * st if k < 1.0 else float(m.b.y)
				# it jumps once and lies
				if s > time: c.y += 0.05 * maxf(0.0, sin((s - time) / 0.22 * PI)) * (1.0 if s < time + 0.22 else 0.0)
			var q := (m.q as Quaternion).slerp(m.to, k)
			pose[i] = Transform3D(Basis(q), c - q * (m.c as Vector3))
			if s > time + 0.25: moves.erase(i)
