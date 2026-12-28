class_name Optic extends ColorRect
## The glass before the eye: which one it is, how its plates stand and where the eye is
## behind it. The picture itself is made in shaders/optic.gdshader.

## Turn of the range plate for every hundred metres, degrees: measured on a tracing of the
## graticule of Tiger 131. A cam turns it, so the steps grow and shrink again.
const KWK := [0.0, 2.6, 5.4, 8.3, 11.4, 14.6, 17.9, 21.4, 25.0, 28.8, 32.6, 36.6, 40.7, 44.9, 49.1, 53.5, 57.9, 62.4, 67.0, 71.6,
	76.2, 80.9, 85.6, 90.3, 95.0, 99.7, 104.4, 109.2, 113.9, 118.7, 123.6, 128.5, 133.5, 138.6, 143.9, 149.3, 154.9, 160.7, 166.8, 173.2, 180.0]
const STRICH := TAU / 6400.0
## kind: half field, tangent of the half field the eye sees, radius of the beam in mm
const GLASS := {1: [12.0, 0.554, 3.0], 2: [9.0, 0.285, 2.5], 3: [4.25, 0.446, 2.5]}

var player: Player
var _m := ShaderMaterial.new()


func setup(p: Player) -> Optic:
	player = p
	name = "optic"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	show_behind_parent = true
	process_priority = 5
	_m.shader = load("res://shaders/optic.gdshader")
	_m.set_shader_parameter("plate_ring", load("res://ui/tzf9b.png"))
	material = _m
	visible = false
	return self


static func turn(metres: float) -> float:
	var i := clampf(metres / 100.0, 0.0, 39.999)
	return lerpf(KWK[int(i)], KWK[int(i) + 1], fposmod(i, 1.0))


func _process(_dt: float) -> void:
	var kind := player.glass()
	visible = kind > 0
	if kind == 0: return
	var cam := player.cam
	var g: Array = GLASS[kind]
	var h := get_viewport_rect().size
	var per := 0.5 / tan(deg_to_rad(cam.fov * 0.5))        # parts of the height for a tangent of 1
	var field := per * tan(deg_to_rad(g[0]))
	var strich := per * tan(STRICH)
	var lines := float(get_viewport().size.y)
	var wide := func(w: float, lo: float, hi: float) -> float: return 0.5 * maxf(1.7, minf(maxf(w * strich * lines, lo * lines / 1440.0), hi * lines / 1440.0))
	_m.set_shader_parameter("kind", kind)
	_m.set_shader_parameter("aspect", h.x / h.y)
	_m.set_shader_parameter("lines", lines)
	_m.set_shader_parameter("field", field)
	_m.set_shader_parameter("apart", field * 0.42 if kind == 3 else 0.0)
	_m.set_shader_parameter("strich", strich)
	var a := deg_to_rad(turn(player.hand))
	_m.set_shader_parameter("ring", Vector2(cos(a), sin(a)))
	_m.set_shader_parameter("plate", player.drop / STRICH if kind == 1 else 0.0)
	_m.set_shader_parameter("line", Vector2(wide.call(0.45, 1.9, 2.6), maxf(wide.call(0.58, 2.1, 2.9), 0.1 * strich * lines)))
	# he keeps a little back from the brow pad, more so when it hits him: then a sideways
	# throw of the head cuts a dark crescent out of one side and not the whole picture
	var e := player.head * 1000.0
	_m.set_shader_parameter("eye", e + Vector3(0, 0, 2.4 + 0.6 * Vector2(e.x, e.y).length()))
	_m.set_shader_parameter("pupil", Vector2(g[2], 1.5))
	_m.set_shader_parameter("tan_a", g[1])
	_m.set_shader_parameter("flash", player.flash * 0.9)
	_m.set_shader_parameter("dazzle", minf(1.0, player.flash * 1.4))
	var s := cam.global_basis.inverse() * player.battle.world.sun.global_basis.z
	var near := 1.0 - smoothstep(4.0, 24.0, rad_to_deg(acos(clampf(-s.z, -1.0, 1.0))))
	_m.set_shader_parameter("sun", Vector3(-s.x / s.z, -s.y / s.z, 0.0) / tan(deg_to_rad(g[0])) + Vector3(0, 0, 0.7 * near) if near > 0.0 else Vector3(0, 9, 0))
