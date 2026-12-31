extends SceneTree
## From the first picture to the first shot: does it say how far it has got, does the number only grow, and how long does it stand still?
## godot --headless --script res://tests/start.gd [-- <folder for pictures>]
var bad := 0
var gap := 0
var longest := {}


func ok(yes: bool, what: String) -> void:
	print("  ok   " if yes else "  BAD  ", what)
	if not yes: bad += 1


func _initialize() -> void:
	var out := "" if OS.get_cmdline_user_args().is_empty() else str(OS.get_cmdline_user_args()[0])
	var s: Node = load("res://start.tscn").instantiate()
	var t0 := Time.get_ticks_msec()
	root.add_child(s)
	var seen := PackedFloat32Array()
	var last := Time.get_ticks_msec()
	while is_instance_valid(s):
		if seen.is_empty() or s.share > seen[-1]:
			seen.append(s.share)
			if out != "" and (seen.size() == 3 or s.share >= 0.85): await _shoot("%s/start_%02d.png" % [out, seen.size()])
		await process_frame
		gap = maxi(gap, Time.get_ticks_msec() - last)
		last = Time.get_ticks_msec()
	ok(seen.size() > 4 and seen[-1] == 1.0, "the start: %d steps in %d ms, the longest without a picture %d ms" % [seen.size(), Time.get_ticks_msec() - t0, gap])
	var m := current_scene
	ok(m != null and (m.table.scene != "" or m.hangar != null), "the table lies there, or the hangar is open")
	m.rehearsal = false
	t0 = Time.get_ticks_msec()
	m.begin()
	seen.clear()
	gap = 0
	last = t0
	var where := 0.0
	var dark := OS.has_environment("DARK")
	var made := _made()
	while m._busy:
		if dark: root.disable_3d = true
		var r: Readiness = m.table._ready_
		if is_instance_valid(r) and (seen.is_empty() or r._bar.share != seen[-1]):
			seen.append(r._bar.share)
			if out != "" and seen.size() in [12, 40]: await _shoot("%s/fight_%02d.png" % [out, seen.size()])
		await process_frame
		var ms := Time.get_ticks_msec() - last
		if ms > gap:
			gap = ms
			where = seen[-1] if not seen.is_empty() else 0.0
		last = Time.get_ticks_msec()
		var now := _made()
		if ms > 250: print("     %d ms without a picture at %.2f; the land is %s, a camera %s; made meanwhile %s, asleep %d ms" % [ms, seen[-1] if not seen.is_empty() else 0.0, "shut" if root.disable_3d else "drawn",
			root.get_camera_3d() != null, range(5).map(func(i: int) -> int: return now[i] - made[i]), roundi(RenderingServer.get_frame_setup_time_cpu())])
		made = now
	var grows := true
	for i in range(1, seen.size()): if seen[i] < seen[i - 1]: grows = false
	ok(grows and seen.size() > 12, "the fight: %d steps in %d ms, only upwards; the longest without a picture %d ms, at %.2f" % [seen.size(), Time.get_ticks_msec() - t0, gap, where])
	ok(m.battle != null and m.battle.own != null and m.table.scene == "", "and he sits in his tank")
	print("start: all well" if bad == 0 else "start: %d BAD" % bad)
	quit(bad)


func _shoot(f: String) -> void:
	for i in 2: await process_frame
	root.get_texture().get_image().save_png(f)


## How many pipelines the card has been asked for so far: canvas, mesh, surface, draw, better ones later.
func _made() -> Array: return range(5).map(func(i: int) -> int: return int(Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_CANVAS + i)))
