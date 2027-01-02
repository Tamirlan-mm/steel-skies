class_name ArchivePages extends RefCounted
## What the game was made from: folders with the photographs, films and drawings of a tank or of a place. The material
## is not ours, so it does not lie in the packs: it is read from the folder «Архив» beside the game, and its list.json
## says of every piece what it is, where it comes from and what was made by it. Without that folder they are empty.
## tools/archive/fill.py makes that folder.

const HOME := "Архив"
const KINDS := {"photo": "фото", "film": "фильм", "paper": "чертёж"}
const SHEET := Vector2(139, 190)
const WIDE := 90.0                             ## mm of a piece with its words
const PLACES := [Vector2(-24, -60), Vector2(68, -56), Vector2(159, -61), Vector2(-22, 47), Vector2(70, 52), Vector2(156, 44)]
const TURNS := [-1.6, 0.9, 2.2, 1.3, -1.2, -2.0]
const PART := Vector2(97, 90)                  ## a folder inside a folder
const ROWS := 4                                ## so many of them side by side


## Where the material lies, or "".
static func home() -> String:
	var all := [OS.get_executable_path().get_base_dir().path_join(HOME)]
	for a in OS.get_cmdline_user_args(): if a.begins_with("--archive="): all.push_front(a.trim_prefix("--archive="))
	for d: String in all: if FileAccess.file_exists(d.path_join("list.json")): return d
	return ""


## What lies in one folder: [{key, name, made, items: [{kind, file, small, title, from, made, long}]}], the files with their
## whole path. An item says itself what it was used for, or its folder does.
static func parts(which: String) -> Array:
	var d := home()
	if d == "": return []
	var q: Variant = JSON.parse_string(FileAccess.get_file_as_string(d.path_join("list.json")))
	if not q is Dictionary or not (q as Dictionary).get(which) is Array: return []
	var out := []
	for a: Variant in q[which]:
		if not a is Dictionary or not (a as Dictionary).get("items") is Array: continue
		var p: Dictionary = _told(a, ["name", "made"])
		p.items = []
		for b: Dictionary in a.items:
			var c := _told(b, ["title", "from", "made"])
			if c.made == "": c.made = p.made
			if not KINDS.has(c.get("kind")) or not FileAccess.file_exists(d.path_join(String(b.file))): continue
			c.small = d.path_join(String(b.get("small", b.file)))
			c.file = d.path_join(String(b.file))
			p.items.append(c)
		if not (p.items as Array).is_empty(): out.append(p)
	return out


static func _told(a: Dictionary, words: Array) -> Dictionary:
	var b := a.duplicate()
	for k: String in words: b[k] = String(a.get(k + "_en", a.get(k, "")) if Tongue.to == Tongue.EN else a.get(k, ""))
	return b


## "36 фото, 12 фильмов"
static func count(all: Array) -> String:
	var n := {"photo": 0, "film": 0, "paper": 0}
	for a: Dictionary in all: n[a.kind] += 1
	var out := PackedStringArray()
	for k: String in n: if n[k] > 0: out.append("%d %s" % [n[k], Tongue.say(_many(k, n[k]))])
	return ", ".join(out)


static func _many(kind: String, n: int) -> String:
	if kind == "photo": return "фото"
	var one := n % 10 == 1 and n % 100 != 11
	var few := n % 10 in [2, 3, 4] and not n % 100 in [12, 13, 14]
	if kind == "film": return "фильм" if one else "фильма" if few else "фильмов"
	return "чертёж" if one else "чертежа" if few else "чертежей"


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


## A smaller folder out of a large one, with one of its photographs under the clip.
static func part(side: String, n: int, a: Dictionary) -> Page:
	var p := Page.new(PART, CampaignPages.CARD[side], side)
	p.paper = CampaignPages.CARD[side].duplicate()
	p.paper.seed = 311 + n * 7
	p.pitch = 3.3
	p.dense(9.0)
	p.tape(5.5, 9.6, "%d. %s" % [n + 1, Tongue.say(a.name)], [-0.8, 0.5, -0.3, 0.9][n % 4])
	var t := picture(a.items[0].small)
	var wide := minf(74.0, 49.0 * t.get_width() / t.get_height())
	p.photo((PART.x - wide) * 0.5, 23.5, t, wide, [1.1, -0.9, 0.7, -1.4][(n + 1) % 4])
	p.middle(83.0, Bits.typist(count(a.items), side), false, 3.5, 2.0, PART.x - 2.0)
	return p


