extends SceneTree
## What a wall does to a round: logs and boards let a solid one through once and are told of once,
## stone stops it, and a high explosive one bursts on either.
## godot --headless --path godot --script res://tests/walls.gd
func _initialize() -> void:
	var bad := 0
	for q: Array in [["AP", false, 2, 0], ["AP", true, 0, 1], ["HE", false, 0, 1], ["HE", true, 0, 1]]:
		var sc := Scenery.new()
		sc.add_solid(Transform3D(Basis(), Vector3(0, 2, 40)), Vector3(3, 2, 5), q[1])
		sc.add_solid(Transform3D(Basis(Vector3.UP, 0.4), Vector3(0, 2, 70)), Vector3(3, 2, 5), q[1])
		var g := Ground.flat()
		var s := Shells.new()
		s.scenery = sc
		s.ground = g
		var told := {"wood": 0, "wall": 0}
		s.impact.connect(func(kind: String, _i: Dictionary) -> void: told[kind] = int(told.get(kind, 0)) + 1)
		var spec: Dictionary = Spec.of("tiger")
		var way := s.fire({"pos": Vector3(0, 2, 0), "dir": Vector3(0, 0.002, 1).normalized(), "shell": spec.shells[q[0]], "type": q[0], "shooter": null})
		for i in 30: s.step(1.0 / 120.0)
		var far: float = way.pos.z
		var ok: bool = told.wood == q[2] and told.wall == q[3] and (far > 100.0) == (q[3] == 0)
		if not ok: bad += 1
		print("%s %s в %s: дерево %d, стена %d, дошёл до %.0f м" % ["  ок  " if ok else " МИМО ", q[0], "камень" if q[1] else "брёвна", told.wood, told.wall, far])
	quit(bad)
