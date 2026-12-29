extends SceneTree
## What shells do to trees and houses: how many rounds each kind takes, what is in the way afterwards, whether a game
## that is only told of it comes to the same; and pictures of it.
## godot --headless --path godot --fixed-fps 60 --script res://tests/ruin.gd
## godot --path godot --fixed-fps 30 --script res://tests/ruin.gd -- <folder> house_0|tree:birch [he=2] [ap=4] [turn=35] [far=17] [clean=1]
## (one plan of pictures: whole, holes, breach, falling, the heap)

const ROW := 60.0


## Flat land with a few things on it, there in a moment.
class Yard extends World:
	func lay(built: Array, plants: Dictionary, seen: bool) -> Yard:
		data = {"built": built, "beyond": [], "plants": plants, "sun": {"azimuth": 150.0}}
		half = 512.0
		ground = Ground.flat()
		ground.half = half
		scenery.ground = ground
		trail = Trail.new()
		add_child(trail)
		if seen: _show()
		growth = Growth.new()
		add_child(growth)
		growth.setup(ground, scenery)
		var rng := RandomNumberGenerator.new()
		rng.seed = 5
		for kind: String in plants: growth.plant(kind, plants[kind], rng)
		growth.root_all()
		village = Village.new()
		add_child(village)
		village.setup(self)
		return self

	func _show() -> void:
		var flat := Image.create_empty(4, 4, false, Image.FORMAT_RF)
		RenderingServer.global_shader_parameter_set("land_frame", Vector4(half, 0.5 / half, 0.25, 0.0))
		RenderingServer.global_shader_parameter_set("land_height", ImageTexture.create_from_image(flat))
		RenderingServer.global_shader_parameter_set("land_trail", trail.get_texture())
		_sky()
		sun.directional_shadow_max_distance = 90.0
		var o := MeshInstance3D.new()
		var q := PlaneMesh.new()
		q.size = Vector2(600, 600)
		o.mesh = q
		var m := StandardMaterial3D.new()
		m.albedo_texture = load("res://assets/tex/meadow_c.png") if ResourceLoader.exists("res://assets/tex/meadow_c.png") else null
		m.albedo_color = Color(0.7, 0.7, 0.6) if m.albedo_texture else Color(0.16, 0.19, 0.07)
		m.uv1_scale = Vector3.ONE * 200.0
		m.roughness = 1.0
		o.material_override = m
		add_child(o)

	func follow(_eye: Vector3) -> void: pass


var world: Yard
var battle: Battle
var bad := 0


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.is_empty(): _count()
	else: _pictures(a)


func _stage(built: Array, plants: Dictionary, seen: bool) -> void:
	world = Yard.new()
	root.add_child(world)
	world.lay(built, plants, seen)
	battle = Battle.new()
	battle.set_process(false)
	battle.set_physics_process(false)
	battle.set_process_input(false)
	battle.world = world
	battle.effects = Effects.new().setup(world)
	battle.sound = Sound.new()
	root.add_child(battle.effects)
	root.add_child(battle.sound)
	battle.havoc = Havoc.new().setup(battle)
	root.add_child(battle.havoc)
	battle.shells.ground = world.ground
	battle.shells.scenery = world.scenery
	battle.shells.impact.connect(func(kind: String, info: Dictionary) -> void:
		battle.effects.impact(kind, info)
		battle.havoc.impact(kind, info))


## A round from there to there, all its way at once.
func _fire(from: Vector3, to: Vector3, tank: String, type: String) -> void:
	var spec: Dictionary = Spec.of(tank)
	battle.shells.fire({"pos": from, "dir": (to - from).normalized(), "shell": spec.shells[type], "type": type, "shooter": null})
	for i in 40: battle.shells.step(1.0 / 120.0)
	battle.shells.live.clear()


func _say(ok: bool, what: String) -> void:
	if not ok: bad += 1
	print(("  ок   " if ok else " МИМО  ") + what)


# ---- the numbers

