class_name Sound extends Node3D
## Every sound comes from its place, and from far away it comes late.

const DIR := "res://assets/sfx/"
const RAW := "res://assets/extra/"
const LEAD := {"explosion_2": 0.14}        ## s of nothing before the blow in that recording
var _bank := {}
var _late: Array = []
var ears := Vector3.ZERO
var deaf := 0.0                    ## 0..1: his ears after a blow on the tank
var mute := 0.0                    ## 1: for a second he hears nothing at all
var sings := 0.0                   ## the ringing in them
var _struck := 0.0                 ## 1 as a round strikes the tank he sits in: beside that nothing else is heard,
var _back := 1.0                   ## and how many seconds it takes the rest to come back
var _ringing: AudioStreamPlayer
## The worst passing loss that was measured on men after shell bursts (Murray and Reid, 1946), dB,
## for every band of the equaliser: 31 62 125 250 500 1000 2000 4000 8000 16000 Hz
const LOSS := [-2.0, -3.0, -5.0, -9.0, -15.0, -35.0, -60.0, -60.0, -60.0, -60.0]
var _bands := {}                   ## bus -> its equaliser, on only while he is deaf
var _hum: AudioStreamPlayer3D      ## the turret drive


class Motor extends Node3D:
	## its loops, each made at its own revolutions: [revolutions, player], slowest first. Out of
	## films there are two rows, an engine at ease and one that pulls; a made-up engine has one.
	var rows := {}
	var top := 1.0
	var tracks: AudioStreamPlayer3D
	var load_ := 0.0
	var lead: Array = []               ## the loudest loop: the others keep step with it


## where the loops cut from films lie: beside the game, never in it (tools/godot/engine_films.cjs)
static var homes: Array = []
const CYCLES := 128.0        ## of the engine in every one of those loops
const FILMS := {"tiger": "mot_film_", "t34": "mot_ft34_"}
var _films := {}               ## tank -> its loops out of films, if there are any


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
		if LEAD.has(k): s.set_meta("lead", LEAD[k])
		if not _bank.has(g): _bank[g] = []
		_bank[g].append(s)
	# what was cut for this game lies as bare mp3 with the other raw files
	for f in DirAccess.get_files_at(RAW):
		if f.begins_with("mot_"):          # a loop: bare 16-bit samples, so that nothing is heard where it joins
			_bank[f.trim_suffix(".bin")] = [_ring(RAW + f)]
			continue
		if not f.begins_with("snd_"): continue
		var k := f.trim_prefix("snd_").trim_suffix(".bin")
		var g := k.rstrip("0123456789").trim_suffix("_")
		if not _bank.has(g): _bank[g] = []
		_bank[g].append(AudioStreamMP3.load_from_buffer(FileAccess.get_file_as_bytes(RAW + f)))
	for home: String in homes:
		var dir := home.path_join("motor")
		if not DirAccess.dir_exists_absolute(dir): continue
		for who: String in FILMS:
			if _films.has(who): continue
			var got: Array = []
			for f in DirAccess.get_files_at(dir):
				if not f.begins_with(FILMS[who]) or not f.ends_with(".bin"): continue
				var w := _ring(dir.path_join(f))
				got.append([f.get_slice("_", 2), CYCLES * 120.0 * w.mix_rate / w.loop_end, w])     # to the sample: the name is rounded
			if got.size() >= 6: _films[who] = got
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
	if AudioServer.get_bus_index("Blow") < 0:
		# the blow itself has a way of its own: it is what makes him deaf, and is not cut short by that
		AudioServer.add_bus()
		var n := AudioServer.bus_count - 1
		AudioServer.set_bus_name(n, "Blow")
		AudioServer.set_bus_volume_db(n, -2.0)
		# an ear and a loudspeaker both give way under the first of it: that is what makes it thick and not a click
		var thick := AudioEffectDistortion.new()
		thick.mode = AudioEffectDistortion.MODE_ATAN
		thick.drive = 0.4
		thick.post_gain = 12.0
		AudioServer.add_bus_effect(n, thick)
		var bell := AudioEffectReverb.new()
		bell.room_size = 0.30
		bell.damping = 0.25
		bell.spread = 0.8
		bell.predelay_msec = 6.0
		bell.hipass = 0.05
		bell.dry = 1.0
		bell.wet = 0.24
		AudioServer.add_bus_effect(n, bell)
		# all together may be louder than a loudspeaker can be: that is held down instead of cut off
		var most := AudioEffectHardLimiter.new()
		most.ceiling_db = -0.4
		most.release = 0.03
		AudioServer.add_bus_effect(0, most)
	if FileAccess.file_exists(RAW + "ears.bin"):
		_ringing = AudioStreamPlayer.new()
		_ringing.stream = _ring(RAW + "ears.bin", 2)
		add_child(_ringing)
	for k: String in ["amb_wind", "amb_battle"]:
		var p := AudioStreamPlayer.new()
		p.stream = _bank[k][0]
		p.volume_db = -20.0 if k == "amb_wind" else -28.0
		p.bus = "Outside"
		add_child(p)
		p.play()


