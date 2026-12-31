class_name Readiness extends Page
## What the staff puts on the folder while a fight or the hangar is made ready: a short list, ticked off line by line, and
## under it a box that is hatched as far as it has got. It shows what has really been done, so that nobody thinks the game stands still.

const LINES := ["Местность", "Деревья и поля", "Деревня", "Танки", "Экипажи", "Проверка"]
const OFTEN := 120               ## ms between two pictures of it

var _bar: Pieces.Bar
var _said: Pieces.Note
var _ticks := 0
var _last := 0
var _rows := PackedFloat32Array()
var _x := 0.0


static func page(k: String) -> Readiness:
	var p := Readiness.new(Vector2(112, 128), "de_form" if k == "de" else "ru_form", k)
	return p._write()


func _write() -> Readiness:
	pitch = 3.05
	var de := side == "de"
	if de:
		typed(12, 16, "Klarmeldung", true, 4.25, 3.6)
		typed(12, 24, "(готовность)")
	else: printed(12, 18, "ГОТОВНОСТЬ К БОЮ", 7.6, "title")
	_x = 90.0
	var y := 38.0
	for l: String in LINES:
		if de: typed(12, y, Tongue.say(l))
		else: printed(12, y, l, 4.8)
		table(_x - 6.0, y + 1.4, [14.0], [0.01, 0.01], ".", false, false)
		_rows.append(y)
		y += 10.0
	_bar = put(Pieces.Bar.new(88.0, 7.0, Mark.RED if not de else Mark.NAVY), 12, 102) as Pieces.Bar
	_said = note(12, 122, "0 %", 8.0, Mark.LEAD, -2.0)
	return self


func got(share: float, line: int) -> void:
	var now := Time.get_ticks_msec()
	if line <= _ticks and now - _last < OFTEN and share < 1.0: return
	_last = now
	while _ticks < mini(line, _rows.size()):
		note(_x - 2.0, _rows[_ticks], "V", 8.5, Mark.LEAD, 6.0)
		_ticks += 1
	_bar.fill(share)
	_said.queue_free()
	_said = note(12, 122, "%d %%" % roundi(share * 100.0), 8.0, Mark.LEAD, -2.0)
	stir()
