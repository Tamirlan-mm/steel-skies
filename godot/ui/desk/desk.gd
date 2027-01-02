class_name Desk extends Control
## The commander's table: a scene of its own with boards, a lamp and paper on it, that fills the screen and
## can lie over the hangar or a fight that stands still. put() lays a Page on it, lay() a picture,
## lean() bends over a sheet, rest() straightens up again. Places are mm from the middle of the
## view: x to the right, y towards you. Nothing is drawn while nothing moves.

signal back                       ## Esc on a page that knows no better
signal heard(what: String)        ## for whoever has sounds: see DeskSound

const MM := 0.01
const SEEN := Vector2(424.0, 239.0)     ## mm of the table that have to be seen, whatever the shape of the screen
const PLATE := Vector2(352.0, 226.0)    ## and of the board that is held over a fight
const DEAF := 0.4                 ## s in which a new table hears no second click of a double one: that was for the old table
const FOV := 25.0
const TIME := 0.45                ## s to bend over a thing
const DROP := 1.2                 ## mm a sheet is held up for every mm it still has to go: so it passes over all that lies there
const RAISE := 0.5                ## s to pull a sheet out from under others and lay it on them
const TILT := 13.0                ## degrees the eye is off the plumb line

static var plain := false         ## a card with little memory (Gfx): smaller shadows, coarser edges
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
var pan := Vector2.ZERO           ## mm the eye is off its place, on its way from another table
var dip := 0.0                    ## and how much higher it goes there, units
var veil := Vector3.ZERO          ## the way of that and where the old table still covers this one, as in desk_glide
var picked: Sheet                 ## what has been pulled out from under others and lies on them for now
var _picked_was: Sheet            ## its shape before that
var _job := -1                    ## the thread that finds out how it will lie there
var _twins: Array[Sheet] = []
var _play: Tween                  ## the sheets on the move
var _end := Callable()            ## what brings them to where they go, at once
var _fly := {}                    ## sheet or thing -> mm it is over its place
var _held := {}                   ## sheet somebody holds up -> {mm, with: what lies on it}
var _hands := {}                  ## stamp of a page -> the tool for it
var _jolted := {}                 ## sheet -> how much it still shakes


func _init(whose := "de", board := false) -> void:
	side = {"tiger": "de", "t34": "ru"}.get(whose, whose)
	plate = board
	view.transparent_bg = board
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	focus_mode = Control.FOCUS_ALL
	view.own_world_3d = true
	view.world_3d = World3D.new()
	view.msaa_3d = Viewport.MSAA_2X if plain else Viewport.MSAA_4X
	view.positional_shadow_atlas_size = 4096 if plain else 8192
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
	give_back()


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


func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE: return
	if _job >= 0: WorkerThreadPool.wait_for_task_completion(_job)
	for q: Sheet in _twins: if is_instance_valid(q): q.free()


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
	p.back.connect(_back)
	var s := _add(Sheet.of_page(p), at, turn, high)
	p.knocked.connect(func(_a: Vector2, force: float) -> void:
		_shake = force
		_jolted[s] = [force, s.position, s.rotation.y])
	for m: Node in p.body.get_children(): if m is Pieces.Stamp and (m as Pieces.Stamp).focus_mode == Control.FOCUS_ALL:
		var h := Stamper.new(side, m as Pieces.Stamp, s)
		view.add_child(h)
		_hands[m] = h
		if is_inside_tree(): _park(h)
	return s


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
	o.set_meta("y", o.position.y)
	_things.append(o)
	stir()
	return o


## Another sheet comes down here: the pencil and whatever else would lie across it is taken into the hand, and put back when it goes.
func make_room(s: Sheet) -> void:
	for o: Node3D in _things: if _touches(o, s): o.visible = false
	for m: Pieces.Stamp in _hands: if (_hands[m] as Stamper).sheet != s and _touches(_hands[m], s): (_hands[m] as Stamper).put_by()
	stir()


## Does a thing lie on a sheet anywhere?
func _touches(o: Node3D, s: Sheet) -> bool:
	var long: float = maxf(20.0, o.get_meta("long", 20.0))
	for i in 9:
		var q := (Vector2(o.position.x, o.position.z) / MM + Vector2.from_angle(-o.rotation.y) * long * (i / 8.0 - 0.5) - Vector2(s.position.x, s.position.z) / MM).rotated(s.rotation.y) + s.mm * 0.5
		if Rect2(Vector2.ZERO, s.mm).grow(3.0).has_point(q): return true
	return false


func give_back() -> void:
	for o: Node3D in _things: o.visible = true
	for m: Pieces.Stamp in _hands: _park(_hands[m])
	stir()


