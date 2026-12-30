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
var sound: DeskSound
var _press: SubViewport                      ## the hand stamp over the sheet, a small world of its own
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
	if sound == null:
		sound = DeskSound.new()
		add_child(sound)
	p.heard.connect(sound.play)
	p.knocked.connect(_jolt)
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


## Gives a stamp of this sheet its tool. The sheet lies on no table, so that comes and goes by itself.
func arm(s: Pieces.Stamp, side: String) -> void:
	const ROUND := 60.0                      # mm it may be seen beyond the rim
	var all := page.mm + Vector2(ROUND, ROUND) * 2.0
	if _press: _press.get_parent().queue_free()
	var glass := SubViewportContainer.new()
	glass.stretch = true
	glass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	glass.position = -Vector2(ROUND, ROUND) * close
	glass.size = all * close
	_press = SubViewport.new()
	_press.own_world_3d = true
	_press.world_3d = World3D.new()
	_press.transparent_bg = true
	_press.gui_disable_input = true
	_press.msaa_3d = Viewport.MSAA_4X
	_press.render_target_update_mode = SubViewport.UPDATE_ONCE
	glass.add_child(_press)
	add_child(glass)
	var eye := Camera3D.new()
	eye.fov = 25.0
	eye.near = 0.2
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0, 0, 0, 0)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.86, 0.72, 0.56)
	e.ambient_light_energy = 0.5
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	eye.environment = e
	_press.add_child(eye)
	eye.look_at_from_position(Vector3(0, all.y * 0.5 * Stamper.MM / tan(deg_to_rad(12.5)), 0), Vector3.ZERO, Vector3.FORWARD)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.92, 0.79)
	sun.light_energy = 1.15
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 20.0
	sun.rotation_degrees = Vector3(-52, -140, 0)
	_press.add_child(sun)
	var floor_ := MeshInstance3D.new()       # only the shadow of the tool is seen on it
	var plane := PlaneMesh.new()
	plane.size = page.mm * Stamper.MM
	floor_.mesh = plane
	var m := StandardMaterial3D.new()
	m.shadow_to_opacity = true
	m.albedo_color = Color(0.05, 0.03, 0.02)
	floor_.material_override = m
	_press.add_child(floor_)
	var h := Stamper.new(side, s)
	_press.add_child(h)
	var middle := page.mm * 0.5
	h.place = func() -> Transform3D:
		var q := (s.get_transform() * (s.size * 0.5 + s.slip) / Mark.U - middle) * Stamper.MM
		return Transform3D(Basis(Vector3.UP, -s.rotation - s.skew_), Vector3(q.x, 0.0, q.y))
	var world := _press
	h.stirred = func() -> void: world.render_target_update_mode = SubViewport.UPDATE_ONCE
	h.put_by()


## The sheet gives a little under the blow.
func _jolt(_at: Vector2, force: float) -> void:
	var was := rotation
	var t := create_tween()
	t.tween_method(func(k: float) -> void: rotation = was + 0.004 * force * k * sin(k * 23.0), 1.0, 0.0, 0.18)


## Is there paper at this place, mm?
func paper_at(at: Vector2) -> bool: return Rect2(Vector2.ZERO, page.mm).has_point(at)


func _has_point(p: Vector2) -> bool:
	if dragging and Input.get_mouse_button_mask() == 0: dragging = false      # it was let go where nobody heard it
	return page != null and not dragging and paper_at(p / close)


## The line, number or stamp at a place of the sheet, mm.
func live_at(at: Vector2) -> Control: return page.live_at(at)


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
	text = Tongue.say(text)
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
	return Tongue.typed(text).replace("«", "\"").replace("»", "\"").replace("—", "-").replace("–", "-").replace("−", "-").replace("→", "-")
