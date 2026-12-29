class_name Ruin extends Node
## What is broken inside looks broken: the scars in the machinery, the crazed glass, wires that
## hang out and spark, lamps that stay dark. It only shows what the tank's own Fittings say.

const WET := {"engine": 0.9, "transmission": 1.0, "radiator": 0.55, "breech": 0.7, "traverse": 1.0, "fuel": 0.8, "elevation": 0.3}
const WIRED := ["radio", "board", "gyro", "traverse"]        ## what has a current in it
const SPARKS := 25.0       ## s it goes on

var view: Node3D
var f: Fittings
var _wires := {}           ## the seed of a scar -> [Node3D, s left]; the scar itself grows with a second hit
var _glass := {}           ## key -> the material of the pane
var _t := 0.0
var _next := 0.0
static var _strand: StandardMaterial3D
static var _copper: StandardMaterial3D


func setup(v: Node3D) -> Ruin:
	view = v
	f = v.tank.vitals.fittings
	process_priority = 6
	for i in view.slits.size():
		var pane := (view.slits[i][0] as Node3D).get_child(0) as MeshInstance3D
		_glass["glass_%d" % i] = (pane.mesh as QuadMesh).material
	return self


## How much light the lamps still give.
func lamps() -> float:
	if view.tank.burn.room > 0.35 or view.tank.burn.burst > 0: return 0.0
	var n := f.many("lamp")
	return 1.0 if n == 0 else 1.0 - float(f.count("lamp")) / n


func _process(dt: float) -> void:
	if not (view.inner.size() > 0 and (view.inner[0] as Node3D).visible): return
	_t += dt
	for k: String in _glass: (_glass[k] as ShaderMaterial).set_shader_parameter("crazed", float(f.how(k)))
	tell()
	for s: Dictionary in f.scars:
		if s.what in WIRED and not _wires.has(s.seed): _wires[s.seed] = [_loose(s), SPARKS]
	_next -= dt
	for w: Array in _wires.values():
		for i in (w[0] as Node3D).get_child_count():
			var o := (w[0] as Node3D).get_child(i) as Node3D
			o.rotation = Vector3(0.10 * sin(_t * 2.3 + i * 1.7), 0, 0.12 * sin(_t * 1.9 + i)) * (0.35 + minf(1.0, absf(view.tank.speed) * 0.3))
		w[1] -= dt
		if w[1] > 0.0 and _next <= 0.0 and view.tank.alive():
			_next = randf_range(0.15, 1.9) * (1.0 + 2.0 * (1.0 - w[1] / SPARKS))
			var at := (w[0] as Node3D).global_position + Vector3(randf_range(-0.04, 0.04), -0.08, randf_range(-0.04, 0.04))
			var e: Effects = view.tank.get_parent().get("effects") if view.tank.get_parent() != null else null
			if e != null:
				e._sparks(at, Vector3(randf_range(-0.4, 0.4), -0.5, randf_range(-0.4, 0.4)).normalized(), 9, 2.6, 40.0, 0.4, 0.06)
				e.light(at, 0.9, 1.6, 0.07, Color(0.75, 0.86, 1.0))


## The scars ride with their part, so the shaders are told anew in every frame.
func tell() -> void:
	var n := f.scars.size()
	if n == 0: return
	var at: Array[Projection] = []
	var kinds: Array[Vector4] = []
	for i in Fittings.MOST:
		if i >= n:
			at.append(Projection.IDENTITY)
			kinds.append(Vector4.ZERO)
			continue
		var s: Dictionary = f.scars[i]
		var z: Vector3 = s.d
		var x := z.cross(Vector3.UP if absf(z.y) < 0.9 else Vector3.RIGHT).normalized()
		var own := Transform3D(Basis(x, z.cross(x), z) * float(s.r), s.p)
		var on: Node3D = view.frames.turret if s.turret else view.frames.hull
		at.append(Projection((on.global_transform * own).affine_inverse()))
		kinds.append(Vector4(s.r, s.seed, WET.get(s.what, 0.0), 0.5 if s.what in ["radio", "board", "sight", "gyro"] else 0.9))
	for m: ShaderMaterial in view.inside_mats:
		m.set_shader_parameter("scars", n)
		m.set_shader_parameter("scar", at)
		m.set_shader_parameter("scar_is", kinds)


## Three or four strands torn out of their plugs, the copper bare at the end.
func _loose(s: Dictionary) -> Node3D:
	if _strand == null:
		_strand = StandardMaterial3D.new()
		_strand.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_strand.albedo_color = Color(0.035, 0.032, 0.028)
		_copper = _strand.duplicate()
		_copper.albedo_color = Color(0.42, 0.22, 0.10)
	var o := Node3D.new()
	var on: Node3D = view.frames.turret if s.turret else view.frames.hull
	on.add_child(o)
	o.position = s.p - (s.d as Vector3) * float(s.r) * 0.55
	var rng := RandomNumberGenerator.new()
	rng.seed = int(s.seed * 1e6)
	for i in rng.randi_range(3, 4):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var way := Vector3(rng.randf_range(-1, 1), 0.3, rng.randf_range(-1, 1)).normalized()
		var long := rng.randf_range(0.10, 0.24)
		var was := Vector3.ZERO
		var n := 9
		for k in range(1, n + 1):
			var u := float(k) / n
			var p := way * long * 0.45 * sin(u * 2.0) + Vector3.DOWN * long * u * u * 0.9
			_tube(st, was, p, 0.0022 if k < n else 0.0009)
			was = p
		var m := MeshInstance3D.new()
		m.mesh = st.commit()
		m.material_override = _strand
		m.layers = 4
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var tip := MeshInstance3D.new()
		var st2 := SurfaceTool.new()
		st2.begin(Mesh.PRIMITIVE_TRIANGLES)
		_tube(st2, was, was + Vector3(0.004, -0.014, 0.002), 0.0012)
		tip.mesh = st2.commit()
		tip.material_override = _copper
		tip.layers = 4
		m.add_child(tip)
		o.add_child(m)
	return o


static func _tube(st: SurfaceTool, a: Vector3, b: Vector3, r: float) -> void:
	var d := (b - a).normalized()
	var x := d.cross(Vector3.RIGHT if absf(d.x) < 0.9 else Vector3.UP).normalized() * r
	var y := d.cross(x)
	for i in 5:
		var p := x * cos(TAU * i / 5.0) + y * sin(TAU * i / 5.0)
		var q := x * cos(TAU * (i + 1) / 5.0) + y * sin(TAU * (i + 1) / 5.0)
		for v: Vector3 in [a + p, b + p, b + q, a + p, b + q, a + q]: st.add_vertex(v)
