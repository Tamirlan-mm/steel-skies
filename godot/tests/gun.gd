extends SceneTree
## The gun against the old game's numbers where they still hold: the recoil, the rock of the
## hull and where the round falls over range. Laying, scatter and loading are in trials.gd.
## godot --headless --path godot --fixed-fps 120 --script res://tests/gun.gd

const DT := 1.0 / 120.0
var want: Dictionary
var tried := 0
var bad := 0


func _initialize() -> void:
	want = JSON.parse_string(FileAccess.get_file_as_string("res://tests/old_game.json"))
	_all()


func _all() -> void:
	for id: String in ["tiger", "t34"]:
		var w: Dictionary = want.tanks[id].gun
		print("== %s ==" % id)
		var t := await make(id)

		t.orders.hold_gun = false
		# firing: how far the gun goes back, how long it takes to come home, and how
		# much the hull rocks on its springs
		t.orders.aim = Vector3(0, 2, 900)
		await hold(int(3.0 / DT))
		var pitch0 := t.rotation.x
		t.reload = 0.0
		t.orders.fire = true
		await physics_frame
		t.orders.fire = false
		var stroke := 0.0
		var rock := 0.0
		var home := 0.0
		var s := 0.0
		while s < 4.0:
			await physics_frame
			s += DT
			stroke = maxf(stroke, absf(t.recoil_z))
			rock = minf(rock, t.rotation.x - pitch0)      # the nose goes up: the old game took the lowest
			if absf(t.recoil_z) > 0.01: home = s           # the last moment the gun is still out of battery
		cmp("откат ствола, м, по документам", stroke, {"tiger": 0.53, "t34": 0.30}[id], 0.03)
		cmp("возврат ствола, с", home, w.recoilHome, 0.3)       # the T-34 has twice as far to come home now
		cmp("качок корпуса, °", rad_to_deg(rock), w.rockDeg, 0.9)

		t.free()

		# where the round falls: fired flat, how far it has dropped at each range
		for shell: String in want.tanks[id].shells:
			var path: Dictionary = want.tanks[id].shells[shell].path
			var worst := 0.0
			var at := 0.0
			for row: Array in path.rows:
				var drop := _drop(id, shell, row[0])
				if absf(drop - row[2]) > worst:
					worst = absf(drop - row[2])
					at = row[0]
			cmp("падение %s, худшее из 20 дистанций, м" % shell, worst, 0.0, maxf(0.12, 0.02 * float(path.rows[-1][2])))
			print("      (хуже всего на %d м)" % at)
	print("мимо допуска: %d из %d" % [bad, tried])
	quit(1 if bad else 0)


## How far a round fired level has fallen by the time it has gone `range` downrange.
func _drop(id: String, shell: String, range: float) -> float:
	var sh: Dictionary = Spec.of(id).shells[shell]
	var s := Shells.new()
	s.ground = Ground.flat(0.0)
	var r := s.fire({"pos": Vector3(0, 1000, 0), "dir": Vector3(0, 0, 1), "shell": sh, "type": shell, "shooter": null})
	var last: Vector3 = r.pos
	while r.pos.z < range and r.pos.y > 100.0:
		last = r.pos
		s.step(DT)
	var f: float = 0.0 if is_equal_approx(r.pos.z, last.z) else (range - last.z) / (r.pos.z - last.z)
	return 1000.0 - lerpf(last.y, r.pos.y, f)


func make(id: String) -> Tank:
	var t := Tank.new().setup(id, Ground.flat(0.0), 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.orders.hold_gun = true
	await hold(120)
	return t


func hold(steps: int) -> void:
	for i in steps: await physics_frame


func cmp(name: String, got: float, wanted: float, band: float) -> void:
	tried += 1
	var ok := absf(got - wanted) <= band
	if not ok: bad += 1
	print("%s %-38s %8.3f   старое %8.3f   допуск %.2f" % ["  ок  " if ok else " МИМО ", name, got, wanted, band])
