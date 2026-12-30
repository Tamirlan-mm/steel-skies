class_name Stars extends Mark
## The stars of a day of the campaign as an office of 1944 puts them on paper: a rubber stamp of a plain five-pointed star,
## red in a Soviet paper, blue-black in a German one. What was not earned is there as an outline only.

const INK := {"de": Mark.NAVY, "ru": Color(0.66, 0.09, 0.08)}
const STEP := 1.16                 ## from star to star, in heights of one

var many := 0
var most := 5
var tall := 60.0                   ## units
var whose := "de"
var rise := 0.0


func _init(n: int, side: String, mm := 6.0, all := Switch.MOST) -> void:
	super()
	many = n
	most = all
	whose = side
	tall = mm * U
	rise = tall * 0.86
	material = paint("ribbon")
	size = wants()
	custom_minimum_size = size


func wants() -> Vector2: return Vector2(tall * (STEP * (most - 1) + 1.0), tall)


func says() -> String: return "%d из %d" % [many, most]


func _draw() -> void:
	for i in most: star(self, Vector2(tall * (0.5 + STEP * i), tall * 0.5), tall * 0.5, INK[whose], i < many)


## One of them, upright and regular: its points lie on a circle, and its sides run on from one point to the next but one.
static func star(on: CanvasItem, mid: Vector2, r: float, c: Color, full: bool) -> void:
	var p := PackedVector2Array()
	for i in 10: p.append(mid + Vector2.UP.rotated(i * PI / 5.0) * r * (1.0 if i % 2 == 0 else 0.381966))
	if full: on.draw_colored_polygon(p, c)
	p.append(p[0])
	on.draw_polyline(p, Color(c, c.a * (1.0 if full else 0.75)), maxf(1.0, r * (0.05 if full else 0.09)), true)


## How often he may take another tank, each with what it is worth under it. A ring of red pencil is round the one that holds.
class Allowed extends Pieces.Among:
	const WORDS := ["ни разу", "1 раз", "2 раза", "3 раза", "без счёта"]
	const GAP := 5.2               ## mm
	const HIGH := 3.7              ## mm, a star

	var _side := "de"

	func _init(now: int, side: String, pitch: float) -> void:
		var list := PackedStringArray()
		for w: String in WORDS: list.append(Bits.typist(w, side))
		super(list, now)
		_side = side
		material = paint("ribbon")
		var x := 0.0
		for w: String in list:
			var t := Pieces.Typed.new(w, side, pitch)
			t.position.x = x
			add_child(t)
			rise = t.rise
			_spots.append(Rect2(x, rise - t.big() * 0.52, t.wants().x, t.big() * 0.60))
			x += t.wants().x + GAP * U
		size = Vector2(x - GAP * U, rise + (4.2 + HIGH) * U)
		custom_minimum_size = size
		_round(true)

	func wants() -> Vector2: return size

	func says() -> String: return "%s: %d" % [words[index], Switch.STARS[index]]

	func _draw() -> void:
		var d := HIGH * U
		for i in _spots.size():
			var n: int = Switch.STARS[i]
			var x := _spots[i].get_center().x - (n - 1) * 0.5 * d * STEP
			for k in n: Stars.star(self, Vector2(x + k * d * STEP, rise + 4.0 * U + d * 0.5), d * 0.5, INK[_side], true)


## The slip that lies beside the order: he decides it before the fight.
static func slip(side: String, menu: Menu) -> Page:
	var p := Page.new(Vector2(138, 41), "de_grey" if side == "de" else "ru_grey", side)
	p.pitch = CampaignPages.PITCH * 1.03
	p.typed(8, 9.5, Bits.typist("Сколько раз можно сменить танк:", side), true)
	var m := Allowed.new(menu.changes, side, p.pitch)
	m.changed.connect(func(i: int) -> void: menu.put("changes", i))
	p.put(m, 8.5, 20)
	p.typed(8, 34.5, Bits.typist("Звёзды – за победу. В бою меняешь: U", side))
	return p
