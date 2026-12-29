class_name Port extends RefCounted
## Asks the router at home to let the others in from outside (UPnP), beside the game: it can take seconds. The router
## is asked for one port only and told to shut it again at the end.

signal answered

enum State { NONE, ASKING, OPEN, SHUT }

const LEASE := 86400             ## s after which the router forgets it, should the game not come to say so: longer than any evening
const NAME := "Tiger 131"

var state := State.NONE
var address := ""                ## as the others see this network
var why := ""                    ## what did not work
var port := 0
var _thread: Thread
var _job := {}                   ## {port, stop}: the other thread's own
var _upnp: UPNP
static var mute := false         ## for the tests: no router is asked for anything
static var _left: Array[Thread] = []     ## those that still have to say goodbye to the router


func ask(at: int) -> void:
	close()
	port = at
	state = State.ASKING
	why = ""
	address = ""
	if mute:
		state = State.NONE
		return
	_job = {"port": at, "stop": false, "upnp": UPNP.new()}
	_thread = Thread.new()
	_thread.start(_work.bind(_job))


## In the other thread. {upnp, why, address}
static func _work(job: Dictionary) -> Dictionary:
	var u: UPNP = job.upnp
	var got := u.discover(2500, 2, "InternetGatewayDevice")
	if got != UPNP.UPNP_RESULT_SUCCESS or u.get_device_count() == 0 or u.get_gateway() == null or not u.get_gateway().is_valid_gateway():
		return {"upnp": null, "why": "Роутер не отвечает на просьбу открыть порт: UPnP в нём выключен или его нет", "address": ""}
	var out := u.query_external_address()
	var e := u.add_port_mapping(job.port, job.port, NAME, "UDP", LEASE)
	if e != UPNP.UPNP_RESULT_SUCCESS: e = u.add_port_mapping(job.port, job.port, NAME, "UDP", 0)      # some know no lease
	if e != UPNP.UPNP_RESULT_SUCCESS: return {"upnp": null, "why": "Роутер отказался открыть порт (ответ %d)" % e, "address": out}
	var bad := not public(out)
	if job.stop or bad: u.delete_port_mapping(job.port, "UDP")
	if bad: return {"upnp": null, "why": "Провайдер не даёт прямого адреса: роутер сам сидит за чужой сетью (%s)" % (out if out != "" else "адрес неизвестен"), "address": out}
	return {"upnp": u, "why": "", "address": out}


## Can the whole world call that address? Many providers put their customers behind one of their own.
static func public(a: String) -> bool:
	var q := a.split(".")
	if q.size() != 4: return false
	var x := int(q[0])
	var y := int(q[1])
	return not (x in [0, 10, 127] or x == 192 and y == 168 or x == 172 and y >= 16 and y < 32 or x == 169 and y == 254 or x == 100 and y >= 64 and y < 128 or x >= 224)


func step() -> void:
	if _thread == null or _thread.is_alive(): return
	var r: Dictionary = _thread.wait_to_finish()
	_thread = null
	_upnp = r.upnp
	state = State.OPEN if _upnp != null else State.SHUT
	why = r.why
	address = r.address
	answered.emit()


## The port is given back; nobody waits for the router.
func close() -> void:
	if _thread != null and not _thread.is_alive():        # he has just answered, and nobody has read it yet
		_upnp = _thread.wait_to_finish().upnp
		_thread = null
	if _thread != null:
		_job.stop = true
		_left.append(_thread)
		_thread = null
	if _upnp != null:
		var t := Thread.new()
		t.start(_give_back.bind(_upnp, port))
		_left.append(t)
	_upnp = null
	state = State.NONE


static func _give_back(u: UPNP, at: int) -> void:
	u.delete_port_mapping(at, "UDP")


## At the very end of the game: no thread may be left behind. The router can take some seconds: the window is out of the way by then.
static func finish() -> void:
	if DisplayServer.get_name() != "headless" and _left.any(func(t: Thread) -> bool: return t.is_alive()): DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MINIMIZED)
	for t in _left: if t.is_started(): t.wait_to_finish()
	_left.clear()
