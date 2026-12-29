class_name FarMates extends Mates
## The crew of a tank whose fight goes on in another's game: they work there. Here they only look out, for what this
## player can see for himself, and what he asks of them is passed on.

var guest: Guest


func _init(c: Crew, b: Battle, g: Guest) -> void:
	super(c, b)
	guest = g


func step(dt: float) -> void:
	if me.alive(): crew.watch(dt, EYES if me.vitals.staffed("commander") else 0.35 * EYES)


func show_place(p: Vector3) -> void:
	var w := guest.act(Host.Act.SHOW)
	w.v3(p)
	guest.send(w)


func order_fire() -> void: guest.send(guest.act(Host.Act.FIRE))


func fall(_at: Vector3) -> void: pass
