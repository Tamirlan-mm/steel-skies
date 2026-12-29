class_name Online extends Node
## Everything about playing together that is not on the screen: the room, who comes and goes, the way from the room
## into the fight and back. main.gd builds the world and the battle, the screens are RoomUi's.

signal changed                       ## the room, or what is known of the others
signal closed(why: String)           ## the room is gone: back to the hangar
signal wanted(r: Roster)             ## a fight has to be built
signal go                            ## it begins
signal back                          ## it is over, back to the room

var wait := [90000, 180000]          ## ms the host waits for whoever loads: before the fight, and while the others are at it already

var link := Link.new()
var room: Room                       ## null: alone
var host: Host
var guest: Guest
var finder := Finder.new()
var port := Port.new()
var nick := ""
var battle: Battle
var why := ""                        ## why the last room was left
var tries := false                   ## knocking at a door
var wish: Roster                     ## the fight that is to be built, or is on; when it is another one or none, that one has been called off
var _index := {}                     ## the room's tank -> its place in the fight
var _loading := {}                   ## who is still loading the fight: number -> since when, ms
var _plans := {}                     ## guests of the fight -> where they sit: [tank of the room, seat]
var _built := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	link.data = Link.print_of()          # only now are the packs there, and the map in them
	link.came.connect(_came)
	link.went.connect(_went)
	link.got.connect(_got)
	link.joined.connect(func(_me: int) -> void: tries = false)
	link.lost.connect(_lost)


func _exit_tree() -> void:
	link.close("Хозяин закрыл игру")
	finder.stop()
	port.close()
	Port.finish()


func _process(_dt: float) -> void:
	finder.step()
	port.step()
	# in a fight they listen themselves, at every step of the physics
	if host == null and guest == null or battle == null or not battle.can_process(): link.poll()
	if host != null and _built: _wait()


func hosting() -> bool:
	return room != null and link.hosting


func me() -> Room.Person:
	return room.person(link.me) if room != null else null


# ---- the door

func create(name_: String) -> bool:
	leave()
	nick = _name(name_, 1)
	if link.open() != OK: return false
	room = Room.new()
	var p := Room.Person.new()
	p.id = Link.HOST
	p.name = nick
	room.people.append(p)
	finder.tell(func() -> Array: return [link.port, nick, room.people.size(), room.phase != Room.Phase.ROOM])
	port.ask(link.port)
	changed.emit()
	return true


func join(address: String, at: int, name_: String) -> bool:
	leave()
	nick = Link.clean(name_)
	tries = link.join(address, at, nick) == OK
	return tries


func _name(s: String, n: int) -> String:
	s = Link.clean(s)
	return s if s != "" else "Танкист %d" % n


func leave(why_ := "Хозяин закрыл комнату") -> void:
	finder.stop()
	port.close()
	link.close(why_)
	_part()
	room = null
	tries = false


## The fight is no more, as far as this game is concerned.
func _part() -> void:
	if host != null: host.queue_free()
	if guest != null: guest.queue_free()
	host = null
	guest = null
	battle = null
	wish = null
	_built = false
	_loading.clear()
	_plans.clear()


func _came(id: int, name_: String) -> void:
	var p := Room.Person.new()
	p.id = id
	p.name = _name(name_, id)
	# two of the same name are told apart by their number
	if room.people.any(func(o: Room.Person) -> bool: return o.name == p.name): p.name = "%s (%d)" % [p.name.left(Link.NAME_LONG - 5), id]
	room.people.append(p)
	_tell()


func _went(id: int, _why: String) -> void:
	var p := room.person(id)
	if p == null: return
	room.people.erase(p)
	_loading.erase(id)
	_plans.erase(id)
	if host != null:
		host.drop(id)
		if battle != null and host.on: battle.said.emit("%s вышел из игры. Его место занял экипаж" % p.name, "plain")
	_tell()


func _lost(why_: String) -> void:
	tries = false
	why = why_
	_part()
	room = null
	closed.emit(why_)


# ---- the room

