class_name TigerSeal
## What closes the Tiger's turret where the parts of the model do not meet: the thick back
## of the mantlet and the round body behind it, the strips under the roof's weld, the belly
## plate ahead of the ring and the collar down to the hull roof.
## The shapes come from the clearances: the gun has to go from -6.5 to +17 degrees between
## the two front bars and the cheeks, so everything on it is cut to what that leaves free.

## The outline of the bent wall, m from the turret's axis: the same figures the model has.
const R := 1.160
const AL := deg_to_rad(14.5)
const AR := deg_to_rad(20.0)
const VF := 1.350
const LOW := 1.790          ## height of the turret's frame above the ground

## Radius of the round body by its angle over straight ahead: 172 mm clears the cheeks and
## the lower bar, 215 mm the upper bar.
const BODY := [[-100.0, 0.172], [30.0, 0.172], [40.0, 0.177], [50.0, 0.190], [62.0, 0.210], [68.0, 0.215], [104.0, 0.215]]
const BAR_TOP := 0.048      ## front of the upper bar ahead of the trunnions, with 9 mm to spare
const BAR_LOW := 0.083      ## and of the lower one
const UP := deg_to_rad(17.0)
const DOWN := deg_to_rad(6.5)


static func build(view: TigerView, paint: Material) -> void:
	var gun := SurfaceTool.new()
	gun.begin(Mesh.PRIMITIVE_TRIANGLES)
	_body(gun)
	_wing(gun, 1.0)
	_wing(gun, -1.0)
	var turret := SurfaceTool.new()
	turret.begin(Mesh.PRIMITIVE_TRIANGLES)
	_strips(turret)
	_belly(turret)
	_collar(turret)
	for q: Array in [["seal_gun", gun, "gun"], ["seal_turret", turret, "turret"]]:
		(q[1] as SurfaceTool).generate_tangents()
		var o := MeshInstance3D.new()
		o.name = q[0]
		o.mesh = (q[1] as SurfaceTool).commit()
		o.material_override = paint
		o.layers = 2
		o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		view.frames[q[2]].add_child(o)
		view.parts[q[0]] = o


## The outer face of the wall, `s` m from the left front corner: place and outward normal.
static func wall(s: float) -> Array:
	var ll := (VF - R * sin(AL)) / cos(AL)
	var la := R * (PI + AL + AR)
	var a := AL - clampf(s - ll, 0.0, la) / R
	var l := maxf(ll - s, 0.0)
	var r := maxf(s - ll - la, 0.0)
	return [Vector2(R * cos(a) - l * sin(AL) + r * sin(AR), R * sin(a) + l * cos(AL) + r * cos(AR)), Vector2(cos(a), sin(a))]


static func length() -> float:
	return (VF - R * sin(AL)) / cos(AL) + R * (PI + AL + AR) + (VF - R * sin(AR)) / cos(AR)


static func roof(z: float) -> float:
	return 2.647 - LOW - maxf(z - 0.325, 0.0) * tan(deg_to_rad(9.0))


## The roof is laid flat in the turret's texture. Here is that spot of paint for a place on it,
static func _on_roof(x: float, z: float) -> Vector2:
	return Vector2(0.16889 * x + 0.56197, 0.1695 * z + 0.81373)


## and for anything else a clean piece of it, there and back again.
static func _paint(a: float, b: float) -> Vector2:
	return _on_roof(-0.45 + pingpong(a, 0.8), 0.50 + pingpong(b, 0.42))


## Four corners seen anticlockwise from the side they face; the normals may be given.
static func _quad(st: SurfaceTool, p: Array, uv: Array, n: Array = []) -> void:
	var flat: Vector3 = (p[2] - p[0]).cross(p[1] - p[0]).normalized() * -1.0
	for i: int in [0, 2, 1, 0, 3, 2]:
		st.set_normal(flat if n.is_empty() else n[i])
		st.set_uv(uv[i])
		st.add_vertex(p[i])


static func radius(deg: float) -> float:
	for i in range(1, BODY.size()):
		if deg <= BODY[i][0]: return lerpf(BODY[i - 1][1], BODY[i][1], smoothstep(BODY[i - 1][0], BODY[i][0], deg))
	return BODY[-1][1]


## The round body the mantlet turns with, from cheek to cheek.
static func _body(st: SurfaceTool) -> void:
	var ring: Array = []
	var way := 0.0
	for i in 69:
		var d := -100.0 + 3.0 * i
		var at := Vector2(sin(deg_to_rad(d)), cos(deg_to_rad(d))) * radius(d)
		if i: way += at.distance_to(ring[-1][0])
		ring.append([at, way, Vector2()])
	for i in ring.size():
		var t: Vector2 = ring[mini(i + 1, 68)][0] - ring[maxi(i - 1, 0)][0]
		ring[i][2] = Vector2(-t.y, t.x).normalized()
		if (ring[i][2] as Vector2).dot(ring[i][0]) < 0.0: ring[i][2] = -ring[i][2]
	const X := [-0.72, -0.34, 0.04, 0.42, 0.80]
	for i in 68:
		var a: Array = ring[i]
		var b: Array = ring[i + 1]
		var na := Vector3(0, a[2].x, a[2].y)
		var nb := Vector3(0, b[2].x, b[2].y)
		for k in 4:
			var p := [Vector3(X[k], a[0].x, a[0].y), Vector3(X[k + 1], a[0].x, a[0].y), Vector3(X[k + 1], b[0].x, b[0].y), Vector3(X[k], b[0].x, b[0].y)]
			_quad(st, p, [_paint(X[k] + 1.0, a[1]), _paint(X[k + 1] + 1.0, a[1]), _paint(X[k + 1] + 1.0, b[1]), _paint(X[k] + 1.0, b[1])], [na, na, nb, nb])


