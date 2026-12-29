extends "res://tests/thrown_track.gd"
## Tracks shot off at random places and speeds: every band must come to rest with its rods whole.
## godot --headless --path godot --fixed-fps 120 --script res://tests/thrown_many.gd -- <tiger|t34> <seed>
func _run() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	seed(int(a[1]))
	var worse := 0
	for k in 24:
		x = 180.0
		var m := make(a[0], 0.0); var t: Tank = m[0]; var v: Node3D = m[1]
		var s := randi() % 2
		var th: float = [1.0, 0.6, -1.0, 0.0][k % 4]
		t.orders.throttle = th
		await hold(randf_range(1.0, 6.0))
		var at := Vector3(1.3 if s == 0 else -1.3, randf_range(0.1, 1.0), randf_range(-2.2, 2.4))
		var v0 := t.speed
		smash(t, s, at)
		await hold(randf_range(0.2, 2.0))
		t.orders.throttle = 0.0
		await hold(9.0)
		var b: Band = v.tracks.sides[s].band
		var worst := 0.0
		for i in b.p.size() - 1: worst = maxf(worst, absf(b.p[i].distance_to(b.p[i + 1]) / b.pitch - 1.0))
		var bad_ := worst > 0.08 or not b.asleep
		worse += int(bad_)
		print("%s v %.1f at %.2f %.2f: worst rod %.1f %%, asleep %s, quickest %.2f%s" % [a[0], v0, at.y, at.z, worst * 100, b.asleep, b.quick, "  <<<" if bad_ else ""])
		v.queue_free(); t.queue_free()
		await hold(0.1)
	print("worse ", worse, " of 24")
	quit()
