class_name ArchivePages extends RefCounted
## What the game was made from: folders with the photographs, films and drawings of a tank or of a place. The material
## is not ours, so it does not lie in the packs: it is read from the folder «Архив» beside the game, and its list.json
## says of every piece what it is, where it comes from and what was made by it. Without that folder they are empty.

const HOME := "Архив"
const KINDS := {"photo": "фото", "film": "фильм", "paper": "чертёж"}
const SHEET := Vector2(125, 190)
const WIDE := 90.0                             ## mm of a piece with its words
const PLACES := [Vector2(-24, -60), Vector2(68, -56), Vector2(159, -61), Vector2(-22, 47), Vector2(70, 52), Vector2(156, 44)]
const TURNS := [-1.6, 0.9, 2.2, 1.3, -1.2, -2.0]


## Where the material lies, or "".
static func home() -> String:
	var all := [OS.get_executable_path().get_base_dir().path_join(HOME)]
	for a in OS.get_cmdline_user_args(): if a.begins_with("--archive="): all.push_front(a.trim_prefix("--archive="))
	for d: String in all: if FileAccess.file_exists(d.path_join("list.json")): return d
	return ""


## The pieces of one folder: [{kind, file, title, from, made}], the file with its whole path.
static func pieces(which: String) -> Array:
	var d := home()
	if d == "": return []
	var q: Variant = JSON.parse_string(FileAccess.get_file_as_string(d.path_join("list.json")))
	if not q is Dictionary or not (q as Dictionary).get(which) is Array: return []
	var out := []
	for a: Dictionary in q[which]:
		if out.size() == PLACES.size(): break
		var b := a.duplicate()
		b.file = d.path_join(String(a.file))
		if not KINDS.has(b.kind) or not FileAccess.file_exists(b.file): continue
		if Tongue.to == Tongue.EN: for k: String in ["title", "from", "made"]: b[k] = a.get(k + "_en", a.get(k, ""))
		out.append(b)
	return out


# ---- the folders

static func cover(side: String, place: String, when: String, lines: Array, file: String, number: String, pencil := "") -> Page:
	var said := PackedStringArray()
	for l: String in lines: said.append(Bits.typist(l, side))
	return CampaignPages.cover(side, Vector2(150, 192), place, Bits.typist(when, side), said, pencil, number, file)


## The slip under two folders: what is asked, and the way back.
static func slip(side: String, head: String, ask: String, to: String, back: Callable) -> Page:
	var p := Page.new(Vector2(250, 36), {"tint": Page.PAPERS[side].tint, "worn": 0.7, "holes": [], "ragged": 0.10, "curl": 1.6}, side)
	p.pitch = 3.35
	p.typed(12, 11, Bits.typist(head, side))
	p.typed(12, 19, Bits.typist(ask, side))
	Bits.way(p, 12, 29.5, to, "Esc", back, 30)
	return p


## The list that lies in an open folder; every line leads to its piece.
static func contents(side: String, title: String, all: Array, look: Callable, back: Callable) -> Page:
	var de := side == "de"
	var p := Page.new(SHEET, "de_form" if de else "ru_form", side)
	p.pitch = 3.3
	p.paper.holes = [55.0, 135.0]
	var x := 17.0
	var n := 31
	if de: p.middle(18, "I n h a l t", true, 3.9, x)
	else: p.middle(18, "О П И С Ь", true, 4.2, x)
	p.middle(27, Bits.typist(title, side), false, 3.3, x)
	p.middle(35, Bits.typist("из чего сделана игра", side), false, 3.3, x)
	for i in all.size():
		var t := Bits.typist(all[i].title, side)
		var kind := Bits.typist(KINDS[all[i].kind], side)
		p.choice(x, 53 + i * 14.0, ("%d.) " if de else "%d. ") % (i + 1) + t, kind, look.bind(i), x + n * p.pitch + 0.1, 11.0, "." if de else ". ")
	p.note(x, 146, "Щёлкни по листу,\nчтобы рассмотреть", 7.6, Mark.NAVY if de else Mark.VIOLET, -2.0)
	Bits.way(p, x, 179, "Закрыть папку", "Esc", back, n)
	Bits.chain(p.live())
	return p


# ---- one piece

