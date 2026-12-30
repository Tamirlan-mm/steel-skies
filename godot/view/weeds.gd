class_name Weeds extends Node3D
## What stands by itself and low: nettles by the walls, burdock, wormwood, thistles on the balks, reed, and the beds of
## every kitchen garden. Some two hundred thousand of them, so only the squares round the eye are there at all.
## Each bows to the wheel by itself (shaders/crop.gdshader).

const CELL := 16.0
const LOOK := [30.0, 78.0, 185.0]     ## up to where each picture of it serves
const AT_ONCE := 6                     ## squares sown in a frame

var growth: Growth
var kinds: Array = []
var _first := PackedInt32Array()
var _all := PackedFloat32Array()
var _n := 0
var _half := 0.0
var _squares := {}         ## square -> [level, [[MultiMesh, name], ...], node]
var _wait: Array = []
var _at := Vector2i(1 << 20, 0)
var _extra := {}           ## squares round the tanks beyond the rings: what stands there hides them all the same
var _extra_t := 0
var _m := 0
var _tops := PackedFloat32Array()      ## for every 4 m: how high the tall ones stand there, m
var _dense := PackedFloat32Array()     ## and how much of them a metre's look goes through, as Growth.hedged counts


func setup(g: Growth, file: String, kinds_: Array, half: float) -> Weeds:
	growth = g
	kinds = kinds_
	_half = half
	_n = int(2.0 * half / CELL)
	var raw := FileAccess.get_file_as_bytes(file)
	if raw.is_empty(): return self
	var cut := (_n * _n + 1) * 4
	_first = raw.slice(0, cut).to_int32_array()
	_all = raw.slice(cut).to_float32_array()
	_reckon()
	return self


const TALL := 1.0          ## m: lower ones hide nothing of a tank


func _reckon() -> void:
	_m = _n * 4
	_tops.resize(_m * _m)
	_dense.resize(_m * _m)
	var own: Array = kinds.map(func(k: String) -> Array: return [float(growth.kit[k].get("wide", growth.kit[k].high * 0.5)) / float(growth.kit[k].high), float(growth.kit[k].hides)])
	for a in _all.size() / 5:
		var s := _all[a * 5 + 2]
		if s < TALL: continue
		var c := floori((_all[a * 5 + 1] + _half) / 4.0) * _m + floori((_all[a * 5] + _half) / 4.0)
		if c < 0 or c >= _tops.size(): continue
		var k: Array = own[int(_all[a * 5 + 4]) >> 3]
		var r: float = s * k[0]
		var d: float = PI * r * r / 16.0 * k[1]
		_tops[c] = (_tops[c] * _dense[c] + s * d) / (_dense[c] + d)
		_dense[c] += d


## What a look goes through of them: near the eye, and round the one looked at.
func through(a: Vector3, b: Vector3) -> float:
	if _m == 0: return 0.0
	var far := a.distance_to(b)
	var d := (b - a) / maxf(far, 0.01)
	var got := 0.0
	for end in 2:
		var t := 3.0 if end == 0 else 1.0
		while t < (minf(far * 0.5, float(LOOK[2])) if end == 0 or far < 2.0 * float(LOOK[2]) else CELL):
			var p := a + d * t if end == 0 else b - d * t
			var i := floori((p.x + _half) / 4.0)
			var j := floori((p.z + _half) / 4.0)
			if i >= 0 and j >= 0 and i < _m and j < _m:
				var c := j * _m + i
				if _dense[c] > 0.0 and p.y - growth.ground.height(p.x, p.z) < _tops[c]: got += 2.0 * _dense[c]
			t += 2.0
	return got


## The squares round the tanks that stand beyond the rings.
func afar(eye: Vector3, at: Array) -> void:
	_extra_t -= 1
	if _extra_t > 0 or _all.is_empty(): return
	_extra_t = 12
	var want := {}
	for p: Vector3 in at:
		if Vector2(p.x - eye.x, p.z - eye.z).length() < float(LOOK[2]) - 40.0: continue
		for dj in [-10.0, 10.0]:
			for di in [-10.0, 10.0]:
				var i := floori((p.x + di + _half) / CELL)
				var j := floori((p.z + dj + _half) / CELL)
				if i >= 0 and j >= 0 and i < _n and j < _n and _first[j * _n + i] != _first[j * _n + i + 1]: want[j * _n + i] = true
	for k: int in _extra:
		if not want.has(k) and _squares.has(k) and _level(k % _n, k / _n) > 2:
			_squares[k][2].queue_free()
			_squares.erase(k)
	_extra = want
	for k: int in want: if not _squares.has(k): _sow(k)


