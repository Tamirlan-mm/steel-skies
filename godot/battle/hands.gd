class_name Hands extends RefCounted
## What the loader's hands can do where he looks: a dot in the middle of the picture finds
## the cover, the round or the breech, and the left button does it.

const REACH := 1.5
const KINDS := {"AP": "бронебойный", "HE": "осколочный", "APCR": "подкалиберный"}

var tank: Tank
var man: Loader
var what := ""             ## open, shut, take, back, load, unload, or nothing
var bin := ""
var cell: Stowage.Cell
var hint := ""


func _init(t: Tank) -> void:
	tank = t
	man = t.loader


## `eye` and `d` in the hull's own frame.
func look(eye: Vector3, d: Vector3) -> void:
	what = ""
	hint = ""
	bin = ""
	cell = null
	if not tank.vitals.staffed("loader") or not tank.alive(): return
	var best := REACH
	var r := man.racks
	# the breech
	var m := man.mouth(0.02)
	var t := (m - eye).dot(d)
	if t > 0.0 and t < REACH and (eye + d * t).distance_to(m) < 0.17:
		best = t - 0.1
		if man.hands != "" and man.chamber == "":
			what = "load"
			hint = "дослать %s" % KINDS[man.hands]
		elif man.chamber != "":
			what = "unload" if man.hands == "" else "none"
			hint = "Заряжен %s" % KINDS[man.chamber] + (". Кнопка — вынуть" if man.hands == "" else "")
		else:
			what = "none"
			hint = "Казённик пуст. Возьми снаряд из укладки"
	for b: String in Stowage.NAMES:
		if b == "floor" or Stowage.FAR.has(b): continue
		var o: Stowage.Bin = r.bins[b]
		var rack := Stowage.RACKS.has(b)
		if o.lid:
			# the cover where it stands now
			var hit := INF
			if rack:
				var c: Array = Stowage.COVER[b]
				if o.want < 0.5: hit = _plane(eye, d, 0, Stowage.COVER_X, Vector3(-9, c[0], c[2]), Vector3(9, float(c[0]) + float(c[1]) * 4.0, c[3]))
				else: hit = _plane(eye, d, 1, float(c[0]) + 0.03, Vector3(-0.985, -9, c[2]), Vector3(-0.845, 9, c[3]))
			else:
				var c: Array = Stowage.LID[b]
				if o.want < 0.5: hit = _plane(eye, d, 1, c[0], Vector3(Stowage.LID_X.x, -9, c[1]), Vector3(Stowage.LID_X.y, 9, c[2]))
				else: hit = _plane(eye, d, 0, Stowage.LID_X.x + 0.02, Vector3(-9, c[0], c[1]), Vector3(9, float(c[0]) + 0.16, c[2]))
			if hit < best:
				best = hit
				bin = b
				cell = null
				what = "open" if o.want < 0.5 else "shut"
				hint = ("открыть: %s, снарядов %d" if o.want < 0.5 else "закрыть: %s, снарядов %d") % [Stowage.NAMES[b], r.count(b)]
		if o.k < 0.6: continue
		for c: Stowage.Cell in r.cells:
			if c.bin != b or (c.kind == "") != (man.hands != "") or not r.loose(c): continue
			var hit := _rod(eye, d, c.at.origin, c.at.origin + c.at.basis.z * Loader.ROUND, 0.06)
			if hit < best:
				var place := c if man.hands == "" else r.room(b, man.hands)
				if place == null: continue
				best = hit
				bin = b
				cell = place
				what = "take" if man.hands == "" else "back"
				hint = ("взять %s" % KINDS[c.kind]) if man.hands == "" else "положить обратно"
	if what in ["open", "shut", "take", "back", "load"]: hint = "Левая кнопка — " + hint


func press() -> void:
	match what:
		"open", "shut":
			man.racks.open(bin, what == "open")
			man.did.emit(what, _middle())
		"take": man.take(cell)
		"back": man.put_back(cell)
		"load": man.load_gun()
		"unload": man.unload()


func _middle() -> Vector3:
	if Stowage.COVER.has(bin):
		var c: Array = Stowage.COVER[bin]
		return Vector3(Stowage.COVER_X, 1.5, (float(c[2]) + float(c[3])) * 0.5)
	var c: Array = Stowage.LID[bin]
	return Vector3(-0.82, c[0], (float(c[1]) + float(c[2])) * 0.5)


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
