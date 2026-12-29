extends SceneTree
## The room without a picture and without a fight: several players in one process, over the real wire of this machine.
## They meet, sit down, are refused what is taken, get ready, are spread over the seats; versions that do not fit are
## turned away, and so is what only the host may do.
##   godot --headless --path godot --script res://tests/lobby.gd
var bad := 0
var all: Array[Lobby] = []


func ok(what: String, yes: bool, more: Variant = "") -> void:
	if not yes: bad += 1
	print("%s  %s %s" % ["ok  " if yes else "BAD:", what, more])
	if not yes: for l in all: print("      ", l.state())


func _player(nick: String) -> Lobby:
	var n := Online.new()
	root.add_child(n)
	var l := Lobby.new().setup(n, nick)
	all.append(l)
	return l


func _wait(what: Callable, s := 8.0) -> bool:
	var end := Time.get_ticks_msec() + int(s * 1000.0)
	while Time.get_ticks_msec() < end:
		if what.call(): return true
		await process_frame
	return what.call()


func _all_see(what: Callable) -> bool:
	return await _wait(func() -> bool: return all.all(func(l: Lobby) -> bool: return what.call(l.state())))


func _initialize() -> void:
	Engine.max_fps = 120
	await process_frame
	var h := _player("Вася")
	h.look()
	ok("у двери", h.state().page == "door" and h.state().word == "")
	h.join("ABCD")
	ok("опечатка в коде: сказано словами", "ошибка" in h.state().word)
	h.join("")
	ok("пустой код: сказано словами", h.state().word != "")
	h.create()
	h.net.port.close()             # the router of whoever runs this is not to be bothered
	var s := h.state()
	ok("комната создана", s.page == "room" and s.host and s.owner == "Вася" and s.word == "" and s.set)
	ok("начать пока нельзя", s.lacks != "", s.lacks)
	var at := "127.0.0.1:%d" % s.way.port
	var a := _player("Петя")
	a.look()
	ok("комната в своей сети нашлась сама", await _wait(func() -> bool: return a.state().found.any(func(r: Dictionary) -> bool: return r.name == "Вася" and r.same), 6.0))
	var found: Array = a.state().found.filter(func(r: Dictionary) -> bool: return r.name == "Вася")
	if found.is_empty(): a.join(at)
	else: a.enter(found[0].key)
	ok("и в неё вошли", await _wait(func() -> bool: return a.state().page == "room"))
	var b := _player("")
	b.join(at)
	var c := _player("Петя")
	c.join(at)
	ok("вчетвером видят одно", await _all_see(func(q: Dictionary) -> bool: return q.page == "room" and q.people.size() == 4), a.state().people.map(func(p: Dictionary) -> String: return p.name))
	ok("без имени — Танкист, одинаковые различимы", a.state().people[2].name.begins_with("Танкист") and a.state().people[3].name != "Петя")

	h.sit(0, 3)
	a.sit(0, 1)
	ok("сели", await _all_see(func(q: Dictionary) -> bool: return q.sides[0].tanks[0].seats[3].who == "Вася" and q.sides[0].tanks[0].seats[1].who == "Петя"))
	b.sit(0, 1)
	b.sit(1, 0)
	b.sit(7, 0)
	b.sit(0, 9)
	await _wait(func() -> bool: return false, 0.4)       # by the real clock: the wire knows no other
	ok("занятое, чужая сторона и чего нет: не сел", b.state().me.tank == -1)
	b.set_many(0, 3)
	b.start()
	b.set_mode("duel")
	await _wait(func() -> bool: return false, 0.3)       # by the real clock: the wire knows no other
	ok("гость правил не меняет", h.state().mode == "together" and h.state().sides[0].many == 1 and h.state().phase == "room")
	h.distribute()
	ok("распределить: четверо в одном танке", await _all_see(func(q: Dictionary) -> bool: return q.sides[0].tanks[0].seats.filter(func(p: Dictionary) -> bool: return p.who != "").size() == 4))
	h.set_many(0, 2)
	h.distribute()
	ok("два танка: по двое, водитель и наводчик", await _all_see(func(q: Dictionary) -> bool: return q.sides[0].tanks.all(func(t: Dictionary) -> bool: return t.seats[3].who != "" and t.seats[1].who != "" and t.seats[0].who == "")))
	h.set_mode("duel")
	h.distribute()
	ok("друг против друга: по двое на сторону", await _all_see(func(q: Dictionary) -> bool: return q.mode == "duel" and range(2).all(func(i: int) -> bool: return q.sides[i].tanks[0].seats[3].who != "" and q.sides[i].tanks[0].seats[1].who != "")))
	var was: String = h.state().sides[0].nation
	h.next_nation(0)
	ok("страны поменялись, танки тоже", await _all_see(func(q: Dictionary) -> bool: return q.sides[1].nation == was and q.sides[0].nation != was and q.sides[0].tanks[0].id != q.sides[1].tanks[0].id))
	ok("не все готовы: начать нельзя", h.state().lacks.begins_with("Ещё не готов"), h.state().lacks)
	for l: Lobby in [a, b, c]: l.ready(true)
	ok("готовы", await _all_see(func(q: Dictionary) -> bool: return q.people.all(func(p: Dictionary) -> bool: return p.ready or p.host)) and h.state().lacks == "")
	h.set_bots(false)
	ok("роспись боя: только танки с людьми", h.net.room.roster({}).tanks.size() == 2)
	h.set_bots(true)
	ok("роспись боя: и с ботами", h.net.room.roster({}).tanks.size() == 3)

	c.leave()
	all.erase(c)
	ok("один вышел", await _all_see(func(q: Dictionary) -> bool: return q.people.size() == 3) and c.state().page == "door" and c.state().word == "")
	for k: String in ["version", "data"]:
		var o := _player("Чужой")
		all.erase(o)
		if k == "version": o.net.link.version = "0.0.0"
		else: o.net.link.data = 1
		o.join(at)
		ok("не та же игра (%s): не пущен и сказано почему" % k, await _wait(func() -> bool: return o.state().word != "") and o.state().page == "door" and h.state().people.size() == 3, o.state().word)
	_rubbish(int(s.way.port))
	await _wait(func() -> bool: return false, 1.0)       # by the real clock: the wire knows no other
	ok("мусор в порт: комната цела", h.state().people.size() == 3)

	var plan: Array = []
	h.net.wanted.connect(func(r: Roster) -> void: plan.append(r))
	h.start()
	ok("бой заказан", plan.size() == 1 and (plan[0] as Roster).tanks.size() == 3 and await _all_see(func(q: Dictionary) -> bool: return q.phase == "loading"))
	h.leave()
	all.erase(h)
	ok("хозяин ушёл: все у двери и знают почему", await _all_see(func(q: Dictionary) -> bool: return q.page == "door" and q.word != ""), a.state().word)
	print("faults: %d" % bad)
	quit(1 if bad else 0)


## Straight into the socket, and through ENet from somebody who never says who he is.
func _rubbish(port: int) -> void:
	var u := PacketPeerUDP.new()
	u.connect_to_host("127.0.0.1", port)
	for i in 400:
		var p := PackedByteArray()
		for k in randi() % 200 + 1: p.append(randi())
		u.put_packet(p)
	var e := ENetConnection.new()
	e.create_host(1, 4)
	var q := e.connect_to_host("127.0.0.1", port, 4)
	for i in 60:
		var got := e.service(5)
		if got[0] == ENetConnection.EVENT_CONNECT: for n in 60:
			var p := PackedByteArray([randi() % 20])
			for k in randi() % 60: p.append(randi())
			q.send(n % 4, p, ENetPacketPeer.FLAG_RELIABLE)
	e.destroy()
