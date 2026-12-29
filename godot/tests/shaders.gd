extends SceneTree
## Does every shader compile? The renderer only says so when it draws, and then the thing is grey.
## godot --path godot --script res://tests/shaders.gd   (needs a screen, not --headless)
func _initialize() -> void:
	var bad := 0
	for f in DirAccess.get_files_at("res://shaders"):
		if not f.ends_with(".gdshader"): continue
		var s: Shader = load("res://shaders/" + f)
		var plain := false
		for l in s.code.split("\n"): if l.strip_edges().begins_with("uniform"): plain = true
		if plain and s.get_shader_uniform_list().is_empty():
			bad += 1
			print("does not compile: ", f)
	print("shaders bad ", bad)
	quit()
