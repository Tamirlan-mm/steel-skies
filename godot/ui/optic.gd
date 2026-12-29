class_name Optic extends ColorRect
## The glass before the eye: which one it is, how its plates stand and where the eye is
## behind it. The picture itself is made in shaders/optic.gdshader.

## Turn of the range plate for every hundred metres, degrees: measured on a tracing of the
## graticule of Tiger 131. A cam turns it, so the steps grow and shrink again.
const KWK := [0.0, 2.6, 5.4, 8.3, 11.4, 14.6, 17.9, 21.4, 25.0, 28.8, 32.6, 36.6, 40.7, 44.9, 49.1, 53.5, 57.9, 62.4, 67.0, 71.6,
	76.2, 80.9, 85.6, 90.3, 95.0, 99.7, 104.4, 109.2, 113.9, 118.7, 123.6, 128.5, 133.5, 138.6, 143.9, 149.3, 154.9, 160.7, 166.8, 173.2, 180.0]
## The same for the machine gun, from 100 m to 1200: behind the last mark of the gun the cam begins anew.
const MG := [216.3, 222.2, 228.5, 235.7, 243.8, 253.1, 263.6, 275.5, 288.8, 303.4, 319.2, 336.1]
const LEVER := 200.0            ## degrees a second the ring goes round when he swings the lever over
const STRICH := TAU / 6400.0
const WHEEL := 25.0             ## thousandths a second the plate of the TSh-16 goes under his hand
## kind: half field, tangent of the half field the eye sees, radius of the beam in mm
const GLASS := {1: [12.0, 0.554, 3.0], 2: [9.0, 0.285, 2.5], 3: [4.25, 0.446, 2.5], 4: [8.0, 0.562, 2.75], 5: [12.5, 0.255, 2.3]}

var player: Player
const FRONT := {1: 7.5, 2: 5.0, 3: 15.0, 4: 11.0, 5: 2.65}      ## half opening of the front glass, mm

var _m := ShaderMaterial.new()
var _sun := 0.0             ## how much of the sun gets to the outer glass past trees and hills
var _free := 0.0
var _look_t := 0.0
var _burn := 0.0            ## the flash of his gun still in the glass
var _tired := 0.0           ## and in his eye
var _ring := -1.0           ## where the ring stands, degrees
var _drop := 0.0


func setup(p: Player) -> Optic:
	player = p
	name = "optic"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	show_behind_parent = true
	process_priority = 5
	_m.shader = load("res://shaders/optic.gdshader")
	_m.set_shader_parameter("plate_ring", load("res://ui/tzf9b.png"))
	_m.set_shader_parameter("scales", load("res://ui/tsh16.png"))
	material = _m
	visible = false
	return self


static func turn(metres: float) -> float:
	var i := clampf(metres / 100.0, 0.0, 39.999)
	return lerpf(KWK[int(i)], KWK[int(i) + 1], fposmod(i, 1.0))


static func turn_mg(metres: float) -> float:
	var i := clampf(metres / 100.0 - 1.0, 0.0, 10.999)
	return lerpf(MG[int(i)], MG[int(i) + 1], fposmod(i, 1.0))


