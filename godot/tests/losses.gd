extends SceneTree
## The list of what is broken, low on the right: it comes when a thing breaks, says how long the mending takes and goes
## when it is mended; and it is gone when he is dead. With a folder: pictures of it.
## xvfb-run godot --path godot --resolution 1280x720 --fixed-fps 30 --script res://tests/losses.gd -- <tiger|t34> [folder]
var bad := 0
var m: Node

func ok(what: String, yes: bool) -> void:
	print("  ", "ok  " if yes else "BAD ", what)
	if not yes: bad += 1

func _initialize() -> void: _run()

func shot(path: String) -> void:
	if path == "": return
	RenderingServer.render_loop_enabled = true
	for i in 4: await RenderingServer.frame_post_draw
	RenderingServer.render_loop_enabled = false
	root.get_texture().get_image().save_png(path)

func keys() -> Array: return m.hud.damage.rows.filter(func(r: Dictionary) -> bool: return not r.gone).map(func(r: Dictionary) -> String: return r.key)

func _run() -> void:
	RenderingServer.render_loop_enabled = false        # needs --fixed-fps
	var a := OS.get_cmdline_user_args()
	var to: String = a[1] + "/losses_" + a[0] if a.size() > 1 else ""
	await process_frame
	seed(3)
	m = load("res://main.gd").new()
	m.name = "Main"
	m.menu.tank = a[0]
	m.straight = true
	if to == "": m.land = load("res://tests/bare.gd")
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	b.player.take(Player.Seat.COMMANDER)
	var v := b.own.vitals
	for i in 30: await process_frame
	ok("whole tank: nothing (%s)" % [keys()], keys().is_empty())
	v.works.smash("track_l" if a[0] == "tiger" else "track_lower_l")
	v.works.reckon()
	v.recount()
	for i in 30: await process_frame
	ok("a track: %s" % [keys()], keys() == ["side_l"])
	v.works.smash("sight") if v.works.state.has("sight") else v.fittings.state.set("sight", 2)
	v.break_module("breech")
	v.break_module("traverse")
	v.break_module("radiator")
	for i in 40: await process_frame
	var all := keys()
	ok("then more: %s" % [all], all.has("side_l") and all.has("gun") and all.has("ring") and all.size() >= 4)
	var order: Array = m.hud.damage.rows.map(func(r: Dictionary) -> int: return r.bad)
	var sorted := order.duplicate()
	sorted.sort()
	sorted.reverse()
	ok("the worst on top: %s" % [order], order == sorted)
	await shot(to + "_1.png" if to != "" else "")
	# mending
	for f: String in ["mains", "bow", "coax", "elev"]:
		for u: String in v.works.a.units: if v.works.job() == "" and v.works.fn_of(u) == f: v.works.smash(u, int(Works.JOBS[f][0]))
	v.works.reckon()
	v.recount()
	for i in 12: await process_frame
	var job := v.works.job()
	if job != "":
		v._step_repair(0.01)
		v.left = 6.0
		for i in 12: await process_frame
		var mends: Array = m.hud.damage.rows.filter(func(r: Dictionary) -> bool: return r.mend > 0.0)
		ok("being mended: %s, %s" % [job, mends.map(func(r: Dictionary) -> String: return "%s %d s" % [r.text, r.mend])], not mends.is_empty())
		await shot(to + "_2.png" if to != "" else "")
		for i in 30 * 60:
			await process_frame
			if v.works.job() != job: break
		for i in 12: await process_frame
		ok("mended says so: %s" % [m.hud.damage.rows.filter(func(r: Dictionary) -> bool: return r.gone).map(func(r: Dictionary) -> String: return r.key)], m.hud.damage.rows.any(func(r: Dictionary) -> bool: return r.gone) or v.works.losses().size() == all.size())
	else: ok("nothing the crew can mend here", false)
	for r: Dictionary in m.hud.damage.rows: ok("no name twice: " + r.key, m.hud.damage.rows.filter(func(q: Dictionary) -> bool: return q.key == r.key and not q.gone).size() <= 1)
	print("losses ", a[0], ": bad ", bad)
	quit(bad)
