extends SceneTree
## The room without a picture and without a fight: several players in one process, over the real wire of this machine.
## They meet, sit down, are refused what is taken, get ready, are spread over the seats; versions that do not fit are
## turned away, and so is what only the host may do. Then the ill-willed: knocks without end, floods while the host is
## busy, letters too long, silent ones at every door; and whoever is put out does not come straight back.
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


func _pause(s: float) -> void:
	await _wait(func() -> bool: return false, s)          # by the real clock: the wire knows no other


func _initialize() -> void:
	Engine.max_fps = 120
	Port.mute = true               # the router of whoever runs this is not to be bothered
	Finder.near = true
	_words()
	_map()
	_plans()
	await process_frame
	var h := _player("Вася")
	h.look()
	ok("у двери", h.state().page == "door" and h.state().word == "")
	h.join("ABCD")
	ok("опечатка в коде: сказано словами", "ошибка" in h.state().word)
	h.join("")
	ok("пустой код: сказано словами", h.state().word != "")
	h.create()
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
	await _ill(h, a, int(s.way.port))
	_rubbish(int(s.way.port))
	await _wait(func() -> bool: return false, 1.0)       # by the real clock: the wire knows no other
	ok("мусор в порт: комната цела", h.state().people.size() == 3)

	var plan: Array = []
	h.net.wanted.connect(func(r: Roster) -> void: plan.append(r))
	h.start()
	ok("бой заказан", plan.size() == 1 and (plan[0] as Roster).tanks.size() == 3 and await _all_see(func(q: Dictionary) -> bool: return q.phase == "loading"))
	h.net.home()
	ok("отменён: все снова в комнате, никто не готов", await _all_see(func(q: Dictionary) -> bool: return q.phase == "room" and q.people.all(func(p: Dictionary) -> bool: return not p.ready and p.here)))
	h.set_bots(false)
	for l: Lobby in [a, b]: l.ready(true)
	await _all_see(func(q: Dictionary) -> bool: return q.people.all(func(p: Dictionary) -> bool: return p.ready or p.host))
	h.start()
	ok("танк, который не вышел в бой: не подбит, и мест в нём не предлагают", await _all_see(func(q: Dictionary) -> bool:
		var t: Dictionary = q.sides[0].tanks[1]
		return q.phase == "loading" and t.out and not t.lost and not q.sides[0].tanks[0].out and t.seats.all(func(p: Dictionary) -> bool: return not p.free)))
	h.net.home()
	await _all_see(func(q: Dictionary) -> bool: return q.phase == "room")
	ok("снова в комнате: он опять такой же", h.state().sides[0].tanks.all(func(t: Dictionary) -> bool: return not t.out))
	await _out(h, at)
	h.leave()
	all.erase(h)
	ok("хозяин ушёл: все у двери и знают почему", await _all_see(func(q: Dictionary) -> bool: return q.page == "door" and q.word != ""), a.state().word)
	h.create()
	ok("он создал новую: у двери она видна сама", await _wait(func() -> bool: return a.state().found.any(func(r: Dictionary) -> bool: return r.name == "Вася")))
	h.net.leave()
	var from := Time.get_ticks_msec()
	a.join("127.0.0.1:9")
	ok("никто не отвечает: сказано словами и что проверить", await _wait(func() -> bool: return a.state().word != "", 12.0) and a.state().help != "" and Time.get_ticks_msec() - from < 10000, [a.state().word, a.state().help])
	h.create()
	ok("и после этого комнаты своей сети находятся", await _wait(func() -> bool: return a.state().found.any(func(r: Dictionary) -> bool: return r.name == "Вася")))
	a.join("")
	ok("совет к одной беде не стоит под другой", a.state().help == "" and a.state().word != "", a.state().word)
	h.net.leave()
	print("faults: %d" % bad)
	quit(1 if bad else 0)