func _process(dt: float) -> void:
	_burn *= exp(-dt / 0.045)
	_tired *= exp(-dt / 0.45)
	if player.flash > 0.0:
		_burn = maxf(_burn, player.flash)
		_tired = maxf(_tired, player.flash)
		player.flash = 0.0
	var kind := player.glass() if not player.away else 0
	visible = kind > 0
	if kind == 0: return
	_m.set_shader_parameter("crack_seed", player.tank.vitals.fittings.luck)
	_m.set_shader_parameter("cracked", float(player.tank.vitals.fittings.how("sight")) if player.sight and kind in [1, 4] else 0.0)
	var cam := player.cam
	var g: Array = GLASS[kind]
	var h := get_viewport_rect().size
	var more := Player.MARGIN if player.sight else 1.0
	var per := 0.5 * more / tan(deg_to_rad(cam.fov * 0.5))        # parts of the height for a tangent of 1
	_m.set_shader_parameter("more", more)
	_m.set_shader_parameter("slip", player.slip)
	var field := per * tan(deg_to_rad(g[0]))
	var mil: float = player.view.MIL
	var strich := per * tan(mil)
	_m.set_shader_parameter("gaze", per * player.gaze)
	var lines := float(get_viewport().size.y)
	var wide := func(w: float, lo: float, hi: float) -> float: return 0.5 * maxf(1.7, minf(maxf(w * strich * lines, lo * lines / 1440.0), hi * lines / 1440.0))
	_m.set_shader_parameter("kind", kind)
	_m.set_shader_parameter("aspect", h.x / h.y)
	_m.set_shader_parameter("lines", lines)
	_m.set_shader_parameter("field", field)
	_m.set_shader_parameter("apart", field * 0.42 if kind == 3 else 0.0)
	_m.set_shader_parameter("strich", strich)
	var to_ring := turn_mg(player.mg_hand) if player.on_mg else turn(player.hand)
	if _ring < 0.0:
		_ring = to_ring
		_drop = player.drop
	var old := _drop
	# the plates move together, however far the ring has to go
	var still := absf(to_ring - _ring)
	_ring = move_toward(_ring, to_ring, LEVER * dt)
	_drop = lerpf(player.drop, _drop, absf(to_ring - _ring) / still if still > 0.01 else 0.0)
	if kind == 4: _drop = move_toward(old, player.drop, WHEEL * mil * dt) if old > -1.0 else player.drop
	var a := deg_to_rad(_ring)
	_m.set_shader_parameter("ring", Vector2(cos(a), sin(a)))
	_m.set_shader_parameter("plate", _drop / STRICH if kind == 1 else (_drop - player.view.DIP) / mil if kind == 4 else 0.0)
	_m.set_shader_parameter("line", Vector2(wide.call(0.45, 1.9, 2.6), maxf(wide.call(0.58, 2.1, 2.9), 0.1 * strich * lines)))
	# he keeps a little back from the brow pad, more so when it hits him: then a sideways
	# throw of the head cuts a dark crescent out of one side and not the whole picture
	var e := player.head * 1000.0
	# the field glasses are no part of the tank: he holds their cups to his own brows, and they go where his head goes
	if kind == 3: e = (e * 0.05).limit_length(0.4)
	_m.set_shader_parameter("eye", e + Vector3(0, 0, 2.4 + 0.6 * Vector2(e.x, e.y).length()))
	_m.set_shader_parameter("pupil", Vector2(g[2], 1.5))
	_m.set_shader_parameter("tan_a", g[1])
	var half := tan(deg_to_rad(g[0]))
	var q := cam.global_basis.inverse() * (player.tank.muzzle() - cam.global_position)
	var at := Vector2(q.x, q.y) / maxf(-q.z, 0.5) / half
	at.y += player.gaze / half
	at = at.limit_length(2.2)
	_m.set_shader_parameter("blaze", Vector3(at.x, at.y, _burn if _burn > 0.004 else 0.0))
	_m.set_shader_parameter("tired", _tired if _tired > 0.004 else 0.0)
	# the sights look out through a deep hole in the armour, which keeps a sun from their glass
	# that stands more than some 24 degrees off; the field glasses have only their own tubes
	var to := player.battle.world.sun.global_basis.z
	var s := cam.global_basis.inverse() * to
	var deg := rad_to_deg(acos(clampf(-s.z, -1.0, 1.0)))
	var near := 1.0 - (smoothstep(26.0, 48.0, deg) if kind == 3 else smoothstep(18.0, 25.0, deg))
	_look_t -= dt
	if near > 0.0 and _look_t <= 0.0:
		_look_t = 0.08
		_free = 1.0 if player.battle.sees(cam.global_position + to * 0.6, cam.global_position + to * 400.0) else 0.0
	_sun = move_toward(_sun, _free, dt * 7.0)
	_m.set_shader_parameter("sun", Vector3(-s.x / s.z / half, (-s.y / s.z + player.gaze) / half, near * _sun) if near > 0.0 else Vector3(0, 9, 0))
	# the muzzle of his own gun, five metres off, in a glass focused far away: every point of it
	# spreads as wide as the front glass is
	if player.sight:
		var px := lines * 0.5 / tan(deg_to_rad(cam.fov * 0.5))
		player.focus(float(FRONT[kind]) / 1000.0 / 5.0 * px)
