class_name Orders extends RefCounted
## What the crew asks of the tank, seat by seat. A person, another computer or the
## AI writes these fields; the tank reads them and never asks who wrote them.

# driver
var throttle := 0.0   ## -1 back .. 1 ahead
var steer := 0.0      ## -1 right .. 1 left
# gunner
var aim := Vector3.ZERO  ## the point in the world the round has to pass through
var hold_gun := false    ## leave the gun where it is
var fire := false
var coax := false
# loader
var shell := "AP"
# radio operator
var bow := false
var bow_aim := Vector3.ZERO
# commander
var repair := false
var extinguish := false
var first_aid := false
var smoke := false


func clear_buttons() -> void:
	extinguish = false
	first_aid = false
	smoke = false
