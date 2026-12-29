extends SceneTree
## Packs of raw and imported files, cut so that none is over so many megabytes (GitHub takes no file over 100).
## godot --headless --path godot --script "$PWD/tools/godot/parts.gd" -- <folder to put them> <megabytes> <name>=<file or folder under assets>[,<more>] ...
## A name that needs more than one pack gets them as name_1, name_2 ... The game mounts all it finds in "data", in the
## order of their names, and what comes later stands in place of what came before.

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var most := int(a[1]) * 1000000
	var bad := 0
	for job in a.slice(2):
		var name_ := job.get_slice("=", 0)
		var files: Array[PackedStringArray] = []        # what must lie together: the path in the pack and where it is taken from
		for p in job.get_slice("=", 1).split(","): bad += _find("res://assets/" + p, files)
		var parts: Array = [[0, []]]
		for f in files:
			var size := 0
			for path in f: size += FileAccess.get_file_as_bytes(path).size() if size == 0 and path.ends_with(".import") else _size(path)
			if int(parts[-1][0]) + size > most and not (parts[-1][1] as Array).is_empty(): parts.append([0, []])
			parts[-1][0] = int(parts[-1][0]) + size
			(parts[-1][1] as Array).append(f)
		for i in parts.size():
			var to := "%s/%s%s.pck" % [a[0], name_, "" if parts.size() == 1 else "_%d" % (i + 1)]
			var pack := PCKPacker.new()
			if pack.pck_start(to) != OK: bad += 1
			for f: PackedStringArray in parts[i][1]:
				for path in f: if pack.add_file(path, path) != OK: bad += 1
			if pack.flush() != OK: bad += 1
			print("%-14s %4d files %6.1f MB" % [to.get_file(), (parts[i][1] as Array).size(), _size(to) / 1e6])
	print("parts: ", "ok" if bad == 0 else "%d wrong" % bad)
	quit(1 if bad else 0)


func _size(path: String) -> int:
	var f := FileAccess.open(path, FileAccess.READ)
	return f.get_length() if f else 0


func _find(p: String, out: Array[PackedStringArray]) -> int:
	if DirAccess.dir_exists_absolute(ProjectSettings.globalize_path(p)):
		var bad := 0
		for d in DirAccess.get_directories_at(p): bad += _find(p + "/" + d, out)
		for f in DirAccess.get_files_at(p): if not f.ends_with(".import"): bad += _find(p + "/" + f, out)
		return bad
	if not FileAccess.file_exists(p + ".import"):
		if not FileAccess.file_exists(p):
			printerr("parts: no file ", p)
			return 1
		out.append(PackedStringArray([p]))
		return 0
	var c := ConfigFile.new()
	c.load(p + ".import")
	var importer: String = c.get_value("remap", "importer", "")
	if importer == "keep" or importer == "skip":
		out.append(PackedStringArray([p, p + ".import"] if importer == "keep" else []))
		return 0
	var made := PackedStringArray([p + ".import"])
	for k in c.get_section_keys("remap"):
		if k == "path" or k == "path.s3tc" or k == "path.bptc": made.append(str(c.get_value("remap", k)))
	if made.size() < 2 or not FileAccess.file_exists(made[1]):
		printerr("parts: not imported: ", p)
		return 1
	out.append(made)
	return 0
