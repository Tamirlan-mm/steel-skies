extends SceneTree
## Any other test, where the project's models are not at hand but the packs of a finished game are:
## godot --main-pack "Tiger 131.pck" --script <this file> -- --data=<folder of packs> --test=<that test> <its arguments>
func _initialize() -> void:
	var test := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--data="): Packs.mount([a.trim_prefix("--data=")])
		if a.begins_with("--test="): test = a.trim_prefix("--test=")
	_become.call_deferred(test)


## From here on this tree runs the other script as if it had been started with it.
func _become(test: String) -> void:
	var s := GDScript.new()
	s.source_code = FileAccess.get_file_as_string(test)
	if s.reload() != OK:
		quit(1)
		return
	set_script(s)
	call("_initialize")
