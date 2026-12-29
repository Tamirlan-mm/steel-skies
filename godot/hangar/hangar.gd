class_name Hangar extends Node3D
## The tank on its stand, to be walked round, climbed into and looked out of. Nothing here
## is a fight: the turret and the gun turn at the pace of the machine itself.

const OUTSIDE := -1
const PAGE := 860.0         ## units of the screen that the page of the racks takes on the left
signal said(text: String)

## here the driver sits back from his slit, to see the wheel and the dials; W brings him to it
const BACK := {"tiger": {Player.Seat.DRIVER: Vector3(0.62, 1.68, 1.62)}, "t34": {Player.Seat.DRIVER: Vector3(0.245, 1.30, 1.36)}}
## where to stand to see into each rack, hull frame, turret at twelve
const LOOK := {
	"tiger": {"rf": Vector3(-0.42, 1.62, 0.20), "rr": Vector3(-0.42, 1.62, 0.42), "bf": Vector3(-0.50, 1.80, 0.15), "br": Vector3(-0.50, 1.80, 0.40), "floor": Vector3(-0.42, 1.85, 0.0),
		"lf": Vector3(0.70, 1.60, -0.10), "lr": Vector3(0.70, 1.60, 0.75), "gf": Vector3(0.70, 1.60, 1.20), "gr": Vector3(0.60, 1.60, -0.50), "k": Vector3(0.62, 1.75, 1.30)},
	"t34": {"bustle": Vector3(-0.40, 2.25, 0.45), "wall": Vector3(-0.05, 2.18, 0.25), "bow": Vector3(-0.30, 1.45, 0.75), "back_r": Vector3(-0.35, 1.50, 0.55), "back_l": Vector3(-0.20, 1.35, 0.40),
		"f1": Vector3(-0.46, 1.60, 0.55), "f2": Vector3(-0.46, 1.60, 0.35), "f3": Vector3(-0.46, 1.60, 0.05), "f4": Vector3(-0.46, 1.60, 0.35), "f5": Vector3(-0.46, 1.60, 0.35), "side": Vector3(-0.30, 1.62, 0.25)},
}
const LEFT_OPEN := {"tiger": ["lf", "lr"], "t34": []}
const TURN := deg_to_rad(18.4)      ## rad/s, the oil drive at 2000 revolutions
const LIFT := deg_to_rad(4.0)

var hall: Hall
var tank: Tank
var view: Node3D
var kind := "tiger"
var cam := Camera3D.new()
var seat := OUTSIDE
var up := false             ## he means to have his head out of the hatch
var climb: Climb            ## the way out of the hatch of his seat, if it has one
var rise := 0.0             ## m along it where the wheel has put him
var way_out := 0.0          ## and where he is
var lids := false           ## all the lids are to stand open
var free := false           ## the eye flies where it likes, in the tank as well
var wing := Fly.new()
var _how := -1
var racks := {}             ## tank -> what he has put where, for those not filled as usual
var bin := ""               ## the rack that is looked at while they are being filled
var _bin_eye := Vector3.ZERO
var _bin_aim := Vector3.FORWARD
var probe_eye := Vector3.INF      ## set by tests/hall.gd to try a place for an eye
var _said := 0.0
var touched := false        ## until then the camera walks round by itself
var yaw := 0.40
var pitch := -0.16
var away := 5.4             ## m from the tank's side to the eye
var aim := Vector3(0, 1.35, 0.3)
var lean := Vector3.ZERO
var _away := 5.4
var _aim := Vector3(0, 1.35, 0.3)
var _fov := 50.0
var _want_fov := 50.0
var _look := Vector2.ZERO
var _dir := Vector2(0.40, -0.16)
var _facing := 0.0


func setup(first := "tiger") -> Hangar:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF      # all here moves by the frame
	hall = Hall.new().build()
	add_child(hall)
	cam.near = 0.03
	cam.far = 1500.0
	add_child(cam)
	cam.current = true
	add_child(wing)
	wing.speed = 1.6
	wing.lo = Vector3(-Hall.W + 0.3, 0.06, -Hall.L + 0.3)
	wing.hi = Vector3(Hall.W - 0.3, 9.6, 30.0)
	stand(first)
	return self


## Put one or the other tank on the stand.
func stand(k: String) -> void:
	kind = k
	if view: view.queue_free()
	if tank: tank.queue_free()
	tank = Tank.new().setup(k, Ground.flat(0.0), 1)
	tank.freeze = true
	tank.stow(racks.get(k, {}))
	add_child(tank)
	tank.place(0, 0, 0)
	tank.set_physics_process(false)
	view = TigerView.new().setup(tank) if k == "tiger" else T34View.new().setup(tank)
	tank.add_child(view)
	seat = OUTSIDE
	up = false
	lids = false
	bin = ""
	_how = -1


