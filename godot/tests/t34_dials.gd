extends SceneTree
## The needles of the T-34-85 read as a man would read them: the way a needle has turned is taken
## from the corners it is drawn with, the scale from the workshop's own sheet
## (tools/t34/spec/inside.md), and what comes out is set against the tank. Then the hands: the
## gear lever against the manual's table, the pedals, the breech, the slide and the bow gun.
## godot --headless --path godot --fixed-fps 60 --script res://tests/t34_dials.gd
var bad := 0
var t: Tank
var v: T34View
var sheet := {}
var zero := {}

func _initialize() -> void:
	_run()
	await create_timer(150.0).timeout              # of the game's own time: something has broken off
	print("BAD: не дошло до конца")
	quit(1)


func row(what: String, shows: float, is_: float, within: float) -> void:
	var ok := absf(shows - is_) <= within
	if not ok: bad += 1
	print("ok   " if ok else "BAD  ", what, ": shows ", String.num(shows, 3), ", is ", String.num(is_, 3))


func scales() -> void:
	var text := FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../tools/t34/spec/inside.md"))
	var pair := RegEx.create_from_string("(-?[0-9]+): (-?[0-9.]+)")
	for line in text.split("\n"):
		if not line.begins_with("| needle_"): continue
		var cell := line.split("|")
		for name_ in cell[1].split(","):
			var s: Array = []
			for m in pair.search_all(cell[4]): s.append([float(m.get_string(1)), float(m.get_string(2))])
			if s.size() > 1:
				sheet[name_.strip_edges()] = s
				zero[name_.strip_edges()] = 0.0 if name_.contains("amp") else s[0][0]
	sheet.needle_water = sheet.needle_oiltemp      # its twin: the sheet says "the same"
	zero.needle_water = zero.needle_oiltemp


func at_scale(s: Array, x: float, from: int, to: int) -> float:
	for i in range(1, s.size()):
		if x <= s[i][from] or i == s.size() - 1: return remap(x, s[i - 1][from], s[i][from], s[i - 1][to], s[i][to])
	return NAN


## how far a part has turned about its hinge, by its own farthest corner
func turned(k: String) -> float:
	var o: MeshInstance3D = v.parts[k]
	var h: Array = v.meta.parts[k].hinge
	var p := Spec.v3(h[0])
	var a := Spec.v3(h[1]).normalized()
	var far := Vector3.ZERO
	for q: Vector3 in o.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		var d := (q - p).slide(a)
		if d.length() > far.length(): far = d
	var now := (o.transform * (p + far) - p).slide(a)
	return rad_to_deg(far.signed_angle_to(now, a))


func read(k: String) -> float:
	var a := turned(k)
	if a < -60.0: a += 360.0         # more than half a circle
	return at_scale(sheet[k], at_scale(sheet[k], zero[k], 0, 1) + a, 1, 0)


func wait(s: float) -> void:
	for i in int(s * 60.0): await process_frame


