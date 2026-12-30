extends SceneTree
## Does every tank of a chapter begin the day with its bow to where it has to go or to look?
## godot --headless --path godot --script res://tests/facing.gd
## Those who are caught facing the wrong way are so by the day itself: the order says so to the player.
const CAUGHT := {"de": ["is28", "is29", "is41", "is44", "is45", "t450", "t452", "t466", "t472", "t473", "t475", "z2", "z3"], "ru": ["is28", "is29", "is41", "is44", "is45"]}

func _initialize() -> void: _run()

func _run() -> void:
	await process_frame
	var w: World = load("res://tests/bare.gd").new()
	root.add_child(w)
	w.setup()
	var bad := 0
	for side: String in ["de", "ru"]:
		var c := Chapter.new().setup("malinava", side)
		c.roster(w)
		for k: String in c.men:
			var e: Roster.Entry = c.men[k]
			# the first thing he is told to go to or look at, by the day's own orders
			var d: Dictionary = e.hint
			if d.is_empty():                # he who is played: the square his task names is the village's northern end
				d = Chapter.order(c.mine().get("start", {}).get(k, {}).get("does", c.data.units[k].does))
			var to: Vector2 = d.to[0] if d.has("to") else d.look
			var way := atan2(to.x - e.at.x, to.y - e.at.y)
			var off := absf(rad_to_deg(wrapf(way - e.face, -PI, PI)))
			var wrong: bool = off > 30.0 and not k in CAUGHT[side]
			print("%s %-9s bow %4d°, order lies %4d°, off %3d%s" % [side, k, roundi(rad_to_deg(e.face)), roundi(rad_to_deg(way)), roundi(off), "  WRONG" if wrong else ""])
			if wrong: bad += 1
	print("facing: wrong ", bad)
	quit(bad)