func _count() -> void:
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/village/kit.json"))
	var names: Array = []
	var built: Array = []
	for name_: String in kit.models:
		if Village.small_(kit.models[name_]): continue
		names.append(name_)
		for k in 4: built.append([name_, (names.size() - 9) * 45.0, (k - 1) * ROW, 0.6 * k, 1.0, 0.0])
	var flora: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/flora/kit.json"))
	var plants := {}
	for kind: String in flora:
		if flora[kind]["class"] == "tree": plants[kind] = [[(plants.size() - 8) * 30.0, 300.0, float(flora[kind].high), 0.0], [(plants.size() - 8) * 30.0, 340.0, float(flora[kind].high), 0.0]]
	_stage(built, plants, false)
	await process_frame
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var sc := world.scenery
	_say(sc.houses.size() == names.size() * 4, "домов %d" % sc.houses.size())
	print("%-12s %8s %8s %8s %8s" % ["", "88 HE", "85 HE", "88 AP", "85 AP"])
	for h in sc.houses:
		h.hp = h.full
	var by := {}
	for h in sc.houses:
		if not by.has(h.model): by[h.model] = []
		by[h.model].append(h)
	for name_: String in names:
		var got: Array = []
		for k in 4:
			var h: Scenery.House = by[name_][k]
			var n := 0
			while h.stage < 3 and n < 60:
				n += 1
				var mid := h.at * Vector3(h.foot.get_center().x + rng.randf_range(-0.3, 0.3) * h.foot.size.x, rng.randf_range(0.9, h.top * 0.8), h.foot.get_center().y + rng.randf_range(-0.3, 0.3) * h.foot.size.y)
				_fire(mid + Vector3(rng.randf_range(-3.0, 3.0), 0.3, -14.0 if k % 2 else 14.0), mid, ["tiger", "t34"][k % 2], ["HE", "HE", "AP", "AP"][k])
			got.append(n)
			for i in 2: await physics_frame
		var ok: bool = got[0] >= 1 and got[0] <= 7 and got[2] >= got[0] * 3 and got[2] < 40
		if name_.begins_with("house_"): ok = ok and got[0] in [2, 3, 4] and got[2] >= 9
		_say(ok, "%-12s %5d %8d %8d %8d" % [name_, got[0], got[1], got[2], got[3]])
	for i in 60 * 4: await process_frame
	# every kind of tree, as high as it is drawn, by rounds that fly
	print("%-10s ствол  высота   88 AP  85 AP" % "")
	for kind: String in plants:
		var got: Array = []
		var t: Scenery.Stem
		for k in 2:
			t = _nearest(Vector3(plants[kind][k][0], 0, plants[kind][k][1]))
			var n := 0
			while t.up and n < 12:
				n += 1
				_fire(t.pos + Vector3(0, 1.6, 12.0), t.pos + Vector3.UP * 1.5, ["tiger", "t34"][k], "AP")
			got.append(n)
			if absf(t.stump - 1.5) > 0.15 and t.h > 4.0: _say(false, "пень %.2f м" % t.stump)
		_say(got[0] < 6 and got[1] < 6, "%-10s %.2f %6.1f %6d %6d" % [kind, t.r * 2.0, t.h, got[0], got[1]])
	for i in 60 * 6: await process_frame
	# what is in the way of a heap
	for name_: String in ["house_0", "barn_0"]:
		var h: Scenery.House = by[name_][0]
		var c := h.at * Vector3(h.foot.get_center().x, 0, h.foot.get_center().y)
		var side := h.at.basis.x.normalized() * (h.foot.size.x * 0.5 + 6.0) if h.foot.size.x < h.foot.size.y else h.at.basis.z.normalized() * (h.foot.size.y * 0.5 + 6.0)
		var up := world.ground.height(c.x, c.z)
		_say(up > 0.5 and up < 1.5, "%s: куча в середине %.2f м" % [name_, up])
		_say(world.ground.surface(c.x, c.z) == Spec.SURFACES.mud, "%s: по куче медленно" % name_)
		var off := h.at.basis.z.normalized() * 1.9 if h.foot.size.x < h.foot.size.y else h.at.basis.x.normalized() * 1.9
		_say(not sc.blocked(c - side + off + Vector3.UP * 2.2, c + side + off + Vector3.UP * 2.2), "%s: над кучей видно" % name_)
		_say(not sc.roofed(c + Vector3.UP * 1.6, c + Vector3.UP * 12.0), "%s: крыши нет" % name_)
		if not h.stoves.is_empty():
			var st: Vector3 = h.at * Vector3(h.stoves[0].x, 1.4, h.stoves[0].y)
			_say(sc.blocked(st - side, st + side), "%s: печь стоит" % name_)
	await _drives(by.barn_0[0])
	# a game that is only told
	var other := Scenery.new()
	other.ground = Ground.flat()
	for h in sc.houses:
		var keys: Array[int] = []
		keys.append(other.add_solid(h.at * Transform3D(Basis(), Vector3(0, 1.4, 0)), Vector3(3, 1.4, 4), false))
		other.add_house(h.model, h.at, h.foot, h.top, keys, -1)
	for w in sc.wounds:
		var p := Wire.new()
		p.any(w)
		var r := Wire.new(p.b)
		other.take(r.rbook())
	var same := other.ground.heaps.size() == world.ground.heaps.size()
	for h in sc.houses: same = same and other.houses[h.n].stage == h.stage and absf(other.houses[h.n].hp - h.hp) < 1e-4
	_say(same, "рассказано по сети: %d ран, %d куч" % [sc.wounds.size(), other.ground.heaps.size()])
	_trees()


