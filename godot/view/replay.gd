class_name Replay extends Node3D
## The kill once more, slowly: the round on its way, through the plate, and what it did behind
## it. Nothing here is made up. The way is the one the round flew, the hole is the hole in the
## tank, and every splinter goes where the reckoning of the hit sent it (Vitals.film).
## The world stands still meanwhile; this has a clock of its own.

signal done

const MEN := {"driver": "Механик-водитель", "gunner": "Наводчик", "commander": "Командир", "loader": "Заряжающий", "radio": "Стрелок-радист"}
const SHELL := {"AP": "Бронебойный", "APHE": "Бронебойный с зарядом", "APCR": "Подкалиберный", "HE": "Осколочно-фугасный", "HEAT": "Кумулятивный"}
const TANK := {"tiger": "Tiger 131", "t34": "Т-34-85"}
const RED := Color(1.0, 0.24, 0.12)
const AMBER := Color(1.0, 0.66, 0.18)
const PALE := Color(0.86, 0.90, 0.92)
const MANY := 10               ## that many can be read
const TURN := 0.045              ## rad/s the eye goes round the tank with
const NEAR_SHOT := 7.0          ## m before the plate where the eye waits for it

var cam := Camera3D.new()
var on := false
var by_hand := false            ## a test moves the clock itself
var t := 0.0
var film := {}                  ## what is being shown: see Battle.reel
var notes: Array = []           ## what was struck: {at, text, tone, born, key}
var _lit: Array = []            ## parts of the model with a red coat on
var _close := false
var _far_shade := 0.0
var marks_at := {}              ## when what happens: chase, plate, touch, open, burst, last, end
var world: World
var battle: Battle
var _view: Node3D
var _pose: Array = []
var _hidden: Array = []
var _guts: Node3D
var _parts := {}                ## "crew_<role>" or a part of the machinery -> {mats, nodes, box | real | places}
var _plan_of: Anatomy
var _stand := {}
var _under: Array = []          ## the frames: hull, turret, gun, what runs back
var _ghost: ShaderMaterial
var _bare: Array = []           ## the armour's materials
var _veil: MeshInstance3D
var _round: MeshInstance3D
var _streak: MeshInstance3D
var _flash: MeshInstance3D
var _shards: Array = []
var _rays: Array = []           ## {o, d, end, main} in the world
var _path: PackedVector3Array
var _runs: PackedFloat32Array
var _entry: Vector3
var _way: Vector3
var _b_from: Vector3
var _c_dir: Vector3
var _mid: Vector3
var _sparks: Array = []
var _last := 0
var _brief := false
var _hole: Breach
var _said := {}
var _sounds: Array = []
static var _kit := {}


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cam.near = 0.02
	cam.far = 7000.0
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)


## Meshes are read once, while the fight is being got ready.
static func warm() -> void:
	if not _kit.is_empty(): return
	var scene: Node = (load("res://assets/t34/guts.glb") as PackedScene).instantiate()
	for c: Node in scene.find_children("*", "MeshInstance3D", true, false): _kit[String(c.name)] = (c as MeshInstance3D).mesh
	scene.free()
	for k: String in _kit: if not k.begins_with("round") and not k.begins_with("shard"): Effects._solid(_kit[k]).intersect_ray(Vector3.UP * 9.0, Vector3.DOWN)


static func _mat(sh: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % sh)
	return m


# ---- getting ready

func start(b: Battle, f: Dictionary, brief := false) -> void:
	if on: stop()
	warm()
	battle = b
	world = b.world
	film = f
	_brief = brief
	t = 0.0
	notes = []
	_said = {}
	_view = b.views[f.target]
	_dress()
	_furnish()
	_trace()
	_plan()
	_choose_eyes()
	_last = Time.get_ticks_usec()
	on = true
	visible = true
	step(0.0)


func stop() -> void:
	if not on: return
	on = false
	visible = false
	_shade(false)
	for m: ShaderMaterial in _bare: m.set_shader_parameter("bare", Vector4.ZERO)
	for o: GeometryInstance3D in _ghosted(): o.material_overlay = null
	for o: GeometryInstance3D in _lit: o.material_overlay = null
	_lit = []
	if _open():
		_view.set_inside(false)
		for m: ShaderMaterial in _view.inside_mats: m.set_shader_parameter("study", 0.0)
	if _hole:
		_show_hole(true)
	if not _pose.is_empty():
		_view._was = _pose[0]
		_view._now = _pose[1]
	_view.process_mode = Node.PROCESS_MODE_INHERIT
	_view.set_physics_process(true)
	if battle.fires.has(film.target): battle.fires[film.target].whole(false)
	_view.tracks.film_end()
	_view.wreck(false)          # its Pyre paints it again as it is
	for o: Node3D in _hidden: if is_instance_valid(o): o.visible = true
	_hidden = []
	for o: Node in [_guts, _veil, _round, _streak, _flash]: if o: o.queue_free()
	_guts = null
	for o: Node in _shards + _sounds: if is_instance_valid(o): o.queue_free()
	_shards = []
	_sounds = []
	_parts = {}