static func _ring(path: String, sides := 1) -> AudioStreamWAV:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = 32000
	w.data = FileAccess.get_file_as_bytes(path)
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.stereo = sides == 2
	w.loop_end = w.data.size() / 2 / sides
	return w


## Behind shut plates the world loses its top.
func muffle(inside: bool) -> void:
	var b := AudioServer.get_bus_index("Outside")
	(AudioServer.get_bus_effect(b, 0) as AudioEffectLowPassFilter).cutoff_hz = 1700.0 if inside else 20000.0
	var n := AudioServer.get_bus_index("Inside")
	(AudioServer.get_bus_effect(n, 0) as AudioEffectLowPassFilter).cutoff_hz = 20000.0 if inside else 1100.0
	_struck = maxf(0.0, _struck - get_process_delta_time() / _back)
	var hush := -50.0 * mute - 22.0 * _struck * _struck
	AudioServer.set_bus_volume_db(b, hush)
	AudioServer.set_bus_volume_db(n, (0.0 if inside else -9.0) + hush)
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Intercom"), hush)
	for bus: String in ["Outside", "Inside", "Intercom"]: _deafen(bus, deaf * (0.8 if bus == "Intercom" else 1.0))     # the phones lie on the ears
	_deafen("Blow", 0.22 * deaf)
	if _ringing == null: return
	if sings > 0.03 and not _ringing.playing: _ringing.play()
	elif sings <= 0.03 and _ringing.playing: _ringing.stop()
	_ringing.volume_db = linear_to_db(maxf(0.0001, 0.11 * sings * sqrt(sings)))


## The high notes go first and the rumble stays: speech without words.
func _deafen(bus: String, how: float) -> void:
	var b := AudioServer.get_bus_index(bus)
	if not _bands.has(bus):
		for i in AudioServer.get_bus_effect_count(b):
			if AudioServer.get_bus_effect(b, i) is AudioEffectEQ10: _bands[bus] = i
		if not _bands.has(bus):
			AudioServer.add_bus_effect(b, AudioEffectEQ10.new())
			_bands[bus] = AudioServer.get_bus_effect_count(b) - 1
	var i: int = _bands[bus]
	var on := how > 0.02
	if AudioServer.is_bus_effect_enabled(b, i) != on: AudioServer.set_bus_effect_enabled(b, i, on)
	if not on: return
	var e := AudioServer.get_bus_effect(b, i) as AudioEffectEQ10
	for k in LOSS.size(): e.set_band_gain_db(k, LOSS[k] * how)


