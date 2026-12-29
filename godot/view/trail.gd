class_name Trail extends SubViewport
## What the battle does to the ground, kept for good: red = pressed by tracks,
## green = burnt and thrown up by shells. The picture shows a square kilometre at 25 cm a
## point and goes along with the eye; every mark ever made is kept and drawn again where it looks.

const SIDE := 4096
const HALF := 512.0          ## m each way from its middle
const PER_M := 4.0
var mid := Vector2.ZERO
var limit := 0.0             ## how far the middle may go: the map's edge is the picture's edge
var _pen: Pen


class Pen extends Node2D:
	var ink := PackedVector2Array()      ## corners of the strokes, four each, in metres of the map
	var strong := PackedColorArray()
	var spots: Array = []                ## [middle, radius, colour, how many strokes were there before it]
	var drawn := 0                       ## strokes in the picture already
	var dabbed := 0
	var wipe := true
	var soft: Texture2D
	var shift := Transform2D()

	func _draw() -> void:
		if wipe:
			draw_rect(Rect2(0, 0, SIDE, SIDE), Color.BLACK)
			drawn = 0
			dabbed = 0
			wipe = false
		draw_set_transform_matrix(shift)
		while dabbed < spots.size():
			var s: Array = spots[dabbed]
			_strokes(s[3])
			draw_texture_rect(soft, Rect2(s[0] - Vector2.ONE * s[1], Vector2.ONE * s[1] * 2.0), false, s[2])
			dabbed += 1
		_strokes(ink.size() / 4)

	func _strokes(to: int) -> void:
		if to <= drawn: return
		var ix := PackedInt32Array()
		ix.resize((to - drawn) * 6)
		for i in to - drawn:
			for k in 6: ix[i * 6 + k] = i * 4 + [0, 1, 2, 0, 2, 3][k]
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), ix, ink.slice(drawn * 4, to * 4), strong.slice(drawn * 4, to * 4))
		drawn = to


func _init() -> void:
	size = Vector2i(SIDE, SIDE)
	disable_3d = true
	transparent_bg = false
	render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
	render_target_update_mode = SubViewport.UPDATE_ONCE
	_pen = Pen.new()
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
	_look_at(Vector2.ZERO)


func _look_at(to: Vector2) -> void:
	mid = to
	_pen.shift = Transform2D(0.0, Vector2.ONE * PER_M, 0.0, (Vector2.ONE * HALF - mid) * PER_M)
	_pen.wipe = true
	RenderingServer.global_shader_parameter_set("land_window", Vector4(mid.x, mid.y, HALF, 0.5 / HALF))
	_touch()


## Goes along with the eye, in strides, so that it is seldom drawn anew.
func follow(eye: Vector3) -> void:
	var to := Vector2(clampf(eye.x, -limit, limit), clampf(eye.z, -limit, limit))
	if maxf(absf(to.x - mid.x), absf(to.y - mid.y)) > 230.0: _look_at(to.snappedf(64.0).clamp(-Vector2.ONE * limit, Vector2.ONE * limit))


## A stretch of one track, from `a` to `b`, `wide` metres.
func press(a: Vector3, b: Vector3, side: Vector3, wide: float) -> void:
	var w := Vector2(side.x, side.z).normalized() * wide * 0.5
	var p := Vector2(a.x, a.z)
	var q := Vector2(b.x, b.z)
	if p.distance_to(q) < 0.1: return
	_pen.ink.append_array([p - w, p + w, q + w, q - w])
	for i in 4: _pen.strong.append(Color(1, 0, 0, 0.55))
	_touch()


func burn(at: Vector3, r: float, much := 0.9) -> void:
	_pen.spots.append([Vector2(at.x, at.z), r, Color(0.0, 1.0, 0.0, much), _pen.ink.size() / 4])
	_touch()


func _touch() -> void:
	_pen.queue_redraw()
	render_target_update_mode = SubViewport.UPDATE_ONCE
