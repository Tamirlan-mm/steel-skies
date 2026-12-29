class_name Lobby extends RefCounted
## What there is to see and to press before an online fight, without a picture of it: `state()` is the whole of it as
## plain values, the functions below are everything that can be done. The papers show the one and call the others
## (ui/desk/pages_room.gd); whatever they look like, nothing has to be known there of Online, Room or the wire.

signal changed                   ## state() is another one now
signal named(nick: String)       ## he has called himself so: to be kept for the next time

const PHASES := ["room", "loading", "fight"]
const MODES := ["together", "duel"]
const WAYS := ["none", "asking", "open", "shut"]
const HELP := "Адрес верный, а ответа нет? Попроси хозяина разрешить игре доступ в брандмауэре Windows и посмотреть на листе комнаты, что делать, если друг не может войти."

var net: Online
var nick := ""
var _word := ""                  ## something that did not work here, before Online could try


func setup(n: Online, nick_: String) -> Lobby:
	net = n
	nick = nick_
	for s: Signal in [net.changed, net.finder.changed, net.port.answered]: s.connect(_news)
	net.closed.connect(func(_why: String) -> void: look())         # he is at the door again
	return self


func _news() -> void:
	changed.emit()


# ---- what there is

## {page: "door" or "room", nick, word, help, busy, found, and in a room what _room says}
##   word   why something did not work, in words for him; "": nothing to say
##   help   what to check when nobody has answered; "" otherwise
##   busy   he is knocking at a door
##   found  the rooms heard in this network: [{key, name, people, fight, same (the version is ours), version}]
func state() -> Dictionary:
	var out := {"page": "door" if net.room == null else "room", "nick": nick, "word": _word if _word != "" else net.why, "help": HELP if _word == "" and net.why == Link.SILENT and not net.tries else "", "busy": net.tries, "found": []}
	for k: String in net.finder.rooms:
		var r: Dictionary = net.finder.rooms[k]
		out.found.append({"key": k, "name": r.name, "people": r.people, "fight": r.fight, "same": r.protocol == Link.PROTOCOL and r.version == Link.game(), "version": r.version})
	if net.room != null and net.me() != null: out.merge(_room(net.room, net.me()))
	return out


## host     he is the one who sets everything and starts
## owner    the host's name
## phase    "room", "loading" or "fight";  mode: "together" (against the machine) or "duel"
## bots     tanks without people are driven by the machine; else they stay away
## set      he may change the rules now;  lacks: why it cannot start yet, "": it can
## me       {id, ready, tank, seat (-1: none), here (in the room, not in the fight)}
## people   [{id, name, me, host, ready, seated, here}]
## sides    [{nation, name, many, most, tanks: [{index, id, name, kinds, lost, out (it stays away from the fight that is on), open (people may sit there), seats}]}]
##          seats, in the order of Player.Seat: [{who ("": nobody), id, mine, ready, free (he may sit down there now)}]
## way      how the others get in, for the host: {state (WAYS), code, port, why, home (own addresses, those that reach
##          farthest first), tips (what he can do if they do not get in: sentences)}
func _room(r: Room, me: Room.Person) -> Dictionary:
	var owner := r.person(Link.HOST)
	var out := {
		"host": net.hosting(), "owner": owner.name if owner != null else "", "phase": PHASES[r.phase], "mode": MODES[r.mode], "bots": r.bots,
		"set": net.hosting() and r.phase == Room.Phase.ROOM, "lacks": r.lacks(),
		"me": {"id": me.id, "ready": me.ready, "tank": me.tank, "seat": me.seat, "here": me.here},
		"people": [], "sides": [], "way": {},
	}
	for p in r.people: out.people.append({"id": p.id, "name": p.name, "me": p == me, "host": p.id == Link.HOST, "ready": p.ready, "seated": p.tank >= 0, "here": p.here})
	var may := r.phase == Room.Phase.ROOM or r.phase == Room.Phase.FIGHT and me.here
	for side in 2:
		var nation := Room.nation(r.nations[side])
		var tanks: Array = []
		for i in r.tanks.size():
			var t: Dictionary = r.tanks[i]
			if t.side != side: continue
			var seats: Array = []
			for s in Room.SEATS:
				var p := r.at(i, s)
				seats.append({"who": p.name if p != null else "", "id": p.id if p != null else 0, "mine": p == me, "ready": p != null and (p.ready or p.id == Link.HOST), "free": p == null and may and r.open(i) and not t.lost and not t.out})
			tanks.append({"index": i, "id": t.id, "name": Room.tank_name(t.id), "kinds": nation.tanks.size(), "lost": t.lost, "out": t.out, "open": r.open(i), "seats": seats})
		out.sides.append({"nation": nation.id, "name": nation.name, "many": tanks.size(), "most": Room.MOST, "tanks": tanks})
	if net.hosting():
		var port := net.port
		var own := home()
		out.way = {"state": WAYS[port.state], "code": Invite.write(port.address, net.link.port) if Port.public(port.address) else "", "port": net.link.port, "why": port.why, "home": own, "tips": tips(port, net.link.port, own)}
	return out


