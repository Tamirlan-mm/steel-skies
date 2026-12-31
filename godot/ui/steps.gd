class_name Steps extends RefCounted
## The way to the next fight, one step after another: the files are read beside the game, the rest is done in pieces, and in
## between a picture is drawn that says how far it has got (TablePages.got).

const LONG := 24                 ## ms without a picture that nobody minds

const ELSEWHERE := ["desk_", "hall", "hangar"]      ## shaders no fight needs

var main: Node
var _held: Array = []            ## what has been read, till all of it is in use
var _since := Time.get_ticks_msec()


func _init(m: Node) -> void: main = m


## A step begins at that share of the whole way.
func at(share: float, line: int) -> void:
	main.table.got(share, line)
	if Time.get_ticks_msec() - _since < LONG: return
	await main.get_tree().process_frame
	_since = Time.get_ticks_msec()


## Reads all that lies in these folders of assets, several files at a time.
func fetch(dirs: Array, from: float, to: float) -> void:
	var all: PackedStringArray = []
	for d: String in dirs:
		for f: String in ResourceLoader.list_directory("res://assets/%s/" % d):
			if f.get_extension() in ["png", "webp"] and Gfx.drop > 0: continue       # these come smaller than they are (Gfx.tex)
			if f.get_extension() in ["png", "webp", "glb", "hdr"]: all.append("res://assets/%s/%s" % [d, f])
	var left: PackedStringArray = []
	for f: String in all: if ResourceLoader.load_threaded_request(f) == OK: left.append(f)
	var many := maxi(1, left.size())
	while not left.is_empty():
		var still: PackedStringArray = []
		for f: String in left:
			if ResourceLoader.load_threaded_get_status(f) == ResourceLoader.THREAD_LOAD_IN_PROGRESS: still.append(f)
			else: _held.append(ResourceLoader.load_threaded_get(f))
		left = still
		main.table.got(lerpf(from, to, 1.0 - float(left.size()) / many), 0)
		await main.get_tree().process_frame
	_since = Time.get_ticks_msec()


## The shaders of the fight, one by one. The first time on a machine each has to be translated for its video card, seconds in
## all, and that is not done when a shader is read but when the first thing is to be painted with it. So a scrap of cloth is
## painted with each, in a room nobody sees; from then on the translations lie on the disk.
func paint(from: float, to: float) -> void:
	if DisplayServer.get_name() == "headless": return
	var tell := OS.has_environment("WITH_TEST")
	var all: Array[ShaderMaterial] = []
	for f: String in ResourceLoader.list_directory("res://shaders/"):
		if f.get_extension() != "gdshader" or ELSEWHERE.any(func(s: String) -> bool: return f.begins_with(s)): continue
		var s: Shader = load("res://shaders/" + f)
		if s.get_mode() != Shader.MODE_SPATIAL: continue
		var m := ShaderMaterial.new()
		m.shader = s
		all.append(m)
	var room := RenderingServer.scenario_create()
	var box := BoxMesh.new()
	var st := SurfaceTool.new()
	st.create_from(box, 0)
	st.generate_tangents()
	var cloth := st.commit()
	var scraps: Array[RID] = []
	for i in all.size():
		main.table.got(lerpf(from, to, float(i) / all.size()), 0)
		var o := RenderingServer.instance_create2(cloth.get_rid(), room)
		RenderingServer.instance_geometry_set_material_override(o, all[i].get_rid())
		scraps.append(o)
		var t := Time.get_ticks_msec()
		await main.get_tree().process_frame
		if tell and Time.get_ticks_msec() - t > 40: print("     shader %s %d ms" % [all[i].shader.resource_path.get_file(), Time.get_ticks_msec() - t])
	for o: RID in scraps: RenderingServer.free_rid(o)
	RenderingServer.free_rid(room)
	_since = Time.get_ticks_msec()


func done() -> void: _held.clear()