func _process(_dt: float) -> void:
	for i in mini(AT_ONCE, _wait.size()): _sow(_wait.pop_front())


func follow(eye: Vector3) -> void:
	if _all.is_empty(): return
	var c := Vector2i(floori((eye.x + _half) / CELL), floori((eye.z + _half) / CELL))
	if c == _at: return
	var jump := maxi(absi(c.x - _at.x), absi(c.y - _at.y)) > 3
	_at = c
	var r := ceili(float(LOOK[2]) / CELL)
	var fresh: Array = []
	for j in range(maxi(0, c.y - r), mini(_n, c.y + r + 1)):
		for i in range(maxi(0, c.x - r), mini(_n, c.x + r + 1)):
			var k := j * _n + i
			if _first[k] == _first[k + 1]: continue
			var l := _level(i, j)
			if l > 2: continue
			if _squares.has(k):
				if _squares[k][0] != l: _show(_squares[k], l)
			else: fresh.append([Vector2(i - c.x, j - c.y).length_squared(), k])
	for k: int in _squares.keys():
		if _level(k % _n, k / _n) > 2 and not _extra.has(k):
			_squares[k][2].queue_free()
			_squares.erase(k)
	fresh.sort()
	_wait = fresh.map(func(q: Array) -> int: return q[1])
	if jump:
		for k: int in _wait: _sow(k)
		_wait.clear()


func _level(i: int, j: int) -> int:
	var d := Vector2(i - _at.x, j - _at.y).length() * CELL
	for l in 3:
		if d < float(LOOK[l]): return l
	return 3


func _sow(k: int) -> void:
	if _squares.has(k): return
	var from := _first[k]
	var to := _first[k + 1]
	var mid := Vector3((k % _n + 0.5) * CELL - _half, 0, (k / _n + 0.5) * CELL - _half)
	mid.y = growth.ground.height(mid.x, mid.z)
	var node := Node3D.new()
	node.position = mid
	add_child(node)
	var got: Array = []
	var a := from
	while a < to:
		var what := int(_all[a * 5 + 4])
		var b := a
		while b < to and int(_all[b * 5 + 4]) == what: b += 1
		var kind: String = kinds[what >> 3]
		var name_ := "%s_%d" % [kind, what & 7]
		var high := float(growth.kit[kind].high)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = growth.meshes()[name_ + "_leaf_2"]
		mm.instance_count = b - a
		for i in range(a, b):
			var x := _all[i * 5]
			var z := _all[i * 5 + 1]
			var s := _all[i * 5 + 2] / high
			var turn := _all[i * 5 + 3]
			mm.set_instance_transform(i - a, Transform3D(Basis(Vector3.UP, turn).scaled(Vector3(s, s, s)), Vector3(x, growth.ground.height(x, z), z) - mid))
			var g := 0.86 + 0.24 * fposmod(turn * 7.3, 1.0)
			mm.set_instance_custom_data(i - a, Color(g * (0.95 + 0.12 * fposmod(turn * 3.7, 1.0)), g, g * 0.95))
		var o := MultiMeshInstance3D.new()
		o.multimesh = mm
		o.material_override = growth.leaf(kind)
		node.add_child(o)
		got.append([mm, name_, o])
		a = b
	_squares[k] = [2, got, node]
	var l := _level(k % _n, k / _n)
	if l < 2: _show(_squares[k], l)
	else: for g: Array in got: (g[2] as MultiMeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _show(q: Array, l: int) -> void:
	q[0] = l
	for g: Array in q[1]:
		(g[0] as MultiMesh).mesh = growth.meshes()["%s_leaf_%d" % [g[1], l]]
		(g[2] as MultiMeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if l == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
