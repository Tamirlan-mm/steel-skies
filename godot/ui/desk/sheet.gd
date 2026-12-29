class_name Sheet extends MeshInstance3D
## One thing of paper on the table: a page, a map, a photograph. It is not flat: it has been folded, its corners
## have curled, and it lies over the edges of what is under it. One unit of the table's world is 100 mm.

const MM := 0.01
const TEX := "res://ui/desk/tex/"
const STAINS := {"water": 0.0, "mug": 1.0, "thumb": 2.0, "clip": 3.0}
const THICK := 0.12              ## mm of one sheet in a pile that nobody sees
const GAP := 0.34                ## mm between two sheets that lie on each other: paper that has been folded never lies close
const PAST := 5.6                ## mm by which it stays up beyond the rim of what is under it
const CELL := 4.0                ## mm of the grid on which it is found out what is under it

var page: Page
var mm := Vector2(148, 210)
var curl := 4.0
var stiff := false               ## a cover of cardboard: it lies on what is highest and does not bend
var folds: Array = []            ## [1 across or 2 down, at which mm, how sharp]
var ragged := 0.0                ## mm the rim has lost here and there
var wavy := 0.0                  ## mm, the cut of a German print
var _seed := 1
var _noise := FastNoiseLite.new()
var _corners: PackedFloat32Array = []
var _ear := -1                   ## the corner that was turned down once and never lay flat again
var _skin := ShaderMaterial.new()
var _under := PackedFloat32Array()      ## how high it lies on what is under it, mm
var _wide := 0
var base := 0.0                  ## mm at which it lies when nobody holds it: its pile
var tallest := 0.0               ## mm, its highest point over `base`
var _shade: MeshInstance3D       ## the thin dark line where it meets the table


## A sheet's own number: what is written on it says which piece of paper it is.
static func number(p: Page) -> int: return p.paper.get("seed", hash(p.words(3)) + int(p.mm.x * 7.0))


## Where it was folded, in mm, from the parts of its size in its kind of paper.
static func folded(p: Page) -> Array:
	return (p.paper.get("folds", []) as Array).map(func(f: Array) -> Array: return [1 if f[0] == "h" else 2, f[1] * (p.mm.y if f[0] == "h" else p.mm.x), f[2]])


## Fills a material of the table or of a flat page with what a Page says of its paper.
static func dress(m: ShaderMaterial, p: Page) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = number(p)
	var q := p.paper
	m.set_shader_parameter("web", load(TEX + "web.webp"))
	m.set_shader_parameter("wear", load(TEX + "wear.webp"))
	m.set_shader_parameter("wear_n", load(TEX + "wear_n.webp"))
	m.set_shader_parameter("stains", load(TEX + "stains.webp"))
	m.set_shader_parameter("mm", p.mm)
	m.set_shader_parameter("ink", p.get_texture())
	m.set_shader_parameter("tint", Vector3(q.tint.r, q.tint.g, q.tint.b))
	m.set_shader_parameter("ragged", q.ragged)
	m.set_shader_parameter("worn", q.worn)
	m.set_shader_parameter("cut", Vector4(r.randf_range(0.0, 300.0), r.randf_range(0.0, 300.0), r.randi() % 4, r.randi() % 2))
	var f := PackedVector4Array([Vector4.ZERO, Vector4.ZERO, Vector4.ZERO])
	var at := folded(p)
	for i in mini(3, at.size()): f[i] = Vector4(at[i][0], at[i][1], at[i][2], r.randf())
	m.set_shader_parameter("folds", f)
	var where := PackedVector4Array([Vector4.ZERO, Vector4.ZERO, Vector4.ZERO])
	var what := where.duplicate()
	var marks: Array = q.get("stains", [])       # [name, x, y, how large, turned by, how strong]
	for i in mini(3, marks.size()):
		where[i] = Vector4(marks[i][1], marks[i][2], marks[i][3], marks[i][4])
		what[i] = Vector4(STAINS[marks[i][0]], marks[i][5], 0, 0)
	m.set_shader_parameter("stain_at", where)
	m.set_shader_parameter("stain_is", what)
	var h := Vector4(-99, -99, -99, -99)
	for i in mini(4, q.holes.size()): h[i] = q.holes[i]
	m.set_shader_parameter("holes", h)
	m.set_shader_parameter("hole_wide", q.get("hole", 2.75))
	m.set_shader_parameter("torn", q.get("torn", 0.0))
	m.set_shader_parameter("holes_at", q.get("holes_at", 11.0))
	if p.face: show_face(m, p.face, 0.0)
	if p.relief: m.set_shader_parameter("relief", p.relief)
	m.set_shader_parameter("relieved", 1.0 if p.relief else 0.0)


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
	s.stiff = p.paper.get("stiff", false)
	s.ragged = p.paper.ragged
	s.folds = folded(p) if p.relief == null else [[2, p.mm.x * 0.36, 0.6], [2, p.mm.x * 0.68, -0.6], [1, p.mm.y * 0.5, 0.7]]
	s._make(number(p))
	dress(s._skin, p)
	return s


