class_name Sheet extends MeshInstance3D
## One thing of paper on the table: a page, a map, a photograph. It is not flat: it has been folded,
## its corners have curled. One unit of the table's world is 100 mm.

const MM := 0.01
const TEX := "res://ui/desk/tex/"
## where the sheets of tools/ui/paper.py have been folded: across "h" or down "v", at which part, up or down
const FOLDS := {"sheet_a": [["h", 0.497, 1.0]], "sheet_b": [["h", 0.503, -1.0], ["v", 0.49, 0.8]], "sheet_c": [["h", 0.335, 1.0], ["h", 0.668, -0.9]]}

var page: Page
var mm := Vector2(148, 210)
var curl := 4.0
var folds: Array = []
var flip := Vector2.ONE
var ragged := 0.0                ## mm the rim has lost here and there
var wavy := 0.0                  ## mm, the cut of a German print
var _noise := FastNoiseLite.new()
var _corners: PackedFloat32Array = []
var _skin := ShaderMaterial.new()


## Fills a material of the table or of a flat page with what a Page says of its paper.
static func dress(m: ShaderMaterial, p: Page) -> void:
	m.set_shader_parameter("web", load(TEX + "web.webp"))
	m.set_shader_parameter("mm", p.mm)
	m.set_shader_parameter("ink", p.get_texture())
	var q := p.paper
	m.set_shader_parameter("tint", Vector3(q.tint.r, q.tint.g, q.tint.b))
	m.set_shader_parameter("ragged", q.ragged)
	m.set_shader_parameter("worn", q.worn)
	if q.wear != "":
		m.set_shader_parameter("wear", load(TEX + q.wear + ".webp"))
		m.set_shader_parameter("relief", load(TEX + q.wear + "_n.webp"))
	var h := Vector4(-99, -99, -99, -99)
	for i in mini(4, q.holes.size()): h[i] = q.holes[i]
	m.set_shader_parameter("holes", h)
	m.set_shader_parameter("flip", q.get("flip", Vector2.ONE))
	if p.face: show_face(m, p.face, 0.0)
	if p.relief:
		m.set_shader_parameter("relief", p.relief)
		m.set_shader_parameter("steep", 0.5)


static func show_face(m: ShaderMaterial, what: Texture2D, gloss: float) -> void:
	m.set_shader_parameter("face", what)
	m.set_shader_parameter("faced", 1.0)
	m.set_shader_parameter("gloss", gloss)


## A sheet that carries a page.
static func of_page(p: Page) -> Sheet:
	var s := Sheet.new()
	s.page = p
	s.mm = p.mm
	s.curl = p.paper.curl
	s.flip = p.paper.get("flip", Vector2.ONE)
	s.ragged = p.paper.ragged
	s.folds = FOLDS.get(p.paper.wear, []) if p.relief == null else [["v", 0.36, 0.6], ["v", 0.68, -0.6], ["h", 0.5, 0.7]]
	s._make(hash(p.paper.wear) + int(p.mm.x))
	dress(s._skin, p)
	return s


## A print with a white border and nothing to press on it.
static func of_photo(what: Texture2D, size_mm: Vector2, wavy := true) -> Sheet:
	var s := Sheet.new()
	s.mm = size_mm
	s.curl = 2.6
	s.wavy = 0.42 if wavy else 0.0
	s._make(int(what.get_width()) + 7)
	show_face(s._skin, what, 1.0)
	for a: Array in [["web", load(TEX + "web.webp")], ["mm", size_mm], ["worn", 0.0], ["ragged", 0.0]]: s._skin.set_shader_parameter(a[0], a[1])
	return s


func _make(seed_n: int) -> void:
	_noise.seed = seed_n
	_noise.frequency = 1.0 / 95.0
	_noise.fractal_octaves = 2
	var r := RandomNumberGenerator.new()
	r.seed = seed_n
	for i in 4: _corners.append(curl * r.randf_range(0.25, 1.0))
	_skin.shader = load("res://shaders/desk_paper.gdshader")
	material_override = _skin
	mesh = _build()


## Height of the paper over what it lies on, mm.
func lift(p: Vector2) -> float:
	var h := 0.45 + 0.42 * (_noise.get_noise_2dv(p) + 0.6)
	var ends: Array[Vector2] = [Vector2.ZERO, Vector2(mm.x, 0), mm, Vector2(0, mm.y)]
	for i in 4:
		var d := (p - ends[i]).abs()
		var t := maxf(0.0, 1.0 - (d.x + d.y) / 74.0)
		h += _corners[i] * t * t
	for f: Array in folds:
		var at: float = f[1]
		if (flip.y if f[0] == "h" else flip.x) < 0.0: at = 1.0 - at
		var d: float = absf(p.y - at * mm.y) if f[0] == "h" else absf(p.x - at * mm.x)
		h += (1.5 * exp(-d / 17.0) if f[2] > 0.0 else 1.5 * (1.0 - exp(-d / 48.0))) * absf(f[2]) * minf(1.0, curl / 4.0)
	return h


