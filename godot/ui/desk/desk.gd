class_name Desk extends Control
## The commander's table: a scene of its own with boards, a lamp and paper on it, that fills the screen and
## can lie over the hangar or a fight that stands still. put() lays a Page on it, lay() a picture,
## lean() bends over a sheet, rest() straightens up again. Places are mm from the middle of the
## view: x to the right, y towards you. Nothing is drawn while nothing moves.

signal back                       ## Esc on a page that knows no better
signal heard(what: String)        ## for whoever has sounds: "pencil", "stamp", "paper"

const MM := 0.01
const SEEN := Vector2(424.0, 239.0)     ## mm of the table that have to be seen, whatever the shape of the screen
const PLATE := Vector2(352.0, 226.0)    ## and of the board that is held over a fight
const DEAF := 0.4                 ## s in which a new table hears no click: the second of a double click was for the old one
const FOV := 25.0
const TIME := 0.5                 ## s to bend over a thing
const TILT := 13.0                ## degrees the eye is off the plumb line

static var _maps := {}            ## it takes most of a second to make one small enough

var side := "de"
var sheets: Array[Sheet] = []
var view := SubViewport.new()
var eye := Camera3D.new()
var lamp := SpotLight3D.new()
var on: Sheet = null              ## what he has bent over
var _glass := TextureRect.new()
var _keys: Sheet = null           ## whose page has the keys
var _over: Sheet = null           ## whose page has the pointer
var _from := [Vector3.ZERO, Vector3.ZERO, FOV]
var _to := [Vector3.ZERO, Vector3.ZERO, FOV]
var _now := [Vector3.ZERO, Vector3.ZERO, FOV]
var _k := 1.0
var _soft := false                ## only sliding along a sheet
var _shake := 0.0
var _slide := 0.0                 ## how far the view has gone down a sheet that is longer than the screen, mm
var _again := false               ## the first picture still has the eye where it was a frame ago: one more is needed
var _things: Array[Node3D] = []   ## what is no paper
var redrawn := 0                  ## how often the table was drawn: at rest it must not grow
var _stopped: Viewport = null
var plate := false                ## no table but a board of plywood held in the hand; what lies behind it can be seen
var row: Array[Sheet] = []        ## sheets that go on one from another: from the last line of one the arrows go to the first of the next
var deaf := DEAF


func _init(whose := "de", board := false) -> void:
	side = {"tiger": "de", "t34": "ru"}.get(whose, whose)
	plate = board
	view.transparent_bg = board
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	focus_mode = Control.FOCUS_ALL
	view.own_world_3d = true
	view.world_3d = World3D.new()
	view.msaa_3d = Viewport.MSAA_4X
	view.positional_shadow_atlas_size = 8192
	view.positional_shadow_atlas_16_bits = false
	view.positional_shadow_atlas_quad_0 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	view.gui_disable_input = true
	view.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(view)
	_glass.texture = view.get_texture()
	_glass.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_glass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_glass.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_glass)
	_room()
	_to = _whole()
	_now = _to.duplicate()
	_from = _to.duplicate()
	_look()


func _room() -> void:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.012, 0.009, 0.007)
	var sky := Sky.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/desk_sky.gdshader")
	sky.sky_material = m
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	e.sky = sky
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.86, 0.66, 0.46)       # what the walls and the paper itself throw back
	e.ambient_light_energy = 0.34
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 4.0
	eye.environment = e
	eye.near = 0.2
	eye.far = 60.0
	view.add_child(eye)
	lamp.light_color = Color(1.0, 0.92, 0.79)
	lamp.light_energy = 23.0
	lamp.light_size = 0.62
	lamp.spot_range = 16.0
	lamp.spot_angle = 50.0
	lamp.spot_attenuation = 1.35
	lamp.spot_angle_attenuation = 1.5
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.003
	lamp.shadow_normal_bias = 0.3
	lamp.shadow_blur = 1.0
	view.add_child(lamp)
	lamp.look_at_from_position(Vector3(2.7, 3.7, -2.5), Vector3(0.1, 0.0, 0.0), Vector3.FORWARD)
	view.add_child(Things.plate(PLATE - Vector2(14, 6)) if plate else Things.boards(side))


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(_fit)
	get_viewport().size_changed.connect(_fit)
	visibility_changed.connect(_cover)
	mouse_exited.connect(func() -> void: _leave(null))
	_fit()
	_cover()
	grab_focus()


