class_name Pyre extends Node3D
## The fire of a tank as one sees it: from which openings the flame comes, how the smoke stands
## over it, the jets while the powder burns, and what a burst does with lids and turret. How it
## goes on in time is the tank's own Burn.

## frame, place, the lid that has to be open for it ("" for a grille that always is), how wide, about the engine
const OPEN := {
	"tiger": [["turret", Vector3(0.545, 1.02, -0.422), "cupola_lid", 0.24, false], ["turret", Vector3(-0.653, 0.93, -0.098), "loader_lid", 0.24, false],
		["hull", Vector3(0.92, 1.86, 1.982), "lid_driver", 0.25, false], ["hull", Vector3(-0.92, 1.86, 1.982), "lid_radio", 0.25, false],
		["hull", Vector3(0, 1.88, -1.555), "deck_hatch", 0.45, true], ["hull", Vector3(0.93, 1.86, -1.75), "", 0.42, true], ["hull", Vector3(-0.93, 1.86, -1.75), "", 0.42, true]],
	"t34": [["turret", Vector3(0.371, 1.06, -0.537), "cupola_lid", 0.24, false], ["turret", Vector3(-0.436, 0.87, -0.348), "loader_lid", 0.22, false],
		["hull", Vector3(0.279, 1.30, 1.86), "lid_driver", 0.26, false],
		["hull", Vector3(0, 1.70, -1.27), "deck_hatch", 0.30, true], ["hull", Vector3(0, 1.68, -2.05), "", 0.55, true]],
}
const RING := {"tiger": [Vector3(0, 1.80, -0.2), 0.85], "t34": [Vector3(0, 1.62, 0.40), 0.72]}
const KG := {"tiger": 11000.0, "t34": 7500.0}

var tank: Tank
var view: Node3D
var effects: Effects
var gone := {}               ## lids that are off
var turret: Thrown
var _bits: Array[Thrown] = []
var _level := Transform3D.IDENTITY      ## of a turret that was lifted: how it stood before, and how it stands now
var _tipped := Transform3D.IDENTITY
var _whole := false          ## a film shows it as it was
var _open: Array = []        ## [row of OPEN, flame, torch]
var _smoke: Array = []       ## about the engine, about the men
var _light: OmniLight3D
var _roar: AudioStreamPlayer3D
var _t := 0.0
var _step := 0.0
var _ash: Node3D
var _scorched := false


func setup(v: Node3D, e: Effects, hears: Sound = null) -> Pyre:
	view = v
	tank = v.tank
	effects = e
	v.add_child(self)
	for q: Array in OPEN[tank.burn.id]:
		var on: Node3D = v.frames[q[0]]
		var o := [q, effects.open_flame(q[3]), _torch(q[3])]
		for p: GPUParticles3D in [o[1], o[2]]:
			on.add_child(p)
			p.position = q[1]
		_open.append(o)
	for z: float in [-1.6, 0.3]:
		var s := effects._cloud({"n": 230, "once": false, "burst": 0.0, "life": 12.0, "dir": Vector3.UP, "spread": 7.0, "speed": [2.0, 3.4], "size": [1.0, 1.7], "damp": 0.05, "alpha": 0.95, "colour": Color(0.011, 0.0105, 0.010), "g": 0.25,
			"grow": [Vector2(0, 0.6), Vector2(0.10, 1.1), Vector2(1, 5.5)], "fade": [Vector2(0, 0.0), Vector2(0.02, 0.95), Vector2(0.35, 0.85), Vector2(0.7, 0.40), Vector2(1, 0.0)], "box": Vector3(0.55, 0.05, 0.6)})
		s.visibility_aabb = AABB(Vector3(-40, -5, -40), Vector3(80, 70, 80))
		v.frames.hull.add_child(s)
		s.position = Vector3(0, 2.0, z)
		_smoke.append(s)
	_light = OmniLight3D.new()
	_light.light_color = Color(1.0, 0.55, 0.22)
	_light.omni_range = 11.0
	_light.shadow_enabled = false
	v.frames.hull.add_child(_light)
	_light.position = Vector3(0, 3.0, -0.4)
	if hears != null:
		_roar = hears.ring_of("mot_blaze", v.frames.hull)
	var list: Array[Vector4] = []
	for q: Array in OPEN[tank.burn.id]:
		var p: Vector3 = (q[1] as Vector3) - (v.OFFSET[q[0]] as Vector3)
		list.append(Vector4(p.x, p.y, p.z, (1.25 if q[4] else 1.4) * (-1.0 if q[0] == "turret" else 1.0)))
	v.flues(list)
	return self


