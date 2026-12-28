class_name Bench extends Node
## Measures the game on the computer it runs on: "Tiger 131.exe" --disable-vsync -- --bench
## A second bot fights in the Tiger while the eye moves from seat to seat, twelve seconds
## in each; bench.txt appears beside the program and the game closes.

const STAY := 12.0
const WARM := 2.5            ## s left out after every change of place
const LOOKS := [["снаружи", Player.Seat.OUTSIDE, false], ["прицел", Player.Seat.GUNNER, true], ["командир", Player.Seat.COMMANDER, false],
	["наводчик", Player.Seat.GUNNER, false], ["мехвод", Player.Seat.DRIVER, false]]

var main: Node
var mine: Bot
var lines: PackedStringArray = []
var _i := -1
var _t := 0.0
var _ms: PackedFloat32Array = []
var _gpu := 0.0
var _cpu := 0.0
var _last := 0


func setup(m: Node) -> Bench:
	main = m
	process_mode = Node.PROCESS_MODE_ALWAYS
	var b: Battle = m.battle
	b.manned = false
	mine = Bot.new(b.tiger, b.foe, b)
	RenderingServer.viewport_set_measure_render_time(m.get_viewport().get_viewport_rid(), true)
	lines.append("%s, %s, картинка %s, качество %d" % [RenderingServer.get_video_adapter_name(), RenderingServer.get_current_rendering_driver_name(), m.get_viewport().get_visible_rect().size if DisplayServer.get_name() == "headless" else Vector2(DisplayServer.window_get_size()), m.menu.quality])
	_next()
	return self


func _next() -> void:
	if _i >= 0 and _ms.size() > 0:
		var s := _ms.duplicate()
		s.sort()
		var sum := 0.0
		for v in s: sum += v
		var n := s.size()
		lines.append("%-9s  в среднем %4.0f к/с   худший 1 %% %4.0f к/с   самый долгий кадр %5.1f мс   видеокарта %5.2f мс   процессор %5.2f мс   вызовов %d   треугольников %.1f млн" % [
			LOOKS[_i][0], 1000.0 * n / sum, 1000.0 / s[int(n * 0.99)], s[n - 1], _gpu / n, _cpu / n,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
	_i += 1
	_t = 0.0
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
	main.battle.player.seat = LOOKS[_i][1]
	main.battle.player.sight = LOOKS[_i][2]


func _physics_process(dt: float) -> void:
	if not main.battle.over: mine.step(dt)


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - _last) / 1000.0
	_last = now
	_t += ms / 1000.0 if ms < 1000.0 else 0.0
	if _i >= LOOKS.size(): return
	if _t > WARM:
		_ms.append(ms)
		var v := main.get_viewport().get_viewport_rid()
		_gpu += RenderingServer.viewport_get_measured_render_time_gpu(v)
		_cpu += RenderingServer.viewport_get_measured_render_time_cpu(v) + RenderingServer.get_frame_setup_time_cpu()
	if _t > STAY: _next()