## The tank as it stood when the round came: its place, the way its gun pointed, unburnt.
func _dress() -> void:
	_pose = [_view._was, _view._now]
	_view._was = film.film.pose
	_view._now = film.film.pose
	if battle.fires.has(film.target): battle.fires[film.target].whole(true)
	_view.process_mode = Node.PROCESS_MODE_ALWAYS
	_view.set_physics_process(false)
	_view.wreck(false)
	_view.shot_age = 99.0
	_view.tracks.film(film.film)
	_view._process(0.0)
	_hidden = []
	for o: Node in [battle.effects] + battle.fires.values():
		if o is Node3D and is_instance_valid(o) and o.visible:
			o.visible = false
			_hidden.append(o)
	_hole = film.get("hole")
	if not is_instance_valid(_hole): _hole = null
	if _hole: _show_hole(false)
	_bare = _view.mats.filter(func(m: ShaderMaterial) -> bool: return not _rolls(m))
	_ghost = _mat("ghost")
	for o: GeometryInstance3D in _ghosted(): o.material_overlay = _ghost
	if _open():
		_view.open_up(true)
		for m: ShaderMaterial in _view.inside_mats:
			m.set_shader_parameter("from_outside", 0.0)
			m.set_shader_parameter("study", 1.0)
		_view.light_inside(1.0, 0.6, 0.0, 1.9)
		# the painted walls go with the armour they are painted on: what stands behind them is the point
		for w: String in ["hull_inner", "turret_inner"]: _view.parts[w].visible = false


## Tracks and wheels stay as they are: they carry the picture.
func _rolls(m: ShaderMaterial) -> bool:
	return m == _view.mats[_view.OUTSIDE.find("run")]


## Is there a real inside to be looked into?
func _open() -> bool:
	return not (_view.inner as Array).is_empty()


func _ghosted() -> Array:
	var out: Array = []
	for f: String in ["hull", "turret", "gun", "recoil"]:
		for o: Node in _view.nodes[f].get_children():
			if o is MeshInstance3D and o.material_override in _bare and not String(o.name).begins_with("plug"): out.append(o)
	return out


func _show_hole(yes: bool) -> void:
	_hole.visible = yes
	if _hole.scar: _hole.scar.visible = yes
	if yes and not _hole in _view.holes: _view.holes.append(_hole)
	elif not yes: _view.holes.erase(_hole)
	Breach.tell(_view.holes, _view.mats + _view.inside_mats)


## The men behind the armour, each in his seat. Everything else is shown where the model has it, when it
## is struck: `_thing`.
func _furnish() -> void:
	var spec: Dictionary = film.target.spec
	var f: Dictionary = film.film
	_plan_of = Anatomy.about(spec)
	_stand = {"yaw": f.get("yaw", f.pose.yaw), "pitch": f.pose.pitch, "recoil": f.pose.z}
	_guts = Node3D.new()
	_view.frames.hull.add_child(_guts)
	_under = [_guts]
	for k in [1, 2, 3]:
		var o := Node3D.new()
		var at := _plan_of.back(k, Vector3.ZERO, _stand)
		o.transform = Transform3D(Basis(_plan_of.back(k, Vector3.RIGHT, _stand) - at, _plan_of.back(k, Vector3.UP, _stand) - at, _plan_of.back(k, Vector3.BACK, _stand) - at), at)
		_guts.add_child(o)
		_under.append(o)
	for b: Internals.Box in Internals.build(spec):
		if b.kind != "crew": continue
		var role := b.key.substr(5)
		var p := {"box": b, "mats": [], "nodes": []}
		_parts["crew_" + role] = p
		var how := "look" if role == "commander" else "load" if role == "loader" else "sit"
		var at := Vector3(b.pos.x, b.pos.y + b.half.y - 0.86, b.pos.z - 0.10)
		_put("man_%s_%s" % ["de" if String(spec.id) == "tiger" else "su", how], _under[1 if b.turret else 0], at, p)
		for m: ShaderMaterial in p.mats: m.set_shader_parameter("gone", 1.0 if float(f.before.crew.get(role, 1.0)) <= 0.0 else 0.0)
	_guts.visible = false


## A part of the machinery, to be lit up in its own shape and place.
func _thing(unit: String) -> void:
	if _parts.has(unit) or not _plan_of.of.has(unit): return
	var fn: String = _plan_of.units[unit][0]
	var p := {"mats": [], "nodes": []}
	_parts[unit] = p
	if fn == "barrel": p.real = _view.nodes.recoil.get_children().filter(func(o: Node) -> bool: return o is MeshInstance3D and o.visible)
	elif fn == "breech": p.real = ["breech", "breech_wedge"].map(func(k: String) -> Node: return _view.parts[k])
	if p.has("real"): return
	p.places = []
	for q: Anatomy.Part in _plan_of.of[unit]:
		var mesh: Mesh
		var turn := Basis.IDENTITY
		if q.shape == Anatomy.Shape.BOX:
			mesh = BoxMesh.new()
			mesh.size = q.b * 2.0
			turn = q.turn.inverse()
		else:
			var long := q.a.distance_to(q.b)
			if q.shape == Anatomy.Shape.CAP:
				mesh = CapsuleMesh.new()
				mesh.radius = q.r
				mesh.height = long + q.r * 2.0
			else:
				mesh = CylinderMesh.new()
				mesh.top_radius = q.r
				mesh.bottom_radius = q.r
				mesh.height = long
			turn = _upright(q.b - q.a)
		p.places.append(_place_of(mesh, _under[q.frame], Transform3D(turn, q.mid)))


