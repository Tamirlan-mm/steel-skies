class_name Player extends Node3D
## The person: the eye, the hands and the range. It writes the tank's `Orders` and says
## what the screen has to show; it never touches the tank itself.

enum Seat { OUTSIDE, COMMANDER, GUNNER, DRIVER }
const SIGHT := Vector3(0.44, 0.068, 1.15)        ## the TZF 9b's window in the mantlet, gun frame
const EYES := {Seat.COMMANDER: Vector3(0.545, 1.52, -0.42), Seat.GUNNER: Vector3(0.52, 0.54, 0.218), Seat.DRIVER: Vector3(0.505, 1.577, 2.251)}
const STEP := 50.0
const NEAR := 100.0
const FAR := 2500.0

var tank: Tank
var view: Node3D
var battle: Battle
var cam := Camera3D.new()
var seat := Seat.OUTSIDE
var sight := false          ## the eye is at the telescope
var zoom := false
var yaw := 0.0
var pitch := -0.08
var free := false           ## Alt: look round, the gun stays
var dist := 13.0
var auto_range := true
var hand := 600.0           ## the range set by hand
var measured := 600.0       ## what lies under the cross
var target := Vector3.ZERO  ## the point asked of the gun
var predicted := Vector3.ZERO   ## where a round fired now would pass, at the range in use
var over_foe := false
var sens := 1.0
var shake := 0.0
var _fov := 55.0
var _kick := Vector2.ZERO
var _kick_v := Vector2.ZERO
var _glance := 0.0


func setup(t: Tank, v: Node3D, b: Battle) -> Player:
	tank = t
	view = v
	battle = b
	cam.near = 0.06
	cam.far = 7000.0
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)
	cam.current = true
	yaw = t.heading()
	t.fired.connect(_on_fired)
	return self


static func bind() -> void:
	var keys := {
		"ahead": [KEY_W, KEY_UP], "back": [KEY_S, KEY_DOWN], "left": [KEY_A, KEY_LEFT], "right": [KEY_D, KEY_RIGHT], "coax": [KEY_SPACE], "sight": [KEY_SHIFT],
		"auto": [KEY_Z], "ap": [KEY_1], "he": [KEY_2], "apcr": [KEY_3], "repair": [KEY_R], "extinguish": [KEY_F], "aid": [KEY_H], "smoke": [KEY_G], "seat": [KEY_C],
		"help": [KEY_F1], "free": [KEY_ALT], "again": [KEY_ENTER, KEY_KP_ENTER],
	}
	for a: String in keys:
		if InputMap.has_action(a): continue
		InputMap.add_action(a)
		for k: Key in keys[a]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(a, e)
	for a: Array in [["fire", MOUSE_BUTTON_LEFT], ["zoom", MOUSE_BUTTON_RIGHT], ["auto", MOUSE_BUTTON_MIDDLE], ["farther", MOUSE_BUTTON_WHEEL_UP], ["nearer", MOUSE_BUTTON_WHEEL_DOWN]]:
		if not InputMap.has_action(a[0]): InputMap.add_action(a[0])
		var e := InputEventMouseButton.new()
		e.button_index = a[1]
		if not InputMap.action_has_event(a[0], e): InputMap.action_add_event(a[0], e)


func range_now() -> float:
	return measured if auto_range else hand


func inside() -> bool:
	return not sight and (seat == Seat.GUNNER or seat == Seat.DRIVER)


## Does the mouse lay the gun, or only turn the head?
func lays() -> bool:
	return (sight or seat == Seat.OUTSIDE or seat == Seat.COMMANDER) and not free


func look_dir() -> Vector3:
	return Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))


func input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var k := 0.0021 * sens * (_fov / 55.0)
		yaw = wrapf(yaw - e.relative.x * k, -PI, PI)
		pitch = clampf(pitch - e.relative.y * k, -0.9 if seat == Seat.OUTSIDE and not sight else -1.1, 0.7)
	elif e.is_action_pressed("sight"):
		sight = not sight
		if sight: _enter_sight()
	elif e.is_action_pressed("seat"):
		sight = false
		seat = ((seat + 1) % 4) as Seat
		if inside() and seat == Seat.DRIVER: yaw = tank.heading()
	elif e.is_action_pressed("farther"): _wheel(1.0)
	elif e.is_action_pressed("nearer"): _wheel(-1.0)
	elif e.is_action_pressed("auto"):
		auto_range = true
	elif e.is_action_pressed("ap"): tank.orders.shell = "AP"
	elif e.is_action_pressed("he"): tank.orders.shell = "HE"
	elif e.is_action_pressed("apcr"): tank.orders.shell = "APCR"
	elif e.is_action_pressed("extinguish"): tank.orders.extinguish = true
	elif e.is_action_pressed("aid"): tank.orders.first_aid = true
	elif e.is_action_pressed("smoke"): tank.orders.smoke = true


