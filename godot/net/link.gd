class_name Link extends RefCounted
## The wire itself: ENet over UDP between the game of the one who has made the room and the others. Whoever comes
## says first which game he has; another protocol, version or other data is turned away with a word why, for two
## different games would fight two different fights. It knows nothing of tanks.

signal came(who: int, name: String)              ## at the host: he has said who he is, and is let in
signal went(who: int, why: String)               ## he has left, or is not heard any more
signal got(who: int, what: int, r: Wire)         ## a message, its first byte taken off
signal joined(me: int)                           ## at a guest: the host has let us in
signal lost(why: String)                         ## and has turned us away, closed the room, or is gone

## Goes up with every change of what the bytes mean.
const PROTOCOL := 1
const MAGIC := 0x54333431            ## "T341"
const PORT := 27341
const MOST := 16                     ## people in a room, the host too
const HOST := 1
const NAME_LONG := 20
const BUSY := 400                    ## packets a second from one of them: more is no player
const BUSY_BYTES := 120000
const PATIENCE := [32, 4000, 7000]   ## ENet's: when a silent one is given up, ms
const LOADING := [32, 40000, 60000]  ## and while a map is being loaded on either side
const FIT := 1150                    ## bytes that go into one datagram whatever the way

enum Way { ORDER, NEWS, STATE }      ## channels: what must come in its order; what is only good while fresh; what must come but may come later
## HELLO .. BYE: the door. ROOM, ASK: the room and what somebody wants of it. PREPARE, READY, FULL, START, BACK: into the
## fight and out of it. LOG, PART, SNAP, SEAT: how the fight goes. WORK, HAND: what a guest does at his seat.
enum Say { HELLO, WELCOME, REFUSE, BYE, ROOM, ASK, PREPARE, READY, FULL, START, BACK, LOG, PART, SNAP, SEAT, WORK, HAND }
enum No { NONE, PROTOCOL, VERSION, DATA, FULL, KICKED, CLOSED }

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
var _next := HOST + 1
var _name := ""
var _until := 0              ## ms: how long an answer is waited for


## What stands in the project: the version of the game.
static func game() -> String:
	return str(ProjectSettings.get_setting("application/config/version", "0"))


## A print of all numbers the two games have to share: armour, shells, the parts, the map.
static func print_of() -> int:
	var all := PackedByteArray()
	for f: String in ["data/real.json", "data/tanks.json", "data/anatomy_tiger.json", "data/anatomy_t34.json", "data/shape_tiger.bin", "data/shape_t34.bin", "assets/places/malinava/place.json", "assets/flora/kit.json", "assets/village/kit.json"]:
		all.append_array(FileAccess.get_md5("res://" + f).to_utf8_buffer())
	return hash(all) & 0xffffffff


# ---- opening and closing

func open(at := PORT) -> Error:
	close()
	# the usual port, or the next free one after it
	for i in 8:
		var net := ENetConnection.new()
		var e := net.create_host_bound("*", at + i, MOST - 1 + 4, 3)
		if e == OK:
			_net = net
			port = at + i
			hosting = true
			on = true
			me = HOST
			return OK
		if at == 0: break
	return ERR_CANT_CREATE


func join(address: String, at: int, nick: String) -> Error:
	close()
	_net = ENetConnection.new()
	var e := _net.create_host(1, 3)
	if e != OK: return e
	var p := _net.connect_to_host(address, at, 3)
	if p == null: return ERR_CANT_CONNECT
	_name = clean(nick)
	_take(p, HOST)
	_until = Time.get_ticks_msec() + 8000
	hosting = false
	on = true
	return OK


func close(why := "") -> void:
	if _net == null: return
	if on:
		if hosting: send_all(Say.BYE, _words(why))
		for id: int in _peers: (_peers[id] as ENetPacketPeer).peer_disconnect_later()
		_net.flush()
		_net.service(0)
	_net.destroy()
	_net = null
	on = false
	hosting = false
	me = 0
	_peers.clear()
	_who.clear()
	_known.clear()
	_since.clear()
	_count.clear()
	_next = HOST + 1


func _words(s: String) -> Wire:
	var w := Wire.new()
	w.text(s)
	return w


func _take(p: ENetPacketPeer, id: int) -> void:
	_peers[id] = p
	_who[p.get_instance_id()] = id
	_since[id] = Time.get_ticks_msec()


## The other end has answered. Nothing is held back when the line gets slow: what is late is of no use, what is needed is small.
func _tune(p: ENetPacketPeer, id: int) -> void:
	p.throttle_configure(5000, 32, 0)
	patient(false, id)