## How high the paper stands at a place of the table, mm.
func height(at: Vector2) -> float:
	var h := 0.0
	for s: Sheet in sheets:
		var q := (at - Vector2(s.position.x, s.position.z) / MM).rotated(s.rotation.y) + s.mm * 0.5
		if Rect2(Vector2.ZERO, s.mm).has_point(q): h = maxf(h, s.base + s.lift(q))
	return h


func _add(s: Sheet, at: Vector2, turn: float, high: int) -> Sheet:
	view.add_child(s)
	s.base = high * Sheet.THICK
	s.position = Vector3(at.x, s.base, at.y) * MM
	s.rotation_degrees.y = -turn
	s.settle(sheets)
	sheets.append(s)
	stir()
	return s


func take_away(s: Sheet) -> void:
	hurry()
	if picked: lay_back(true)
	sheets.erase(s)
	for a: Dictionary in [_fly, _held, _jolted]: a.erase(s)
	if s.page: for m: Node in s.page.body.get_children(): if _hands.has(m):
		(_hands[m] as Node).queue_free()
		_hands.erase(m)
	row.erase(s)
	if on == s: rest()
	if _keys == s: _keys = null
	if _over == s: _over = null
	if s.page: s.page.queue_free()
	s.queue_free()
	stir()


# ---- sheets on the move: none ever goes through another

## Everything at the height at which it is held just now.
func _level() -> void:
	for s: Sheet in sheets: s.position.y = (s.base + _up_by(s)) * MM
	for o: Node3D in _things: o.position.y = float(o.get_meta("y")) + _up_by(o) * MM
	stir()


func _up_by(o: Node3D) -> float:
	var h: float = _fly.get(o, 0.0)
	for q: Sheet in _held: if o == q or o in _held[q].with: h = maxf(h, _held[q].mm)
	return h


## What lies on a sheet, and on that, and so on. `by`: mm beside it that still count.
func _on_it(s: Sheet, by := 3.0) -> Array[Node3D]:
	var out: Array[Node3D] = []
	var under_: Array[Sheet] = [s]
	for q: Sheet in sheets.slice(sheets.find(s) + 1): if under_.any(func(u: Sheet) -> bool: return q.over(u, by)):
		under_.append(q)
		out.append(q)
	for o: Node3D in _things: if under_.any(func(u: Sheet) -> bool: return _touches(o, u)): out.append(o)
	return out


## mm at which a sheet passes over all the others but those.
func _over_all(s: Sheet, but: Array = []) -> float:
	var h := 0.0
	for q: Sheet in sheets: if q != s and not q in but: h = maxf(h, q.base + q.tallest)
	for o: Node3D in _things: if o.visible and not o in but: h = maxf(h, float(o.get_meta("y")) / MM + 8.0)
	return h + 0.6 - s.base


## Takes a sheet up by so many mm with whatever lies on it, or lets it down again.
func hoist(s: Sheet, up: float, time := 0.16) -> void:
	if not _held.has(s): _held[s] = {"mm": 0.0, "with": []}
	_held[s].with = _on_it(s, 0.0)           # what only lies beside it stays where it is
	var h: Dictionary = _held[s]
	if h.has("way"): (h.way as Tween).kill()
	var t := s.create_tween()
	h.way = t
	t.tween_method(func(v: float) -> void:
		h.mm = v
		_level(), float(h.mm), up, time).set_trans(Tween.TRANS_SINE)


