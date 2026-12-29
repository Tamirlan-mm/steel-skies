class_name HallSheet extends Control
## A sheet that lies on the screen itself, with the hall or the fight going on behind it: a Page without a
## table. It never takes the keys (Q and E go on turning the turret), and what the hand does beside its
## lines goes on to whatever lies behind. Sizes are units of a screen 1080 high.

signal missed(e: InputEventMouse)            ## the hand was on the paper, but on nothing that can be used

const CLOSE := 4.5                           ## units in a mm: with a pitch of 3.25 the capitals are 15 high
const PITCH := 3.25
const LINE := 5.4                            ## mm from line to line

static var dragging := false                 ## a button is down that went down in the hall: the sheets keep out of it

var page: Page
var close := CLOSE
var _shade := ShaderMaterial.new()
var _blank := false                          ## the button went down on bare paper


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_NONE
	material = _shade
	mouse_exited.connect(_leave)


## Another page in the place of the one there was.
func lay(p: Page, shader := "desk_flat") -> void:
	if page: page.queue_free()
	page = p
	_shade.shader = load("res://shaders/%s.gdshader" % shader)
	Sheet.dress(_shade, p)
	_shade.set_shader_parameter("rim", 14.0)
	add_child(p)
	size = p.mm * close
	pivot_offset = size * 0.5
	_sharpen()
	queue_redraw()


func _ready() -> void:
	get_viewport().size_changed.connect(_sharpen)
	_sharpen()


## As many px in the page as the screen shows of it, and somewhat more.
func _sharpen() -> void:
	if page == null or not is_inside_tree(): return
	var px := clampf(close * get_viewport().get_screen_transform().get_scale().y * 1.7, 6.0, 14.0)
	if page.size == Vector2i(page.mm * px): return
	page.dense(px)
	page.stir()


func _draw() -> void:
	if page: draw_rect(Rect2(Vector2.ZERO, size).grow(14.0 * close), Color.WHITE)


## Is there paper at this place, mm?
func paper_at(at: Vector2) -> bool: return Rect2(Vector2.ZERO, page.mm).has_point(at)


func _has_point(p: Vector2) -> bool:
	if dragging and Input.get_mouse_button_mask() == 0: dragging = false      # it was let go where nobody heard it
	return page != null and not dragging and paper_at(p / close)


## The line, number or stamp at a place of the sheet, mm.
func live_at(at: Vector2) -> Control:
	for n: Node in page.body.get_children():
		var m := n as Control
		if m and m.visible and m.mouse_filter == Control.MOUSE_FILTER_STOP and not m.is_queued_for_deletion() and Rect2(Vector2.ZERO, m.size).has_point(m.get_transform().affine_inverse() * (at * Mark.U)): return m
	return null


## Where a piece is on the screen; for whoever wants to click it.
func spot_of(m: Control, share := Vector2(0.5, 0.5)) -> Vector2:
	return get_global_transform() * (m.get_transform() * (m.size * share) / Mark.U * close)


func _gui_input(e: InputEvent) -> void:
	var m := e as InputEventMouse
	if m == null: return
	accept_event()
	var at := m.position / close
	var on := live_at(at)
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if on and not _blank else Control.CURSOR_ARROW
	var b := e as InputEventMouseButton
	if b and b.pressed and on == null: _blank = true
	if _blank or on == null: missed.emit(m)
	if not _blank: page.mouse(m, at)
	if b and not b.pressed: _blank = false


func _leave() -> void:
	if page == null: return
	page.left()
	page.gui_release_focus()


## Seconds by his own clock: the free camera and the film stop the one of the game.
static func own(dt: float) -> float:
	return dt / Engine.time_scale if Engine.time_scale > 0.0 else 1.0 / clampf(Engine.get_frames_per_second(), 20.0, 240.0)


# ---- words

## Broken into lines of at most `n` letters; from the second on they begin `hang` letters in.
static func fold(text: String, n: int, hang := 0) -> String:
	var out := PackedStringArray()
	for part: String in text.split("\n"):
		var line := ""
		for w: String in part.split(" ", false):
			var room := n - (hang if out.size() > 0 else 0)
			if line != "" and line.length() + 1 + w.length() > room:
				out.append(line if out.is_empty() else " ".repeat(hang) + line)
				line = w
			else: line = w if line == "" else line + " " + w
		out.append(line if out.is_empty() else " ".repeat(hang) + line)
	return "\n".join(out).replace("\u00a0", " ")


## As a machine of the time can write it.
static func typeable(text: String) -> String:
	return text.replace("«", "\"").replace("»", "\"").replace("—", "-").replace("–", "-").replace("−", "-").replace("→", "-")
