class_name Player extends Node3D
## The person in one of the five seats of Tiger 131: his eye, his hands and what stands on
## his instruments. There is no eye outside the tank. He writes the tank's `Orders`; the
## men in the other seats are Battle's business.

enum Seat { COMMANDER, GUNNER, LOADER, DRIVER, RADIO }
const SIGHT := Vector3(0.44, 0.068, 1.15)        ## the TZF 9b's window in the mantlet, gun frame
## eye, frame, field of view, which way he faces when he sits down
const EYES := {
	Seat.COMMANDER: [Vector3(0.545, 0.9395, -0.422), "turret", 70.0, 0.0], Seat.GUNNER: [Vector3(0.52, 0.54, 0.218), "turret", 72.0, 0.3],
	Seat.LOADER: [Vector3(-0.62, 0.57, -0.382), "turret", 72.0, 0.8], Seat.DRIVER: [Vector3(0.505, 1.577, 2.28), "hull", 66.0, 0.0],
	Seat.RADIO: [Vector3(-0.52, 1.62, 1.56), "hull", 70.0, 0.0],
}
const NAMES := {"AP": "бронебойный", "HE": "осколочный", "APCR": "подкалиберный"}
const ROLES := ["commander", "gunner", "loader", "driver", "radio"]
## the eye with the head out of the hatch: frame, place
const OUT := {
	Seat.COMMANDER: ["turret", Vector3(0.545, 1.52, -0.42)], Seat.LOADER: ["turret", Vector3(-0.653, 1.4, -0.098)],
	Seat.DRIVER: ["hull", Vector3(0.9, 2.36, 1.916)], Seat.RADIO: ["hull", Vector3(-0.9, 2.36, 1.916)],
}
const STEP := 50.0
const FINE := 25.0               ## with Ctrl held
const NEAR := 100.0
const FAR := 4000.0
const MG_FAR := 1200.0           ## the ring of the TZF 9b has a second scale, for the machine gun
## The glasses. Fields of view as built; "leaning in" shows the middle of the picture as
## large as the eye at the eyepiece had it, on a screen half a metre away.
const TZF := [16.4, 9.4]         ## TZF 9b, 2.5 times, 24 degrees: the round field a little wider than the screen is high, and leaning in
const BOW_ZERO := 200.0          ## m: the bow gun and its telescope meet there
const KZF := [12.2, 7.6]         ## KZF 2, 1.8 times, 18 degrees
const FIELD_GLASS := 8.5         ## 6 x 30
const ROUGH := 0.45              ## m/s2 of shaking for every m/s over the field: by feel, no document
## The knocks. A shot of his own gun throws the head of a seated man by about a degree and
## a half; how far, how fast it swings back and how long it rings are set by eye, there is
## no document for a neck.
const THROW := 0.62              ## rad/s the head is given by the recoil of an 88
const NECK := 16.0               ## rad/s it swings back with
const SWAY := [0.010, 0.012, 0.014, 0.012, 0.012]    ## rad, full speed over the field, by seat
const MARGIN := 1.06             ## in a telescope that much more is drawn than is seen: room for it to jump about
const LEAD := 0.30               ## rad the hand may run ahead of the turret: the pedal at its stop

