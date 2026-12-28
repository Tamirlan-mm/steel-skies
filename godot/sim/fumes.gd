class_name Fumes extends RefCounted
## The powder gas in the fighting compartment, and what it does to the men.
##
## The 8.8 cm KwK 36 has no bore evacuator: when the breech opens after run-out,
## what is still in the barrel blows back into the turret, and the ejected case goes
## on smoking in the bag. Powder gas is about a third carbon monoxide by volume. Most
## of it leaves by the muzzle, and the roof ventilator sits right over the breech, so
## what reaches the men is a fraction of the bore: the figure below puts one round at
## about 570 ppm in a shut-up tank of seven cubic metres with the fan out, and steady
## firing with the fan on at something over a thousand — the order the tests of fume
## poisoning in tanks report.
##
## Poisoning is not the reading on the meter but the dose: the carbon monoxide the
## blood has taken up, as a share of the haemoglobin, which is what `load` holds, in
## per cent. Breathing 100 ppm while working costs about a tenth of a per cent a
## minute; a headache begins past ten, the men are sick and clumsy past twenty, and
## past forty they go down. So one round is nothing, a dozen fired fast with the
## hatches shut and the fan out is a casualty. The air clears in seconds; the blood
## takes hours.
##
## The blood is slow; the eyes and the throat are not. Ammonia and the oxides of nitrogen in
## the same gas sting at once: the men cough, blink and work slower while they are in it, and
## it passes within a minute in clean air. `sting` holds that, 0..1, and goes by how thick the
## gas stands, for which `co` is the measure.
##
## `co` is parts per million by volume; `haze` and `plume` are only for the eye: what hangs
## in the whole room, 0..1, and what of the last round still rolls about as one cloud.

const VOLUME := 7.0          ## m³ of the fighting compartment
const BORE_CO := 0.004       ## m³ of CO back through the breech, one round of 88 mm
const CASE_CO := 0.0008      ## m³ a minute the hot case goes on giving
const MG_CO := 0.000006      ## m³ a round from a gun inside the tank (3 g of powder)
const FAN := 0.42            ## m³/s the roof ventilator moves (about 25 m³ a minute)
const HATCH := 0.45          ## m³/s one open hatch, standing still: warm gas goes up and out of it
const LEAK := 0.02           ## m³/s through the joints of a shut-up tank
const DRAW := 0.035          ## m³/s a metre a second of travel adds, hatches open
const OUTSIDE := 2.0         ## ppm in clean air
const UPTAKE := 0.001        ## per cent of the blood a minute, for each ppm, at work
const CLEAR := 240.0         ## minutes for the blood to shed half of what it holds
## what the men feel, in per cent of the blood: work slows, they are sick, they go down
const SLOW := 10.0
const HURT := 20.0
const DOWN := 40.0
const BITES := Vector2(500.0, 4500.0)     ## ppm: where the gas begins to sting and where it is past bearing
const WORST := 0.45                       ## of their work the men lose in the thickest of it

var co := OUTSIDE            ## ppm
var load := 0.0              ## per cent of the blood carrying carbon monoxide
var sting := 0.0             ## 0..1, coughing and streaming eyes
var haze := 0.0              ## 0..1, what hangs between the eye and the far wall
var plume := 0.0
var since := 99.0            ## s since the breech last let it in
var fan := true              ## the roof ventilator turns
var hatches := 0             ## how many are open
var cases := 0.0             ## spent cases still smoking in the bag (they cool)
var speed := 0.0             ## the tank's own speed, m/s
var burning := false


## One round out of the gun: the caliber in mm says how much.
func shot(caliber: float) -> void:
	var share := pow(caliber / 88.0, 3.0)
	co += BORE_CO * share / VOLUME * 1e6
	cases += share
	haze = minf(1.0, haze + plume)
	plume = 0.26 * share
	since = 0.0


func mg_round() -> void:
	co += MG_CO / VOLUME * 1e6
	haze = minf(0.8, haze + 0.004)


## A hole in the plate lets the fumes out — and the next shot's blast in.
func holed() -> void:
	hatches += 1


## m³ a second going out of the compartment.
func air() -> float:
	return LEAK + (FAN if fan else 0.0) + hatches * (HATCH + DRAW * absf(speed))


func step(dt: float) -> void:
	cases = maxf(0.0, cases - dt / 60.0)
	co += (CASE_CO * cases / 60.0 + (0.004 if burning else 0.0)) / VOLUME * 1e6 * dt
	var swap := clampf(air() / VOLUME * dt, 0.0, 1.0)
	co = lerpf(co, OUTSIDE, swap)
	var minutes := dt / 60.0
	load += maxf(0.0, co - OUTSIDE) * UPTAKE * minutes
	load *= pow(0.5, minutes / CLEAR)
	sting += (smoothstep(BITES.x, BITES.y, co) - sting) * (1.0 - exp(-dt / (7.0 if smoothstep(BITES.x, BITES.y, co) > sting else 22.0)))
	since += dt
	plume *= 1.0 - swap
	var mixed := plume * minf(1.0, dt / 4.5)
	plume -= mixed
	haze = minf(1.0, haze + mixed)
	# what hangs in the air goes the way the air goes; only a little of it settles by itself
	haze = lerpf(haze, minf(1.0, clampf((co - OUTSIDE) / 5000.0, 0.0, 0.75) + (0.25 if burning else 0.0)), minf(1.0, swap * 1.6 + dt * 0.02))


## What the air has done to the crew: how much slower they work (1 = as well as ever),
## health lost by every man over `dt`, and whether to warn the player.
func toll(dt: float) -> Dictionary:
	var hands := (1.0 - clampf((load - SLOW) / (DOWN - SLOW), 0.0, 1.0) * 0.5) * (1.0 - WORST * sting)
	var harm := clampf((load - HURT) / (DOWN - HURT), 0.0, 1.5) * 0.05 * dt
	return {"hands": hands, "harm": harm, "warn": load > SLOW or sting > 0.12}
