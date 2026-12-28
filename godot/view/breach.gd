class_name Breach extends Node3D
## A hole shot through a plate, with both its ends: outside a shallow crater of broken steel,
## then the bore, and inside the wide scab that flew off into the compartment. The shaders of
## the tank leave the place free (shaders/breach.gdshaderinc); this fills it with torn metal.

const MOST := 8
const ROUND := 72
static var _grain: Texture2D

var bore: float
var out_: float
var in_: float
var deep: float               ## m from the outer face to the inner one, along the way the round went
var face: Vector3             ## normals of the two faces, in the hole's own frame
var back: Vector3
var seed_: float
var scar: Decal               ## the burnt paint round it
var through := false          ## there is a room with walls of its own behind it
var _cap: MeshInstance3D
var _mat_in: ShaderMaterial


## In the frame of `host`: `at` on the outer face, `n` its normal, `lie` the way of the round;
## `far` metres on it comes out of the inner face, whose normal is `nb` (far = 0: nobody knows).
static func make(host: Node3D, at: Vector3, n: Vector3, lie: Vector3, cal: float, far: float, nb: Vector3, s: float) -> Breach:
	var b := Breach.new()
	var x := lie.cross(Vector3.UP if absf(lie.y) < 0.9 else Vector3.RIGHT).normalized()
	b.transform = Transform3D(Basis(x, lie.cross(x), lie), at)
	var into := b.transform.basis.inverse()
	b.seed_ = s
	b.face = b._facing(into * n)
	b.through = far > 0.0
	b.back = b._facing(into * nb) if b.through else b.face
	b.bore = cal * 0.51
	b.deep = far if b.through else 0.15
	b.out_ = maxf(cal * lerpf(0.76, 0.96, fposmod(s * 7.3, 1.0)), b.bore * 1.35 / absf(b.face.z))
	b.in_ = maxf(cal * lerpf(1.05, 1.4, fposmod(s * 3.1, 1.0)), b.bore * 1.45 / absf(b.back.z))
	b._build()
	host.add_child(b)
	return b


## Against the way of the round, and never so slanting that the hole would have no end.
func _facing(v: Vector3) -> Vector3:
	if v.z > 0.0: v = -v
	if v.z > -0.42:
		var side := Vector2(v.x, v.y).normalized() * sqrt(1.0 - 0.42 * 0.42)
		v = Vector3(side.x, side.y, -0.42)
	return v.normalized()


static func ragged(a: float, s: float, k: float) -> float:
	return 1.0 + k * (0.10 * sin(2.0 * a + s * 6.3) + 0.08 * sin(3.0 * a + s * 11.7 + 1.0) + 0.06 * sin(5.0 * a + s * 17.1 + 2.0)
		+ 0.045 * sin(9.0 * a + s * 23.9) + 0.03 * sin(14.0 * a + s * 31.3 + 4.0) + 0.02 * sin(23.0 * a + s * 41.7))


## A point of the edge of a crater, on the plate with the normal `n` through (0, 0, z).
func _rim(a: float, n: Vector3, z: float, r: float, s: float) -> Vector3:
	var u := (Vector3.RIGHT - n * n.x).normalized()
	return (u * cos(a) + n.cross(u) * sin(a)) * r * ragged(a, s, 1.0) + Vector3(0, 0, z)


## The bore under that point, `d` deeper than the plate.
func _wall(p: Vector3, n: Vector3, z: float, d: float) -> Vector3:
	var a := atan2(p.y, p.x)
	var r := bore * ragged(a, seed_ + 0.37, 0.35)
	var q := Vector3(cos(a) * r, sin(a) * r, 0.0)
	q.z = z - (n.x * q.x + n.y * q.y) / n.z + d
	return q


## Chips: lumps of steel that broke out one beside the other.
func _chip(a: float, k: float) -> float:
	var t := a / TAU * 11.0 + sin(a * 2.0 + k) * 0.8 + k * 3.7
	var i := floorf(t)
	return absf((t - i) * 2.0 - 1.0) * 0.6 + fposmod(sin((i + k * 17.0) * 91.7) * 437.5, 1.0) * 0.5