var tank: Tank
var view: Node3D
var battle: Battle
var cam := Camera3D.new()
var seat := Seat.COMMANDER
var sight := false          ## the eye is at the telescope (gunner, radio operator)
var zoom := false           ## leaning in, or the field glasses
var up := true              ## he means to have his head out of the hatch
var yaw := 0.0
var pitch := -0.04
var hand := 600.0           ## the range set on the sight's plate
var mg_hand := 300.0        ## and on its scale for the machine gun
var on_mg := false          ## the ring is turned to that scale
var _told := 0.0            ## s until he is told again why the tank does not go
var shown := Vector3.INF    ## the place the commander has shown his gunner
var lay := Vector2.ZERO     ## where the gunner wants turret and gun, against the hull
var bow := Vector2.ZERO     ## the bow gun in its ball
var fall := Vector3.ZERO    ## where the round passes at the range that is set: the triangle's tip
var drop := 0.0             ## tangent that far below the axis of the telescope
var head := Vector3.ZERO    ## how far his head has been thrown from its place, m, as he sees it: right, up, back
var flash := 0.0            ## his own muzzle flash in the glass
var sens := 1.0
var away := false           ## he looks on through a free camera: the men do his work
var jolt := 1.0             ## how much of the knocks he wants to see
var slip := Vector2.ZERO    ## the eyepiece dances before the eye: right and up, parts of the picture's height
var _fov := 55.0
var _jar := Vector3.ZERO    ## the head knocked about: nod, turn, lean, rad
var _jar_v := Vector3.ZERO
var _ring := 0.0            ## rad, how strongly everything rattles just now
var _breath := 2.0         ## until he coughs next, in the worst of the smoke
var _ring_t := 0.0
var _sway := Vector3.ZERO   ## the rolling of the way, the same three
var _sway_was := Vector3.ZERO
var _facing := 0.0
var _off := Vector3.ZERO    ## the head against the tank, in the world, m
var _off_was := Vector3.ZERO
var _swing := Vector3.ZERO  ## the same before the neck stiffens
var _off_v := Vector3.ZERO
var _moved := [Vector3.ZERO, Vector3.ZERO]
var _way := 0.0             ## m the tracks have gone: the small bumps of the ground go by with it
var _rolled := 0.0          ## the same with the turning on the spot
var _bumps := FastNoiseLite.new()
var _pressed := 0.0         ## s the right button has been down
var _near := false          ## leant in by a click, till the next one
var _lean := Vector3.UP     ## what he feels as up inside: the tank's own up, a little late
var _focus := CameraAttributesPractical.new()
var hands: Hands            ## what the loader can do where he looks
var _low := false           ## the loader is bent down to the racks
var _bend := Vector3.ZERO


func setup(t: Tank, v: Node3D, b: Battle) -> Player:
	tank = t
	view = v
	battle = b
	cam.near = 0.04
	cam.far = 7000.0
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)
	cam.current = true
	# a telescope is focused far off: what is near, the gun's own muzzle, swims
	_focus.dof_blur_near_enabled = true
	_focus.dof_blur_near_distance = 13.0
	_focus.dof_blur_near_transition = 7.5
	_focus.dof_blur_amount = 0.12
	yaw = t.heading()
	_bumps.noise_type = FastNoiseLite.TYPE_SIMPLEX
	_bumps.frequency = 0.8
	_bumps.fractal_octaves = 2
	t.hatches.open("commander", true)
	t.hatches.k.cupola_lid = 1.0
	t.hatches.climb("commander", 0.0, 0.0)
	t.fired.connect(_on_fired)
	if t.loader != null: hands = Hands.new(t)
	return self


static func bind() -> void:
	var keys := {
		"ahead": [KEY_W, KEY_UP], "back": [KEY_S, KEY_DOWN], "left": [KEY_A, KEY_LEFT], "right": [KEY_D, KEY_RIGHT], "coax": [KEY_SPACE], "sight": [KEY_SHIFT],
		"ap": [KEY_Z], "he": [KEY_X], "apcr": [KEY_V], "extinguish": [KEY_F], "aid": [KEY_H], "smoke": [KEY_G], "seat": [KEY_C],
		"seat_0": [KEY_1], "seat_1": [KEY_2], "seat_2": [KEY_3], "seat_3": [KEY_4], "seat_4": [KEY_5],
		"show": [KEY_T], "up": [KEY_E], "down": [KEY_Q], "hatch": [KEY_O], "own_gear": [KEY_R], "free": [KEY_P], "mg_scale": [KEY_B], "reel": [KEY_K], "help": [KEY_F1], "again": [KEY_ENTER, KEY_KP_ENTER],
	}
	for a: String in keys:
		if InputMap.has_action(a): continue
		InputMap.add_action(a)
		for k: Key in keys[a]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(a, e)
	for a: Array in [["fire", MOUSE_BUTTON_LEFT], ["zoom", MOUSE_BUTTON_RIGHT], ["show", MOUSE_BUTTON_MIDDLE], ["farther", MOUSE_BUTTON_WHEEL_UP], ["nearer", MOUSE_BUTTON_WHEEL_DOWN]]:
		if not InputMap.has_action(a[0]): InputMap.add_action(a[0])
		var e := InputEventMouseButton.new()
		e.button_index = a[1]
		if not InputMap.action_has_event(a[0], e): InputMap.action_add_event(a[0], e)