## The powder of a cartridge burns with a roar and stands out of the hatch like the flame of a blow lamp.
func _torch(r: float) -> GPUParticles3D:
	return effects._cloud({"n": 18, "once": false, "burst": 0.0, "life": 0.34, "dir": Vector3.UP, "spread": 5.0, "speed": [2.0, 6.0], "size": [r * 3.0, r * 4.6], "damp": 2.0, "alpha": 1.0, "colour": Color.WHITE, "g": 1.0,
		"box": Vector3(r * 0.35, 0.02, r * 0.35), "material": effects.blaze_mat(true), "grow": [Vector2(0, 0.5), Vector2(0.35, 1.0), Vector2(1, 1.1)], "fade": [Vector2(0, 1.0), Vector2(0.6, 0.9), Vector2(1, 0.0)]})


func ajar(lid: String) -> float:
	if lid == "": return 0.8
	if gone.has(lid): return 1.0
	return float(tank.hatches.k.get(lid, 0.0))


func _process(dt: float) -> void:
	_t += dt
	var b := tank.burn
	var most := 0.0
	for o: Array in _open:
		var q: Array = o[0]
		var here: bool = b.burst < 2 or q[0] == "hull"
		var fire := (b.bay if q[4] else b.room) * (ajar(q[2]) if here else 0.0) if b.alight else 0.0
		var hot := b.jet * (ajar(q[2]) if here else 0.0) * (0.25 if q[4] else 1.0)
		_feed(o[1], fire, 0.06)
		_feed(o[2], hot, 0.10)
		most = maxf(most, maxf(fire, hot * 1.6))
	var live := b.shows()
	# where nothing is open the smoke still finds its way: round the hatches, through the vents and the mantlet
	_feed(_smoke[0], clampf(b.bay * 1.1, 0.0, 1.0) if b.alight else 0.0, 0.04)
	_feed(_smoke[1], clampf(maxf(b.room, b.jet), 0.0, 1.0) if b.alight or b.jet > 0.0 else 0.0, 0.04)
	_light.light_energy = most * (4.5 + 1.2 * sin(_t * 17.0) + 1.0 * sin(_t * 29.0 + 1.0)) * (1.0 + 2.0 * b.jet)
	_light.visible = most > 0.02
	if _roar != null:
		var loud := maxf(live * live * 0.7, b.jet)
		_roar.volume_db = linear_to_db(0.0001 + loud) + 2.0
		_roar.pitch_scale = 0.9 + 0.35 * b.jet
		if loud > 0.01 and not _roar.playing: _roar.play(randf() * 16.0)
		elif loud <= 0.01 and _roar.playing: _roar.stop()
	view.embers = maxf(b.room, b.jet) * (1.6 + 0.35 * sin(_t * 13.0) + 0.3 * sin(_t * 31.0)) if b.alight else 0.0
	_step -= dt
	if _step > 0.0: return
	_step = 0.25
	view.char_(b.soot, b.rims, clampf(b.soot * 1.8, 0.0, 1.0) if b.room > 0.3 else 0.0)
	# in there it is black in black; an eye that has got used to it still makes out what is left
	if not tank.alive() and view.within: for m: ShaderMaterial in view.inside_mats: m.set_shader_parameter("study", 0.9 * b.soot)
	if b.rims > 0.25 and _ash == null: _heaps()
	if _ash != null: _ash.scale = Vector3(1, b.rims, 1)
	if b.soot > 0.3 and not _scorched:
		_scorched = true
		effects.world.trail.burn(tank.global_position + tank.global_basis.z * -1.6, 2.6, 0.7)
	# the fire inside shows through what is open; far away nobody sees it
	if tank.alive() or view.within or not view.visible: return
	var cam := get_viewport().get_camera_3d()
	if cam == null: return
	var near := cam.global_position.distance_squared_to(tank.global_position) < 70.0 * 70.0
	if near and not (view.inner[0] as Node3D).visible: view.open_up(true)
	elif not near and (view.inner[0] as Node3D).visible: view.set_inside(false)
	if near: view.light_inside(1.0, minf(1.0, tank.hatches.count() * 0.7 + (1.0 if b.burst > 1 else 0.0)), 0.0, 0.0)


