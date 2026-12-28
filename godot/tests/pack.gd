extends SceneTree
## The finished packs: hangar with either tank, then the fight. build.sh runs it.
func _initialize() -> void: _go()

func _until(m: Node, what: String) -> void:
	for i in 900:
		await process_frame
		if m.get(what) and not m._busy: return

func _go() -> void:
	var m: Node = load("res://main.gd").new()
	root.add_child(m)
	await _until(m, "hangar")
	m.hangar.stand("t34")
	await process_frame
	m.hangar.stand("tiger")
	await process_frame
	m.begin()
	await _until(m, "battle")
	for i in 30: await process_frame
	var lack: PackedStringArray = []
	for k in ["mot_tiger_710", "mot_t34_600", "mot_roll", "mot_turn", "ram", "hit_in", "branch"]:
		if not m.battle.sound._bank.has(k): lack.append(k)
	for k in ["say_de_fire", "say_ru_fire", "say_de_hit", "say_ru_hit"]:
		if not FileAccess.file_exists("res://assets/extra/%s.bin" % k): lack.append(k)
	if not lack.is_empty(): printerr("pack: missing ", ", ".join(lack))
	elif m.battle and m.hud and m.battle.tiger.alive(): printerr("pack: ok")
	else: printerr("pack: the fight did not start")
	quit()