## The eye is behind armour and not at a telescope.
func inside() -> bool:
	return not sight and not head_out()


## He stands in his hatch and looks over the top of it.
func head_out() -> bool:
	return OUT.has(seat) and tank.hatches.up(ROLES[seat])


## He sits at the breech and has his hands free for it.
func works() -> bool:
	return seat == Seat.LOADER and hands != null and inside()


## To see into the racks he bends down and towards the middle; to load he stands up again.
func _stoop(dt: float) -> void:
	var to := Vector3.ZERO
	if works():
		if pitch < -0.32: _low = true
		elif pitch > 0.02: _low = false
		var d := Basis(Vector3.UP, -_frame_yaw()) * look_dir()
		if _low: to = Vector3(0.16, -0.50, 0.10 + 0.22 * d.z)
		else: to = Vector3(0.05 * d.x, 0.0, 0.10 * d.z)
	elif seat == Seat.DRIVER and inside():
		# he takes his face from the slit to read what hangs beside him
		var d: Vector3 = (view.frames.hull.global_basis as Basis).inverse() * look_dir()
		to = Vector3(-0.10 * d.x, 0.05, -0.17) * smoothstep(0.80, 0.35, d.z)
	elif seat == Seat.COMMANDER and inside():
		# the ring of hours is under the roof, below his eyes: looking up he sinks beneath it
		if pitch > 0.45: _low = true
		elif pitch < 0.20: _low = false
		if _low: to = Vector3(0.0, -0.36, 0.10)
	_bend = _bend.lerp(to, 1.0 - exp(-dt * 5.0))


func glasses() -> bool:
	return seat == Seat.COMMANDER and zoom and head_out()


## Which glass is before the eye, as Optic counts them.
func glass() -> int:
	return (1 if seat == Seat.GUNNER else 2) if sight else 3 if glasses() else 0


func look_dir() -> Vector3:
	return Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))


func take(s: Seat) -> void:
	# he ducks and pulls his lid shut behind him; the commander's place is taken by the next man
	if s != seat and seat != Seat.COMMANDER and OUT.has(seat): tank.hatches.open(ROLES[seat], false)
	seat = s
	_low = false
	up = OUT.has(s) and float(tank.hatches.want[tank.hatches.of[ROLES[s]]]) > 0.5
	sight = s == Seat.GUNNER or s == Seat.RADIO
	zoom = false
	_near = false
	_facing = _frame_yaw()
	yaw = wrapf(_facing + float(EYES[s][3]), -PI, PI)
	pitch = -0.04
	if s == Seat.GUNNER: lay = Vector2(tank.turret_yaw, tank.gun_pitch)
	else: tank.orders.by_hand = false
	if s != Seat.DRIVER: tank.orders.gear = 0
	_fov = 60.0


