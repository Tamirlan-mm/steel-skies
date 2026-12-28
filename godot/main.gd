extends Node
## The hangar first, then one fight after another, and back.

var world: World
var battle: Battle
var hud: Hud
var hangar: Hangar
var desk: HangarUi
var menu := Menu.new()
var glass := CanvasLayer.new()
var wait: Label
var sheet: ColorRect
var rehearsal := true       ## the tests can leave it out
var _busy := false
var straight := false       ## past the hangar into the fight, for the pictures
var measuring := OS.get_cmdline_user_args().has("--bench")


## The models, land and sounds come in packs of their own, so that a new version of the
## game is a small file. They lie in data beside the program, or in data of a folder beside
## its own (two archives unpacked each to a place of its own).
func _init() -> void:
	var home := OS.get_executable_path().get_base_dir()
	var dirs := [home.path_join("data")]
	for a in OS.get_cmdline_user_args(): if a.begins_with("--data="): dirs = [a.trim_prefix("--data=")]
	var up := home.get_base_dir()
	for d: String in DirAccess.get_directories_at(up):
		if d.begins_with("Tiger131"): dirs.append(up.path_join(d).path_join("data"))
	var had := {}
	for dir: String in dirs:
		if not DirAccess.dir_exists_absolute(dir): continue
		for f: String in DirAccess.get_files_at(dir):
			if f.ends_with(".pck") and not had.has(f): had[f] = ProjectSettings.load_resource_pack(dir.path_join(f), false)


func _ready() -> void:
	var lack := ["res://assets/map/houses.glb", "res://assets/tiger/hull.glb", "res://assets/tiger/bay.glb"].filter(func(f: String) -> bool: return not ResourceLoader.exists(f))
	if not FileAccess.file_exists("res://assets/extra/puff_a.bin"): lack.append("extra")
	if not lack.is_empty():
		OS.alert("Не нахожу модели или карту.\nРаспакуй оба архива целиком, лучше в одну папку, и запусти игру снова.", "Tiger 131")
		get_tree().quit()
		return
	Player.bind()
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(glass)
	sheet = ColorRect.new()
	sheet.color = RenderingServer.get_default_clear_color()
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.visible = false
	glass.add_child(sheet)
	wait = Label.new()
	wait.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	wait.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	wait.set_anchors_preset(Control.PRESET_FULL_RECT)
	wait.add_theme_font_override("font", load("res://ui/PTSansNarrow-Bold.ttf"))
	wait.add_theme_font_size_override("font_size", 44)
	glass.add_child(wait)
	glass.add_child(menu)
	menu.visible = false
	menu.go_on.connect(pause.bind(false))
	menu.again.connect(begin)
	menu.home.connect(enter)
	menu.changed.connect(settle)
	if measuring or straight: begin()
	else: enter()


## Clear away what was there and say what is being got ready.
func _clear(text: String) -> void:
	_busy = true
	get_tree().paused = false
	menu.visible = false
	for o: Node in [battle, hud, world, desk, hangar]: if o: o.queue_free()
	battle = null
	World.stand([])
	hud = null
	world = null
	desk = null
	hangar = null
	wait.text = "Tiger 131\n" + text
	wait.visible = true
	for i in 3: await get_tree().process_frame


func enter() -> void:
	if _busy: return
	await _clear("Открываю ангар…")
	hangar = Hangar.new()
	hangar.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(hangar)
	hangar.setup()
	desk = HangarUi.new().setup(hangar)
	desk.process_mode = Node.PROCESS_MODE_PAUSABLE
	glass.add_child(desk)
	desk.fight.connect(begin)
	desk.menu.connect(pause.bind(true))
	glass.move_child(menu, -1)
	wait.visible = false
	settle()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_busy = false


## Every seat and every kind of smoke and fire is drawn once behind a sheet. Without it the
## first shot of a fight stopped the picture for more than a second.
func _rehearse() -> void:
	sheet.visible = true
	hud.visible = false
	var p := battle.player
	var first := p.seat
	battle.indoor.rehearse = true
	for s: Player.Seat in [Player.Seat.GUNNER, Player.Seat.LOADER, Player.Seat.DRIVER, Player.Seat.RADIO, first]:
		p.take(s)
		for i in 3: await get_tree().process_frame
	battle.indoor.rehearse = false
	await battle.effects.rehearse(p.cam)
	hud.visible = true
	sheet.visible = false


func begin() -> void:
	if _busy: return
	await _clear("Загружаю карту…")
	world = World.new()
	world.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(world)
	world.setup([0.35, 0.7, 1.0][menu.quality])
	battle = Battle.new()
	battle.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(battle)
	if measuring: seed(Bench.FIGHT)
	battle.setup(world, Bench.FIGHT if measuring else 0)
	hud = Hud.new().setup(battle)
	glass.add_child(hud)
	battle.ended.connect(func(won: bool) -> void: hud.result = "Победа" if won else "Танк потерян")
	glass.move_child(menu, -1)
	settle()
	if rehearsal and DisplayServer.get_name() != "headless": await _rehearse()
	wait.visible = false
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	battle.tell("Найди и подбей Т-34-85", "plain", ["begin"])
	_busy = false
	if measuring and get_node_or_null("bench") == null:
		var m := Bench.new()
		m.name = "bench"
		add_child(m)
		m.setup(self)


func settle() -> void:
	if battle:
		battle.player.sens = menu.sens
		battle.voices.lang = ["de", "ru", ""][menu.speech]
	if hud: hud.show_fps = menu.show_fps
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, menu.sound)))
	var v := get_viewport()
	v.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][menu.quality]
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if menu.quality == 0 else Viewport.SCREEN_SPACE_AA_DISABLED
	v.scaling_3d_scale = 0.77 if menu.quality == 0 else 1.0
	if world and world.env:
		world.env.ssao_enabled = menu.quality > 0
		world.env.glow_enabled = true
	if hangar: hangar.hall.settle(menu.quality)


func pause(on: bool) -> void:
	if _busy or (battle == null and hangar == null): return
	get_tree().paused = on
	menu.show_for(battle != null)
	menu.visible = on
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if on or hangar else Input.MOUSE_MODE_CAPTURED


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not measuring and battle and not get_tree().paused: pause(true)


func _unhandled_input(e: InputEvent) -> void:
	if _busy or (battle == null and hangar == null): return
	if e.is_action_pressed("ui_cancel"): pause(not get_tree().paused)
	elif get_tree().paused: return
	elif hangar: desk.input(e)
	elif e.is_action_pressed("help"): hud.help = not hud.help
	elif e.is_action_pressed("again") and battle.over: begin()
	else: battle.player.input(e)
