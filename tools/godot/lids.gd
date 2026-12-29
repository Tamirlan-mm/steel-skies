extends SceneTree
## Turns the places found by lids.py into a table by corner number, as the game's own copy
## of the mesh counts them: assets/extra/{lids,seat,hatch,given,slide}.bin.
## godot --headless --path godot --script ../tools/godot/lids.gd -- <lids.json> [only=given]
func _initialize() -> void:
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	var a := OS.get_cmdline_user_args()
	for k: String in all: if a.size() < 2 or a[1] == "only=" + k.get_slice(" ", 2): _table(k.split(" "), all[k])
	quit()


func _table(what: PackedStringArray, d: Dictionary) -> void:
	var want := {}
	for k: String in d:
		var v: Array = d[k]
		for i in range(0, v.size(), 3): want[Vector3i((Vector3(v[i], v[i + 1], v[i + 2]) * 20000.0).round())] = int(k)
	var scene: Node = (load("res://assets/tiger/%s.glb" % what[0]) as PackedScene).instantiate()
	var mesh: Mesh = (scene.find_child(what[1], true, false) as MeshInstance3D).mesh
	var at: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var ids := PackedByteArray()
	ids.resize(1024 * ceili(at.size() / 1024.0))
	var n := {}
	var met := {}
	for i in at.size():
		var q := Vector3i((at[i] * 20000.0).round())
		for off: Vector3i in [Vector3i.ZERO, Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]:
			if want.has(q + off):
				ids[i] = want[q + off]
				met[q + off] = true
				n[ids[i]] = int(n.get(ids[i], 0)) + 1
				break
	print(what[1], ": corners ", at.size(), " in lids ", n, " places wanted ", want.size(), " met ", met.size())
	var to := ProjectSettings.globalize_path("res://assets/extra/%s.bin" % what[2])
	var f := FileAccess.open(to + ".new", FileAccess.WRITE)      # the old file may be shared with another copy of the game
	f.store_32(ids.size())
	f.store_buffer(ids.compress(FileAccess.COMPRESSION_ZSTD))
	f.close()
	DirAccess.rename_absolute(to + ".new", to)
	scene.free()
