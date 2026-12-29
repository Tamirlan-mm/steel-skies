class_name Things extends RefCounted
## What lies about on the commander's table besides paper, made here out of rings and wires. One unit is 100 mm.

const MM := 0.01
## The ten planks in table_ru.webp, each from edge to edge: at how many mm of the thousand it begins, 97 wide. In the order in
## which they lie, so that no two that look alike are neighbours; the third number turns one over.
const PLANKS := [[835, 0.55, 1], [335, 0.10, 0], [735, 0.62, 1], [235, 0.30, 0], [134, 0.02, 1], [435, 0.80, 0], [634, 0.45, 1], [535, 0.05, 0]]
const PENCIL := 128.0            ## mm that are left of it


static func _piece(m: Mesh, paint: Material) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = m
	o.material_override = paint
	return o


static func _surface(v: PackedVector3Array, n: PackedVector3Array, uv: PackedVector2Array, idx: PackedInt32Array, c := PackedColorArray(), t := PackedFloat32Array()) -> ArrayMesh:
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	if not c.is_empty(): a[Mesh.ARRAY_COLOR] = c
	if not t.is_empty(): a[Mesh.ARRAY_TANGENT] = t
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


## The table: boards side by side, `long` mm, none like the other, with worn edges and gaps between them.
static func boards(side: String, long := 1500.0, deep := 900.0) -> MeshInstance3D:
	var r := RandomNumberGenerator.new()
	r.seed = 44 if side == "de" else 1945
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var t := PackedFloat32Array()
	var idx := PackedInt32Array()
	var y := -deep * 0.5
	var count := 0
	while y < deep * 0.5:
		var w := r.randf_range(76.0, 98.0)
		var edge := r.randf_range(1.2, 2.0)
		var up := r.randf_range(-0.30, 0.0)
		var lean := r.randf_range(-0.0016, 0.0016)
		var tone := r.randf_range(0.84, 1.10)
		var cut := Vector2(r.randf_range(0.0, 900.0), r.randf_range(0.0, 900.0))
		var over := count % 2 == 1                      # every second board turned over, so that no two are the same piece
		if side == "ru":
			var q: Array = PLANKS[count % PLANKS.size()]
			cut = Vector2(q[1] * 650.0, q[0] * 0.92 + 0.5)
			over = q[2] == 1
			w = 97.0 * 0.92 - 1.0
		count += 1
		# across the board: down in the gap, the round of the edge, the flat, the other edge
		var prof: Array = [[0.0, -16.0, 0.15], [0.0, -edge * 1.3, 0.45]]
		for k in 4: prof.append([edge * (1.0 - cos(k * PI / 6.0)) , -edge * 0.9 * (1.0 - sin(k * PI / 6.0)), 0.7 + 0.1 * k])
		prof.append([w * 0.5, 0.25, 1.0])
		for k in range(3, -1, -1): prof.append([w - edge * (1.0 - cos(k * PI / 6.0)), -edge * 0.9 * (1.0 - sin(k * PI / 6.0)), 0.7 + 0.1 * k])
		prof.append_array([[w, -edge * 1.3, 0.45], [w, -16.0, 0.15]])
		var first := v.size()
		var m := 41
		for k in prof.size():
			var a: Array = prof[maxi(k - 1, 0)]
			var b: Array = prof[mini(k + 1, prof.size() - 1)]
			var s := Vector2(b[0] - a[0], b[1] - a[1]).normalized()
			for i in m:
				var x := -long * 0.5 + long * i / (m - 1.0)
				var wave := 0.35 * sin(x * 0.007 + cut.x) + (0.7 * sin(x * 0.021 + cut.y) if k in [1, 2, prof.size() - 2, prof.size() - 3] else 0.0)
				v.append(Vector3(x, prof[k][1] + up + lean * (prof[k][0] - w * 0.5) + wave * 0.3 - 0.45, y + prof[k][0] + (wave if k < 3 or k > prof.size() - 4 else 0.0)) * MM)
				n.append(Vector3(0.0, s.x, -s.y).normalized())
				t.append_array([1.0, 0.0, 0.0, -1.0])
				uv.append(Vector2(x + cut.x, (w - prof[k][0] if over else prof[k][0]) + cut.y))
				c.append(Color(tone * (1.0 if prof[k][2] < 1.0 else 1.0), 0.0, prof[k][2]))
				if i > 0 and k > 0:
					var q := first + k * m + i
					idx.append_array([q - m - 1, q - m, q - 1, q - m, q, q - 1])
		y += w + (r.randf_range(0.7, 1.6) if side == "de" else r.randf_range(0.8, 2.2))
	var p := ShaderMaterial.new()
	p.shader = load("res://shaders/desk_wood.gdshader")
	p.set_shader_parameter("wood", load(Sheet.TEX + "table_%s.webp" % side))
	p.set_shader_parameter("wood_n", load(Sheet.TEX + "table_%s_n.webp" % side))
	p.set_shader_parameter("tile", Vector2(600.0, 600.0) if side == "de" else Vector2(920.0, 650.0))       # drawn out along the grain, so that nothing comes twice
	p.set_shader_parameter("deep", 0.8 if side == "de" else 0.30)
	p.set_shader_parameter("stain", Vector3(1.75, 1.30, 0.92) if side == "de" else Vector3(1.35, 1.08, 0.88))
	var o := _piece(_surface(v, n, uv, idx, c, t), p)
	o.name = "Boards"
	return o