## A tank against the long way through a heap, and beside it over the open ground: slower, but it gets over.
func _drives(a: Scenery.House) -> void:
	var took: Array = []
	var top := 0.0
	for k in 2:
		var c := a.at * Vector3(a.foot.get_center().x, 0, a.foot.get_center().y) + (Vector3(-22.0, 0, 0) if k else Vector3.ZERO)
		var t := Tank.new().setup("tiger", world.ground)
		root.add_child(t)
		t.place(c.x, c.z - 13.0, 0.0)
		var n := 0
		while t.position.z < c.z + 11.0 and n < 60 * 40:
			t.orders.throttle = 1.0
			n += 1
			await physics_frame
			top = maxf(top, t.position.y)
		took.append(n / float(Engine.physics_ticks_per_second))
		t.queue_free()
	_say(took[0] < 20.0 and took[0] > float(took[1]) * 1.03 and top > 0.35, "через кучу 24 м за %.1f с, рядом по полю за %.1f с, поднялся на %.2f м" % [took[0], took[1], top])


func _nearest(p: Vector3) -> Scenery.Stem:
	var best: Scenery.Stem = null
	for s: Scenery.Stem in world.scenery.trees:
		if best == null or s.pos.distance_to(p) < best.pos.distance_to(p): best = s
	return best


func _trees() -> void:
	var g := Ground.flat()
	print("ствол, м      88 AP  85 AP   75 AP    88 HE в ствол   88 HE в земле рядом (2 м)")
	for d: float in [0.24, 0.3, 0.4, 0.5, 0.7, 1.0]:
		var got: Array = []
		for q: Array in [[88.0, 1.0], [85.0, 1.0], [75.0, 1.0], [88.0, 2.0]]:
			var sc := Scenery.new()
			sc.ground = g
			var key := sc.add_tree(Vector3.ZERO, d * 0.5 / 0.35, 15.0)
			var n := 0
			while sc.find_tree(key).up and n < 30:
				n += 1
				sc.fell(key, Vector3.RIGHT, q[0] * q[1], 1.6)
			got.append(n)
			if absf(sc.find_tree(key).stump - 1.6) > 0.01 or sc.felled.size() != 1: _say(false, "пень")
		var sc2 := Scenery.new()
		sc2.ground = g
		var key2 := sc2.add_tree(Vector3.ZERO, d * 0.5 / 0.35, 15.0)
		var m := 0
		while sc2.find_tree(key2).up and m < 30:
			m += 1
			sc2.burst(Vector3(2, 0, 0), 88.0)
		_say(got[0] <= 5, "%.2f %12d %6d %7d %12d %14s" % [d, got[0], got[1], got[2], got[3], str(m) if m < 30 else ">30"])
	print("bad ", bad)
	quit(bad)


