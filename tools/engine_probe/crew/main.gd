extends Node3D
# One tank, two people on two machines, a third machine that owns the truth.
#   role host: physics. Takes orders per SEAT, sends the state 60 times a second.
#   role driver / gunner: sends only its own seat's orders, draws the state 100 ms late.
# Every packet is held back 50 ms each way (100 ms there and back), 2 % are lost.
const TICKS := 60 * 24
const HOLD := 3            # ticks one way = 50 ms
const LOSS := 0.02
const VIEW := 6            # ticks the picture runs behind the newest state
const SEATS := {"driver": ["throttle", "steer"], "gunner": ["yaw", "pitch", "fire"]}
var role := ""; var dir := ""
var peer := ENetMultiplayerPeer.new()
var tick := 0; var started := false
var seat_of := {}          # peer id -> seat
var orders := {"throttle": 0.0, "steer": 0.0, "yaw": 0.0, "pitch": 0.0, "fire": 0}
var line := []             # packets being held back
var log := []; var shots := []; var refused := 0
# host
var body: RigidBody3D; var pts := []; var K := 0.0; var C := 0.0; var tyaw := 0.0; var gpitch := 0.0; var fired := 0; var reload := 0.0
const REST := 0.75; const TARGET := Vector3(300, 2, 500)
# client
var snaps := {}; var newest := -1; var view := -1.0; var sent_fire := 0; var pressed_at := []; var seen_shot := []

func _ready():
	var a := OS.get_cmdline_user_args(); role = a[0]; dir = a[1]
	seed(hash(role))
	if role == "host":
		peer.create_server(5799, 4, 0, 0, 0); make_tank()
		multiplayer.peer_connected.connect(func(_i): pass)
	else: peer.create_client("127.0.0.1", 5799)
	multiplayer.multiplayer_peer = peer
	if role != "host": multiplayer.connected_to_server.connect(func(): take_seat.rpc_id(1, role))

@rpc("any_peer", "call_remote", "reliable")
func take_seat(s: String):
	if SEATS.has(s) and not seat_of.values().has(s): seat_of[multiplayer.get_remote_sender_id()] = s
	if seat_of.size() == 2: started = true

@rpc("any_peer", "call_remote", "unreliable_ordered")
func order(o: Dictionary): line.append([Engine.get_physics_frames() + HOLD, multiplayer.get_remote_sender_id(), o])

@rpc("authority", "call_remote", "unreliable")
func state(s: PackedFloat64Array): line.append([Engine.get_physics_frames() + HOLD, 1, s])

@rpc("authority", "call_remote", "reliable")
func over():
	write(); get_tree().quit()

func make_tank():
	var f := StaticBody3D.new(); var s := CollisionShape3D.new(); s.shape = WorldBoundaryShape3D.new(); f.add_child(s); add_child(f)
	body = RigidBody3D.new(); body.mass = 57000; body.can_sleep = false
	var h := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(3.7, 1.0, 6.3); h.shape = b; h.position.y = 0.6; body.add_child(h)
	body.position.y = 0.65; add_child(body)
	K = 57000 * 9.8 / 16.0 / 0.10; C = 2 * 0.35 * sqrt(K * 57000 / 16.0)
	for i in 8: for sx in [-1.41, 1.41]: pts.append(Vector3(sx, 0.55, 1.449 - i * 0.414))

