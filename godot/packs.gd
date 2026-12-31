class_name Packs
## The models, land and sounds come in packs of their own, so that a new version of the game is a small file.


## Mounts what lies in these folders. What is there first stays: the game's own files before all, a folder's before the
## next one's, and land_village.pck before land.pck, for a longer name is the newer piece of the same thing.
static func mount(dirs: Array) -> void: for f: String in find(dirs): take(f)


## A plain file that lies among the packs taken so far, or "".
static func beside(f: String) -> String:
	for p in _in: if FileAccess.file_exists(p.get_base_dir().path_join(f)): return p.get_base_dir().path_join(f)
	return ""


## One of them; never the same twice.
static func take(f: String) -> void:
	if f in _in: return
	_in.append(f)
	ProjectSettings.load_resource_pack(f, false)

static var _in: PackedStringArray = []


## Where they may lie: beside the game, where --data= says, or in the folder of an older version of it.
static func homes() -> Array:
	var home := OS.get_executable_path().get_base_dir()
	var dirs := [home.path_join("data")]
	for a in OS.get_cmdline_user_args(): if a.begins_with("--data="): dirs = [a.trim_prefix("--data=")]
	var up := home.get_base_dir()
	for d: String in DirAccess.get_directories_at(up):
		if d.begins_with("Tiger131"): dirs.append(up.path_join(d).path_join("data"))
	return dirs


## All of them in the order in which they are to be mounted.
static func find(dirs: Array) -> Array:
	var at := {}
	for dir: String in dirs:
		if not DirAccess.dir_exists_absolute(dir): continue
		for f in DirAccess.get_files_at(dir): if f.ends_with(".pck") and not at.has(f): at[f] = dir.path_join(f)
	var names := at.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return a.get_basename() + "~" < b.get_basename() + "~")
	return names.map(func(f: String) -> String: return at[f])