## The mantlet's own thickness above and below the opening: its back runs along the bar
## when the gun stands at the end of its travel.
static func _wing(st: SurfaceTool, side: float) -> void:
	var back := func(y: float) -> float: return (BAR_TOP + y * sin(UP)) / cos(UP) if side > 0.0 else (BAR_LOW + y * sin(DOWN)) / cos(DOWN)
	var end := 0.268
	var cut := 0.007
	var line := [Vector2(0.13, back.call(0.13)), Vector2(end - cut, back.call(end - cut)), Vector2(end, back.call(end) + cut), Vector2(end, 0.200)]
	const X0 := -0.645
	const X1 := 0.748
	var way := 0.0
	for i in 3:
		var a: Vector2 = line[i]
		var b: Vector2 = line[i + 1]
		var l := a.distance_to(b)
		for k in 4:
			var u := lerpf(X0, X1, k / 4.0)
			var w := lerpf(X0, X1, (k + 1) / 4.0)
			var p := [Vector3(u, a.x * side, a.y), Vector3(w, a.x * side, a.y), Vector3(w, b.x * side, b.y), Vector3(u, b.x * side, b.y)]
			var t := [_paint(u + 1.3, way), _paint(w + 1.3, way), _paint(w + 1.3, way + l), _paint(u + 1.3, way + l)]
			if side > 0.0:
				p.reverse()
				t.reverse()
			_quad(st, p, t)
		way += l
	for x: float in [X0, X1]:
		var p: Array = []
		var t: Array = []
		for q: Vector2 in [line[0], line[2], line[3], Vector2(0.13, 0.200)]:
			p.append(Vector3(x, q.x * side, q.y))
			t.append(_paint(q.x + 0.2, q.y + 0.1))
		if (x > 0.0) != (side > 0.0):
			p.reverse()
			t.reverse()
		_quad(st, p, t)


## Weld metal under the seam between the roof plate, the wall and the upper bar.
static func _strips(st: SurfaceTool) -> void:
	const DEEP := 0.0030
	var total := length()
	var from := (VF - 1.115) / cos(AL)
	var to := total - (VF - 1.115) / cos(AR)
	var n := 150
	var old: Array = []
	for i in n + 1:
		var q := wall(lerpf(from, to, float(i) / n))
		var row: Array = []
		for d: float in [0.028, 0.056]:
			var at: Vector2 = q[0] - q[1] * d
			row.append(Vector3(at.x, roof(at.y) - DEEP, at.y))
		if i:
			var p := [old[0], row[0], row[1], old[1]]
			_quad(st, p, p.map(func(v: Vector3) -> Vector2: return _on_roof(v.x, v.z)))
		old = row
	for k in 8:
		var a := lerpf(-0.80, 0.88, k / 8.0)
		var b := lerpf(-0.80, 0.88, (k + 1) / 8.0)
		var p := [Vector3(a, roof(1.115) - DEEP + 0.004, 1.118), Vector3(b, roof(1.115) - DEEP + 0.004, 1.118), Vector3(b, roof(1.08) - DEEP, 1.08), Vector3(a, roof(1.08) - DEEP, 1.08)]
		_quad(st, p, p.map(func(v: Vector3) -> Vector2: return _on_roof(v.x, v.z - 0.02)))


## The plate under the turret ahead of the ring, out to the walls.
static func _belly(st: SurfaceTool) -> void:
	const Y := 1.9480 - LOW
	const IN := 0.952
	var n := 24
	for side: float in [1.0, -1.0]:
		var old: Array = []
		for i in n + 1:
			var z := lerpf(0.55, 1.17, float(i) / n)
			var a := AL if side > 0.0 else AR
			var outer := (R / cos(a) - z * tan(a) if z > R * sin(a) else sqrt(R * R - z * z)) - 0.045
			var inner := sqrt(maxf(IN * IN - z * z, 0.0))
			var row := [Vector3(inner * side, Y, z), Vector3(outer * side, Y, z)]
			if i:
				var p := [old[0], old[1], row[1], row[0]]
				if side < 0.0: p.reverse()
				_quad(st, p, p.map(func(v: Vector3) -> Vector2: return _paint(v.x + 1.6, v.z)))
			old = row


## The collar over the ring: what stands between the turret and the hull roof.
static func _collar(st: SurfaceTool) -> void:
	const N := 96
	const RAD := 0.968
	for i in N:
		var a := TAU * i / N
		var b := TAU * (i + 1) / N
		var na := Vector3(sin(a), 0, cos(a))
		var nb := Vector3(sin(b), 0, cos(b))
		var lo := Vector3(0, 1.8455 - LOW, 0)
		var hi := Vector3(0, 1.9500 - LOW, 0)
		_quad(st, [na * RAD + lo, nb * RAD + lo, nb * RAD + hi, na * RAD + hi], [_paint(a * RAD, 0.0), _paint(b * RAD, 0.0), _paint(b * RAD, 0.105), _paint(a * RAD, 0.105)], [na, nb, nb, na])
