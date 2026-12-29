class_name Onlooker extends Node3D
## Our tank is lost: he stands outside and looks at it from round about, mouse and wheel.

const HAND := 0.0024

var cam := Camera3D.new()
var tank: Tank
var yaw := 0.0
var pitch := 0.24
var far := 13.0
var sens := 1.0
var _at := Vector3.ZERO
var _r := 5.0


func setup(t: Tank, from: Vector3) -> Onlooker:
	tank = t
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)
	cam.fov = 50.0
	cam.near = 0.05
	cam.far = 7000.0
	# from the side the light falls on, but not across the way he was looking
	var d := from if from.length() > 0.5 else t.global_basis.z
	yaw = atan2(d.x, d.z) + 0.6
	_place(1.0)
	return self


func input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw = wrapf(yaw - e.relative.x * HAND * sens, -PI, PI)
		pitch = clampf(pitch + e.relative.y * HAND * sens, -0.1, 1.35)
	elif e is InputEventMouseButton and e.is_pressed():
		if e.button_index == MOUSE_BUTTON_WHEEL_UP: far = maxf(5.5, far / 1.15)
		if e.button_index == MOUSE_BUTTON_WHEEL_DOWN: far = minf(60.0, far * 1.15)


func _process(dt: float) -> void:
	if not get_tree().paused: _place(1.0 - exp(-dt * 3.0))
	else: _place(0.0)


func _place(k: float) -> void:
	_at = _at.lerp(tank.global_position + Vector3.UP * 1.5, 1.0 if _at == Vector3.ZERO else k)
	_r = lerpf(_r, far, k)
	var p := _at + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * _r
	p.y = maxf(p.y, tank.ground.height(p.x, p.z) + 0.35)
	cam.global_transform = Transform3D(Basis.looking_at(_at - p, Vector3.UP), p)