## A sheet comes to its place from `by` mm beside it.
func bring(s: Sheet, by: Vector2, turn: float, time: float) -> void:
	var to := s.position
	var way := s.rotation.y
	var up := _over_all(s)
	var round_ := absf(deg_to_rad(turn)) * s.mm.length() * 0.5
	var step := func(k: float) -> void:
		var at := by * (1.0 - k)
		s.position.x = to.x + at.x * MM
		s.position.z = to.z + at.y * MM
		s.rotation.y = way - deg_to_rad(turn) * (1.0 - k)
		_fly[s] = minf(up, DROP * (at.length() + round_ * (1.0 - k)))
		_level()
	step.call(0.0)
	s.create_tween().tween_method(step, 0.0, 1.0, time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## What is on the move is at its place now.
func hurry() -> void:
	if _play: _play.kill()
	_play = null
	var then := _end
	_end = Callable()
	if then.is_valid(): then.call()


func _run(step: Callable, time: float, at_once: bool) -> void:
	_end = func() -> void:
		step.call(1.0)
		_fly.clear()
		_level()
	if at_once or not is_inside_tree():
		hurry()
		return
	_play = create_tween()
	_play.tween_method(step, 0.0, 1.0, time)
	_play.tween_callback(hurry)


## Pulls a sheet out from under those that cover a part of it and lays it on them. The one that was picked before goes back.
func pick(s: Sheet, at_once := false) -> void:
	if picked == s: return
	hurry()
	if picked: lay_back(true)
	var on_it := _on_it(s)
	var papers: Array = on_it.filter(func(o: Node3D) -> bool: return o is Sheet)
	if papers.is_empty(): return
	picked = s
	_picked_was = s.twin()
	_picked_was.mesh = s.mesh
	_picked_was._shade = MeshInstance3D.new()
	_picked_was.add_child(_picked_was._shade)
	_picked_was._shade.mesh = s._shade.mesh
	var new_ := s.twin()
	new_.base = 0.0
	new_.position.y = 0.0
	var below: Array[Sheet] = []
	for q: Sheet in sheets: if q != s: below.append(q.twin())
	_twins.append_array(below + ([new_, _picked_was] as Array[Sheet]))
	_job = WorkerThreadPool.add_task(func() -> void: new_.settle(below))
	var done := func() -> void:
		WorkerThreadPool.wait_for_task_completion(_job)
		_job = -1
		s.take(new_)
		s.base = 0.0
		for q: Sheet in below + ([new_] as Array[Sheet]):
			_twins.erase(q)
			q.free()
	_pull(s, papers, on_it, done, true, at_once)
	heard.emit("paper")


## And back under them.
func lay_back(at_once := false) -> void:
	if picked == null: return
	hurry()
	if picked == null: return
	var s := picked
	var was := _picked_was
	picked = null
	_picked_was = null
	var on_it := _on_it(s)
	_pull(s, on_it.filter(func(o: Node3D) -> bool: return o is Sheet), on_it, func() -> void:
		s.take(was)
		s.base = was.base
		_twins.erase(was)
		was.free(), false, at_once)


## `s` leaves from under `papers` sideways and comes back over them, or the other way round; on the way `shape` gives it the new one.
func _pull(s: Sheet, papers: Array, on_it: Array[Node3D], shape: Callable, up: bool, at_once: bool) -> void:
	var from := Vector2(s.position.x, s.position.z)
	var out := _way_out(s, papers) * MM
	var low := _over_all(s, on_it)
	var mid := low + s.tallest + 4.0
	var high := mid + 6.0
	for q: Sheet in papers: high = maxf(high, mid + q.base + q.tallest + 5.0)
	var got := [false]
	_run(func(k: float) -> void:
		var t := k if up else 1.0 - k
		var held := smoothstep(0.0, 0.2, t) * (1.0 - smoothstep(0.82, 1.0, t))
		var off := smoothstep(0.17, 0.46, t) * (1.0 - smoothstep(0.54, 0.83, t))
		if k >= 0.5 and not got[0]:
			got[0] = true
			shape.call()
		s.position.x = from.x + out.x * off
		s.position.z = from.y + out.y * off
		for o: Node3D in on_it: if is_instance_valid(o): _fly[o] = mid * held
		_fly[s] = lerpf(low, high, smoothstep(0.46, 0.54, t)) * held
		_level(), RAISE, at_once)


## The shortest way on which a sheet comes out from under others, mm.
func _way_out(s: Sheet, papers: Array) -> Vector2:
	var q := s.twin()
	var best := Vector2(0.0, -500.0)
	for i in 32:
		var d := Vector2.from_angle(TAU * i / 32.0)
		var far := 4.0
		while far < best.length():
			q.position = s.position + Vector3(d.x, 0.0, d.y) * far * MM
			if not papers.any(func(o: Sheet) -> bool: return q.over(o, 2.0)): break
			far += 4.0
		if far < best.length(): best = d * far
	q.free()
	return best


## `low` goes to `to` [x, z in the table's units, turn] and lies over `high`, which goes to `there`: until now it was the other
## way round. `shapes` gives everything its new shape and order, called once, while all of it is up.
func trade(low: Sheet, high: Sheet, to: Vector3, there: Vector3, shapes: Callable, at_once := false) -> void:
	hurry()
	var on_it := _on_it(low).filter(func(o: Node3D) -> bool: return o != high)
	for o: Node3D in _on_it(high): if not o in on_it: on_it.append(o)
	var free_ := _over_all(low, on_it + [high])
	var second := free_ + maxf(low.tallest, high.tallest) + 6.0
	var third := second + maxf(low.tallest, high.tallest) + 6.0
	var a := Vector3(low.position.x, low.position.z, low.rotation.y)
	var b := Vector3(high.position.x, high.position.z, high.rotation.y)
	var out := Vector3(-(high.mm.x + 14.0) * MM, 0.0, 0.0)
	var got := [false]
	_run(func(k: float) -> void:
		if k > 0.45 and not got[0]:
			got[0] = true
			shapes.call()
		var held := smoothstep(0.0, 0.14, k) * (1.0 - smoothstep(0.88, 1.0, k))
		var p := a.lerp(to, smoothstep(0.34, 0.66, k))
		var q := b.lerp(there, smoothstep(0.40, 0.56, k)) + out * (smoothstep(0.12, 0.40, k) - smoothstep(0.58, 0.88, k))
		for o: Array in [[low, p], [high, q]]:
			(o[0] as Sheet).position.x = o[1].x
			(o[0] as Sheet).position.z = o[1].y
			(o[0] as Sheet).rotation.y = o[1].z
		var change := smoothstep(0.42, 0.56, k)
		_fly[low] = lerpf(free_, second, change) * held
		_fly[high] = lerpf(second, free_, change) * held
		for o: Node3D in on_it: if is_instance_valid(o): _fly[o] = third * held
		_level(), 0.7, at_once)


# ---- the hand stamps

func _park(h: Stamper) -> void: h.park(self)


## Is there bare table, map or picture round a place, mm, so that a thing may lie there? `turn` and `mm`: how it lies.
func bare(at: Vector2, mm: Vector2, turn: float, but: Node3D = null) -> bool:
	var pts: PackedVector2Array = []
	for i in 5: for k in 4: pts.append(at + (Vector2(i / 4.0 - 0.5, k / 3.0 - 0.5) * mm).rotated(turn))
	for s: Sheet in sheets: if s.page and s.page.name != "Chart":
		var words_: Array = s.page.inked()
		for p: Vector2 in pts:
			var q := (p - Vector2(s.position.x, s.position.z) / MM).rotated(s.rotation.y) + s.mm * 0.5
			for r: Rect2 in words_: if r.has_point(q): return false
	var mine := _strip(at, mm, turn)
	for o: Node3D in _things: if o != but:
		var its := _strip(Vector2(o.position.x, o.position.z) / MM, Vector2(maxf(30.0, o.get_meta("long", 30.0)), 14.0), -o.rotation.y)
		if not Geometry2D.intersect_polygons(mine, its).is_empty(): return false
	return true


func _strip(at: Vector2, mm: Vector2, turn: float) -> PackedVector2Array:
	var o := PackedVector2Array()
	for c: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5)]: o.append(at + (c * mm).rotated(turn))
	return o