## The list that lies in an open folder; every line leads to its piece. `from`: which of all is the first on this sheet.
static func contents(side: String, a: Dictionary, from: int, look: Callable, leaf: Callable, back: Callable) -> Page:
	var de := side == "de"
	var p := Page.new(SHEET, "de_form" if de else "ru_form", side)
	p.pitch = 3.3
	p.paper.holes = [55.0, 135.0]
	var all: Array = a.items
	var x := 15.0
	var n := 36
	if de: p.middle(18, "I n h a l t", true, 3.9, x)
	else: p.middle(18, "О П И С Ь", true, 4.2, x)
	p.middle(27, Bits.typist(Tongue.say(a.name), side), false, 3.3, x)
	p.middle(35, Bits.typist(count(all), side), false, 3.3, x)
	for i in mini(PLACES.size(), all.size() - from):
		var k := from + i
		p.choice(x, 50 + i * 12.5, "%d. %s" % [k + 1, Bits.typist(all[k].title, side)], "", look.bind(k), x + n * p.pitch + 0.1, 10.5, "." if de else ". ")
	p.note(x, 131, "Щёлкни по листу,\nчтобы взять в руки", 7.6, Mark.NAVY if de else Mark.VIOLET, -2.0)
	if all.size() > PLACES.size():
		var last := (all.size() - 1) / PLACES.size() + 1
		p.middle(152, "%s %d / %d" % [Bits.typist(Tongue.say("лист"), side), from / PLACES.size() + 1, last], false, 3.3, x)
		Bits.way(p, x, 161, "Листать дальше", "PgDn", leaf.bind(1), n)
		Bits.way(p, x, 170, "Листать назад", "PgUp", leaf.bind(-1), n)
	Bits.way(p, x, 181, "Закрыть папку", "Esc", back, n)
	Bits.chain(p.live())
	return p


# ---- one piece

## A picture pasted on a sheet with its words typed under it. What is known of it in full stands beside it when it is taken up.
static func piece(side: String, i: int, a: Dictionary, look: Callable) -> Page:
	var film: bool = a.kind == "film"
	var t := picture(a.small)
	var room := Vector2(WIDE - 8.0, 66.0)
	var rim := 2.0 * Strip.RIM if film else 0.0
	var inner := minf(room.x, (room.y - rim) * t.get_width() / t.get_height())
	var tall := inner * t.get_height() / t.get_width() + rim
	var l := Bits.broken(Bits.typist("%d. %s" % [i + 1, a.title] + (" (%s)" % Loupe.clock(a.long) if film and a.has("long") else ""), side), int((WIDE - 9.0) / 3.3))
	var p := Page.new(Vector2(WIDE, 4.0 + tall + 5.0 + l.size() * 5.2), "de_grey" if side == "de" else "ru_grey", side)
	p.paper.curl = 1.6
	p.paper.seed = 977 + i * 13
	p.pitch = 3.3
	p.dense(10.0)
	if film: p.put(Strip.new(t, inner), (WIDE - inner) * 0.5, 4)
	else: p.photo((WIDE - inner) * 0.5, 4, t, inner, 0.0)
	p.typed(4.5, 4.0 + tall + 6.2, "\n".join(l), false, 5.2)
	Bits.whole(p, a.title, look)
	return p


static func picture(f: String) -> Texture2D:
	var im := Image.load_from_file(f) if FileAccess.file_exists(f) else null
	if im == null:
		im = Image.create(160, 90, false, Image.FORMAT_RGB8)
		im.fill(Color(0.1, 0.1, 0.1))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


## A piece of film with its holes. It runs when it is taken into the hands: see Loupe.
class Strip extends Pieces.Glued:
	const RIM := 5.0

	func _init(first: Texture2D, wide: float) -> void:
		super(first, wide, 0.0)
		size.y += 2.0 * RIM * U
		custom_minimum_size = size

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
		var c := size * 0.5
		draw_colored_polygon(PackedVector2Array([c + Vector2(-42, -56), c + Vector2(62, 0), c + Vector2(-42, 56)]), Color(0.93, 0.89, 0.78, 0.85))
		draw_arc(c, 105.0, 0.0, TAU, 72, Color(0.93, 0.89, 0.78, 0.85), 9.0, true)
