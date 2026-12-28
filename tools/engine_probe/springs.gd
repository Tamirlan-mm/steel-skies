extends SceneTree
# 57 t on 16 springs: does it settle where the sums say, and how fast does it run?
var b: RigidBody3D; var k := 0; var pts := []; var K := 0.0; var C := 0.0; var t0 := 0; const REST := 0.75; const SAG := 0.10
func _initialize():
	var f := StaticBody3D.new(); var s := CollisionShape3D.new(); s.shape = WorldBoundaryShape3D.new(); f.add_child(s); root.add_child(f)
	b = RigidBody3D.new(); b.mass = 57000; var h := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(3.7, 1.0, 6.3); h.shape = bx; h.position.y = 0.6; b.add_child(h); b.position.y = 1.2; b.can_sleep = false; root.add_child(b)
	K = 57000 * 9.8 / 16.0 / SAG; C = 2 * 0.35 * sqrt(K * 57000 / 16.0)
	for i in 8: for sx in [-1.41, 1.41]: pts.append(Vector3(sx, 0.55, 1.449 - i * 0.414))
	t0 = Time.get_ticks_usec()
func _physics_process(_dt):
	var sp := b.get_world_3d().direct_space_state
	for p in pts:
		var w: Vector3 = b.global_transform * p; var up := b.global_basis.y
		var q := PhysicsRayQueryParameters3D.create(w, w - up * REST); q.exclude = [b.get_rid()]; var hit := sp.intersect_ray(q)
		if hit:
			var r := w - b.global_position; var v := (b.linear_velocity + b.angular_velocity.cross(r)).dot(up); var x: float = REST - w.distance_to(hit.position)
			b.apply_force(up * maxf(0, K * x - C * v), r)
	k += 1
	if k == 1200:
		var sag := REST - (b.global_transform * Vector3(0, 0.55, 0)).y
		print("sag at the springs' centre %.4f m (sum: %.3f), speed %.5f m/s, tilt %.3f deg, step %.3f ms" % [sag, SAG, absf(b.linear_velocity.y), rad_to_deg(acos(b.global_basis.y.y)), (Time.get_ticks_usec() - t0) / 1000.0 / k]); quit()
	return false
