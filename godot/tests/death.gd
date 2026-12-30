extends SceneTree
## The man who is played is killed: black at once, the sound goes on, after so many seconds as
## are set he sees what killed him, and then he is another man, or looks at the lost tank.
## godot --headless --path godot --fixed-fps 60 --script res://tests/death.gd -- [t34]
var bad := 0
var n := 0
var m: Node
var said: Array = []
func _initialize() -> void: _run()

func ok(what: String, yes: bool) -> void:
	n += 1
	if not yes: bad += 1
	printerr("%s %s" % ["  ок  " if yes else " МИМО ", what])

func wait(s: float) -> void: for i in roundi(s * 60.0): await process_frame

func press(k: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)
		await process_frame

## A round through the turret, for the film; whom it kills is said here.
func hit(victims: Array, blown := false) -> void:
	var b: Battle = m.battle
	var t := b.own
	var v := t.vitals
	var to := t.turret_transform() * Vector3(0, 0.35, 0.0)
	var from := to + t.turret_transform().basis.x * 60.0
	var shell: Dictionary = b.foe.spec.shells.AP.duplicate()
	shell.pen = 400.0
	var s := {"life": Shells.LIFE - 0.12, "pos": to, "vel": (to - from).normalized() * shell.speed, "shell": shell, "type": "AP", "kind": shell.kind, "shooter": b.foe, "path": PackedVector3Array([from, from.lerp(to, 0.5)]), "bounces": 0, "origin": from}
	var h := t.struck(from, to)
	h.dist = 60.0
	h.pen_mul = 1.0
	v.film = {"kind": shell.kind, "caliber": shell.caliber, "rays": [], "hits": [], "near": [], "burst": false, "reach": 0.0, "before": v.record()}
	for r: String in victims: v.kill_man(r)
	if blown:                             # at once, so that no one gets out
		v.hell = func() -> Dictionary: return {"bay": 0.0, "room": 1.0, "burst": true}
		v.destroy(true)
	var res := {"result": "kill" if not v.alive else "pen", "events": [], "losses": []}
	t._close_film(res)
	b._film("hit", {"target": t, "shell": s, "point": h.point, "hit": h, "result": res, "normal": h.normal, "dir": s.vel.normalized()})
	b.player.shock.blow("pen", 1.0, 0.8, false)

func fight() -> void:
	m.begin()
	await process_frame
	while m._busy or m.battle == null or m.hud == null: await process_frame
	var b: Battle = m.battle
	b.bots.clear()
	for q: Tank in b.foes: q.orders = Orders.new()
	said.clear()
	b.said.connect(func(t: String, _tone: String) -> void: said.append(t))
	await wait(0.7)

## till the film runs, s; -1: it has not come
func film_after(most: float) -> float:
	for i in int(most * 60.0):
		if m.replay.on: return i / 60.0
		await process_frame
	return -1.0

