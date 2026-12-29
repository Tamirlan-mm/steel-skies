class_name Beat extends Node
## Calls somebody at every step of the physics, before all others or after them, and even while everything else stands.

var does: Callable


static func of(what: Callable, order: int) -> Beat:
	var b := Beat.new()
	b.does = what
	b.process_physics_priority = order
	b.process_mode = Node.PROCESS_MODE_ALWAYS
	return b


func _physics_process(dt: float) -> void:
	does.call(dt)
