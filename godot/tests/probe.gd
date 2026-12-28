extends SceneTree
## A look inside the sums while the tank drives: what the kinematic law wants and what
## the body does.

const DT := 1.0 / 120.0


func _initialize() -> void:
	_go()


func _go() -> void:
	print("-- tiger, 15 deg climb --")
	var t := await make("tiger", deg_to_rad(15.0))
	t.orders.throttle = 1.0
	for i in range(1, int(8.0 / DT) + 1):
		await physics_frame
		if i % 120 == 0:
			print("%4.1f s  v=%6.3f  slope=%.3f  bearing=%.3f  stalled=%s  gear=%d  y=%.3f  pitch=%+.2f  up=%.3f" % [
				i * DT, t.speed, t.slope, t.bearing, t.stalled, t.gear, t.position.y - t.ground.height(t.position.x, t.position.z), rad_to_deg(t.rotation.x), t.basis.z.y])
	t.free()

	print("-- t34, braking from top --")
	var c := await make("t34")
	c.orders.throttle = 1.0
	await hold(int(25.0 / DT))
	print("   at speed %.2f, bearing %.3f" % [c.speed, c.bearing])
	c.orders.throttle = -1.0
	var d := 0.0
	var s := 0.0
	while c.speed > 0.05 and s < 20.0:
		await physics_frame
		d += maxf(0.0, c.speed) * DT
		s += DT
		if int(s / DT) % 30 == 0:
			print("   %4.2f s  v=%6.3f  d=%6.2f  bearing=%.3f  gear=%d  pitch=%+.2f  accel=%+.2f" % [s, c.speed, d, c.bearing, c.gear, rad_to_deg(c.rotation.x), c.accel_now])
	print("   stopped in %.2f s, %.2f m" % [s, d])
	c.free()
	quit()


func make(id: String, climb := 0.0) -> Tank:
	var t := Tank.new().setup(id, Ground.flat(climb), 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.orders.hold_gun = true
	await hold(120)
	return t


func hold(steps: int) -> void:
	for i in steps: await physics_frame
