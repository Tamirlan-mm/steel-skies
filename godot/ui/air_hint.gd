class_name AirHint extends Control
## A small typed card with what the keys do while the eye flies free, and how time goes. C puts it away.

const TIME := ["Время стоит", "Время идёт в 10 раз медленнее", "Время идёт как обычно"]
const N := 38                ## letters in a line
const KEY_ := 14             ## and of them for the key
const WIDE := N * HallSheet.PITCH + 15.0
var fly: Fly
var rows: Array = []
var time := -1               ## which of TIME; -1: nothing to say about it
var note := ""
var side := "de"             ## whose machine it was typed on
var sheet := HallSheet.new()
var slip := HallSlip.new()
var away := false
var _speed: Pieces.Typed
var _clock: Pieces.Note
var _said := -9
var _made := ""
var _down := 0.0


func setup(f: Fly, keys: Array) -> AirHint:
	fly = f
	rows = keys + [["C", "убрать эту карточку"]]
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.rotation_degrees = -0.7
	add_child(sheet)
	add_child(slip)
	return self


func now() -> String:
	return "скорость %s м/с" % (("%.1f" if fly.speed < 10.0 else "%.0f") % fly.speed).replace(".", ",")


func _write() -> void:
	_made = side + str(Tongue.to)
	_said = -9
	var body: Array = rows.map(func(r: Array) -> Array: return [HallSheet.typeable(r[0]), HallSheet.fold(HallSheet.typeable(r[1] if r[1] != "" else now()), N - KEY_)])
	var n := 0
	for r: Array in body: n += (r[1] as String).count("\n") + 1
	var from := 27.0 if time >= 0 else 19.0
	var p := Page.new(Vector2(WIDE, from + n * HallSheet.LINE + 3.0), "de_grey" if side == "de" else "ru_form")
	p.pitch = HallSheet.PITCH
	sheet.lay(p)
	p.typed(7.5, 9.8, "Свободная камера", true, 4.25, 3.9)
	if time >= 0: _clock = p.note(7.5, 18.6, TIME[time], 4.8, Mark.LEAD, -0.6)
	else: _clock = null
	var y := from
	for i in body.size():
		p.typed(7.5, y, body[i][0])
		var t := p.typed(7.5 + KEY_ * HallSheet.PITCH, y, body[i][1], false, HallSheet.LINE)
		if rows[i][1] == "": _speed = t
		y += HallSheet.LINE * ((body[i][1] as String).count("\n") + 1)


func _process(dt: float) -> void:
	if not visible or not is_visible_in_tree(): return
	if _made != side + str(Tongue.to) or (_clock == null) != (time < 0): _write()
	if time >= 0 and _said != time:
		_said = time
		_clock.write(TIME[time])
	if _speed: _speed.write(now())
	if note != "": slip.say(note, side, 0.3)
	_down = move_toward(_down, 1.0 if away else 0.0, HallSheet.own(dt) / 0.3)
	var e := smoothstep(0.0, 1.0, _down)
	sheet.position = Vector2(26.0, lerpf(24.0, -sheet.size.y + (28.0 if time >= 0 else 10.0) * sheet.close, e))


func _unhandled_key_input(e: InputEvent) -> void:
	var k := e as InputEventKey
	if k == null or not k.pressed or k.echo or k.physical_keycode != KEY_C or not is_visible_in_tree(): return
	away = not away
	get_viewport().set_input_as_handled()
