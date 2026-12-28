extends SceneTree
## The engine out of films: do its loops keep step while the revolutions go up and down, and is
## the note where it belongs. Real time: godot --headless --path . -s tests/motor.gd -- <folder that holds motor/> [tiger|t34] [extra.pck]

func _initialize() -> void: _go()


func _go() -> void:
	Sound.homes = [OS.get_cmdline_user_args()[0]]
	# a project without the raw files (the workshop on another computer): out of the finished game
	if OS.get_cmdline_user_args().size() > 2: ProjectSettings.load_resource_pack(OS.get_cmdline_user_args()[2])
	var s := Sound.new()
	root.add_child(s)
	var ears := AudioListener3D.new()
	root.add_child(ears)
	ears.make_current()
	var on := Node3D.new()
	root.add_child(on)
	on.position = Vector3(0, 0, -6)
	await process_frame
	var who: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else "tiger"
	var m := s.motor(on, who)
	print("rows: ", m.rows.keys(), ", loops: ", m.rows.values().map(func(r: Array) -> int: return r.size()))
	var bus := AudioServer.get_bus_index("Outside")
	var tap := AudioEffectCapture.new()
	tap.buffer_length = 3.0
	AudioServer.add_bus_effect(bus, tap)
	var t0 := Time.get_ticks_usec()
	var was := t0
	var worst := 0.0
	var sum := 0.0
	var n := 0
	var quiet := 0
	var parts := 0
	var bad := {}
	var mean := {}
	while true:
		await process_frame
		var now := Time.get_ticks_usec()
		var dt := (now - was) * 1e-6
		was = now
		var t := (now - t0) * 1e-6
		if t > 30.0: break
		var revs := 1500.0 - 900.0 * cos(t * 0.45) if who == "tiger" else 1275.0 - 675.0 * cos(t * 0.45)
		s.drive(m, revs, 0.5 + 0.5 * sin(t * 0.8), 3.0, true, dt)
		if t < 4.0: 
			tap.clear_buffer()
			continue
		# a place is only told to 4 ms: judge by the mean of half a second
		AudioServer.lock()
		var beat := Sound._cycle(m.lead)
		for r: String in m.rows: for q: Array in m.rows[r]:
			if (q[1] as AudioStreamPlayer3D).volume_db < -30.0 or q == m.lead: mean.erase(q[1])
			else:
				var off := wrapf(Sound._cycle(q) - beat, -0.5, 0.5)
				if not mean.has(q[1]): mean[q[1]] = [off, t]
				mean[q[1]][0] += wrapf(off - mean[q[1]][0], -0.5, 0.5) * (1.0 - exp(-dt / 0.5))
				if t - mean[q[1]][1] > 0.7:
					var e := absf(mean[q[1]][0])
					worst = maxf(worst, e)
					sum += e
					n += 1
					if e > 0.03: bad[snappedf(t, 0.5)] = [int(revs), snappedf(e, 0.01)]
		AudioServer.unlock()
		if tap.get_frames_available() >= 4410:
			var e := 0.0
			for f in tap.get_buffer(4410): e += f.length_squared()
			parts += 1
			if e / 4410.0 < 1e-6: quiet += 1
	print("out of step, in parts of a cycle (a twelfth is one cylinder): mean %.4f, worst %.4f" % [sum / maxi(n, 1), worst])
	print("off at (seconds: revolutions, how much): ", bad)
	print("tenths of a second heard: %d, silent: %d" % [parts, quiet])
	quit()