## The part of the table that is seen when the eye has come to rest, mm.
func seen() -> Rect2:
	var high := (_to[0] as Vector3).distance_to(_to[1]) * tan(deg_to_rad(_to[2] * 0.5)) * 2.0 / MM
	return Rect2(Vector2(_to[1].x, _to[1].z) / MM - Vector2(high * _shape(), high) * 0.5, Vector2(high * _shape(), high))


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


## The same for whoever moves the table along.
func look() -> void: _look()


## The picture of it.
func glass() -> TextureRect: return _glass


## How much of its way the eye has gone, 0..1.
func gone() -> float: return _k


func _look() -> void:
	var off := Vector3(pan.x, 0.0, pan.y) * MM
	eye.look_at_from_position(_now[0] + off + (_now[0] - _now[1]).normalized() * dip, _now[1] + off, Vector3.FORWARD)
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
		for s: Sheet in _jolted:                 # the sheet itself gives a little under the blow
			var j: Array = _jolted[s]
			var k := _shake * float(j[0])
			s.position.x = j[1].x + 0.0035 * k * sin(_shake * 23.0)
			s.position.z = j[1].z + 0.0045 * k * sin(_shake * 19.0)
			s.rotation.y = j[2] + 0.0026 * k * sin(_shake * 21.0)
		if _shake <= 0.0: _jolted.clear()
		stir()


## Is the eye on its way? What is pressed then counts all the same.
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


## Whatever lies under the pointer is found anew when it moves next.
func forget() -> void: _leave(null)


func _leave(to: Sheet) -> void:
	if _over and _over != to and _over.page: _over.page.left()
	_over = to


func _gui_input(e: InputEvent) -> void:
	if not e is InputEventMouse:
		if _key(e): accept_event()
		return
	accept_event()
	var b := e as InputEventMouseButton
	var there := (e as InputEventMouse).position / size - Vector2(0.5, 0.5)
	if veil != Vector3.ZERO and there.dot(Vector2(veil.x, veil.y)) < veil.z: return       # the old table still lies there
	if b and b.pressed and b.double_click and deaf > 0.0: return
	var u := under((e as InputEventMouse).position)
	var s: Sheet = u[0] if u.size() > 0 else null
	_leave(s)
	mouse_default_cursor_shape = s.page.pointer(u[1]) if s and s.page else Control.CURSOR_ARROW
	if s == null or s.page == null: return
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