## Into the glass: carry on looking at the very point that was under the cross outside.
func _enter_sight() -> void:
	var d := (target - _sight_eye()).normalized()
	if target != Vector3.ZERO and d.length() > 0.5:
		yaw = atan2(d.x, d.z)
		pitch = asin(clampf(d.y, -1, 1))


func _wheel(way: float) -> void:
	if sight:
		if auto_range:
			hand = snappedf(clampf(measured, NEAR, FAR), STEP)
			auto_range = false
		else: hand = clampf(hand + way * STEP, NEAR, FAR)
	elif seat == Seat.OUTSIDE: dist = clampf(dist - way * 1.6, 7.0, 26.0)


func _sight_eye() -> Vector3:
	return view.frames.gun.global_transform * SIGHT


func _on_fired(r: Dictionary) -> void:
	var k: float = r.shell.caliber / 88.0
	shake = 1.0 * k
	_kick_v += Vector2(randf_range(-0.05, 0.05), 0.55 * k) * (0.5 if sight else 0.3)


## Before the physics step: what the hands do.
func command() -> void:
	var o := tank.orders
	var live := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	o.throttle = Input.get_axis("back", "ahead") if live else 0.0
	o.steer = Input.get_axis("right", "left") if live else 0.0
	o.fire = live and Input.is_action_pressed("fire") and not free
	o.coax = live and Input.is_action_pressed("coax")
	o.hold_gun = not lays()
	if lays(): o.aim = target


func _process(dt: float) -> void:
	free = Input.is_action_pressed("free") and not sight
	zoom = Input.is_action_pressed("zoom")
	shake = maxf(0.0, shake - dt * 2.6)
	_kick_v += (-_kick * 520.0 - _kick_v * 22.0) * dt
	_kick += _kick_v * dt
	var hull: Transform3D = tank.get_global_transform_interpolated()
	var want := 55.0
	var eye: Vector3
	var d := look_dir()
	var up := Vector3.UP
	if sight:
		_hold_near_gun(hull)
		d = look_dir()
		eye = _sight_eye()
		want = 5.6 if zoom else 13.5
	elif seat == Seat.OUTSIDE:
		var pivot := hull.origin + Vector3.UP * 3.9
		eye = pivot - d * dist
		var low := battle.world.ground.height(eye.x, eye.z) + 0.6
		if eye.y < low: eye.y = low
		want = 26.0 if zoom else 55.0
	elif seat == Seat.COMMANDER:
		eye = view.frames.turret.global_transform * EYES[Seat.COMMANDER]
		want = 9.0 if zoom else 62.0
	elif seat == Seat.GUNNER:
		eye = view.frames.turret.global_transform * EYES[Seat.GUNNER]
		want = 40.0 if zoom else 72.0
	else:
		eye = view.frames.hull.global_transform * EYES[Seat.DRIVER]
		want = 34.0 if zoom else 66.0
	_fov = lerpf(_fov, want, minf(1.0, dt * 14.0))
	cam.fov = _fov
	var j := Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * shake * (0.02 if sight else 0.10)
	var q := Basis.looking_at(d.rotated(Vector3.UP.cross(d).normalized(), -_kick.y * (0.12 if sight else 0.05)), up)
	if inside() or sight:
		# he is strapped to nothing: his head goes with the tank
		var lean := hull.basis.x.y
		q = q.rotated(d.normalized(), clampf(-lean, -0.4, 0.4) * (d.dot(hull.basis.z)))
	cam.global_transform = Transform3D(q, eye + j)
	_aim(eye, d)


## The mouse may run ahead of the gun, but not out of the glass's world.
func _hold_near_gun(hull: Transform3D) -> void:
	var g: Vector3 = view.frames.gun.global_transform.basis.z
	var gy := atan2(g.x, g.z)
	var off := wrapf(yaw - gy, -PI, PI)
	yaw = wrapf(gy + clampf(off, -0.9, 0.9), -PI, PI)
	pitch = clampf(pitch, -0.35, 0.42)


func _aim(eye: Vector3, d: Vector3) -> void:
	var skip := dist + 4.0 if not sight and seat == Seat.OUTSIDE else 3.0
	var hit := battle.under(eye, d, skip, tank)
	_glance -= get_process_delta_time()
	if not hit.foe: over_foe = false
	elif _glance <= 0.0:
		# the cross only turns red on what a man could really see
		_glance = 0.15
		over_foe = battle.sees(eye, eye + d * (float(hit.dist) - 2.0))
	if lays():
		measured = lerpf(measured, hit.dist, 0.35) if absf(measured - hit.dist) < 60.0 else hit.dist
		var r: float = hit.dist if auto_range else hand
		target = eye + d * r
	var s: Dictionary = tank.spec.shells[tank.shell]
	var gun: Transform3D = view.frames.gun.global_transform
	var from := gun * Spec.v3(tank.spec.at.muzzle)
	var far := maxf(20.0, eye.distance_to(target) - (dist if seat == Seat.OUTSIDE and not sight else 0.0))
	var t: float = far / float(s.speed)
	predicted = from + gun.basis.z * float(s.speed) * t + Vector3.DOWN * 0.5 * 9.8 * t * t
