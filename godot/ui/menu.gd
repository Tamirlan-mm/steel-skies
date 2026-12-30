class_name Menu extends Control
## What the player has set and where it is kept, and the sheet with all of it that lies over a fight or
## a hangar that stands still. What stands on the sheet is written in ui/desk/pages_settings.gd.

signal go_on
signal again
signal home                 ## to the hangar
signal table                ## to the papers
signal changed
signal free
signal translated           ## another language: what lies there is written anew
signal other                ## the other way to the video card is wanted

const MOST := 5
const FILE := "user://settings.cfg"
const SIDE := {"tiger": "de", "t34": "ru"}
const KEYS := {"show_fps": "fps"}       ## what has another name in the file
const ALL := ["sens", "sound", "music", "quality", "show_fps", "speech", "foes", "skill", "tank", "shake", "ring", "flash", "films", "night", "own_film", "driver", "racks", "done", "changes", "whose", "nick", "hud", "tips", "letters", "tongue"]
var sens := 1.0
var sound := 0.8
var music := 0.35           ## the gramophone at the table and in the hangar; 0: silent
var quality := 2            ## 0 fast, 1 middle, 2 best
var show_fps := true
var tank := "tiger"         ## which of the two is ours in the next fight; the other one is the enemy
var foes := 1               ## how many stand against us there
var skill := 1              ## how good the enemy's crews are, 0..2 (Crew.LEVEL)
var shake := 1.0            ## how much of the jolts the eye is given
var ring := 1.0             ## deafness and ringing after a hit: for those whose ears ring anyway
var flash := true           ## the white flash of a round coming in
var racks := {}             ## tank -> what lies where in it (Stowage.laid) and "gun"; a tank that is not in it is filled as usual
var films := 0              ## the kill cam: after every tank, only at the end, never
static var drives := OS.get_name() == "Windows"      ## only there he can choose the way to the card; a test sets it anywhere
var night := 5.0            ## s it stays dark after the death of the man who is played
var own_film := true        ## then he sees what killed him
var driver := 1             ## how the picture gets to the card: Vulkan, or DirectX 12 (the first choice: under Vulkan the card's driver fell over three times); from the next start
var nick := ""              ## what the others see him by when they play together
var done := {}               ## the campaign: chapter -> {side: which end he came to, "stars": {side: the most he had}}
var changes := 0            ## how often he may take another tank in a day of the campaign: the place in Switch.CHOICES
var speech := 0            ## the crew speaks as it did (German in the Tiger, Russian in the T-34), always Russian, or only in letters
var hud := 0                ## in the fight: only the crew's voice, or the plan in its corner too (Hud.always)
var tips := 1               ## the keys under the picture: never, until he knows them, always (Tips.mode)
var letters := ""           ## the names on the map in the fight, beside the print: "ru", "de", "en", or only what is printed (Chart.letters)
var tongue := Tongue.RU     ## what the player reads: Russian or English
var whose := ""             ## whose papers lay on the table last: "de" or "ru"; nothing: by the tank
var side := "de"            ## whose paper this sheet is
var where := "fight"        ## what it lies over: "fight", a fight with others: "among" or, if it is his room, "host"; "hangar"
var pages: Array[Page] = []  ## the two sheets, while they are shown
var lines := {}             ## what can be done from it, by name
var pieces := {}            ## what can be set on it, by name
var hands := DeskSound.new() ## what they are heard to do
var board: Desk             ## what they are clipped to


func _init() -> void:
	visible = false
	var c := ConfigFile.new()
	if c.load(FILE) == OK:
		for k: String in ALL:
			var v: Variant = c.get_value("a", KEYS.get(k, k), get(k))
			if typeof(v) == typeof(get(k)) or v is float and get(k) is int or v is int and get(k) is float: set(k, v)
		foes = clampi(foes, 1, MOST)
		skill = clampi(skill, 0, 2)
		changes = clampi(changes, 0, Switch.CHOICES.size() - 1)
		if tank != "t34": tank = "tiger"
		if not whose in ["de", "ru"]: whose = ""
		if not letters in ["", "ru", "de", "en"]: letters = ""
		night = clampf(night, 0.0, 15.0)
		music = clampf(music, 0.0, 1.0)
		tongue = clampi(tongue, Tongue.RU, Tongue.EN)
	Tongue.to = tongue


func save() -> void:
	var c := ConfigFile.new()
	for k: String in ALL: c.set_value("a", KEYS.get(k, k), get(k))
	c.save(FILE)
	changed.emit()


## A day of the campaign is over: the better of its results stays, and the more stars. They lie beside the ends, so that an
## older game reads the file as before.
func result(chapter: String, whom: String, end: String, was_won: bool, won: bool, stars: int) -> void:
	var had: Dictionary = done.get_or_add(chapter, {})
	var best: Dictionary = had.get_or_add("stars", {})
	if not was_won or won and stars > int(best.get(whom, 0)): had[whom] = end
	if stars > 0: best[whom] = maxi(int(best.get(whom, 0)), stars)
	save()


## One of the settings gets a new value: kept, and told to whoever goes by it.
func put(key: String, v: Variant) -> void:
	set(key, v)
	save()
	if key == "driver": other.emit.call_deferred()
	if key == "tongue" and Tongue.to != tongue:
		Tongue.to = tongue
		translated.emit.call_deferred()
		if board: _anew.call_deferred()


## The sheets in the other language, with the keys where they were.
func _anew() -> void:
	if board == null: return
	board.queue_free()
	board = null
	lines = {}
	pieces = {}
	_turn()
	(pieces.tongue as Control).grab_focus()


func choose_foes(n: int) -> void:
	put("foes", clampi(n, 1, MOST))


## The next fight is his who is named here, and his papers lie on the table.
func choose_tank(kind: String) -> void:
	tank = kind
	whose = SIDE[kind]
	save()


func table_side() -> String: return whose if whose != "" else SIDE[tank]


static func can_drive() -> bool: return drives


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)      # in the tree already: without the offsets it stays a point
	process_mode = Node.PROCESS_MODE_ALWAYS
	var dim := ColorRect.new()
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/desk_behind.gdshader")
	dim.material = m
	add_child(dim)
	visibility_changed.connect(_turn)
	add_child(hands)


## In a fight it is a pause; over the hangar there is nothing to go back to but the hangar.
## Among others it is no pause: they fight on.
func show_for(fight: bool, paper := "", others := false, host := false) -> void:
	where = "hangar" if not fight else "host" if host else "among" if others else "fight"
	side = paper if paper != "" else SIDE[tank]


## The sheets are written when they are asked for, so that they say what holds now, and taken away afterwards.
func _turn() -> void:
	if visible == (board != null): return
	hands.play("page" if not visible else "paper")
	if not visible:
		board.queue_free()
		board = null
		pages = []
		lines = {}
		pieces = {}
		return
	pages = SettingsPage.pages(side, self, where, _do, lines, pieces)
	board = Desk.new(side, true)
	SettingsPage.lay(board, pages)
	board.heard.connect(hands.play)
	board.back.connect(func() -> void: go_on.emit())
	add_child(board)
	pages[0].first()


func _do(what: String) -> void:
	if what == "quit": get_tree().quit()
	else: emit_signal(what)
