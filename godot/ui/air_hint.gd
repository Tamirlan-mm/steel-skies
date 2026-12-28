class_name AirHint extends Control
## What the keys do while the eye flies free, and how time goes.

const TIME := ["Время стоит", "Время идёт в 10 раз медленнее", "Время идёт как обычно"]
var fly: Fly
var rows: Array = []
var time := -1               ## which of TIME; -1: nothing to say about it
var note := ""
var _r: Font = load("res://ui/PTSansNarrow-Regular.ttf")
var _b: Font = load("res://ui/PTSansNarrow-Bold.ttf")


func setup(f: Fly, keys: Array) -> AirHint:
	fly = f
	rows = keys
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	return self


func _process(_dt: float) -> void:
	if visible: queue_redraw()


func _draw() -> void:
	var u := size.y / 1080.0
	var ink := Color(0.93, 0.92, 0.86)
	var warm := Color(1.0, 0.76, 0.3)
	draw_rect(Rect2(Vector2(18, 16) * u, Vector2(520, 58 + rows.size() * 27 + (34 if time >= 0 else 0)) * u), Color(0.05, 0.055, 0.05, 0.62))
	var y := 50.0
	draw_string(_b, Vector2(34, y) * u, "Свободная камера", HORIZONTAL_ALIGNMENT_LEFT, -1, int(26 * u), ink)
	if time >= 0:
		y += 32
		draw_string(_b, Vector2(34, y) * u, TIME[time], HORIZONTAL_ALIGNMENT_LEFT, -1, int(22 * u), warm)
	y += 4
	for r: Array in rows:
		y += 27
		draw_string(_b, Vector2(34, y) * u, r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, int(19 * u), ink)
		draw_string(_r, Vector2(190, y) * u, r[1] if r[1] != "" else "скорость, сейчас %s м/с" % (("%.1f" if fly.speed < 10.0 else "%.0f") % fly.speed).replace(".", ","), HORIZONTAL_ALIGNMENT_LEFT, -1, int(19 * u), Color(ink, 0.82))
	if note != "":
		var w := _r.get_string_size(note, HORIZONTAL_ALIGNMENT_LEFT, -1, int(24 * u)).x
		draw_string(_r, Vector2((size.x - w) * 0.5, size.y - 60 * u), note, HORIZONTAL_ALIGNMENT_LEFT, -1, int(24 * u), warm)
