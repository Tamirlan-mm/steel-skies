class_name Link extends RefCounted
## The wire itself: ENet over UDP between the game of the one who has made the room and the others. Whoever comes
## says first which game he has; another protocol, version or other data is turned away with a word why, for two
## different games would fight two different fights. It knows nothing of tanks.
##
## A thread of its own listens and answers, whatever the game does meanwhile. ENet sends again what was lost after as
## long as the way took lately, and a game that built a map for ten seconds without a word made it believe in a way of
## ten seconds: one packet lost after that, and it waited until it gave the other up.

signal came(who: int, name: String)              ## at the host: he has said who he is, and is let in
signal went(who: int, why: String)               ## he has left, or is not heard any more
signal got(who: int, what: int, r: Wire)         ## a message, its first byte taken off
signal joined(me: int)                           ## at a guest: the host has let us in
signal lost(why: String)                         ## and has turned us away, closed the room, or is gone

## Goes up with every change of what the bytes mean.
const PROTOCOL := 2
const MAGIC := 0x54333431            ## "T341"
const PORT := 27341
const MOST := 16                     ## people in a room, the host too
const HOST := 1
const NAME_LONG := 20
const BUSY := 400                    ## packets a second from one of them: more is no player
const BUSY_BYTES := 120000
const PATIENCE := [32, 5000, 12000]  ## ENet's: when a silent one is given up, ms
const FIT := 1150                    ## bytes that go into one datagram whatever the way
const PULSE := 100                   ## ms between two beats that do nothing but measure the way
const NAP := 1500                    ## us the thread sleeps between two looks
const FULL_BOX := 6000               ## messages that may lie there unread at a guest; of news half as many
const LONG := 1024                   ## bytes: no guest has more to say at once
const FLOOD := 1000                  ## messages of one guest that may lie unread at the host, however long it builds the map: more is no player
const STALE := 200                   ## and news of his: what comes after that would be old before it is read
const DOORS := 128                   ## who may knock at the same time; how many are let in says MOST
const REST := 180000                 ## ms he whom the host has put out is not let in again; the second time for good
const SILENT := "Не отвечает. Проверь адрес или код и что у хозяина игра открыта"

enum Way { ORDER, NEWS, STATE, BEAT }      ## channels: what must come in its order; what is only good while fresh; what must come but may come later; the pulse
## HELLO .. BYE: the door. ROOM, ASK: the room and what somebody wants of it. PREPARE, READY, FULL, START, BACK: into the
## fight and out of it. LOG, PART, SNAP, SEAT: how the fight goes. WORK, HAND: what a guest does at his seat.
enum Say { HELLO, WELCOME, REFUSE, BYE, ROOM, ASK, PREPARE, READY, FULL, START, BACK, LOG, PART, SNAP, SEAT, WORK, HAND, BEAT }
enum No { NONE, PROTOCOL, VERSION, DATA, FULL, KICKED, CLOSED, SLOW, SHUT }

var hosting := false
var on := false
var me := 0
var port := 0
var version := game()
var data := print_of()
var why_no := ""
var sent_bytes := 0
var got_bytes := 0
var _net: ENetConnection
var _peers := {}             ## number -> ENetPacketPeer
var _who := {}               ## the peer's instance id -> number
var _known := {}             ## number -> true: he has said his name
var _since := {}             ## number -> when he knocked, ms
var _count := {}             ## number -> [ms, packets, bytes, how often it was too much]
var _shut := {}              ## address -> ms until which nobody is let in from there
var _name := ""
var _until := 0              ## ms: how long an answer is waited for
var _thread: Thread
var _lock := Mutex.new()     ## everything of ENet's, _box, _many and _alive are touched only under it
var _box: Array = []         ## what has come and is not read yet: [kind, peer, bytes]
var _many := {}              ## peer -> how many messages of his lie there
var _alive: Array[ENetPacketPeer] = []       ## who gets the pulse
var _stop := false


## What stands in the project: the version of the game.
static func game() -> String:
	return str(ProjectSettings.get_setting("application/config/version", "0"))


## A print of all numbers the two games have to share: armour, shells, the parts, the map.
static func print_of() -> int:
	var all := PackedByteArray()
	for f: String in ["data/real.json", "data/tanks.json", "data/anatomy_tiger.json", "data/anatomy_t34.json", "data/shape_tiger.bin", "data/shape_t34.bin", "assets/places/malinava/place.json", "assets/places/malinava/kinds.bin", "assets/places/malinava/height.f32", "assets/flora/kit.json", "assets/village/kit.json"]:
		all.append_array(FileAccess.get_md5("res://" + f).to_utf8_buffer())
	return hash(all) & 0xffffffff


