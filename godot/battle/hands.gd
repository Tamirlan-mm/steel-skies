class_name Hands extends RefCounted
## What the loader's hands can do where he looks: a dot in the middle of the picture finds
## the cover, the round or the breech, and the left button does it.

const REACH := 1.5
const DRIVER := Vector3(0.42, 1.60, 1.45)      ## his back, seen from the turret
const KINDS := Spec.ROUNDS

var tank: Tank
var man: Loader
var what := ""             ## open, shut, take, back, load, ask, or nothing
var bin := ""
var cell: Stowage.Cell
var hint := ""
var far := Callable()      ## in another's game (net/): his hands are there, and this tells them what to do


func _init(t: Tank) -> void:
	tank = t
	man = t.loader


## Those that know their way about this tank.
static func of(t: Tank) -> Hands:
	return HandsT34.new(t) if t.loader is LoaderT34 else Hands.new(t)


## `eye` and `d` in the hull's own frame.
func look(eye: Vector3, d: Vector3) -> void:
	what = ""
	hint = ""
	bin = ""
	cell = null
	if not tank.vitals.staffed("loader") or not tank.alive(): return
	var best := _breech(eye, d)
	var r := man.racks
	for b: String in Stowage.NAMES:
		if b == "k": continue
		var o: Stowage.Bin = r.bins[b]
		var hit := _cover(b, o.want >= 0.5, eye, d)
		if hit < best:
			best = hit
			bin = b
			cell = null
			what = "open" if o.want < 0.5 else "shut"
			hint = ("открыть: %s, снарядов %d" if o.want < 0.5 else "закрыть: %s, снарядов %d") % [Stowage.NAMES[b], r.count(b)]
			if b == "floor" and o.want < 0.5 and not _over_box(): hint += ". Башню вперёд, иначе люк не над ними"
		if o.k < 0.6: continue
		for c: Stowage.Cell in r.cells:
			if c.bin != b or (c.kind == "") != (man.hands != "") or not r.loose(c): continue
			if b == "floor" and not Stowage.under(Stowage.grip(c), tank.turret_yaw): continue
			hit = _rod(eye, d, c.at.origin, c.at.origin + c.at.basis.z * Loader.ROUND, 0.07)
			if hit < best:
				var place := c if man.hands == "" else r.room(b, man.hands)
				if place == null: continue
				best = hit
				bin = b
				cell = place
				what = "take" if man.hands == "" else "back"
				hint = ("взять %s" % KINDS[c.kind]) if man.hands == "" else "положить обратно"
	# the driver's shoulder, past the gun: he has six beside him and hands them back
	var at := (DRIVER - eye).dot(d)
	if what == "" and at > 0.3 and at < 2.6 and (eye + d * at).distance_to(DRIVER) < 0.34 and tank.vitals.staffed("driver") and man.hands == "":
		var n := r.count("k")
		if man.passing != null: hint = "Мехвод подаёт снаряд"
		elif n == 0: hint = "У мехвода снарядов больше нет"
		elif not man.driver_free(): hint = "Мехвод подаст снаряд, когда танк встанет. У него %d" % n
		else:
			what = "ask"
			hint = "попросить у мехвода бронебойный, у него %d" % n
	if what in ["open", "shut", "take", "back", "load", "ask"]: hint = "Левая кнопка — " + hint


## The mouth of the breech, if he looks at it: how near it is.
func _breech(eye: Vector3, d: Vector3) -> float:
	var m := man.mouth(0.02)
	var t := (m - eye).dot(d)
	if t <= 0.0 or t >= REACH or (eye + d * t).distance_to(m) >= 0.17: return REACH
	if man.hands != "" and man.chamber == "":
		what = "load"
		hint = "дослать %s" % KINDS[man.hands]
	elif man.chamber != "":
		what = "none"
		hint = "В стволе %s. Другой — только после выстрела" % KINDS[man.chamber]
	else:
		what = "none"
		hint = "Казённик пуст. Возьми снаряд из укладки"
	return t - 0.1


