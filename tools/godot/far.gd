extends SceneTree
## Writes godot/data/far.bin, the far shapes of both tanks (view/far.gd). To be run again whenever a model of them has changed:
## xvfb-run godot --path godot --script "$PWD/tools/godot/far.gd"
func _initialize() -> void:
	var all := {}
	Far.off = true
	for k: String in ["tiger", "t34"]:
		var t := Tank.new().setup(k, Ground.flat(0.0), 1)
		root.add_child(t)
		var v: Node3D = TigerView.new().setup(t) if k == "tiger" else T34View.new().setup(t)
		t.add_child(v)
		var was := 0
		var now := [0, 0, 0, 0]
		for n: Node in v.find_children("*", "GeometryInstance3D", true, false):
			if (n as GeometryInstance3D).layers != 2 or n.name == "barrel": continue         # a barrel is thin and long: it would break up
			var m: ArrayMesh = null
			if n is MeshInstance3D: m = (n as MeshInstance3D).mesh as ArrayMesh
			elif n is MultiMeshInstance3D: m = (n as MultiMeshInstance3D).multimesh.mesh as ArrayMesh
			var times: int = (n as MultiMeshInstance3D).multimesh.instance_count if n is MultiMeshInstance3D else 1
			if m == null: continue
			for o: ArrayMesh in [m, m.shadow_mesh] if m.shadow_mesh else [m]: for s in o.get_surface_count():
				var name_ := Far.key(o, s)
				if not all.has(name_) and o.surface_get_array_index_len(s) > 900: all[name_] = Far.make(o, s)
				if o != m: continue
				was += o.surface_get_array_index_len(s) / 3 * times
				var wide := 2 if o.surface_get_array_len(s) <= 65536 else 4
				var last := o.surface_get_array_index_len(s) / 3
				for i in 4:
					for q: Array in all.get(name_, []): if is_equal_approx(q[0], Far.CELLS[i]): last = (q[1] as PackedByteArray).size() / wide / 3
					now[i] += last * times
		print(k, " triangles ", was, " far off ", now)
	var f := FileAccess.open("res://data/far.bin", FileAccess.WRITE)
	f.store_buffer(var_to_bytes(all).compress(FileAccess.COMPRESSION_GZIP))
	f.close()
	print("far.bin ", FileAccess.get_file_as_bytes("res://data/far.bin").size())
	quit()
