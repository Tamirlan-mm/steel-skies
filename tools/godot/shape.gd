extends SceneTree
## First half of tools/godot/shape.py: writes out the triangles of the armour as the game shows
## it, each part in the frame it moves with, for shape.py to clean and thin.
##   godot --headless --path godot --script ../tools/godot/shape.gd -- <folder>
const ARMOUR := {
	"tiger": {"hull": ["hull", "lid_driver", "lid_radio", "hull_mg", "deck", "deck_hatch"], "turret": ["turret", "cupola_lid", "loader_lid", "escape_lid"], "gun": ["mantlet"]},
	"t34": {"hull": ["hull", "lid_driver", "lid_floor", "hull_mg", "deck", "deck_hatch", "rear", "rear_hatch"], "turret": ["turret", "cupola_ring", "cupola_lid", "loader_lid"], "gun": ["mantlet"]},
}


func _initialize() -> void: _run()


func _run() -> void:
	await process_frame
	var to := OS.get_cmdline_user_args()[0]
	for id: String in ARMOUR:
		var t := Tank.new().setup(id, Ground.flat(0.0), 1)
		t.freeze = true
		root.add_child(t)
		t.place(0, 0, 0)
		var v: Node3D = (TigerView.new() if id == "tiger" else T34View.new()).setup(t)
		t.add_child(v)
		await process_frame
		await process_frame
		var frames := {"hull": t.global_transform, "turret": t.turret_transform(), "gun": t.gun_transform()}
		print(id, " turret: sim ", t.transform.affine_inverse() * t.turret_transform().origin, " view ", t.transform.affine_inverse() * v.frames.turret.global_position, "; gun: sim ", t.transform.affine_inverse() * t.gun_transform().origin, " view ", t.transform.affine_inverse() * v.frames.gun.global_position)
		for f: String in ARMOUR[id]:
			for part: String in ARMOUR[id][f]:
				var o := v.nodes[f].get_node(part) as MeshInstance3D
				# laid by the frames of the picture, which turn about the model's own axes
				var x: Transform3D = (v.frames[f] as Node3D).global_transform.affine_inverse() * o.global_transform
				var out := PackedFloat32Array()
				for p: Vector3 in o.mesh.get_faces():
					var w := x * p
					out.append_array([w.x, w.y, w.z])
				var file := FileAccess.open("%s/%s_%s_%s.f32" % [to, id, f, part], FileAccess.WRITE)
				file.store_buffer(out.to_byte_array())
	quit()