## White flakes of what the rubber was made with lie under every wheel.
func _heaps() -> void:
	_ash = Node3D.new()
	add_child(_ash)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var ring: Array = []
	for r in 4:
		var row: Array = []
		for i in 14: row.append(Vector3(cos(TAU * i / 14.0), 0, sin(TAU * i / 14.0)) * r / 3.0 * rng.randf_range(0.8, 1.2) + Vector3.UP * ([1.0, 0.7, 0.25, -0.2][r] * rng.randf_range(0.7, 1.3)))
		ring.append(row)
	for r in 3:
		for i in 14:
			var j := (i + 1) % 14
			for p: Vector3 in [ring[r][i], ring[r][j], ring[r + 1][j], ring[r][i], ring[r + 1][j], ring[r + 1][i]]: st.add_vertex(p)
	st.generate_normals()
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.62, 0.61, 0.59)
	m.roughness = 1.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(m)
	mm.mesh = st.commit()
	var at: Array = []
	for s: Dictionary in view.spins:
		if not s.name.begins_with("wheel"): continue
		for t: Transform3D in s.rest: at.append(t.origin)
	mm.instance_count = at.size()
	for i in at.size():
		var p: Vector3 = at[i] + (view.OFFSET.hull as Vector3)
		p.x += signf(p.x) * rng.randf_range(0.02, 0.16)
		p.z += rng.randf_range(-0.12, 0.12)
		var w := tank.global_transform * p
		var y := (tank.global_transform.affine_inverse() * Vector3(w.x, tank.ground.height(w.x, w.z), w.z)).y
		mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled_local(Vector3(rng.randf_range(0.16, 0.30), rng.randf_range(0.04, 0.08), rng.randf_range(0.12, 0.24))), Vector3(p.x, y, p.z)))
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	_ash.add_child(o)


static func _feed(p: GPUParticles3D, k: float, least: float) -> void:
	p.emitting = k > least
	p.amount_ratio = clampf(k, 0.12, 1.0)


## The powder has caught: what is not bolted flies up with the pressure.
func force(share: float) -> void:
	if tank.mirror: return
	for l: String in view.lids:
		if l != "rear_hatch" and tank.hatches.want.has(l) and randf() < share: tank.hatches.want[l] = 1.0


## A cartridge has gone.
func pop() -> void:
	var ways := _open.filter(func(o: Array) -> bool: return not o[0][4] and ajar(o[0][2]) > 0.3 and (tank.burn.burst < 2 or o[0][0] == "hull"))
	if ways.is_empty(): return
	var o: Array = ways.pick_random()
	var at := (o[1] as Node3D).global_position
	effects._sparks(at, Vector3.UP, 22, 15.0, 26.0, 0.9, 0.35)
	effects.light(at + Vector3.UP * 0.6, 7.0, 9.0, 0.10, Color(1.0, 0.8, 0.5))


