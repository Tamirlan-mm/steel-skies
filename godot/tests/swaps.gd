extends SceneTree
## A day of the campaign with everybody shooting, and the player going from tank to tank all the time: whole, on fire, lost,
## after his own death. Nothing may stick or be left over, and the day has to come to its end.
## godot --headless --path godot --fixed-fps 60 --script res://tests/swaps.gd -- <de|ru> <seed> <seconds of the day> <minutes at most>
var bad := 0


func _initialize() -> void: _run()


func ok(what: String, yes: bool) -> void:
	if yes: return
	bad += 1
	print("  <<< ", what)


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var rng := RandomNumberGenerator.new()
	rng.seed = int(a[1])
	seed(int(a[1]))
	var m: Node = load("res://main.gd").new()
	m.name = "Main"
	root.add_child(m)
	while m._busy or m.menu == null or m.table == null: await process_frame
	m.menu.quality = 0
	m.menu.films = 0
	m.menu.sound = 0.0
	m.menu.night = 2.0
	m.menu.changes = Switch.CHOICES.find(Switch.ALWAYS)
	m.chapter = Chapter.new().setup("malinava", a[0])
	m.table.chapter = "malinava"
	var old: Battle = m.battle
	m.begin()
	while m._busy or m.battle == null or m.battle == old or m.hud == null: await process_frame
	var b: Battle = m.battle
	var s := b.change
	var real := Time.get_ticks_msec()
	var next := 15.0
	var went := {"whole": 0, "fire": 0, "lost": 0}
	var none := 0
	while b.clock < float(a[2]) and not b.over and Time.get_ticks_msec() - real < float(a[3]) * 60000.0:
		await physics_frame
		if b.clock < next or b.player.dead >= 0.0: continue
		next = b.clock + rng.randf_range(8.0, 25.0)
		var from := b.own
		var how := "lost" if not from.alive() else "fire" if from.vitals.burning else "whole"
		s.ask()
		if not s.open:
			none += 1
			ok("список не открылся, а танки есть: %d" % s.others().size(), s.others().is_empty())
			continue
		var to: Tank = s.list[rng.randi() % s.list.size()]
		s.go(to)
		for i in 240:
			await physics_frame
			if b.own == to or s._to == null: break
		if b.own != to and b.filming: continue          # nobody is torn away from the film of a hit
		if b.own != to:
			ok("не пересел: цел %s, бой кончен %s, убит %s" % [to.alive(), b.over, b.player.dead >= 0.0], not to.alive() or b.over or b.player.dead >= 0.0)
			continue
		went[how] += 1
		await physics_frame
		ok("%.0f с: глаз не в том танке" % b.clock, b.player.tank == b.own and b.own_view == b.views[b.own])
		ok("%.0f с: игроков %d" % [b.clock, b.get_children().filter(func(c: Node) -> bool: return c is Player and not c.is_queued_for_deletion()).size()], b.get_children().filter(func(c: Node) -> bool: return c is Player and not c.is_queued_for_deletion()).size() == 1)
		ok("%.0f с: свой танк в списке соседей" % b.clock, not b.own in b.friends)
		for t: Tank in b.friends + b.foes:
			var led := b.bots.filter(func(q: Bot) -> bool: return q.me == t).size()
			ok("%.0f с: у «%s» водителей %d" % [b.clock, s.name_of(t), led], led <= 1)
			if t == from and t.alive() and not t.off: ok("%.0f с: прежний танк брошен" % b.clock, led == 1)
	print("пересел %s, некуда было %d раз, с боя %.0f за %.0f с, конец «%s», своих живо %d, чужих %d, подбито при нас %d, мимо %d" % [went, none, b.clock, (Time.get_ticks_msec() - real) / 1000.0, m.chapter.end if b.over else "", b.friends.filter(func(t: Tank) -> bool: return t.alive()).size() + int(b.own.alive()), b.foes.filter(func(t: Tank) -> bool: return t.alive()).size(), b.reel.size(), bad])
	quit(1 if bad else 0)