## The board that is held in the hand over a fight: plywood with worn corners, and two spring clips at the upper edge.
static func plate(mm: Vector2) -> Node3D:
	var out := Node3D.new()
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var t := PackedFloat32Array()
	var idx := PackedInt32Array()
	var around := PackedVector2Array()
	var ways := PackedVector2Array()
	var round_ := 7.0
	for i in 4:
		var mid: Vector2 = Vector2(mm.x * 0.5 - round_, mm.y * 0.5 - round_) * ([Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)][i] as Vector2)
		for k in 9:
			var a := PI * 0.5 * (i + k / 8.0)
			ways.append(Vector2.from_angle(a))
			around.append(mid + Vector2.from_angle(a) * round_)
	var prof := [[0.0, -7.0, 0.0], [0.0, -0.9, 0.0], [0.3, -0.35, 0.5], [0.9, 0.0, 1.0]]
	for k in prof.size():
		for i in around.size() + 1:
			var p := around[i % around.size()] - ways[i % ways.size()] * float(prof[k][0])
			v.append(Vector3(p.x, prof[k][1], p.y) * MM)
			n.append(Vector3(ways[i % ways.size()].x, prof[k][2] * 1.4, ways[i % ways.size()].y).normalized() if k < 3 else Vector3.UP)
			uv.append(p + Vector2(40, 210))
			t.append_array([1.0, 0.0, 0.0, -1.0])
			c.append(Color(3.1 if k > 1 else 1.7, 0.0, 1.0))
			if i > 0 and k > 0:
				var q := k * (around.size() + 1) + i
				var w := around.size() + 1
				idx.append_array([q - w - 1, q - 1, q - w, q - w, q - 1, q])
	var first := v.size()
	v.append(Vector3.ZERO)
	n.append(Vector3.UP)
	uv.append(Vector2(40, 210))
	t.append_array([1.0, 0.0, 0.0, -1.0])
	c.append(Color(3.1, 0.0, 1.0))
	for i in around.size(): idx.append_array([first, first - around.size() - 1 + i, first - around.size() + i])
	var p := ShaderMaterial.new()
	p.shader = load("res://shaders/desk_wood.gdshader")
	p.set_shader_parameter("wood", load(Sheet.TEX + "table_de.webp"))
	p.set_shader_parameter("wood_n", load(Sheet.TEX + "table_de_n.webp"))
	p.set_shader_parameter("tile", Vector2(600.0, 600.0))
	p.set_shader_parameter("deep", 0.35)
	out.add_child(_piece(_surface(v, n, uv, idx, c, t), p))
	return out