static func _upright(d: Vector3) -> Basis:
	var y := d.normalized() if d.length() > 1e-6 else Vector3.UP
	var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.8 else Vector3.BACK).normalized()
	return Basis(x, y, x.cross(y))


func _place_of(mesh: Mesh, under: Node3D, at: Transform3D) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = mesh
	var g := _mat("ghost")
	g.set_shader_parameter("bare", Vector4(0, 0, 0, 1e6))
	g.set_shader_parameter("tint", RED)
	g.set_shader_parameter("body", 0.22)
	g.set_shader_parameter("rim", 0.5)
	o.material_override = g
	o.transform = at
	o.visible = false
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	under.add_child(o)
	return o


func _put(mesh: String, under: Node3D, at: Vector3, p: Dictionary) -> void:
	var o := MeshInstance3D.new()
	o.mesh = _kit[mesh]
	var m := _mat("guts")
	o.material_override = m
	o.position = at
	o.layers = 1
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	under.add_child(o)
	p.mats.append(m)
	p.nodes.append(o)


## The ways of the round and of its splinters, out of the hull's frame into the world.
func _trace() -> void:
	var f: Dictionary = film.film
	var pose: Transform3D = f.pose.at
	_path = film.path
	_runs = PackedFloat32Array([0.0])
	for i in range(1, _path.size()): _runs.append(_runs[-1] + _path[i].distance_to(_path[i - 1]))
	_way = film.dir
	_entry = pose * (f.o as Vector3) if f.has("o") else _path[-1]
	if _hole and film.via == "hit": _entry = _hole.global_position
	_mid = pose * Vector3(0, film.target.spec.hull.trackH + film.target.spec.hull.h * 0.75, 0)
	_rays = []
	for r: Dictionary in f.rays: _rays.append({"o": pose * (r.o as Vector3), "d": (pose.basis * (r.d as Vector3)).normalized(), "end": maxf(0.05, minf(r.end + 0.05, r.far)), "main": r.main})
	_round = MeshInstance3D.new()
	var kind: String = f.kind
	_round.mesh = _kit["round_HE" if kind == "HE" else "round_APCR" if kind == "APCR" else "round_AP"]
	_round.material_override = _mat("guts")
	add_child(_round)
	_streak = MeshInstance3D.new()
	_streak.mesh = ImmediateMesh.new()
	_streak.material_override = _mat("streak")
	_streak.extra_cull_margin = 16384.0
	add_child(_streak)
	_flash = MeshInstance3D.new()
	_flash.mesh = ImmediateMesh.new()
	var fm := _mat("streak")
	fm.set_shader_parameter("round_", 1.0)
	_flash.material_override = fm
	_flash.extra_cull_margin = 16384.0
	add_child(_flash)
	_veil = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(2, 2)
	_veil.mesh = q
	var vm := _mat("veil")
	vm.set_shader_parameter("mid", _mid)
	vm.render_priority = -20
	_veil.material_override = vm
	_veil.extra_cull_margin = 16384.0
	add_child(_veil)
	for i in range(1, _rays.size()):
		var o := MeshInstance3D.new()
		o.mesh = _kit["shard_%d" % (i % 3)]
		var m := _mat("guts")
		m.set_shader_parameter("hot", Color(1.0, 0.45, 0.12))
		m.set_shader_parameter("glow", 0.8)
		o.material_override = m
		o.visible = false
		add_child(o)
		_shards.append(o)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(_entry)
	var n: Vector3 = film.normal
	_sparks = []
	for i in 90:
		var v := (n * rng.randf_range(0.2, 1.0) + Vector3(rng.randfn(), rng.randfn(), rng.randfn()) * 0.75).normalized()
		if v.dot(n) < 0.05: v = v.bounce(n)
		_sparks.append([v * rng.randf_range(0.6, 3.6), rng.randf_range(0.35, 1.0)])


