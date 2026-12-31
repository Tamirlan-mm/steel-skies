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
var heaps: Array = []     ## what is left of fallen houses, as so much more ground: [into its frame, half its sides, how high, 0..1 fallen]
var _heap_at := {}        ## 16 m cell -> numbers of heaps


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
	if n == 0: return plane.x * x + plane.z * z + heaped(x, z)
	var u := clampf(x + half, 0.0, n - 1.001)
	var v := clampf(z + half, 0.0, n - 1.001)
	var i := int(u)
	var j := int(v)
	u -= i
	v -= j
	var a := j * n + i
	# the same two triangles the drawn and the solid ground have
	var y := h[a] + (h[a + 1] - h[a]) * u + (h[a + n] - h[a]) * v if u + v <= 1.0 else h[a + n + 1] + (h[a + n] - h[a + n + 1]) * (1.0 - u) + (h[a + 1] - h[a + n + 1]) * (1.0 - v)
	return y if heaps.is_empty() else y + heaped(x, z)


## A house has come down there: its logs lie `high` deep in the middle and thin out to where the walls were, so that
## nobody who stood beside them is lifted.
func heap(at: Transform3D, foot: Rect2, high: float) -> Array:
	var size := foot.size * 0.5 * at.basis.x.length()
	var mid := at * Vector3(foot.get_center().x, 0, foot.get_center().y)
	var q := [Transform3D(at.basis.orthonormalized(), mid).affine_inverse(), size, high * at.basis.x.length(), 1.0]
	heaps.append(q)
	var r := size.length()
	for i in range(floori((mid.x - r) / 16.0), floori((mid.x + r) / 16.0) + 1):
		for j in range(floori((mid.z - r) / 16.0), floori((mid.z + r) / 16.0) + 1):
			var k := Vector2i(i, j)
			if not _heap_at.has(k): _heap_at[k] = []
			_heap_at[k].append(q)
	return q


func heaped(x: float, z: float) -> float:
	var y := 0.0
	for q: Array in _heap_at.get(Vector2i(floori(x / 16.0), floori(z / 16.0)), []):
		var p: Vector3 = q[0] * Vector3(x, 0, z)
		var a := absf(p.x) / float(q[1].x)
		var b := absf(p.z) / float(q[1].y)
		if a < 1.0 and b < 1.0: y = maxf(y, float(q[2]) * float(q[3]) * smoothstep(0.0, 0.7, 1.0 - a) * smoothstep(0.0, 0.55, 1.0 - b))
	return y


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
	if not heaps.is_empty() and heaped(x, z) > 0.05: return Spec.SURFACES.mud      # logs roll and give under the tracks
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


const TALL := [0.22, 1.46, 0.90, 0.13, 0.10, 0.68, 0.53, 0.48, 0.80, 0.09, 0.42, 0.30, 0.90, 0.10, 0.18, 0.0, 0.0, 0.0, 0.0, 0.06]


## Metres of standing corn a straight look goes through: where it is drawn, in the rings round the eye and in a patch round
## a tank far off (view/carpet.gd). A rise with rye on it a hundred metres on hides as well as the rye before the glass.
## What has been driven flat hides nothing, but nobody keeps count of that here.
const DRAWN := 205.0
const PATCH := 14.0

func veiled(a: Vector3, b: Vector3) -> float:
	if not kinds: return 0.0
	var far := a.distance_to(b)
	var d := (b - a) / maxf(far, 0.01)
	var got := 0.0
	var t := 5.0
	while t < far:
		if t > DRAWN and t < far - PATCH: t = far - PATCH
		var p := a + d * t
		var over := p.y - height(p.x, p.z)
		if over > 1.8:
			t += clampf((over - 1.6) * 3.0, 3.0, 20.0)          # high above it: no ground climbs that quickly
			continue
		if over < crop(p.x, p.z): got += 3.0
		t += 3.0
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
	var plain := n > 0 and heaps.is_empty()        # the same as height(), written out: this is where the crews' eyes spend their time
	var most := n - 1.001
	for i in 400:
		var p := from + dir * t
		var over: float
		if plain:
			var u := clampf(p.x + half, 0.0, most)
			var v := clampf(p.z + half, 0.0, most)
			var a := int(v) * n + int(u)
			u -= int(u)
			v -= int(v)
			if u + v <= 1.0:
				var h0 := h[a]
				over = p.y - h0 - (h[a + 1] - h0) * u - (h[a + n] - h0) * v
			else:
				var h1 := h[a + n + 1]
				over = p.y - h1 - (h[a + n] - h1) * (1.0 - u) - (h[a + 1] - h1) * (1.0 - v)
		else: over = p.y - height(p.x, p.z)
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
