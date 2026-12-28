class_name Bench extends Node
## Measures the game on the computer it runs on: "Tiger 131.exe" --disable-vsync -- --bench
## A second bot fights in the Tiger while the eye moves from seat to seat, twelve seconds
## in each, with a shot from the gun at every one; bench.txt and a picture from every seat appear beside the program and the game closes.

const STAY := 12.0
const WARM := 2.5            ## s left out after every change of place
const FIGHT := 5              ## the same fight every time, or two runs cannot be compared
const LOOKS := [["командир", Player.Seat.COMMANDER], ["прицел", Player.Seat.GUNNER], ["заряжающий", Player.Seat.LOADER], ["мехвод", Player.Seat.DRIVER], ["радист", Player.Seat.RADIO]]

var main: Node
var mine: Bot
var lines: PackedStringArray = []
var _i := -1
var _t := 0.0
var _ms: PackedFloat32Array = []
var _gpu := 0.0
var _cpu := 0.0
var _last := 0
var _shots := 0
var _seat := 0.0             ## ms, the longest frame while the place is changed


func setup(m: Node) -> Bench:
	main = m
	process_mode = Node.PROCESS_MODE_ALWAYS
	var b: Battle = m.battle
	b.manned = false
	m.hud.help = false
	mine = Bot.new(b.tiger, b.foes, b)
	RenderingServer.viewport_set_measure_render_time(m.get_viewport().get_viewport_rid(), true)
	lines.append("%s, %s, картинка %s, качество %d" % [RenderingServer.get_video_adapter_name(), RenderingServer.get_current_rendering_driver_name(), m.get_viewport().get_visible_rect().size if DisplayServer.get_name() == "headless" else Vector2(DisplayServer.window_get_size()), m.menu.quality])
	_next()
	return self


## What was on the screen, so that the picture of that very card can be looked at later.
func _photo(name_: String) -> void:
	if DisplayServer.get_name() == "headless": return
	var p := main.get_viewport().get_texture().get_image()
	if p == null: return
	if p.get_width() > 1920: p.resize(1920, 1920 * p.get_height() / p.get_width(), Image.INTERPOLATE_LANCZOS)
	p.save_jpg(OS.get_executable_path().get_base_dir().path_join("bench_%s.jpg" % name_), 0.9)


func _next() -> void:
	if _i >= 0 and _ms.size() > 0:
		_photo(["commander", "sight", "loader", "driver", "radio"][_i])
		var s := _ms.duplicate()
		s.sort()
		var sum := 0.0
		for v in s: sum += v
		var n := s.size()
		lines.append("%-9s  в среднем %4.0f к/с   худший 1 %% %4.0f к/с   самый долгий кадр %5.1f мс   видеокарта %5.2f мс   процессор %5.2f мс   вызовов %d   треугольников %.1f млн   выстрел %s   при пересадке до %.0f мс" % [
			LOOKS[_i][0], 1000.0 * n / sum, 1000.0 / s[int(n * 0.99)], s[n - 1], _gpu / n, _cpu / n,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, "был" if _shots else "не был", _seat])
	_i += 1
	_t = 0.0
	_shots = 0
	_seat = 0.0
	_ms.clear()
	_gpu = 0.0
	_cpu = 0.0
	if _i >= LOOKS.size():
		var text := "\n".join(lines) + "\nпамять видеокарты %.2f ГБ\n" % (Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e9)
		var f := FileAccess.open(OS.get_executable_path().get_base_dir().path_join("bench.txt"), FileAccess.WRITE)
		if f == null: f = FileAccess.open("user://bench.txt", FileAccess.WRITE)
		f.store_string(text)
		f.close()
		print(text)
		get_tree().quit()
		return
	main.battle.player.take(LOOKS[_i][1])
	_last = Time.get_ticks_usec()          # the time the picture took to save is not the game's


func _physics_process(dt: float) -> void:
	if not main.battle.over: mine.step(dt)
	# nobody is at the keys, but the head in the seat still has its weight: left alone it stays
	# where the last bump threw it, and the sight is black for the rest of the run
	main.battle.player._nod(dt)
	# the smoke of a shot is a good part of the load, and the bot may not find its target in this minute
	if _t > WARM + 1.5 and _shots == 0 and main.battle.tiger.try_fire(): _shots = 1


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - _last) / 1000.0
	_last = now
	_t += ms / 1000.0 if ms < 1000.0 else 0.0
	if _i >= LOOKS.size(): return
	if _t <= WARM and _t > 0.0: _seat = maxf(_seat, ms)
	if _t > WARM:
		_ms.append(ms)
		var v := main.get_viewport().get_viewport_rid()
		_gpu += RenderingServer.viewport_get_measured_render_time_gpu(v)
		_cpu += RenderingServer.viewport_get_measured_render_time_cpu(v) + RenderingServer.get_frame_setup_time_cpu()
	if _t > STAY: _next()
