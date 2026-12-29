extends SceneTree
## Reads the instruments of the Tiger as a man would: the angle of the pointer is taken from
## the corners it is drawn with, the scale from the sheet the panel was built by
## (tools/tiger131/full/front_in.py), and what comes out is set against the tank itself.
## godot --headless --path godot --fixed-fps 60 --script res://tests/dials.gd
var bad := 0
var rows: Array = []
var t: Tank
var v: TigerView
var d: Dials
var sheet := {}

func _initialize() -> void: _run()


func row(name_: String, shows: float, is_: float, unit: String, within: float, digits := 1) -> void:
	var ok := absf(shows - is_) <= within
	if not ok: bad += 1
	rows.append("| %s | %s %s | %s %s | %s |%s" % [name_, String.num(shows, digits), unit, String.num(is_, digits), unit, String.num(absf(shows - is_), digits + 1), "" if ok else "  <-- BAD, may be %s" % within])
	print(Time.get_ticks_msec() / 1000, " s ", "ok   " if ok else "BAD  ", name_, ": shows ", String.num(shows, 3), ", is ", String.num(is_, 3), " ", unit)


## the angle of the farthest corner of a pointer from its spindle, clockwise from the top
func hand(k: String) -> float:
	var o: MeshInstance3D = d._hands[k]
	var at: Transform3D = (v.nodes.hull as Node3D).global_transform * d._stand(d.plan[k])
	var far := Vector3.ZERO
	for p: Vector3 in o.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		var q := at.affine_inverse() * (o.global_transform * p)
		if Vector2(q.x, q.y).length() > Vector2(far.x, far.y).length(): far = q
	return rad_to_deg(atan2(far.x, far.y))


## the value at an angle of the sheet's own scale
func read(k: String) -> float:
	var a := hand(k)
	var s: Array = sheet[k]
	while a < s[0][1] - 20.0: a += 360.0
	while a > s[-1][1] + 20.0: a -= 360.0
	for i in range(1, s.size()):
		if a <= s[i][1] or i == s.size() - 1: return remap(a, s[i - 1][1], s[i][1], s[i - 1][0], s[i][0])
	return NAN


func scales() -> void:
	var text := FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../tools/tiger131/full/front_in.py"))
	var find := {"rev": "u,v=128,78", "speed": "u,v=238,31.5", "water": "u,v=314,20", "oil": "u,v=237.5,125.5"}
	var pair := RegEx.create_from_string("\\('?([0-9]+)'?,(-?[0-9]+)\\)")
	for k: String in find:
		var from := text.find(find[k])
		assert(from >= 0)
		var line := text.find("for s,", from)
		var s: Array = []
		var last := -INF
		for m in pair.search_all(text.substr(line, text.find(")):", line) + 2 - line)):
			var a := float(m.get_string(2))
			while a < last: a += 360.0
			last = a
			s.append([float(m.get_string(1)) * (10.0 if k == "water" else 1.0), a])
		if k == "water":
			# this one is written as a sum: from so many degrees, so many a figure
			var q := RegEx.create_from_string("at\\(u,v,(-?[0-9]+)\\+([0-9]+)\\*i").search(text, from)
			s = []
			for i in 4: s.append([40.0 * i, float(q.get_string(1)) + float(q.get_string(2)) * i])
		if k == "rev": s.push_front([0.0, 5.0])
		sheet[k] = s
		print(k, " ", s)


func wait(s: float) -> void:
	for i in int(s * 60.0): await process_frame


func settle(k: String, tries := 20) -> void:
	for i in tries * 6:
		if absf(d.speeds[k]) < 0.4 and absf(d.shown[k] - Dials.angle(d.plan[k].scale, d.told(k))) < 0.4: return
		await process_frame


## the corners of a moved piece of the model, in the frame of its set
func moved(part: String, table: String, id: int) -> PackedVector3Array:
	var o: MeshInstance3D = v.parts[part]
	var raw := FileAccess.get_file_as_bytes("res://assets/extra/%s.bin" % table)
	var ids := raw.slice(4).decompress(raw.decode_u32(0), FileAccess.COMPRESSION_ZSTD)
	var by: Projection = ((o.material_override as ShaderMaterial).get_shader_parameter("lid_move") as Array)[id - 1]
	var out := PackedVector3Array()
	var at: PackedVector3Array = o.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for i in at.size():
		if ids[i] == id:
			var q := by * Vector4(at[i].x, at[i].y, at[i].z, 1.0)
			out.append(Vector3(q.x, q.y, q.z) / q.w)
	return out


