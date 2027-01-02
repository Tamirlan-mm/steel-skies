class_name Loupe extends Control
## One piece of the archive taken into the hands: it fills the screen over the table. The wheel brings it nearer to the eyes
## at the place where the pointer is, a held button moves it, the arrows take the next one out of the same folder. A
## photograph is shown with every point it has; a film runs, and can be stopped and gone through by the line under it.

signal turned(to: int)                         ## another piece was taken
signal gone                                    ## it is put back

const RIM := 0.018                             ## white border, parts of the longer side
const HOLES := 0.055                           ## of a film: the strip with the holes, parts of the height
const NEAREST := 8.0                           ## screen px for one of the picture
const STEP := 1.22                             ## one notch of the wheel
const TIME := 0.26
const PAPER := Color("e9e2cf")
const BAR := 46.0                              ## the line of a film

var side := "de"
var all := []
var i := 0
var picture: Texture2D
var run: VideoStreamPlayer
var halted := false
var _at := Vector2.ZERO                        ## the middle of the picture on the screen
var _k := 1.0                                  ## screen units for one point of the picture
var _to_at := Vector2.ZERO
var _to_k := 1.0
var _fit_k := 1.0
var _fitted := true                            ## it is as large as the screen lets it be, and stays so if that changes
var _held := false
var _dragged := 0.0
var _along := false                            ## the hand is on the line of a film
var _dark := 0.0
var _first := Rect2()
var _job := -1
var _got: Image
var _of := -1                                  ## whose picture the thread fetches
var _slip: TextureRect
var _down := 0.0                               ## the slip has gone below the edge: near to, nothing lies over the picture
var _words: Page
var _dots := Vector2(1600, 900)                ## of the whole picture, whatever is shown of it now


## `from`: where the piece lies on the screen until now.
func setup(whose: String, pieces: Array, which: int, from := Rect2()) -> Loupe:
	side = whose
	all = pieces
	i = which
	_first = from
	return self


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_slip = TextureRect.new()
	_slip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_slip.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	add_child(_slip)
	resized.connect(func() -> void: if picture: _fit(true))
	_take(i)
	if _first.size.x > 1.0:
		_at = _first.get_center()
		_k = _first.size.x / _dots.x


func _exit_tree() -> void:
	_halt()
	_wait_for_thread()


func film() -> bool: return all[i].kind == "film"


# ---- one piece after another

func take(n: int) -> void:
	if all.size() < 2: return
	_take(posmod(n, all.size()))
	_at = _to_at
	_k = _to_k
	turned.emit(i)


func _take(n: int) -> void:
	_halt()
	i = n
	halted = false
	var a: Dictionary = all[i]
	picture = ArchivePages.picture(a.small)
	_dots = Vector2(a.get("dots", picture.get_size()))
	_write()
	_fitted = true
	_fit(true)
	if film(): _start()
	elif _job < 0: _fetch()
	queue_redraw()


## The whole picture comes from the disc beside the game: until then the small one is shown in its place.
func _fetch() -> void:
	_of = i
	var f: String = all[i].file
	_job = WorkerThreadPool.add_task(func() -> void:
		var im := Image.load_from_file(f)
		if im: im.generate_mipmaps()
		_got = im)


func _wait_for_thread() -> void:
	if _job >= 0: WorkerThreadPool.wait_for_task_completion(_job)
	_job = -1


func fetched() -> bool: return film() or _job < 0


func _start() -> void:
	var s := VideoStreamTheora.new()
	s.file = all[i].file
	run = VideoStreamPlayer.new()
	run.stream = s
	run.visible = false
	run.process_mode = Node.PROCESS_MODE_ALWAYS
	run.finished.connect(func() -> void: pause(true))
	add_child(run)
	run.play()
	_hush(true)


func _halt() -> void:
	if run == null: return
	run.stop()
	run.queue_free()
	run = null
	_hush(false)


## The gramophone is silent while a film is heard.
func _hush(on: bool) -> void:
	var bus := AudioServer.get_bus_index(Gramophone.BUS)
	if bus >= 0: AudioServer.set_bus_mute(bus, on)


func pause(on: bool) -> void:
	if run == null: return
	halted = on
	if not run.is_playing() and not on: run.play()
	run.paused = on
	queue_redraw()


func seek(share: float) -> void:
	if run == null: return
	if not run.is_playing(): run.play()
	run.stream_position = clampf(share, 0.0, 0.995) * long()
	run.paused = halted
	queue_redraw()


func long() -> float: return maxf(0.1, float(all[i].get("long", 0.1)))


# ---- what is written under it