## Where to look from: beside the way of the round, on the side it struck, with nothing
## of the country in between.
func _choose_eyes() -> void:
	var flat := Vector3(_way.x, 0, _way.z).normalized()
	var side := flat.cross(Vector3.UP)
	var out: Vector3 = film.normal
	var best := INF
	var goes: float = TURN * (marks_at.end - marks_at["in"])
	for s: float in [1.0, -1.0]:
		for back: float in [0.55, 0.2, 0.9, -0.3]:
			for up: float in [0.52, 0.85, 1.25, 2.4]:
				var d := (side * s - flat * back + Vector3.UP * up).normalized()
				var p := _mid + d * 6.4
				var bad := up * 0.8 + absf(back - 0.55) * 0.8 - 0.5 * d.dot(out)
				# it goes round the tank meanwhile
				for turn: float in [0.0, goes * 0.5, goes]: if _shut(_mid, d.rotated(Vector3.UP, turn), 6.6): bad += 7.0
				bad += minf(8.0, world.leaves(p, _mid + d * 2.0) * 10.0 + world.hedged(p, _mid + d * 2.0, 0.0) * 4.5)
				if p.y < world.ground.height(p.x, p.z) + 0.6: bad += 12.0
				if bad < best:
					best = bad
					_c_dir = d
	best = INF
	for s: float in [1.0, -1.0]:
		for up: float in [0.25, 0.7]:
			var d := (side * s * 1.0 - flat * 0.75 + Vector3.UP * up).normalized()
			var p := _entry + d * 1.75
			var bad := up - 0.6 * d.dot(out) - 0.3 * d.dot(_c_dir)
			if _shut(_entry, d, 1.75, 0.4): bad += 20.0
			if _within(p) or _within(_entry + d * 0.9): bad += 10.0
			if p.y < world.ground.height(p.x, p.z) + 0.25: bad += 12.0
			if bad < best:
				best = bad
				_b_from = p


## Is there a house or a stem between the eye out there and what it looks at, or does it stand in one?
func _shut(of: Vector3, d: Vector3, far: float, from := 2.0) -> bool:
	var s := world.scenery
	var a := of + d * from
	var b := of + d * far
	return not s.wall_hit(a, b).is_empty() or s.roofed(a, b, 0.4) or s.holds(a) or s.holds(b, 0.5) or not s.tree_hit(a, b).is_empty()


func _within(p: Vector3) -> bool:
	return film.target.vitals._behind_armour((film.film.pose.at as Transform3D).affine_inverse() * p, film.film.pose.yaw)


func _plan() -> void:
	var far: float = _runs[-1]
	var k := 0.72 if _brief else 1.0
	var chase := clampf(1.5 + far / 500.0, 1.6, 3.0) * k if far > 40.0 else 0.3
	var plate := 0.35 + chase
	var touch := plate + 1.15 * k
	var open := touch + 0.55 * k
	var burst := open + 1.55 * k
	var inside: bool = not _rays.is_empty()
	var main := 0.55 if inside else 0.0
	var last := burst + main + (1.3 if _rays.size() > 1 else 0.3)
	marks_at = {"chase": 0.35, "plate": plate, "touch": touch, "open": open, "in": burst, "burst": burst + main, "last": last, "end": last + (2.4 if _brief else 4.2)}
	_shots()


## Which thing is met when, and what is written beside it. A man struck in three places is written of once.
func _shots() -> void:
	var f: Dictionary = film.film
	var pose: Transform3D = f.pose.at
	var told := {}
	notes = []
	for h: Dictionary in f.hits:
		var key: String = h.key
		var at: Vector3
		var when: float
		if h.kind == "crew": key = "crew_" + Anatomy.role_of(key)
		elif h.kind == "ammo": _shell_of(h)
		else: _thing(key)
		if h.has("ray"):
			var r: Dictionary = _rays[h.ray]
			var d: float = h.t
			if h.kind == "crew": d = _meet(_parts[key], r, h.t)
			at = r.o + r.d * d
			if r.main: when = lerpf(marks_at["in"], marks_at.burst, clampf(d / maxf(0.01, r.end), 0.0, 1.0))
			else: when = marks_at.burst + _fly_time(d / maxf(0.01, r.end))
			r.end = maxf(r.end, d)
		elif h.get("out", false):
			at = pose * (h.at as Vector3)
			when = marks_at.touch
		else:
			at = pose * _plan_of.place(h.key, _stand)
			when = marks_at.burst + 0.12 + 0.25 * float(h.get("d", 0.0)) / maxf(0.1, f.reach)
		if told.has(key):
			if when < told[key].born: told[key].merge({"born": when, "at": at}, true)
			continue
		var n := verdict(key)
		n.merge({"at": at, "born": when, "key": key})
		told[key] = n
		notes.append(n)
	# whom the blow, the burst or the fire reached without a splinter of his own
	for role: String in f.before.crew:
		var key := "crew_" + role
		if told.has(key) or f.after.crew[role] >= f.before.crew[role]: continue
		var n := verdict(key)
		n.merge({"at": pose * _plan_of.place(key, _stand), "born": marks_at.last - 0.2, "key": key})
		notes.append(n)
	# with much struck at once only what matters is written: the men, what broke, and of the rest a few
	notes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.bad > b.bad)
	var some := notes.filter(func(n: Dictionary) -> bool: return n.bad > 0 or n.key.begins_with("crew_"))
	var rest := notes.filter(func(n: Dictionary) -> bool: return n.bad == 0 and not n.key.begins_with("crew_"))
	notes = some + rest.slice(0, maxi(0, 5 - some.size()))
	for n: Dictionary in notes.slice(MANY): n.text = ""
	notes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.born < b.born)