func input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var k := 0.0021 * sens * (_fov / 55.0) * (0.75 if works() and tank.loader.hands != "" else 1.0)
		var by := Vector2(-e.relative.x, -e.relative.y) * k
		if sight and seat == Seat.GUNNER: lay += by
		elif sight and seat == Seat.RADIO: bow += by
		else:
			yaw = wrapf(yaw + by.x, -PI, PI)
			pitch = clampf(pitch + by.y, -1.2, 1.1)
		return
	for i in 5:
		if e.is_action_pressed("seat_%d" % i):
			take(i as Seat)
			return
	if e.is_action_pressed("seat"): take(((seat + 1) % 5) as Seat)
	elif e.is_action_pressed("sight") and seat in [Seat.GUNNER, Seat.RADIO]:
		sight = not sight
		if sight and seat == Seat.GUNNER: lay = Vector2(tank.turret_yaw, tank.gun_pitch)
	elif e.is_action_pressed("farther") or e.is_action_pressed("nearer"):
		if seat == Seat.GUNNER:
			var by := (FINE if Input.is_key_pressed(KEY_CTRL) else STEP) * (1.0 if e.is_action_pressed("farther") else -1.0)
			if on_mg: mg_hand = clampf(mg_hand + by, NEAR, MG_FAR)
			else: hand = clampf(hand + by, NEAR, FAR)
	elif e.is_action_pressed("mg_scale") and seat == Seat.GUNNER: on_mg = not on_mg
	elif e.is_action_pressed("up") or e.is_action_pressed("down"):
		var way := 1 if e.is_action_pressed("up") else -1
		if seat == Seat.DRIVER: _lever(way)
	elif e.is_action_pressed("hatch") and OUT.has(seat):
		up = not up
		sight = false
		tank.hatches.open(ROLES[seat], up)
	elif e.is_action_pressed("own_gear"): tank.orders.gear = 0
	elif e.is_action_pressed("show") and seat == Seat.COMMANDER:
		shown = _looked_at()
		battle.show_place(shown)
	elif e.is_action_pressed("fire") and seat == Seat.COMMANDER:
		if shown == Vector3.INF:
			shown = _looked_at()
			battle.show_place(shown)
		battle.order_fire()
	elif e.is_action_pressed("fire") and works(): hands.press()
	elif e.is_action_pressed("ap"): _call_for("AP")
	elif e.is_action_pressed("he"): _call_for("HE")
	elif e.is_action_pressed("apcr"): _call_for("APCR")
	elif e.is_action_pressed("extinguish"): tank.orders.extinguish = true
	elif e.is_action_pressed("aid"): tank.orders.first_aid = true
	elif e.is_action_pressed("smoke"): tank.orders.smoke = true


## Which round he wants. What already lies in the gun stays there and has to be fired.
func _call_for(k: String) -> void:
	var in_ := tank.shell == k and tank.chambered()
	if int(tank.ammo.get(k, 0)) <= (1 if in_ else 0):
		battle.said.emit("%s: больше нет" % NAMES[k].capitalize(), "warn")
		return
	if tank.orders.shell == k and tank.shell == k: return
	tank.orders.shell = k
	if tank.chambered() and tank.shell != k: battle.said.emit("В стволе %s. Следующий — %s" % [NAMES[tank.shell], NAMES[k]], "plain")
	elif tank.chambered(): battle.said.emit("Следующий тоже %s" % NAMES[k], "plain")


## The selector of the Olvar gearbox: a step up or down from what is in.
func _lever(way: int) -> void:
	var o := tank.orders
	var now := o.gear if o.gear > 0 else absi(tank.gear)
	o.gear = clampi(now + way, 1, tank.spec.gears.forward.size())


func _looked_at() -> Vector3:
	var eye := cam.global_position
	var d := -cam.global_basis.z
	return eye + d * float(battle.under(eye, d, 3.0, tank).dist)


func _on_fired(r: Dictionary) -> void:
	var k: float = r.shell.caliber / 88.0
	flash = 1.0
	knock(-(r.bore as Vector3), k * sqrt(k))


## How far what is close spreads in the telescope: radius in pixels.
func focus(px: float) -> void:
	_focus.dof_blur_amount = clampf(px / 64.0, 0.0, 1.0)


## The tank is shoved along `push`, and his head stays behind: thrown forward by a blow from
## the front, sideways by one from the side. `hard` 1 is the recoil of his own gun.
func knock(push: Vector3, hard: float) -> void:
	var q := cam.global_basis.inverse() * push.normalized()
	_jar_v += Vector3(-q.z, randf_range(-0.22, 0.22), q.x) * THROW * hard
	_ring = maxf(_ring, 0.012 * hard)
	_off_v -= push.normalized() * 0.30 * hard