func _write() -> void:
	var a: Dictionary = all[i]
	var n := 88
	var l := Bits.broken(Bits.typist("%d/%d. %s" % [i + 1, all.size(), a.title], side), n)
	if String(a.from) != "": l.append_array(Bits.broken(Bits.typist(Tongue.say("Откуда:") + " " + String(a.from), side), n))
	l.append_array(Bits.broken(Bits.typist(Tongue.say("В игре:") + " " + String(a.made), side), n))
	l.append(Bits.typist(Tongue.say("Колесо: ближе и дальше. Зажми кнопку: двигать. Стрелки: листать.") + (" " + Tongue.say("Пробел: стоп.") if film() else "") + " Esc.", side))
	if _words: _words.queue_free()
	_words = Page.new(Vector2(n * 2.54 + 12.0, 8.0 + l.size() * 4.6), "de_grey" if side == "de" else "ru_grey", side)
	_words.dense(8.0)
	_words.typed(6, 7.6, "\n".join(l), false, 4.6)
	add_child(_words)
	_slip.texture = _words.get_texture()
	_slip.size = _words.mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/desk_flat.gdshader")
	Sheet.dress(m, _words)
	m.set_shader_parameter("rim", 0.0)
	_slip.material = m
	_place()


## Units of the screen for a unit 1080 high.
func _u() -> float: return size.y / 1080.0


func _place() -> void:
	var k := minf(5.5 * _u(), size.x * 0.96 / _words.mm.x)
	_slip.size = _words.mm * k
	_slip.position = Vector2((size.x - _slip.size.x) * 0.5, lerpf(_top(), size.y + 4.0, ease(_down, -2.0)))


## Where the slip begins when it lies there.
func _top() -> float: return size.y - _slip.size.y - 12.0 * _u()


## What the piece may take of the screen.
func room() -> Rect2:
	var low := _top() - 16.0 * _u() - (BAR * _u() if film() else 0.0)
	return Rect2(size.x * 0.02, 18.0 * _u(), size.x * 0.96, maxf(80.0, low - 18.0 * _u()))


# ---- near and far

func _edge() -> Vector2:
	if film(): return Vector2(0.012 * _dots.x, HOLES * _dots.y)
	return Vector2.ONE * RIM * maxf(_dots.x, _dots.y)


func _fit(at_once := false) -> void:
	_place()
	var r := room()
	var whole := _dots + _edge() * 2.0
	_fit_k = minf(r.size.x / whole.x, r.size.y / whole.y)
	if _fitted:
		_to_k = _fit_k
		_to_at = r.get_center()
	if at_once and _first.size.x <= 1.0:
		_at = _to_at
		_k = _to_k
	_first = Rect2()
	queue_redraw()


## Nearer by so much; the place under `at` stays where it is.
func zoom(by: float, at: Vector2) -> void:
	var k := clampf(_to_k * by, _fit_k, maxf(NEAREST * _u(), _fit_k * 4.0))
	if k <= _fit_k * 1.001:
		_fitted = true
		_fit()
		return
	_fitted = false
	_to_at = at + (_to_at - at) * (k / _to_k)
	_to_k = k
	_bound()


func move(by: Vector2) -> void:
	if _fitted: return
	_to_at += by
	_bound()
	_at = _to_at
	queue_redraw()


## It cannot be lost beyond the edge of the screen.
func _bound() -> void:
	var half := _dots * _to_k * 0.5
	var c := size * 0.5
	var far := (half - c * 0.7).max(Vector2.ZERO) + c * 0.35
	_to_at = _to_at.clamp(c - far, c + far)


## The picture on the screen, without its border.
func shown() -> Rect2: return Rect2(_at - _dots * _k * 0.5, _dots * _k)


func near() -> float: return _to_k / _fit_k


func _process(dt: float) -> void:
	dt = minf(dt, 0.05)
	_dark = move_toward(_dark, 1.0, dt / TIME)
	var e := 1.0 - exp(-dt * 16.0)
	if _dark < 1.0 or not _at.is_equal_approx(_to_at) or not is_equal_approx(_k, _to_k):
		_at = _at.lerp(_to_at, e)
		_k = lerpf(_k, _to_k, e)
		if _at.distance_to(_to_at) < 0.2 and absf(_k / _to_k - 1.0) < 0.0005:
			_at = _to_at
			_k = _to_k
		queue_redraw()
	var down := move_toward(_down, 0.0 if _fitted else 1.0, dt / TIME)
	if down != _down:
		_down = down
		_place()
	if _job >= 0 and WorkerThreadPool.is_task_completed(_job):
		_wait_for_thread()
		if _of == i and _got and not film():
			picture = ImageTexture.create_from_image(_got)
			_resize(picture.get_size())
			queue_redraw()
		elif not film(): _fetch()               # he has gone on in the meantime
		_got = null
	if run:
		var t := run.get_video_texture()
		if t and t.get_width() > 0 and run.stream_position > 0.0:
			if picture != t: _resize(t.get_size())
			picture = t
		if not halted: queue_redraw()


## The same piece with more points: nothing moves on the screen.
func _resize(now: Vector2) -> void:
	var s := _dots.x / now.x
	_dots = now
	_k *= s
	_to_k *= s
	_fit_k *= s
	if _fitted: _fit()


# ---- the hand