func _build() -> void:
	if _grain == null: _grain = load("res://assets/tiger/grain.webp")
	var sill := minf(bore * 0.55, deep * 0.3)          # how deep the crater outside goes, and the one inside
	var scab := minf(bore * 0.9, deep * 0.42)
	var rows: Array = []                               # each ring of points, from the outside in; then [how far in, torn or rubbed]
	var from: Array = []
	var mid: Array = []
	var a_: Array = []
	var b_: Array = []
	var mid2: Array = []
	var last: Array = []
	for i in ROUND:
		var a := TAU * i / ROUND
		var p := _rim(a, face, 0.0, out_ * 1.02, seed_) - face * 0.0012
		var w := _wall(p, face, 0.0, sill * (0.6 + 0.8 * _chip(a, seed_)))
		from.append(p)
		mid.append(p.lerp(w, 0.45 + 0.25 * _chip(a, seed_ + 0.2)) - face * sill * (0.38 * _chip(a, seed_ + 0.5) - 0.08))
		a_.append(w)
		var e := _rim(a, back, deep, in_ * 1.02, seed_ + 0.61) + back * 0.0012
		var v := _wall(e - Vector3(0, 0, deep), back, deep, -scab * (0.6 + 0.7 * _chip(a, seed_ + 0.9)))
		b_.append(v)
		mid2.append(e.lerp(v, 0.42 + 0.3 * _chip(a, seed_ + 1.3)) + back * scab * (0.42 * _chip(a, seed_ + 1.7) - 0.1))
		last.append(e)
	# the bore's two ends are counted from different sides: sort the second ring by its angle
	var turn := 0
	var best := INF
	for i in ROUND:
		var d: float = (b_[i] as Vector3 - a_[0] as Vector3).slide(Vector3.BACK).length()
		if d < best:
			best = d
			turn = i
	var way := 1 if absf(angle_difference(atan2(b_[(turn + 4) % ROUND].y, b_[(turn + 4) % ROUND].x), atan2(a_[4].y, a_[4].x))) < 0.5 else -1
	var pick := func(l: Array) -> Array:
		var o: Array = []
		for i in ROUND: o.append(l[posmod(turn + way * i, ROUND)])
		return o
	b_ = pick.call(b_)
	mid2 = pick.call(mid2)
	last = pick.call(last)
	_add([[from, 0.0, 1.0], [mid, 0.15, 1.0], [a_, 0.8, 1.0]], load("res://shaders/breach.gdshader"), 1)
	rows = [[a_, sill / deep, 0.0]]
	for k in 3:
		var ring: Array = []
		for i in ROUND: ring.append((a_[i] as Vector3).lerp(b_[i], (k + 1) / 4.0))
		rows.append([ring, lerpf(sill / deep, 1.0 - scab / deep, (k + 1) / 4.0), 0.0])
	rows.append([b_, 1.0 - scab / deep, 0.0])
	if through: rows.append_array([[b_, 1.0 - scab / deep, 1.0], [mid2, 0.95, 1.0], [last, 1.0, 1.0]])
	_mat_in = _add(rows, load("res://shaders/breach_in.gdshader"), 4).material_override
	_cap = MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = in_ * 1.3 if through else bore * 1.3
	disc.bottom_radius = disc.top_radius
	disc.height = 0.002
	_cap.mesh = disc
	var dark := StandardMaterial3D.new()
	dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dark.albedo_color = Color(0.004, 0.004, 0.004)
	dark.cull_mode = BaseMaterial3D.CULL_DISABLED
	_cap.material_override = dark
	_cap.layers = 1
	_cap.basis = Basis(Quaternion(Vector3.UP, -back)) if through else Basis(Quaternion(Vector3.UP, Vector3.BACK))
	_cap.position = Vector3(0, 0, deep) - back * 0.012 if through else Vector3(0, 0, deep - 0.004)
	add_child(_cap)


func _add(rows: Array, sh: Shader, layer: int) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in rows.size() - 1:
		if rows[k][2] != rows[k + 1][2]: continue
		for i in ROUND:
			var j := (i + 1) % ROUND
			var q := [[rows[k][0][i], rows[k][1]], [rows[k][0][j], rows[k][1]], [rows[k + 1][0][j], rows[k + 1][1]], [rows[k + 1][0][i], rows[k + 1][1]]]
			for t: Array in [[0, 1, 2], [0, 2, 3]]:
				var n: Vector3 = (q[t[1]][0] - q[t[0]][0]).cross(q[t[2]][0] - q[t[0]][0]).normalized()
				# towards the middle of the hole, where whoever looks at it is
				if n.dot(Vector3(q[t[0]][0].x, q[t[0]][0].y, 0.0)) > 0.0: n = -n
				for c: int in t:
					st.set_normal(n)
					st.set_color(Color(q[c][1], rows[k][2], 0.0))
					st.add_vertex(q[c][0])
	var o := MeshInstance3D.new()
	o.mesh = st.commit()
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("grain", _grain)
	o.material_override = m
	o.layers = layer
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(o)
	return o


## Seen into: does the eye see what is behind it, and how strong do the lamps burn there.
func lit(open: bool, lamps: Vector3, day: float) -> void:
	_cap.visible = not (open and through)
	_mat_in.set_shader_parameter("lamps", lamps if open else Vector3.ZERO)
	_mat_in.set_shader_parameter("day", day)


## Tell the tank's shaders where to leave the metal out.
static func tell(list: Array, mats: Array) -> void:
	var at: Array[Projection] = []
	var size: Array[Vector4] = []
	var f: Array[Vector4] = []
	var b: Array[Vector4] = []
	for h: Breach in list:
		at.append(Projection(h.global_transform.affine_inverse()))
		size.append(Vector4(h.bore, h.out_, h.in_, h.deep))
		f.append(Vector4(h.face.x, h.face.y, h.face.z, h.seed_))
		b.append(Vector4(h.back.x, h.back.y, h.back.z, 1.0 if h.through else 0.0))
	for i in range(list.size(), MOST):
		at.append(Projection.IDENTITY)
		size.append(Vector4.ZERO)
		f.append(Vector4(0, 0, -1, 0))
		b.append(Vector4(0, 0, -1, 0))
	for m: ShaderMaterial in mats:
		m.set_shader_parameter("holes", list.size())
		m.set_shader_parameter("hole", at)
		m.set_shader_parameter("hole_size", size)
		m.set_shader_parameter("hole_face", f)
		m.set_shader_parameter("hole_back", b)
