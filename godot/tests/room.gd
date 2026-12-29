extends SceneTree
## Pictures of the online screens: the door, the room as its host and as a guest see it, late in a fight, and with a router that says no.
##   godot --path godot --script res://tests/room.gd -- <folder>
##   ... -- <folder> hangar     over the real hangar, as the game shows it (slow)
var lobby: RoomUi
var dir := ""


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	dir = a[0]
	await process_frame            # before that nothing is ready that is put into the tree
	var net: Online
	if "hangar" in a:
		var m: Node = load("res://main.gd").new()
		m.rehearsal = false
		root.add_child(m)
		while m._busy or m.hangar == null: await process_frame
		await _shot("0_hangar")
		m.lobby.lobby.nick = "Сергей"
		m.desk.online.emit()
		net = m.net
		lobby = m.lobby
	else:
		net = Online.new()
		root.add_child(net)
		var back := ColorRect.new()
		back.color = Color(0.32, 0.30, 0.26)
		back.set_anchors_preset(Control.PRESET_FULL_RECT)
		root.add_child(back)
		lobby = RoomUi.new().setup(Lobby.new().setup(net, "Сергей"))
		root.add_child(lobby)
		lobby.open()
	net.finder.stop()
	net.finder.rooms = {
		"a": {"address": "192.168.1.7", "port": 27341, "protocol": Link.PROTOCOL, "version": Link.game(), "name": "Танкист 1", "people": 3, "fight": false, "at": 0, "key": 1},
		"b": {"address": "192.168.1.9", "port": 27341, "protocol": Link.PROTOCOL, "version": Link.game(), "name": "Вася Пупкин", "people": 5, "fight": true, "at": 0, "key": 2},
		"c": {"address": "192.168.1.8", "port": 27341, "protocol": Link.PROTOCOL, "version": "0.0.9", "name": "Старая", "people": 1, "fight": false, "at": 0, "key": 3},
	}
	net.finder.changed.emit()
	lobby._code.text = "EYNN-ZGHU-W58Z"
	await _shot("1_door")
	lobby._join()
	net.finder.rooms.clear()
	net.finder.changed.emit()
	await _shot("2_door_wrong")
	lobby.lobby.create()
	net.port.close()
	await _shot("3_room_new")
	var r := net.room
	for i in 6:
		var p := Room.Person.new()
		p.id = i + 2
		p.name = ["Вася", "Танкист 3", "Очень длинное имя 20", "Коля", "Петя", "Шурик"][i]
		p.ready = i % 2 == 0
		r.people.append(p)
	r.set_many(0, 3)
	r.set_many(1, 4)
	r.distribute()
	net.port.state = Port.State.OPEN
	net.port.address = "93.184.216.34"
	net.changed.emit()
	await _shot("4_room_host")
	r.set_mode(Room.Mode.DUEL)
	r.set_many(0, 5)
	r.set_many(1, 5)
	r.distribute()
	net.port.state = Port.State.SHUT
	net.port.why = "Роутер не отвечает на просьбу открыть порт: UPnP в нём выключен или его нет"
	net.port.address = ""
	net.changed.emit()
	await _shot("5_room_duel_shut")
	# as a guest sees it
	net.link.hosting = false
	net.link.me = 3
	net.changed.emit()
	await _shot("6_guest")
	r.phase = Room.Phase.FIGHT
	for p in r.people: p.here = p.id == 3
	r._clear(r.person(3))
	r.tanks[1].lost = true
	net.changed.emit()
	await _shot("7_guest_late")
	print("done")
	quit()


func _shot(n: String) -> void:
	for i in 6: await process_frame
	root.get_texture().get_image().save_png(dir.path_join(n + ".png"))