## What needs no wire: codes, own addresses, advice.
func _words() -> void:
	var code := Invite.write("93.184.216.34", 27341)
	var typed := code.replace("B", "В").replace("C", "С").replace("E", "Е").replace("H", "Н").replace("K", "К").replace("M", "М").replace("P", "Р").replace("T", "Т").replace("X", "Х").replace("Y", "у").replace("A", "а")
	ok("код с русской клавиатуры", typed != code and Invite.any(typed) == {"address": "93.184.216.34", "port": 27341}, typed)
	var own := Lobby.home(["fe80::1", "127.0.0.1", "192.168.1.5", "10.0.0.2", "169.254.7.7", "26.1.2.3"])
	ok("адрес виртуальной сети не спрятан", own == ["26.1.2.3", "192.168.1.5", "10.0.0.2"], own)
	var p := Port.new()
	ok("роутер ещё думает: советов нет", _tips(p, Port.State.ASKING, "", own).is_empty())
	ok("порт открыт: только брандмауэр", _tips(p, Port.State.OPEN, "93.184.216.34", own).size() == 1)
	for q: Array in [["роутер молчит", "", own, "порт UDP 27341", "26.1.2.3:27341"], ["чужая сеть", "100.64.3.4", ["192.168.1.5"], "бесполезно", "Radmin"], ["без роутера", "", ["93.184.216.34"], "93.184.216.34:27341", "Hamachi"]]:
		var t := _tips(p, Port.State.SHUT, q[1], q[2])
		ok("совет: %s" % q[0], t.size() == 3 and q[3] in t[0] and q[4] in t[1] and "Windows" in t[2], t)


## Three in one tank draw and rub at the same time, and their letters are long under way: in the end all have one sheet.
func _map() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var c: Array[Chart] = []
	var m: Array[Marks] = []
	var mail: Array = [[], [], []]               # to the host from whom, or from him to whom: [whose, bytes]
	for i in 3:
		c.append(Chart.new())
		m.append(Marks.new().setup(c[i]))
	var longest := 0
	var most := 0
	for turn in 900:
		var i := rng.randi() % 3
		if turn < 600 and rng.randf() < 0.5:
			var p := PackedVector2Array()
			for k in [1, 2, 40, 700][rng.randi() % 4]: p.append(Vector2(rng.randf_range(-900, 900), rng.randf_range(-900, 900)))
			c[i].marks.append({"colour": ["red", "blue"][rng.randi() % 2], "points": p})
			if rng.randf() < 0.4: c[i].marks.remove_at(rng.randi() % c[i].marks.size())
			if rng.randf() < 0.01: c[i].marks = []
			c[i].drawn.emit(c[i].marks)
		var w := m[i].step()
		if w != null:
			longest = maxi(longest, w.b.size())
			if i: mail[0].append([i, w.b])
			else: for to in [1, 2]: mail[to].append([0, w.b])
		# one letter is brought
		var to := rng.randi() % 3
		if mail[to].is_empty(): continue
		var q: Array = mail[to].pop_front()
		if q[0] != to and not m[to].take(Wire.new(q[1])): longest = 99999
		if to == 0: for g in [1, 2]: mail[g].append(q)
		most = maxi(most, m[0].all.size())
	for k in 40: for i in 3:
		for q: Array in mail[i]:
			if q[0] != i: m[i].take(Wire.new(q[1]))
			if i == 0: for g in [1, 2]: mail[g].append(q)
		mail[i].clear()
		var w := m[i].step()
		if w != null and i: mail[0].append([i, w.b])
		elif w != null: for to in [1, 2]: mail[to].append([0, w.b])
	var sheets := c.map(func(x: Chart) -> Array:
		var k := Marks.pieces(x.marks).keys()
		k.sort()
		return k)
	ok("карта одна на троих, хоть рисуй все сразу", sheets[0] == sheets[1] and sheets[0] == sheets[2] and sheets[0].size() > 5 and most > 20 and longest <= Marks.FIT, [sheets.map(func(k: Array) -> int: return k.size()), most, longest])
	# a black sheet: what is too much stays with whoever has drawn it, and is not told again and again
	var heavy := PackedVector2Array()
	for k in 60000: heavy.append(Vector2(k % 1800 - 900.0, k / 60.0))
	c[1].marks.append({"colour": "red", "points": heavy})
	c[1].drawn.emit(c[1].marks)
	var letters := 0
	for k in 1000:
		var w := m[1].step()
		if w == null: break
		letters += 1
		m[0].take(w_(w))
	ok("карта исчерчена дочерна: предел, и тишина", letters > 5 and letters < 1000 and m[1].step() == null and m[1].size <= Marks.MOST and m[0].all.size() == m[1].all.size(), [letters, m[1].size])
	var whole := Marks.new()
	ok("и тому, кто пришёл позже", whole.take(Wire.new(m[0].whole().b)) and whole.all.size() == m[0].all.size() and whole.size == m[0].size)
	var bad_ := 0
	for i in 400:
		var b := m[0].whole().b.slice(0, rng.randi() % 300)
		for k in 5: if b.size(): b[rng.randi() % b.size()] = rng.randi() % 256
		if not whole.take(Wire.new(b)): bad_ += 1
	whole.setup(c[0]).step()
	ok("мусор вместо карты: ничего не сломал", bad_ > 100 and whole.size <= Marks.MOST, bad_)
	for x in c: x.free()