## Red at one end, blue at the other, sharpened with a knife. It lies along x; its middle is at nought, one flat down.
static func pencil(side := "de") -> MeshInstance3D:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var xs: PackedFloat32Array = []
	for i in 61: xs.append(i * 0.4)
	for i in range(1, 12): xs.append(24.0 + (PENCIL * 0.5 - 24.0) * i / 11.0)
	for i in range(10, -1, -1): xs.append(PENCIL - 24.0 - (PENCIL * 0.5 - 24.0) * i / 11.0)
	for i in range(1, 61): xs.append(PENCIL - 24.0 + i * 0.4)
	var round_ := 72
	var rad := func(x: float, a: float) -> float:
		var h := minf(x, PENCIL - x)
		var s := fposmod(a, PI / 3.0) - PI / 6.0
		var knife := fposmod(a + 0.6 * sin(a * 2.0) + (0.4 if x < PENCIL * 0.5 else 1.1), TAU / 7.0) - PI / 7.0        # the flats it has left
		return minf(minf(3.45 / cos(s), 3.86), (h * (0.185 + 0.03 * sin(a + x * 0.02)) + 0.55) * lerpf(1.0, 0.93 / cos(knife), smoothstep(5.0, 9.0, h)))
	for i in xs.size():
		for k in round_ + 1:
			var a := TAU * k / round_
			var q: float = rad.call(xs[i], a)
			var da: float = (rad.call(xs[i], a + 0.02) - rad.call(xs[i], a - 0.02)) / 0.04
			var dx: float = (rad.call(minf(xs[i] + 0.2, PENCIL), a) - rad.call(maxf(xs[i] - 0.2, 0.0), a)) / 0.4
			v.append(Vector3(xs[i] - PENCIL * 0.5, cos(a) * q, sin(a) * q) * MM)
			var out := Vector3(0, cos(a), sin(a))
			var along := Vector3(0, -sin(a), cos(a))
			n.append((out - along * da / q - Vector3(dx, 0, 0)).normalized())
			uv.append(Vector2(xs[i], a))
			if i > 0 and k > 0:
				var p := i * (round_ + 1) + k
				idx.append_array([p, p - round_ - 1, p - 1, p - 1, p - round_ - 1, p - round_ - 2])
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/desk_pencil.gdshader")
	m.set_shader_parameter("web", load(Sheet.TEX + "web.webp"))
	m.set_shader_parameter("words", load(Sheet.TEX + "pencil.webp"))
	m.set_shader_parameter("whose", 0.0 if side == "de" else 1.0)
	m.set_shader_parameter("long", PENCIL)
	var o := _piece(_surface(v, n, uv, idx), m)
	o.position.y = 3.45 * MM
	o.set_meta("long", PENCIL)
	return o


## A wire bent along `path` (mm), `thick` mm.
static func wire(path: PackedVector3Array, thick: float, paint: Material) -> MeshInstance3D:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var ring := 14
	for i in path.size():
		var d := (path[mini(i + 1, path.size() - 1)] - path[maxi(i - 1, 0)]).normalized()
		var x := d.cross(Vector3.UP).normalized()
		var y := x.cross(d).normalized()
		var end := i == 0 or i == path.size() - 1
		for k in ring + 1:
			var a := TAU * k / ring
			var out := x * cos(a) + y * sin(a)
			v.append((path[i] + out * thick * (0.32 if end else 0.5)) * MM)
			n.append(out)
			uv.append(Vector2(i, a))
			if i > 0 and k > 0:
				var p := i * (ring + 1) + k
				idx.append_array([p, p - 1, p - ring - 1, p - 1, p - ring - 2, p - ring - 1])
	return _piece(_surface(v, n, uv, idx), paint)


## A clip of steel wire that sits on an edge: the edge runs along x through nought, the sheet lies towards +z.
static func clip() -> MeshInstance3D:
	var flat := PackedVector2Array([Vector2(-3.3, 7.0), Vector2(-3.3, -9.0)])
	var arc := func(c: Vector2, r: float, a: float, b: float) -> void:
		for i in 13: flat.append(c + Vector2(cos(lerpf(a, b, i / 12.0)), sin(lerpf(a, b, i / 12.0))) * r)
	arc.call(Vector2(0.0, -9.0), 3.3, PI, TAU)
	arc.call(Vector2(0.3, 13.0), 3.0, 0.0, PI)
	arc.call(Vector2(-0.25, -5.0), 2.45, PI, TAU)
	flat.append(Vector2(2.2, 9.0))
	var path := PackedVector3Array()
	var n := flat.size()
	for i in n:
		var p := flat[i]
		var steps := 1 if i == 0 else maxi(1, ceili(p.distance_to(flat[i - 1]) / 1.5))
		for k in range(1, steps + 1):
			var q := p if i == 0 else flat[i - 1].lerp(p, float(k) / steps)
			# the first half of the wire goes under the sheet, the small loop stays on it
			var over := smoothstep(15.0, 20.0, i + float(k) / steps)
			path.append(Vector3(q.x, lerpf(-0.75, 0.95, over) + (0.5 if q.y < -1.0 and over < 0.5 else 0.0), q.y))
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.56, 0.54, 0.50)
	m.metallic = 1.0
	m.roughness = 0.34
	return wire(path, 0.95, m)


