extends SceneTree
## The tank against documents, not against the old game. Where it can, the yardstick is
## another paper than the one the simulation runs on: the gear speeds in data/real.json are
## the published table, here they are worked out again from the teeth of the gearwheels.
## godot --headless --path godot --fixed-fps 120 --script res://tests/trials.gd -- [tiger|t34] [part]

const DT := 1.0 / 120.0
## Tiger: teeth of the Olvar gearbox and which clutches are in, drive from the sprocket
const F1 := (80.0 / 36.0) / (41.0 / 40.0)
const F2 := 41.0 / 40.0 * 48.0 / 33.0
const F3 := 51.0 / 15.0 * 48.0 / 33.0
const IN := [[1, 1, 1], [1, 0, 1], [1, 1, 0], [1, 0, 0], [0, 1, 1], [0, 0, 1], [0, 1, 0], [0, 0, 0]]
const TOP_RATIO := 0.98
const FINAL := 10.55
const TURN := 2.6            ## m of track to a turn of the sprocket: 20 links of 130 mm
var tried := 0
var bad := 0


func _initialize() -> void: _all()


func _all() -> void:
	var a := OS.get_cmdline_user_args()
	var ids := [a[0]] if a.size() > 0 else ["tiger", "t34"]
	var part := a[1] if a.size() > 1 else ""
	for id: String in ids:
		print("== %s ==" % id)
		if part in ["", "gears"]: await _gears(id)
		if part in ["", "road"]: await _road(id)
		if part in ["", "turn"]: await _turn(id)
		if part in ["", "hill"]: await _hill(id)
		if part in ["", "gun"]: await _gun(id)
	print("мимо допуска: %d из %d" % [bad, tried])
	quit(1 if bad else 0)


func _gears(id: String) -> void:
	var list: Array = Spec.of(id).gears.forward
	for i in range(1, list.size() + 1):
		var want: float
		var at: float
		if id == "tiger":
			var c: Array = IN[i - 1]
			var ratio := TOP_RATIO * (F1 if c[2] else 1.0) * (F2 if c[1] else 1.0) * (F3 if c[0] else 1.0)
			at = 2400.0
			want = at / (ratio * FINAL) * TURN * 60.0 / 1000.0
		else:
			at = 1500.0
			want = [6.65, 14.25, 20.0, 30.5, 48.3][i - 1] * at / 1700.0
		var t := await make(id, -0.02)
		t.orders.gear = i
		t.orders.throttle = 1.0
		var s := 0.0
		while s < 45.0 and (t.gear != i or t.revs < at):
			await physics_frame
			s += DT
		await hold(90)
		cmp("%d-я передача, км/ч при %d об/мин" % [i, at], t.speed * 3.6 * at / t.revs, want, want * 0.03 + 0.05)
		t.free()


func _road(id: String) -> void:
	for road: Array in [["firm", 120.0, "шоссе"], ["meadow", 40.0, "поле"]]:
		var t := await make(id, 0.0, road[0])
		t.orders.throttle = 1.0
		var rows: PackedStringArray = []
		var half := -1.0
		for i in range(1, int(road[1] / DT) + 1):
			await physics_frame
			if half < 0.0 and t.speed * 3.6 >= 20.0: half = i * DT
			if i % (600 if road[0] == "meadow" else 1800) == 0: rows.append("%d с: %.0f км/ч, %d-я, %d об" % [i * DT, t.speed * 3.6, t.gear, t.revs])
		print("    " + road[2] + "  " + "   ".join(rows))
		print("    до 20 км/ч за %.1f с" % half)
		if road[0] == "firm": cmp("наибольшая по дороге, км/ч", t.speed * 3.6, 45.4 if id == "tiger" else 55.0, 2.5)
		else: ok("по полю %.0f км/ч: больше средней по документам (%s) и меньше дорожной" % [t.speed * 3.6, "15-20" if id == "tiger" else "25"], t.speed * 3.6 > 20.0 and t.speed * 3.6 < 38.0)
		t.orders.throttle = 0.0
		var d := 0.0
		while t.speed > 0.05 and d < 500.0:
			await physics_frame
			d += t.speed * DT
		print("    накатом до остановки %.0f м" % d)
		t.free()


func _turn(id: String) -> void:
	var t := await make(id)
	t.orders.steer = 1.0
	await hold(int(4.0 / DT))
	var w := await turned(t, 6.0) / 6.0
	print("    на месте %.1f °/с, круг за %.0f с, %d об/мин, скорость %.2f м/с" % [w, 360.0 / w, t.revs, t.speed])
	if id == "t34": cmp("вокруг одной гусеницы, радиус, м (половина колеи 2,45)", absf(t.speed) / deg_to_rad(w), 1.225, 0.15)
	t.free()
	if id != "tiger": return
	for q: Array in [[1, 1.0, 3.44, 0.35], [8, 0.42, 165.0, 9.0]]:
		var c := await make(id, 0.0, "firm")
		if q[0] == 1: c.orders.gear = 1
		c.orders.throttle = 1.0
		await hold(int((8.0 if q[0] == 1 else 75.0) / DT))
		c.orders.steer = q[1]
		await hold(int(3.0 / DT))
		var v0: float = c.speed
		var k := deg_to_rad(await turned(c, 5.0) / 5.0)
		print("    руль %.2f, поворот %.4f рад/с, %d об/мин" % [c.wheel, k, c.revs])
		cmp("%d-я передача, радиус поворота, м" % q[0], (v0 + c.speed) * 0.5 / k, q[2], q[3])
		c.free()


