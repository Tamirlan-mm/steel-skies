class_name Stamper extends Node3D
## The tool of a stamp: rubber on a block of beech with a turned handle. It lies on its side beside the sheet, is taken up when
## the stamp of the page is pressed, comes down on its place with its weight and is laid back again. One unit is 100 mm.

const MM := 0.01
const GRASP := 0.15              ## s from where it lies to over the place
const FALL := 0.07               ## s down to the paper
const REST := 0.07               ## s it stands on it
const AWAY := 0.30               ## s back
const HANDLE := 50.0             ## mm of the handle above the block
const BLOCK := 13.0              ## mm, how thick that is

var stamp: Pieces.Stamp
var sheet: Sheet                 ## what it is pressed on; null: a sheet that lies on the screen itself
var home := Transform3D.IDENTITY ## where it lies
var place := Callable()          ## gives where it comes down, for a sheet that is on no table
var stirred := Callable()        ## told whenever it has moved
var parked := false              ## it can be seen there; else it goes away out of the picture
var _way: Tween
var _wide := Vector2(60, 20)     ## mm of the block


func _init(side: String, s: Pieces.Stamp, on: Sheet = null) -> void:
	stamp = s
	sheet = on
	s.tool = self
	_wide = s.size / Mark.U + Vector2(1.5, 1.5)
	set_meta("long", 30.0)
	_make(side)
	visible = false


# ---- what it is made of

func _make(side: String) -> void:
	var wood := StandardMaterial3D.new()
	wood.albedo_texture = load(Sheet.TEX + "table_%s.webp" % side)
	wood.albedo_color = Color(1.0, 0.70, 0.44) if side == "de" else Color(1.0, 0.62, 0.40)
	wood.albedo_color = wood.albedo_color * (2.3 if side == "de" else 1.9)
	wood.roughness = 0.42
	wood.uv1_scale = Vector3(0.35, 0.30, 1.0)
	var dark := wood.duplicate() as StandardMaterial3D        # the handle: stained black, worn by the hand
	dark.albedo_color = Color(0.62, 0.36, 0.24) if side == "de" else Color(0.72, 0.30, 0.17)
	dark.roughness = 0.30
	dark.uv1_scale = Vector3(0.3, 0.12, 1.0)
	var rubber := StandardMaterial3D.new()
	rubber.albedo_color = Color(0.20, 0.035, 0.03)
	rubber.roughness = 0.75
	_box(Vector2(_wide.x - 1.4, _wide.y - 1.4), 0.0, 2.6, 0.3, rubber)
	_box(_wide, 2.6, BLOCK, 1.3, wood)
	var brass := StandardMaterial3D.new()
	brass.albedo_color = Color(0.56, 0.42, 0.20)
	brass.metallic = 1.0
	brass.roughness = 0.42
	var top := BLOCK
	add_child(Things.lathe(PackedVector2Array([Vector2(8.4, top), Vector2(8.4, top + 0.6), Vector2(7.9, top + 1.2), Vector2(6.3, top + 1.4), Vector2(6.3, top + 5.0), Vector2(5.9, top + 5.4), Vector2(5.0, top + 5.5)]), brass))
	var prof := PackedVector2Array()
	for q: Array in [[5.2, 5.4], [5.9, 7.0], [5.4, 9.0], [4.9, 12.0], [5.2, 17.0], [6.6, 24.0], [8.4, 31.0], [9.9, 38.0], [10.7, 44.0], [10.4, 49.0], [8.9, 53.5], [6.2, 56.6], [3.0, 57.8], [0.0, 58.0]]:
		prof.append(Vector2(q[0] * 0.92, top + 5.4 + (float(q[1]) - 5.4) * (HANDLE - 5.4) / 52.6))
	add_child(Things.lathe(_soft(prof), dark))


## Points close together on a soft curve through the given ones.
static func _soft(p: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in p.size() - 1:
		for k in 5: out.append(p[i].cubic_interpolate(p[i + 1], p[maxi(i - 1, 0)], p[mini(i + 2, p.size() - 1)], k / 5.0))
	out.append(p[-1])
	return out


## A block with rounded edges, from one height to another.
func _box(wide: Vector2, from: float, to: float, edge: float, paint: Material) -> void:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var ring := PackedVector2Array()
	var ways := PackedVector2Array()
	for i in 4:
		var mid: Vector2 = (wide * 0.5 - Vector2(edge, edge)) * ([Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)][i] as Vector2)
		for k in 6:
			ways.append(Vector2.from_angle(PI * 0.5 * (i + k / 5.0)))
			ring.append(mid + ways[-1] * edge)
	var m := ring.size()
	var prof: Array = []                     # how far in, how high, how much it looks up
	for k in 5: prof.append([edge * (1.0 - cos((k - 4) * PI / 8.0)), from + edge * (1.0 + sin((k - 4) * PI / 8.0)), sin((k - 4) * PI / 8.0)])
	for k in 5: prof.append([edge * (1.0 - cos(k * PI / 8.0)), to - edge * (1.0 - sin(k * PI / 8.0)), sin(k * PI / 8.0)])
	for k in prof.size(): for i in m + 1:
		var w := ways[i % m]
		var p := ring[i % m] - w * float(prof[k][0])
		var up: float = prof[k][2]
		v.append(Vector3(p.x, prof[k][1], p.y) * MM)
		n.append(Vector3(w.x * sqrt(1.0 - up * up), up, w.y * sqrt(1.0 - up * up)))
		uv.append(Vector2((p.y + float(prof[k][1])) / 60.0, p.x / 60.0))
		if i > 0 and k > 0:
			var q := k * (m + 1) + i
			idx.append_array([q - m - 2, q - 1, q - m - 1, q - m - 1, q - 1, q])
	for a: Array in [[0, from, -1.0], [prof.size() - 1, to, 1.0]]:
		var first := v.size()
		for i in m + 1:
			var p := ring[i % m] - ways[i % m] * edge if i < m else Vector2.ZERO
			v.append(Vector3(p.x, a[1], p.y) * MM)
			n.append(Vector3(0, a[2], 0))
			uv.append(Vector2(p.y / 60.0, p.x / 60.0))
		for i in m: idx.append_array([first + m, first + i, first + (i + 1) % m] if a[2] > 0.0 else [first + m, first + (i + 1) % m, first + i])
	add_child(Things._piece(Things._surface(v, n, uv, idx), paint))


