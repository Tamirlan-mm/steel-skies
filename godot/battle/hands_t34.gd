class_name HandsT34 extends Hands
## The same for the loader of a T-34-85: the bustle behind him, the wall beside him, the
## boxes he stands on. What the gun hides from him he cannot get at either.

## the recoil guard with the breech between its plates, and the case catcher behind it: the
## model's own frame of the gun
const GUARD := AABB(Vector3(-0.276, 1.650, 0.360), Vector3(0.432, 0.550, 0.700))
const CATCHER := AABB(Vector3(-0.260, 1.724, -0.063), Vector3(0.404, 0.396, 0.423))


func look(eye: Vector3, d: Vector3) -> void:
	what = ""
	hint = ""
	bin = ""
	cell = null
	if not tank.vitals.staffed("loader") or not tank.alive(): return
	var me: LoaderT34 = man
	var r: StowageT34 = man.racks
	var best := _breech(eye, d)
	if what == "load" and me.spent < LoaderT34.CLEAR:
		what = "none"
		hint = "Гильза ещё в лотке"
	best = minf(best, _gun(me, eye, d))
	for b: String in StowageT34.BOX:
		var o: Stowage.Bin = r.bins[b]
		var hit := _flat(b, o.want >= 0.5, eye, d)
		if hit < best:
			best = hit
			bin = b
			cell = null
			var name_: String = StowageT34.TITLES[b]
			if o.want >= 0.5:
				what = "shut"
				hint = "закрыть: %s, снарядов %d" % [name_, r.count(b)]
			elif me.near_box(b):
				what = "open"
				hint = "открыть: %s, снарядов %d" % [name_, r.count(b)]
			else:
				what = "none"
				hint = "%s: отсюда не достать, поверни башню" % (name_.left(1).to_upper() + name_.substr(1))
	for c: Stowage.Cell in r.cells:
		if (c.kind == "") != (me.hands != "") or r.bins[c.bin].k < 0.6 or not r.loose(c) or not _lowest(r, c): continue
		var at := me.where(c)
		var hit := _rod(eye, d, at.origin, at * Vector3(0, 0, Loader.ROUND), 0.06)
		if hit >= best: continue
		best = hit
		bin = c.bin
		cell = c
		if not me.near(c):
			what = "none"
			hint = "Отсюда не достать, поверни башню"
		elif me.hands == "":
			what = "take"
			hint = "взять %s" % KINDS[c.kind]
		else:
			what = "back"
			hint = "положить обратно"
	if what in ["open", "shut", "take", "back", "load"]: hint = "Левая кнопка — " + hint


## An empty place is filled from the back, and from the bottom.
func _lowest(r: StowageT34, c: Stowage.Cell) -> bool:
	if c.kind != "": return true
	for o: Stowage.Cell in r.cells:
		if o.bin != c.bin or o.kind != "" or o == c: continue
		if c.bin == "bustle":
			if o.row == c.row and o.col > c.col and r.loose(o): return false
		elif StowageT34.BOX.has(c.bin) and o.row < c.row and r.loose(o): return false
	return true


## How far along the look the gun is met.
func _gun(me: LoaderT34, eye: Vector3, d: Vector3) -> float:
	var back := me.gun().affine_inverse()
	var o := back * eye
	var q := back.basis * d
	var near_ := INF
	for b: AABB in [GUARD, CATCHER]:
		if b.has_point(o): continue
		var p: Variant = b.intersects_ray(o, q)
		if p != null: near_ = minf(near_, (p as Vector3).distance_to(o))
	return near_


## The lid of a box: shut he stands on it, open it stands on its edge, and that of the third
## lies on the fourth. To shut an open one he may as well look at its rim.
func _flat(b: String, open: bool, eye: Vector3, d: Vector3) -> float:
	var q: Array = StowageT34.BOX[b]
	if not open: return _plane(eye, d, 1, StowageT34.TOP, Vector3(q[0], -9, q[2]), Vector3(q[1], 9, q[3]))
	var in_it := _plane(eye, d, 1, StowageT34.FLOOR_Y, Vector3(float(q[0]) - 0.1, -9, float(q[2]) - 0.1), Vector3(float(q[1]) + 0.1, 9, float(q[3]) + 0.1))
	if b == "f3":
		var f: Array = StowageT34.BOX.f4
		return minf(in_it, _plane(eye, d, 1, StowageT34.TOP + 0.036, Vector3(f[0], -9, f[2]), Vector3(f[1], 9, f[3])))
	if b == "side": return minf(in_it, _plane(eye, d, 0, q[1], Vector3(-9, StowageT34.RIM, q[2]), Vector3(9, 1.13, q[3])))
	return minf(in_it, _plane(eye, d, 2, q[2], Vector3(q[0], StowageT34.RIM, -9), Vector3(q[1], 1.07, 9)))


func _middle() -> Vector3:
	var q: Array = StowageT34.BOX[bin]
	return Vector3((float(q[0]) + float(q[1])) * 0.5, StowageT34.TOP, (float(q[2]) + float(q[3])) * 0.5)
