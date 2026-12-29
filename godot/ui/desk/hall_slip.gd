class_name HallSlip extends HallSheet
## Something said in the hall: a slip of paper pushed in at the lower edge of the screen, and drawn back again.

const MOST := 52                             ## letters in a line

var text := ""
var beside := 0.0                            ## what lies at the left ends there
var left := 0.0                              ## s it still lies there
var _k := 0.0


func _init() -> void:
	super()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false


func say(what: String, side: String, time := 4.0) -> void:
	left = time
	if what == text and page: return
	text = what
	var v := fold(typeable(what), MOST)
	for k in range(MOST - 1, 24, -1):            # no word alone on the last line
		var w := fold(typeable(what), k)
		if w.count("\n") > v.count("\n"): break
		v = w
	var n := 0
	for l: String in v.split("\n"): n = maxi(n, l.length())
	var p := Page.new(Vector2(n * PITCH + 15.0, 14.0 + LINE * v.count("\n") + 6.0), "de_grey" if side == "de" else "ru_grey", side)
	p.pitch = PITCH
	p.typed(7.5, 9.2, v, false, LINE)
	lay(p)
	rotation_degrees = 0.5


func _process(delta: float) -> void:
	var dt := own(delta)
	left = maxf(0.0, left - dt)
	_k = move_toward(_k, 1.0 if left > 0.0 else 0.0, dt / 0.28)
	visible = _k > 0.0
	if not visible or page == null: return
	var room := (get_parent() as Control).size
	var e := 1.0 - pow(1.0 - _k, 3.0)
	position = Vector2((room.x + beside - size.x) * 0.5 + (60.0 if beside == 0.0 else 0.0), room.y - (size.y - 5.0 * close) * e + (1.0 - e) * 60.0)
