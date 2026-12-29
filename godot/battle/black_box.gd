class_name BlackBox extends Node
## What was done and seen in the last minutes, written down as it happens, so that after a
## crash of the video driver there is something to go by: user://box.txt. A run that has not come to its
## end leaves it as box_<time>.txt the next time the game is started. It stays on the player's computer.

const FILE := "user://box.txt"
const LINES := 6000            ## then it begins anew, and the older half lies in box_old.txt
const KEEP := 6
const PULSE := 250             ## ms
var main: Node
var fell := false              ## the last run did not come to its end
var _f: FileAccess
var _n := 0
var _beat := 0
var _worst := 0
var _last := 0


func setup(m: Node) -> BlackBox:
	main = m
	process_mode = Node.PROCESS_MODE_ALWAYS
	name = "box"
	if FileAccess.file_exists(FILE):
		var was := FileAccess.get_file_as_string(FILE)
		if not was.ends_with("end\n"):
			fell = true
			var when := Time.get_datetime_string_from_unix_time(FileAccess.get_modified_time(FILE)).replace(":", ".")
			DirAccess.rename_absolute(ProjectSettings.globalize_path(FILE), ProjectSettings.globalize_path("user://box_%s.txt" % when))
			var old: Array = Array(DirAccess.get_files_at("user://")).filter(func(s: String) -> bool: return s.begins_with("box_2"))
			old.sort()
			while old.size() > KEEP: DirAccess.remove_absolute(ProjectSettings.globalize_path("user://" + old.pop_front()))
	_open()
	return self


func _open() -> void:
	_f = FileAccess.open(FILE, FileAccess.WRITE)
	_n = 0
	note("%s, %s %s, %s, quality %d, foes %d, shake %.1f" % [Time.get_datetime_string_from_system(), RenderingServer.get_video_adapter_name(), OS.get_video_adapter_driver_info(), RenderingServer.get_current_rendering_driver_name(), main.menu.quality, main.menu.foes, main.menu.shake])


func note(what: String) -> void:
	if _f == null: return
	_f.store_line("%d %d %s" % [Time.get_ticks_msec(), Engine.get_frames_drawn(), what])
	_f.flush()
	_n += 1
	if _n < LINES: return
	_f.close()
	DirAccess.rename_absolute(ProjectSettings.globalize_path(FILE), ProjectSettings.globalize_path("user://box_old.txt"))
	_open()


func where() -> String:
	var s := "worst %d ms, %d MB" % [_worst, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576]
	_worst = 0
	if main.battle == null: return s + (", hangar" if main.hangar != null else ", between")
	var b: Battle = main.battle
	var p := b.player
	if p == null or p.tank == null: return s
	var at := p.cam.global_position
	var lids := ""
	for l: String in b.own.hatches.k: if b.own.hatches.k[l] > 0.0: lids += " %s %.2f" % [l, b.own.hatches.k[l]]
	return s + ", %s seat %d%s%s way %.2f dead %.1f side %d eye %.2f %.2f %.2f to %.2f %.2f fov %.0f haze %.2f daze %.2f blur %.3f fire %.2f%.2f holes %d%s%s%s%s" % [b.own.id, p.seat, " sight" if p.sight else "", " glasses" if p.glasses() else "", p.way, p.dead, b._inside_was, at.x, at.y, at.z, p.yaw, p.pitch, p._fov,
		b.own.fumes.haze + b.own.fumes.plume, p.shock.daze, p.shock.blur, b.own.burn.bay, b.own.burn.room, b.own_view.holes.size(), lids, " film" if main.replay.on else "", " free" if main.wing.on else "", " stop" if get_tree().paused else ""]


func _process(_dt: float) -> void:
	var now := Time.get_ticks_msec()
	if _last: _worst = maxi(_worst, now - _last)
	_last = now
	if now - _beat < PULSE: return
	_beat = now
	note(where())


func _input(e: InputEvent) -> void:
	if e is InputEventMouseMotion or e.is_echo(): return
	if e is InputEventKey: note(("+ " if e.pressed else "- ") + OS.get_keycode_string(e.physical_keycode))
	elif e is InputEventMouseButton: note(("+ " if e.pressed else "- ") + "mouse %d" % e.button_index)


func _exit_tree() -> void:
	if _f == null: return
	_f.store_string("end\n")
	_f.close()
