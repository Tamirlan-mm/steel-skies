extends SceneTree
## What the small things inside suffer: many rounds from all sides, let through and held, each on
## a whole tank. Counts what broke, and looks that no scar lies outside its part and that what
## is mended is mended.  godot --headless --path godot --fixed-fps 60 --script res://tests/fittings.gd -- [t34]
func _initialize() -> void: _run()

func _run() -> void:
	var t34 := "t34" in OS.get_cmdline_user_args()
	seed(7)
	var spec: Dictionary = Spec.of("t34" if t34 else "tiger")
	var bad := 0
	for how: String in ["pen", "held", "ricochet"]:
		var sum := {}
		var tried := 0
		var some := 0
		var scars := 0
		for n in 120:
			var v := Vitals.new(spec, RandomNumberGenerator.new())
			v.rng.seed = n
			var u: String = v.a.of.keys().filter(func(k: String) -> bool: return not v.a.units[k][0] in ["crew", "barrel", "station", "track"]).pick_random()
			var aside := Vector3(1.0 if n % 2 == 0 else -1.0, 0.0, randf_range(-0.6, 0.6)).normalized()
			if n % 5 == 0: aside = Vector3(randf_range(-0.3, 0.3), 0, 1).normalized()
			var at := v.a.place(u, {"yaw": 0.0})
			var p := at + aside * Vector3(1.3, 0, 2.6)
			tried += 1
			var news: Array = []
			if how == "pen":
				v._open_film("AP", 88.0)
				v._inside({"hp": p, "hdir": (at - p).normalized(), "yaw": 0.0, "turret": false}, 40.0, "AP", [], 88.0)
				news = v.film.news
			else: news = v.fittings.shaken(p, 0.0, 0.5 if how == "ricochet" else 1.0)
			if not news.is_empty(): some += 1
			for k: String in news: sum[v.fittings.of[k][0]] = sum.get(v.fittings.of[k][0], 0) + 1
			scars += v.fittings.scars.size()
			for s: Dictionary in v.fittings.scars:
				var a: Vector3 = s.p
				if absf(a.x) > 2.0 or absf(a.z) > 3.6 or a.y < -2.0 or a.y > 2.6 or not is_equal_approx((s.d as Vector3).length(), 1.0):
					bad += 1
					print("odd scar ", s)
			var before := v.fittings.state.size()
			for i in 70: v.fittings.mend(1.0, 5)
			if v.fittings.count("lamp") + v.fittings.count("glass") > 0 or before > 0 and news.any(func(k: String) -> bool: return v.fittings.of[k][0] == "radio") and v.fittings.how(news.filter(func(k: String) -> bool: return v.fittings.of[k][0] == "radio")[0]) == 0:
				bad += 1
				print("mended wrongly ", v.fittings.state)
		print("%-8s of %d rounds %d broke something: %s, scars %d" % [how, tried, some, sum, scars])
	print("fittings bad ", bad)
	quit()
