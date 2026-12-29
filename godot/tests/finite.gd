extends SceneTree
## Does the tank ever lose its place? It stands, fires all its rounds off, is driven about and turned, and every number that
## holds it up must stay a number. The first tick where one does not is printed with the ten before it.
##   godot --headless --path godot --fixed-fps 60 --script res://tests/finite.gd -- <tiger|t34> <seed> [seconds] [still] [few]

var own: Tank
var log_: Array[String] = []
var broke := ""
var ticks := 0


func _initialize() -> void: _run()


static func ends(t: Tank) -> bool:
	return t.transform.is_finite() and t.linear_velocity.is_finite() and t.angular_velocity.is_finite() and is_finite(t.speed) and is_finite(t.revs) and is_finite(t.wheel) and t.floor_.is_finite() and is_finite(t.gun_pitch) and is_finite(t.turret_yaw) and is_finite(t.accel_now)


func line(t: Tank) -> String:
	return "%d %s | at %s v %s w %s | speed %f slope %f bearing %f floor %s | revs %f gear %d wheel %f heat %f | %s | gun %f yaw %f | %s" % [ticks, t.id, t.position, t.linear_velocity, t.angular_velocity, t.speed, t.slope, t.bearing, t.floor_, t.revs, t.gear, t.wheel, t.engine_heat, t.basis, t.gun_pitch, t.turret_yaw, t.wheels.map(func(w: Dictionary) -> Array: return [snappedf(w.d, 0.001), w.was])]


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var kind := a[0] if a.size() > 0 else "t34"
	var n := int(a[1]) if a.size() > 1 else 1
	var secs := float(a[2]) if a.size() > 2 else 200.0
	var still := "still" in a
	root.disable_3d = true
	RenderingServer.render_loop_enabled = false
	var m: Node = load("res://main.gd").new()
	m.set("rehearsal", false)
	m.set("straight", true)
	seed(n)
	root.add_child(m)
	(m.get("menu") as Menu).tank = kind
	# few rounds, in far racks, as tests/stow.gd lays them
	if "few" in a: (m.get("menu") as Menu).racks[kind] = {"gun": "AP", "bustle": range(15).map(func(_i: int) -> String: return "HE"), "f1": range(5).map(func(_i: int) -> String: return "AP")}
	while m.get("battle") == null or m.get("hud") == null or m.get("_busy"): await process_frame
	seed(n)
	var b: Battle = m.get("battle")
	b.bots.clear()
	own = b.own
	if own.id != kind: print("другой танк: ", own.id)
	for q: Tank in b.foes: q.orders = Orders.new()
	var tanks: Array = [own] + b.foes
	var clock := 0.0
	var shots := [0]
	own.fired.connect(func(_r: Dictionary) -> void: shots[0] += 1)
	while clock < secs:
		await physics_frame
		clock += 1.0 / 120.0
		ticks += 1
		for t: Tank in tanks:
			if t == own: log_.append(line(t))
			if not ends(t):
				broke = t.id
				print("НЕ ЧИСЛО на тике %d (%.1f с), выстрелов %d" % [ticks, clock, shots[0]])
				if t != own: print(line(t))
				for l in log_.slice(-6): print(l)
				quit(1)
				return
		if log_.size() > 400: log_ = log_.slice(-10)
		if own.can_fire(): own.try_fire()
		if int(own.ammo.get("AP", 0)) == 0: own.orders.shell = "HE"
		if not still and ticks % 240 == 0:
			own.orders.throttle = [1.0, 1.0, 0.0, -1.0, 0.4][randi() % 5]
			own.orders.steer = [0.0, 0.0, 1.0, -1.0, 0.5][randi() % 5]
	# time that stands still goes on in the middle of a tick, as when a film is cut short
	for i in 8:
		Engine.time_scale = 0.0
		paused = true
		for k in 3: await process_frame
		await physics_frame
		Engine.time_scale = 1.0
		paused = false
		for k in 3: await physics_frame
		for t: Tank in tanks:
			if ends(t): continue
			print("НЕ ЧИСЛО после остановки времени: ", line(t))
			quit(1)
			return
	print("%s, зерно %d: %d тиков, выстрелов %d, всё числа" % [kind, n, ticks, shots[0]])
	quit(0)
