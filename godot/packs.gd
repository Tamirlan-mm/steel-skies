class_name Packs
## The models, land and sounds come in packs of their own, so that a new version of the game is a small file.


## Mounts what lies in these folders. What is there first stays: the game's own files before all, a folder's before the
## next one's, and land_village.pck before land.pck, for a longer name is the newer piece of the same thing.
static func mount(dirs: Array) -> void:
	var at := {}
	for dir: String in dirs:
		if not DirAccess.dir_exists_absolute(dir): continue
		for f in DirAccess.get_files_at(dir): if f.ends_with(".pck") and not at.has(f): at[f] = dir.path_join(f)
	var names := at.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return a.get_basename() + "~" < b.get_basename() + "~")
	for f: String in names: ProjectSettings.load_resource_pack(at[f], false)
