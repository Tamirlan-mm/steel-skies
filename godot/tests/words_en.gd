extends SceneTree
## Which words of the game have no English yet? Reads every .gd and .json that can reach the player and asks Tongue.
## One line for each: where it stands and the Russian. What stays Russian on purpose is listed in data/words_en.json
## under "stays", what never reaches the player here in ASIDE. Godot --headless --script res://tests/words_en.gd [-- all]

## files and lines nobody reads in the game: [file, what stands in the line, why]
const ASIDE := [
	["battle/bench.gd", "", "the measuring report, for the author"],
	["battle/black_box.gd", "", "the log of a crash, for the author"],
	["battle/drill.gd", "", "a rehearsal for tests"],
	["view/effects.gd", "view.NAME", "compared, not shown"],
	["ui/tongue.gd", "", "the seams themselves"],
	["ui/desk/pages_bits.gd", "_places", "how a Russian staff wrote places"],
	["data/papers/malinava.json", "about", "a word to the author"],
]
const FOLDERS := ["battle", "hangar", "net", "sim", "ui", "ui/desk", "ui/battle", "view"]

var bad := 0


func _init() -> void:
	Tongue.to = Tongue.EN
	var files: Array = ["main.gd", "packs.gd"]
	for d: String in FOLDERS: for f: String in DirAccess.get_files_at("res://" + d): if f.ends_with(".gd"): files.append(d + "/" + f)
	for d: String in ["data", "data/chapters", "data/papers"]: for f: String in DirAccess.get_files_at("res://" + d): if f.ends_with(".json") and f != "words_en.json": files.append(d + "/" + f)
	var n := 0
	for f: String in files:
		var text := FileAccess.get_file_as_string("res://" + f)
		for l: Array in (literals(text) if f.ends_with(".gd") else values(text)):
			if not Tongue.has_russian(l[1]) or _aside(f, text.get_slice("\n", l[0] - 1)): continue
			n += 1
			_ask(f, l[0], l[1])
			# the film says "Upper fuel tank" of what is called "Upper fuel tank, left"
			if f.begins_with("data/anatomy") and "," in l[1]: _ask(f, l[0], (l[1] as String).get_slice(",", 0), true)
	_twice()
	print("%d Russian texts, without English: %d" % [n, bad])
	quit(1 if bad > 0 else 0)


func _aside(f: String, line: String) -> bool:
	return ASIDE.any(func(a: Array) -> bool: return a[0] == f and (a[1] == "" or a[1] in line))


func _ask(f: String, line: int, s: String, whole := false) -> void:
	var say := sample(s)
	if Tongue.stays(s) != "": return
	if Tongue.knows(say):
		if Array(OS.get_cmdline_user_args()).has("all"): print("ok   %s:%d\t%s\t%s" % [f, line, s.c_escape(), Tongue.say(say).c_escape()])
		return
	if not whole and Tongue.part_of_key(s): return
	bad += 1
	print("%s:%d\t%s" % [f, line, s.c_escape()])


## With something in its places.
static func sample(s: String) -> String:
	s = RegEx.create_from_string("\\{-?\\d+,-?\\d+\\}").sub(s, "квадрат 1010", true)
	for a: Array in [["%[-+0-9.]*s", "Tiger"], ["%[-+0-9]*d", "7"], ["%[-+0-9.]*f", "1.5"], ["%%", "%"]]: s = RegEx.create_from_string(a[0]).sub(s, a[1], true)
	return s


## [line, text] of every string in a script; not of its comments.
static func literals(t: String) -> Array:
	var out: Array = []
	var line := 1
	var i := 0
	while i < t.length():
		var c := t[i]
		if c == "\n": line += 1
		elif c == "#": 
			while i < t.length() and t[i] != "\n": i += 1
			continue
		elif c == "\"":
			var from := i + 1
			i += 1
			while t[i] != "\"": i += 2 if t[i] == "\\" else 1
			out.append([line, t.substr(from, i - from).replace("\\u00a0", "\u00a0").c_unescape()])
		i += 1
	return out


static func values(t: String) -> Array:
	var out: Array = []
	var line := 0
	var re := RegEx.create_from_string("\"((?:[^\"\\\\]|\\\\.)*)\"(\\s*:)?")
	for l: String in t.split("\n"):
		line += 1
		for m: RegExMatch in re.search_all(l): if m.get_string(2) == "": out.append([line, m.get_string(1).replace("\\u00a0", "\u00a0").c_unescape()])
	return out


## The same Russian with two sorts of English: the later one would win unseen.
func _twice() -> void:
	var had := {}
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Tongue.FILE))
	for part: String in book: if part != "stays": for k: String in book[part]:
		var p := Tongue._plain(k)
		if had.has(p) and had[p].to_lower() != book[part][k].to_lower():
			bad += 1
			print("two sorts of English for \"%s\": %s | %s" % [k, had[p], book[part][k]])
		had[p] = book[part][k]
		if k.count("%s") + k.count("%d") > 0 and Tongue.has_russian(book[part][k]):
			bad += 1
			print("Russian letters in the English of \"%s\"" % k)