func _build() -> ArrayMesh:
	var m := Weave.new()
	# the field, and round it a strip whose outer edge is as uneven as the real one
	var from := 3.0
	var nx := ceili((mm.x - from * 2.0) / 3.0)
	var ny := ceili((mm.y - from * 2.0) / 3.0)
	for j in ny + 1:
		for i in nx + 1:
			_point(m, Vector2(lerpf(from, mm.x - from, float(i) / nx), lerpf(from, mm.y - from, float(j) / ny)), from, 0.0)
			if i < nx and j < ny:
				var a := j * (nx + 1) + i
				m.idx.append_array([a, a + 1, a + nx + 1, a + 1, a + nx + 2, a + nx + 1])
	var first := m.v.size()
	var step := 0.25 if wavy > 0.0 else 0.6
	var rim: Array = _rim(step)
	for i in rim.size():
		var p: Vector2 = rim[i][0]
		var way: Vector2 = rim[i][1]
		var in_ := (p + way * from).clamp(Vector2(from, from) * 1.15, mm - Vector2(from, from) * 1.15)
		_point(m, p + way * rim[i][2], 0.0, 0.0)
		_point(m, in_, from, -0.02)
		if i > 0:
			var a := first + i * 2
			m.idx.append_array([a - 2, a, a - 1, a - 1, a, a + 1])
	return m.done()


func _point(m: Weave, p: Vector2, from_rim: float, up: float) -> void:
	var h := lift(p)
	var dx := (lift(p + Vector2(0.5, 0)) - h) * 2.0
	var dy := (lift(p + Vector2(0, 0.5)) - h) * 2.0
	m.v.append(Vector3(p.x - mm.x * 0.5, h + up, p.y - mm.y * 0.5) * MM)
	m.n.append(Vector3(-dx, 1.0, -dy).normalized())
	var g := Vector3(1.0, dx, 0.0).normalized()
	m.t.append_array([g.x, g.y, g.z, -1.0])
	m.uv.append(p / mm)
	m.uv2.append(Vector2(from_rim, 0.0))


## Once round clockwise from the left upper corner: [point of the true rectangle, the way inwards, how much is missing there].
func _rim(step: float) -> Array:
	var out: Array = []
	var r := RandomNumberGenerator.new()
	r.seed = _noise.seed + 5
	var tears: Array = []
	for i in int(ragged * 11.0): tears.append([r.randf_range(0.0, (mm.x + mm.y) * 2.0), r.randf_range(0.3, 1.0), r.randf_range(0.8, 2.4), r.randf_range(0.25, 1.0)])
	var round_ := 0.5 if wavy > 0.0 else 1.6
	var way := 0.0
	for side in 4:
		var a: Vector2 = [Vector2.ZERO, Vector2(mm.x, 0), mm, Vector2(0, mm.y)][side]
		var d: Vector2 = [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP][side]
		var in_: Vector2 = [Vector2.DOWN, Vector2.LEFT, Vector2.UP, Vector2.RIGHT][side]
		var long: float = mm.x if side % 2 == 0 else mm.y
		var n := ceili(long / step)
		for i in n + (1 if side == 3 else 0):
			var s := long * i / n
			var c := minf(s, long - s)
			var off := 0.0
			if c < round_: off = round_ - sqrt(maxf(0.0, round_ * round_ - (round_ - c) * (round_ - c)))
			if wavy > 0.0: off += wavy * (0.5 + 0.5 * sin((way + s) * TAU / 1.9 + _noise.get_noise_1d((way + s) * 9.0) * 5.0))
			off += ragged * (maxf(0.0, _noise.get_noise_1d((way + s) * 5.0) * 2.2) + 0.45 * absf(_noise.get_noise_1d((way + s) * 60.0 + 900.0)))
			for t: Array in tears:                    # steep on one side, long on the other
				var e: float = (way + s - t[0]) / t[2]
				off += t[1] * maxf(0.0, 1.0 - (e if e > 0.0 else -e / t[3]))
			out.append([a + d * s, (in_ + d * (1.0 if c == s else -1.0) * maxf(0.0, 1.0 - c / 3.0)).normalized() if c < 3.0 else in_, off])
		way += long
	return out


class Weave:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()

	func done() -> ArrayMesh:
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_NORMAL] = n
		a[Mesh.ARRAY_TANGENT] = t
		a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_TEX_UV2] = uv2
		a[Mesh.ARRAY_INDEX] = idx
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		return m


## Where a ray of the table's world meets it: mm on the sheet, or INF.
func hit(from: Vector3, way: Vector3) -> Vector2:
	var inv := global_transform.affine_inverse()
	var o := inv * from
	var d := inv.basis * way
	if d.y >= -1e-5: return Vector2.INF
	var h := 1.0
	var p := Vector2.ZERO
	for i in 4:
		var q := o + d * ((h * MM - o.y) / d.y)
		p = Vector2(q.x, q.z) / MM + mm * 0.5
		h = lift(p.clamp(Vector2.ZERO, mm))
	return p if Rect2(Vector2.ZERO, mm).has_point(p) else Vector2.INF


## A point of the sheet in the table's world.
func at(p: Vector2) -> Vector3: return global_transform * (Vector3(p.x - mm.x * 0.5, lift(p), p.y - mm.y * 0.5) * MM)
