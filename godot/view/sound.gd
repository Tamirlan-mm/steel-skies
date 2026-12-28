class_name Sound extends Node3D
## Every sound comes from its place, and from far away it comes late.

const DIR := "res://assets/sfx/"
const RAW := "res://assets/extra/"
var _bank := {}
var _late: Array = []
var ears := Vector3.ZERO
var _hum: AudioStreamPlayer3D      ## the turret drive


class Motor extends Node3D:
	var steps: Array = []              ## [revolutions the loop was made at, its player], slowest first
	var tracks: AudioStreamPlayer3D
	var load_ := 0.0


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
	# what was cut for this game lies as bare mp3 with the other raw files
	for f in DirAccess.get_files_at(RAW):
		if f.begins_with("mot_"):          # a loop: bare 16-bit samples, so that nothing is heard where it joins
			var w := AudioStreamWAV.new()
			w.format = AudioStreamWAV.FORMAT_16_BITS
			w.mix_rate = 32000
			w.data = FileAccess.get_file_as_bytes(RAW + f)
			w.loop_mode = AudioStreamWAV.LOOP_FORWARD
			w.loop_end = w.data.size() / 2
			_bank[f.trim_suffix(".bin")] = [w]
			continue
		if not f.begins_with("snd_"): continue
		var k := f.trim_prefix("snd_").trim_suffix(".bin")
		var g := k.rstrip("0123456789").trim_suffix("_")
		if not _bank.has(g): _bank[g] = []
		_bank[g].append(AudioStreamMP3.load_from_buffer(FileAccess.get_file_as_bytes(RAW + f)))
	if AudioServer.get_bus_index("Inside") < 0:
		AudioServer.add_bus()
		var n := AudioServer.bus_count - 1
		AudioServer.set_bus_name(n, "Inside")
		var low := AudioEffectLowPassFilter.new()
		low.cutoff_hz = 20000.0
		AudioServer.add_bus_effect(n, low)
		var steel := AudioEffectReverb.new()      # a steel box of two metres by two
		steel.room_size = 0.16
		steel.damping = 0.35
		steel.spread = 0.6
		steel.predelay_msec = 4.0
		steel.hipass = 0.15
		steel.dry = 1.0
		steel.wet = 0.16
		AudioServer.add_bus_effect(n, steel)
	if AudioServer.get_bus_index("Intercom") < 0:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, "Intercom")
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
	var n := AudioServer.get_bus_index("Inside")
	(AudioServer.get_bus_effect(n, 0) as AudioEffectLowPassFilter).cutoff_hz = 20000.0 if inside else 1100.0
	AudioServer.set_bus_volume_db(n, 0.0 if inside else -9.0)


## A sound made inside the tank, close by; it goes along with whatever made it.
func near(kind: String, on: Node3D, at: Vector3, db := 0.0, pitch := 1.0) -> void:
	if not _bank.has(kind): return
	var p := AudioStreamPlayer3D.new()
	var list: Array = _bank[kind]
	p.stream = list[randi() % list.size()]
	p.volume_db = db
	p.pitch_scale = pitch * randf_range(0.96, 1.04)
	p.unit_size = 2.2
	p.max_distance = 60.0
	p.panning_strength = 0.7
	p.bus = "Inside"
	on.add_child(p)
	p.position = at
	p.finished.connect(p.queue_free)
	p.play()


## The oil drive of the turret, as long as it turns.
func hum(on: Node3D, rate: float) -> void:
	if not _bank.has("mot_turn"): return
	if _hum == null or not is_instance_valid(_hum):
		_hum = AudioStreamPlayer3D.new()
		_hum.stream = _bank.mot_turn[0]
		_hum.bus = "Inside"
		_hum.unit_size = 2.0
		_hum.max_distance = 50.0
		_hum.volume_db = -60.0
		_hum.position = Vector3(0, -0.5, 0.2)
		on.add_child(_hum)
		_hum.play()
	var k := clampf(absf(rate) / 0.10, 0.0, 1.0)
	_hum.volume_db = lerpf(_hum.volume_db, linear_to_db(0.0008 + 0.55 * sqrt(k)), 0.15)
	_hum.pitch_scale = lerpf(_hum.pitch_scale, 0.72 + 0.5 * k, 0.1)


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


## who = "tiger" or "t34": the loops of its engine, each made at its own revolutions.
func motor(on: Node3D, who: String) -> Motor:
	var m := Motor.new()
	on.add_child(m)
	for k: String in _bank:
		if k.begins_with("mot_%s_" % who): m.steps.append([float(k.get_slice("_", 2)), _turning(m, _bank[k][0], Vector3(0, 1.2, -1.8))])
	m.steps.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	m.tracks = _turning(m, _bank.mot_roll[0], Vector3.ZERO)
	return m


func _turning(m: Motor, what: AudioStream, at: Vector3) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = what
	p.unit_size = 9.0
	p.max_distance = 500.0
	p.bus = "Outside"
	p.position = at
	m.add_child(p)
	p.volume_db = -80.0
	p.play(randf() * 2.0)
	return p


## The engine fires revs / 10 times a second, so its note goes with the revolutions; of its
## loops the two nearest are heard. pull = how much is asked of it, 0..1.
func drive(m: Motor, revs: float, pull: float, speed: float, running: bool) -> void:
	m.load_ = lerpf(m.load_, clampf(pull, 0.0, 1.0), 0.12)
	var last := m.steps.size() - 1
	for i in m.steps.size():
		var own: float = m.steps[i][0]
		var p: AudioStreamPlayer3D = m.steps[i][1]
		var part := 0.0
		if running and revs > 60.0:
			var x := log(revs)
			if i > 0 and revs < own: part = clampf(inverse_lerp(log(m.steps[i - 1][0]), log(own), x), 0.0, 1.0)
			elif i < last and revs > own: part = clampf(inverse_lerp(log(m.steps[i + 1][0]), log(own), x), 0.0, 1.0)
			else: part = 1.0
		var loud := sin(part * PI * 0.5) * (0.42 + 0.33 * m.load_ + 0.25 * clampf(revs / float(m.steps[last][0]), 0.0, 1.0))
		p.volume_db = linear_to_db(loud + 0.0001)
		p.pitch_scale = clampf(revs / own, 0.2, 2.0)
	m.tracks.volume_db = linear_to_db(smoothstep(0.15, 8.0, absf(speed)) * 0.75 + 0.0001)
	m.tracks.pitch_scale = clampf(0.7 + absf(speed) * 0.045, 0.7, 1.4)


func _process(dt: float) -> void:
	for i in range(_late.size() - 1, -1, -1):
		var l: Array = _late[i]
		l[0] -= dt
		if l[0] <= 0.0:
			_late.remove_at(i)
			_start(l[1], l[2], l[3], l[4], l[5])