## Turned on a lathe: `prof` are [radius, height] in mm from below upwards; `up` false: it lies along x.
static func lathe(prof: PackedVector2Array, paint: Material, up := true, ring := 64) -> MeshInstance3D:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for i in prof.size():
		var d := (prof[mini(i + 1, prof.size() - 1)] - prof[maxi(i - 1, 0)]).normalized()
		for k in ring + 1:
			var a := TAU * k / ring
			var out := Vector3(cos(a) * d.y, -d.x, sin(a) * d.y)
			var p := Vector3(cos(a) * prof[i].x, prof[i].y, sin(a) * prof[i].x)
			if not up:
				out = Vector3(out.y, out.x, out.z)
				p = Vector3(p.y, p.x, p.z)
			v.append(p * MM)
			n.append(out.normalized())
			uv.append(Vector2(float(k) / ring, float(i) / prof.size()))
			if i > 0 and k > 0:
				var q := i * (ring + 1) + k
				var f := [q, q - 1, q - ring - 1, q - 1, q - ring - 2, q - ring - 1]
				if not up: f = [q, q - ring - 1, q - 1, q - 1, q - ring - 1, q - ring - 2]
				idx.append_array(f)
	return _piece(_surface(v, n, uv, idx), paint)


static func _metal(c: Color, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = 1.0
	m.roughness = rough
	m.roughness_texture = load(Sheet.TEX + "web.webp")
	m.uv1_scale = Vector3(2, 1, 1)
	return m


## A rifle round lying along x, the point at +x. The Tiger's guns and the DT both ate such: 7.92x57 and 7.62x54R.
static func round_(side: String) -> Node3D:
	var out := Node3D.new()
	var brass := _metal(Color(0.44, 0.31, 0.15), 0.95)            # gone dull in the damp
	var jacket := _metal(Color(0.40, 0.24, 0.15), 0.9) if side == "de" else _metal(Color(0.36, 0.33, 0.28), 0.95)
	var case_ := PackedVector2Array()
	var pts: Array = [[0, 0], [5.5, 0], [5.95, 0.4], [5.95, 1.1], [5.3, 1.5], [4.6, 1.7], [4.6, 2.7], [5.9, 3.5], [5.97, 5], [5.75, 25], [5.5, 46.3], [5.2, 47.3], [4.65, 49.3], [4.50, 50], [4.47, 57], [4.1, 57.05]] if side == "de" else [[0, 0], [6.9, 0], [7.2, 0.4], [7.2, 1.3], [6.8, 1.65], [6.2, 1.9], [6.2, 3], [6.1, 20], [5.83, 39.5], [5.4, 41], [4.6, 44.5], [4.30, 45.5], [4.27, 53.6], [3.95, 53.7]]
	for p: Array in pts: case_.append(Vector2(p[0], p[1]))
	out.add_child(lathe(case_, brass, false))
	var tip := PackedVector2Array()
	var r := 4.08 if side == "de" else 3.93
	var from := 57.0 if side == "de" else 53.6
	var all := 80.5 if side == "de" else 77.0
	for i in 15:
		var k := i / 14.0
		tip.append(Vector2(r * sqrt(maxf(0.0, 1.0 - pow(maxf(0.0, (k - 0.12) / 0.88), 1.9))) if i < 14 else 0.35, lerpf(from - 1.0, all, k)))
	tip.append(Vector2(0, all + 0.15))
	out.add_child(lathe(tip, jacket, false))
	for m: Node in out.get_children(): (m as MeshInstance3D).position.x = -all * 0.5 * MM
	out.position.y = (5.97 if side == "de" else 7.2) * MM
	return out