## As many px as the screen really has, whatever the game's own units are.
func _fit() -> void:
	if not is_inside_tree(): return
	var px := size * get_viewport().get_screen_transform().get_scale() * get_global_transform().get_scale()
	view.size = Vector2i(px.round()).max(Vector2i(64, 64))
	_to = _where(on) if on else _whole()
	if _k >= 1.0: _now = _to.duplicate()
	_look()


## What lies behind the table need not be drawn while it is covered.
func _cover() -> void:
	var there := is_visible_in_tree()
	# the lamp is near and its shadows are wide: with few samples they are a grille. The world outside gets its own back
	RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_ULTRA if there else int(ProjectSettings.get_setting("rendering/lights_and_shadows/positional_shadow/soft_shadow_filter_quality")) as RenderingServer.ShadowQuality)
	if there and not plate and _stopped == null and not get_viewport().disable_3d:
		_stopped = get_viewport()
		_stopped.disable_3d = true
	elif not there and _stopped:
		_stopped.disable_3d = false
		_stopped = null
	if there: stir()


func _exit_tree() -> void:
	if _stopped: _stopped.disable_3d = false
	_stopped = null
	RenderingServer.positional_soft_shadow_filter_set_quality(int(ProjectSettings.get_setting("rendering/lights_and_shadows/positional_shadow/soft_shadow_filter_quality")) as RenderingServer.ShadowQuality)


func stir() -> void:
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	redrawn += 1
	_again = true


# ---- laying things on it

## A page: its middle at `at`, turned by `turn` degrees. It lies over all that lies there already; `high`: sheets under it that nobody sees.
func put(p: Page, at: Vector2, turn := 0.0, high := 0) -> Sheet:
	if p.get_parent(): p.get_parent().remove_child(p)
	view.add_child(p)                    # drawn before the table that shows it
	p.drawn.connect(stir)
	p.heard.connect(func(w: String) -> void: heard.emit(w))
	p.knocked.connect(func(_a: Vector2, force: float) -> void: _shake = force)
	p.back.connect(_back)
	return _add(Sheet.of_page(p), at, turn, high)


## A photograph, size in mm.
func lay(what: Texture2D, mm: Vector2, at: Vector2, turn := 0.0, high := 0) -> Sheet:
	return _add(Sheet.of_photo(what, mm, side == "de"), at, turn, high)


## The map of the day with pencil on it. `marks` as in Chart, metres of the game; `large`: how much bigger than printed.
## Null if there is no map to lay.
func chart(at: Vector2, turn := 0.0, high := 0, marks: Array = [], large := 1.0) -> Sheet:
	var t: Texture2D = _maps.get(side) if marks.is_empty() else null
	if t == null: t = Chart.picture(side, marks, 3040 if side == "de" else 3014)
	if t == null: return null
	if marks.is_empty(): _maps[side] = t
	var s := Chart.sheet(Chart.SIDE[side])
	var p := Page.new(Vector2(s.mm[0], s.mm[1]) * large, {"tint": Color("d8d2c0"), "worn": 0.0, "holes": [], "ragged": 0.10, "curl": 3.0, "seed": 1944}, side)
	p.dense(7.0)
	p.face = t
	var n := Chart.DIR + "chart_%s_n.png" % Chart.SIDE[side]
	if ResourceLoader.exists(n): p.relief = load(n)
	p.name = "Chart"
	return put(p, at, turn, high)


## Any other thing: a pencil, a clip, a round. It lies on what lies there.
func set_down(o: Node3D, at: Vector2, turn := 0.0) -> Node3D:
	view.add_child(o)
	var long: float = o.get_meta("long", 0.0)
	var up := 0.0
	for i in 9: up = maxf(up, height(at + Vector2.from_angle(deg_to_rad(turn)) * long * (i / 8.0 - 0.5)))
	o.position += Vector3(at.x, up, at.y) * MM
	o.rotation_degrees.y = -turn
	_things.append(o)
	stir()
	return o


## Another sheet comes down here: the pencil and whatever else would lie across it is taken into the hand, and put back when it goes.
func make_room(s: Sheet) -> void:
	for o: Node3D in _things:
		var long: float = maxf(20.0, o.get_meta("long", 20.0))
		for i in 9:
			var q := (Vector2(o.position.x, o.position.z) / MM + Vector2.from_angle(-o.rotation.y) * long * (i / 8.0 - 0.5) - Vector2(s.position.x, s.position.z) / MM).rotated(s.rotation.y) + s.mm * 0.5
			if Rect2(Vector2.ZERO, s.mm).grow(3.0).has_point(q): o.visible = false
	stir()


func give_back() -> void:
	for o: Node3D in _things: o.visible = true
	stir()


