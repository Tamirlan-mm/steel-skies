class_name ChangeList extends Control
## The choice of another tank (Switch) as it is written over the fight: the living tanks of his side, one to a line, and the
## dark while he goes over. The battle goes on behind it.

const PX := 29.0
const LINE := 41.0

var hud: Hud
var change: Switch
var k := 0.0                 ## how far it is up
var _u := 1.0
var _rows: Array[Tank] = []
var _going := ""             ## what stands in the dark


func setup(h: Hud, s: Switch) -> ChangeList:
	hud = h
	change = s
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	return self


func step(dt: float) -> void:
	_u = hud._u
	if change.open: _rows = change.list
	k = move_toward(k, 1.0 if change.open else 0.0, dt * 7.0)
	if change._to != null: _going = "Пересаживаешься: " + change.name_of(change._to)
	visible = k > 0.0 or change.k > 0.0
	if visible: queue_redraw()


func _draw() -> void:
	if k > 0.0 and change.k <= 0.0 and not hud.bare: _choice()
	if change.k <= 0.0: return
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, change.k))
	Letters.put(self, size * Vector2(0.5, 0.48), _going, 38 * _u, Color(Letters.INK, change.k * change.k), true, 1)


## Four columns: the number, whose tank it is, where it stands, how it is.
func _choice() -> void:
	var px := PX * _u
	var gap := 40 * _u
	var cells: Array = []
	var wide := [0.0, 0.0, 0.0, 0.0]
	for i in _rows.size():
		var t := _rows[i]
		var how := change.state_of(t)
		var row := [str(i + 1) if i < 9 else "", Battle.first_up(change.name_of(t)), change.place_of(t), how[0], [Letters.INK, Letters.WARM, Letters.BAD][how[1]], t.alive()]
		for c in 4: wide[c] = maxf(wide[c], Letters.width(row[c], px, c == 1))
		cells.append(row)
	wide[0] = 22 * _u
	var all: float = wide[0] + wide[1] + wide[2] + wide[3] + gap * 3.0
	var x0 := size.x * 0.5 - all * 0.5
	var tall := cells.size() * LINE * _u
	var y := size.y * 0.45 - tall * 0.5
	Letters.shade(self, Vector2(size.x * 0.5, y + tall * 0.5), Vector2(all * 0.80 + 120 * _u, tall * 0.85 + 150 * _u), 0.62 * k)
	var room := change.left()
	var head := "В какой танк пересесть?"
	Letters.put(self, Vector2(size.x * 0.5, y - 52 * _u), head, 40 * _u, Color(Letters.INK, k), true, 1)
	for i in cells.size():
		var row: Array = cells[i]
		var on := i == change.mark
		var a := k * (1.0 if row[5] else 0.5)
		var x := x0
		var base := y + (i + 0.72) * LINE * _u
		if on: draw_line(Vector2(x0, base + 9 * _u), Vector2(x0 + all, base + 9 * _u), Color(Letters.WARM, 0.8 * k), 1.6 * _u, true)
		Letters.put(self, Vector2(x, base), row[0], px, Color(Letters.WARM, a), true)
		x += wide[0] + gap
		Letters.put(self, Vector2(x, base), row[1], px, Color(Letters.INK, a), true)
		x += wide[1] + gap
		Letters.put(self, Vector2(x, base), row[2], px, Color(Letters.INK, 0.86 * a))
		x += wide[2] + gap
		Letters.put(self, Vector2(x, base), row[3], px, Color(row[4], a))
	var foot := y + tall + 50 * _u
	var says := "Менять танк можно сколько угодно раз" if room == Switch.ALWAYS else "Сменить танк можно ещё %s" % Switch.times(room)
	Letters.put(self, Vector2(size.x * 0.5, foot), says, 25 * _u, Color(Letters.INK, 0.86 * k), false, 1)
	Letters.put(self, Vector2(size.x * 0.5, foot + 36 * _u), "цифра — пересесть   ·   колесо и Enter — тоже   ·   U или Esc — остаться", 25 * _u, Color(Letters.INK, 0.72 * k), false, 1)