# ---- opening and closing

func open(at := PORT) -> Error:
	close()
	# the usual port, or the next free one after it
	for i in 8:
		var net := ENetConnection.new()
		var e := net.create_host_bound("*", at + i, DOORS, Way.size())
		if e == OK:
			_net = net
			port = at + i
			hosting = true
			on = true
			me = HOST
			_listen()
			return OK
		if at == 0: break
	return ERR_CANT_CREATE


func join(address: String, at: int, nick: String) -> Error:
	close()
	_net = ENetConnection.new()
	var e := _net.create_host(1, Way.size())
	var p: ENetPacketPeer = _net.connect_to_host(address, at, Way.size()) if e == OK else null
	if p == null:
		if e == OK: _net.destroy()
		_net = null
		return ERR_CANT_CONNECT
	_name = clean(nick)
	_until = Time.get_ticks_msec() + 8000
	hosting = false
	on = true
	why_no = ""
	_take(p, HOST)
	_listen()
	return OK


func close(why := "") -> void:
	if _net == null: return
	_deaf()
	if on:
		if hosting: send_all(Say.BYE, _words(why))
		for id: int in _peers: _part(_peers[id])
		_net.flush()
		_net.service(0)
	_end()


func _end() -> void:
	if _net != null: _net.destroy()
	_net = null
	on = false
	hosting = false
	me = 0
	for d: Dictionary in [_peers, _who, _known, _since, _count, _shut, _many]: d.clear()
	_alive.clear()
	_box.clear()


func _words(s: String) -> Wire:
	var w := Wire.new()
	w.text(s)
	return w


## He may be gone already, and the news of it still lies in the box.
func _part(p: ENetPacketPeer) -> void:
	if p.get_state() != ENetPacketPeer.STATE_DISCONNECTED: p.peer_disconnect_later()


func _take(p: ENetPacketPeer, id: int) -> void:
	_peers[id] = p
	_who[p.get_instance_id()] = id
	_since[id] = Time.get_ticks_msec()


## The other end has answered. Nothing is held back when the line gets slow: what is late is of no use, what is needed is small.
func _tune(p: ENetPacketPeer) -> void:
	_lock.lock()
	if p.get_state() == ENetPacketPeer.STATE_CONNECTED:          # else he is gone again, and the news of it comes next
		p.throttle_configure(5000, 32, 0)
		p.set_timeout(PATIENCE[0], PATIENCE[1], PATIENCE[2])
		_alive.append(p)
	_lock.unlock()


func others() -> Array:
	return _known.keys()


## Round trip in ms, as ENet has it, and how far it swings.
func trip(id := HOST) -> Vector2:
	if not _peers.has(id): return Vector2.ZERO
	var p: ENetPacketPeer = _peers[id]
	_lock.lock()
	var out := Vector2.ZERO
	if p.get_state() != ENetPacketPeer.STATE_DISCONNECTED: out = Vector2(p.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME), p.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME_VARIANCE))
	_lock.unlock()
	return out


# ---- the thread

func _listen() -> void:
	_stop = false
	_thread = Thread.new()
	_thread.start(_ear)


func _deaf() -> void:
	if _thread == null: return
	_stop = true
	_thread.wait_to_finish()
	_thread = null


func _ear() -> void:
	var beat := 0
	while not _stop:
		_lock.lock()
		for i in 400:
			var e := _net.service(0)
			var kind: int = e[0]
			if kind == ENetConnection.EVENT_NONE or kind == ENetConnection.EVENT_ERROR: break
			var p: ENetPacketPeer = e[1]
			var bytes := PackedByteArray()
			if kind == ENetConnection.EVENT_RECEIVE:
				bytes = p.get_packet()
				if bytes.size() == 1 and bytes[0] == Say.BEAT: continue
				var n := int(_many.get(p, 0)) + 1
				if n > (STALE if hosting else FULL_BOX / 2) and e[3] == Way.NEWS: continue
				if n > FULL_BOX and not hosting: continue
				_many[p] = n
				if hosting and (n > FLOOD or bytes.size() > LONG):
					# out with him now: what others have said must not be lost for his sake
					p.peer_disconnect_now()
					kind = ENetConnection.EVENT_DISCONNECT
					bytes.clear()
			if kind == ENetConnection.EVENT_DISCONNECT:
				_alive.erase(p)
				if hosting: _box = _box.filter(func(q: Array) -> bool: return q[1] != p)      # whoever is gone leaves nothing behind
			_box.append([kind, p, bytes])
		var now := Time.get_ticks_msec()
		if now >= beat:
			beat = now + PULSE
			for p in _alive: p.send(Way.BEAT, PackedByteArray([Say.BEAT]), ENetPacketPeer.FLAG_RELIABLE)
		_lock.unlock()
		OS.delay_usec(NAP)


