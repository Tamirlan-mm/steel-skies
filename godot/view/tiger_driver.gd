class_name TigerDriver extends Node
## The feet and hands of the Tiger's driver. The Olvar gearbox changes by oil pressure: he sets the next gear
## on its disc and leaves the clutch alone; that he treads only to start off, to stop, and to go the other way.
## His right foot has the accelerator and the brake. While the steering gear is whole he turns the wheel
## (TigerView._hands), without it he pulls the brake lever of the side he wants to turn to.
## No sheet or photograph shows how far a pedal goes: the angles are by eye.

const CLUTCH := 20.0            ## degrees, trodden down
const BRAKE := 18.0
const GAS := 15.0
const FOOT := 120.0             ## degrees/s down,
const BITES := 42.0             ## and the clutch let in with care
const PULL := -24.0             ## a brake lever drawn back
const SHAFT := Vector3(0.5, 0.640, 2.440)
const SPRING := 2.590           ## z of the fixed end of the return springs, their other end is 5 cm over the shaft
const DISC := Vector3(0.2505, 1.2150, 2.300)
const LETTERS := [-0.026, 0.0, 0.034]      ## m the lever for ahead and astern slides: F, N, R
const NUMBER := 13.4            ## degrees from gear to gear on the disc; 8 stands 34 before the top

var view: TigerView
var tank: Tank
var at := {"clutch": 0.0, "brake": 0.0, "gas": 0.0, "l": 0.0, "r": 0.0, "way": 0.0, "disc": 0.0}
var grip := 1.0                 ## 0: his hands have left the steering wheel for the levers
var moves: Array[Projection] = []
var _told := {}


func setup(v: TigerView) -> TigerDriver:
	view = v
	tank = v.tank
	var still := Projection.IDENTITY
	var gone := Projection(Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4(0, 0, 0, 1))
	moves = [gone, gone, still, still, still, still, still, still, still, still]      # the first two: Loading
	return self


func _to(k: String, goal: float, rate: float, dt: float) -> void:
	at[k] = move_toward(at[k], goal, rate * dt)


func _process(dt: float) -> void:
	if not view.within or not tank.is_physics_processing(): return
	var on := tank.alive() and tank.vitals.staffed("driver")
	var works := tank.vitals.works
	var asks := tank.orders.throttle if on else 0.0
	var want := signi(roundi(asks * 10.0))
	var v := absf(tank.speed)
	var halts := on and want != 0 and tank.speed * asks < -0.3 * absf(asks)
	# out of gear and about to go, or in gear and about to stand
	var parts := on and tank.running and (want != 0 and (tank.gear == 0 or signi(tank.gear) != want) or tank.gear != 0 and v < 0.9 and (want == 0 or halts))
	_to("clutch", CLUTCH if parts else 0.0, FOOT if parts else BITES, dt)
	_to("brake", BRAKE * absf(asks) if halts else 0.0, FOOT, dt)
	_to("gas", GAS * clampf(tank.effort, 0.0, 1.0) if on and tank.running and not halts else 0.0, 80.0, dt)
	var by_levers := on and not works.wheel_ok
	grip = move_toward(grip, 0.0 if by_levers else 1.0, dt * 2.5)
	_to("l", PULL * clampf(tank.wheel, 0.0, 1.0) if by_levers else 0.0, 110.0, dt)
	_to("r", PULL * clampf(-tank.wheel, 0.0, 1.0) if by_levers else 0.0, 110.0, dt)
	if on:
		var way := want if want != 0 and v < 1.0 else signi(tank.gear)
		_to("way", LETTERS[1 - way], 0.16, dt)
		var g := tank.orders.gear if tank.orders.gear > 0 else absi(tank.gear)
		if g > 0: _to("disc", -34.0 + NUMBER * (8 - g), 95.0, dt)
	if at == _told: return
	_told = at.duplicate()
	_tell()


static func _about(p: Vector3, axis: Vector3, degrees: float) -> Transform3D:
	var b := Basis(axis, deg_to_rad(degrees))
	return Transform3D(b, p - b * p)


func _tell() -> void:
	for q: Array in [[2, "clutch"], [3, "brake"], [4, "gas"]]: moves[q[0]] = Projection(_about(SHAFT, Vector3.RIGHT, at[q[1]]))
	for q: Array in [[6, "clutch"], [7, "brake"]]:
		var eye := Vector3(0, 0.690, 2.470)
		var gone := _about(SHAFT, Vector3.RIGHT, at[q[1]]) * eye - eye
		var share := gone.z / (SPRING - eye.z)                    # pressed together from that end
		moves[q[0]] = Projection(Transform3D(Basis(Vector3.RIGHT, Vector3.UP, Vector3(0, 0, 1.0 - share)), Vector3(0, 0, SPRING * share)))
	moves[8] = Projection(Transform3D(Basis.IDENTITY, Vector3(0, at.way, 0)))
	moves[9] = Projection(_about(DISC, Vector3(1, 0.10, -0.06).normalized(), at.disc))
	(view.parts.front_in.material_override as ShaderMaterial).set_shader_parameter("lid_move", moves)
	for k: String in ["l", "r"]:
		var h: Array = view.meta.parts["lever_" + k].hinge
		(view.parts["lever_" + k] as Node3D).transform = _about(Spec.v3(h[0]), Spec.v3(h[1]).normalized(), at[k])
