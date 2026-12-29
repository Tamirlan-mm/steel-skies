extends World
## The land of the real place with nothing on it: its heights, and what they are made of. For tests of rules, seats,
## orders and shells that start several games at once: it is there in a moment and leaves out most of a gigabyte.


func setup(level := 1.0, name_ := "malinava") -> World:
	near_level = level
	place = name_
	_dir = PLACES + name_ + "/"
	data = JSON.parse_string(FileAccess.get_file_as_string(_dir + "place.json"))
	ground = Ground.from_map(_dir.trim_suffix("/"))
	half = ground.half
	scenery.ground = ground
	ground.masks = _numbers("ground_a.png")
	ground.kinds = _numbers("ground_b.png")
	trail = Trail.new()
	add_child(trail)
	sun = DirectionalLight3D.new()
	add_child(sun)
	env = Environment.new()
	return self


func follow(_eye: Vector3) -> void: pass
func hedge_at(_p: Vector3) -> bool: return false
func hedged(_a: Vector3, _b: Vector3, _free := 5.0) -> float: return 0.0
func crush(_at: Transform3D, _wide: Vector2, _ahead := 1.0) -> int: return 0