## As it comes out at the other end.
func w_(w: Wire) -> Wire: return Wire.new(w.b)


## A host who means ill sends a plan of a fight that cannot be.
func _plans() -> void:
	var make := func(n: int, p: Vector3, face: float) -> Roster:
		var w := Wire.new()
		w.u8(n)
		for i in n:
			w.any("tiger")
			w.u8(i % 2)
			for k in 3: w.f32(p[k])
			w.f32(face)
		for k in 4: w.u8(0)
		return Guest.plan(Wire.new(w.b))
	ok("роспись боя: разумная принята, безумные нет", make.call(4, Vector3.ZERO, 0.0) != null and make.call(200, Vector3.ZERO, 0.0) == null and make.call(4, Vector3(INF, 0, 0), 0.0) == null and make.call(4, Vector3.ZERO, NAN) == null)


func _tips(p: Port, state: Port.State, address: String, own: Array) -> Array:
	p.state = state
	p.address = address
	return Lobby.tips(p, 27341, own)


## Somebody who is nothing but a wire: he has a seat in the room, or has not even said his name.
func _wires(n: int, port: int, link: ENetConnection = null) -> Array:
	var out: Array = []
	for i in n:
		var e := link if link != null else ENetConnection.new()
		if link == null: e.create_host(1, 4)
		out.append([e, e.connect_to_host("127.0.0.1", port, 4)])
	return out


func _stand(all_: Array) -> bool:
	return all_.all(func(q: Array) -> bool:
		(q[0] as ENetConnection).service(0)
		return (q[1] as ENetPacketPeer).get_state() == ENetPacketPeer.STATE_CONNECTED)


func _doll(port: int, nick: String) -> Link:
	var l := Link.new()
	l.join("127.0.0.1", port, nick)
	await _wait(func() -> bool:
		l.poll()
		return l.me > 0)
	return l


func _ask(l: Link, ready: bool) -> void:
	var w := Wire.new()
	w.u8(Online.Ask.READY)
	w.u8(int(ready))
	l.send(Link.HOST, Link.Say.ASK, w)


