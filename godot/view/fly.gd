class_name Fly extends Node
## An eye with wings: it goes wherever it likes, through armour and walls, and does not care
## whether time stands still. It moves a camera it is given and knows nothing of the rest.

const SPEEDS := [0.15, 60.0]     ## m/s, what the wheel chooses from
const HAND := 0.0021

var cam: Camera3D
var on := false
var sens := 1.0
var speed := 7.0
var yaw := 0.0
var pitch := 0.0
var at := Vector3.ZERO
var lo := Vector3(-500, -20, -500)
var hi := Vector3(500, 220, 500)
var floor_ := Callable()         ## height of the ground at x, z
var slow := Callable()           ## 0..1: how much slower at this place, close to a tank
var _v := Vector3.ZERO
var _last := 0
var _fov := 60.0


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


## From where the eye of `from` is now, looking the same way.
func start(c: Camera3D, from: Transform3D, fov := 60.0) -> void:
	cam = c
	var d := -from.basis.z
	at = from.origin
	yaw = atan2(d.x, d.z)
	pitch = asin(clampf(d.y, -1.0, 1.0))
	_v = Vector3.ZERO
	_fov = fov
	_last = Time.get_ticks_usec()
	on = true
	_place()


## Stand at a point and look at another.
func look_from(p: Vector3, to: Vector3) -> void:
	var d := (to - p).normalized()
	at = p
	yaw = atan2(d.x, d.z)
	pitch = asin(d.y)


func stop() -> void:
	on = false


func input(e: InputEvent) -> void:
	if not on: return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var k := HAND * sens * _fov / 60.0
		yaw = wrapf(yaw - e.relative.x * k, -PI, PI)
		pitch = clampf(pitch - e.relative.y * k, -1.55, 1.55)
	elif e is InputEventMouseButton and e.is_pressed():
		if e.button_index == MOUSE_BUTTON_WHEEL_UP: speed = minf(speed * 1.25, SPEEDS[1])
		if e.button_index == MOUSE_BUTTON_WHEEL_DOWN: speed = maxf(speed / 1.25, SPEEDS[0])


static func _key(a: Key, b: Key) -> float:
	return float(Input.is_physical_key_pressed(a)) - float(Input.is_physical_key_pressed(b))


## By the clock on the wall: the game's own may stand still.
func _process(_dt: float) -> void:
	if not on or cam == null: return
	var now := Time.get_ticks_usec()
	var dt := minf((now - _last) * 1e-6, 0.1)
	_last = now
	var way := Vector3(_key(KEY_A, KEY_D), _key(KEY_SPACE, KEY_CTRL), _key(KEY_W, KEY_S))
	go(way, Input.is_physical_key_pressed(KEY_SHIFT), Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT), dt)


## `way`: left, up and ahead, -1..1.
func go(way: Vector3, fast: bool, near: bool, dt: float) -> void:
	var ahead := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	var left := Vector3(cos(yaw), 0, -sin(yaw))
	var want := (left * way.x + Vector3.UP * way.y + ahead * way.z).limit_length(1.0) * speed * (4.0 if fast else 1.0)
	if slow.is_valid(): want *= 1.0 - 0.8 * float(slow.call(at))
	_v = _v.lerp(want, 1.0 - exp(-dt * 9.0))
	at = (at + _v * dt).clamp(lo, hi)
	if floor_.is_valid(): at.y = maxf(at.y, float(floor_.call(at.x, at.z)) + 0.12)
	_fov = lerpf(_fov, 20.0 if near else 60.0, 1.0 - exp(-dt * 12.0))
	_place()


func _place() -> void:
	var d := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	cam.global_transform = Transform3D(Basis.looking_at(d, Vector3.UP), at)
	cam.fov = _fov
	cam.h_offset = 0.0


## How close `p` is to one of these tanks: 1 at the armour and inside, 0 ten metres off.
static func near_to(p: Vector3, tanks: Array) -> float:
	var k := 0.0
	for t: Tank in tanks:
		var q := t.transform.affine_inverse() * p
		var out := Vector3(maxf(absf(q.x) - 1.9, 0.0), maxf(absf(q.y - 1.5) - 1.5, 0.0), maxf(absf(q.z) - 3.4, 0.0)).length()
		k = maxf(k, 1.0 - out / 10.0)
	return clampf(k, 0.0, 1.0)
