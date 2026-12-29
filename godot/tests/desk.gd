extends SceneTree
## The commander's table.
## Pictures: xvfb-run ... godot --path godot --resolution 1920x1080 --script res://tests/desk.gd -- shot <de|ru> <out.png> [lean|hover N]
## Without a picture, all checks: godot --headless --path godot --script res://tests/desk.gd

func _initialize() -> void: _run()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 2 and a[0] == "shot":
		await _shot(a)
		quit()
		return
	quit()


func _shot(a: PackedStringArray) -> void:
	var d := FrontPage.desk(a[1], func(w: String) -> void: print("chosen ", w))
	root.add_child(d)
	for i in 3: await process_frame
	var s: Sheet = d.sheets.filter(func(x: Sheet) -> bool: return x.page != null and x.page.name != "Chart")[0]
	if a.size() > 3 and a[3] == "lean": d.lean(s, 0.0, true)
	if a.size() > 4 and a[3] == "hover":
		var m: Control = s.page.live()[int(a[4])]
		m.grab_focus()
		await create_timer(0.4).timeout
	var t := Time.get_ticks_msec()
	for i in 4: await RenderingServer.frame_post_draw
	print(d.view.size, " ", Time.get_ticks_msec() - t, " ms for 4")
	root.get_texture().get_image().save_png(a[2])
