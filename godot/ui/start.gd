extends CanvasLayer
## The first thing there is: the folder on the table and a form that is filled in while the packs are mounted and the game
## itself is read. It knows nothing of the rest of the game, so that it is there at once. The picture: tools/godot/start_pic.gd.

const SIZE := Vector2(1920, 1080)
const FORM := Rect2(1060, 800, 620, 190)     ## where the empty form lies on the picture
const INK := Color(0.16, 0.13, 0.11)
const WAX := Color(0.13, 0.18, 0.33)
const WORDS := {
	"ru": ["Готовность", "Открываю ящики с картами и моделями", "Собираю экипаж", "Раскладываю бумаги на столе"],
	"en": ["Making ready", "Opening the crates: maps and models", "Calling the crew together", "Laying the papers on the table"],
}

var words: Array = WORDS.ru
var share := 0.0
var line := 0
var _sheet := Control.new()
var _face: Font = load("res://ui/desk/fonts/TT2020StyleE-Regular.woff2")


func _ready() -> void:
	var c := ConfigFile.new()
	if c.load("user://settings.cfg") == OK: words = WORDS.en if int(c.get_value("a", "tongue", 0)) == 1 else WORDS.ru
	var back := ColorRect.new()
	back.color = Color(0.05, 0.035, 0.028)
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var pic := TextureRect.new()
	pic.texture = load("res://ui/start.png")
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	pic.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(pic)
	_sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	_sheet.draw.connect(_form)
	add_child(_sheet)
	_go()


func _go() -> void:
	await _at(0.02, 1)
	var all := Packs.find(Packs.homes())
	for i in all.size():
		Packs.take(all[i])
		await _at(0.05 + 0.45 * (i + 1) / all.size(), 1)
	ResourceLoader.load_threaded_request("res://main.tscn")
	var far: Array = []
	while ResourceLoader.load_threaded_get_status("res://main.tscn", far) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		await _at(maxf(share, 0.5 + 0.3 * float(far[0])), 2)
	var scene := ResourceLoader.load_threaded_get("res://main.tscn") as PackedScene
	await _at(0.85, 3)
	var game := scene.instantiate()
	var tree := get_tree()
	tree.root.add_child(game)
	tree.current_scene = game
	await _at(0.95, 3)
	while is_instance_valid(game) and game.get("_busy"): await tree.process_frame
	await _at(1.0, 3)
	for i in 14:
		for o: Node in get_children(): (o as CanvasItem).modulate.a = 1.0 - i / 13.0
		await tree.process_frame
	queue_free()


func _at(k: float, l: int) -> void:
	share = k
	line = l
	_sheet.queue_redraw()
	await get_tree().process_frame


func _form() -> void:
	var s := _sheet.size
	var k := maxf(s.x / SIZE.x, s.y / SIZE.y)
	_sheet.draw_set_transform((s - SIZE * k) * 0.5, deg_to_rad(0.35), Vector2(k, k))
	var o := FORM.position
	_sheet.draw_string(_face, o + Vector2(0, 34), words[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 34, INK)
	_sheet.draw_line(o + Vector2(0, 46), o + Vector2(FORM.size.x, 46), INK, 2.0, true)
	_sheet.draw_string(_face, o + Vector2(0, 86), words[line], HORIZONTAL_ALIGNMENT_LEFT, FORM.size.x, 23, INK)
	var box := Rect2(o + Vector2(0, 112), Vector2(FORM.size.x - 92, 40))
	var chance := RandomNumberGenerator.new()
	chance.seed = 41
	var wax := PackedVector2Array()
	var x := 4.0
	var up := false
	while x < box.size.x * share:
		wax.append(box.position + Vector2(minf(x + (5.0 if up else 0.0), box.size.x - 4.0), (5.0 if up else box.size.y - 5.0) + chance.randf_range(-3, 3)))
		x += 4.4 + chance.randf_range(-0.8, 0.8)
		up = not up
	if wax.size() > 1: _sheet.draw_polyline(wax, Color(WAX, 0.82), 5.0, true)
	_sheet.draw_rect(box, INK, false, 2.0)
	_sheet.draw_string(_face, box.position + Vector2(box.size.x + 14, 30), "%d %%" % roundi(share * 100.0), HORIZONTAL_ALIGNMENT_LEFT, -1, 25, INK)
