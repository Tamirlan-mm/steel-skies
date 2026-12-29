class_name Loading extends Node
## What the loader's work looks like: the rounds in their places, the covers that fold, the
## block that falls, the case that flies out, the round in his arms and on its way in.

const DROP := 0.150           ## m the block goes down
const LIDS := [["rf", 0], ["rf", 1], ["rf", 2], ["rf", 3], ["rr", 0], ["rr", 1], ["rr", 2], ["rr", 3], ["bf", 0], ["br", 0],
	["lf", 0], ["lf", 1], ["lf", 2], ["lf", 3], ["lr", 0], ["lr", 1], ["lr", 2], ["lr", 3], ["gf", 0], ["gr", 0]]
const PITCHES := Stowage.PITCH
const IN_ARMS := 0.40         ## from the base to where he holds it, near its middle of weight

var view: TigerView
var man: Loader
var held := Transform3D.IDENTITY      ## where the arms hold a round now, in the world
var arms := false             ## there is a person whose arms are seen
var _bay: ShaderMaterial
var _racks := {}              ## kind -> MultiMesh
var _one := {}                ## kind -> MeshInstance3D: the round on the way
var _case: MeshInstance3D
var _drawn := -1
var _coming: Stowage.Cell
var _k := []
var _seat: ShaderMaterial
var _hatch: ShaderMaterial
var _given: MeshInstance3D       ## the round in the driver's hands
var _swung := -1.0
var _wedge: ShaderMaterial
var _from := Transform3D.IDENTITY
var _arms_at := Transform3D.IDENTITY
var _arms_new := true


func setup(v: TigerView, l: Loader) -> Loading:
	view = v
	man = l
	process_priority = 5          # after the eye has moved: what he holds goes with him
	var bay: MeshInstance3D = view.parts.bay_in
	var shared: ShaderMaterial = bay.material_override
	_bay = shared.duplicate()
	bay.material_override = _bay
	view.inside_mats.append(_bay)
	_bay.set_shader_parameter("lids", 1)
	_bay.set_shader_parameter("lid_ids", _table("lids"))
	_seat = _own(view.parts.turret_in)
	_seat.set_shader_parameter("lids", 2)
	_seat.set_shader_parameter("lid_ids", _table("seat"))
	_hatch = _own(view.parts.platform)
	_hatch.set_shader_parameter("lids", 2)
	_hatch.set_shader_parameter("lid_ids", _table("hatch"))
	# the rounds beside the driver are drawn from the count, so the model's own four go
	var front := _own(view.parts.front_in)
	front.set_shader_parameter("lids", 2)
	front.set_shader_parameter("lid_ids", _table("given"))
	var still := Projection.IDENTITY
	var gone := Projection(Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4(0, 0, 0, 1))
	var none: Array[Projection] = [gone, gone, still, still, still, still]      # and so do the pointers that never moved
	front.set_shader_parameter("lid_move", none)
	_wedge = _own(view.parts.breech_wedge)
	_wedge.set_shader_parameter("loose", 2)
	var paint := {}
	for k: String in ["AP", "HE", "APCR"]:
		var two := []
		for i in 2:
			var m: ShaderMaterial = shared.duplicate()
			m.set_shader_parameter("loose", 1 + i)
			if k == "APCR": m.set_shader_parameter("black_nose", 1.0)      # the hard-cored round is black to its tip
			view.inside_mats.append(m)
			two.append(m)
		paint[k] = two
	for k: String in ["AP", "HE", "APCR"]:
		var old: MultiMeshInstance3D = view.parts["round_he" if k == "HE" else "round_ap"]
		var o := MultiMeshInstance3D.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = old.multimesh.mesh
		mm.instance_count = 80
		mm.custom_aabb = old.multimesh.custom_aabb
		o.multimesh = mm
		o.material_override = paint[k][0]
		var single := MeshInstance3D.new()
		single.mesh = mm.mesh
		single.material_override = paint[k][1]
		for n: GeometryInstance3D in [o, single]:
			n.layers = 4
			n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			n.visible = false
		view.nodes.hull.add_child(o)
		view.nodes.hull.add_child(single)
		single.top_level = true
		view.inner.append(o)
		_racks[k] = mm
		_one[k] = single
	_given = _one.AP.duplicate()
	_given.material_override = paint.AP[1].duplicate()
	view.inside_mats.append(_given.material_override)
	view.nodes.hull.add_child(_given)
	for n: String in ["round_ap", "round_he"]:
		view.inner.erase(view.parts[n])
		view.parts[n].visible = false
	_case = MeshInstance3D.new()
	_case.mesh = brass(CASE, 11)
	_case.layers = 4
	_case.visible = false
	view.nodes.recoil.add_child(_case)
	return self