## The cartridge that was struck, where it lay.
func _shell_of(h: Dictionary) -> void:
	if _parts.has(h.key): return
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.058
	mesh.bottom_radius = 0.058
	var a: Vector3 = h.a
	var b: Vector3 = h.b
	mesh.height = a.distance_to(b)
	_parts[h.key] = {"mats": [], "nodes": [], "places": [_place_of(mesh, _guts, Transform3D(_upright(b - a), (a + b) * 0.5))]}


## {text, sub, tone, bad: 0 whole .. 2 out of action}, from what the reckoning left.
func verdict(key: String) -> Dictionary:
	var f: Dictionary = film.film
	var say := func(text: String, sub: String, tone: Color, bad: int) -> Dictionary: return {"text": text, "sub": sub, "tone": tone, "bad": bad}
	if key.begins_with("crew_"):
		var role := key.substr(5)
		var who: String = "Пулемётчик" if role == "radio" and String(film.target.spec.id) == "t34" else MEN[role]
		if float(f.before.crew.get(role, 0.0)) <= 0.0: return say.call(who + ": выбыл раньше", "", PALE, 0)
		var limbs: PackedStringArray = []
		for h: Dictionary in f.hits:
			if h.kind != "crew" or Anatomy.role_of(h.key) != role: continue
			for l: String in [Anatomy.limb_of(h.key)] + f.after.wounds[role].slice(f.before.wounds[role].size()).map(func(w: Dictionary) -> String: return w.limb):
				var word: String = Vitals.LIMB[l.get_slice("_", 0)]
				if l != "burn" and not word in limbs: limbs.append(word)
		var where := "" if limbs.is_empty() else "в " + ", в ".join(limbs)
		var how: String = f.after.gone.get(role, "")
		if how == "dead": return say.call(who + ": убит", "попало " + where if where != "" else "не успел выбраться" if not f.after.alive else "", RED, 2)
		if how == "down": return say.call(who + ": выбыл", "тяжело ранен " + where, RED, 2)
		if f.after.wounds[role].size() > f.before.wounds[role].size(): return say.call(who + ": ранен", where if where != "" else "ожоги", AMBER, 1)
		if float(f.after.crew.get(role, 0.0)) < float(f.before.crew[role]) - 0.01: return say.call(who + ": контужен", "", AMBER, 1)
		return say.call(who + ": цел", "", PALE, 0)
	var bins: Dictionary = StowageT34.NAMES if String(film.target.spec.id) == "t34" else Stowage.NAMES
	if bins.has(key):
		return say.call("Снаряд: вспыхнул порох", bins[key], RED, 2) if f.hits.any(func(h: Dictionary) -> bool: return h.key == key and h.get("lit", false)) else say.call("Снаряд пробит, не загорелся", bins[key], AMBER, 1)
	var full := _plan_of.name_of(key)
	var name_ := full.get_slice(",", 0)
	var was := int(f.before.state.get(key, 0))
	var now := int(f.after.state.get(key, 0))
	if now <= was: return say.call(name_, "повреждение было раньше" if was > 0 else "задело, без последствий", PALE, 0)
	for l: Dictionary in f.get("losses", []):
		if l.bad > 0 and (l.text as String).to_lower().ends_with(": " + full.to_lower()): return say.call(name_, (l.text as String).get_slice(":", 0).to_lower(), RED, 2)
	return say.call(name_, "поломка" if now > 1 else "повреждение", AMBER, 1)


## How far along the ray the man himself is met: the reckoning stops at the limb, the eye wants
## to see the splinter reach the figure that is drawn there.
func _meet(p: Dictionary, r: Dictionary, enter: float) -> float:
	var b: Internals.Box = p.box
	var pose: Transform3D = film.film.pose.at
	var inv := (pose * (_under[1 if b.turret else 0] as Node3D).transform if b.turret else pose).affine_inverse()
	var o: Vector3 = inv * (r.o as Vector3)
	var d: Vector3 = inv.basis * (r.d as Vector3)
	for n: MeshInstance3D in p.nodes:
		var from := o + d * maxf(0.0, enter - 0.4) - n.position
		var hit := Effects._solid(n.mesh).intersect_ray(from, d)
		if not hit.is_empty() and from.distance_to(hit.position) < 0.8: return maxf(0.0, enter - 0.4) + from.distance_to(hit.position)
	return enter


# ---- the show

func _fly_time(part: float) -> float:
	return 1.05 * (1.0 - pow(1.0 - clampf(part, 0.0, 1.0), 0.6))


func _fly_part(age: float) -> float:
	return 1.0 - pow(1.0 - clampf(age / 1.05, 0.0, 1.0), 1.0 / 0.6)


## Where the round is on its way to the tank, `s` metres from the gun.
func on_path(s: float) -> Array:
	s = clampf(s, 0.0, _runs[-1])
	var i := clampi(_runs.bsearch(s) - 1, 0, maxi(0, _path.size() - 2))
	if _path.size() < 2: return [_path[0], _way]
	var a := _path[i]
	var b := _path[i + 1]
	return [a.lerp(b, (s - _runs[i]) / maxf(1e-5, _runs[i + 1] - _runs[i])), (b - a).normalized()]


