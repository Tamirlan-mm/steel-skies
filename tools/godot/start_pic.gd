extends SceneTree
## The picture the game starts with: the folder of the day on the table, with an empty form beside it that ui/start.gd fills in.
## xvfb-run godot --path godot --resolution 1920x1080 --script "$PWD/tools/godot/start_pic.gd" -- <out.png>
func _initialize() -> void:
	root.size = Vector2i(1920, 1080)
	var d := Desk.new("de")
	d.lay(load(Sheet.TEX + "photo_de.webp"), Vector2(130, 90), Vector2(-168, 66), -9.0)
	d.chart(Vector2(128, -30), 5.0, 0, [], 1.45)
	d.put(CampaignPages.cover("de", Vector2(150, 192), "TIGER 131", "1944", PackedStringArray(["STEEL SKIES", "", "СТАЛЬНОЕ НЕБО"])), Vector2(-46, 2), -1.0, 6)
	d.set_down(Things.pencil("de"), Vector2(172, 40), 68.0)
	var p := Page.new(Vector2(150, 58), "de_form", "de")
	d.put(p, Vector2(86, 78), 0.0, 9)
	root.add_child(d)
	for i in 12: await process_frame
	root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	quit()