## This computer's own addresses, a few: first the one in a virtual network or, without a router, in the whole world, then those in the networks here.
static func home(all := Array(IP.get_local_addresses())) -> Array:
	var own := all.filter(func(a: String) -> bool: return a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254."))
	return (own.filter(Port.public) + own.filter(func(a: String) -> bool: return not Port.public(a))).slice(0, 5)


## Radmin VPN gives its computers 26.x.x.x, Hamachi 25.x.x.x.
static func virtual(a: String) -> bool:
	return a.begins_with("26.") or a.begins_with("25.")


## What the host can do when his friends do not get in, the likeliest first. `at`: the port, `own`: as home() has it.
static func tips(port: Port, at: int, own: Array) -> Array:
	if port.state == Port.State.ASKING: return []
	var out: Array = []
	if port.state == Port.State.SHUT:
		var net_ := own.filter(virtual)
		var world := own.filter(func(a: String) -> bool: return Port.public(a) and not virtual(a))
		var here := own.filter(func(a: String) -> bool: return not Port.public(a))
		if not world.is_empty(): out.append("Этот компьютер виден всем и без роутера: дай друзьям его адрес, %s:%d." % [world[0], at])
		elif port.address != "" and not Port.public(port.address): out.append("Открывать порт в роутере бесполезно: провайдер держит тебя за общим адресом. Проще всего, если комнату создаст кто-то из друзей.")
		else: out.append("Зайди в настройки роутера, открой порт UDP %d на этот компьютер%s и дай друзьям %s." % [at, " (%s)" % here[0] if not here.is_empty() else "", "код" if Port.public(port.address) else "свой внешний адрес с портом, вот так: адрес:%d" % at])
		out.append("Или заведи с друзьями общую виртуальную сеть, например Radmin VPN или Hamachi, и дай им свой адрес в ней%s." % (": %s:%d" % [net_[0], at] if not net_.is_empty() else ""))
	out.append("Когда Windows спросит, пускать ли игру в сеть, разреши и частные, и общедоступные сети. Если уже отказал, разреши ей доступ в настройках брандмауэра Windows.")
	return out


# ---- the door

## The door is opened: rooms in this network are listened for from now on.
func look() -> void:
	if net.room == null: net.finder.look()
	_news()


func call_me(s: String) -> void:
	s = Link.clean(s)
	if s == nick: return
	nick = s
	named.emit(s)


func create() -> void:
	_try()
	if not net.create(nick): _fail("Не могу открыть порт: его занимает другая программа")


## By what a friend has sent: his code, or an address with or without a port.
func join(text: String) -> void:
	var to := Invite.any(text)
	if text.strip_edges() == "": _fail("Сначала введи код или адрес")
	elif to.is_empty(): _fail("В коде ошибка: в нём 12 букв и цифр. Проверь или попроси прислать ещё раз")
	else: _knock(to.address, to.port)


## One of `found`.
func enter(key: String) -> void:
	var r: Dictionary = net.finder.rooms.get(key, {})
	if not r.is_empty(): _knock(r.address, r.port)


func _knock(address: String, port: int) -> void:
	_try()
	if net.join(address, port, nick): _news()
	else: _fail("Такого адреса нет")


func _try() -> void:
	_word = ""
	net.why = ""


func _fail(s: String) -> void:
	_word = s
	look()


## Out of the room, or away from the door it knocks at; what was said is forgotten.
func leave() -> void:
	net.leave()
	_try()
	_news()


## The screen is closed: nobody listens for rooms any more.
func shut() -> void:
	if net.room == null: net.finder.stop()


# ---- in the room

func sit(tank: int, seat: int) -> void:
	net.sit(tank, seat)


func stand() -> void:
	net.sit(-1, -1)


func ready(yes: bool) -> void:
	net.ready(yes)


## These only the host's screen may call; from another they do nothing.
func start() -> void:
	net.start()


## Out with him, and he does not come straight back.
func kick(id: int) -> void:
	net.kick(id)


func set_mode(mode: String) -> void:
	net.change(func(r: Room) -> void: r.set_mode(maxi(0, MODES.find(mode)) as Room.Mode))


func set_bots(yes: bool) -> void:
	net.change(func(r: Room) -> void: r.bots = yes)


func set_many(side: int, n: int) -> void:
	net.change(func(r: Room) -> void: r.set_many(side, n))


## The next nation in the book for that side; if it is the other side's, the two change places.
func next_nation(side: int) -> void:
	net.change(func(r: Room) -> void:
		var book := Room.book()
		r.set_nation(side, book[(book.find(Room.nation(r.nations[side])) + 1) % book.size()].id))


func next_kind(tank: int) -> void:
	net.change(func(r: Room) -> void:
		if tank < 0 or tank >= r.tanks.size(): return
		var kinds: Array = Room.nation(r.nations[r.tanks[tank].side]).tanks
		var k := kinds.find_custom(func(t: Dictionary) -> bool: return t.id == r.tanks[tank].id)
		r.set_kind(tank, kinds[(k + 1) % kinds.size()].id))


func distribute() -> void:
	net.change(func(r: Room) -> void: r.distribute())
