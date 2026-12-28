class_name Sound extends Node3D
## Every sound comes from its place, and from far away it comes late.

const DIR := "res://assets/sfx/"
var _bank := {}
var _late: Array = []
var ears := Vector3.ZERO


class Motor extends Node3D:
	var idle: AudioStreamPlayer3D
	var run: AudioStreamPlayer3D
	var tracks: AudioStreamPlayer3D
	var on := true


func _ready() -> void:
	for f in DirAccess.get_files_at(DIR):
		var name_ := f.trim_suffix(".import").trim_suffix(".remap")
		if not name_.ends_with(".mp3"): continue
		var s := load(DIR + name_) as AudioStreamMP3
		var k := name_.trim_suffix(".mp3")
		var g := k.rstrip("0123456789").trim_suffix("_")
		if k.begins_with("tank_") or k.begins_with("amb_"):
			s.loop = true
			g = k
		if not _bank.has(g): _bank[g] = []
		_bank[g].append(s)
	if AudioServer.get_bus_index("Outside") < 0:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, "Outside")
		var lp := AudioEffectLowPassFilter.new()
		lp.cutoff_hz = 20000.0
		AudioServer.add_bus_effect(AudioServer.bus_count - 1, lp)
	for k: String in ["amb_wind", "amb_battle"]:
		var p := AudioStreamPlayer.new()
		p.stream = _bank[k][0]
		p.volume_db = -20.0 if k == "amb_wind" else -28.0
		p.bus = "Outside"
		add_child(p)
		p.play()


## Behind shut plates the world loses its top.
func muffle(inside: bool) -> void:
	var b := AudioServer.get_bus_index("Outside")
	(AudioServer.get_bus_effect(b, 0) as AudioEffectLowPassFilter).cutoff_hz = 1700.0 if inside else 20000.0


func play(kind: String, at: Vector3, db := 0.0, pitch := 1.0, far := 900.0, late := true) -> void:
	if not _bank.has(kind): return
	var wait := at.distance_to(ears) / 343.0 if late else 0.0
	if wait > 0.03: _late.append([wait, kind, at, db, pitch, far])
	else: _start(kind, at, db, pitch, far)


func _start(kind: String, at: Vector3, db: float, pitch: float, far: float) -> void:
	var p := AudioStreamPlayer3D.new()
	var list: Array = _bank[kind]
	p.stream = list[randi() % list.size()]
	p.volume_db = db
	p.pitch_scale = pitch * randf_range(0.96, 1.04)
	p.max_distance = far
	p.unit_size = 14.0
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.attenuation_filter_cutoff_hz = 9000.0
	p.bus = "Outside"
	add_child(p)
	p.global_position = at
	p.finished.connect(p.queue_free)
	p.play()


func motor(on: Node3D) -> Motor:
	var m := Motor.new()
	on.add_child(m)
	for k: String in ["idle", "run", "tracks"]:
		var p := AudioStreamPlayer3D.new()
		p.stream = _bank["tank_" + k][0]
		p.unit_size = 9.0
		p.max_distance = 500.0
		p.bus = "Outside"
		p.position = Vector3(0, 1.2, -1.8 if k != "tracks" else 0.0)
		m.add_child(p)
		p.volume_db = -60.0
		p.play(randf() * 2.0)
		m.set(k, p)
	return m


func drive(m: Motor, rpm: float, speed: float, alive: bool) -> void:
	var r := clampf(rpm, 0.0, 1.0) if alive else 0.0
	m.idle.volume_db = linear_to_db(clampf(1.0 - r * 1.6, 0.0, 1.0) * 0.8 + 0.0005) if alive else -80.0
	m.idle.pitch_scale = 0.9 + r * 0.6
	m.run.volume_db = linear_to_db(smoothstep(0.08, 0.7, r) + 0.0005) if alive else -80.0
	m.run.pitch_scale = 0.62 + r * 0.72
	m.tracks.volume_db = linear_to_db(smoothstep(0.2, 7.0, absf(speed)) * 0.8 + 0.0005)
	m.tracks.pitch_scale = clampf(0.6 + absf(speed) * 0.055, 0.6, 1.5)


func _process(dt: float) -> void:
	for i in range(_late.size() - 1, -1, -1):
		var l: Array = _late[i]
		l[0] -= dt
		if l[0] <= 0.0:
			_late.remove_at(i)
			_start(l[1], l[2], l[3], l[4], l[5])