## A picture pasted on a sheet with its words typed under it.
static func piece(side: String, i: int, a: Dictionary, look: Callable) -> Page:
	var film: bool = a.kind == "film"
	var t := picture((a.file as String).get_basename() + ".jpg" if film else String(a.file))
	var inner := WIDE - 8.0
	var tall := inner * t.get_height() / t.get_width() + (2.0 * Strip.RIM if film else 0.0)
	var words := PackedStringArray()
	var n := int((WIDE - 9.0) / 1.95)
	words.append_array(Bits.broken(Bits.typist("%d. %s" % [i + 1, a.title], side), n))
	words.append_array(Bits.broken(Bits.typist(Tongue.say("Откуда:") + " " + String(a.from), side), n))
	words.append_array(Bits.broken(Bits.typist(Tongue.say("В игре:") + " " + String(a.made), side), n))
	var p := Page.new(Vector2(WIDE, 4.0 + tall + 6.5 + words.size() * 3.5), "de_grey" if side == "de" else "ru_grey", side)
	p.paper.curl = 1.6
	p.pitch = 1.95
	p.dense(18.0)
	if film:
		var s := Strip.new(t, inner, a.file)
		p.put(s, 4, 4)
	else: p.photo(4, 4, t, inner, 0.0)
	p.typed(4.5, 4.0 + tall + 6.0, "\n".join(words), false, 3.5)
	Bits.whole(p, a.title, look)
	return p


static func picture(f: String) -> Texture2D:
	var im := Image.load_from_file(f) if FileAccess.file_exists(f) else null
	if im == null:
		im = Image.create(160, 90, false, Image.FORMAT_RGB8)
		im.fill(Color(0.1, 0.1, 0.1))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


## A piece of film with its holes. It runs when it is asked to, and is heard; the gramophone is silent meanwhile.
class Strip extends Pieces.Glued:
	const RIM := 5.0
	var file := ""
	var still: Texture2D
	var run: VideoStreamPlayer

	func _init(first: Texture2D, wide: float, f: String) -> void:
		super(first, wide, 0.0)
		still = first
		file = f
		size.y += 2.0 * RIM * U
		custom_minimum_size = size

	func runs() -> bool: return run != null

	func start() -> void:
		if run: return
		var s := VideoStreamTheora.new()
		s.file = file
		run = VideoStreamPlayer.new()
		run.stream = s
		run.visible = false
		run.process_mode = Node.PROCESS_MODE_ALWAYS
		run.finished.connect(stop)
		add_child(run)
		run.play()
		_hush(true)

	func stop() -> void:
		if run == null: return
		run.stop()
		run.queue_free()
		run = null
		picture = still
		_hush(false)
		queue_redraw()
		if page: page.stir()

	func _exit_tree() -> void: if run: _hush(false)

	func _hush(on: bool) -> void:
		var bus := AudioServer.get_bus_index(Gramophone.BUS)
		if bus >= 0: AudioServer.set_bus_mute(bus, on)

	func _process(_dt: float) -> void:
		if run == null: return
		var t := run.get_video_texture()
		if t and t.get_width() > 0: picture = t
		queue_redraw()
		page.stir()

	func _draw() -> void:
		var rim := RIM * U
		for i in 6: draw_rect(Rect2(Vector2(-3, 4) * (i * 0.6), size).grow(i * 1.2 - 2.0), Color(0.08, 0.05, 0.02, 0.10))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.055, 0.045, 0.04))
		var hole := StyleBoxFlat.new()
		hole.bg_color = Color(0.80, 0.75, 0.66)
		hole.set_corner_radius_all(5)
		var n := int(size.x / (4.6 * U))
		for i in n: for y: float in [rim * 0.25, size.y - rim * 0.75]: draw_style_box(hole, Rect2((i + 0.5) * size.x / n - 13.0, y, 26.0, rim * 0.5))
		draw_texture_rect(picture, Rect2(6.0, rim, size.x - 12.0, size.y - 2.0 * rim), false)
		if run: return
		var c := size * 0.5
		draw_colored_polygon(PackedVector2Array([c + Vector2(-42, -56), c + Vector2(62, 0), c + Vector2(-42, 56)]), Color(0.93, 0.89, 0.78, 0.85))
		draw_arc(c, 105.0, 0.0, TAU, 72, Color(0.93, 0.89, 0.78, 0.85), 9.0, true)


static func strip(p: Page) -> Strip:
	for m: Node in p.body.get_children(): if m is Strip: return m as Strip
	return null
