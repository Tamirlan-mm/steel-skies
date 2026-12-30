extends SceneTree
## Hundreds of rounds through both tanks in a real battle: what the crew says must be what happened. The
## hit is told first, nothing weighty is pushed off the list, "all whole" is said only of what is whole.
##   godot --headless --path . --fixed-fps 60 --script res://tests/told.gd -- <tiger|t34: ours> <how many> <seed>
var wrong := {}
var most := 0
var sum := 0
var hits := 0


func _initialize() -> void: _run()


func bad(what: String, lines: Array) -> void:
	if not wrong.has(what): wrong[what] = []
	wrong[what].append(lines)


func shoot(b: Battle, t: Tank, by: Tank) -> bool:
	var az := wrapf(randfn(0.0, 1.0) * 0.95, -PI, PI)
	var way := (t.basis * Vector3(sin(az), 0.02, cos(az))).normalized()
	var to := t.transform * Vector3(randfn(0.0, 0.75), clampf(randfn(1.55, 0.6), 0.35, 2.75), randfn(0.3, 1.35))
	var from := to + way * 50.0
	var h := t.struck(from, to - way * 6.0)
	if h.is_empty() or h.zone == "gear": return false
	h.dist = 60.0
	h.pen_mul = 1.0
	var shell: Dictionary = by.spec.shells.AP.duplicate()
	shell.pen = 400.0
	var res := t.take(h, shell, -way)
	var s := {"life": Shells.LIFE - 0.12, "pos": to, "vel": -way * shell.speed, "shell": shell, "type": "AP", "kind": shell.kind, "shooter": by, "path": PackedVector3Array([from, to]), "bounces": 0, "origin": from}
	b._on_impact("tank", {"shell": s, "target": t, "hit": h, "result": res, "point": h.point, "normal": h.normal, "dir": -way})
	return res.result == "pen" or res.result == "kill"


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	seed(int(a[2]))
	await process_frame
	Player.bind()
	var w := World.new()
	root.add_child(w)
	w.setup(0.35)
	for n in int(a[1]):
		var b := Battle.new()
		root.add_child(b)
		b.setup(w, 100 + n, 1, a[0])
		var hud := Hud.new().setup(b)
		root.add_child(hud)
		b.bots.clear()
		b.voices.lang = "ru"
		b.player.take(randi_range(0, 4) as Player.Seat)
		var ours := n % 4 != 3
		var t := b.own if ours else b.foe
		var by := b.foe if ours else b.own
		for i in 2: await process_frame
		for i in 60:
			hud.feed.clear()
			b.crew.sights[b.foe].seen = true
			var lines: Array = []
			# a frightened man's cry is not a report
			var hear := func(text: String, _tone: String) -> void:
				if not b.cries().values().any(func(c: Array) -> bool: return c[1].any(func(q: Array) -> bool: return text.ends_with(": " + q[2]))): lines.append(text)
			b.said.connect(hear)
			var was: bool = b.player.dead >= 0.0
			var through := shoot(b, t, by)
			var had: Array = hud.feed.map(func(m: Array) -> String: return m[0])
			await process_frame
			b.said.disconnect(hear)
			if not through:
				if not lines.is_empty(): break
				continue
			hits += 1
			most = maxi(most, lines.size())
			sum += lines.size()
			var v := t.vitals
			var film := v.film
			var me: String = Player.ROLES[b.player.seat]
			if b.player.dead >= 0.0 and (not hud.feed.is_empty() or b.voices._p.playing or not b.voices._queue.is_empty()): bad("мёртвому говорят", hud.feed.map(func(m: Array) -> String: return m[0]))
			if not v.alive and (b.voices._p.playing or not b.voices._queue.is_empty() or b.voices.still <= 0.0): bad("голос поверх гибели танка", lines)
			if not ours:
				if lines.is_empty() or not (lines[0] as String).begins_with("Попадание"): bad("по врагу: сначала попадание", lines)
				break
			if v.alive:
				if lines.is_empty() or lines[0] != "Пробили!" and not (lines[0] as String).begins_with("Пробили! "): bad("сначала «Пробили»", lines)
				elif b.player.dead < 0.0 and not (lines[0] in had): bad("«Пробили» вытеснено", had)
				if v.burning and not lines.any(func(x: String) -> bool: return x.begins_with("Горим")): bad("горит, а не сказано", lines)
				if b.player.dead < 0.0 and v.burning and not had.any(func(x: String) -> bool: return x.begins_with("Горим")): bad("«Горим» вытеснено", had)
				var whole: bool = lines.size() > 0 and "всё цело" in lines[0]
				if whole and (lines.size() > 1 or v.burning or not film.men.is_empty() or not film.news.is_empty() or not v.works.losses().is_empty()): bad("«всё цело», а не цело", lines)
				if not whole and lines.size() == 1 and film.hits.is_empty(): bad("ничего не задето, а не сказано", lines)
				for r: String in film.get("men", {}):
					if r == me: continue
					var name_ := b.man(r)
					if not lines.any(func(x: String) -> bool: return name_ in x or Battle.first_up(name_) in x): bad("не сказано о: " + film.men[r], [r] + lines)
				if film.men.get(me, "") == "wounded" and not lines.any(func(x: String) -> bool: return x.begins_with("Тебя ранило")): bad("не сказано, что ранен ты", lines)
				if (film.men.get(me, "") in ["killed", "down"]) != (b.player.dead >= 0.0 and not was): bad("темнота не о том", [me, film.men, b.player.dead] + lines)
				for r: String in v.roles: if v.crew[r] > 0.0 and lines.any(func(x: String) -> bool: return x.begins_with("Убит " + b.man(r))): bad("жив, а назван убитым", lines)
			elif v.living() > 0 and lines.any(func(x: String) -> bool: return x.begins_with("Экипаж погиб")): bad("погиб, а живые есть", lines)
			break
		hud.free()
		b.free()
		Engine.time_scale = 1.0
	print("%s: пробитий %d, строк за одно попадание в среднем %.1f, самое большее %d" % [a[0], hits, sum / maxf(1.0, hits), most])
	for k: String in wrong: print(" МИМО  %s: %d раз, например %s" % [k, wrong[k].size(), wrong[k][0]])
	print("мимо %d" % wrong.size())
	quit(1 if wrong.size() else 0)