## A print with a white border and nothing to press on it.
static func of_photo(what: Texture2D, size_mm: Vector2, wavy := true) -> Sheet:
	var s := Sheet.new()
	s.mm = size_mm
	s.curl = 2.2
	s.wavy = 0.42 if wavy else 0.0
	s._make(int(what.get_width()) + 7)
	show_face(s._skin, what, 1.0)
	for a: Array in [["web", load(TEX + "web.webp")], ["mm", size_mm], ["worn", 0.0], ["ragged", 0.0]]: s._skin.set_shader_parameter(a[0], a[1])
	return s


func _make(seed_n: int) -> void:
	_seed = seed_n
	_noise.seed = seed_n
	_noise.frequency = 1.0 / 95.0
	_noise.fractal_octaves = 2
	var r := RandomNumberGenerator.new()
	r.seed = seed_n
	for i in 4: _corners.append(curl * (r.randf_range(0.5, 1.0) if r.randf() < 0.4 else r.randf_range(0.05, 0.3)))
	if curl > 2.5 and wavy == 0.0 and r.randf() < 0.45: _ear = r.randi() % 4
	_skin.shader = load("res://shaders/desk_paper.gdshader")
	material_override = _skin


# ---- how it lies

## Laid on `below`, which lie there already: it goes over their edges and down to the table beside them, as far as paper bends.
func settle(below: Array[Sheet]) -> void:
	var near := below.filter(func(s: Sheet) -> bool: return Vector2(s.position.x - position.x, s.position.z - position.z).length() / MM < (s.mm + mm).length() * 0.5)
	_wide = ceili(mm.x / CELL) + 1
	var tall := ceili(mm.y / CELL) + 1
	var bare := PackedFloat32Array()
	bare.resize(_wide * tall)
	if not near.is_empty():
		for j in tall: for i in _wide: bare[j * _wide + i] = _on(Vector2(i, j) * CELL, near, PAST)
	if stiff:
		var top := 0.0
		for h: float in bare: top = maxf(top, h)
		bare.fill(top)
	else:
		var most := bare.duplicate()
		for n in 9:                                  # it may hang over an edge, but not go through it
			var next := bare.duplicate()
			for j in tall: for i in _wide:
				var sum := 0.0
				var k := 0.0
				for q: Vector2i in [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]:
					var a := Vector2i(i, j) + q
					if a.x < 0 or a.y < 0 or a.x >= _wide or a.y >= tall: continue
					sum += bare[a.y * _wide + a.x]
					k += 1.0
				next[j * _wide + i] = maxf(most[j * _wide + i], lerpf(bare[j * _wide + i], sum / k, 0.7))
			bare = next
	_under = bare
	mesh = _build()
	_shadow(near)


## The same sheet once more, on no table: its shape can be found out beside the game while the real one is under way.
func twin() -> Sheet:
	var s := Sheet.new()
	for k: String in ["mm", "curl", "stiff", "folds", "ragged", "wavy", "base", "tallest", "_seed", "_noise", "_corners", "_ear", "_under", "_wide", "position", "rotation"]: s.set(k, get(k))
	return s


