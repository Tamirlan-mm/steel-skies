class_name Ground extends RefCounted
## The land as numbers: height, slope and going at any point. The game reads the old
## map's heights; the tests put an even plane of any steepness in its place.

var n := 0                ## points along a side, one metre apart
var half := 0.0
var h := PackedFloat32Array()
var plane := Vector3.ZERO ## a plane instead of a map: (climb along x, -, climb along z)
var masks: Image          ## ground_a.png
var surface_name := "meadow"


static func flat(climb := 0.0) -> Ground:
	var g := Ground.new()
	g.plane = Vector3(0, 0, tan(climb))
	g.surface_name = "firm"
	return g


static func from_map(path: String) -> Ground:
	var g := Ground.new()
	g.h = FileAccess.get_file_as_bytes(path + "/height.f32").to_float32_array()
	g.n = int(sqrt(g.h.size()))
	g.half = (g.n - 1) * 0.5
	return g


func height(x: float, z: float) -> float:
	if n == 0: return plane.x * x + plane.z * z
	var u := clampf(x + half, 0.0, n - 1.001)
	var v := clampf(z + half, 0.0, n - 1.001)
	var i := int(u)
	var j := int(v)
	u -= i
	v -= j
	var a := j * n + i
	# the same two triangles the drawn and the solid ground have
	if u + v <= 1.0: return h[a] + (h[a + 1] - h[a]) * u + (h[a + n] - h[a]) * v
	return h[a + n + 1] + (h[a + n] - h[a + n + 1]) * (1.0 - u) + (h[a + 1] - h[a + n + 1]) * (1.0 - v)


func normal(x: float, z: float, e := 0.6) -> Vector3:
	return Vector3(height(x - e, z) - height(x + e, z), 2.0 * e, height(x, z - e) - height(x, z + e)).normalized()


func surface(x: float, z: float) -> Array:
	if masks:
		var s := masks.get_width() / (2.0 * half)
		var c := masks.get_pixel(clampi(int((x + half) * s), 0, masks.get_width() - 1), clampi(int((z + half) * s), 0, masks.get_height() - 1))
		if c.b * 16.0 < 4.0: return Spec.SURFACES.dirt
	return Spec.SURFACES[surface_name]


## Where a segment enters the ground: share of the way, or -1.
func segment(a: Vector3, b: Vector3) -> float:
	var steps := maxi(1, ceili(Vector2(b.x - a.x, b.z - a.z).length()))
	var before := 0.0
	for i in range(1, steps + 1):
		var t := float(i) / steps
		var p := a.lerp(b, t)
		if p.y <= height(p.x, p.z):
			for k in 8:
				var m := (before + t) * 0.5
				var q := a.lerp(b, m)
				if q.y <= height(q.x, q.z): t = m
				else: before = m
			return t
		before = t
	return -1.0


## The first ground a straight look meets: metres along `dir`, or INF. Strides grow with
## the height above the land, so a far look costs no more than a near one.
func look(from: Vector3, dir: Vector3, far := 2500.0) -> float:
	var t := 0.0
	var was := 0.0
	for i in 400:
		var p := from + dir * t
		var over := p.y - height(p.x, p.z)
		if over <= 0.0:
			var lo := was
			var hi := t
			for k in 8:
				var m := (lo + hi) * 0.5
				var q := from + dir * m
				if q.y > height(q.x, q.z): lo = m
				else: hi = m
			return hi
		was = t
		t += clampf(over * 0.9, 0.6, 30.0)
		if t > far: return INF
		if dir.y > 0.0 and p.y > 90.0: return INF
	return INF