func physics(dt: float):
	var sp := get_world_3d().direct_space_state; var up := body.global_basis.y
	for p in pts:
		var w: Vector3 = body.global_transform * p
		var q := PhysicsRayQueryParameters3D.create(w, w - up * REST); q.exclude = [body.get_rid()]; var hit := sp.intersect_ray(q)
		if not hit: continue
		var r := w - body.global_position; var v := body.linear_velocity + body.angular_velocity.cross(r)
		var load_ := maxf(0, K * (REST - w.distance_to(hit.position)) - C * v.dot(up))
		body.apply_force(up * load_, r)
		# the track under this wheel: pulls along, grips across, never more than the ground holds
		var fw := body.global_basis.z; var side := body.global_basis.x
		var want: float = orders.throttle * 7.0 - signf(p.x) * orders.steer * 1.6
		var f := fw * clampf((want - v.dot(fw)) * 57000 / 16.0 * 2.0, -9000, 9000) - side * v.dot(side) * 57000 / 16.0 * 4.0
		body.apply_force(f.limit_length(load_ * 0.8), hit.position - body.global_position)
	# the turret drive follows the gunner's order (world angles), at the Tiger's own rate
	var hull := atan2(body.global_basis.z.x, body.global_basis.z.z)
	tyaw += clampf(wrapf(orders.yaw - hull - tyaw, -PI, PI), -1.1 * dt, 1.1 * dt); gpitch += clampf(orders.pitch - gpitch, -0.3 * dt, 0.3 * dt)
	reload = maxf(0, reload - dt)
	if orders.fire > fired and reload <= 0:
		fired = orders.fire; reload = 2.0; shots.append([tick, fired])

func pack() -> PackedFloat64Array:
	var q := body.global_basis.get_rotation_quaternion(); var p := body.global_position
	return PackedFloat64Array([tick, p.x, p.y, p.z, q.x, q.y, q.z, q.w, tyaw, gpitch, fired])

func _physics_process(dt):
	var now := Engine.get_physics_frames(); var keep := []
	for m in line:
		if m[0] > now: keep.append(m)
		elif role == "host":
			for k in m[2]:   # a seat moves only what belongs to it
				if SEATS.get(seat_of.get(m[1], ""), []).has(k): orders[k] = m[2][k]
				else: refused += 1
		else:
			snaps[int(m[2][0])] = m[2]; newest = maxi(newest, int(m[2][0]))
	line = keep
	if role == "host":
		if not started: return
		physics(dt); tick += 1; var s := pack(); log.append(Array(s))
		if randf() > LOSS: for id in seat_of: state.rpc_id(id, s)
		if tick == TICKS: over.rpc(); write(); await get_tree().create_timer(0.5).timeout; get_tree().quit()
		return
	if newest < 0: return
	# the picture: a steady clock behind the newest state, holes bridged between neighbours
	view = float(newest - VIEW) if view < 0 else view + 1.0 + clampf((newest - VIEW - view) * 0.05, -0.05, 0.05)
	var a := int(floor(view)); var b := a + 1
	while a > view - 20 and not snaps.has(a): a -= 1
	while b < view + 20 and not snaps.has(b): b += 1
	if not (snaps.has(a) and snaps.has(b)): return
	var k := (view - a) / float(b - a); var A: PackedFloat64Array = snaps[a]; var B: PackedFloat64Array = snaps[b]
	var pos := Vector3(A[1], A[2], A[3]).lerp(Vector3(B[1], B[2], B[3]), k); var q := Quaternion(A[4], A[5], A[6], A[7]).slerp(Quaternion(B[4], B[5], B[6], B[7]), k)
	log.append([view, pos.x, pos.y, pos.z, q.x, q.y, q.z, q.w, lerp_angle(A[8], B[8], k), lerpf(A[9], B[9], k), A[10]])
	for i in range(seen_shot.size(), int(A[10])): seen_shot.append(now)
	var t := now / 60.0
	if role == "driver":
		order.rpc_id(1, {"throttle": 1.0 if fmod(t, 12.0) < 9.0 else -0.4, "steer": sin(t * 0.7), "yaw": 3.0})  # the last one is not his to give
	else:
		var d := TARGET - pos; var f := int(t / 4.0)
		if f > sent_fire: sent_fire += 1; pressed_at.append(now)
		order.rpc_id(1, {"yaw": atan2(d.x, d.z), "pitch": 0.004, "fire": sent_fire})

func write():
	var f := FileAccess.open(dir + "/" + role + ".json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"log": log, "shots": shots, "refused": refused, "pressed": pressed_at, "seen": seen_shot}, "", false, true))
