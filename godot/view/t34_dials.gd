class_name T34Dials extends Node
## The T-34-85 at work inside: the needles of the driver's panel and its clock, the levers and
## pedals under his feet and hands, the wheels of the gunner, the side level, the breech, the
## slide that tells the recoil and the bow gun in its ball. It reads the tank and turns parts
## of the model about the hinges the workshop gave them (tools/t34/spec/inside.md).

## value -> degrees clockwise for the reader; a needle is modelled where its scale begins
const SCALE := {
	"needle_oiltemp": [[0, -70], [20, -46.7], [60, 0], [100, 46.7], [120, 70]], "needle_water": [[0, -70], [20, -46.7], [60, 0], [100, 46.7], [120, 70]],
	"needle_oil": [[0, -66], [5, -22], [10, 22], [15, 66]],
	"needle_revs": [[0, -125], [600, -62.5], [1700, 52.1], [1800, 62.5], [2400, 125]], "needle_speed": [[0, -125], [10, -83.3], [30, 0], [55, 104.2], [60, 125]],
	"needle_amp": [[-20, -48], [0, -24], [20, 0], [60, 48]], "needle_volt": [[0, -48], [12, -9.6], [24, 28.8], [30, 48]],
	"needle_air": [[0, -135], [250, 135]],
}
const REST := {"needle_amp": 0.0}      ## the one that is not modelled at the start of its scale
const SWING := {"needle_revs": [2.0, 0.55], "needle_speed": [1.6, 0.6], "needle_oil": [1.9, 0.5], "needle_oiltemp": [0.25, 1.0], "needle_water": [0.25, 1.0],
	"needle_amp": [2.6, 0.7], "needle_volt": [2.6, 0.7], "needle_air": [1.5, 0.9]}
## where the knob of the gear lever stands: back (+) or ahead, to the right (+) or left. The manual,
## part 2, p. 210: first back, second left and back, third left and ahead, fourth right and back,
## fifth right and ahead, reverse ahead
const GATE := {0: Vector2(0, 0), 1: Vector2(1, 0), 2: Vector2(1, -1), 3: Vector2(-1, -1), 4: Vector2(1, 1), 5: Vector2(-1, 1), -1: Vector2(-1, 0)}
const AIR_KEPT := 150.0       ## kg/cm² in the bottles: what the manual has them filled to
const STARTS := 15.0 + 40.0 / 60.0     ## the clock at the start: the sun of this map stands at that
const GAUGE := 0.240          ## m of recoil where the slide stands at rest
const OPEN := 0.130           ## m the wedge goes down

var view: T34View
var tank: Tank
var shown := {}               ## needle -> degrees on its scale
var speeds := {}
var at := {}                  ## how far each lever, pedal and slide has got
var clock := STARTS           ## hours
var slide := 0.0              ## m the slide has been pushed back
var laid := Vector2.ZERO      ## the bow gun, radians: up, left
var _idle := 0.0
var _t := 0.0


func setup(v: T34View) -> T34Dials:
	view = v
	tank = v.tank
	process_priority = 4
	for k: String in SCALE:
		shown[k] = Dials.angle(SCALE[k], told(k))
		speeds[k] = 0.0
	return self


func _live() -> bool:
	return tank.is_physics_processing()


func told(k: String) -> float:
	var on := _live()
	if tank.vitals.fittings.how("board" if k in ["needle_oiltemp", "needle_water", "needle_oil"] else "board_side") > 0: return 0.0
	var fed := on and tank.running and tank.revs > 900.0      # the dynamo keeps up from there
	match k:
		"needle_revs": return tank.revs if on else 0.0
		"needle_speed": return absf(tank.speed) * 3.6 if on else 0.0
		"needle_water": return tank.gauges.water if on else Gauges.AIR
		"needle_oiltemp": return tank.gauges.oil_heat if on else Gauges.AIR
		"needle_oil": return tank.gauges.oil if on else 0.0
		"needle_volt": return 27.5 if fed else 24.0           # these two by eye: a 24 V net with a charging dynamo
		"needle_amp": return 12.0 if fed else -6.0
		"needle_air": return AIR_KEPT
	return 0.0


## Turns a part about its own hinge; `side`: about a second axis through the same place.
func turn(k: String, deg: float, side := 0.0, across := Vector3.BACK) -> void:
	if not view.parts.has(k): return
	var h: Array = view.meta.parts[k].hinge
	var p := Spec.v3(h[0])
	var b := Basis(Spec.v3(h[1]).normalized(), deg_to_rad(deg))
	if side != 0.0: b = Basis(across, deg_to_rad(side)) * b
	(view.parts[k] as Node3D).transform = Transform3D(b, p - b * p)


func _to(k: String, goal: float, rate: float, dt: float) -> float:
	at[k] = move_toward(at.get(k, 0.0), goal, rate * dt)
	return at[k]


func _process(dt: float) -> void:
	_t += dt
	clock += dt / 3600.0
	_bow(dt)
	if view.inner.is_empty() or not (view.inner[0] as Node3D).visible: return
	_needles(dt)
	_driver(dt)
	_turret(dt)


