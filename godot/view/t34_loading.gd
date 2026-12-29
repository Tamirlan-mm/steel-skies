class_name T34Loading extends Node
## What the loader's work looks like in a T-34-85: the rounds in their places, the mats and
## lids of the boxes he stands on, the case that flies into its catcher, the round in his
## arms and on its way in. The wedge itself is moved with the needles (T34Dials).

const IN_ARMS := 0.40         ## from the base to where he holds it
## The empty case of the 85 x 629 R (tools/t34/full/in_common.py), and its inner side.
const CASE := [[0.0, 0.0], [0.0, 0.0545], [0.0012, 0.0557], [0.0036, 0.0557], [0.0048, 0.0545], [0.0048, 0.0515], [0.0075, 0.0508], [0.012, 0.0512], [0.30, 0.0505], [0.538, 0.0492], [0.553, 0.0480], [0.578, 0.0452], [0.585, 0.0447], [0.629, 0.0445],
	[0.629, 0.0420], [0.585, 0.0422], [0.553, 0.0455], [0.30, 0.0480], [0.02, 0.0480], [0.02, 0.0]]
const FLIES := 6.0            ## m/s of the case out of the chamber (by feel)
const FELT := -0.045          ## z where its base strikes the back of the catcher, model's frame of the gun
const ENTRY := Vector3(-0.04, 2.085, 0.56)      ## the tip of the shell when it touches the trough
const SLANT := Vector3(0.14, -0.16, 1.0)        ## and how the round slopes then: over the catcher, from his side
const SPREADS := 0.5          ## the light falls twice as deep into a box a metre long as into a rack
const FLIP := Basis(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, -1))      ## the model's rounds look back

## The loader's seat hangs on three straps: where each is sewn to the pad and where it hooks
## on (turret frame of the model). To work he takes the third off the gun's bracket and lets
## the seat hang down by the wall (by feel).
const PAD := Vector3(-0.480, 1.352, 0.430)
const STRAPS := [[Vector3(-0.350, 1.350, 0.315), Vector3(-0.7007, 1.700, 0.188)], [Vector3(-0.330, 1.350, 0.550), Vector3(-0.7613, 1.700, 0.5935)], [Vector3(-0.615, 1.350, 0.570), Vector3(-0.262, 1.733, 1.120)]]
const PAD_HANGS := Vector3(-0.755, 1.330, 0.400)
const STRAP_HANGS := Vector3(0.06, -0.78, -0.62)

static var _cut := {}         ## the cab's mesh without the lids, each lid and mat for itself, and so the turret's and the seat

var view: T34View
var man: LoaderT34
var racks: StowageT34
var held := Transform3D.IDENTITY      ## where the arms hold a round now, in the world
var arms := false             ## there is a person whose arms are seen
var _racks := {}              ## "tur" or "hull" and the mesh -> MultiMesh
var _one := {}                ## mesh -> MeshInstance3D: the round on the way
var _flaps := {}              ## box -> [lid, mat, paint, inside]
var _case: MeshInstance3D
var _seat: Array = []         ## the pad and its three straps
var _off := -1.0              ## how far it is taken off its hook
var _drawn := -1
var _k := []
var _arms_at := Transform3D.IDENTITY
var _arms_new := true


func setup(v: T34View, l: LoaderT34) -> T34Loading:
	view = v
	man = l
	process_priority = 5          # after the eye has moved: what he holds goes with him
	_boxes()
	_strap_seat()
	for k: String in ["ap", "he"]:
		for f: String in ["tur", "hull"]:
			var o: MultiMeshInstance3D = view.parts["round_%s_%s" % [f, k]]
			o.multimesh = _many(o.multimesh, 24 if f == "tur" else 44)
			o.material_override = _paint(o, 1)
			_racks[f + k] = o.multimesh
		var single := MeshInstance3D.new()
		single.mesh = _racks["tur" + k].mesh
		single.material_override = _paint(view.parts["round_tur_" + k], 2)
		_hang(single, view.nodes.hull, false)
		single.top_level = true
		_one[k] = single
	_case = MeshInstance3D.new()
	_case.mesh = Loading.brass(CASE, 13)
	_hang(_case, view.nodes.gun, false)
	return self


## The solid shot with a filling is drawn as the plain one: no marks of its own were found.
static func _mesh(kind: String) -> String:
	return "he" if kind == "HE" else "ap"


