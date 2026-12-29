class_name Finder extends RefCounted
## Rooms in the same network find each other: a host answers whoever asks, and says so by himself now and then. Nothing
## of it leaves the local network.

signal changed

const PORT := 27331               ## and the next ones: well clear of those the games themselves take (Link.PORT)
const SEVERAL := 3               ## games on one machine that can each be found: every one listens at a port of its own
const MAGIC := 0x54333430
const PAUSE := 1500              ## ms between two calls
const FORGET := 6000             ## ms after which a room that is silent is gone

var rooms := {}                  ## "address:port" -> {address, port, name, people, version, protocol, fight, at}
static var near := false         ## for the tests: nobody is called outside this machine
var _udp := PacketPeerUDP.new()
var _ear := PacketPeerUDP.new()
var _next := 0
var _host := false
var _on := false
var _room: Callable              ## at the host: () -> [port, name, people, in a fight]
var _key := hash([OS.get_process_id(), Time.get_ticks_usec(), Time.get_unix_time_from_system()]) & 0xffffffff      ## one room is one, however often it is heard; not randi(): whoever plays alone from a known seed gets the same fight


## Look for rooms.
func look() -> void:
	if _on and not _host: return
	stop()
	_udp.set_broadcast_enabled(true)
	_on = _udp.bind(0) == OK
	_next = 0


## Tell of one's own.
func tell(room: Callable) -> void:
	stop()
	_room = room
	_host = true
	_udp.set_broadcast_enabled(true)
	_on = _udp.bind(0) == OK
	for i in SEVERAL: if _ear.bind(PORT + i) == OK: break
	_next = 0


func stop() -> void:
	_udp.close()
	_ear.close()
	_udp = PacketPeerUDP.new()
	_ear = PacketPeerUDP.new()
	_host = false
	_on = false
	rooms.clear()


func step() -> void:
	if not _on: return
	var now := Time.get_ticks_msec()
	if now >= _next:
		_next = now + PAUSE
		if not _host: for a in _everywhere(): for i in SEVERAL: _put(a, PORT + i, _word(false))
	if _host:
		while _ear.is_bound() and _ear.get_available_packet_count() > 0:
			var r := Wire.new(_ear.get_packet())
			if r.r32() == MAGIC and r.r8() == 0 and not r.bad: _put(_ear.get_packet_ip(), _ear.get_packet_port(), _word(true))
		return
	while _udp.get_available_packet_count() > 0:
		var r := Wire.new(_udp.get_packet())
		if r.r32() == MAGIC and r.r8() == 1: _found(_udp.get_packet_ip(), r)
	for k: String in rooms.keys():
		if now - int(rooms[k].at) > FORGET:
			rooms.erase(k)
			changed.emit()


func _put(a: String, port: int, p: PackedByteArray) -> void:
	_udp.set_dest_address(a, port)
	_udp.put_packet(p)


## The whole network, and each of its own: some routers and Windows itself send the first only out of one card.
static func _everywhere() -> Array[String]:
	if near: return ["127.0.0.1"]
	var out: Array[String] = ["255.255.255.255", "127.0.0.1"]
	for a in IP.get_local_addresses():
		var q := a.split(".")
		if q.size() == 4 and q[0] != "127" and q[0] != "169": out.append("%s.%s.%s.255" % [q[0], q[1], q[2]])
	return out


func _word(room: bool) -> PackedByteArray:
	var w := Wire.new()
	w.u32(MAGIC)
	w.u8(int(room))
	if not room: return w.b
	var q: Array = _room.call()
	w.u32(_key)
	w.u16(q[0])
	w.u16(Link.PROTOCOL)
	w.text(Link.game())
	w.text(q[1])
	w.u8(q[2])
	w.u8(int(q[3]))
	return w.b


func _found(ip: String, r: Wire) -> void:
	var key := r.r32()
	var o := {"address": ip, "port": r.r16(), "protocol": r.r16(), "version": r.rtext(40), "name": Link.clean(r.rtext(60)), "people": r.r8(), "fight": r.r8() != 0, "at": Time.get_ticks_msec(), "key": key}
	if r.bad or o.port == 0: return
	# one that is heard by several ways is one all the same
	for k: String in rooms.keys():
		if rooms[k].key == key and k != "%s:%d" % [ip, o.port]:
			rooms[k].at = o.at
			return
	var k := "%s:%d" % [ip, o.port]
	var news: bool = not rooms.has(k) or rooms[k].people != o.people or rooms[k].fight != o.fight or rooms[k].name != o.name
	if rooms.size() > 40 and not rooms.has(k): return
	rooms[k] = o
	if news: changed.emit()