## In the thick of the powder smoke he coughs, and what he is looking at jumps with him. With
## his head out of the hatch he breathes clean air.
func _cough(dt: float) -> void:
	var s := tank.fumes.sting if tank.alive() and not up else 0.0
	_breath -= dt * smoothstep(0.12, 0.8, s)
	if _breath > 0.0: return
	_breath = randf_range(1.2, 3.2)
	for i in randi_range(1, 3): knock(cam.global_basis * Vector3(randf_range(-0.15, 0.15), -0.35, -1.0), randf_range(0.10, 0.20) + 0.12 * s)


## The neck is a spring: the tank jumps, the head comes after. At an eyepiece the brow pad
## holds it to a few millimetres, which is as wide as the beam the eye has to stay in.
func _nod(dt: float) -> void:
	var r := cam.global_position - tank.transform * tank.center_of_mass
	var a: Vector3 = ((tank.linear_velocity - _moved[0]) + (tank.angular_velocity - _moved[1]).cross(r)) / dt
	_moved = [tank.linear_velocity, tank.angular_velocity]
	# clods, stones and the beat of the links are too small for the land's own shape
	_way += absf(tank.speed) * dt
	var rough := Vector3(_bumps.get_noise_2d(_way, 0.0) * 0.6, _bumps.get_noise_2d(_way, 50.0), _bumps.get_noise_2d(_way, 90.0) * 0.5)
	a += tank.basis * rough * absf(tank.speed) * ROUGH
	if a.length() > 60.0: a *= 60.0 / a.length()
	# long slow rolling, and on it the clods: more of both the faster he goes, less on a road
	var v := absf(tank.speed) + absf(tank.angular_velocity.y) * 1.4
	var amount: float = SWAY[seat] * (1.0 - exp(-v / 4.0)) * (0.55 if tank.ground.surface(tank.position.x, tank.position.z) == Spec.SURFACES.dirt else 1.0)
	_rolled += v * dt
	_sway_was = _sway
	_sway = Vector3(_bumps.get_noise_2d(_rolled * 0.30, 210.0), _bumps.get_noise_2d(_rolled * 0.22, 260.0) * 0.45, _bumps.get_noise_2d(_rolled * 0.26, 310.0) * 0.8) * amount
	_sway += Vector3(_bumps.get_noise_2d(_rolled, 410.0), _bumps.get_noise_2d(_rolled, 460.0) * 0.5, _bumps.get_noise_2d(_rolled, 510.0) * 0.6) * amount * 0.22
	var stiff := 24.0 if sight else 8.0 if head_out() else 13.0
	var most := 0.009 if sight else 0.07 if head_out() else 0.010 if seat == Seat.DRIVER else 0.018
	_off_was = _off
	_off_v += (-a - _swing * stiff * stiff - _off_v * stiff * 0.9) * dt
	_swing += _off_v * dt
	# muscles give way softly: no stop to knock against
	_off = _swing * (most / (most + _swing.length()))


## What the knocks and the way make of his head this frame: nod, turn, lean, rad.
func _shaken(dt: float) -> Vector3:
	var n := maxi(1, ceili(dt / 0.004))
	for i in n:
		_jar_v += (-_jar * NECK * NECK - _jar_v * NECK * 0.42) * dt / n
		_jar += _jar_v * dt / n
	_ring *= exp(-dt / 0.17)
	_ring_t += dt * 15.0
	var buzz := Vector3(_bumps.get_noise_2d(_ring_t, 610.0), _bumps.get_noise_2d(_ring_t, 660.0), _bumps.get_noise_2d(_ring_t, 710.0) * 0.6) * _ring
	return _jar + buzz + _sway_was.lerp(_sway, Engine.get_physics_interpolation_fraction())


## Back from the free camera: his hands find the gun where his mate has left it.
func back() -> void:
	lay = Vector2(tank.turret_yaw, tank.gun_pitch)
	_facing = _frame_yaw()
	_moved = [tank.linear_velocity, tank.angular_velocity]


