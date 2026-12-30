class_name Voices extends Node
## The crew on the intercom. One man speaks at a time: a weightier word cuts in, a lesser
## one waits its turn or is dropped once it is stale. Lines: tools/godot/voices.py.

const DIR := "res://assets/extra/"
## 3 cuts in at once, 2 goes first, 1 waits, 0 only if nobody speaks
const WEIGHT := {"us_pierced": 3, "fire_us": 3, "us_held": 2, "us_bounced": 2, "fire": 3, "tank": 2, "target": 1, "gunner": 2, "dead": 2, "hit": 2, "ap": 1, "he": 1, "apcr": 1, "short": 2, "over": 2, "left": 2, "right": 2, "close": 2, "bounced": 2, "smoke": 2, "near": 1, "hurt_commander": 2, "hurt_gunner": 2, "hurt_loader": 2, "hurt_driver": 2, "hurt_radio": 2}
const STALE := 4.0

var lang := "de"             ## "de", "ru" or "" for silence
var wired := true            ## the intercom works; without it they shout over the engine
var still := 0.0             ## s nobody says a word: a tank has just been lost, and that is heard by itself
var shut := Callable()       ## says whether there is nobody to hear them: he is dead, or the tank is lost
var _p := AudioStreamPlayer.new()
var _queue: Array = []       ## [keys, weight, age]
var _now := 0
var _rest: Array = []
var _had := {}
var _last := {}              ## key -> which way it was said the last time


func _ready() -> void:
	_p.bus = "Intercom" if AudioServer.get_bus_index("Intercom") >= 0 else "Master"
	_p.volume_db = -3.0
	add_child(_p)
	_p.finished.connect(_next)


static func has(key: String, lang_ := "de") -> bool:
	return FileAccess.file_exists("%ssay_%s_%s.bin" % [DIR, lang_, key])


func say(keys: Array, weight := -1) -> void:
	if lang == "" or keys.is_empty() or still > 0.0 or shut.is_valid() and shut.call(): return
	var w: int = weight if weight >= 0 else int(WEIGHT.get(String(keys[0]).replace("tiger", "tank").trim_suffix("_f"), 1))
	if _p.playing or not _rest.is_empty():
		if w == 3 and _now < 3:
			_queue.clear()
			_rest.clear()
			_p.stop()
		else:
			if w == 0: return
			for q: Array in _queue: if q[0] == keys: return
			_queue.append([keys, w, 0.0])
			return
	_start(keys, w)


func hush(secs := 0.0) -> void:
	still = maxf(still, secs)
	_queue.clear()
	_rest.clear()
	_p.stop()


func _start(keys: Array, w: int) -> void:
	_now = w
	_rest = keys.duplicate()
	_p.bus = "Intercom" if wired and AudioServer.get_bus_index("Intercom") >= 0 else ("Inside" if AudioServer.get_bus_index("Inside") >= 0 else "Master")
	_p.volume_db = -3.0 if wired else -10.0
	_next()


func _next() -> void:
	while not _rest.is_empty():
		var s := _line(_rest.pop_front())
		if s == null: continue
		_p.stream = s
		_p.play()
		return
	if _queue.is_empty(): return
	var best := 0
	for i in _queue.size(): if _queue[i][1] > _queue[best][1]: best = i
	var q: Array = _queue.pop_at(best)
	_start(q[0], q[1])


## There are up to three ways to say a thing; never the same one twice running.
func _line(key: String) -> AudioStreamMP3:
	var ways: Array = ["", "_2", "_3"].filter(func(w: String) -> bool: return w == "" or has(key + w, lang))
	if ways.size() > 1: ways.erase(_last.get(key, "-"))
	var way: String = ways.pick_random()
	_last[key] = way
	var name_ := "%s_%s%s" % [lang, key, way]
	if not _had.has(name_):
		var path := DIR + "say_%s.bin" % name_
		_had[name_] = AudioStreamMP3.load_from_buffer(FileAccess.get_file_as_bytes(path)) if FileAccess.file_exists(path) else null
	return _had[name_]


func _process(dt: float) -> void:
	still = maxf(0.0, still - dt)
	if (_p.playing or not _queue.is_empty()) and shut.is_valid() and shut.call(): hush()
	for i in range(_queue.size() - 1, -1, -1):
		_queue[i][2] += dt
		if _queue[i][2] > STALE: _queue.remove_at(i)
