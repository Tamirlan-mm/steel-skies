extends SceneTree
## A blow on the armour: for how long can nobody aboard do anything, and does all of it stop and come back? The same for
## whoever sits there, for it is the tank that does not obey.
##   godot --headless --path godot --fixed-fps 60 --script res://tests/numb.gd

var bad := 0


func _initialize() -> void: _run()


func ok(what: String, yes: bool) -> void:
	if not yes: bad += 1
	print("  ok    " if yes else "  WRONG ", what)


func hold(s: float) -> void: for i in int(s * 120.0): await physics_frame


func _run() -> void:
	await process_frame
	var x := 0.0
	for id: String in ["tiger", "t34"]:
		for q: Array in [["ricochet", 0.3, 0.7], ["nonpen", 1.2, 1.9], ["pen", 3.2, 4.8]]:
			var t := Tank.new().setup(id, Ground.flat(), 7)
			t.bound = 1e9
			root.add_child(t)
			t.place(x, 0, 0)
			x += 60.0
			var shots := [0]
			t.fired.connect(func(_r: Dictionary) -> void: shots[0] += 1)
			await hold(3.0)
			var o := t.orders
			t.reload = 1.0
			t.vitals.shaken(q[0], 88.0)
			o.throttle = 1.0
			o.aim = t.position + Vector3(800, 2, 0)
			o.fire = true
			o.coax = true
			o.smoke = true
			var yaw := t.turret_yaw
			var at := t.position
			var left := t.reload
			var belt := t.mg_ammo
			var smoke: int = t.vitals.kit.smoke
			var secs := 0.0
			var still := true
			while t.vitals.numb > 0.0 and secs < 9.0:
				still = still and absf(t.turret_yaw - yaw) < 0.002 and t.position.distance_to(at) < 0.1 and t.reload == left and shots[0] == 0 and t.mg_ammo == belt and t.vitals.kit.smoke == smoke
				await physics_frame
				secs += 1.0 / 120.0
			ok("%s, %s: out for %.1f s" % [id, q[0], secs], secs > q[1] and secs < q[2])
			ok("%s, %s: nothing goes meanwhile, neither gun, tracks, loader nor smoke" % [id, q[0]], still)
			t.vitals.shaken(q[0], 88.0)
			ok("%s, %s: the next one soon after holds them half as long (%.2f s)" % [id, q[0], t.vitals.numb], absf(t.vitals.numb - secs * 0.5) < 0.05)
			while t.vitals.numb > 0.0: await physics_frame
			o.aim = t.position + Vector3(800, 2, 0)
			await hold(4.0)
			ok("%s, %s: and then it all goes again (turret %.2f, %.1f m, %d shot)" % [id, q[0], t.turret_yaw - yaw, t.position.distance_to(at), shots[0]], absf(t.turret_yaw - yaw) > 0.1 and t.position.distance_to(at) > 0.5 and shots[0] > 0 and t.mg_ammo < belt)
			t.queue_free()
	print("numb: bad %d" % bad)
	quit(bad)