## A sound made inside the tank, close by; it goes along with whatever made it.
func near(kind: String, on: Node3D, at: Vector3, db := 0.0, pitch := 1.0, bus := "Inside") -> void:
	if not _bank.has(kind): return
	var p := AudioStreamPlayer3D.new()
	var list: Array = _bank[kind]
	p.stream = list[randi() % list.size()]
	p.volume_db = db
	p.pitch_scale = pitch * randf_range(0.96, 1.04)
	p.unit_size = 2.2
	if bus == "Blow": p.max_db = 14.0        # the engine holds every other sound at 3 at the most
	p.max_distance = 60.0
	p.panning_strength = 0.7
	p.bus = bus
	on.add_child(p)
	p.position = at
	p.finished.connect(p.queue_free)
	p.play()


## A round has struck the tank he sits in: the ring of the plate, and under it the shove of tons of steel, which is a gun
## heard slowly. `hard`: 0 far from his head .. 1 beside it; `through`: it has come in.
func blow(on: Node3D, at: Vector3, how: String, hard: float, weight: float) -> void:
	var through := how == "pen"
	_struck = 1.0 if through else maxf(_struck, lerpf(0.45, 0.95, hard) * (0.6 if how == "ricochet" else 1.0))
	_back = 2.2 if through else 1.1
	near("hit_in", on, at, (3.0 if through else lerpf(-5.0, 2.0, hard) - (4.0 if how == "ricochet" else 0.0)) * weight, 1.0 / weight, "Blow")
	near("cannon_near", on, at, 6.0 if through else lerpf(-5.0, 4.0, hard) - (6.0 if how == "ricochet" else 0.0), 0.5 / sqrt(weight), "Blow")
	if how == "blast": near("burst", on, at, lerpf(0.0, 7.0, hard), 1.0, "Blow")
	else: near("bell", on, at, linear_to_db(hard) + {"ricochet": -1.0, "nonpen": 1.0}.get(how, -3.0) * weight, 1.0 / sqrt(weight), "Blow")
	if through:
		near("pen_in", on, at, 6.0, 1.0, "Blow")
		near("rip", on, at, 7.0, 1.0, "Blow")


## The oil drive of the turret, as long as it turns.
## `full` is the turret speed, tenths of a radian a second, at which the drive is loudest.
func hum(on: Node3D, rate: float, full := 1.0, pitch := 1.0) -> void:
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
	var k := clampf(absf(rate) / 0.10 * full, 0.0, 1.0)
	_hum.volume_db = lerpf(_hum.volume_db, linear_to_db(0.0008 + 0.55 * sqrt(k)), 0.15)
	_hum.pitch_scale = lerpf(_hum.pitch_scale, (0.72 + 0.5 * k) * pitch, 0.1)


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
	p.play(p.stream.get_meta("lead", 0.0))


## A loop that goes along with `on`; whoever asked for it starts and stops it.
func ring_of(kind: String, on: Node3D) -> AudioStreamPlayer3D:
	if not _bank.has(kind): return null
	var p := AudioStreamPlayer3D.new()
	p.stream = _bank[kind][0]
	p.unit_size = 9.0
	p.max_distance = 500.0
	p.attenuation_filter_cutoff_hz = 9000.0
	p.bus = "Outside"
	p.position = Vector3(0, 1.6, -0.6)
	on.add_child(p)
	return p


## who = "tiger" or "t34": the loops of its engine, each made at its own revolutions.
func motor(on: Node3D, who: String) -> Motor:
	var m := Motor.new()
	on.add_child(m)
	var at := Vector3(0, 1.2, -1.8)
	if _films.has(who):
		for f: Array in _films[who]:
			if not m.rows.has(f[0]): m.rows[f[0]] = []
			m.rows[f[0]].append([f[1], _turning(m, f[2], at, 0.0), 0.0])
	else:
		m.rows["all"] = []
		for k: String in _bank:
			if k.begins_with("mot_%s_" % who): m.rows.all.append([float(k.get_slice("_", 2)), _turning(m, _bank[k][0], at, randf() * 2.0)])
	for r: String in m.rows:
		m.rows[r].sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
		m.top = maxf(m.top, m.rows[r][-1][0])
	m.tracks = _turning(m, _bank.mot_roll[0], Vector3.ZERO, randf() * 2.0)
	return m