# ---- the pictures

var _cam: Camera3D
var _dir := ""
var _no := 0
var _clean := false          ## without dust: to see the wood

func _shot(name_: String) -> void:
	for i in 2: await process_frame
	root.get_texture().get_image().save_jpg("%s/%02d_%s.jpg" % [_dir, _no, name_], 0.92)
	print("picture ", _no, " ", name_)
	_no += 1


## Time goes on, drawn or not (the dust is reckoned only where it is drawn).
func _wait(s: float, seen := true) -> void:
	seen = seen and not _clean
	RenderingServer.render_loop_enabled = seen
	root.disable_3d = not seen
	# dust is only reckoned where it is drawn: what would have blown away by then is taken away
	if not seen and s > 4.0:
		for p in battle.effects.get_children(): if p is GPUParticles3D: p.queue_free()
	for i in int(s * 30.0): await process_frame
	RenderingServer.render_loop_enabled = true
	root.disable_3d = false


func _look(at: Vector3, turn: float, far: float, up: float, fov := 50.0) -> void:
	var p := at + Vector3(sin(deg_to_rad(turn)), 0, cos(deg_to_rad(turn))) * far
	p.y = up
	_cam.fov = fov
	_cam.look_at_from_position(p, at)


func _pictures(a: PackedStringArray) -> void:
	_dir = a[0]
	var what := a[1]
	var o := {"he": 3.0, "ap": 4.0, "turn": 35.0, "far": 17.0, "side": 0.0, "up": 2.6}
	for q in a.slice(2): o[q.get_slice("=", 0)] = q.get_slice("=", 1).to_float()
	RenderingServer.render_loop_enabled = false
	root.disable_3d = true
	root.msaa_3d = Viewport.MSAA_2X
	seed(int(o.get("seed", 4.0)))
	var tree := what.begins_with("tree:")
	if tree: _stage([], {what.substr(5): [[0.0, 0.0, 13.0, 0.4], [9.0, -12.0, 12.0, 2.0], [-9.0, -16.0, 14.0, 4.0]]}, true)
	else: _stage([[what, 0.0, 0.0, 0.0, 1.0, 0.0]], {}, true)
	battle.effects.visible = o.get("clean", 0.0) == 0.0
	_clean = not battle.effects.visible
	_cam = Camera3D.new()
	_cam.near = 0.05
	_cam.far = 2000.0
	root.add_child(_cam)
	_cam.current = true
	await process_frame
	battle.havoc.rehearse(_cam)
	if tree: await _tree_plan(o)
	else: await _house_plan(o)
	quit()