func _run() -> void:
	await process_frame
	m = load("res://main.gd").new()
	m.name = "Main"
	m.straight = true
	m.menu.tank = "t34" if "t34" in OS.get_cmdline_user_args() else "tiger"
	m.menu.films = 2
	m.menu.night = 5.0
	m.menu.own_film = true
	m.rehearsal = false
	root.add_child(m)
	while m._busy or m.battle == null or m.hud == null: await process_frame

	await fight()
	var p: Player = m.battle.player
	await hit(["commander"])
	await wait(0.05)
	ok("удар: картинка плывёт (%.3f, рывок %.3f), ещё не темно (%.2f)" % [p.shock.blur, p.shock.smear, p.dark()], p.shock.blur > 0.008 and p.shock.smear > 0.01 and p.dark() < 0.5)
	await wait(0.2)
	ok("через четверть секунды черно", p.dark() == 1.0 and p.dead >= 0.0 and not p.able())
	ok("над чёрным нет слов о смерти", not said.any(func(s: String) -> bool: return "убит" in s.to_lower()))
	var clock: float = m.battle.clock
	await wait(0.35)
	var hush: float = m.battle.sound.mute
	await wait(1.4)
	ok("бой идёт дальше, время не стоит", m.battle.clock > clock + 1.0 and not paused)
	await press(KEY_2)
	ok("мёртвый не пересаживается по клавише", p.seat == Player.Seat.COMMANDER and p.dead >= 0.0)
	await wait(2.2)
	ok("звук боя вернулся: глухота %.2f, тишина %.2f (в начале %.2f)" % [m.battle.sound.deaf, m.battle.sound.mute, hush], m.battle.sound.deaf < 0.45 and m.battle.sound.mute < 0.01 and hush > 0.5)
	var s: float = await film_after(4.0)
	ok("повтор через %.2f с после гибели (просили 5)" % (0.25 + 0.35 + 1.4 + 2.2 + 2.0 / 60.0 + s), s >= 0.0 and absf(0.25 + 0.35 + 1.4 + 2.2 + 2.0 / 60.0 + s - 5.0) < 0.12)
	ok("на время повтора бой стоит, показан наш танк", paused and m.replay.film.target == m.battle.own)
	m.replay.finish()
	await wait(0.1)
	ok("потом он другой живой: %s, свет возвращается (%.2f)" % [Player.ROLES[p.seat], p.dark()], p.dead < 0.0 and p.seat != Player.Seat.COMMANDER and p.dark() > 0.5 and not paused)
	await wait(1.0)
	ok("видно всё, руки слушаются", p.dark() < 0.01 and p.able())

	# he burns: it gets dark slowly, and there is no film of a round that did not kill him
	await fight()
	p = m.battle.player
	var who: String = Player.ROLES[p.seat]
	p.shock._since = 50.0
	m.menu.night = 2.0
	m.settle()
	m.battle.own.vitals.kill_man(who)
	await wait(0.4)
	ok("не от снаряда: темнеет постепенно (%.2f)" % p.dark(), p.dark() > 0.05 and p.dark() < 0.7)
	s = await film_after(3.0)
	ok("и повтора чужого попадания нет, он уже %s" % Player.ROLES[p.seat], s < 0.0 and p.dead < 0.0 and Player.ROLES[p.seat] != who)

	# the next one goes too: three are left, and they do not stay in there while he sees nothing
	m.battle.own.vitals.kill_man(Player.ROLES[p.seat])
	await wait(1.9)
	ok("осталось трое: они бросают танк, пока темно (%s)" % m.battle.own.vitals.why, not m.battle.own.alive() and p.dead >= 0.0 and not m.battle.voices._p.playing and m.hud.feed.is_empty())

	# the ammunition: all are gone at once; the film, then from outside, then the end
	await fight()
	p = m.battle.player
	await hit([], true)
	await wait(0.3)
	ok("взрыв боекомплекта: черно, а не вид снаружи", p.dark() == 1.0 and m.battle.onlooker == null)
	s = await film_after(3.0)
	ok("повтор через %.2f с (просили 2)" % (s + 0.3), absf(s + 0.3 - 2.0) < 0.12)
	ok("итог боя до повтора не показан", m.hud.result == "")
	m.replay.finish()
	await wait(0.8)
	ok("после него вид снаружи и «%s»" % m.hud.result, m.battle.onlooker != null and m.hud.result == "Танк потерян" and root.get_camera_3d() == m.battle.onlooker.cam)

	# the tank is lost with three men, he among them; Space cuts the dark short; no film wanted
	await fight()
	p = m.battle.player
	m.menu.night = 9.0
	m.menu.own_film = false
	m.settle()
	await hit(["gunner", "loader", "commander"])
	await wait(0.9)
	await press(KEY_SPACE)
	await wait(0.7)
	ok("пробел обрывает темноту, повтор выключен: снаружи, «%s»" % m.hud.result, p.dead < 0.0 and not m.replay.on and m.battle.onlooker != null and m.hud.result != "")

	# the tank is shot out from under him, he gets out alive: black as well, the film, then from outside
	await fight()
	p = m.battle.player
	m.menu.night = 2.0
	m.menu.own_film = true
	m.settle()
	var own: Vitals = m.battle.own.vitals
	own.rng.seed = 3                         # one in thirty dies getting out of a sound tank: not this time
	await hit([])
	own.destroy(false)
	await wait(0.3)
	ok("танк подбит, а он жив: тоже черно (%.2f)" % p.dark(), p.dark() == 1.0 and own.crew.commander > 0.0 and m.battle.onlooker == null)
	s = await film_after(3.0)
	ok("повтор через %.2f с (просили 2)" % (s + 0.3), absf(s + 0.3 - 2.0) < 0.12)
	m.replay.finish()
	await wait(0.5)
	ok("потом снаружи", m.battle.onlooker != null and p.dark() == 0.0)

	# they leave a tank that could do no more: nobody has killed it in that moment, so there is no darkness
	await fight()
	p = m.battle.player
	own = m.battle.own.vitals
	own.rng.seed = 3
	own.give_up("lame")
	await wait(1.0)
	ok("бросили неподвижный танк сами: темноты нет", p.dead < 0.0 and p.dark() == 0.0)
	await wait(2.4)
	ok("потом снаружи", m.battle.onlooker != null)
	printerr("мимо %d из %d" % [bad, n])
	quit(1 if bad else 0)
