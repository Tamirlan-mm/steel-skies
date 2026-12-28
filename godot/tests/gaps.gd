extends SceneTree
## Looks at the Tiger from all round with rays and finds where the armour can be seen
## through: a ray must not end on a plug, or on the back of a plate.
## godot --headless --path godot --fixed-fps 60 --script res://tests/gaps.gd -- <pose 0-4> [list] [bare]
const ROUND := 24
const UP := [-4.0, 6.0, 20.0, 34.0, 48.0, 64.0]
const POSES := [[0.0, 0.0], [0.6, 0.0], [0.0, 17.0], [0.0, -6.5], [-1.2, 8.0]]     ## turret rad, gun deg
const STEP := 0.045

func _initialize() -> void: _run()

func _run() -> void:
	await process_frame
	Player.bind()
	var h := Hangar.new()
	root.add_child(h)
	h.setup()
	await process_frame
	var v: TigerView = h.view
	var tm := {}
	for k: String in v.parts:
		var o: Node = v.parts[k]
		if o is MeshInstance3D and o.is_visible_in_tree(): tm[k] = [o, o.mesh.generate_triangle_mesh(), o.mesh.get_faces()]
	var args := OS.get_cmdline_user_args()
	var list := args.has("list")
	if args.has("bare"): for k: String in ["seal_gun", "seal_turret"]: tm.erase(k)
	var all := 0
	var bad := {}
	for pose: Array in [POSES[int(args[0])]]:
		v.frames.turret.rotation.y = pose[0]
		v.frames.gun.rotation.x = -deg_to_rad(pose[1])
		var seen := {}
		var turret: Transform3D = v.frames.turret.global_transform
		# the turret and the ring under it, from 30 m
		var boxes := []
		for k: String in tm:
			var o: Node3D = tm[k][0]
			var g := o.global_transform
			boxes.append([k, g * o.get_aabb(), g.affine_inverse(), g, tm[k][1], tm[k][2]])
		for a in ROUND:
			for e: float in UP:
				var yaw := TAU * a / ROUND
				var p := deg_to_rad(e)
				var d := -Vector3(sin(yaw) * cos(p), sin(p), cos(yaw) * cos(p))
				var side := d.cross(Vector3.UP).normalized()
				var top := side.cross(d)
				var mid := turret.origin + Vector3(0, 0.35, 0) + turret.basis * Vector3(0, 0, 0.25)
				var rows := int(1.0 / STEP)
				var cols := int(3.4 / STEP)
				for r in rows:
					for c in cols:
						var from := mid - d * 12.0 + side * ((c + 0.5) * STEP - 1.7) + top * ((r + 0.5) * STEP * 1.6 - 0.8)
						var best := INF
						var who := ""
						var back := false
						var at := Vector3()
						for b: Array in boxes:
							if (b[1] as AABB).intersects_ray(from, d) == null: continue
							var inv: Transform3D = b[2]
							var hit: Dictionary = (b[4] as TriangleMesh).intersect_ray(inv * from, (inv.basis * d).normalized())
							if hit.is_empty(): continue
							var w: Vector3 = (b[3] as Transform3D) * (hit.position as Vector3)
							var l := from.distance_to(w)
							if l >= best: continue
							best = l
							who = b[0]
							at = w
							var f: int = hit.face_index
							var q: PackedVector3Array = b[5]
							back = ((b[3] as Transform3D).basis * (q[f * 3 + 2] - q[f * 3]).cross(q[f * 3 + 1] - q[f * 3])).dot(d) > 0.0
						if best == INF: continue
						all += 1
						if back or who.begins_with("plug"):
							var t := (turret.affine_inverse() if who != "hull" else Transform3D()) * at
							var key := "%s%s %s" % [who, " back" if back else "", t.snapped(Vector3(0.2, 0.1, 0.2))]
							if not seen.has(key): seen[key] = [0, e, rad_to_deg(yaw), t]
							seen[key][0] += 1
		var n := 0
		for k: String in seen: n += seen[k][0]
		bad[str(pose)] = n
		print("pose ", pose, ": ", n)
		var ks := seen.keys()
		ks.sort_custom(func(x: String, y: String) -> bool: return seen[x][0] > seen[y][0])
		for k: String in ks.slice(0, 14 if list else 4): print("   ", seen[k][0], "  ", k, "  up ", seen[k][1], " round ", int(seen[k][2]), "  ", (seen[k][3] as Vector3).snapped(Vector3.ONE * 0.001))
	print("gaps: ", bad.values().reduce(func(x: int, y: int) -> int: return x + y, 0), " of ", all)
	quit()
