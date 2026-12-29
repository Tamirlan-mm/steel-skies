class_name RoomUi extends Control
signal gone


func setup(_n: Online, _m: Menu) -> RoomUi:
	visible = false
	return self


func open() -> void: visible = true


func back() -> void:
	visible = false
	gone.emit()
