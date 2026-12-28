extends SceneTree
## How the smoke of quick firing gathers in the shut tank, how the open hatches let it out, and
## what it costs the crew.   godot --headless --path . --script res://tests/fumes.gd
var bad := 0


func ok(what: String, yes: bool) -> void:
	if not yes: bad += 1
	print("%s %s" % ["  ок  " if yes else " МИМО ", what])


## Fire `n` rounds, one every `gap` seconds; [ppm, haze, hands] at the end.
func salvo(f: Fumes, n: int, gap: float) -> Array:
	for i in n:
		f.shot(88.0)
		for k in int(gap * 60.0): f.step(1.0 / 60.0)
	return [f.co, f.haze + f.plume, f.toll(0.0).hands]


## Seconds until half and until a tenth of the haze is left.
func clears(f: Fumes) -> Array:
	var from := f.haze + f.plume
	var half := 400.0
	for i in 60 * 400:
		f.step(1.0 / 60.0)
		if half == 400.0 and f.haze + f.plume < from * 0.5: half = i / 60.0
		if f.haze + f.plume < from * 0.1: return [half, i / 60.0]
	return [half, 400.0]


func tank(fan: bool, lids: int) -> Fumes:
	var f := Fumes.new()
	f.fan = fan
	f.hatches = lids
	return f


func _initialize() -> void:
	var got := {}
	for q: Array in [["shut", true, 0, "вентилятор, люки закрыты"], ["one", true, 1, "вентилятор, открыт один люк"], ["two", true, 2, "вентилятор, открыты два люка"], ["dead", false, 0, "мотор стоит, люки закрыты"], ["lid", false, 2, "мотор стоит, два люка открыты"]]:
		var f := tank(q[1], q[2])
		var s := salvo(f, 10, 8.0)
		got[q[0]] = s
		print("%s: после 10 выстрелов через 8 с %d ppm, дыма %.2f, экипаж работает на %.0f %%" % [q[3], s[0], s[1], s[2] * 100.0])
	# the same smoke in the same shut tank, and only then the lids open
	var out: Array = []
	for lids in 3:
		var g := tank(true, 0)
		salvo(g, 10, 8.0)
		g.hatches = lids
		out.append(clears(g)[0])
	print("один и тот же дым, половина уходит: люки закрыты %.1f с, открыт один %.1f с, открыты два %.1f с" % out)
	ok("один открытый люк выпускает дым быстрее хотя бы в 1,6 раза", out[0] > out[1] * 1.6)
	ok("два люка быстрее хотя бы в 2,5 раза", out[0] > out[2] * 2.5)
	ok("с закрытыми люками экипаж слабеет", got.shut[2] < 0.97)
	ok("без вентилятора слабеет сильно", got.dead[2] < 0.75)
	ok("с двумя открытыми люками почти не страдает", got.two[2] > 0.97)
	var f := tank(false, 0)
	var last := 1.0
	var falls := true
	for i in 8:
		var h: float = salvo(f, 1, 8.0)[2]
		falls = falls and h <= last + 1e-6
		last = h
	ok("чем больше выстрелов подряд, тем хуже (%.0f %% после восьмого)" % (last * 100.0), falls and last < 0.9)
	f.hatches = 2
	for i in 60 * 60: f.step(1.0 / 60.0)
	ok("минута с открытыми люками возвращает силы (%.0f %%)" % (f.toll(0.0).hands * 100.0), f.toll(0.0).hands > 0.95)
	print("мимо: %d" % bad)
	quit(1 if bad else 0)