## While somebody loads a map nobody hears of him for a good while.
func patient(yes: bool, id := 0) -> void:
	var t: Array = LOADING if yes else PATIENCE
	for k: int in _peers: if id == 0 or k == id: (_peers[k] as ENetPacketPeer).set_timeout(t[0], t[1], t[2])


func others() -> Array:
	return _known.keys()


## Round trip in ms, as ENet has it, and how far it swings.
func trip(id := HOST) -> Vector2:
	if not _peers.has(id): return Vector2.ZERO
	var p: ENetPacketPeer = _peers[id]
	return Vector2(p.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME), p.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME_VARIANCE))


func gone(id: int) -> float:
	return (_peers[id] as ENetPacketPeer).get_statistic(ENetPacketPeer.PEER_PACKET_LOSS) / 65536.0 if _peers.has(id) else 0.0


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
	sent_bytes += p.size()
	(_peers[id] as ENetPacketPeer).send(way, p, flags)


func send_all(what: int, body: Wire, way := Way.ORDER) -> void:
	var p := letter(what, body)
	for id: int in _known: send_raw(id, p, way)


## Out with it now, not at the next look.
func flush() -> void:
	if _net != null: _net.flush()


# ---- listening

func poll() -> void:
	if _net == null: return
	for i in 4000:
		if _net == null: return
		var e := _net.service(0)
		match e[0]:
			ENetConnection.EVENT_NONE: break
			ENetConnection.EVENT_ERROR: break
			ENetConnection.EVENT_CONNECT: _connected(e[1])
			ENetConnection.EVENT_DISCONNECT: _disconnected(e[1])
			ENetConnection.EVENT_RECEIVE: _received(e[1])
	if _net == null: return
	var now := Time.get_ticks_msec()
	if hosting:
		# whoever knocks and does not say who he is
		for id: int in _peers.keys(): if not _known.has(id) and now - int(_since[id]) > 5000: _drop(id)
	elif me == 0 and now > _until: _fail("Не отвечает. Проверь адрес или код и что у хозяина игра открыта")


func _connected(p: ENetPacketPeer) -> void:
	if hosting:
		var id := _next
		_next += 1
		_take(p, id)
		_tune(p, id)
		return
	_tune(p, HOST)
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
	else: _fail("Связь с хозяином потеряна" if me else "Не отвечает. Проверь адрес или код и что у хозяина игра открыта" if why_no == "" else why_no)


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
	p.peer_disconnect_later()
	if known: went.emit(id, "")


func kick(id: int) -> void:
	_drop(id, No.KICKED)


## This one letter has to be understood by every version there will ever be: number, then words.
func _refusal(no: int) -> Wire:
	var w := Wire.new()
	w.u32(MAGIC)
	w.u8(no)
	w.u16(PROTOCOL)
	w.text(version)
	return w


func _fail(why: String) -> void:
	var net := _net
	_net = null
	on = false
	me = 0
	_forget(HOST)
	if net != null: net.destroy()
	lost.emit(why)


func _received(p: ENetPacketPeer) -> void:
	var bytes := p.get_packet()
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
	elif _known.size() >= MOST - 1: no = No.FULL
	var nick := clean(r.rtext(60))
	if no != No.NONE or r.bad:
		_drop(id, no if no != No.NONE else No.PROTOCOL)
		return
	_known[id] = true
	var w := Wire.new()
	w.u8(id & 255)
	send(id, Say.WELCOME, w)
	came.emit(id, nick)


func why(no: int, protocol: int, his: String) -> String:
	match no:
		No.PROTOCOL, No.VERSION: return "Разные версии игры: у хозяина %s, у тебя %s. Нужна одинаковая" % [his if his != version else "%s (связь %d)" % [his, protocol], version if his != version else "%s (связь %d)" % [version, PROTOCOL]]
		No.DATA: return "Версия одна, но файлы карты или танков разные. Поставьте одну и ту же сборку целиком"
		No.FULL: return "Комната полна"
		No.KICKED: return "Хозяин убрал тебя из комнаты"
	return "Хозяин не пустил"


## A name to be shown to others: one line, no more than fits.
static func clean(s: String) -> String:
	var out := ""
	for c in s.strip_edges():
		var u := c.unicode_at(0)
		if u >= 32 and u != 127 and not (u >= 0x200b and u <= 0x200f) and not (u >= 0x202a and u <= 0x202e) and not (u >= 0x2066 and u <= 0x2069): out += c
	return out.strip_edges().left(NAME_LONG)
