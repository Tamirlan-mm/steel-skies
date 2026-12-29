class_name Dials extends Node
## The instruments of the Tiger at work: the driver's panel and his course gyro, the turret
## clock beside the gunner, the ring of hours in the commander's cupola, the recoil slide in
## front of the loader and the belts of both machine guns. It reads the tank and moves
## pointers; the scales and the places are in data/dials.json, made by tools/godot/dials.py.

const LIT := {"rev": Vector3(0.256, 0, 0.0097), "speed": Vector3(0.330, 0, 0.015), "water": Vector3(0.358, 0, 0.0078), "oil": Vector3(0.315, 0, 0.0128),
	"gyro": Vector3(0.24, 0, 0.0183), "clock": Vector3(0.48, 0, 0.0015), "ring": Vector3(0.20, 0, 0.0035), "coax": Vector3(0.16, 0.0002, 0.001), "bow": Vector3(0.16, 0, 0.012)}
## how a pointer hangs on its spindle: turns a second it answers with, and how it is damped
const SWING := {"rev": [2.2, 0.55], "speed": [1.6, 0.6], "water": [0.25, 1.0], "oil": [1.9, 0.5]}
const PITCH := 0.0135         ## m from round to round in the belt
const BELTS := {
	# frame, the way in (from the bag to the feed), the way out; z of the base of the rounds
	"coax": ["gun", [[-0.3633, 2.1785], [-0.3633, 2.192], [-0.3569, 2.2055], [-0.3519, 2.219], [-0.349, 2.2325], [-0.3487, 2.246], [-0.3509, 2.2595], [-0.3553, 2.273], [-0.3615, 2.2865], [-0.369, 2.3002], [-0.3825, 2.3004], [-0.396, 2.3006], [-0.4095, 2.3008], [-0.423, 2.301]],
		[[-0.474, 2.301], [-0.486, 2.299], [-0.4945, 2.291], [-0.498, 2.278], [-0.499, 2.0]], 0.966, 34],
	"bow": ["hull", [[-0.514, 1.506], [-0.507, 1.53], [-0.503, 1.57], [-0.503, 1.62], [-0.505, 1.648], [-0.512, 1.661], [-0.524, 1.666], [-0.540, 1.667]],
		[[-0.600, 1.667], [-0.614, 1.665], [-0.623, 1.656], [-0.627, 1.642], [-0.630, 1.25]], 2.112, 28],
}
const RECOIL_MARKS := [0.500, 0.650]     ## m of recoil at those marks; the scale of 131 runs from 500 to 620 with the stop at 580
const RECOIL_STOP := 0.620
const RECOIL_ENDS := [-0.129, -0.279]    ## z of those marks on the bar; the model's own slide stands at -0.251

var view: TigerView
var tank: Tank
var shown := {}               ## name -> the angle its pointer stands at, degrees
var speeds := {}
var plan: Dictionary
var slide := 0.0              ## m of recoil the slide in front of the loader tells
var _m: ShaderMaterial
var _hands := {}              ## name -> Node3D that turns about its own z
var _faces := {}
var _drums: Array = []        ## [MeshInstance3D, metres a figure, which counter]
var _gyro: MeshInstance3D
var _warn: MeshInstance3D
var _dots: Array[MeshInstance3D] = []
var _ring: Node3D
var _front: ShaderMaterial
var _gun: ShaderMaterial
var _belts := {}
var _fired := 0
var _t := 0.0
var _course := 0.0            ## what the gyro shows: broken, it stands still