## A part that shares its paint with others gets one of its own.
func _own(o: MeshInstance3D) -> ShaderMaterial:
	var m: ShaderMaterial = (o.material_override as ShaderMaterial).duplicate()
	o.material_override = m
	view.inside_mats.append(m)
	return m


## Which corner belongs to which cover: tools/godot/lids.gd.
static func _table(name_: String) -> ImageTexture:
	var raw := FileAccess.get_file_as_bytes("res://assets/extra/%s.bin" % name_)
	var n := raw.decode_u32(0)
	return ImageTexture.create_from_image(Image.create_from_data(1024, n / 1024, false, Image.FORMAT_R8, raw.slice(4).decompress(n, FileAccess.COMPRESSION_ZSTD)))


## The empty case of the 88 x 571 R.
const CASE := [[0.0, 0.0], [0.0002, 0.0535], [0.0022, 0.0559], [0.0052, 0.0553], [0.0085, 0.0494], [0.0165, 0.0517], [0.10, 0.0513], [0.40, 0.0500], [0.47, 0.0494], [0.50, 0.0472], [0.515, 0.0452], [0.571, 0.0448], [0.571, 0.0437], [0.515, 0.0440], [0.40, 0.0485], [0.03, 0.0490], [0.03, 0.0]]


## An empty case by its outline (along it, radius), of which what comes after `lip` is its
## inner side: open in front, sooty round the mouth.
static func brass(line: Array, lip: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in line.size() - 1:
		var a: Array = line[i]
		var b: Array = line[i + 1]
		var inside := i > lip
		for j in 28:
			var u := TAU * j / 28.0
			var w := TAU * (j + 1) / 28.0
			for q: Array in [[a, u], [b, u], [b, w], [a, u], [b, w], [a, w]]:
				var shine := 0.35 + 0.65 * pow(absf(sin(q[1] * 1.5 + 0.6)), 3.0)
				st.set_color(Color(0.42, 0.31, 0.15) * (0.05 if inside else shine * 0.5))
				st.add_vertex(Vector3(cos(q[1]) * q[0][1], sin(q[1]) * q[0][1], q[0][0]))
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(m)
	return st.commit()


func _process(dt: float) -> void:
	if _covers() or _drawn != man.racks.version or _coming != man.passing:
		_drawn = man.racks.version
		_coming = man.passing
		var n := {"AP": 0, "HE": 0, "APCR": 0}
		for c: Stowage.Cell in man.racks.cells:
			if c.kind == "" or c == man.passing: continue
			var mm: MultiMesh = _racks[c.kind]
			mm.set_instance_transform(n[c.kind], c.at)
			var out := Vector3(-signf(c.at.origin.x), 0, 0) if Stowage.across(c.bin) else Vector3(0, 1, 0)
			var deep := 0.10 + PITCHES * c.col if Stowage.across(c.bin) else 0.09 + (0.1045 * (3 - c.row) if c.bin != "floor" else 0.1125 * (1 - c.row))
			out = c.at.basis.inverse() * out
			mm.set_instance_custom_data(n[c.kind], Color(man.racks.bins[c.bin].k, deep, out.x, out.y))
			n[c.kind] += 1
		for k: String in n: (_racks[k] as MultiMesh).visible_instance_count = n[k]
	view.parts.breech_wedge.position.y = -DROP * (1.0 - smoothstep(0.0, 1.0, man.wedge))
	_wedge.set_shader_parameter("lift", 0.42 * (1.0 - man.wedge))
	# he does not work sitting: the seat swings away under the gun on its pipe
	var swung := move_toward(maxf(_swung, 0.0), 1.0 if man.by_hand else 0.0, dt / 0.7)
	if swung != _swung:
		_swung = swung
		var pipe := Vector3(-0.58, 0, 0.625)
		var turn_ := Basis(Vector3.UP, -PI * 0.5 * smoothstep(0.0, 1.0, swung))
		view.turret_moves[0] = Projection(Transform3D(turn_, pipe - turn_ * pipe))
		_seat.set_shader_parameter("lid_move", view.turret_moves)
	var door: float = man.racks.bins.floor.k
	if door > 0.0: _bay.set_shader_parameter("hatch", Vector3(door, cos(man.tank.turret_yaw), sin(man.tank.turret_yaw)))
	_round(dt)
	_hand_over()
	# the case leaves the breech at a few metres a second and drops into the bag
	var s := man.spent
	_case.visible = view.within and s < 0.42
	if _case.visible:
		var z := 0.281 + Loader.SEAT - 5.2 * s
		_case.transform = Transform3D(Basis(Vector3.RIGHT, -3.0 * maxf(0.0, s - 0.17)), Vector3(0, 2.215 - 6.0 * pow(maxf(0.0, s - 0.15), 2.0), maxf(z, -0.72)))


func _covers() -> bool:
	var now := []
	for b: String in ["rf", "rr", "bf", "br", "lf", "lr", "gf", "gr", "floor"]: now.append(man.racks.bins[b].k)
	if now == _k: return false
	_k = now
	var list: Array[Projection] = []
	for l: Array in LIDS: list.append(Projection(Stowage.leaf(l[0], l[1], man.racks.bins[l[0]].k)))
	_bay.set_shader_parameter("lid_move", list)
	_bay.set_shader_parameter("bin_open", Vector4(now[0], now[1], now[2], now[3]))
	_bay.set_shader_parameter("bin_left", Vector4(now[4], now[5], now[6], now[7]))
	_bay.set_shader_parameter("hatch", Vector3(now[8], cos(man.tank.turret_yaw), sin(man.tank.turret_yaw)))
	view.floor_moves[0] = Projection(Stowage.leaf("floor", 0, now[8]))
	_hatch.set_shader_parameter("lid_move", view.floor_moves)
	_hatch.set_shader_parameter("bin_open", Vector4(now[8], 0, 0, 0))
	return true


## Out of the box, past his seat and back over the gearbox, as the driver would swing it.
func _hand_over() -> void:
	_given.visible = view.within and man.passing != null and man.passed > 0.12
	if not _given.visible: return
	var from := man.passing.at.origin
	var way: Array[Vector3] = [from, Vector3(0.95, from.y + 0.02, 1.50), Vector3(0.66, 1.52, 1.02), Loader.PASS]
	var t := (man.passed - 0.12) / 0.88 * 3.0
	var i := mini(int(t), 2)
	var at := way[i].lerp(way[i + 1], smoothstep(0.0, 1.0, t - i))
	_given.global_transform = (view.nodes.hull.global_transform as Transform3D) * Transform3D(man.passing.at.basis, at)
	(_given.material_override as ShaderMaterial).set_shader_parameter("lift", 0.42)


## The round that is in nobody's place: drawn out of its cell, carried, thrust in.
func _round(dt: float) -> void:
	var kind := man.hands if man.hands != "" else man.chamber
	var hull: Transform3D = view.nodes.hull.global_transform
	var gun: Transform3D = view.nodes.recoil.global_transform
	var at := Transform3D.IDENTITY
	var seen := false
	var bore := func(z: float) -> Transform3D: return gun * Transform3D(Basis.IDENTITY, Vector3(0, 2.215, z))
	var lies := 0.281 + Loader.SEAT
	if man.ram >= 0.0:
		seen = true
		var before: Transform3D = bore.call(0.281 - Loader.ROUND - 0.02)
		var k := smoothstep(0.0, 0.45, man.ram)
		at = _arms_at.interpolate_with(before, k) if arms and k < 1.0 else bore.call(lerpf(0.281 - Loader.ROUND - 0.02, lies, pow(clampf((man.ram - 0.45) / 0.55, 0.0, 1.0), 1.6)))
		if not arms and man.ram < 0.45: seen = false
	elif man.hands != "":
		seen = arms
		# sixteen kilograms come along a little late
		var free_ := held * Transform3D(Basis.IDENTITY, Vector3(0, 0, -IN_ARMS))
		_arms_at = free_ if _arms_new else _arms_at.interpolate_with(free_, 1.0 - exp(-dt * 14.0))
		_arms_new = false
		if man.taking > 0.0:
			var t := 1.0 - man.taking
			var out: Transform3D = bore.call(lies) if man.from == null else hull * man.from.at
			if man.from == null: at = bore.call(lerpf(lies, 0.281 - Loader.ROUND, minf(1.0, t * 1.8)))
			else:
				var side := -signf(man.from.at.origin.x)
				var lift := Vector3(0, 0.10, 0) if not Stowage.RACKS.has(man.from.bin) else Vector3(side * 0.10 * (man.from.col + 1), 0.01, 0)
				at = Transform3D(out.basis, out.origin + hull.basis * lift * smoothstep(0.0, 0.45, t))
			at = at.interpolate_with(_arms_at, smoothstep(0.35, 1.0, t))
		else: at = _arms_at
	elif man.chamber != "":
		seen = man.wedge < 0.999
		at = bore.call(lies)
	if man.hands == "": _arms_new = true
	for k: String in _one:
		var o: MeshInstance3D = _one[k]
		o.visible = seen and k == kind and view.within
		if o.visible:
			o.global_transform = at
			var lift := 0.55 * (1.0 - 0.55 * man.taking) if man.hands != "" else 0.1
			(o.material_override as ShaderMaterial).set_shader_parameter("lift", lift)
