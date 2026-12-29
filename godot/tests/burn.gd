extends SceneTree
## How tanks end, many times over: how many burn, burst or stay cold, and at what second.
## godot --headless --path godot --script res://tests/burn.gd -- tiger|t34
const N := 300

func _initialize() -> void: _run()


func _run() -> void:
	await process_frame
	for id: String in OS.get_cmdline_user_args():
		var t: Tank = Tank.new().setup(id, Ground.new())
		root.add_child(t)
		t.set_physics_process(false)
		t.freeze = true
		t.vitals.destroy(false)
		for how: String in ["rack hit", "was burning", "cold"]:
			var n := {"never burnt": 0, "burst": 0, "turret off": 0, "at once": 0, "cartridges": 0, "gun down": 0}
			var at := {"open flame": [], "first cartridge": [], "burst": [], "last cartridge": [], "black": []}
			for i in N:
				var b := Burn.new(t)
				if how == "was burning": b.start("bay" if i % 3 else "room")
				var s := [0.0, false]
				b.event.connect(func(kind: String, _d: Dictionary) -> void:
					if kind == "burst": at.burst.append(s[0])
					elif kind == "pop" and not s[1]:
						s[1] = true
						at["first cartridge"].append(s[0]))
				b.left_alone(how == "rack hit")
				var flame := false
				var black := false
				var popped := false
				while s[0] < 900.0:
					b.step(0.1)
					s[0] += 0.1
					if not flame and b.shows() > 0.5:
						flame = true
						at["open flame"].append(s[0])
					if not black and b.soot >= 0.6:
						black = true
						at.black.append(s[0])
					if b.popping: popped = true
					elif popped:
						popped = false
						at["last cartridge"].append(s[0])
				if not flame: n["never burnt"] += 1
				if b.burst > 0: n.burst += 1
				if b.burst > 1: n["turret off"] += 1
				if s[1]: n.cartridges += 1
				if b.sag > 0.5: n["gun down"] += 1
			n["at once"] = at.burst.filter(func(x: float) -> bool: return x < 6.0).size()
			var line := "%-6s %-12s" % [id, how]
			for k: String in n: line += "  %s %d%%" % [k, roundi(100.0 * n[k] / N)]
			print(line)
			line = "                   "
			for k: String in at:
				var a: Array = at[k]
				a.sort()
				line += "  %s %s" % [k, "-" if a.is_empty() else "%d..%d..%d s" % [a[a.size() / 10], a[a.size() / 2], a[a.size() * 9 / 10]]]
			print(line)
		t.free()
	quit()