func setup(v: TigerView) -> Dials:
	view = v
	tank = v.tank
	process_priority = 4
	plan = JSON.parse_string(FileAccess.get_file_as_string("res://data/dials.json"))
	_m = ShaderMaterial.new()
	_m.shader = load("res://shaders/dial.gdshader")
	_m.set_shader_parameter("picture", Effects.raw_picture("dials"))
	for k: String in ["drum", "order", "course"]: _m.set_shader_parameter(k, _v4(plan.pics[k]))
	_m.set_shader_parameter("window", Vector4(plan.order.half, plan.order.r, plan.order.hours, plan.window.split))
	view.inside_mats.append(_m)
	var dark := ShaderMaterial.new()
	dark.shader = load("res://shaders/dial_shade.gdshader")
	for k: String in ["rev", "speed", "water", "oil"]:
		var q: Dictionary = plan[k]
		var face := _put(_disc(q.r, plan.pics.white), _stand(q).translated_local(Vector3(0, 0, 0.0003)), "hull", LIT[k])      # only the pointer's shadow
		face.material_override = dark
		_faces[k] = face
		var h: Array = q.hand
		var hand := _put(_pointer(h, q.pale == 1), _stand(q).translated_local(Vector3(0, 0, h[3])), "hull", LIT[k] * (1.15 if q.pale == 1 else 0.8))
		hand.set_instance_shader_parameter("kind", 4)
		_hands[k] = hand
		shown[k] = float(q.scale[0][1])
		speeds[k] = 0.0
	for i in 2:
		var d: Dictionary = plan.speed.drums[i]
		for j in int(d.n):
			var worth: float = d.last * pow(10.0, int(d.n) - 1 - j)
			var o := _put(_quad(d.w * 0.001, d.h * 0.001), _stand(plan.speed).translated_local(Vector3((d.x + d.step * j) * 0.001, d.y * 0.001, 0.0002)), "hull", LIT.speed)
			o.set_instance_shader_parameter("kind", 1)
			_drums.append([o, worth, i, j == int(d.n) - 1])
	_gyro = _put(_quad(plan.window.w, plan.window.h), _stand(plan.window), "hull", LIT.gyro)
	_gyro.set_instance_shader_parameter("kind", 2)
	var hair := _put(_quad(plan.hair.w, plan.hair.h, Color(0.004, 0.004, 0.004)), _stand(plan.hair), "hull", LIT.gyro)
	hair.set_instance_shader_parameter("kind", 4)
	_put(_disc(plan.frei.r, plan.frei.pic), _stand(plan.frei), "hull", LIT.gyro)
	_warn = _put(_disc(plan.warn.r, plan.pics.white, Color(0.10, 0.012, 0.01)), _stand(plan.warn), "hull", LIT.gyro)
	for p: Array in plan.phases.dots:
		var dot := _put(_disc(plan.phases.dot, plan.pics.white, Color(0.2, 0.02, 0.01)), _stand(plan.phases).translated_local(Vector3(p[0], p[1], 0)), "hull", LIT.gyro)
		_dots.append(dot)
	_put(_disc(plan.clock.r, plan.clock.pic), _stand(plan.clock), "turret", LIT.clock)
	_ring = _put(_annulus(plan.ring.r0, plan.ring.r1), Transform3D(Basis.IDENTITY, Spec.v3(plan.ring.at)), "turret", LIT.ring)
	_front = view.parts.front_in.material_override
	_gun = view.loading._own(view.parts.gun_in)
	_gun.set_shader_parameter("lids", 2)
	_gun.set_shader_parameter("lid_ids", Loading._table("slide"))
	for k: String in BELTS: _belts[k] = Belt.new().setup(self, k)
	slide = RECOIL_MARKS[0]
	_turn_parts()
	return self


static func _v4(a: Array) -> Vector4:
	return Vector4(a[0], a[1], a[2], a[3])


func _stand(q: Dictionary) -> Transform3D:
	return Transform3D(Spec.v3(q.right), Spec.v3(q.up), Spec.v3(q.n), Spec.v3(q.at))


func _put(mesh: Mesh, at: Transform3D, frame: String, lit: Vector3) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = mesh
	o.material_override = _m
	o.layers = 4
	o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.visible = view.within
	o.transform = at
	o.set_instance_shader_parameter("baked", lit)
	view.nodes[frame].add_child(o)
	view.inner.append(o)
	return o


