extends SceneTree
## Does a lighter picture stay the same picture? One standing scene of the campaign, one setting after another taken down from the
## highest level: how bright and what colour the grass by the road and the field are, and what the card needs.
## many.py, "draw 1920x1080 0 looks [folder for pictures]"
var m: Node

func _initialize() -> void: _run()


func _run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	m.straight = true
	seed(11)
	m.menu.take(5)
	m.menu.auto = false
	m.menu.vsync = false
	m.menu.own_film = false
	m.chapter = Chapter.new().setup("malinava", "de")
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	Engine.max_fps = 0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	m.battle.player.take(Player.Seat.COMMANDER)
	for i in 240: await process_frame
	paused = true
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	await _look("level 5", {})
	for q: Array in [["sharp", 0.5], ["smooth", 1], ["shade", 1], ["shade", 0], ["shadows", 2], ["shadows", 1], ["shadows", 0], ["plants", 1], ["plants", 0], ["trees", 0]]: await _look("%s %s" % q, {q[0]: q[1]})
	for l: int in [4, 3, 2, 1]: await _look("level %d" % l, Gfx.LEVELS[l])
	quit()


func _look(name_: String, set_: Dictionary) -> void:
	for k: String in Gfx.LEVELS[5]: m.menu.set(k, set_.get(k, Gfx.LEVELS[5][k]))
	m.settle()
	for i in 60:
		m.world.follow(root.get_camera_3d().global_position)          # the fields fill up step by step, and the fight stands still
		await process_frame
	var gpu := 0.0
	for i in 30:
		await process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()) / 30.0
	var p := root.get_texture().get_image()
	var out := OS.get_environment("TEMP")
	if out != "": p.save_jpg(out.path_join("looks_%s.jpg" % name_.replace(" ", "_")), 0.92)
	var said := ""
	for q: Array in [["grass", Rect2(0.12, 0.80, 0.14, 0.12)], ["field", Rect2(0.02, 0.62, 0.12, 0.10)], ["road", Rect2(0.42, 0.62, 0.08, 0.10)], ["far", Rect2(0.02, 0.43, 0.4, 0.05)]]:
		var r := Rect2i((q[1] as Rect2).position * Vector2(p.get_size()), (q[1] as Rect2).size * Vector2(p.get_size()))

		var s := p.get_region(r)
		s.resize(64, 64, Image.INTERPOLATE_LANCZOS)
		var sum := Vector3.ZERO
		for y in 64: for x in 64: sum += Vector3(s.get_pixel(x, y).r, s.get_pixel(x, y).g, s.get_pixel(x, y).b) * 255.0 / 4096.0
		said += "  %s %3.0f %3.0f %3.0f" % [q[0], sum.x, sum.y, sum.z]
	print("%-12s gpu %5.2f %s" % [name_, gpu, said])
