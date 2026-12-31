extends SceneTree
## Where the card's memory and the time of loading go: godot --script res://tests/memory.gd -- <level> [de|ru: the campaign]
var m: Node
var t0 := 0


func _initialize() -> void: _run()


func say(what: String) -> void:
	print("%6.1f s  %-26s  %.2f GB, textures %.2f, buffers %.2f, nodes %d" % [(Time.get_ticks_msec() - t0) / 1000.0, what, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e9,
		Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1e9, Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1e9, get_node_count()])


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	t0 = Time.get_ticks_msec()
	say("empty")
	m = load("res://main.gd").new()
	m.name = "Main"
	m.straight = true
	m.menu.take(int(a[0]))
	m.menu.auto = false
	if a.size() > 1: m.chapter = Chapter.new().setup("malinava", a[1])
	root.add_child(m)
	var had := -1.0
	while m._busy or m.battle == null or m.hud == null:
		var r: Readiness = m.table._ready_ if m.table else null
		if is_instance_valid(r) and r._bar.share >= had + 0.04:
			had = r._bar.share
			say("%.2f" % had)
		await process_frame
	say("begun")
	for i in 60: await process_frame
	say("a second later")
	for v: Node in root.find_children("*", "Viewport", true, false) + [root]:
		var w := v as Viewport
		print("   %s  %s  msaa %d  3d %s  shadows %d  %s" % [w.get_path(), w.get_visible_rect().size, w.msaa_3d, not w.disable_3d, w.positional_shadow_atlas_size, "" if not w is SubViewport else str((w as SubViewport).render_target_update_mode) + " " + str((w as SubViewport).size)])
	var d := RenderingServer.get_rendering_device()
	if d:
		print("textures %.2f, buffers %.2f, all %.2f of %.1f GB" % [d.get_memory_usage(RenderingDevice.MEMORY_TEXTURES) / 1e9, d.get_memory_usage(RenderingDevice.MEMORY_BUFFERS) / 1e9, d.get_memory_usage(RenderingDevice.MEMORY_TOTAL) / 1e9, d.get_device_total_memory() / 1e9])
		print(d.get_driver_and_device_memory_report().substr(0, 3000))
	quit()