# ---- the shapes: all lie in x and y and look along +z at the man

func _disc(r: float, pic: Array, tint := Color.WHITE) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 56
	for i in n:
		for a: float in [-1.0, float(i), float(i + 1)]:
			var d := Vector2.ZERO if a < 0.0 else Vector2(sin(TAU * a / n), cos(TAU * a / n))
			st.set_normal(Vector3(0, 0, 1))
			st.set_color(tint)
			st.set_uv(Vector2(pic[0] + pic[2] * (0.5 + 0.5 * d.x), pic[1] + pic[3] * (0.5 - 0.5 * d.y)))
			st.set_uv2(d)
			st.add_vertex(Vector3(d.x, d.y, 0) * r)
	return st.commit()


func _quad(w: float, h: float, tint := Color.WHITE) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for u: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
		st.set_normal(Vector3(0, 0, 1))
		st.set_color(tint)
		st.set_uv(u)
		st.add_vertex(Vector3((u.x - 0.5) * w, (0.5 - u.y) * h, 0))
	return st.commit()


## A pointer cut from sheet, `h`: tip, tail, width and height over the face.
func _pointer(h: Array, pale: bool) -> ArrayMesh:
	var w: float = h[2] * 0.5
	var line: Array[Vector2] = [Vector2(-w, -h[1]), Vector2(-w * 1.25, 0), Vector2(-w * 0.9, h[0] * 0.8), Vector2(0, h[0]), Vector2(w * 0.9, h[0] * 0.8), Vector2(w * 1.25, 0), Vector2(w, -h[1])]
	var tint := Color(0.62, 0.61, 0.55) if pale else Color(0.012, 0.012, 0.013)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var z := 0.0003
	for i in range(1, line.size() - 1):
		for p: Vector2 in [line[0], line[i], line[i + 1]]:
			st.set_normal(Vector3(0, 0, 1))
			st.set_color(tint)
			st.add_vertex(Vector3(p.x, p.y, z))
	for i in line.size():
		var a := line[i]
		var b := line[(i + 1) % line.size()]
		var n := Vector3(-(b - a).y, (b - a).x, 0).normalized()
		for q: Array in [[a, z], [a, 0.0], [b, 0.0], [a, z], [b, 0.0], [b, z]]:
			st.set_normal(n)
			st.set_color(tint * 0.6)
			st.add_vertex(Vector3(q[0].x, q[0].y, q[1]))
	return st.commit()