## The rounds have gone up. 1: the tank is blown open; 2: the turret goes.
func burst(how: int, quiet := false) -> void:
	var up: Vector3 = tank.global_basis.y
	var at := tank.global_position + up * 1.6
	if not quiet: effects.blow_up(at)
	for l: String in view.lids.keys():
		if how == 1 and l in ["deck_hatch", "rear_hatch"] and randf() < 0.5: continue
		_lid(l, how)
	if how < 2:
		# lifted out of its race and dropped back askew
		view.off = true
		var top: Node3D = view.frames.turret
		_level = top.transform
		var w := top.create_tween().set_trans(Tween.TRANS_QUAD)
		var lean := Vector3(randf_range(-0.10, 0.10), top.rotation.y + randf_range(-0.12, 0.12), randf_range(-0.09, 0.09))
		w.tween_property(top, "position", top.position + Vector3(randf_range(-0.12, 0.12), 0.34, randf_range(-0.12, 0.12)), 0.20).set_ease(Tween.EASE_OUT)
		w.parallel().tween_property(top, "rotation", lean * 1.4, 0.20)
		w.tween_property(top, "position", top.position + Vector3(randf_range(-0.14, 0.14), 0.07, randf_range(-0.14, 0.14)), 0.24).set_ease(Tween.EASE_IN)
		w.parallel().tween_property(top, "rotation", lean, 0.24)
		return
	var pts := PackedVector3Array()
	var gun: Transform3D = view.frames.turret.global_transform.affine_inverse() * (view.frames.gun.global_transform as Transform3D)
	for part: String in ["turret", "gun"]:
		var f := (Tank.skin(tank.spec.id)[part] as TriangleMesh).get_faces()
		var step_ := maxi(1, f.size() / 400)
		for i in range(0, f.size(), step_): pts.append(gun * f[i] if part == "gun" else f[i])
	var hull_ := PackedVector3Array()
	# forty corners are enough: the farthest in as many ways
	for i in 40:
		var y := 1.0 - 2.0 * (i + 0.5) / 40.0
		var a := i * 2.39996
		var d := Vector3(sqrt(1.0 - y * y) * cos(a), y, sqrt(1.0 - y * y) * sin(a))
		var best := pts[0]
		for p in pts: if p.dot(d) > best.dot(d): best = p
		if not best in hull_: hull_.append(best)
	var side := Vector3(randfn(0, 1), 0, randfn(0, 1)).normalized()
	view.off = true
	# T-34: told of are 8 to 20 m, many lie upside down. Tiger: next to its hull or half on it
	var fly := randf_range(5.5, 10.5) if tank.burn.id == "t34" else randf_range(3.6, 5.6)
	var aside := randf_range(1.2, 4.8) if tank.burn.id == "t34" else randf_range(1.6, 2.8)
	turret = Thrown.off(tank.get_parent(), tank.ground, view.frames.turret, hull_, KG[tank.burn.id], tank.linear_velocity + up * fly + side * aside, side.cross(Vector3.UP) * -(randf_range(0.8, 2.8) if tank.burn.id == "t34" else randf_range(0.2, 1.7)) + Vector3.UP * randf_range(-1.0, 1.0))
	_bits.append(turret)
	turret.add_collision_exception_with(tank)
	var it := turret
	tank.get_tree().create_timer(0.7, false).timeout.connect(func() -> void: if is_instance_valid(it): it.remove_collision_exception_with(tank))
	view.open_up(true)
	var r: Array = RING[tank.burn.id]
	var on: Node3D = view.frames.hull
	for i in 3:
		var a := TAU * i / 3.0
		var q := ["hull", (r[0] as Vector3) + Vector3(cos(a), 0, sin(a)) * float(r[1]) * 0.5, "", 0.36, false]
		var o := [q, effects.open_flame(0.36), _torch(0.36)]
		for p: GPUParticles3D in [o[1], o[2]]:
			on.add_child(p)
			p.position = q[1]
		_open.append(o)


## The film shows the tank as it stood before the hit: everything goes back for as long as it runs.
func whole(yes: bool) -> void:
	process_mode = Node.PROCESS_MODE_DISABLED if yes else Node.PROCESS_MODE_INHERIT
	for o: Array in _open: for i: int in [1, 2]: (o[i] as Node3D).visible = not yes      # it burnt only afterwards
	for o: Node3D in _smoke: o.visible = not yes
	if yes:
		_light.visible = false
		view.embers = 0.0
	if tank.burn.burst == 0 or not yes and not _whole: return      # it may have burst while the film was running: others fight on
	_whole = yes
	for b in _bits: b.whole(yes)
	view.torn = {} if yes else gone.duplicate()
	view.off = not yes
	if tank.burn.burst > 1: return
	var top: Node3D = view.frames.turret
	if yes: _tipped = top.transform
	top.transform = _level if yes else _tipped


## What has flown off it, in the order it went.
func pieces() -> Array[Thrown]:
	return _bits


func _lid(l: String, how: int) -> void:
	if gone.has(l): return
	var m := view.lids[l].node as MeshInstance3D
	if m == null: return
	gone[l] = true
	view.torn[l] = true
	var box := m.get_aabb()
	var pts := PackedVector3Array()
	for i in 8: pts.append(box.get_endpoint(i))
	var t: Transform3D = m.global_transform
	var out_ := (t * box.get_center() - tank.global_transform * Vector3(0, 1.2, 0)).normalized()
	_bits.append(Thrown.off(tank.get_parent(), tank.ground, m, pts, maxf(25.0, box.size.x * box.size.y * box.size.z * 4000.0), (Vector3.UP * randf_range(7.0, 14.0) + out_ * randf_range(2.0, 6.0)) * (1.0 if how > 1 else 0.7), Vector3(randfn(0, 6), randfn(0, 3), randfn(0, 6))))