## [place, way] of the round at the moment `at` of the show; empty when it is no more.
func round_at(at: float) -> Array:
	var m := marks_at
	var full: float = _runs[-1]
	if at < m.plate:
		var u := clampf((at - m.chase) / maxf(0.01, m.plate - m.chase), 0.0, 1.0)
		var from := minf(4.0, full * 0.2)
		return on_path(lerpf(from, maxf(from, full - NEAR_SHOT), u * u * (3.0 - 2.0 * u) * 0.35 + u * 0.65))
	if at < m.touch:
		var u: float = (at - m.plate) / (m.touch - m.plate)
		return on_path(full - minf(NEAR_SHOT, full * 0.8) * pow(1.0 - u, 1.7))
	if _rays.is_empty() or film.via != "hit": return []
	var r: Dictionary = _rays[0]
	var skin := minf(0.24, r.end)
	if at < m.open: return [r.o + r.d * skin * smoothstep(0.0, 1.0, (at - m.touch) / (m.open - m.touch)), r.d]
	if at < m["in"]: return [r.o + r.d * lerpf(skin, minf(skin + 0.10, r.end), (at - m.open) / (m["in"] - m.open)), r.d]
	if at < m.burst: return [r.o + r.d * lerpf(minf(skin + 0.10, r.end), r.end, (at - m["in"]) / (m.burst - m["in"])), r.d]
	return [] if film.film.burst else [r.o + r.d * r.end, r.d]


## Seen from two paces, shadows laid out for four hundred metres have teeth. From the cut to
## the plate on they are laid for the tank alone.
func _shade(close: bool) -> void:
	if close == _close: return
	_close = close
	if close: _far_shade = world.sun.directional_shadow_max_distance
	world.sun.directional_shadow_max_distance = 26.0 if close else _far_shade


func _process(_dt: float) -> void:
	if not on or by_hand: return
	var now := Time.get_ticks_usec()
	var dt := minf(0.05, (now - _last) * 1e-6)
	_last = now
	step(dt)
	if t >= marks_at.end: finish()


func finish() -> void:
	if not on: return
	stop()
	done.emit()


func step(dt: float) -> void:
	t += dt
	_shade(t >= marks_at.plate)
	var m := marks_at
	_view.tracks.film_to(t - m.touch)
	var r := round_at(t)
	var cal: float = film.film.caliber * 0.001
	_round.visible = not r.is_empty()
	if _round.visible:
		var d: Vector3 = r[1]
		var x := d.cross(Vector3.UP).normalized()
		var b := Basis(x, d.cross(x), d) * Basis(Vector3.BACK, t * 9.0)
		_round.global_transform = Transform3D(b.scaled_local(Vector3.ONE * cal), r[0])
	_eye(r)
	var gone: float = 7.5 * smoothstep(0.0, 1.0, (t - m.touch - 0.25) / 1.7)
	if _rays.is_empty(): gone = 0.0
	var ball := Vector4(_entry.x, _entry.y, _entry.z, gone)
	for q: ShaderMaterial in _bare: q.set_shader_parameter("bare", ball)
	_ghost.set_shader_parameter("bare", ball)
	_guts.visible = gone > 0.05
	(_veil.material_override as ShaderMaterial).set_shader_parameter("dark", 0.88 * smoothstep(0.0, 1.0, (t - m.touch) / 1.4))
	_veil.visible = t > m.touch
	if _hole and t >= m.touch and not _hole.visible: _show_hole(true)
	if _open() and _hole and _hole.visible: _hole.lit(true, Vector3(1.0, 0.86, 0.66) * 1.9, 1.0)
	for n: Dictionary in notes:
		if t < n.born or not _parts.has(n.key): continue
		var p: Dictionary = _parts[n.key]
		var age: float = t - n.born
		var k: float = [0.18, 0.62, 0.95][n.bad]
		for q: ShaderMaterial in p.mats:
			q.set_shader_parameter("hot", n.tone)
			q.set_shader_parameter("hurt", k)
			q.set_shader_parameter("glow", 1.4 * exp(-age * 4.0))
		if p.has("real") and n.bad > 0:
			if not p.has("red"):
				p.red = _mat("ghost")
				p.red.set_shader_parameter("bare", Vector4(0, 0, 0, 1e6))
				p.red.set_shader_parameter("tint", n.tone)
				p.red.set_shader_parameter("rim", 0.35)
				for o: GeometryInstance3D in p.real:
					o.material_overlay = p.red
					_lit.append(o)
			p.red.set_shader_parameter("body", 0.34 + 0.45 * exp(-age * 4.0))
		for o: MeshInstance3D in p.get("places", []):
			o.visible = n.bad > 0
			o.material_override.set_shader_parameter("tint", n.tone)
			o.material_override.set_shader_parameter("body", 0.16 + 0.5 * exp(-age * 4.0))
	_glow(r, cal)
	_sound()
	world.follow(cam.global_position)