# ---- sending

static func letter(what: int, body: Wire) -> PackedByteArray:
	var out := PackedByteArray([what])
	if body != null: out.append_array(body.b)
	return out


func send(id: int, what: int, body: Wire, way := Way.ORDER) -> void:
	send_raw(id, letter(what, body), way)


func send_raw(id: int, p: PackedByteArray, way := Way.ORDER) -> void:
	if not _peers.has(id): return
	var flags := ENetPacketPeer.FLAG_RELIABLE
	# news may overtake one another: whoever reads them sorts them by their tick
	if way == Way.NEWS: flags = ENetPacketPeer.FLAG_UNSEQUENCED if p.size() <= FIT else ENetPacketPeer.FLAG_UNRELIABLE_FRAGMENT
	_lock.lock()
	var to: ENetPacketPeer = _peers[id]
	if to.get_state() == ENetPacketPeer.STATE_CONNECTED:         # he may be gone, and the news of it still lies in the box
		to.send(way, p, flags)
		sent_bytes += p.size()
	_lock.unlock()


func send_all(what: int, body: Wire, way := Way.ORDER) -> void:
	var p := letter(what, body)
	for id: int in _known: send_raw(id, p, way)


## Out with it now, not at the next look.
func flush() -> void:
	if _net == null: return
	_lock.lock()
	_net.flush()
	_lock.unlock()


# ---- listening

func poll() -> void:
	if _net == null: return
	_lock.lock()
	var box := _box
	_box = []
	_many.clear()
	_lock.unlock()
	for q: Array in box:
		match q[0]:
			ENetConnection.EVENT_CONNECT: _connected(q[1])
			ENetConnection.EVENT_DISCONNECT: _disconnected(q[1])
			ENetConnection.EVENT_RECEIVE: _received(q[1], q[2])
		if _net == null: return          # one of them was the end of it
	var now := Time.get_ticks_msec()
	if hosting:
		# whoever knocks and does not say who he is
		for id: int in _peers.keys(): if not _known.has(id) and now - int(_since[id]) > 5000: _drop(id)
	elif me == 0 and now > _until: _fail(SILENT)


func _connected(p: ENetPacketPeer) -> void:
	if hosting:
		var id := HOST + 1           # the smallest that is free: it goes over the wire as one byte
		while _peers.has(id): id += 1
		_take(p, id)
		_tune(p)
		return
	_tune(p)
	_until = Time.get_ticks_msec() + 90000          # the line stands: a host who is silent now is building the map
	var w := Wire.new()
	w.u32(MAGIC)
	w.u16(PROTOCOL)
	w.text(version)
	w.u32(data)
	w.text(_name)
	send(HOST, Say.HELLO, w)
	flush()


func _disconnected(p: ENetPacketPeer) -> void:
	var id: int = _who.get(p.get_instance_id(), 0)
	if id == 0: return
	if hosting:
		var known := _known.has(id)
		_forget(id)
		if known: went.emit(id, "связь потеряна")
	else: _fail("Связь с хозяином потеряна" if me else SILENT if why_no == "" else why_no)


func _forget(id: int) -> void:
	if _peers.has(id): _who.erase((_peers[id] as ENetPacketPeer).get_instance_id())
	for d: Dictionary in [_peers, _known, _since, _count]: d.erase(id)


## Out with him, at the host.
func _drop(id: int, no := No.NONE) -> void:
	if not _peers.has(id): return
	var p: ENetPacketPeer = _peers[id]
	if no != No.NONE: send(id, Say.REFUSE, _refusal(no))
	var known := _known.has(id)
	_forget(id)
	_lock.lock()
	_alive.erase(p)
	_part(p)
	_lock.unlock()
	if known: went.emit(id, "")


func kick(id: int, no := No.KICKED) -> void:
	_drop(id, no)


## Out with him, and he does not come straight back.
func ban(id: int) -> void:
	if not _peers.has(id): return
	var a := _from(_peers[id])
	if a != "": _shut[a] = (1 << 60) if _shut.has(a) else Time.get_ticks_msec() + REST
	kick(id)