## How high the paper stands at a place of the table, mm.
func height(at: Vector2) -> float:
	var h := 0.0
	for s: Sheet in sheets:
		var q := (at - Vector2(s.position.x, s.position.z) / MM).rotated(s.rotation.y) + s.mm * 0.5
		if Rect2(Vector2.ZERO, s.mm).has_point(q): h = maxf(h, s.position.y / MM + s.lift(q))
	return h


func _add(s: Sheet, at: Vector2, turn: float, high: int) -> Sheet:
	view.add_child(s)
	s.position = Vector3(at.x, high * Sheet.THICK, at.y) * MM
	s.rotation_degrees.y = -turn
	s.settle(sheets)
	sheets.append(s)
	stir()
	return s


func take_away(s: Sheet) -> void:
	sheets.erase(s)
	row.erase(s)
	if on == s: rest()
	if _keys == s: _keys = null
	if _over == s: _over = null
	if s.page: s.page.queue_free()
	s.queue_free()
	stir()


# ---- the eye

## Bends over a sheet. `close`: px of a screen 1080 high in one mm of it. Nought: the whole of it, or as much as can still be
## read well; the wheel and the keys then go down the sheet. Less than nought: the whole of it, however small. `down`: where on
## a longer sheet it begins, mm from its upper end.
func lean(s: Sheet, close := 0.0, at_once := false, down := 0.0) -> void:
	on = s
	_slide = down
	if s: s.set_meta("close", close)
	_go(at_once)
	if s and s.page: keys(s)


## Straightens up: the whole table.
func rest(at_once := false) -> void:
	on = null
	_go(at_once)


## The keys go to the page of this sheet.
func keys(s: Sheet) -> void: _keys = s


func _go(at_once: bool) -> void:
	_from = _now.duplicate()
	_to = _where(on) if on else _whole()
	_soft = false
	_k = 1.0 if at_once else 0.0
	if at_once: _now = _to.duplicate()
	_look()


func _aim(at: Vector2, seen: float, tilt: float, fov: float) -> Array:
	var far := seen * MM * 0.5 / tan(deg_to_rad(fov * 0.5))
	var p := Vector3(at.x, 0.0, at.y) * MM
	return [p + Vector3(0.0, cos(deg_to_rad(tilt)), sin(deg_to_rad(tilt))) * far, p, fov]


func _shape() -> float: return size.x / size.y if size.y > 1.0 else 1.78


## All of it on a screen of any shape.
func _whole() -> Array:
	var all := PLATE if plate else SEEN
	return _aim(Vector2.ZERO, maxf(all.y, all.x / _shape()), 4.0 if plate else TILT, FOV)


## How many mm of the table a sheet needs from edge to edge of the screen, and how far one can go down it.
func _reach(s: Sheet) -> Vector2:
	var shape := _shape()
	var a := absf(s.rotation.y)
	var box := Vector2(s.mm.x * cos(a) + s.mm.y * sin(a), s.mm.y * cos(a) + s.mm.x * sin(a))
	var seen := maxf(box.y * 1.07, box.x * 1.06 / shape)
	var close: float = s.get_meta("close", 0.0)
	if close > 0.0: seen = 1080.0 / close
	elif close == 0.0 and s.page: seen = minf(seen, 1080.0 / s.page.near())
	return Vector2(seen, maxf(0.0, box.y * 1.05 - seen))


func _where(s: Sheet) -> Array:
	var r := _reach(s)
	_slide = clampf(_slide, 0.0, r.y)
	return _aim(Vector2(s.position.x, s.position.z) / MM + Vector2(0.0, _slide - r.y * 0.5), r.x, 7.0, FOV * 0.84)


func _look() -> void:
	eye.look_at_from_position(_now[0], _now[1], Vector3.FORWARD)
	eye.fov = _now[2]
	stir()


func _process(dt: float) -> void:
	deaf = maxf(0.0, deaf - dt)
	if _again:
		_again = false
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
	if _k < 1.0:
		_k = minf(1.0, _k + minf(dt, 0.05) / (0.22 if _soft else TIME))
		var e := 1.0 - pow(1.0 - _k, 3.0) if _soft else _k * _k * _k * (_k * (_k * 6.0 - 15.0) + 10.0)
		for i in 2: _now[i] = (_from[i] as Vector3).lerp(_to[i], e)
		if not _soft: _now[0] = (_now[0] as Vector3) + Vector3(0, 0.12 * sin(e * PI), 0)
		_now[2] = lerpf(_from[2], _to[2], e)
		_look()
	if _shake > 0.0:
		_shake = maxf(0.0, _shake - dt / 0.16)
		eye.h_offset = 0.006 * _shake * sin(_shake * 31.0)
		eye.v_offset = 0.010 * _shake * cos(_shake * 27.0)
		stir()