## Before the physics step: what the hands do.
func command() -> void:
	_nod(get_physics_process_delta_time())
	_cough(get_physics_process_delta_time())
	var o := tank.orders
	var live := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not away
	o.throttle = Input.get_axis("back", "ahead") if live else 0.0
	o.steer = Input.get_axis("right", "left") if live else 0.0
	o.fire = false
	o.coax = false
	o.bow = false
	_told = maxf(0.0, _told - get_physics_process_delta_time())
	# with his head out the driver's seat has nothing to hold it up: the British found it
	# cannot be driven so
	if up and seat == Seat.DRIVER and (o.throttle != 0.0 or o.steer != 0.0):
		o.throttle = 0.0
		o.steer = 0.0
		if _told <= 0.0:
			_told = 6.0
			battle.said.emit("С головой снаружи не поехать: сиденье не держится. O — спрячься", "warn")
	if up and OUT.has(seat): tank.hatches.climb(ROLES[seat], tank.turret_yaw, tank.gun_pitch)
	if away: return
	if seat == Seat.GUNNER:
		# the pedal and the two wheels: the mouse says where the gun should lie against the
		# hull, and the turret follows as fast as the oil drive goes
		var off := clampf(wrapf(lay.x - tank.turret_yaw, -PI, PI), -LEAD, LEAD)
		lay.x = tank.turret_yaw + off
		lay.y = clampf(lay.y, maxf(tank.elev_min(tank.turret_yaw), tank.gun_pitch - 0.08), minf(tank.spec.elevMax, tank.gun_pitch + 0.08))
		o.by_hand = true
		o.lay = lay
		o.fire = live and sight and Input.is_action_pressed("fire")
		o.coax = live and Input.is_action_pressed("coax")
	elif seat == Seat.RADIO:
		var m: Dictionary = tank.spec.mgMounts.hull
		bow = Vector2(clampf(bow.x, -m.yaw, m.yaw), clampf(bow.y, -m.down, m.up))
		o.bow = live and sight and (Input.is_action_pressed("fire") or Input.is_action_pressed("coax"))
		o.bow_aim = tank.transform * Spec.v3(m) + tank.basis * _bow_dir() * BOW_ZERO


func _bow_dir() -> Vector3:
	return Vector3(sin(bow.x) * cos(bow.y), sin(bow.y), cos(bow.x) * cos(bow.y))


func _frame_yaw() -> float:
	var z: Vector3 = view.frames[EYES[seat][1]].global_transform.basis.z
	return atan2(z.x, z.z)