## Take wing from where the eye is now, or come down again beside the tank.
func fly(on: bool) -> void:
	if on == free: return
	touched = true
	if on:
		# only what was in his seat's way comes along: the head is in, the lids stay as they are
		if seat != OUTSIDE: _duck()
		wing.start(cam, cam.global_transform, cam.fov)
		seat = OUTSIDE
	else: wing.stop()
	free = on
	if not on: _dir = Vector2(yaw, pitch)


## Turn to one of the racks and open it; "" ends it. The turret goes to twelve for that:
## the box under the floor opens in no other place, and every eye below is meant so.
func show_bin(b: String) -> void:
	if b == bin or not has_inside(): return
	var r := tank.loader.racks
	if b == "":
		for q: String in r.bins: r.open(q, q in LEFT_OPEN[kind])
		bin = ""
		tank.loader.by_hand = false
		go(OUTSIDE)
		return
	if bin == "":
		go(OUTSIDE)
		tank.turret_yaw = 0.0
		tank.gun_pitch = 0.0
	var to := Vector3.ZERO
	var n := 0
	for c: Stowage.Cell in r.cells: if c.bin == b:
		to += c.at * Vector3(0, 0, 0.42)
		n += 1
	var first := bin == ""
	bin = b
	tank.loader.by_hand = true        # his seat is swung out of the way, as when he works
	r.open(b, true)
	_want_fov = 62.0
	if first:
		_bin_eye = LOOK[kind][b]
		_bin_aim = to / n


func eyes() -> Dictionary:
	return view.EYES


func outs() -> Dictionary:
	return view.OUT


## The inside of the T-34 comes in a pack of its own.
func has_inside() -> bool:
	return not (view.inner as Array).is_empty()


## Sit down in a seat, or step out of the tank.
func go(s: int) -> void:
	if free: fly(false)
	if s != OUTSIDE and not has_inside(): stand("tiger")
	_duck()
	seat = s
	climb = null if s == OUTSIDE else Climb.of(view, s as Player.Seat)
	way_out = 0.0
	lean = Vector3.ZERO
	touched = true
	if s == OUTSIDE: _dir = Vector2(yaw, pitch)
	else:
		_facing = _frame_yaw()
		_look = Vector2(_facing + float(eyes()[s][3]), -0.12)
	_want_fov = 50.0 if s == OUTSIDE else 68.0


func open_lids(on: bool) -> void:
	lids = on
	if not on: _duck()
	for l: String in tank.hatches.lids: tank.hatches.want[l] = 1.0 if on else 0.0


func can_look_out() -> bool:
	return outs().has(seat)


## The lid over his own seat: open or not.
func own_lid() -> String:
	return tank.hatches.of.get(Player.ROLES[seat], "") if seat != OUTSIDE else ""


## Who sits in the tank has his hands on his own lid and no other; who stands before it opens them all.
func turn_lid() -> void:
	if seat == OUTSIDE:
		open_lids(not lids)
		return
	var l := own_lid()
	if l == "":
		say("Своего люка на этом месте нет")
		return
	var on: bool = tank.hatches.want[l] < 0.5
	if up:
		tank.hatches.out[Player.ROLES[seat]] = false
		up = false
		on = true
	tank.hatches.want[l] = 1.0 if on else 0.0


func look_out(on: bool) -> void:
	if not can_look_out(): return
	if not on:
		_duck()
		return
	up = true
	rise = climb.mean
	tank.hatches.open(Player.ROLES[seat], true)
	_look.y = -0.1


## The head goes in; the lid is pulled shut unless all of them were left open.
func _duck() -> void:
	if up and can_look_out():
		tank.hatches.open(Player.ROLES[seat], false)
		if lids: tank.hatches.want[tank.hatches.of[Player.ROLES[seat]]] = 1.0
	up = false
	lean = Vector3.ZERO


func head_out() -> bool:
	return climb != null and way_out > minf(climb.rim, climb.mean * 0.6)


func _climb(dt: float) -> void:
	if climb == null: return
	var h := tank.hatches
	var to := rise if up else 0.0
	if up and (rise > climb.rim or climb.rim == INF): h.climb(Player.ROLES[seat], tank.turret_yaw, tank.gun_pitch)
	if not h.up(Player.ROLES[seat]): to = 0.0 if climb.rim == INF else minf(to, climb.rim - Climb.UNDER)
	way_out = Climb.go(way_out, maxf(0.0, to), dt)