func _eye(r: Array) -> void:
	var m := marks_at
	if t < m.plate:
		var p: Vector3 = r[0]
		var d: Vector3 = r[1]
		var side := d.cross(Vector3.UP).normalized()
		var u := clampf(t / m.plate, 0.0, 1.0)
		var from := p - d * lerpf(1.25, 1.7, u) + side * lerpf(0.42, 0.26, u) + Vector3.UP * lerpf(0.20, 0.30, u)
		from.y = maxf(from.y, world.ground.height(from.x, from.z) + 0.15)
		cam.fov = lerpf(46.0, 38.0, u)
		cam.look_at_from_position(from, p + d * 5.0)
		return
	var sweep := smoothstep(0.0, 1.0, clampf((t - m.open) / (m["in"] - m.open), 0.0, 1.0))
	var first: Vector3 = _b_from - (_b_from - _entry) * 0.12 * clampf((t - m.plate) / (m.open - m.plate), 0.0, 1.0)
	var aim_b := _entry - _way * 0.55 * (1.0 - smoothstep(m.plate, m.touch, t))
	var c := _mid + _c_dir.rotated(Vector3.UP, TURN * (t - m["in"])) * lerpf(6.6, 5.7, smoothstep(m["in"], m.end, t))
	var inner := _entry.lerp(_mid, 0.62)
	cam.fov = lerpf(44.0, 40.0, sweep)
	var at := first.lerp(c, sweep)
	cam.look_at_from_position(at, aim_b.lerp(inner, sweep))


func _quad(im: ImmediateMesh, a: Vector3, b: Vector3, wide: float, ca: Color, cb: Color) -> void:
	var to := cam.global_position - (a + b) * 0.5
	var x := (b - a).cross(to).normalized() * wide
	for q: Array in [[a - x, ca, 0.0], [a + x, ca, 1.0], [b + x, cb, 1.0], [a - x, ca, 0.0], [b + x, cb, 1.0], [b - x, cb, 0.0]]:
		im.surface_set_color(q[1])
		im.surface_set_uv(Vector2(q[2], 0.5))
		im.surface_add_vertex(q[0])


func _disc(im: ImmediateMesh, at: Vector3, r: float, c: Color) -> void:
	var x := cam.global_basis.x * r
	var y := cam.global_basis.y * r
	for q: Array in [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]:
		im.surface_set_color(c)
		im.surface_set_uv(Vector2(q[0] * 0.5 + 0.5, q[1] * 0.5 + 0.5))
		im.surface_add_vertex(at + x * q[0] + y * q[1])


func _glow(r: Array, cal: float) -> void:
	var m := marks_at
	var im: ImmediateMesh = _streak.mesh
	im.clear_surfaces()
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	im.surface_set_color(Color(0, 0, 0, 0))
	for i in 3:
		im.surface_set_uv(Vector2.ZERO)
		im.surface_add_vertex(cam.global_position)
	var warm := Color(1.0, 0.42, 0.14)
	if not r.is_empty() and t < m.touch:
		var tail: Vector3 = r[0] - r[1] * cal * 4.0
		_quad(im, tail - r[1] * 1.1, tail, cal * 0.34, Color(warm, 0.0), Color(warm, 0.9))
	var age: float = t - m.touch
	if age > 0.0 and film.via == "hit":
		for s: Array in _sparks:
			var life: float = s[1] * 1.5
			if age > life: continue
			var v: Vector3 = s[0]
			var u := 1.0 - exp(-age * 2.6)
			var p := _entry + v * u * 0.55 + Vector3.DOWN * 0.10 * age * age
			_quad(im, p - v.normalized() * 0.09 * exp(-age), p, 0.0035, Color(warm, 0.0), Color(1.0, 0.72, 0.35, 1.0 - age / life))
	# the round's way behind the plate, then every splinter's
	if not _rays.is_empty() and t > m.touch:
		var a: Dictionary = _rays[0]
		var head: Vector3 = r[0] if not r.is_empty() else a.o + a.d * a.end
		if film.via == "hit": _quad(im, a.o - a.d * 0.5, head - a.d * cal * 3.0 if t < m.burst else head, 0.011, Color(0.55, 0.85, 1.0, 0.10), Color(0.65, 0.9, 1.0, 0.75))
		for i in range(1, _rays.size()):
			var q: Dictionary = _rays[i]
			var o: MeshInstance3D = _shards[i - 1]
			var since: float = t - m.burst
			o.visible = since > 0.0
			if since <= 0.0: continue
			var tip := splinter_at(i, t)
			o.global_transform = Transform3D(Basis(q.d.cross(Vector3.UP).normalized(), since * 14.0 * (1.0 - _fly_part(since)) + i).scaled(Vector3.ONE * 0.026), tip)
			_quad(im, q.o, tip, 0.0085, Color(warm, 0.30), Color(1.0, 0.62, 0.22, 1.0))
	im.surface_end()
	im = _flash.mesh
	im.clear_surfaces()
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	_disc(im, cam.global_position + cam.global_basis.z, 0.001, Color(0, 0, 0, 0))
	if not r.is_empty() and t < m.touch: _disc(im, r[0] - r[1] * cal * 4.1, cal * 1.5, Color(1.0, 0.5, 0.2, 0.8))
	if age > 0.0 and age < 0.9: _disc(im, _entry + film.normal * 0.04, 0.16 + 0.25 * age, Color(1.0, 0.75, 0.45, exp(-age * 5.0) * 1.6))
	var b: float = t - m.burst
	if b > 0.0 and film.film.burst:
		var at: Vector3 = (film.film.pose.at as Transform3D) * (film.film.at as Vector3)
		_disc(im, at, 0.10 + maxf(0.25, film.film.reach) * minf(1.0, b * 4.0), Color(1.0, 0.62, 0.28, exp(-b * 2.6) * 1.2))
		_disc(im, at, 0.10, Color(1.0, 0.9, 0.7, exp(-b * 1.2) * 1.5))
	for n: Dictionary in notes:
		var k: float = t - n.born
		if k > 0.0 and k < 1.2 and n.bad > 0: _disc(im, n.at, 0.10 + 0.08 * k, Color(1.0, 0.45, 0.18, exp(-k * 3.5)))
	im.surface_end()


