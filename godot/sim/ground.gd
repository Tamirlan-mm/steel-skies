class_name Ground extends RefCounted
## The land as numbers: height, slope and going at any point. The game reads the old
## map's heights; the tests put an even plane of any steepness in its place.

var n := 0                ## points along a side, one metre apart
var half := 0.0
var h := PackedFloat32Array()
var plane := Vector3.ZERO ## a plane instead of a map: (climb along x, -, climb along z)
var masks: Image          ## ground_a.png
var kinds: Image          ## ground_b.png: what grows there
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


func _cell(of: Image, x: float, z: float) -> Color:
	var s := of.get_width() / (2.0 * half)
	return of.get_pixel(clampi(int((x + half) * s), 0, of.get_width() - 1), clampi(int((z + half) * s), 0, of.get_height() - 1))


## What the place is: the numbers of shaders/land.gdshaderinc.
func kind(x: float, z: float) -> int:
	return roundi(_cell(kinds, x, z).r * 21.25) if kinds else 0


## Is it a way that wheels have made, where dust lies?
func way(x: float, z: float) -> bool:
	return kind(x, z) >= 17


func surface(x: float, z: float) -> Array:
	if kinds:
		var k := kind(x, z)
		if k == 17: return Spec.SURFACES.firm
		if k >= 18: return Spec.SURFACES.dirt
		if masks and _cell(masks, x, z).g > 0.6: return Spec.SURFACES.mud
		if k == 4 or k == 6 or k == 10: return Spec.SURFACES.plough
	return Spec.SURFACES[surface_name]


## How high the crop stands there, m: what a low thing is lost in.
func crop(x: float, z: float) -> float:
	return TALL[clampi(kind(x, z), 0, 19)] if kinds else 0.0


const TALL := [0.22, 1.42, 0.82, 0.13, 0.10, 0.62, 0.48, 0.30, 0.58, 0.09, 0.34, 0.30, 0.85, 0.10, 0.18, 0.0, 0.0, 0.0, 0.0, 0.06]


## Metres of standing corn a straight look goes through: it dips under the tops only near its ends.
## What has been driven flat hides nothing, but nobody keeps count of that here.
func veiled(a: Vector3, b: Vector3) -> float:
	if not kinds: return 0.0
	var far := a.distance_to(b)
	var d := (b - a) / maxf(far, 0.01)
	var got := 0.0
	for end in 2:
		var t := 1.0
		while t < minf(far * 0.5, 160.0):
			var p := a + d * t if end == 0 else b - d * t
			var over := p.y - height(p.x, p.z)
			if over > 1.7 and t > 12.0: break
			if t > 4.0 and over < crop(p.x, p.z) * 0.92: got += 4.0
			t += 4.0
	return got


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