## To everybody, whenever something in it has changed.
func _tell() -> void:
	if hosting():
		var w := Wire.new()
		w.u8(0)
		room.out(w)
		link.send_all(Link.Say.ROOM, w)
	changed.emit()


enum Ask { SIT, READY }


func sit(tank: int, seat: int) -> void:
	if hosting():
		if room.phase == Room.Phase.ROOM and room.sit(me(), tank, seat): _tell()
		return
	var w := Wire.new()
	w.u8(Ask.SIT)
	w.u8(tank + 1)
	w.u8(seat + 1)
	link.send(Link.HOST, Link.Say.ASK, w)


func ready(yes: bool) -> void:
	var w := Wire.new()
	w.u8(Ask.READY)
	w.u8(int(yes))
	link.send(Link.HOST, Link.Say.ASK, w)


## The host puts somebody out, wherever he is, and he does not come straight back.
func kick(id: int) -> void:
	if hosting() and id != Link.HOST: link.ban(id)


## What only the host may do with it: `what` gets the room.
func change(what: Callable) -> void:
	if not hosting() or room.phase != Room.Phase.ROOM: return
	what.call(room)
	_tell()


func _asks(id: int, r: Wire) -> void:
	var p := room.person(id)
	var what := r.r8()
	if p == null or not room.heard(p): return
	match what:
		Ask.SIT:
			var tank := r.r8() - 1
			var seat := r.r8() - 1
			if r.bad: return
			if room.phase == Room.Phase.ROOM:
				if room.sit(p, tank, seat): _tell()
			elif p.here: _late(p, tank, seat)
		Ask.READY:
			var yes := r.r8() != 0
			if r.bad or room.phase != Room.Phase.ROOM or p.ready == yes: return
			p.ready = yes
			_tell()


# ---- into the fight

## The host has pressed the button.
func start() -> void:
	if not hosting() or room.lacks() != "": return
	_index.clear()
	var r := room.roster(_index)
	var own := me()
	r.mine = _index[own.tank]
	r.seat = own.seat
	room.phase = Room.Phase.LOADING
	for i in room.tanks.size(): room.tanks[i].out = not _index.has(i)
	for p in room.people:
		p.here = false
		if p.id == Link.HOST: continue
		_plans[p.id] = [p.tank, p.seat]
	_tell()
	link.flush()
	wish = r
	wanted.emit(r)


## Main has made a battle and is about to fill it.
func takes(b: Battle) -> void:
	battle = b
	if link.hosting: host = Host.new().setup(b, link)
	else: guest = Guest.new().setup(b, link)
	add_child(host if host != null else guest)


## And it stands: nothing moves in it until everybody is there.
func stands() -> void:
	battle.process_mode = Node.PROCESS_MODE_DISABLED
	_built = true
	if guest != null:
		guest.begin()
		guest.names = func(s: int) -> String: return _there(s)
		link.send(Link.HOST, Link.Say.READY, null)
		return
	host.seated.connect(_moved)
	for id: int in _plans: _seat(id)
	# whoever was to have it has gone while this game was loading
	for t: Tank in battle.mates.keys(): if (battle.mates[t] as Mates).people.is_empty(): battle.crewed(t, [])
	_tell()


func _seat(id: int) -> void:
	var p := room.person(id)
	var m := host.admit(id, p.name, battle.tanks[_index[_plans[id][0]]], _plans[id][1])
	if m == null:
		p.here = true
		return
	_loading[id] = Time.get_ticks_msec()
	link.send(id, Link.Say.PREPARE, host.plan(m))


func _wait() -> void:
	for id: int in _loading.keys(): if Time.get_ticks_msec() - int(_loading[id]) > wait[int(host.on)]: link.kick(id, Link.No.SLOW)
	if host.on or not _loading.is_empty(): return
	room.phase = Room.Phase.FIGHT
	for p in room.people: if _plans.has(p.id): link.send(p.id, Link.Say.START, null)
	_begin()
	host.begin()
	_tell()


func _begin() -> void:
	battle.process_mode = Node.PROCESS_MODE_PAUSABLE
	go.emit()