## The shape a twin has found.
func take(s: Sheet) -> void:
	for k: String in ["_under", "_wide", "tallest", "mesh"]: set(k, s.get(k))
	_shade.mesh = s._shade.mesh


## Do the two lie over each other anywhere? `by`: mm to spare.
func over(s: Sheet, by := 0.0) -> bool:
	var a := _outline(by)
	var b := s._outline(by)
	return not Geometry2D.intersect_polygons(a, b).is_empty()


func _outline(by := 0.0) -> PackedVector2Array:
	var o := PackedVector2Array()
	for i in 4: o.append((_corner(i) - mm * 0.5 + (_corner(i) - mm * 0.5).sign() * by).rotated(-rotation.y) + Vector2(position.x, position.z) / MM)
	return o


## How high the uppermost of `near` stands under a point of this sheet, mm. `past`: so far beyond their rims too.
func _on(p: Vector2, near: Array, past := 0.0) -> float:
	var h := 0.0
	var w := Vector2(p.x - mm.x * 0.5, p.y - mm.y * 0.5).rotated(-rotation.y) + Vector2(position.x, position.z) / MM
	for s: Sheet in near:
		var q := (w - Vector2(s.position.x, s.position.z) / MM).rotated(s.rotation.y) + s.mm * 0.5
		if Rect2(Vector2.ZERO, s.mm).grow(past).has_point(q): h = maxf(h, s.base + s.lift(q.clamp(Vector2.ZERO, s.mm)) + GAP)
	return h


func _height(p: Vector2) -> float:
	if _under.is_empty(): return 0.0
	var q := (p / CELL).clamp(Vector2.ZERO, Vector2(_wide - 1.001, _under.size() / _wide - 1.001))
	var i := int(q.x)
	var j := int(q.y) * _wide
	return lerpf(lerpf(_under[j + i], _under[j + i + 1], fposmod(q.x, 1.0)), lerpf(_under[j + _wide + i], _under[j + _wide + i + 1], fposmod(q.x, 1.0)), fposmod(q.y, 1.0))


## Height of the paper over the table, mm.
func lift(p: Vector2) -> float:
	var h := 0.10 + 0.22 * maxf(0.0, _noise.get_noise_2dv(p) + 0.35) * minf(1.0, curl / 3.0) + _height(p)
	for i in 4:
		var d := (p - _corner(i)).abs()
		var t := maxf(0.0, 1.0 - (d.x + d.y) / 66.0)
		h += _corners[i] * t * t
		if i == _ear:
			var e := 15.0 - d.x * 1.1 - d.y
			h += 0.15 * (e + sqrt(e * e + 18.0))
	for f: Array in folds:
		var d: float = absf((p.y if f[0] == 1 else p.x) - float(f[1]))
		h += (1.1 * exp(-d / 17.0) if f[2] > 0.0 else 1.1 * (1.0 - exp(-d / 48.0)) * exp(-d / 120.0)) * absf(f[2]) * minf(1.0, curl / 4.0)
	return h


func _corner(i: int) -> Vector2: return [Vector2.ZERO, Vector2(mm.x, 0), mm, Vector2(0, mm.y)][i]


func _build() -> ArrayMesh:
	tallest = 0.0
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
	var rim: Array = _rim(0.25 if wavy > 0.0 else 0.8)
	for i in rim.size():
		var p: Vector2 = rim[i][0]
		var way: Vector2 = rim[i][1]
		_point(m, p + way * rim[i][2], 0.0, 0.0)
		_point(m, (p + way * from).clamp(Vector2(from, from) * 1.15, mm - Vector2(from, from) * 1.15), from, -0.01)
		if i > 0:
			var a := first + i * 2
			m.idx.append_array([a - 2, a, a - 1, a - 1, a, a + 1])
	return m.done()