func line() -> Rect2:
	var u := _u()
	var w := minf(size.x * 0.6, 1100.0 * u)
	return Rect2((size.x - w) * 0.5, _top() - BAR * u, w, BAR * u * 0.8)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		var m := e as InputEventMouseMotion
		if _along: seek((m.position.x - line().position.x) / line().size.x)
		elif _held:
			_dragged += m.relative.length()
			move(m.relative)
		accept_event()
	elif e is InputEventPanGesture: zoom(pow(STEP, -(e as InputEventPanGesture).delta.y), (e as InputEventPanGesture).position)
	elif e is InputEventMagnifyGesture: zoom((e as InputEventMagnifyGesture).factor, (e as InputEventMagnifyGesture).position)
	elif e is InputEventMouseButton:
		var b := e as InputEventMouseButton
		accept_event()
		match b.button_index:
			MOUSE_BUTTON_WHEEL_UP: if b.pressed: zoom(STEP, b.position)
			MOUSE_BUTTON_WHEEL_DOWN: if b.pressed: zoom(1.0 / STEP, b.position)
			MOUSE_BUTTON_RIGHT: if b.pressed: gone.emit()
			MOUSE_BUTTON_LEFT:
				if b.pressed and film() and line().grow(8.0 * _u()).has_point(b.position):
					_along = true
					seek((b.position.x - line().position.x) / line().size.x)
				elif b.pressed and b.double_click: zoom(3.0 if _fitted else 0.0001, b.position)
				elif b.pressed:
					_held = true
					_dragged = 0.0
				else:
					if _held and film() and _dragged < 6.0 and shown().has_point(b.position): pause(not halted)
					_held = false
					_along = false


## Keys, from whoever has them. True if it was one of ours.
func key(e: InputEvent) -> bool:
	if not e.is_pressed(): return false
	var c := (e as InputEventKey).physical_keycode if e is InputEventKey else KEY_NONE
	if e.is_action_pressed("ui_cancel"): gone.emit()
	elif e.is_action_pressed("ui_left") or c == KEY_PAGEUP: take(i - 1)
	elif e.is_action_pressed("ui_right") or c == KEY_PAGEDOWN: take(i + 1)
	elif c == KEY_SPACE: pause(not halted)
	elif e.is_action_pressed("ui_up") or c in [KEY_EQUAL, KEY_KP_ADD]: zoom(STEP, size * 0.5)
	elif e.is_action_pressed("ui_down") or c in [KEY_MINUS, KEY_KP_SUBTRACT]: zoom(1.0 / STEP, size * 0.5)
	else: return false
	return true


# ---- what is seen

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.018, 0.012, 0.88 * _dark))
	if picture == null: return
	var r := shown()
	var edge := _edge() * _k
	var whole := Rect2(r.position - edge, r.size + edge * 2.0)
	for n in 7: draw_rect(Rect2(whole.position + Vector2(-2, 3) * n * _u(), whole.size).grow(n * 2.0 * _u()), Color(0, 0, 0, 0.09))
	draw_rect(whole, Color(0.055, 0.045, 0.04) if film() else PAPER)
	draw_texture_rect(picture, r, false)
	if not film(): return
	var hole := StyleBoxFlat.new()
	hole.bg_color = Color(0.80, 0.75, 0.66)
	hole.set_corner_radius_all(int(edge.y * 0.12))
	var many := 26
	for n in many: for y: float in [whole.position.y + edge.y * 0.25, whole.end.y - edge.y * 0.75]: draw_style_box(hole, Rect2(whole.position.x + (n + 0.5) * whole.size.x / many - edge.y * 0.32, y, edge.y * 0.64, edge.y * 0.5))
	if halted:
		var c := r.get_center()
		var q := 1.0 * _u()
		draw_colored_polygon(PackedVector2Array([c + Vector2(-34, -46) * q, c + Vector2(50, 0) * q, c + Vector2(-34, 46) * q]), Color(0.93, 0.89, 0.78, 0.9))
		draw_arc(c, 86.0 * q, 0.0, TAU, 72, Color(0.93, 0.89, 0.78, 0.9), 7.0 * q, true)
	var l := line()
	var y := l.get_center().y
	var now := clampf((run.stream_position if run else 0.0) / long(), 0.0, 1.0)
	draw_line(Vector2(l.position.x, y), Vector2(l.end.x, y), Color(0.85, 0.80, 0.68, 0.55), 3.0 * _u(), true)
	draw_line(Vector2(l.position.x, y), Vector2(l.position.x + l.size.x * now, y), Mark.RED.lightened(0.12), 6.0 * _u(), true)
	draw_circle(Vector2(l.position.x + l.size.x * now, y), 9.0 * _u(), Mark.RED.lightened(0.12), true, -1.0, true)
	var f := Mark.font(side)
	draw_string(f, Vector2(l.end.x + 18.0 * _u(), y + 7.0 * _u()), "%s / %s" % [clock(now * long()), clock(long())], HORIZONTAL_ALIGNMENT_LEFT, -1, int(20 * _u()), Color(0.88, 0.83, 0.71))


static func clock(s: float) -> String: return "%d:%02d" % [int(s) / 60, int(s) % 60]
