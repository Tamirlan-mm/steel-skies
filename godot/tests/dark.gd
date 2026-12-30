extends SceneTree
## Black is black: from every seat, out of the hatch and at the sight, by a round and by fire, with the instruments
## shown and hidden. The brightest point of the whole picture is looked for till the darkness is over.
## xvfb-run godot --path godot --resolution 320x180 --fixed-fps 30 --script res://tests/dark.gd -- <tiger|t34> <out|sight|driver|fire|lost|always> ...
var bad := 0
func _initialize() -> void: _run()

## Only the pictures that are looked at are drawn (needs --fixed-fps).
func top() -> float:
	RenderingServer.render_loop_enabled = true
	for i in 2: await RenderingServer.frame_post_draw
	RenderingServer.render_loop_enabled = false
	var i := root.get_texture().get_image()
	i.convert(Image.FORMAT_RGB8)
	var most := 0
	for b in i.get_data(): most = maxi(most, b)
	return float(most)

func _run() -> void:
	await process_frame
	var m: Node = load("res://main.gd").new()
	m.land = load("res://tests/bare.gd")
	m.straight = true
	m.rehearsal = false
	m.menu.tank = OS.get_cmdline_user_args()[0]
	m.menu.films = 2
	m.menu.own_film = false
	m.menu.night = 1.6
	root.add_child(m)
	for how: String in OS.get_cmdline_user_args().slice(1):
		RenderingServer.render_loop_enabled = false
		if m.battle != null: m.begin()
		await process_frame
		while m._busy or m.battle == null or m.hud == null: await process_frame
		var b: Battle = m.battle
		b.bots.clear()
		for q: Tank in b.foes: q.orders = Orders.new()
		var p := b.player
		Hud.always = how == "always"
		if how in ["sight", "always"]:
			p.take(Player.Seat.GUNNER)
			p.sight = true
		if how == "driver": p.take(Player.Seat.DRIVER)
		if how == "out": b.own.hatches.out.commander = true
		for i in 20: await process_frame
		b.said.emit("Слово, которое не должно остаться", "bad")
		var before := await top()
		if how != "fire": p.shock.blow("pen", 1.0, 0.5, false)
		if how == "lost": b.own.vitals.destroy(false)
		else: b.own.vitals.kill_man(Player.ROLES[p.seat])
		var was := p.dead >= 0.0
		var most := 0.0
		var n := 0
		var whole := true
		while p.dead >= 0.0:
			for i in 7: await process_frame
			if p.dead < 0.0: break
			var at := p.dead
			var k := await top()
			if at < (0.3 if how != "fire" else 0.9) or p.dead < 0.0: continue
			most = maxf(most, k)
			n += 1
			if p.dark() < 1.0: whole = false
		var good := was and whole and n >= 2 and most == 0.0 and before > 60.0
		if not good: bad += 1
		print("%s %s: before %d, brightest point in the dark %d of 255 over %d pictures" % ["ok  " if good else "BAD ", how, before, most, n])
	print("dark: bad %d" % bad)
	quit(bad)