## Where paper meets the table hardly any light comes in: a dark line along the rim, softer where the sheet stands off.
func _shadow(near: Array) -> void:
	if _shade == null:
		_shade = MeshInstance3D.new()
		_shade.material_override = load("res://ui/desk/shade.tres")
		_shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_shade)
	var m := Weave.new()
	var rim: Array = _rim(6.0)
	for i in rim.size():
		var way: Vector2 = rim[i][1]
		var p: Vector2 = rim[i][0] + way * rim[i][2]
		var up := lift(p)
		var gap := up - _on(p - way * 0.6, near)
		var wide := 2.6 + clampf(gap, 0.0, 6.0) * 1.3
		var dark := 0.80 / (1.0 + maxf(0.0, gap - 0.5) * 0.7)
		for k in 3:
			var q: Vector2 = p + way * [0.7, -wide * 0.34, -wide][k]
			m.v.append(Vector3(q.x - mm.x * 0.5, (up if k == 0 and gap < 0.6 else minf(up, _on(q, near))) + (0.03 if k > 0 else -0.05), q.y - mm.y * 0.5) * MM)
			m.n.append(Vector3.UP)
			m.t.append_array([1.0, 0.0, 0.0, 1.0])
			m.uv.append(Vector2(dark * [1.0, 0.62, 0.0][k], 0.0))
			m.uv2.append(Vector2.ZERO)
			if i > 0 and k > 0:
				var a := i * 3 + k
				m.idx.append_array([a, a - 1, a - 4, a, a - 4, a - 3])
	_shade.mesh = m.done()


func _point(m: Weave, p: Vector2, from_rim: float, up: float) -> void:
	var h := lift(p)
	tallest = maxf(tallest, h)
	var dx := (lift(p + Vector2(0.5, 0)) - h) * 2.0
	var dy := (lift(p + Vector2(0, 0.5)) - h) * 2.0
	m.v.append(Vector3(p.x - mm.x * 0.5, h + up, p.y - mm.y * 0.5) * MM)
	m.n.append(Vector3(-dx, 1.0, -dy).normalized())
	var g := Vector3(1.0, dx, 0.0).normalized()
	m.t.append_array([g.x, g.y, g.z, -1.0])
	m.uv.append(p / mm)
	m.uv2.append(Vector2(from_rim, 0.0))


## Once round clockwise from the left upper corner: [point of the true rectangle, the way inwards, how much is missing there].
## It was cut straight by a machine: what is gone, is gone here and there, and never at two corners alike.
func _rim(step: float) -> Array:
	var out: Array = []
	var r := RandomNumberGenerator.new()
	r.seed = _seed + 5
	var tears: Array = []
	for i in int(ragged * 11.0): tears.append([r.randf_range(0.0, (mm.x + mm.y) * 2.0), r.randf_range(0.2, 0.7), r.randf_range(0.8, 2.4), r.randf_range(0.25, 1.0)])
	var blunt: PackedFloat32Array = []
	for i in 4: blunt.append(0.9 if r.randf() < ragged * 1.6 else 0.0)
	var way := 0.0
	for side in 4:
		var a := _corner(side)
		var d: Vector2 = [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP][side]
		var in_: Vector2 = [Vector2.DOWN, Vector2.LEFT, Vector2.UP, Vector2.RIGHT][side]
		var long: float = mm.x if side % 2 == 0 else mm.y
		var n := ceili(long / step)
		for i in n + 1:
			var s := long * i / n
			var off := 0.0
			for c: Array in [[s, blunt[side]], [long - s, blunt[(side + 1) % 4]]]: off += maxf(0.0, c[1] - c[0]) * 0.7
			if wavy > 0.0: off += wavy * (0.5 + 0.5 * sin((way + s) * TAU / 1.9 + _noise.get_noise_1d((way + s) * 9.0) * 5.0))
			off += ragged * (maxf(0.0, _noise.get_noise_1d((way + s) * 4.0) * 1.8) + 0.18 * absf(_noise.get_noise_1d((way + s) * 22.0 + 900.0)))
			for t: Array in tears:                    # steep on one side, long on the other
				var e: float = (way + s - t[0]) / t[2]
				off += t[1] * maxf(0.0, 1.0 - (e if e > 0.0 else -e / t[3]))
			out.append([a + d * s, in_, off])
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