## The wheel under an open lid: a notch higher or lower. False: it does something else.
func _wheel(up_: bool) -> bool:
	if climb == null or tank.hatches.want[own_lid()] < 0.5: return false
	if not up:
		if not up_: return false
		up = true
		rise = 0.0
	rise = climb.notch(rise, up_)
	if rise <= 0.0: up = false
	if not up or rise < climb.rim and climb.rim < INF: tank.hatches.out[Player.ROLES[seat]] = false
	return true


## The lids swing, the inside is drawn when it can be seen.
func _show(dt: float) -> void:
	var h := tank.hatches
	h.step(dt, tank.turret_yaw, tank.gun_pitch)
	if tank.loader != null: tank.loader.racks.step(dt)
	_climb(dt)
	if h.stuck != "": say("Люк %s не %s: мешает ствол. Отведи башню" % [Battle.OWNER[h.stuck], "закрывается" if h.shutting else "открывается"])
	var some := h.k.values().any(func(x: float) -> bool: return x > 0.0)
	var in_: bool = view.holds(cam.global_position) or free and view.room(cam.global_position) if free or head_out() else seat != OUTSIDE or bin != ""
	var how := 2 if in_ else 1 if some else 0
	if how != _how:
		_how = how
		if how == 2: view.set_inside(true)
		else: view.open_up(how == 1)
	view.light_inside(0.9 if bin == "" else 1.5, minf(1.0, h.count() * 0.45), 0.0, 1.7)      # a hand lamp hung up for the visitor


func say(text: String) -> void:
	if _said > 0.0: return
	_said = 4.0
	said.emit(text)


func _frame_yaw() -> float:
	var z: Vector3 = view.frames[eyes()[seat][1]].global_transform.basis.z
	return atan2(z.x, z.z)


func input(e: InputEvent) -> void:
	if free:
		wing.input(e)
		return
	if e is InputEventMouseMotion:
		var m := e as InputEventMouseMotion
		if m.button_mask & MOUSE_BUTTON_MASK_LEFT:
			touched = true
			if seat == OUTSIDE:
				yaw -= m.relative.x * 0.0052
				pitch = clampf(pitch - m.relative.y * 0.0042, -1.45, 0.22)
			else:
				_look.x = wrapf(_look.x - m.relative.x * 0.0026 * _fov / 60.0, -PI, PI)
				_look.y = clampf(_look.y - m.relative.y * 0.0026 * _fov / 60.0, -1.45, 1.35)
		elif m.button_mask & (MOUSE_BUTTON_MASK_RIGHT | MOUSE_BUTTON_MASK_MIDDLE) and seat == OUTSIDE:
			touched = true
			var b := cam.global_basis
			aim -= (b.x * m.relative.x - b.y * m.relative.y) * 0.0016 * (away + 1.5)
			aim = aim.clamp(Vector3(-1.8, 0.2, -3.2), Vector3(1.8, 2.9, 5.0))
	elif e is InputEventMouseButton and e.is_pressed():
		var k := 0.0
		if e.button_index == MOUSE_BUTTON_WHEEL_UP: k = -1.0
		if e.button_index == MOUSE_BUTTON_WHEEL_DOWN: k = 1.0
		if k == 0.0: return
		touched = true
		if seat != OUTSIDE and _wheel(k < 0.0): return
		if seat == OUTSIDE: away = clampf(away * pow(1.16, k), 0.35, 11.0)
		else: _want_fov = clampf(_want_fov + k * 6.0, 22.0, 84.0)


## How far a ray from inside the tank's own box runs before it leaves it.
func _shell(d: Vector3) -> float:
	var lo := Vector3(-1.95, 0.0, -3.5)
	var hi := Vector3(1.95, 3.05, 3.4)
	var far := INF
	for i in 3:
		if absf(d[i]) > 1e-5: far = minf(far, ((hi[i] if d[i] > 0.0 else lo[i]) - _aim[i]) / d[i])
	return maxf(0.0, far)


