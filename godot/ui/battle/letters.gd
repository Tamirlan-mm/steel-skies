class_name Letters
## How anything is written over the battle: one light face, no plates behind it, only a soft dark
## edge that keeps it readable before a bright sky as well as inside a dark turret.

const INK := Color(0.97, 0.955, 0.90)
const DIM := Color(0.97, 0.955, 0.90, 0.72)
const NAME := Color(0.89, 0.85, 0.73)       ## who speaks
const WARM := Color(0.95, 0.75, 0.40)
const BAD := Color(1.0, 0.53, 0.42)
const WGHT := 2003265652                    ## "wght", as the text server wants it

static var _faces := {}
static var _soft: Texture2D


static func face(bold := false) -> Font:
	if not _faces.has(bold):
		var f := FontVariation.new()
		f.base_font = load("res://ui/battle/Jost.ttf")
		f.variation_opentype = {WGHT: 600 if bold else 400}
		_faces[bold] = f
	return _faces[bold]


static func width(s: String, px: float, bold := false) -> float:
	s = Tongue.say(s)
	return face(bold).get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, int(px)).x


## `mid` 0: from here to the right, 1: about this point, 2: up to it.
static func put(on: CanvasItem, at: Vector2, s: String, px: float, col := INK, bold := false, mid := 0) -> float:
	s = Tongue.say(s)
	var n := int(px)
	var f := face(bold)
	var w := width(s, px, bold)
	if col.a <= 0.003: return w
	var p := (at - Vector2(w * 0.5 * mid, 0)).round()
	var low := Vector2(0, px * 0.05)
	on.draw_string_outline(f, p + low, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, int(maxf(3.0, px * 0.42)), Color(0, 0, 0, 0.07 * col.a))
	on.draw_string_outline(f, p + low, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, int(maxf(2.0, px * 0.26)), Color(0, 0, 0, 0.12 * col.a))
	on.draw_string_outline(f, p + low, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, int(maxf(1.0, px * 0.12)), Color(0, 0, 0, 0.26 * col.a))
	on.draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, col)
	return w


## Cut into rows no wider than this, at the blanks, and as even as they get: no word alone in the last.
static func rows(s: String, px: float, wide: float, bold := false) -> PackedStringArray:
	s = Tongue.say(s)
	var best := _cut(s, px, wide, bold)
	if best.size() < 2: return best
	for i in range(1, 12):
		var next := _cut(s, px, wide * (1.0 - i * 0.045), bold)
		if next.size() > best.size(): break
		best = next
	return best


static func _cut(s: String, px: float, wide: float, bold := false) -> PackedStringArray:
	var out: PackedStringArray = []
	var row := ""
	for w: String in s.split(" ", false):
		var more := w if row == "" else row + " " + w
		if row != "" and width(more, px, bold) > wide:
			out.append(row)
			row = w
		else: row = more
	if row != "": out.append(row)
	return out


## 0..1: there is white paper behind the words, not the land: the breath is heavier then.
static var paper := 0.0


## A dark breath behind words, without an edge.
static func shade(on: CanvasItem, mid: Vector2, half: Vector2, k: float) -> void:
	if _soft == null:
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.3, 0.65, 1.0])
		g.colors = PackedColorArray([Color(0, 0, 0, 1), Color(0, 0, 0, 0.72), Color(0, 0, 0, 0.22), Color(0, 0, 0, 0)])
		g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CUBIC
		var t := GradientTexture2D.new()
		t.gradient = g
		t.width = 128
		t.height = 128
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		_soft = t
	on.draw_texture_rect(_soft, Rect2(mid - half, half * 2.0), false, Color(1, 1, 1, lerpf(k, minf(0.85, k * 2.0), paper)))