func _hang(o: GeometryInstance3D, on: Node3D, with_inside := true) -> void:
	o.layers = 4
	o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.visible = false
	on.add_child(o)
	if with_inside: view.inner.append(o)


func _paint(o: GeometryInstance3D, loose: int) -> ShaderMaterial:
	var m: ShaderMaterial = (o.material_override as ShaderMaterial).duplicate()
	m.set_shader_parameter("loose", loose)
	view.inside_mats.append(m)
	return m


## The model's own rounds give way to those the loader counts.
func _many(old: MultiMesh, n: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = old.mesh
	mm.instance_count = n
	mm.visible_instance_count = 0
	mm.custom_aabb = old.custom_aabb
	return mm


## The lids of the floor are part of the cab's one mesh, baked shut. Their triangles are
## taken out of it by where they lie, and so are the tops of the boxes under them, which
## the workshop closed.
func _boxes() -> void:
	var cab: MeshInstance3D = view.parts.front_in
	if _cut.is_empty(): _cut = _split(cab.mesh)
	cab.mesh = _cut.rest
	for b: String in StowageT34.BOX:
		var paint := _paint(cab, 0)
		var two := []
		for i in 2:
			var o := MeshInstance3D.new()
			o.mesh = _cut[b][i]
			o.material_override = paint
			_hang(o, view.nodes.hull)
			two.append(o)
		# the shader lights by the instance's own numbers only what is drawn many times over
		var hold := MultiMeshInstance3D.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _cut[b][2]
		mm.instance_count = 1
		hold.multimesh = mm
		hold.material_override = _paint(cab, 1)
		_hang(hold, view.nodes.hull)
		_flaps[b] = [two[0], two[1], paint, mm]


static func _split(mesh: Mesh) -> Dictionary:
	var a := mesh.surface_get_arrays(0)
	var boxes: Array = StowageT34.BOX.keys()
	var q := _taken_out(a, AABB(Vector3(-0.74, 0.7895, -0.31), Vector3(1.45, 0.0525, 1.42)), _which, boxes.size() * 3)
	var out := {"rest": q[0]}
	for i in boxes.size():
		out[boxes[i]] = [_piece(a, q[1][i * 3]), _piece(a, q[1][i * 3 + 1]), _hold(boxes[i], _paint_of(a, q[1][i * 3 + 2]))]
	return out


## Sorts the triangles that lie in `near` by what `which` says of their three corners: the
## mesh without them, and the corners of each heap. -1 stays where it is.
static func _taken_out(a: Array, near: AABB, which: Callable, heaps: int) -> Array:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var rest := PackedInt32Array()
	rest.resize(ix.size())
	var n := 0
	var heap: Array[PackedInt32Array] = []
	for i in heaps: heap.append(PackedInt32Array())
	for i in range(0, ix.size(), 3):
		var p := v[ix[i]]
		if near.has_point(p):
			var k: int = which.call(p, v[ix[i + 1]], v[ix[i + 2]])
			if k >= 0:
				for j in 3: heap[k].append(ix[i + j])
				continue
		rest[n] = ix[i]
		rest[n + 1] = ix[i + 1]
		rest[n + 2] = ix[i + 2]
		n += 3
	rest.resize(n)
	var b := a.duplicate()
	b[Mesh.ARRAY_INDEX] = rest
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
	return [m, heap]


## A point on the paint of the largest of these triangles.
static func _paint_of(a: Array, ix: PackedInt32Array) -> Vector2:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var most := 0.0
	var at := Vector2.ZERO
	for i in range(0, ix.size(), 3):
		var size := (v[ix[i + 1]] - v[ix[i]]).cross(v[ix[i + 2]] - v[ix[i]]).length()
		if size <= most: continue
		most = size
		at = (uv[ix[i]] + uv[ix[i + 1]] + uv[ix[i + 2]]) / 3.0
	return at


## Which box a triangle belongs to, three numbers to each: is it its lid (0), the mat with its
## loops (1) or the closed top of the box (2)?
static func _which(p: Vector3, q: Vector3, r: Vector3) -> int:
	const LEVELS := [0.790, 0.7909, 0.793, 0.815, 0.8171, 0.818]
	var lo := p.min(q).min(r)
	var hi := p.max(q).max(r)
	var i := -3
	for b: String in StowageT34.BOX:
		i += 3
		var e: Array = StowageT34.BOX[b]
		if lo.x < e[0] - 0.006 or hi.x > e[1] + 0.006 or lo.z < e[2] - 0.006 or hi.z > e[3] + 0.006: continue
		var within: bool = lo.x > e[0] + 0.003 and hi.x < e[1] - 0.003 and lo.z > e[2] + 0.003 and hi.z < e[3] - 0.003
		if lo.y > 0.8172 and within and hi.y < 0.842: return i + 1
		if lo.y > 0.8066 and hi.y < 0.8140: return i + 2
		for h: float in [p.y, q.y, r.y]:
			if not LEVELS.any(func(l: float) -> bool: return absf(l - h) < 0.0007): return -1
		return i
	return -1


## The pad (0) and the straps (1 to 3): below y 1.42 nothing else hangs in the turret there.
static func _of_seat(p: Vector3, q: Vector3, r: Vector3) -> int:
	for i in 3:
		var a: Vector3 = STRAPS[i][0]
		var b: Vector3 = STRAPS[i][1]
		if [p, q, r].all(func(c: Vector3) -> bool: return c.distance_to(Geometry3D.get_closest_point_to_segment(c, a, b)) < 0.030): return i + 1
	return 0 if maxf(p.y, maxf(q.y, r.y)) < 1.42 else -1


func _strap_seat() -> void:
	var tur: MeshInstance3D = view.parts.turret_in
	if not _cut.has("seat"):
		var a := tur.mesh.surface_get_arrays(0)
		var q := _taken_out(a, AABB(Vector3(-0.80, 1.30, 0.15), Vector3(0.56, 0.47, 1.00)), _of_seat, 4)
		_cut.turret = q[0]
		_cut.seat = q[1].map(func(ix: PackedInt32Array) -> ArrayMesh: return _piece(a, ix))
	tur.mesh = _cut.turret
	for m: ArrayMesh in _cut.seat:
		var o := MeshInstance3D.new()
		o.mesh = m
		o.material_override = tur.material_override
		_hang(o, view.nodes.turret)
		_seat.append(o)


## `k` of the way from where he sits on it to where it hangs beside him.
func _hang_seat(k: float) -> void:
	var turn := Basis(Vector3.BACK, -PI * 0.5 * smoothstep(0.15, 1.0, k))
	var pad := Transform3D(turn, PAD.lerp(PAD_HANGS, smoothstep(0.0, 0.9, k))) * Transform3D(Basis.IDENTITY, -PAD)
	(_seat[0] as Node3D).transform = pad
	for i in 3:
		var sewn: Vector3 = STRAPS[i][0]
		var hook: Vector3 = STRAPS[i][1]
		var now := pad * sewn
		var was := (hook - sewn).normalized()
		var to := (hook - now).normalized() if i < 2 else was.slerp(STRAP_HANGS.normalized(), smoothstep(0.0, 0.8, k))
		var q := Basis(Quaternion(was, to))
		# the first two stay on their hooks, the third goes with the pad
		(_seat[i + 1] as Node3D).transform = Transform3D(q, hook - q * hook if i < 2 else now - q * sewn)


## Some triangles of a mesh, with the corners they use and no others.
static func _piece(a: Array, ix: PackedInt32Array) -> ArrayMesh:
	var to := {}
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var out := PackedInt32Array()
	for i in ix:
		if not to.has(i):
			to[i] = v.size()
			v.append(a[Mesh.ARRAY_VERTEX][i])
			n.append(a[Mesh.ARRAY_NORMAL][i])
			uv.append(a[Mesh.ARRAY_TEX_UV][i])
		out.append(to[i])
	var b := []
	b.resize(Mesh.ARRAY_MAX)
	b[Mesh.ARRAY_VERTEX] = v
	b[Mesh.ARRAY_NORMAL] = n
	b[Mesh.ARRAY_TEX_UV] = uv
	b[Mesh.ARRAY_INDEX] = out
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
	return m


## The box from within, a floor and four walls, in the paint of the box.
static func _hold(b: String, paint: Vector2) -> ArrayMesh:
	var e: Array = StowageT34.BOX[b]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_uv(paint)
	var x0: float = e[0] + 0.003
	var x1: float = e[1] - 0.003
	var z0: float = e[2] + 0.003
	var z1: float = e[3] - 0.003
	var y0 := StowageT34.FLOOR_Y
	var quad := func(p: Vector3, u: Vector3, w: Vector3) -> void:       # its face looks along w x u
		st.set_normal(w.cross(u).normalized())
		for q: Vector3 in [p, p + u, p + u + w, p, p + u + w, p + w]: st.add_vertex(q * Vector3(1, SPREADS, 1))
	var up := Vector3(0, 0.809 - y0, 0)
	var ax := Vector3(x1 - x0, 0, 0)
	var az := Vector3(0, 0, z1 - z0)
	quad.call(Vector3(x0, y0, z0), ax, az)
	quad.call(Vector3(x0, y0, z0), up, ax)
	quad.call(Vector3(x1, y0, z1), up, -ax)
	quad.call(Vector3(x0, y0, z1), up, -az)
	quad.call(Vector3(x1, y0, z0), up, az)
	return st.commit()


func _process(dt: float) -> void:
	if not (view.parts.front_in as Node3D).visible:
		for k: String in _one: _one[k].visible = false
		_case.visible = false
		return
	# whoever fills the racks anew has the picture follow
	if racks != man.racks:
		racks = man.racks
		_drawn = -1
	var now := []
	for b: String in StowageT34.BOX: now.append(racks.bins[b].k)
	if now != _k or _drawn != racks.version:
		_k = now
		_drawn = racks.version
		_fill()
	# nobody loads sitting down
	var off := move_toward(maxf(_off, 0.0), 1.0 if man.by_hand else 0.0, dt / 0.9)
	if off != _off:
		_off = off
		_hang_seat(off)
	_round(dt)
	_empty()


func _fill() -> void:
	for b: String in _flaps:
		var f: Array = _flaps[b]
		var k: float = racks.bins[b].k
		for i in 2: (f[i] as Node3D).transform = StowageT34.flap(b, k, i == 1)
		f[2].set_shader_parameter("loose", 2 if k > 0.0 else 0)
		f[2].set_shader_parameter("lift", 0.34 * k)
		f[3].set_instance_transform(0, Transform3D(Basis.from_scale(Vector3(1, 1.0 / SPREADS, 1)), Vector3.ZERO))
		f[3].set_instance_custom_data(0, Color(k, StowageT34.RIM * SPREADS, 0.0, 1.0))
	var n := {}
	for k: String in _racks: n[k] = 0
	for c: Stowage.Cell in racks.cells:
		if c.kind == "": continue
		var open: float = racks.bins[c.bin].k
		if open <= 0.0: continue
		var key := ("tur" if c.turns else "hull") + _mesh(c.kind)
		var at := Transform3D(c.at.basis * FLIP, c.at.origin)
		# which way it is open to the lamps, and how deep it lies from there
		var out := Vector3.UP
		var deep := 0.055 + (StowageT34.RIM - 0.055 - c.at.origin.y) * SPREADS
		match c.bin:
			"bustle":
				out = Vector3(0, 0.25, 1).normalized()
				deep = 0.055 + 0.1235 * c.col
			"wall":
				out = Vector3(1, 0.25, 0).normalized()
				deep = 0.055
			"bow", "back_r", "back_l":
				out = Vector3(-signf(c.at.origin.x), 0, 0)
				deep = 0.10
				open = 0.6
		out = at.basis.inverse() * out
		(_racks[key] as MultiMesh).set_instance_transform(n[key], at)
		(_racks[key] as MultiMesh).set_instance_custom_data(n[key], Color(open, deep, out.x, out.y))
		n[key] += 1
	for k: String in n: (_racks[k] as MultiMesh).visible_instance_count = n[k]


## A round on the bore; `z` is that of its base in the model's own frame of the gun.
func _bore(z: float) -> Transform3D:
	return (view.nodes.recoil.global_transform as Transform3D) * Transform3D(Basis.IDENTITY, Vector3(LoaderT34.PIVOT.x, LoaderT34.PIVOT.y, z))


## `s` of the way in: the tip goes down into the trough, the round comes straight over it
## and is thrust home.
func _going_in(kind: String, s: float) -> Transform3D:
	var long: float = LoaderT34.LONG[kind]
	var tip := lerpf(ENTRY.z, LoaderT34.REAR + LoaderT34.SITS + long, pow(s, 1.5))
	var straight := smoothstep(0.0, 0.26, tip - ENTRY.z)
	var way := SLANT.normalized().slerp(Vector3.BACK, straight)
	var at := Vector3(ENTRY.x, lerpf(ENTRY.y, LoaderT34.PIVOT.y, straight), tip)
	return (view.nodes.recoil.global_transform as Transform3D) * Transform3D(Basis.looking_at(way, Vector3.UP, true), at - way * long)


## The round that is in nobody's place: drawn out of its cell, carried, thrust in.
func _round(dt: float) -> void:
	var kind := man.hands if man.hands != "" else man.chamber
	var at := Transform3D.IDENTITY
	var seen := false
	if man.ram >= 0.0:
		seen = arms or man.ram >= 0.45
		var k := smoothstep(0.0, 0.45, man.ram)
		at = _going_in(kind, clampf((man.ram - 0.45) / 0.55, 0.0, 1.0))
		if arms and k < 1.0: at = _arms_at.interpolate_with(at, k)
	elif man.hands != "":
		seen = arms
		# sixteen kilograms come along a little late
		var free_ := held * Transform3D(Basis.IDENTITY, Vector3(0, 0, -IN_ARMS))
		_arms_at = free_ if _arms_new else _arms_at.interpolate_with(free_, 1.0 - exp(-dt * 14.0))
		_arms_new = false
		at = _drawn_out(1.0 - man.taking) if man.taking > 0.0 and man.from != null else _arms_at
	elif man.chamber != "":
		seen = man.wedge < 0.999
		at = _bore(LoaderT34.REAR + LoaderT34.SITS)
	if man.hands == "": _arms_new = true
	for k: String in _one:
		var o: MeshInstance3D = _one[k]
		o.visible = seen and kind != "" and k == _mesh(kind) and view.within
		if o.visible:
			o.global_transform = at * Transform3D(FLIP, Vector3.ZERO)
			(o.material_override as ShaderMaterial).set_shader_parameter("lift", 0.55 * (1.0 - 0.55 * man.taking) if man.hands != "" else 0.1)


## Out of its place, clear of what lies round it, and only then into his arms. Those of the
## bustle come over the case catcher and the guard with their noses swung forward.
func _drawn_out(t: float) -> Transform3D:
	var c := man.from
	var on: Transform3D = view.nodes.turret.global_transform if c.turns else view.nodes.hull.global_transform
	var clear := Vector3(0, 0.12, 0)
	match c.bin:
		"bustle": clear = Vector3(-0.06, 0.02, 0.125 * (c.col + 1))
		"wall": clear = Vector3(0.10, 0.03, 0)
		"bow", "back_r", "back_l": clear = Vector3(0, 0.10, 0)
		"side": clear.y += 0.115 * (1 - c.row)
		_: clear.y += StowageT34.LAYER * (2 - c.row)
	var at := on * Transform3D(c.at.basis, c.at.origin + clear * smoothstep(0.0, 0.40, t))
	if c.bin != "bustle": return at.interpolate_with(_arms_at, smoothstep(0.35, 1.0, t))
	var over := on * Transform3D(Basis(Vector3.UP, deg_to_rad(42.0)), Vector3(-0.56, 2.29, 0.14))
	return at.interpolate_with(over, smoothstep(0.30, 0.68, t)).interpolate_with(_arms_at, smoothstep(0.62, 1.0, t))


## The case strikes the felt at the back of the catcher, drops into it on its base and stands
## there leaning on the breech, until he throws it down beside the gun.
func _empty() -> void:
	var s := man.spent
	_case.visible = view.within and s < 1.25
	if not _case.visible: return
	var x := LoaderT34.PIVOT.x
	var y := LoaderT34.PIVOT.y
	var lies := LoaderT34.REAR + LoaderT34.SITS
	var hit := (lies - FELT) / FLIES
	if s < hit:
		_case.transform = Transform3D(Basis.IDENTITY, Vector3(x, y, lies - FLIES * s))
		return
	var k := smoothstep(0.0, 0.26, s - hit)
	var at := Vector3(x, lerpf(y, 1.775, k * k), FELT + 0.03 * sin(PI * minf(1.0, (s - hit) / 0.12)))
	var side := 0.0
	var off := (s - 0.55) / 0.7
	if off > 0.0:
		at += Vector3(-0.46 * smoothstep(0.0, 0.6, off), 0.34 * sin(PI * minf(1.0, off * 1.25)) - 1.15 * maxf(0.0, off - 0.45), 0.10 * off)
		side = 1.1 * smoothstep(0.1, 1.0, off)
	_case.transform = Transform3D(Basis(Vector3.UP, -side) * Basis(Vector3.RIGHT, -0.84 * k), at)
