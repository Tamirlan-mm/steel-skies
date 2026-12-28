class_name Trail extends SubViewport
## What the battle does to the ground, kept for good: red = pressed by tracks,
## green = burnt and thrown up by shells. A picture of the whole map, 25 cm a point,
## that only ever gets drawn on.

const SIDE := 4096
const PER_M := 4.0
var _pen: Pen


class Pen extends Node2D:
	var strokes: Array = []
	var spots: Array = []
	var soft: Texture2D
	func _draw() -> void:
		for s: Array in strokes:
			# two triangles by hand: a tank that hardly moves leaves a sliver no polygon can be made of
			var c := PackedColorArray([s[1], s[1], s[1]])
			draw_primitive(PackedVector2Array([s[0][0], s[0][1], s[0][2]]), c, PackedVector2Array())
			draw_primitive(PackedVector2Array([s[0][0], s[0][2], s[0][3]]), c, PackedVector2Array())
		for s: Array in spots: draw_texture_rect(soft, Rect2(s[0] - Vector2.ONE * s[1], Vector2.ONE * s[1] * 2.0), false, s[2])
		strokes.clear()
		spots.clear()


func _init() -> void:
	size = Vector2i(SIDE, SIDE)
	disable_3d = true
	transparent_bg = false
	render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	render_target_update_mode = SubViewport.UPDATE_ONCE
	var clear := ColorRect.new()
	clear.color = Color.BLACK
	clear.size = Vector2(SIDE, SIDE)
	add_child(clear)
	clear.draw.connect(func() -> void: _drop.call_deferred(clear), CONNECT_ONE_SHOT)
	_pen = Pen.new()
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_MIX
	_pen.material = add
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.set_color(0, Color(1, 1, 1, 1))
	g.gradient.set_color(1, Color(1, 1, 1, 0))
	g.gradient.add_point(0.45, Color(1, 1, 1, 0.8))
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.width = 64
	g.height = 64
	_pen.soft = g
	add_child(_pen)


func _drop(c: ColorRect) -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	c.visible = false


static func _px(p: Vector3) -> Vector2:
	return Vector2(p.x + 512.0, p.z + 512.0) * PER_M


## A stretch of one track, from `a` to `b`, `wide` metres.
func press(a: Vector3, b: Vector3, side: Vector3, wide: float) -> void:
	var w := Vector2(side.x, side.z).normalized() * wide * 0.5 * PER_M
	var p := _px(a)
	var q := _px(b)
	if p.distance_to(q) < 0.4: return
	_pen.strokes.append([PackedVector2Array([p - w, p + w, q + w, q - w]), Color(1, 0, 0, 0.55)])
	_touch()


func burn(at: Vector3, r: float, much := 0.9) -> void:
	_pen.spots.append([_px(at), r * PER_M, Color(0.0, 1.0, 0.0, much)])
	_touch()


func _touch() -> void:
	_pen.queue_redraw()
	render_target_update_mode = SubViewport.UPDATE_ONCE