## The address he speaks from; "": he is gone.
func _from(p: ENetPacketPeer) -> String:
	_lock.lock()
	var a := p.get_remote_address() if p.get_state() != ENetPacketPeer.STATE_DISCONNECTED else ""
	_lock.unlock()
	return a


## This one letter has to be understood by every version there will ever be: number, then words.
func _refusal(no: int) -> Wire:
	var w := Wire.new()
	w.u32(MAGIC)
	w.u8(no)
	w.u16(PROTOCOL)
	w.text(version)
	return w


func _fail(why: String) -> void:
	_deaf()
	_end()
	lost.emit(why)


func _received(p: ENetPacketPeer, bytes: PackedByteArray) -> void:
	var id: int = _who.get(p.get_instance_id(), 0)
	if id == 0 or bytes.is_empty(): return
	got_bytes += bytes.size()
	if hosting and not _sane(id, bytes.size()): return
	var r := Wire.new(bytes)
	var what := r.r8()
	if hosting:
		if what == Say.HELLO:
			if not _known.has(id): _greet(id, r)
		elif _known.has(id): got.emit(id, what, r)
		return
	match what:
		Say.WELCOME:
			me = r.r8()
			joined.emit(me)
		Say.REFUSE:
			if r.r32() != MAGIC: return
			why_no = why(r.r8(), r.r16(), r.rtext(40))
			_fail(why_no)
		Say.BYE: _fail(r.rtext(200) if r.left() > 1 else "Хозяин закрыл комнату")
		_: if me: got.emit(HOST, what, r)


## Nobody drowns the host.
func _sane(id: int, bytes: int) -> bool:
	var now := Time.get_ticks_msec()
	if not _count.has(id): _count[id] = [now, 0, 0, 0]
	var c: Array = _count[id]
	if now - int(c[0]) >= 1000:
		c[3] = int(c[3]) + 1 if int(c[1]) > BUSY or int(c[2]) > BUSY_BYTES else 0
		c[0] = now
		c[1] = 0
		c[2] = 0
	c[1] += 1
	c[2] += bytes
	if int(c[3]) >= 4 or int(c[1]) > BUSY * 20:
		_drop(id, No.KICKED)
		return false
	return int(c[1]) <= BUSY and int(c[2]) <= BUSY_BYTES


func _greet(id: int, r: Wire) -> void:
	var magic := r.r32()
	var protocol := r.r16()
	if magic != MAGIC or r.bad:
		_drop(id)
		return
	var his := r.rtext(40)
	var no := No.NONE
	if protocol != PROTOCOL: no = No.PROTOCOL
	elif his != version: no = No.VERSION
	elif r.r32() != data: no = No.DATA
	elif int(_shut.get(_from(_peers[id]), 0)) > Time.get_ticks_msec(): no = No.SHUT
	elif _known.size() >= MOST - 1: no = No.FULL
	var nick := clean(r.rtext(60))
	if no != No.NONE or r.bad:
		_drop(id, no if no != No.NONE else No.PROTOCOL)
		return
	_known[id] = true
	var w := Wire.new()
	w.u8(id)
	send(id, Say.WELCOME, w)
	came.emit(id, nick)


func why(no: int, protocol: int, his: String) -> String:
	match no:
		No.PROTOCOL, No.VERSION: return "Разные версии игры: у хозяина %s, у тебя %s. Нужна одинаковая" % [his if his != version else "%s (связь %d)" % [his, protocol], version if his != version else "%s (связь %d)" % [version, PROTOCOL]]
		No.DATA: return "Версия одна, но файлы карты или танков разные. Поставь ту же сборку, что у хозяина, целиком"
		No.FULL: return "Комната полна"
		No.KICKED: return "Хозяин убрал тебя из комнаты"
		No.SHUT: return "Хозяин убрал тебя из этой комнаты и пока не пускает обратно"
		No.SLOW: return "Бой загружался у тебя слишком долго, твоё место занял экипаж. Войди снова: сядешь в идущий бой"
	return "Хозяин не пустил"


## A name to be shown to others: one line, no more than fits.
static func clean(s: String) -> String:
	var out := ""
	for c in s.strip_edges():
		var u := c.unicode_at(0)
		if u >= 32 and u != 127 and not (u >= 0x200b and u <= 0x200f) and not (u >= 0x202a and u <= 0x202e) and not (u >= 0x2066 and u <= 0x2069): out += c
	return out.strip_edges().left(NAME_LONG)