## Somebody comes while they fight: he may take a free seat on a side that is open to people.
func _late(p: Room.Person, tank: int, seat: int) -> void:
	if host == null or not host.on or not _index.has(tank) or not room.open(tank) or seat < 0 or seat >= Room.SEATS or room.at(tank, seat) != null: return
	p.tank = tank
	p.seat = seat
	p.here = false
	_plans[p.id] = [tank, seat]
	_seat(p.id)
	if p.here: room._clear(p)
	else:
		p.seat = host.guests[p.id].man.seat
		battle.said.emit("%s садится в танк: %s" % [p.name, Room.tank_name(room.tanks[tank].id)], "plain")
	_tell()


## Somebody has gone to another seat in his tank.
func _moved() -> void:
	for id: int in host.guests:
		var p := room.person(id)
		if p != null: p.seat = -1 if host.guests[id].man.idle else host.guests[id].man.seat
	_tell()


## The host's own seat, which nobody tells of, and what is lost.
func _physics_process(_dt: float) -> void:
	if host == null or not host.on or battle == null: return
	var s := -1 if battle.player.idle else int(battle.player.seat)
	var news := me().seat != s
	me().seat = s
	for i: int in _index:
		if room.tanks[i].lost or battle.tanks[_index[i]].alive(): continue
		room.tanks[i].lost = true
		news = true
	if news: _tell()


## How it goes on after the fight, for the hud.
func onward() -> String:
	return "Enter — все в комнату" if hosting() else "Хозяин вернёт всех в комнату"


## Whom the fight still waits for, as far as this game knows.
func waits() -> String:
	if not hosting() or _loading.is_empty(): return "Ждём остальных…"
	return "Ждём: %s" % ", ".join(_loading.keys().map(func(id: int) -> String: return room.person(id).name))


## The others in our tank: "Вася наводчик, Петя мехвод"; "" if there is nobody.
func mates() -> String:
	var own := me()
	if own == null or battle == null: return ""
	return ", ".join(room.crew(own.tank).filter(func(p: Room.Person) -> bool: return p != own and p.seat >= 0 and not p.here).map(func(p: Room.Person) -> String: return "%s — %s" % [p.name, battle.man(Player.ROLES[p.seat])]))


## Who else sits in that seat of our tank.
func _there(s: int) -> String:
	var own := me()
	if own == null: return ""
	for p in room.people: if p.id != own.id and p.tank == own.tank and p.seat == s and not p.here: return p.name
	return ""


## The host ends it: everybody to the room.
func home() -> void:
	if not hosting():
		leave()
		return
	link.send_all(Link.Say.BACK, null)
	_home()


func _home() -> void:
	_part()
	if hosting():
		room.phase = Room.Phase.ROOM
		for t: Dictionary in room.tanks: t.merge({"lost": false, "out": false}, true)
		for p in room.people:
			p.here = true
			p.ready = false
			if p.tank >= 0 and (p.seat < 0 or room.crew(p.tank).any(func(o: Room.Person) -> bool: return o != p and o.seat == p.seat)): room._clear(p)
		_tell()
	back.emit()


# ---- what comes

func _got(id: int, what: int, r: Wire) -> void:
	if link.hosting:
		match what:
			Link.Say.ASK: _asks(id, r)
			Link.Say.READY:
				if not _loading.has(id) or host == null or not host.guests.has(id): return
				_loading.erase(id)
				host.full(id)
				changed.emit()
				if host.on:
					link.send(id, Link.Say.START, null)
			_: if host != null: host.hear(id, what, r)
		return
	match what:
		Link.Say.ROOM:
			r.r8()
			var now := Room.read(r)
			if now == null: return
			room = now
			changed.emit()
		Link.Say.PREPARE:
			var plan := Guest.plan(r)
			if plan == null:
				leave()
				_lost("Не понимаю, что прислал хозяин")
				return
			wish = plan
			wanted.emit(plan)
		Link.Say.START:
			if guest == null: return
			_begin()
		Link.Say.BACK: _home()
		_: if guest != null: guest.hear(what, r)