# ---- where it lies

## Looks for a bare place near its stamp. If there is none it is not there until it is wanted, and then comes from the edge.
func park(d: Desk) -> void:
	stirred = d.stir
	if _way and _way.is_running(): return
	put_by()
	if not stamp.is_visible() or stamp.mouse_filter != Control.MOUSE_FILTER_STOP: return
	var c := _spot()
	var room := d.seen().grow(-6.0)
	var best := INF
	var long := HANDLE + BLOCK
	for r: float in [55.0, 70.0, 85.0, 100.0, 118.0, 136.0]:
		for i in 24:
			var at := c + Vector2.from_angle(TAU * i / 24.0) * r
			for turn: float in [-0.5, 0.35, 1.2, 2.0, 2.8, 3.9]:
				# from the middle between its two ends to where the block begins
				var end := Vector2(0, long * 0.5).rotated(turn)
				if not room.has_point(at + end) or not room.has_point(at - end): continue
				var far := r + absf(wrapf(turn - 0.35, -PI, PI)) * 9.0 + (at.y - c.y) * -0.12
				if far >= best: continue
				if not d.bare(at, Vector2(maxf(22.0, _wide.x * 0.6), long + 6.0), turn, self) or not d.bare(at + end * (1.0 - BLOCK / long), Vector2(_wide.x + 5.0, BLOCK + 6.0), turn, self): continue
				best = far
				home = _lying(d, at + end, turn)
	if best < INF:
		transform = home
		visible = true
		parked = true
	d.stir()


func put_by() -> void:
	visible = false
	parked = false
	home = Transform3D(Basis(Vector3.RIGHT, 0.7), Vector3(0, 0.55, 0) + (Vector3(_spot().x + 60.0, 0, 260.0) * MM))


## On its side, the rubber at `end`, the handle away from there.
func _lying(d: Desk, end: Vector2, turn: float) -> Transform3D:
	var b := Basis(Vector3.UP, -turn) * Basis(Vector3.RIGHT, -PI * 0.5)
	var lean := asin(clampf((_wide.y * 0.5 - 9.8) / (HANDLE * 0.76), -0.3, 0.3))      # it rests on the edge of the block and on the round of the handle
	b = Basis(Vector3.UP, -turn) * Basis(Vector3.RIGHT, -PI * 0.5 - lean)
	var up := 0.0
	for i in 5: up = maxf(up, d.height(end + Vector2(0, -i * 17.0).rotated(turn)))
	return Transform3D(b, Vector3(end.x * MM, (up + _wide.y * 0.5 * cos(lean) + 0.2) * MM, end.y * MM))


func _spot() -> Vector2:
	if sheet == null: return Vector2.ZERO
	var q := sheet.at(stamp.get_transform() * (stamp.size * 0.5) / Mark.U)
	return Vector2(q.x, q.z) / MM


# ---- what it does

## Upright on its place, `up` mm over the paper.
func _over(up: float) -> Transform3D:
	if place.is_valid():
		var t: Transform3D = place.call()
		return t.translated_local(Vector3(0, up * MM, 0))
	var p := stamp.get_transform() * (stamp.size * 0.5 + stamp.slip) / Mark.U
	var h := 0.0
	for a: Vector2 in [Vector2.ZERO, Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]: h = maxf(h, sheet.lift(p + (a * _wide * 0.4).rotated(stamp.rotation)))
	var q := sheet.global_transform * Vector3((p.x - sheet.mm.x * 0.5) * MM, (h + 0.1 + up) * MM, (p.y - sheet.mm.y * 0.5) * MM)
	return Transform3D(Basis(Vector3.UP, sheet.rotation.y - stamp.rotation - stamp.skew_), q)


func _to(t: Transform3D) -> void:
	transform = t
	if stirred.is_valid(): stirred.call()


## Down on the paper. It is there when this comes back; it goes away by itself.
func press() -> void:
	if _way: _way.kill()
	if not visible: transform = home
	visible = true
	var from := transform
	var above := _over(26.0)
	var on := _over(0.0)
	var way := create_tween()
	_way = way
	way.tween_method(func(k: float) -> void:
		var t := from.interpolate_with(above, k)
		t.origin.y += 0.16 * sin(k * PI)
		_to(t), 0.0, 1.0, GRASP).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	way.tween_method(func(k: float) -> void: _to(above.interpolate_with(on, k)), 0.0, 1.0, FALL).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await way.finished
	if _way != way: return
	_way = create_tween()
	_way.tween_interval(REST)
	_way.tween_method(func(k: float) -> void:
		var t := on.interpolate_with(home, k)
		t.origin.y += 0.30 * sin(k * PI)
		_to(t), 0.0, 1.0, AWAY).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_way.tween_callback(func() -> void:
		visible = parked
		if stirred.is_valid(): stirred.call())