func _process(dt: float) -> void:
	var g := view.frames as Dictionary
	_said = maxf(0.0, _said - dt)
	_show(dt)
	# the turret and the gun, by the keys
	var typing := get_viewport().gui_get_focus_owner() != null
	if not typing:
		var t := float(Input.is_physical_key_pressed(KEY_Q)) - float(Input.is_physical_key_pressed(KEY_E))
		var u := float(Input.is_physical_key_pressed(KEY_R)) - float(Input.is_physical_key_pressed(KEY_F))
		if t != 0.0 or u != 0.0: turn_gun(t * dt, u * dt)
	if free: return
	if bin != "":
		_see_bin(dt)
		_fov = lerpf(_fov, _want_fov, 1.0 - exp(-dt * 10.0))
		cam.fov = _fov
		return
	if seat == OUTSIDE:
		if not touched: yaw += dt * 0.07
		var k := 1.0 - exp(-dt * 12.0)
		_dir = _dir.lerp(Vector2(yaw, pitch), k)
		_away = lerpf(_away, away, k)
		_aim = _aim.lerp(aim, k)
		var back := Vector3(sin(_dir.x) * cos(_dir.y), -sin(_dir.y), cos(_dir.x) * cos(_dir.y))
		var eye := _aim + back * (_shell(back) + _away)
		# inside the walls and off the floor; out by the gates is allowed
		var z1 := 30.0 if absf(eye.x) < Hall.GATE.x - 0.6 else Hall.L - 0.7
		eye = Vector3(clampf(eye.x, -Hall.W + 0.9, Hall.W - 0.9), clampf(eye.y, 0.22, Hall.EAVE - 1.3), clampf(eye.z, -Hall.L + 0.6, z1))
		cam.global_transform = Transform3D(Basis.looking_at(_aim - eye, Vector3.UP), eye)
		cam.h_offset = -0.11 * eye.distance_to(_aim)      # clear of the card on the left
	else:
		cam.h_offset = 0.0
		var way := Vector3(float(Input.is_physical_key_pressed(KEY_A)) - float(Input.is_physical_key_pressed(KEY_D)), float(Input.is_physical_key_pressed(KEY_SPACE)) - float(Input.is_physical_key_pressed(KEY_CTRL)), float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_S)))
		lean = lean.move_toward((Basis(Vector3.UP, _look.x - _frame_yaw()) * way).limit_length(1.0) * Vector3(0.12, 0.08, 0.14), dt * 0.4)
		if seat == Player.Seat.DRIVER and way.z > 0.0 and not head_out(): lean = lean.move_toward(eyes()[seat][0] - BACK[kind][seat], dt * 0.8)
		var s: Array = eyes()[seat]
		var place: Vector3 = BACK[kind].get(seat, s[0]) if probe_eye == Vector3.INF else probe_eye
		# he may sit farther back than in a fight: that much he makes good on the first of his way
		if way_out > 0.0: place = climb.at(way_out) + (place - s[0]) * maxf(0.0, 1.0 - way_out * 4.0)
		var now := _frame_yaw()
		if not head_out(): _look.x = wrapf(_look.x + wrapf(now - _facing, -PI, PI), -PI, PI)
		_facing = now
		var f: Transform3D = g[s[1]].global_transform
		var d := Vector3(sin(_look.x) * cos(_look.y), sin(_look.y), cos(_look.x) * cos(_look.y))
		cam.global_transform = Transform3D(Basis.looking_at(d, Vector3.UP), f * (place + lean))
	_fov = lerpf(_fov, _want_fov, 1.0 - exp(-dt * 10.0))
	cam.fov = _fov


## The rack stands in the free part of the picture, to the right of the page.
func _see_bin(dt: float) -> void:
	var to := Vector3.ZERO
	var n := 0
	for c: Stowage.Cell in tank.loader.racks.cells: if c.bin == bin:
		to += c.at * Vector3(0, 0, 0.42)
		n += 1
	var k := 1.0 - exp(-dt * 5.0)
	_bin_eye = _bin_eye.lerp(LOOK[kind][bin] if probe_eye == Vector3.INF else probe_eye, k)
	_bin_aim = _bin_aim.lerp(to / n, k)
	cam.h_offset = 0.0
	var size_ := get_viewport().get_visible_rect().size
	var half := tan(deg_to_rad(_fov) * 0.5) * size_.x / size_.y
	var aside := atan(half * PAGE / size_.x)
	var at := Basis.looking_at(_bin_aim - _bin_eye, Vector3.UP)
	cam.global_transform = tank.global_transform * Transform3D(at * Basis(Vector3.UP, aside), _bin_eye)


func turn_gun(round_: float, lift: float) -> void:
	var yaw_ := wrapf(tank.turret_yaw + round_ * TURN, -PI, PI)
	var got := tank.hatches.pass_(tank.turret_yaw, tank.gun_pitch, yaw_, clampf(tank.gun_pitch + lift * LIFT, tank.elev_min(yaw_), tank.spec.elevMax))
	if tank.hatches.jam != "": say(Battle.blocked(tank.hatches.jam))
	tank.turret_yaw = got[0]
	tank.gun_pitch = maxf(got[1], tank.elev_min(tank.turret_yaw))
