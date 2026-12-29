class_name Gramophone extends Node
## The gramophone in the commander's quarters: old records, quietly, while he sits at the table or stands in the hangar. Each
## side has its own. It fades when a fight is being made ready and comes back afterwards. How loud: Menu.music, on a bus of its own.

const BUS := "Music"
const RECORDS := {"de": ["mus_de_1", "mus_de_2"], "ru": ["mus_ru_1", "mus_ru_2"]}
const DIR := "res://assets/extra/%s.bin"             ## bare mp3
const CROSS := 1.8               ## s from one record to another
const OUT := 1.4                 ## s until it is silent before a fight
const PAUSE := 2.5               ## s to turn the record

var side := ""                   ## whose records are played; "": none
var loud := 0.0
var _arms: Array[AudioStreamPlayer] = []
var _vol := [0.0, 0.0]
var _now := 0
var _which := {"de": 0, "ru": 0}
var _wait := 0.0
var _speed := CROSS


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if AudioServer.get_bus_index(BUS) < 0:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, BUS)
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.bus = BUS
		p.finished.connect(_over.bind(i))
		add_child(p)
		_arms.append(p)


## 0..1; at nought nothing turns at all.
func set_loud(v: float) -> void:
	var was := loud
	loud = v
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index(BUS), linear_to_db(maxf(0.0001, v)))
	if v <= 0.0:
		for p: AudioStreamPlayer in _arms: p.stop()
		_vol = [0.0, 0.0]
	elif was <= 0.0 and side != "": _start()


## The records of this side, or silence.
func play(whose: String) -> void:
	if whose == side: return
	side = whose
	_speed = CROSS if whose != "" else OUT
	if side != "": _start()


func _start() -> void:
	if loud <= 0.0 or not is_inside_tree(): return
	var f: String = DIR % RECORDS[side][_which[side]]
	if not FileAccess.file_exists(f): return
	_now = 1 - _now
	_wait = 0.0
	_vol[_now] = 0.0
	_arms[_now].stream = AudioStreamMP3.load_from_buffer(FileAccess.get_file_as_bytes(f))
	_arms[_now].volume_db = -80.0
	_arms[_now].play()


## The other side of the record.
func _over(i: int) -> void:
	if i != _now or side == "" or loud <= 0.0: return
	_which[side] = (int(_which[side]) + 1) % (RECORDS[side] as Array).size()
	_wait = PAUSE


func _process(dt: float) -> void:
	dt = minf(dt / Engine.time_scale if Engine.time_scale > 0.0 else 0.016, 0.1)          # while a land is loaded a picture may take a second
	if _wait > 0.0:
		_wait -= dt
		if _wait <= 0.0 and side != "": _start()
	for i in 2:
		if not _arms[i].playing: continue
		_vol[i] = move_toward(_vol[i], 1.0 if i == _now and side != "" else 0.0, dt / _speed)
		_arms[i].volume_db = linear_to_db(maxf(0.0001, sin(float(_vol[i]) * PI * 0.5)))
		if _vol[i] <= 0.0 and (i != _now or side == ""): _arms[i].stop()