func _house_plan(o: Dictionary) -> void:
	var h := world.scenery.houses[0]
	var c := Vector3(h.foot.get_center().x, 1.9, h.foot.get_center().y)
	# the long wall is shot at from +x or +z
	var n := Vector3.RIGHT if h.foot.size.x < h.foot.size.y else Vector3.BACK
	var e := Vector3(n.z, 0, n.x)
	var face := n * (minf(h.foot.size.x, h.foot.size.y) * 0.5)
	var base := rad_to_deg(atan2(n.x, n.z))
	_look(c, base + o.turn, o.far, o.up)
	await _wait(0.1)
	await _shot("whole")
	var spots := [-0.22, 0.12, 0.27, -0.05, 0.2, -0.3]
	for i in int(o.ap):
		var p: Vector3 = c + face + e * float(spots[i % 6]) * maxf(h.foot.size.x, h.foot.size.y)
		p.y = 1.1 + 0.37 * (i % 4)
		_fire(p + n * 30.0 + e * 4.0, p, "tiger", "AP")
	if o.ap > 0:
		await _wait(0.1)
		await _shot("ap_hit")
		await _wait(5.0, false)
		await _shot("ap_holes")
		var p: Vector3 = c + face + e * float(spots[0]) * maxf(h.foot.size.x, h.foot.size.y)
		p.y = 1.3
		_look(p, base + 25.0, 2.6, 1.7)
		await _shot("ap_close")
		_look(c, base + 180.0 + o.turn, o.far, o.up)
		await _shot("ap_behind")
		_look(c, base + o.turn, o.far, o.up)
	for i in int(o.he):
		if h.stage >= 3: break
		var p: Vector3 = c + face + e * float([0.16, -0.24, 0.02, 0.3, -0.1][i % 5]) * maxf(h.foot.size.x, h.foot.size.y)
		p.y = 1.35 + 0.2 * (i % 2)
		_fire(p + n * 30.0, p, "tiger", "HE")
		if h.stage < 3:
			await _wait(0.12)
			await _shot("he%d_hit" % (i + 1))
			await _wait(0.8)
			await _shot("he%d_after" % (i + 1))
			await _wait(9.0, false)
			await _wait(0.1)
			await _shot("he%d_clear" % (i + 1))
			_look(p, base + 30.0, 5.0, 1.9, 60.0)
			await _shot("he%d_close" % (i + 1))
			_look(c, base + o.turn, o.far, o.up)
	if h.stage < 3: return
	var t := 0.0
	for s: float in [0.35, 0.7, 1.1, 1.6, 2.6, 4.5]:
		await _wait(s - t)
		t = s + 0.07
		await _shot("fall_%.1f" % s)
	await _wait(14.0, false)
	await _wait(1.0)
	await _shot("heap")
	_look(c - Vector3.UP * 1.0, base + o.turn - 60.0, o.far * 0.62, 1.7, 60.0)
	await _shot("heap_near")
	_look(c - Vector3.UP * 1.0, base + o.turn + 150.0, o.far * 0.8, 4.5, 55.0)
	await _shot("heap_behind")


func _tree_plan(o: Dictionary) -> void:
	var t := _nearest(Vector3.ZERO)
	var at := t.pos + Vector3.UP * t.h * 0.42
	var far := t.h * 1.35
	print("stem %.2f m, %.1f m high, bears %.0f" % [t.r * 2.0, t.h, t.hp])
	_look(at, o.turn, far, 2.2, 55.0)
	await _wait(0.1)
	await _shot("tree_whole")
	var n := 0
	if o.get("near", 0.0) > 0.0:
		_fire(t.pos + Vector3(0.0, 3.0, 9.0), t.pos + Vector3(float(o.near), 0.0, 0.0), "tiger", "HE")
		for s: float in [0.15, 0.8, 2.0, 6.0]:
			await _wait(s)
			await _shot("tree_burst_%.1f" % s)
		return
	while t.up and n < 8:
		n += 1
		_fire(t.pos + Vector3(-25.0, 1.9, 2.0), t.pos + Vector3.UP * 1.7, "tiger", "AP")
		await _wait(0.12)
		await _shot("tree_hit%d" % n)
		if t.up:
			_look(t.pos + Vector3.UP * 1.7, 60.0 if n % 2 else -60.0, 2.4, 1.8)
			await _wait(1.0)
			await _shot("tree_scar%d" % n)
			_look(at, o.turn, far, 2.2, 55.0)
	print("rounds ", n)
	for s: float in [0.8, 0.8, 0.8, 0.8, 1.0]:
		await _wait(s)
		await _shot("tree_falls")
	await _wait(6.0, false)
	await _shot("tree_lies")
	_look(t.pos + Vector3.UP * 1.4, o.turn - 30.0, 3.4, 1.9)
	await _shot("stump")
