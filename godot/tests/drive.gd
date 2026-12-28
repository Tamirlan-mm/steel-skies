extends SceneTree
## The new tank against the numbers the old game gave (tools/reference/old_game.json).
## godot --headless --path godot --fixed-fps 120 --script res://tests/drive.gd

const DT := 1.0 / 120.0
var want: Dictionary
var tried := 0
var bad := 0


func _initialize() -> void:
	want = JSON.parse_string(FileAccess.get_file_as_string("res://tests/old_game.json"))
	_all()


func _all() -> void:
	for id: String in ["tiger", "t34"]:
		var w: Dictionary = want.tanks[id].drive
		print("== %s ==" % id)
		var t := await make(id)
		t.orders.throttle = 1.0
		var dist := 0.0
		var half := -1.0
		var ninety := -1.0
		var rows: Array = []
		for i in range(1, int(40.0 / DT) + 1):
			await physics_frame
			dist += t.speed * DT
			var s := i * DT
			if half < 0.0 and t.speed >= w.top * 0.5: half = s
			if ninety < 0.0 and t.speed >= w.top * 0.9: ninety = s
			if i % 60 == 0 and s <= 5.01: rows.append("%.1f s  %.2f m/s  %.1f m  передача %d  обороты %.2f  тангаж %+.2f°" % [s, t.speed, dist, t.gear, t.rpm, rad_to_deg(t.rotation.x)])
		cmp("наибольшая скорость, м/с", t.speed, w.top, 0.3)
		cmp("полскорости, с", half, w.toHalf[0], 0.6)
		cmp("90 % скорости, с", ninety, w.to90[0], 1.2)
		for r: String in rows: print("    " + r)
		t.free()

		for pair: Array in [[0.0, w.coast, "накатом"], [-1.0, w.brake, "на тормозах"]]:
			var c := await make(id)
			c.orders.throttle = 1.0
			await hold(int(25.0 / DT))
			c.orders.throttle = pair[0]
			var d := 0.0
			var s := 0.0
			while c.speed > 0.05 and s < 20.0:
				await physics_frame
				d += maxf(0.0, c.speed) * DT
				s += DT
			cmp("остановка %s, м" % pair[2], d, pair[1].m, 2.5)
			c.free()

		var p := await make(id)
		p.orders.steer = 1.0
		cmp("разворот на месте, °/с", await turned(p, 5.0) / 5.0, w.pivotDegPerS, 6.0)
		p.free()

		var q := await make(id)
		q.orders.throttle = 1.0
		await hold(int(14.0 / DT))
		q.orders.steer = 1.0
		await hold(int(6.0 / DT))
		var v0: float = q.speed
		cmp("полный руль на ходу, °/с", await turned(q, 5.0) / 5.0, w.turnAtSpeed.degPerS, 9.0)
		cmp("скорость в этом вираже, м/с", (v0 + q.speed) * 0.5, w.turnAtSpeed.speed, 1.5)
		q.free()

		var r := await make(id)
		r.orders.throttle = -1.0
		await hold(int(25.0 / DT))
		cmp("задний ход, м/с", -r.speed, w.reverse, 0.5)
		r.free()

		for row: Array in w.climb:
			if row[0] > 15: continue
			var c := await make(id, deg_to_rad(row[0]))
			c.orders.throttle = 1.0
			await hold(int(30.0 / DT))
			cmp("подъём %d°, м/с" % row[0], c.speed, row[1], 1.2)
			c.free()
	print("мимо допуска: %d из %d" % [bad, tried])
	quit(1 if bad else 0)


func make(id: String, climb := 0.0) -> Tank:
	var t := Tank.new().setup(id, Ground.flat(climb), 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.orders.hold_gun = true
	await hold(120)     # let the springs settle before anything is asked
	return t


## Degrees the hull turns through over `secs`, counted as it goes so a turn past half
## a circle still reads as one turn.
func turned(t: Tank, secs: float) -> float:
	var was := t.heading()
	var sum := 0.0
	for i in int(secs / DT):
		await physics_frame
		sum += wrapf(t.heading() - was, -PI, PI)
		was = t.heading()
	return rad_to_deg(sum)


func hold(steps: int) -> void:
	for i in steps: await physics_frame


func cmp(name: String, got: float, wanted: float, band: float) -> void:
	tried += 1
	var ok := absf(got - wanted) <= band
	if not ok: bad += 1
	print("%s %-30s %8.3f   старое %8.3f   допуск %.2f" % ["  ок  " if ok else " МИМО ", name, got, wanted, band])