func _hill(id: String) -> void:
	var most: float = {"tiger": 35.0, "t34": 30.0}[id]
	for deg: float in [5.0, 10.0, 20.0, most, most + 12.0]:
		var c := await make(id, deg_to_rad(deg), "firm")
		c.orders.throttle = 1.0
		await hold(int((25.0 if deg <= most else 5.0) / DT))
		if c.speed < -1.0: print("    сползает: опора %.2f, тангаж %.1f°, наклон %.2f" % [c.bearing, rad_to_deg(c.rotation.x), c.slope])
		if deg == most: ok("берёт подъём %d° (наибольший по документам): %.1f км/ч на %d-й" % [deg, c.speed * 3.6, c.gear], c.speed > 0.3)
		elif deg > most: ok("подъём %d° уже не берёт: %.1f м за 5 с" % [deg, c.position.z], c.position.z < 1.0)
		else: print("    подъём %d°: %.1f км/ч на %d-й, %d об/мин" % [deg, c.speed * 3.6, c.gear, c.revs])
		c.free()


func _gun(id: String) -> void:
	for q: Array in ([[2000.0, 19.0, 1.5], [1500.0, 25.0, 3.0], [700.0, 57.0, 5.0]] if id == "tiger" else [[600.0, 13.3, 1.6]]):
		var t := await make(id)
		t.spec = t.spec.duplicate(true)
		t.spec.engine.idle = q[0]
		t.spec.engine.calm = q[0]
		t.revs = q[0]
		await hold(120)
		var s := 0.0
		var sum := 0.0
		var was := t.turret_yaw
		while sum < TAU and s < 90.0:
			t.orders.by_hand = true
			t.orders.lay = Vector2(wrapf(t.turret_yaw + 1.0, -PI, PI), 0.0)
			await physics_frame
			sum += wrapf(t.turret_yaw - was, -PI, PI)
			was = t.turret_yaw
			s += DT
		cmp("полный оборот башни при %d об/мин, с" % q[0], s, q[1], q[2])
		t.free()
	var t := await make(id)
	t.vitals.break_module("engine")
	t.orders.by_hand = true
	t.orders.lay = Vector2(1.0, 0.0)
	await hold(int(4.0 / DT))
	var y := t.turret_yaw
	await hold(int(10.0 / DT))
	print("    мотор стоит, маховиком %.2f °/с" % (rad_to_deg(t.turret_yaw - y) / 10.0))
	# loading, and the target of the British trial: 41 by 46 cm at 1100 m
	var lo := INF
	var hi := 0.0
	for i in 400:
		t.turret_yaw = i * 0.05
		t.fired_n = 0 if i % 2 else 40
		var s := t._load_seconds()
		lo = minf(lo, s)
		hi = maxf(hi, s)
	if id == "tiger":
		cmp("заряжание, самое быстрое, с", lo, 6.0, 0.5)
		cmp("заряжание, самое долгое, с", hi, 16.0, 0.6)
		var in_ := 0
		for i in 20000:
			var d := Tank.scatter(t.rng, Vector3(0, 0, 1), t.spec.dispersion) * 1100.0
			if absf(d.x) < 0.205 and absf(d.y) < 0.23: in_ += 1
		var p := in_ / 20000.0
		print("    в щит 41 на 46 см с 1100 м: %.0f %%, пять подряд %.0f %%" % [p * 100.0, pow(p, 5.0) * 100.0])
		ok("пять подряд в этот щит возможны (вышло у англичан)", pow(p, 5.0) > 0.2)
	else: print("    заряжание %.1f…%.1f с" % [lo, hi])
	t.free()


func make(id: String, climb := 0.0, land := "firm") -> Tank:
	var g := Ground.flat(climb)
	g.surface_name = land
	var t := Tank.new().setup(id, g, 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.orders.hold_gun = true
	await hold(120)
	return t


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


func ok(name: String, good: bool) -> void:
	tried += 1
	if not good: bad += 1
	print("%s %s" % ["  ок  " if good else " МИМО ", name])


func cmp(name: String, got: float, wanted: float, band: float) -> void:
	tried += 1
	var good := absf(got - wanted) <= band
	if not good: bad += 1
	print("%s %-62s %7.2f   документ %7.2f   допуск %.2f" % ["  ок  " if good else " МИМО ", name, got, wanted, band])
