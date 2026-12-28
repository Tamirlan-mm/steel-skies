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
	printerr("pack: ok" if m.battle and m.hud and m.battle.tiger.alive() else "pack: the fight did not start")
	quit()