## The place of splinter `i` at a moment of the show.
func splinter_at(i: int, at: float) -> Vector3:
	var q: Dictionary = _rays[i]
	return q.o + q.d * q.end * _fly_part(at - marks_at.burst)


func _sound() -> void:
	if battle == null or battle.sound == null: return
	var m := marks_at
	for s: Array in [["whiz", m.touch - 1.0, 0.55, 2.0], ["pen", m.touch, 0.55, 4.0], ["pen_in", m.touch + 0.12, 0.6, 4.0], ["hit_in", m.burst, 0.5, 3.0 if film.film.burst else -60.0]]:
		if t < s[1] or _said.has(s[0]) or not battle.sound._bank.has(s[0]) or s[3] < -50.0: continue
		_said[s[0]] = true
		var p := AudioStreamPlayer.new()
		p.stream = battle.sound._bank[s[0]][0]
		p.pitch_scale = s[2]
		p.volume_db = s[3]
		p.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(p)
		p.play()
		_sounds.append(p)


# ---- words

func headline() -> String:
	var who: String = TANK.get(String(film.target.spec.id), "Танк")
	if film.target.burn.burst > 0: return "%s взорван" % who
	return "%s %s" % [who, "пробит" if film.film.after.alive and film.why == "" else "подбит"]


func facts() -> PackedStringArray:
	var f: Dictionary = film.film
	var out: PackedStringArray = []
	out.append("%s, %d мм" % [SHELL.get(f.kind, "Снаряд"), roundi(film.caliber)])
	out.append("%d м, в полёте %s с, у цели %d м/с" % [roundi(_runs[-1]), ("%.2f" % film.time).replace(".", ","), roundi(film.speed)])
	if film.via == "hit": out.append("Вход: %s, угол от нормали %d°" % [place(), roundi(rad_to_deg(acos(clampf(absf(_way.dot(film.normal)), 0.0, 1.0))))])
	else: out.append("Разрыв рядом с танком")
	return out


func place() -> String:
	var h: Dictionary = film.hit
	var side := "левый" if h.p.x > 0.0 else "правый"
	var part := "башни" if h.turret else "корпуса"
	match h.zone:
		"front": return "лоб " + part
		"rear": return "корма " + part
		"top": return "крыша " + part
		"bottom": return "днище"
	return "%s борт %s" % [side, part]


func outcome() -> String:
	var f: Dictionary = film.film
	if film.target.burn.burst > 0: return "Огонь добрался до снарядов, боекомплект взорвался" if not f.after.blown else "Снаряды в боеукладке взорвались"
	if f.after.blown: return "Загорелся порох в боеукладке"
	if film.why == "fire": return "Танк сгорел после этого попадания"
	if film.why == "holes": return "Пробит трижды и обездвижен: экипаж бросил машину"
	if film.why == "useless": return "Ни хода, ни пушки: экипаж бросил машину"
	if film.why == "lame": return "Танк обездвижен: экипаж бросил машину"
	if film.why == "mute": return "Остался без пушки, вышел из боя, и экипаж бросил машину"
	if film.why == "men": return "Работать некому: уцелевшие покинули машину"
	if film.why == "nerves":
		var fit: bool = f.after.ok.breech and f.after.ok.tracks and f.after.ok.engine and f.after.ok.transmission
		return "Экипаж бросил машину, хотя она ещё могла воевать" if fit else "Экипаж не выдержал и бросил повреждённую машину"
	if f.after.alive: return "Танк остался в строю"
	var left := 0
	for r: String in f.after.crew: if f.after.crew[r] > 0.0: left += 1
	if left == 0: return "Весь экипаж погиб"
	return "Экипаж бросил машину: боеспособных %d из %d" % [left, f.after.crew.size()]