func _run() -> void:
	scales()
	await process_frame
	var land := Ground.flat(0.0)
	land.surface_name = "firm"
	t = Tank.new().setup("t34", land, 7)
	t.bound = 1e9
	root.add_child(t)
	v = T34View.new().setup(t)
	t.add_child(v)
	t.place(0, 0, 0)
	t.orders.hold_gun = true
	v.open_up(true)
	await wait(5.0)
	row("обороты, на месте", read("needle_revs"), t.revs, 25.0)
	row("масло, на месте", read("needle_oil"), t.gauges.oil, 0.2)
	row("вода", read("needle_water"), t.gauges.water, 1.5)
	row("масло, нагрев", read("needle_oiltemp"), t.gauges.oil_heat, 1.5)
	row("скорость, на месте", read("needle_speed"), 0.0, 0.5)
	row("воздух", read("needle_air"), 150.0, 2.0)
	row("вольты", read("needle_volt"), 24.0, 0.4)
	row("амперы", read("needle_amp"), -6.0, 1.0)
	row("часы, часовая", turned("clock_h") + 360.0, (15.0 + 40.0 / 60.0 - 12.0) * 30.0 + (0.0 if turned("clock_h") < 0.0 else 360.0), 0.6)
	# the gate, as the manual writes it: back/ahead, left/right, for every gear it goes through
	var gate := {1: "назад", 2: "влево назад", 3: "влево вперед", 4: "вправо назад", 5: "вправо вперед"}
	var seen := {}
	t.orders.throttle = 1.0
	for i in 60 * 45:
		await process_frame
		if t._shift > 0.0 or seen.has(t.gear) or i % 6 != 0: continue
		var knob := _knob()
		if knob.length() < 3.0: continue
		var want: String = gate.get(t.gear, "")
		var says := ("влево " if knob.y < -3.0 else "вправо " if knob.y > 3.0 else "") + ("назад" if knob.x > 3.0 else "вперед" if knob.x < -3.0 else "?")
		if says == want or t.gear not in gate:
			seen[t.gear] = says
			print("ok   передача ", t.gear, ": ", says)
		if seen.has(4) and absf(t.speed) * 3.6 > 25.0: break
	for g: int in [2, 3, 4]: if not seen.has(g):
		bad += 1
		print("BAD  передача ", g, " так и не встала как в руководстве")
	if absf(t.speed) * 3.6 < 15.0:
		bad += 1
		print("BAD  танк не разогнался, стоит у ", t.position)
	row("скорость, на ходу", read("needle_speed"), absf(t.speed) * 3.6, 2.0)
	row("обороты, на ходу", read("needle_revs"), t.revs, 120.0)
	row("вольты, на ходу", read("needle_volt"), 27.5, 0.4)
	print("газ ", String.num(turned("pedal_gas"), 1), "° при тяге ", String.num(t.effort, 2))
	await shot("drive", v.nodes.hull, Vector3(0.30, 1.40, 1.45), Vector3(0.42, 1.03, 2.05), 78.0)
	t.orders.steer = 1.0
	await wait(0.8)
	row("левый рычаг при повороте влево", turned("lever_l"), 38.0 * t.wheel, 4.0)
	row("правый рычаг при повороте влево", turned("lever_r"), 0.0, 0.5)
	t.orders.steer = 0.0
	t.orders.throttle = -1.0
	await wait(0.4)
	row("тормоз, пока катится вперёд", turned("pedal_brake"), 28.0, 0.5)
	for i in 60 * 20:
		await process_frame
		if t.gear == -1 and t._shift <= 0.0 and t.speed < -1.0: break
	await wait(0.5)
	print("ok   " if _knob().x < -10.0 and absf(_knob().y) < 1.0 else "BAD  ", "задний ход: рычаг вперёд, ", _knob())
	if _knob().x > -10.0: bad += 1
	t.orders.throttle = 0.0
	await wait(6.0)
	# the gun
	t.reload = 0.0
	var before := v.shot_age
	print("выстрел: ", t.try_fire(), " ", before > 1.0)
	var most := 0.0
	var wide := 0.0
	for i in 60 * 2:
		await process_frame
		most = maxf(most, -v.frames.recoil.position.z)
		wide = maxf(wide, -(v.parts.breech_wedge as Node3D).position.y)
	await shot("breech", v.nodes.gun, Vector3(-0.50, 2.42, -0.10), Vector3(0.02, 2.02, 0.72), 70.0)
	row("откат, м", most, 0.300, 0.004)
	row("указатель отката, мм", 240.0 - (v.parts.recoil_pointer as Node3D).position.z * 1000.0, most * 1000.0, 1.0)
	row("клин вниз, м", wide, 0.130, 0.001)
	while not t.chambered(): await process_frame
	await wait(0.6)
	row("клин закрыт, м", (v.parts.breech_wedge as Node3D).position.y, 0.0, 0.001)
	# the bow gun: inside and outside one and the same way, and that of the bullets
	t.orders.bow = true
	t.orders.bow_aim = t.to_global(Vector3(-0.516 + 12.0, 1.2 + 4.0, 100.0))
	await wait(1.5)
	var d := t.global_basis.inverse() * t.bow_dir(t.orders.bow_aim)
	for k: String in ["hull_mg", "mg_bow", "mag_bow"]:
		var z: Vector3 = (v.parts[k] as Node3D).basis.z
		row(k + ", мимо цели, градусов", rad_to_deg(z.angle_to(d)), 0.0, 0.4)
	t.orders.bow = false
	print("BAD: %d" % bad if bad else "все приборы Т-34 показывают верно")
	quit(1 if bad else 0)


func _knob() -> Vector2:
	var b: Basis = (v.parts.gear_lever as Node3D).basis
	var up := b.y
	return Vector2(-rad_to_deg(atan2(up.z, up.y)), -rad_to_deg(atan2(up.x, up.y)))


## With a folder named and a screen to draw on: what the men see of it.
func shot(what: String, on: Node3D, from: Vector3, to: Vector3, wide: float) -> void:
	var a := OS.get_cmdline_user_args()
	if a.is_empty() or DisplayServer.get_name() == "headless": return
	var c := Camera3D.new()
	c.near = 0.03
	c.fov = wide
	root.add_child(c)
	c.global_position = on.global_transform * from
	c.look_at(on.global_transform * to, on.global_basis.y)
	c.make_current()
	v.light_inside(0.9, 0.0, 0.0)
	for i in 3:
		await process_frame
		c.global_position = on.global_transform * from
		c.look_at(on.global_transform * to, on.global_basis.y)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/t34_%s.png" % [a[0], what])
	c.queue_free()
