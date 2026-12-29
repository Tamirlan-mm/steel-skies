extends SceneTree
## The feet of the Tiger's driver: each pedal goes down with what the tank does and comes up again.
## godot --headless --path godot --fixed-fps 120 --script res://tests/tiger_driver.gd
var bad := 0
var n := 0
var v: TigerView


func _initialize() -> void: _run()


func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	print("%s %s" % ["  ok   " if yes else " WRONG ", what])


func most(s: float) -> Dictionary:
	var top := {}
	var was: Dictionary = v.driver.at.duplicate()
	var jump := 0.0
	for i in int(s * 120.0):
		await process_frame
		for k: String in v.driver.at:
			top[k] = maxf(top.get(k, 0.0), absf(v.driver.at[k]))
			if k != "way": jump = maxf(jump, absf(v.driver.at[k] - was[k]))
		was = v.driver.at.duplicate()
	top.jump = jump
	return top


## where the middle of a moved piece is
func middle(id: int) -> Vector3:
	var o: MeshInstance3D = v.parts.front_in
	var raw := FileAccess.get_file_as_bytes("res://assets/extra/given.bin")
	var ids := raw.slice(4).decompress(raw.decode_u32(0), FileAccess.COMPRESSION_ZSTD)
	var by: Projection = ((o.material_override as ShaderMaterial).get_shader_parameter("lid_move") as Array)[id - 1]
	var sum := Vector3.ZERO
	var many := 0
	var all: PackedVector3Array = o.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for i in all.size():
		if ids[i] != id: continue
		var q := by * Vector4(all[i].x, all[i].y, all[i].z, 1.0)
		sum += Vector3(q.x, q.y, q.z) / q.w
		many += 1
	return sum / maxi(1, many)


func _run() -> void:
	await process_frame
	var t := Tank.new().setup("tiger", Ground.flat(0.0), 7)
	t.bound = 1e9
	root.add_child(t)
	t.place(0, 0, 0)
	t.orders.hold_gun = true
	v = TigerView.new().setup(t)
	t.add_child(v)
	v.set_inside(true)
	var m: Dictionary = await most(1.5)
	ok("standing: no foot on anything", m.clutch < 0.1 and m.brake < 0.1 and m.gas < 0.1)
	var rest := [middle(3), middle(4), middle(5), middle(9)]
	t.orders.throttle = 1.0
	m = await most(1.5)
	ok("starts off: clutch down %.0f, then gas %.0f" % [m.clutch, m.gas], m.clutch > 15.0 and m.gas > 8.0 and m.brake < 0.1)
	m = await most(8.0)
	ok("changes up to gear %d without the clutch (%.1f), gas %.0f" % [t.gear, v.driver.at.clutch, v.driver.at.gas], t.gear > 2 and v.driver.at.clutch < 0.1 and v.driver.at.gas > 5.0)
	var top := m.jump as float
	ok("gas: the plate goes ahead and down (%s)" % (middle(5) - (rest[2] as Vector3)), middle(5).z - (rest[2] as Vector3).z > 0.01)
	ok("the lever stands at F", middle(9).y < (rest[3] as Vector3).y - 0.02)
	m = await most(3.0)
	ok("in one gear the clutch stays up (%.1f)" % m.clutch, m.clutch < 0.1)
	t.orders.throttle = -1.0
	await most(0.4)
	ok("brakes: foot on the brake %.0f, off the gas %.1f" % [v.driver.at.brake, v.driver.at.gas], v.driver.at.brake > 15.0 and v.driver.at.gas < 1.0)
	ok("the brake's plate goes ahead (%s)" % (middle(4) - (rest[1] as Vector3)), middle(4).z - (rest[1] as Vector3).z > 0.03)
	m = await most(6.0)
	ok("and goes astern: clutch %.0f, lever at R" % m.clutch, m.clutch > 15.0 and t.gear < 0 and middle(9).y > (rest[3] as Vector3).y + 0.025)
	t.orders.throttle = 0.0
	m = await most(6.0)
	ok("stands: all pedals up", v.driver.at.clutch + v.driver.at.brake + v.driver.at.gas < 0.3 and m.clutch > 5.0)
	ok("back where they were", middle(3).distance_to(rest[0]) + middle(4).distance_to(rest[1]) + middle(5).distance_to(rest[2]) < 0.002)
	t.vitals.works.smash("steering_unit")
	t.vitals.works.reckon()
	t.orders.throttle = 1.0
	await most(4.0)
	t.orders.steer = 1.0
	await most(1.5)
	ok("without the steering gear he pulls the left lever (%.0f, %.0f)" % [v.driver.at.l, v.driver.at.r], v.driver.at.l < -15.0 and v.driver.at.r > -0.1)
	ok("nothing jumps (%.2f degrees a frame at most)" % maxf(top, m.jump), maxf(top, m.jump) < 1.1)
	print("%d of %d, bad %d" % [n - bad, n, bad])
	quit()
