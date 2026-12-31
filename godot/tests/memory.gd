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
	if a.size() > 1: await _parts()
	var d := RenderingServer.get_rendering_device()
	if d:
		print("textures %.2f, buffers %.2f, all %.2f of %.1f GB" % [d.get_memory_usage(RenderingDevice.MEMORY_TEXTURES) / 1e9, d.get_memory_usage(RenderingDevice.MEMORY_BUFFERS) / 1e9, d.get_memory_usage(RenderingDevice.MEMORY_TOTAL) / 1e9, d.get_device_total_memory() / 1e9])
		print(d.get_driver_and_device_memory_report().substr(0, 3000))
	quit()


## What each part of the picture costs in the sight, while all stands.
func _parts() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var b: Battle = m.battle
	var w: World = m.world
	var out := OS.get_cmdline_user_args().size() > 2          # "eye": the commander, not the sight
	b.player.take(Player.Seat.COMMANDER if out else Player.Seat.GUNNER)
	b.player.sight = not out
	for i in 200: await process_frame
	paused = true
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var tanks := func(all: Array, yes: bool) -> void: for t: Tank in all: b.views[t].visible = yes
	var grass := func(yes: bool) -> void: for g: Array in w.grass: for t: Array in g[1]: t[0].visible = yes
	var ground := func(yes: bool) -> void: for o: Node in w.get_children(): if o is MeshInstance3D: o.visible = yes
	var base := await _cost()
	print("   as it is: gpu %.2f, %.0f calls, %.2f M" % base)
	for q: Array in [["own", null], ["friends", null], ["foes", null], ["grass", grass], ["ground", ground], ["corn", func(yes: bool) -> void: w.carpet.visible = yes], ["trees", func(yes: bool) -> void: w.growth.visible = yes],
			["weeds", func(yes: bool) -> void: w.weeds.visible = yes], ["village", func(yes: bool) -> void: w.village.visible = yes], ["shadows", func(yes: bool) -> void: w.sun.shadow_enabled = yes], ["screen", func(yes: bool) -> void: m.glass.visible = yes]]:
		if q[0] in ["own", "friends", "foes"]: tanks.call({"own": [b.own], "friends": b.friends, "foes": b.foes}[q[0]], false)
		else: q[1].call(false)
		var c := await _cost()
		print("   %-8s gpu %5.2f, %5.0f calls, %5.2f M" % [q[0], base[0] - c[0], base[1] - c[1], base[2] - c[2]])
		if q[0] in ["own", "friends", "foes"]: tanks.call({"own": [b.own], "friends": b.friends, "foes": b.foes}[q[0]], true)
		else: q[1].call(true)
	if not out: await _foe()
	paused = false


func _cost() -> Array:
	for i in 12: await process_frame
	var gpu := 0.0
	for i in 40:
		await process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()) / 40.0
	return [gpu, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6]


## What is drawn of the foes, part by part: over all of them, for each name.
func _foe() -> void:
	var b: Battle = m.battle
	var by := {}
	var cam := root.get_camera_3d()
	for t: Tank in b.foes:
		var v: Node3D = b.views[t]
		var all := v.find_children("*", "GeometryInstance3D", true, false).filter(func(n: Node) -> bool: return (n as GeometryInstance3D).is_visible_in_tree())
		var in_sight := cam.is_position_in_frustum(t.global_position)
		print("   foe at %4.0f m, %s, %d nodes shown" % [cam.global_position.distance_to(t.global_position), "in the picture" if in_sight else "outside it", all.size()])
		for n: Node in all:
			if not by.has(n.name): by[n.name] = []
			by[n.name].append(n)
	print("   camera sees layers ", cam.cull_mask, ", fov ", cam.fov, ", size ", root.size)
	var base := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
	var got := []
	for k: StringName in by:
		for n: Node in by[k]: (n as Node3D).visible = false
		for i in 3: await process_frame
		got.append([base - Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), k, by[k].size(), (by[k][0] as GeometryInstance3D).layers, _steps(by[k][0])])
		for n: Node in by[k]: (n as Node3D).visible = true
	got.sort_custom(func(p: Array, q: Array) -> bool: return p[0] > q[0])
	for i in mini(22, got.size()): print("   ", got[i])


func _steps(n: Node) -> Array:
	var me: Mesh = null
	if n is MeshInstance3D: me = (n as MeshInstance3D).mesh
	elif n is MultiMeshInstance3D: me = (n as MultiMeshInstance3D).multimesh.mesh
	var e := []
	if me is ArrayMesh: for d: Dictionary in me.get("_surfaces"):
		var l: Array = d.get("lods", [])
		e.append(int(d.get("index_count", 0)) / 3)
		for i in range(0, l.size(), 2): e.append([snappedf(l[i], 0.001), (l[i + 1] as PackedByteArray).size() / (6 if int(d.vertex_count) <= 65536 else 12)])
	return e