## How far along the look the cover of that bin is met, where it stands now.
func _cover(b: String, open: bool, eye: Vector3, d: Vector3) -> float:
	if b == "floor":
		# the hatch goes round with the turret
		var back := Basis(Vector3.UP, -tank.turret_yaw)
		var e := back * (eye - Stowage.MIDDLE)
		var q := back * d
		if open: return _plane(e, q, 0, Stowage.HATCH.x + 0.03, Vector3(-9, Stowage.HATCH_Y + 0.05, -0.34), Vector3(9, Stowage.HATCH_Y + 0.40, 0.34))
		var hit := _plane(e, q, 1, Stowage.HATCH_Y, Vector3(-Stowage.HATCH.y, -9, -0.55), Vector3(Stowage.HATCH.x, 9, 0.55))
		var p := e + q * hit
		return hit if hit < 9.0 and Vector2(p.x, p.z).length() < Stowage.HATCH.y else INF
	var side: float = Stowage.SIDE[b[0]]
	# as if everything stood on the left
	eye.x *= side
	d.x *= side
	if Stowage.RACKS.has(b):
		var c: Array = Stowage.COVER[b]
		if not open: return _plane(eye, d, 0, Stowage.COVER_X, Vector3(-9, c[0], c[2]), Vector3(9, float(c[0]) + float(c[1]) * 4.0, c[3]))
		return _plane(eye, d, 1, float(c[0]) + 0.03, Vector3(0.845, -9, c[2]), Vector3(0.985, 9, c[3]))
	var l: Array = Stowage.LID[b]
	if not open: return _plane(eye, d, 1, l[0], Vector3(Stowage.LID_X.y, -9, l[1]), Vector3(Stowage.LID_X.x, 9, l[2]))
	return _plane(eye, d, 0, Stowage.LID_X.x - 0.02, Vector3(-9, l[0], l[1]), Vector3(9, float(l[0]) + 0.16, l[2]))


func _over_box() -> bool:
	for f: Array in Stowage.FLOOR:
		if Stowage.under(Vector3(f[0], 0, float(f[1]) + 0.42 * float(f[2])), tank.turret_yaw): return true
	return false


func press() -> void:
	if far.is_valid(): far.call(what, bin, cell)
	else: does()


func does() -> void:
	match what:
		"open", "shut":
			man.racks.open(bin, what == "open")
			man.did.emit(what, _middle())
		"take": man.take(cell)
		"back": man.put_back(cell)
		"load": man.load_gun()
		"ask": man.ask()


func _middle() -> Vector3:
	if bin == "floor": return Stowage.MIDDLE + Basis(Vector3.UP, tank.turret_yaw) * Vector3(-0.45, Stowage.HATCH_Y, 0)
	var side: float = Stowage.SIDE[bin[0]]
	if Stowage.COVER.has(bin):
		var c: Array = Stowage.COVER[bin]
		return Vector3(Stowage.COVER_X * side, 1.5, (float(c[2]) + float(c[3])) * 0.5)
	var c: Array = Stowage.LID[bin]
	return Vector3(0.82 * side, c[0], (float(c[1]) + float(c[2])) * 0.5)


## How far along the look a flat piece is met, square to one of the axes.
static func _plane(o: Vector3, d: Vector3, axis: int, at: float, lo: Vector3, hi: Vector3) -> float:
	if absf(d[axis]) < 1e-4: return INF
	var t := (at - o[axis]) / d[axis]
	if t <= 0.0: return INF
	var p := o + d * t
	for i in 3:
		if i != axis and (p[i] < lo[i] or p[i] > hi[i]): return INF
	return t


## The same for a round lying from `a` to `b`.
static func _rod(o: Vector3, d: Vector3, a: Vector3, b: Vector3, r: float) -> float:
	var p := Geometry3D.get_closest_points_between_segments(o, o + d * 3.0, a, b)
	return (p[0] - o).length() if p[0].distance_to(p[1]) < r else INF