func _turning(m: Motor, what: AudioStream, at: Vector3, from: float) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = what
	p.unit_size = 9.0
	p.max_distance = 500.0
	p.bus = "Outside"
	p.position = at
	m.add_child(p)
	p.volume_db = -80.0
	p.play(from)
	return p


## The engine fires revs / 10 times a second, so its note goes with the revolutions; of a row of
## loops the two nearest are heard. pull = how much of its strength it gives, 0..1.
func drive(m: Motor, revs: float, pull: float, speed: float, running: bool, dt: float) -> void:
	m.load_ = lerpf(m.load_, clampf(pull, 0.0, 1.0), 1.0 - exp(-dt / 0.07))
	var strong := smoothstep(0.08, 0.85, m.load_)
	var base := 0.40 + 0.35 * m.load_ + 0.25 * clampf(revs / m.top, 0.0, 1.0)
	var films := m.rows.has("soft")
	AudioServer.lock()             # all of them between the same two mixes, or they fall out of step
	var beat := 0.0
	if films and not m.lead.is_empty(): beat = _cycle(m.lead)
	var loudest := 0.0
	var lead: Array = m.lead
	for r: String in m.rows:
		var row: Array = m.rows[r]
		var share := 1.0 if not films else sin(strong * PI * 0.5) if r == "hard" else cos(strong * PI * 0.5)
		var last := row.size() - 1
		for i in row.size():
			var own: float = row[i][0]
			var p: AudioStreamPlayer3D = row[i][1]
			var part := 0.0
			if running and revs > 60.0:
				var x := log(revs)
				if i > 0 and revs < own: part = clampf(inverse_lerp(log(row[i - 1][0]), log(own), x), 0.0, 1.0)
				elif i < last and revs > own: part = clampf(inverse_lerp(log(row[i + 1][0]), log(own), x), 0.0, 1.0)
				else: part = 1.0
			var loud := sin(part * PI * 0.5) * base * share
			p.volume_db = linear_to_db(loud + 0.0001)
			var turn := revs / own
			if films and not m.lead.is_empty() and row[i] != m.lead:
				# The same stroke at the same moment: whoever is ahead waits. One reads a place only
				# to 4 ms, so a loop that is heard goes by the mean of a second, and gently.
				var off := wrapf(_cycle(row[i]) - beat, -0.5, 0.5)
				var err: float = row[i][2]
				if absf(off) > 0.15 and loud < 0.004:
					err = off
					turn *= 1.0 - clampf(off * 480.0 / maxf(revs, 120.0), -0.3, 0.3)
				else:
					err += wrapf(off - err, -0.5, 0.5) * (1.0 - exp(-dt / 0.7))
					turn *= 1.0 - clampf(err * 45.0 / maxf(revs, 120.0), -0.006, 0.006)
				row[i][2] = err
			p.pitch_scale = clampf(turn, 0.1, 2.2)
			if loud > loudest:
				loudest = loud
				lead = row[i]
	m.lead = lead
	AudioServer.unlock()
	m.tracks.volume_db = linear_to_db(smoothstep(0.15, 8.0, absf(speed)) * 0.75 + 0.0001)
	m.tracks.pitch_scale = clampf(0.7 + absf(speed) * 0.045, 0.7, 1.4)


## How many cycles of the engine a loop has gone through; two turns make one.
static func _cycle(step: Array) -> float:
	return ((step[1] as AudioStreamPlayer3D).get_playback_position() + 0.002) * float(step[0]) / 120.0


func _process(dt: float) -> void:
	for i in range(_late.size() - 1, -1, -1):
		var l: Array = _late[i]
		l[0] -= dt
		if l[0] <= 0.0:
			_late.remove_at(i)
			_start(l[1], l[2], l[3], l[4], l[5])
