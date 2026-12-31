class_name Steps extends RefCounted
## The way to the next fight, one step after another: the files are read beside the game, the rest is done in pieces, and in
## between a picture is drawn that says how far it has got (TablePages.got).

const LONG := 24                 ## ms without a picture that nobody minds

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


func done() -> void: _held.clear()