func _process(dt: float) -> void:
	# held: as long as it is held; clicked: till the next click
	if away: _pressed = 0.0
	elif Input.is_action_pressed("zoom"): _pressed += dt
	elif _pressed > 0.0:
		_near = not _near if _pressed < 0.28 else false
		_pressed = 0.0
	zoom = _pressed > 0.0 or _near
	var jar := _shaken(dt) * jolt
	var hull: Transform3D = view.global_transform
	var off := _off_was.lerp(_off, Engine.get_physics_interpolation_fraction())
	var want: float
	var eye: Vector3
	var d: Vector3
	var top := Vector3.UP
	if sight:
		# the glass is bolted to the gun: the picture goes where the bore goes, and rocks with it
		var g: Transform3D
		if seat == Seat.GUNNER:
			g = view.frames.gun.global_transform
			eye = g * SIGHT
			want = TZF[1] if zoom else TZF[0]
			d = _along(g, eye)
		else:
			g = hull
			eye = hull * (Spec.v3(tank.spec.mgMounts.hull) + Vector3(0.06, 0.05, 0.12))
			d = hull.basis * _bow_dir()
			want = KZF[1] if zoom else KZF[0]
		top = g.basis.y
	else:
		var s: Array = EYES[seat]
		var f: Transform3D = view.frames[s[1]].global_transform
		if inside():
			# behind the armour his body turns with the seat, and his head with it
			var now := _frame_yaw()
			yaw = wrapf(yaw + wrapf(now - _facing, -PI, PI), -PI, PI)
			_facing = now
		else: _facing = _frame_yaw()
		_stoop(dt)
		eye = f * (OUT[seat][1] if head_out() else s[0] + _bend) + off
		d = look_dir()
		want = FIELD_GLASS if glasses() else 38.0 if zoom else s[2]
	_fov = lerpf(_fov, want, minf(1.0, dt * 14.0)) if absf(_fov - want) > 0.02 else want
	cam.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(_fov * 0.5)) * MARGIN)) if sight else _fov
	cam.attributes = _focus if sight or glasses() else null
	var q := Basis.looking_at(d, top)
	# inside he sits as the tank lies, so the slit stays before him on a slope; in the
	# hatch he keeps his head up and only gives way a little
	var up_ := hull.basis.y if inside() else Vector3.UP.slerp(hull.basis.y, 0.25)
	_lean = _lean.slerp(up_, 1.0 - exp(-dt * (16.0 if inside() else 6.0))).normalized()
	if not sight and _lean.dot(Vector3.UP) < 0.99999: q = Basis(Quaternion(Vector3.UP, _lean)) * q
	# at a telescope the picture stays true to the bore: it is the eyepiece, marks and all,
	# that jumps before the eye. Everywhere else the head turns, and the world with it
	slip = Vector2(jar.y + jar.z * 0.6, -jar.x) * 1.2 if sight else Vector2.ZERO
	if not sight: q = q * Basis.from_euler(jar * (0.6 if glasses() else 1.0))
	cam.global_transform = Transform3D(q, eye)
	head = q.inverse() * off
	if hands != null:
		tank.loader.sit(seat == Seat.LOADER and not away and tank.vitals.staffed("loader"))
		if works():
			var to_hull: Transform3D = (view.nodes.hull.global_transform as Transform3D).affine_inverse()
			hands.look(to_hull * cam.global_position, (to_hull.basis * -cam.global_basis.z).normalized())
		if view.loading != null:
			view.loading.arms = works() and not away
			view.loading.held = _arms()


## Where the telescope looks: along the bore, turned in by the few thousandths that bring
## its upright line onto the round's path at the range that is set. The plate slides the
## triangle down that line by what the round drops on the way: its tip is where it will be.
## On the machine gun's scale the plate goes by what its bullets drop; the line stays put.
func _along(gun: Transform3D, eye: Vector3) -> Vector3:
	var s: Dictionary = tank.spec.shells[tank.shell]
	var from := gun * Spec.v3(tank.spec.at.muzzle)
	var t := (hand - from.distance_to(eye)) / float(s.speed)
	fall = from + gun.basis.z * float(s.speed) * t + Vector3.DOWN * 0.5 * 9.8 * t * t
	var q := gun.basis.inverse() * (fall - eye)
	drop = -q.y / Vector2(q.x, q.z).length()
	if on_mg:
		var m: Dictionary = tank.spec.mgMounts.coax
		var out := gun * Spec.v3(m)
		var v := float(Spec.mg(m.type).speed)
		var u := (mg_hand - out.distance_to(eye)) / v
		fall = out + gun.basis.z * v * u + Vector3.DOWN * 0.5 * 9.8 * u * u
		var w := gun.basis.inverse() * (fall - eye)
		drop = -w.y / Vector2(w.x, w.z).length()
	return gun.basis * Vector3(q.x, 0.0, q.z).normalized()


## Where he holds a round: across his chest, nose to the front, clear of the gun.
func _arms() -> Transform3D:
	var f: Transform3D = view.frames.turret.global_transform
	var d := f.basis.inverse() * -cam.global_basis.z
	var flat := Vector3(d.x, 0, d.z).normalized()
	var at := f.affine_inverse() * cam.global_position + flat * 0.40 + Vector3(0, -0.30 + 0.12 * clampf(d.y, -1.0, 0.4), 0)
	at.x = minf(at.x, -0.36)
	return f * Transform3D(Basis(Vector3.RIGHT, -0.12) * Basis(Vector3.UP, 0.10 * flat.x), at)