func _needles(dt: float) -> void:
	var turns := tank.revs / 60.0 if _live() else 0.0
	for k: String in SCALE:
		var goal := Dials.angle(SCALE[k], told(k))
		var w: float = TAU * SWING[k][0]
		var left := minf(dt, 0.25)
		while left > 0.0:                 # in steps short enough for the stiffest of them
			var h := minf(left, 0.01)
			left -= h
			speeds[k] += (w * w * (goal - shown[k]) - 2.0 * SWING[k][1] * w * speeds[k]) * h
			shown[k] += speeds[k] * h
		if shown[k] < SCALE[k][0][1]:
			shown[k] = float(SCALE[k][0][1])
			speeds[k] = maxf(0.0, speeds[k])
		var shiver := 0.4 * sin(_t * TAU * minf(turns, 23.0) + k.length()) * clampf(1.6 - turns / 30.0, 0.35, 1.0) if turns > 1.0 else 0.0
		turn(k, shown[k] + shiver - Dials.angle(SCALE[k], REST.get(k, float(SCALE[k][0][0]))))
	turn("clock_h", fposmod(clock, 12.0) * 30.0)
	turn("clock_m", fposmod(clock, 1.0) * 360.0)


## His feet and hands. A turn is made with the lever of its own side, and both hold the tank on a slope.
func _driver(dt: float) -> void:
	var on := _live() and tank.alive() and tank.vitals.staffed("driver")
	var o := tank.orders
	var shifts := on and tank._shift > 0.0
	var halts := on and o.throttle * tank.speed < -0.3
	turn("lever_l", _to("l", 38.0 * clampf(tank.wheel, 0.0, 1.0) if on else 0.0, 160.0, dt))
	turn("lever_r", _to("r", 38.0 * clampf(-tank.wheel, 0.0, 1.0) if on else 0.0, 160.0, dt))
	turn("pedal_clutch", _to("clutch", 28.0 if shifts else 0.0, 130.0, dt))
	turn("pedal_gas", _to("gas", 22.0 * (tank.effort if on and tank.running and not shifts and not halts else 0.0), 90.0, dt))
	turn("pedal_brake", _to("brake", 28.0 * absf(o.throttle) if halts else 0.0, 130.0, dt))
	var g: Vector2 = GATE.get(clampi(tank._next_gear if shifts else tank.gear, -1, 5), Vector2.ZERO) if _live() else Vector2.ZERO
	# the knob goes through the middle of the gate: first out of the old gear, then across, then in
	var across := absf(at.get("side", 0.0) - 9.0 * g.y) > 0.5
	var along := _to("along", 0.0 if across else 14.0 * g.x, 75.0, dt)
	if absf(along) < 1.0 or not across: _to("side", 9.0 * g.y, 60.0, dt)
	turn("gear_lever", along, at.get("side", 0.0))


func _turret(dt: float) -> void:
	var up: float = -view.frames.gun.rotation.x
	var round_: float = view.frames.turret.rotation.y
	turn("elev_wheel", fmod(rad_to_deg(up) * 300.0, 360.0))           # some 1.2 degrees a turn, by eye
	if _live() and tank.running: _idle = round_                       # the motor does it
	turn("traverse_wheel", fmod(rad_to_deg(wrapf(round_ - _idle, -PI, PI)) * 300.0, 360.0))
	# the side level is set to nought: its bubble tells where the bore lies to the horizon
	var over := rad_to_deg(asin(clampf(view.frames.gun.global_basis.z.y, -1.0, 1.0)))
	var b: float = lerpf(at.get("bubble", 0.0), clampf(over, -1.0, 1.0) * 0.012, 1.0 - exp(-dt * 5.0))
	at.bubble = b
	(view.parts.level_bubble as Node3D).position.z = b
	# the wedge drops as the gun runs out, stays down for the loader and shuts behind the round
	var age: float = view.shot_age
	var down := 1.0 - tank.loader.wedge if tank.loader != null else 0.0
	(view.parts.breech_wedge as Node3D).position.y = -OPEN * smoothstep(0.0, 1.0, down)
	if age < TigerView.BACK * 1.2: slide = maxf(slide, -view.frames.recoil.position.z - GAUGE)
	elif slide > 0.0 and tank.chambered(): slide = maxf(0.0, slide - 0.4 * dt)
	(view.parts.recoil_pointer as Node3D).position.z = -slide


## The ball turns to what its man shoots at and stays where he left it. Seen from outside too.
func _bow(dt: float) -> void:
	if not _live() or not tank.visible: return
	if tank.orders.bow:
		var d := tank.bow_dir(tank.orders.bow_aim)
		if d != Vector3.ZERO:
			var q := tank.global_basis.inverse() * d
			var goal := Vector2(atan2(q.y, Vector2(q.x, q.z).length()), atan2(q.x, q.z))
			laid = laid.lerp(goal, 1.0 - exp(-dt * 9.0))
	for k: String in ["hull_mg", "mg_bow", "mag_bow"]: turn(k, rad_to_deg(laid.x), rad_to_deg(laid.y), Vector3.UP)