func clock() -> float:
	var at: Transform3D = d._stand(d.plan.clock).affine_inverse()
	var far := Vector3.ZERO
	var tip := Vector3.ZERO
	var all := moved("turret_in", "seat", 2)
	for p in all:
		var q := at * p
		if Vector2(q.x, q.y).length() > Vector2(tip.x, tip.y).length(): tip = q
	for p in all:                # its end is cut square: the middle of its corners
		var q := at * p
		if q.distance_to(tip) < 0.0035: far += q
	return fposmod(rad_to_deg(atan2(far.x, far.y)) / 30.0, 12.0)


func near(a: float, b: float, round_: float) -> float:      # the same place on a circle, next to b
	return b + wrapf(a - b, -round_ * 0.5, round_ * 0.5)


func counter(which: int) -> float:
	var n := 0.0
	for q: Array in d._drums:
		if q[2] != which: continue
		var s: Vector4 = (q[0] as MeshInstance3D).get_instance_shader_parameter("state")
		n += floorf(s.x + (0.0 if q[3] else 0.001)) * float(q[1]) if not q[3] else s.x * float(q[1])
	return n


func _run() -> void:
	scales()
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.quality = 0
	m.menu.tank = "tiger"
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	b.manned = false
	t = b.own
	v = b.own_view
	d = v.dials
	if d == null:
		print("BAD: no instruments")
		quit(1)
		return
	b.player.take(Player.Seat.DRIVER)
	var sp := b._clear_spot(Vector2(-60, -20))
	t.place(sp.x, sp.y, 0.6)
	t.orders.hold_gun = true
	await wait(4.0)
	print("inside drawn: ", v.within)
	if not v.within: bad += 1
	var start := counter(0)
	var on0 := t.gauges.way
	for k: String in ["rev", "oil", "water", "speed"]: await settle(k)
	row("Обороты, на месте", read("rev"), t.revs, "об/мин", 30.0, 0)
	row("Масло, на месте", read("oil"), t.gauges.oil, "кг/см²", 0.12, 2)
	row("Вода, на месте", read("water"), t.gauges.water, "°C", 1.5)
	row("Скорость, на месте", read("speed"), absf(t.speed) * 3.6, "км/ч", 0.5)
	# on the way: the pointer is behind the tank by what its spring allows
	var was := t.global_position
	var ran := 0.0
	var worst := {"rev": 0.0, "speed": 0.0}
	t.orders.throttle = 1.0
	for i in 60 * 24:
		await process_frame
		ran += (t.global_position - was).length()
		was = t.global_position
		if i > 120:
			worst.rev = maxf(worst.rev, absf(read("rev") - t.revs))
			worst.speed = maxf(worst.speed, absf(read("speed") - absf(t.speed) * 3.6))
	print("the most the pointers were behind on the way: ", worst)
	await settle("speed")
	row("Скорость, полный ход", read("speed"), Vector2(t.linear_velocity.x, t.linear_velocity.z).length() * 3.6, "км/ч", 1.2)
	row("Обороты, полный ход", read("rev"), t.revs, "об/мин", 90.0, 0)
	row("Масло, полный ход", read("oil"), t.gauges.oil, "кг/см²", 0.2, 2)
	row("Счётчик пути, проехал", counter(0) - start, ran, "м", 110.0, 0)
	row("Счётчик пути, стоит на", counter(0) / 1000.0, t.gauges.way / 1000.0, "км", 0.11, 1)
	row("Счётчик за день", counter(1) / 1000.0, t.gauges.trip / 1000.0, "км", 0.02, 1)
	var g: Vector4 = d._gyro.get_instance_shader_parameter("state")
	var ahead := t.global_basis.z
	var h := fposmod(rad_to_deg(atan2(-ahead.x, ahead.z)) / 30.0, 12.0)
	row("Курс, жёлтая шкала", near(g.y, h, 12.0), h, "ч", 0.03, 2)
	t.orders.throttle = 0.0
	t.orders.steer = 1.0
	await wait(5.0)
	t.orders.steer = 0.0
	await wait(3.0)
	g = d._gyro.get_instance_shader_parameter("state")
	ahead = t.global_basis.z
	h = fposmod(rad_to_deg(atan2(-ahead.x, ahead.z)) / 30.0, 12.0)
	row("Курс, после поворота", near(g.y, h, 12.0), h, "ч", 0.03, 2)
	# the turret: the clock beside the gunner and the commander's ring
	for turn: float in [0.0, -1.1, 2.4]:
		t.turret_yaw = turn
		t.orders.hold_gun = true
		await wait(0.3)
		var f: Vector3 = t.global_basis.inverse() * (v.frames.turret as Node3D).global_basis.z
		var hours := fposmod(rad_to_deg(atan2(-f.x, f.z)) / 30.0, 12.0)
		row("Часы у наводчика, башня на %d°" % roundi(rad_to_deg(-turn)), near(clock(), hours, 12.0), hours, "ч", 0.02, 2)
		# the commander reads the hour under the pointer in front of him, and that is one of the turret's
		var z: Vector3 = (v.frames.turret as Node3D).global_basis.inverse() * d._ring.global_basis.z       # where the twelve is
		row("Кольцо командира, башня на %d°" % roundi(rad_to_deg(-turn)), near(fposmod(rad_to_deg(atan2(z.x, z.z)) / 30.0, 12.0), hours, 12.0), hours, "ч", 0.02, 2)
		var best := INF
		var marks := moved("turret_in", "seat", 3)
		var c := Spec.v3(d.plan.ring.at)
		for p in marks:
			if absf(p.y - 2.5897) < 0.0015: best = minf(best, absf(wrapf(atan2(p.x - c.x, p.z - c.z) - atan2(z.x, z.z), -PI, PI)))
		if best > 0.02:
			bad += 1
			print("BAD  the model's own mark is off the painted twelve by ", rad_to_deg(best))
	t.turret_yaw = 0.0
	# the shot: the slide shows how far the gun came
	while t.reload > 0.0 or not t.chambered(): await process_frame
	t.orders.fire = true
	await wait(0.1)
	t.orders.fire = false
	await wait(0.6)
	var zs := 0.0
	var sl := moved("gun_in", "slide", 1)
	for p in sl: zs += p.z / sl.size()
	row("Откат орудия", remap(zs, -0.129, -0.279, 500.0, 650.0), TigerView.TRAVEL * 1000.0, "мм", 4.0, 0)
	await wait(20.0)
	row("Ползунок отката, снова заряжено", d.slide * 1000.0, 500.0, "мм", 1.0, 0)
	# the belts: as many rounds drawn in as were fired
	var ammo := t.mg_ammo
	t.orders.coax = true
	await wait(3.0)
	t.orders.coax = false
	await wait(0.5)
	row("Лента у пушки, вошло", (d._belts.coax as Dials.Belt).gone, float(ammo - t.mg_ammo), "патр.", 0.01, 0)
	ammo = t.mg_ammo
	t.orders.bow_aim = t.transform * Vector3(-0.6, 1.4, 100.0)
	t.orders.bow = true
	await wait(3.0)
	t.orders.bow = false
	await wait(0.5)
	row("Лента у радиста, вошло", (d._belts.bow as Dials.Belt).gone, float(ammo - t.mg_ammo), "патр.", 0.01, 0)
	# where the water and the oil settle
	t.set_physics_process(false)
	for q: Array in [["холостой ход", 0.05, 700.0], ["марш", 0.45, 2300.0], ["полная мощность", 1.0, 3000.0]]:
		t.effort = q[1]
		t.revs = q[2]
		var line := ""
		for i in 1800:
			t.gauges.step(t, 1.0)
			if i in [59, 299, 1799]: line += "  %d мин: вода %.0f°, масло %.1f" % [(i + 1) / 60, t.gauges.water, t.gauges.oil]
		print(q[0], line)
	for u: String in ["radiator_l", "radiator_r", "fan_l", "fan_r"]: t.vitals.works.smash(u)
	t.vitals.works.reckon()
	t.vitals.works.water = 0.2
	for i in 120: t.gauges.step(t, 1.0)
	print("радиатор пробит, полная мощность, 2 мин: вода ", snappedf(t.gauges.water, 1.0))
	print("\n| Прибор | Показывает | В расчёте | Разница |\n|---|---|---|---|")
	for r: String in rows: print(r)
	print("all good" if bad == 0 else "BAD: %d" % bad)
	quit(1 if bad else 0)
