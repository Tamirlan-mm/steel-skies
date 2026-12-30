extends SceneTree
## The commander's field glasses over open field at full speed: does the picture darken, and how much does it shake?
## Needs a picture: godot --path godot --resolution 1280x540 --fixed-fps 60 --script res://tests/glass.gd -- <tiger|t34> [folder for a sheet]
func _initialize() -> void: _run()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	seed(4)
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	m.menu.tank = a[0]
	m.straight = true
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	var p: Player = b.player
	b.bots.clear()
	b.manned = false
	for q: Tank in b.foes: q.orders = Orders.new()
	var t := b.own
	m.hud.bare = true
	p.take(Player.Seat.COMMANDER)
	Input.action_press("zoom")
	for i in 90: await process_frame
	print("glasses up: ", p.glasses())
	var sheet := Image.create(1280, 540, false, Image.FORMAT_RGB8)
	var seen: Array[float] = []
	var turn := 0.0
	var worst := 0.0
	var fast := 0.0
	var n := 0
	for i in 900:
		t.orders.throttle = 1.0
		if not p.glasses(): Input.action_press("zoom")
		var was := p.cam.global_basis
		await process_frame
		var by := was.get_rotation_quaternion().angle_to(p.cam.global_basis.get_rotation_quaternion())
		turn += by
		worst = maxf(worst, by)
		fast = maxf(fast, absf(t.speed))
		if i % 15 > 0: continue
		var im := root.get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		var h := im.get_height()
		var c := Vector2(im.get_width(), h) * 0.5
		var lit := 0
		var all := 0
		# how much of the round field, out to nine tenths of it, is not black
		for y in range(0, h, 6):
			for x in range(int(c.x - h * 0.5), int(c.x + h * 0.5), 6):
				if Vector2(x, y).distance_to(c) > h * 0.4: continue
				all += 1
				if im.get_pixel(x, y).get_luminance() > 0.05: lit += 1
		seen.append(float(lit) / all)
		if i % 112 < 15 and n < 8:
			im.resize(320, 270 if h * 320 / im.get_width() > 270 else h * 320 / im.get_width())
			sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(n % 4 * 320, n / 4 * 270))
			n += 1
	var s := seen.duplicate()
	s.sort()
	print("lit part of the field: least %.3f, middle %.3f; turn of the picture %.3f deg a frame, at most %.3f; at most %.1f m/s; glasses still up: %s" % [s[0], s[s.size() / 2], rad_to_deg(turn / 900.0), rad_to_deg(worst), fast, p.glasses()])
	if a.size() > 1: sheet.save_png(a[1] + "/glass_%s.png" % a[0])
	print("glass ", a[0], ": ", "all well" if s[0] > 0.95 and p.glasses() else "BAD")
	quit()
