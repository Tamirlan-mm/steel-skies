class_name DeskSound extends Node
## What paper, pencil and stamp are heard to do. Whoever shows pages gives this what they say in `heard`: "hover" the hand
## comes over a line, "tap" the pencil touches it, "pencil" a stroke, "ring" a ring round a word, "stamp", "paper" a sheet slides
## over the table, "page" one is turned or put away, "glide" one goes along the table.

const DIR := "res://assets/extra/ui_%s.bin"          ## bare 16-bit samples, so that nothing comes late
const RATE := 32000
## what it is made of, how loud, dB, and for how long after it the same is not heard again, s
const ALL := {
	"hover": [["hover_1", "hover_2"], -27.0, 0.07], "tap": [["tap_1", "tap_2", "tap_3"], -9.0, 0.05],
	"pencil": [["pencil_1", "pencil_2", "pencil_3", "pencil_4"], -15.0, 0.09], "ring": [["ring_1", "ring_2"], -12.0, 0.08],
	"stamp": [["stamp"], -3.0, 0.1], "paper": [["slide_1", "slide_2"], -10.0, 0.12],
	"page": [["page_1", "page_2"], -9.0, 0.12], "glide": [["slide_3"], -6.0, 0.2],
}

static var _bank := {}

var _hands: Array[AudioStreamPlayer] = []
var _next := 0
var _last := {}                  ## what -> when, ms
var _loud := 0                   ## when something louder than a hand coming over a line was heard
var played := {}                 ## what -> how often, for the tests


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in 6:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_hands.append(p)


static func sample(name_: String) -> AudioStreamWAV:
	if not _bank.has(name_):
		var w: AudioStreamWAV = null
		if FileAccess.file_exists(DIR % name_):
			w = AudioStreamWAV.new()
			w.format = AudioStreamWAV.FORMAT_16_BITS
			w.mix_rate = RATE
			w.data = FileAccess.get_file_as_bytes(DIR % name_)
		_bank[name_] = w
	return _bank[name_]


func play(what: String) -> void:
	if not ALL.has(what) or not is_inside_tree(): return
	var now := Time.get_ticks_msec()
	var a: Array = ALL[what]
	if now - int(_last.get(what, -10000)) < float(a[2]) * 1000.0 or what == "hover" and now - _loud < 200: return
	_last[what] = now
	if what != "hover": _loud = now
	played[what] = int(played.get(what, 0)) + 1
	var s := sample((a[0] as Array).pick_random())
	if s == null: return
	var p := _hands[_next]
	_next = (_next + 1) % _hands.size()
	p.stream = s
	p.volume_db = float(a[1]) + randf_range(-1.5, 1.0)
	p.pitch_scale = randf_range(0.94, 1.06)
	p.play()
