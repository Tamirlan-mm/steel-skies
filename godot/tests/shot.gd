extends SceneTree
## Pictures for a look: godot --path godot --script res://tests/shot.gd -- <folder> <what>
var out := ""
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	out = a[0]
	var what := a[1] if a.size() > 1 else "land"
	await process_frame
	var t0 := Time.get_ticks_msec()
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	print("world ", Time.get_ticks_msec() - t0, " ms")
	var tiger := Tank.new().setup("tiger", w.ground, 1)
	root.add_child(tiger)
	tiger.place(-60, -20, 2.4)
	var view := TigerView.new().setup(tiger)
	tiger.add_child(view)
	var t34 := Tank.new().setup("t34", w.ground, 2)
	root.add_child(t34)
	t34.place(-52, -34, -0.7)
	t34.add_child(T34View.new().setup(t34))
	print("tanks ", Time.get_ticks_msec() - t0, " ms")
	tiger.set_physics_process(false)
	t34.set_physics_process(false)
	tiger.freeze = true
	t34.freeze = true
	var cam := Camera3D.new()
	cam.fov = 45 if what != "house" else 60
	cam.far = 6000
	root.add_child(cam)
	cam.current = true
	var p := tiger.position
	var views := {
		"tiger": [[Vector3(6.5, 2.2, 7.0), Vector3(0, 1.4, 0)], [Vector3(-7.0, 3.2, -6.5), Vector3(0, 1.3, 0)]],
		"land": [[Vector3(-18, 6, -16), Vector3(30, 2, 30)], [Vector3(60, 45, -90), Vector3(20, 0, 60)]],
		"t34": [[Vector3(8 + 5, 2.0, -14 + 6), Vector3(8, 1.2, -14)]],
		"house": [[Vector3(-1.93, 2, 90) - p, Vector3(-9.5, 3, 77.39) - p], [Vector3(28, 3, 40) - p, Vector3(10, 3, 100) - p]],
	}
	var i := 0
	for v: Array in views[what]:
		cam.position = p + v[0]
		cam.position.y = maxf(cam.position.y, w.ground.height(cam.position.x, cam.position.z) + 1.2)
		cam.look_at_from_position(cam.position, p + v[1])
		w.follow(cam.position)
		for k in 4: await process_frame
		var img := root.get_texture().get_image()
		img.save_png("%s/%s_%d.png" % [out, what, i])
		i += 1
		print("shot ", Time.get_ticks_msec() - t0)
	print("done ", Time.get_ticks_msec() - t0, " ms")
	quit()