## The under side of the ring of hours: twelve ahead, three on the right.
func _annulus(r0: float, r1: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 144
	for i in n:
		for q: Array in [[i, r0], [i + 1, r1], [i, r1], [i, r0], [i + 1, r0], [i + 1, r1]]:
			var a := TAU * (float(q[0]) / n - 0.5)
			st.set_normal(Vector3(0, -1, 0))
			var row := i * 6 / n
			var pic: Array = plan.pics.ring[row]
			st.set_uv(Vector2(pic[0] + pic[2] * (float(q[0]) * 6.0 / n - row), pic[1] + pic[3] * (0.0 if q[1] == r0 else 1.0)))
			st.add_vertex(Vector3(-sin(a) * q[1], 0, cos(a) * q[1]))
	return st.commit()


# ---- at work

func _live() -> bool:
	return tank.is_physics_processing()


## Where on its scale a pointer belongs, degrees.
static func angle(marks: Array, value: float) -> float:
	for i in range(1, marks.size()):
		if value <= marks[i][0] or i == marks.size() - 1:
			return clampf(remap(value, marks[i - 1][0], marks[i][0], marks[i - 1][1], marks[i][1]), marks[0][1], marks[-1][1] + 6.0)
	return marks[0][1]


## What the instrument is told, before its pointer has got there.
func told(k: String) -> float:
	if tank.vitals.fittings.how("board") > 0: return 0.0
	if not _live(): return Gauges.AIR if k == "water" else 0.0
	match k:
		"rev": return tank.revs
		"speed": return absf(tank.speed) * 3.6
		"water": return tank.gauges.water
		"oil": return tank.gauges.oil
	return 0.0


func _process(dt: float) -> void:
	if not view.within: return
	_t += dt
	var turns := tank.revs / 60.0 if _live() else 0.0
	for k: String in SWING:
		var q: Array = SWING[k]
		var goal := angle(plan[k].scale, told(k))
		var w: float = TAU * q[0]
		# in steps short enough for the stiffest of them
		var left := minf(dt, 0.25)
		while left > 0.0:
			var h := minf(left, 0.01)
			left -= h
			speeds[k] += (w * w * (goal - shown[k]) - 2.0 * q[1] * w * speeds[k]) * h
			shown[k] += speeds[k] * h
		var peg: float = plan[k].scale[0][1]
		if shown[k] < peg:
			shown[k] = peg
			speeds[k] = maxf(0.0, speeds[k])
		# the engine shakes the panel: most at idle, where it runs rough
		var shiver := (0.9 if k == "oil" else 0.35) * sin(_t * TAU * minf(turns, 23.0) + k.length()) * clampf(1.6 - turns / 30.0, 0.35, 1.0) if turns > 1.0 else 0.0
		var a := deg_to_rad(shown[k] + shiver)
		var at := _stand(plan[k])
		(_hands[k] as Node3D).transform = Transform3D(at.basis * Basis(Vector3(0, 0, 1), -a), at.origin + at.basis.z * plan[k].hand[3])
		(_faces[k] as MeshInstance3D).set_instance_shader_parameter("state", Vector4(a, plan[k].hand[0] / plan[k].r, plan[k].hand[1] / plan[k].r, plan[k].hand[2] / plan[k].r))
	for d: Array in _drums:
		var far: float = tank.gauges.way if d[2] == 0 else tank.gauges.trip
		(d[0] as MeshInstance3D).set_instance_shader_parameter("state", Vector4(figure(far, d[1], d[3]), 0, 0, 0))
	var g := tank.gauges
	if tank.vitals.fittings.how("gyro") == 0: _course = g.course(tank)
	_gyro.set_instance_shader_parameter("state", Vector4(g.ordered, _course, 0, 0))
	_gyro.set_instance_shader_parameter("glow", Vector3(0.012, 0.009, 0.005) if _live() else Vector3.ZERO)
	for o in _dots: o.set_instance_shader_parameter("glow", Vector3(0.55, 0.03, 0.01) if _live() else Vector3.ZERO)
	_warn.scale = Vector3.ONE if g.lost else Vector3.ONE * 0.001       # pale glass until the gyro has tipped over
	_warn.set_instance_shader_parameter("glow", Vector3(0.9, 0.05, 0.02))
	_front.set_shader_parameter("shine", 1.0 if _live() and tank.revs < 500.0 else 0.0)
	_ring.rotation.y = -view.frames.turret.rotation.y
	_recoiled(dt)
	_turn_parts()
	for k: String in _belts: (_belts[k] as Belt).step(dt)


## A counter's drum stands on its figure and goes over to the next with the one before it.
static func figure(far: float, worth: float, last: bool) -> float:
	var n := far / worth
	if last: return fposmod(n, 10.0)
	var whole := floorf(n)
	return fposmod(whole + smoothstep(0.93, 1.0, n - whole), 10.0)


## The gun pushes the slide back as far as it comes; there it stays until the loader has read
## it and shoves it forward again as the next round goes in.
func _recoiled(dt: float) -> void:
	if view.shot_age < TigerView.BACK * 1.2:
		slide = maxf(slide, minf(TigerView.recoil_travel(view.shot_age), RECOIL_STOP))
		_fired = 1
	elif _fired == 1 and (tank.chambered() or tank.loader != null and tank.loader.ram >= 0.0):
		slide = move_toward(slide, RECOIL_MARKS[0], dt * 0.6)
		if slide == RECOIL_MARKS[0]: _fired = 0


## The pieces of the model that move with them: tools/godot/lids.py found their corners.
func _turn_parts() -> void:
	var still := Projection.IDENTITY
	var none := Projection(Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4(0, 0, 0, 1))
	# the hand of the clock: the way of the turret from the hull, in hours; it was built at 22 degrees
	var at := _stand(plan.clock)
	var a: float = -view.frames.turret.rotation.y - deg_to_rad(22.0)
	var hand := at * Transform3D(Basis(Vector3(0, 0, 1), -a), Vector3.ZERO) * at.affine_inverse()
	var c := Spec.v3(plan.ring.at)
	var turn := Basis(Vector3.UP, -view.frames.turret.rotation.y)
	view.turret_moves[1] = Projection(hand)
	view.turret_moves[2] = Projection(Transform3D(turn, c - turn * c))
	view.turret_moves[3] = none
	(view.parts.turret_in.material_override as ShaderMaterial).set_shader_parameter("lid_move", view.turret_moves)
	var z := remap(slide, RECOIL_MARKS[0], RECOIL_MARKS[1], RECOIL_ENDS[0], RECOIL_ENDS[1])
	var gun: Array[Projection] = [Projection(Transform3D(Basis.IDENTITY, Vector3(0, 0, z + 0.251))), none, still, still]
	_gun.set_shader_parameter("lid_move", gun)


## One belt: full on its way in, empty links on the way out; a shot draws it on by one round.
class Belt:
	var d: Dials
	var name: String
	var into: PackedVector2Array
	var out: PackedVector2Array
	var base := 0.0
	var most := 0
	var gone := 0.0               ## rounds drawn through, a whole one behind each shot
	var full: MultiMesh
	var bare: MultiMesh
	var links: MultiMesh
	var _drawn := -1.0
	static var _round: ArrayMesh
	static var _link: ArrayMesh

	func setup(owner: Dials, k: String) -> Belt:
		d = owner
		name = k
		var q: Array = BELTS[k]
		for p: Array in q[1]: into.append(Vector2(p[0], p[1]))
		for p: Array in q[2]: out.append(Vector2(p[0], p[1]))
		base = q[3]
		most = q[4]
		if _round == null:
			_round = lathe([[0.0, 0.0], [0.0, 0.0060], [0.0014, 0.0060], [0.0018, 0.0051], [0.0030, 0.0053], [0.0036, 0.0060], [0.046, 0.0056], [0.0515, 0.0045], [0.0565, 0.0044], [0.057, 0.0041], [0.064, 0.0039], [0.070, 0.0030], [0.0775, 0.0012], [0.0806, 0.0]], 14)
			_link = tube(0.0068, 0.0010, 0.020, 0.0085)
		full = _many(_round, 60)
		links = _many(_link, 60)
		bare = _many(_link, 60)
		gone = float(d.tank.mg_shots[name])
		draw()
		return self

	func _many(mesh: Mesh, n: int) -> MultiMesh:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh
		mm.instance_count = n
		mm.visible_instance_count = 0
		mm.custom_aabb = AABB(Vector3(-0.7, 1.2, 0.9), Vector3(0.4, 1.2, 1.4))
		var o := MultiMeshInstance3D.new()
		o.multimesh = mm
		o.material_override = d._m
		o.layers = 4
		o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		o.visible = d.view.within
		o.set_instance_shader_parameter("baked", LIT[name])
		o.set_instance_shader_parameter("kind", 4)
		d.view.nodes[BELTS[name][0]].add_child(o)
		d.view.inner.append(o)
		return mm

	func step(dt: float) -> void:
		var shots := float(d.tank.mg_shots[name])
		# the feed pulls it on in jerks: quick, then still until the next shot
		if gone < shots: gone = maxf(minf(shots, gone + dt * 26.0), shots - 3.0)
		if gone != _drawn: draw()

	static func along(line: PackedVector2Array, s: float) -> Array:
		for i in line.size() - 1:
			var l := line[i].distance_to(line[i + 1])
			if s <= l or i == line.size() - 2: return [line[i].lerp(line[i + 1], s / l), (line[i + 1] - line[i]).angle()]
			s -= l
		return []

	static func long(line: PackedVector2Array) -> float:
		var s := 0.0
		for i in line.size() - 1: s += line[i].distance_to(line[i + 1])
		return s

	func draw() -> void:
		_drawn = gone
		var part := fposmod(gone, 1.0) * PITCH
		var l := long(into)
		var n := 0
		var left := d.tank.mg_ammo
		# the round next to the feed is the next to go
		while n < 60 and n < left:
			var s := l - PITCH * n - PITCH + part
			if s < 0.0: break
			var p := along(into, s)
			var at := Transform3D(Basis(Vector3(0, 0, 1), p[1]), Vector3(p[0].x, p[0].y, base))
			full.set_instance_transform(n, at)
			links.set_instance_transform(n, at)
			n += 1
		full.visible_instance_count = n
		links.visible_instance_count = n
		# the empty end hangs out on the other side, longer with every shot, till it lies on the floor
		var m := 0
		var end := long(out)
		while m < mini(most, 3 + int(gone)):
			var s := part + PITCH * m
			if s > end: break
			var p := along(out, s)
			bare.set_instance_transform(m, Transform3D(Basis(Vector3(0, 0, 1), p[1]), Vector3(p[0].x, p[0].y, base)))
			m += 1
		bare.visible_instance_count = m

	static func lathe(line: Array, n: int) -> ArrayMesh:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in line.size() - 1:
			var a: Array = line[i]
			var b: Array = line[i + 1]
			var slope := Vector2(b[1] - a[1], b[0] - a[0]).normalized()
			var tint := Color(0.36, 0.26, 0.11) if a[0] < 0.0565 else Color(0.30, 0.17, 0.10)
			for j in n:
				var u := TAU * j / n
				var w := TAU * (j + 1) / n
				for q: Array in [[a, u], [b, w], [b, u], [a, u], [a, w], [b, w]]:
					st.set_normal(Vector3(cos(q[1]) * slope.y, sin(q[1]) * slope.y, -slope.x).normalized())
					st.set_color(tint)
					st.add_vertex(Vector3(cos(q[1]) * q[0][1], sin(q[1]) * q[0][1], q[0][0]))
		return st.commit()

	## a link of the steel belt: an open ring of sheet that clasps the case, and the wire to the next
	static func tube(r: float, t: float, z: float, long_: float) -> ArrayMesh:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var n := 14
		for j in n:
			var u := lerpf(0.55, TAU - 0.55, float(j) / n) - PI * 0.5
			var w := lerpf(0.55, TAU - 0.55, float(j + 1) / n) - PI * 0.5
			for side in 2:
				var rr := r if side == 0 else r - t
				for q: Array in ([[u, 0.0], [w, 1.0], [u, 1.0], [u, 0.0], [w, 0.0], [w, 1.0]] if side == 0 else [[u, 0.0], [u, 1.0], [w, 1.0], [u, 0.0], [w, 1.0], [w, 0.0]]):
					st.set_normal(Vector3(cos(q[0]), sin(q[0]), 0) * (1.0 if side == 0 else -1.0))
					st.set_color(Color(0.17, 0.165, 0.16))
					st.add_vertex(Vector3(cos(q[0]) * rr, sin(q[0]) * rr, z + long_ * q[1]))
		for y: float in [-0.0009, 0.0009]:
			for q: Array in [[0.0066, 0.0], [0.0135 - 0.0066, 1.0], [0.0066, 1.0], [0.0066, 0.0], [0.0135 - 0.0066, 0.0], [0.0135 - 0.0066, 1.0]]:
				st.set_normal(Vector3(0, signf(y), 0))
				st.set_color(Color(0.15, 0.145, 0.14))
				st.add_vertex(Vector3(q[0], y, z + long_ * (0.35 + 0.3 * q[1])))
		return st.commit()