## Is the eye on its way? A click then cuts it short.
func moving() -> bool: return _k < 1.0 and not _soft


# ---- the pointer and the keys

func _ray(at: Vector2) -> Array:
	var q := at / size * Vector2(view.size)
	return [eye.project_ray_origin(q), eye.project_ray_normal(q)]


## The uppermost sheet under a point of the screen and the place on it, mm; or an empty list.
func under(at: Vector2) -> Array:
	var r := _ray(at)
	var out: Array = []
	var best := INF
	for s: Sheet in sheets:
		var p := s.hit(r[0], r[1])
		if p == Vector2.INF: continue
		var d: float = (r[0] as Vector3).distance_to(s.at(p))
		if d < best:
			best = d
			out = [s, p]
	return out


## Where a point of a sheet is on the screen.
func on_screen(s: Sheet, p: Vector2) -> Vector2: return eye.unproject_position(s.at(p)) / Vector2(view.size) * size


func _leave(to: Sheet) -> void:
	if _over and _over != to and _over.page: _over.page.left()
	_over = to


func _gui_input(e: InputEvent) -> void:
	if not e is InputEventMouse:
		if _key(e): accept_event()
		return
	accept_event()
	var b := e as InputEventMouseButton
	if b and b.pressed and moving() and b.button_index == MOUSE_BUTTON_LEFT:
		_k = 1.0
		_now = _to.duplicate()
		_look()
		return
	var u := under((e as InputEventMouse).position)
	var s: Sheet = u[0] if u.size() > 0 else null
	_leave(s)
	mouse_default_cursor_shape = s.page.pointer(u[1]) if s and s.page else Control.CURSOR_ARROW
	if s == null or s.page == null or b and b.pressed and deaf > 0.0: return
	s.page.mouse(e as InputEventMouse, u[1])
	if b and b.pressed:
		_keys = s
		if on == s and b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and not s.page.is_input_handled(): slide(-24.0 if b.button_index == MOUSE_BUTTON_WHEEL_UP else 24.0)


## Moves the view along a sheet that is longer than the screen.
func slide(by: float) -> void:
	if on == null or _reach(on).y <= 0.0: return
	_slide += by
	_from = _now.duplicate()
	_to = _where(on)
	_soft = true
	_k = 0.0


func _unhandled_key_input(e: InputEvent) -> void:
	if is_visible_in_tree() and _key(e) and is_inside_tree(): get_viewport().set_input_as_handled()


func _key(e: InputEvent) -> bool:
	if _keys == null or _keys.page == null:
		if e.is_action_pressed("ui_cancel"): _back()
		return e.is_action_pressed("ui_cancel")
	if _across(e): return true
	var p := _keys.page
	var yes := p.key(e)
	var m := p.gui_get_focus_owner()
	if yes and on and on.page == p and m:         # what the keys are on has to be seen
		var r := _reach(on)
		var y := (m.position.y + m.size.y * 0.5) / Mark.U - on.mm.y * 0.5 - _slide + r.y * 0.5
		var room := r.x * 0.5 - 26.0
		if absf(y) > room: slide(y - room * signf(y))
	return yes


## From sheet to sheet in `row`.
func _across(e: InputEvent) -> bool:
	var i := row.find(_keys)
	var m := _keys.page.gui_get_focus_owner()
	if i < 0 or row.size() < 2 or m == null: return false
	var all := _keys.page.live()
	var way := 0
	var side_ := m is Pieces.Choice and (e.is_action_pressed("ui_right") or e.is_action_pressed("ui_left"))
	if side_: way = 1 if e.is_action_pressed("ui_right") else -1
	elif m == all[-1] and (e.is_action_pressed("ui_down") or e.is_action_pressed("ui_focus_next")): way = 1
	elif m == all[0] and (e.is_action_pressed("ui_up") or e.is_action_pressed("ui_focus_prev")): way = -1
	if way == 0: return false
	var to := row[posmod(i + way, row.size())]
	var there := to.page.live()
	var next := there[0] if way > 0 else there[-1]
	if side_: for c: Control in there: if absf(c.position.y - m.position.y) < absf(next.position.y - m.position.y): next = c
	m.release_focus()
	keys(to)
	next.grab_focus()
	return true


func _back() -> void: back.emit()
