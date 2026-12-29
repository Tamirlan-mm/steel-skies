extends SceneTree
## Any other test, where the project's models are not at hand but the packs of a finished game are:
## WITH_DATA=<folder of packs> WITH_TEST=<that test> godot --main-pack "Tiger 131.pck" --script <this file> -- <its arguments>
## (by the environment, so that the test finds its own arguments and no others)
func _initialize() -> void:
	Packs.mount([OS.get_environment("WITH_DATA")])
	if DisplayServer.get_name() != "headless":          # somebody may be sitting before this screen: he should know it is not his game
		DisplayServer.window_set_title("Проверка игры, закроется сама")
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)          # not by `root`: it takes all this over from the window only later
		if DisplayServer.window_get_mode() != DisplayServer.WINDOW_MODE_WINDOWED: DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_position(Vector2i(20000, 20000))
	_become.call_deferred(OS.get_environment("WITH_TEST"))


## From here on this tree runs the other script as if it had been started with it.
func _become(test: String) -> void:
	var s := GDScript.new()
	s.source_code = FileAccess.get_file_as_string(test).replace("res://tests/", test.replace("\\", "/").get_base_dir() + "/")      # a test may use another one
	if s.reload() != OK:
		quit(1)
		return
	set_script(s)
	call("_initialize")