func _ill(h: Lobby, a: Lobby, port: int) -> void:
	var there := func(n: int) -> bool: return h.state().people.size() == n
	# numbers are used again
	for i in 10:
		var q := _wires(30, port)
		await _wait(_stand.bind(q), 3.0)
		for x: Array in q:
			(x[1] as ENetPacketPeer).peer_disconnect_now()
			(x[0] as ENetConnection).destroy()
	await _wait(func() -> bool: return h.net.link._peers.size() == 2, 3.0)
	var d := _player("Дима")
	d.join("127.0.0.1:%d" % port)
	ok("после трёхсот стуков вошёл и видит себя", await _wait(func() -> bool: return d.state().page == "room" and d.state().people.any(func(p: Dictionary) -> bool: return p.me and p.name == "Дима")) and int(d.state().me.id) < 6, d.state().get("me"))
	d.leave()
	all.erase(d)
	await _wait(there.bind(3))
	# nobody holds all doors
	var silent := _wires(60, port)
	await _wait(_stand.bind(silent), 3.0)
	var from := Time.get_ticks_msec()
	d.join("127.0.0.1:%d" % port)
	ok("шестьдесят молчунов у двери: он всё равно вошёл", await _wait(func() -> bool: return d.state().page == "room", 3.0), "%d мс" % (Time.get_ticks_msec() - from))
	for x: Array in silent: (x[0] as ENetConnection).destroy()
	d.leave()
	await _wait(there.bind(3))
	# he presses and presses
	var l := await _doll(port, "Дятел")
	var heard := [0]
	var count := func() -> void: heard[0] += 1
	a.net.changed.connect(count)
	from = Time.get_ticks_msec()
	var n := 0
	while Time.get_ticks_msec() - from < 1500:
		if n * 8 < (Time.get_ticks_msec() - from) * 3:         # by the clock: a fast machine makes frames enough to be put out for a flood
			for i in 3: _ask(l, n % 2 == 0 or i == 1)
			n += 3
		l.poll()
		await process_frame
	a.net.changed.disconnect(count)
	ok("буря «готов»: остальным передано не каждое", there.call(4) and heard[0] < 40 and n > 200, [n, heard[0]])
	# too long a letter
	var w := Wire.new()
	for i in 5000: w.u8(7)
	l.send(Link.HOST, Link.Say.HAND, w)
	ok("слишком длинное письмо: его нет, и призрака нет", await _wait(func() -> bool:
		l.poll()
		return there.call(3) and not l.on, 3.0))
	# the host builds a map: he reads nothing for longer than anybody waits for an answer
	l = await _doll(port, "Болтун")
	await _wait(there.bind(4))
	h.net.set_process(false)
	var stranger := _wires(1, port)
	await _wait(_stand.bind(stranger))
	for i in 6500:
		(stranger[0][1] as ENetPacketPeer).send(0, PackedByteArray([200]), ENetPacketPeer.FLAG_RELIABLE)
		if i % 100 == 0: (stranger[0][0] as ENetConnection).service(0)
	for i in 1500: _ask(l, i % 2 == 0)
	var news := Wire.new()
	news.u32(1)
	for i in 3000: a.net.link.send(Link.HOST, Link.Say.WORK, news, Link.Way.NEWS)
	await _wait(func() -> bool:
		_stand(stranger)
		l.poll()
		return false, 1.0)
	a.ready(false)
	d.join("127.0.0.1:%d" % port)
	await _pause(8.5)
	ok("хозяин занят: кто стучится, ждёт дальше", d.state().busy and d.state().word == "", d.state().word)
	h.net.set_process(true)
	ok("потоп при занятом хозяине: чужое слово дошло, затопивший вышел, новый вошёл", await _wait(func() -> bool:
		var q := h.state()
		return q.people.size() == 4 and q.people.any(func(p: Dictionary) -> bool: return p.name == "Дима") and not q.people[1].ready and q.people[1].name == "Петя", 4.0), h.state().people.map(func(p: Dictionary) -> Array: return [p.name, p.ready]))
	stranger[0][0].destroy()
	l.close()
	a.ready(true)
	d.leave()
	await _wait(func() -> bool: return there.call(3) and h.state().people[1].ready)


func _out(h: Lobby, at: String) -> void:
	var d := _player("Дима")
	all.erase(d)
	d.join(at)
	await _wait(func() -> bool: return d.state().page == "room" and h.state().people.size() == 4)
	h.kick(1)
	h.kick(99)
	d.kick(2)
	await _pause(0.2)
	ok("себя, никого и гостем: никто не вышел", h.state().people.size() == 4)
	h.kick(d.state().me.id)
	ok("хозяин убрал одного: остальные на месте", await _wait(func() -> bool: return d.state().page == "door" and h.state().people.size() == 3) and "убрал" in d.state().word, d.state().word)
	d.join(at)
	ok("сразу назад не войти, и сказано почему", await _wait(func() -> bool: return d.state().word != "") and "не пускает" in d.state().word and h.state().people.size() == 3, d.state().word)
	h.net.link._shut["127.0.0.1"] = Time.get_ticks_msec()
	d.join(at)
	ok("а потом можно", await _wait(func() -> bool: return d.state().page == "room", 3.0))
	d.leave()
	await _wait(func() -> bool: return h.state().people.size() == 3)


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
