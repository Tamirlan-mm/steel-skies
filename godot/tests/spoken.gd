extends SceneTree
## Every line the crew may say is there in both languages, opens as sound and is as long as it should be;
## and the same way is not said twice running.   godot --headless --path godot --script res://tests/spoken.gd
func _initialize() -> void:
	var bad := 0
	var n := 0
	var keys: Array = Voices.WEIGHT.keys() + Battle.CRIES.values() + ["lost", "want_ap", "want_he", "want_apcr", "masked", "fire_out", "fixed", "swap", "back", "pass", "blocked", "begin", "no_commander", "no_gunner", "no_loader", "no_driver", "no_radio"]
	# recorded on another machine: till that is done the frightened men are only written on the screen
	var cries: Dictionary = Battle.cries()
	var recorded: bool = Voices.has("steady", "ru")
	if recorded: keys.append_array(cries.keys())
	else: print("  what frightened men shout is not recorded yet: ", cries.size(), " keys")
	for i in 12: keys.append("h%d" % (i + 1))
	for i in 10: keys.append("d%d" % (i + 1))
	for lang: String in ["de", "ru"]:
		var v := Voices.new()
		v.lang = lang
		for k: String in keys:
			var was := "-"
			for i in 12:
				var s := v._line(k)
				if s == null or s.get_length() < 0.3 or s.get_length() > 4.6:
					print("  ", lang, " ", k, ": ", "nothing" if s == null else "%.2f s" % s.get_length())
					bad += 1
					break
				n += 1
				if Voices.has(k + "_2", lang) and v._last[k] == was:
					print("  ", lang, " ", k, ": twice the same way")
					bad += 1
				was = v._last[k]
		v.free()
	print("spoken: ", n, " lines, bad ", bad)
	quit(bad)
