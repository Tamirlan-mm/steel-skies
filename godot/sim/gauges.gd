class_name Gauges extends RefCounted
## What the instruments have to show and nothing else in the game reckons: the water and the
## oil of the engine, the way driven, the course gyro. Where the numbers come from:
## the shape is a heat balance; no paper with the makers' own curves was found, so the
## sizes are an estimate that settles where such engines are known to run (75 to 95 °C).

const AIR := 18.0            ## °C outside
const HEAT_KEPT := 1150.0    ## kJ a degree: some 120 l of water and the iron round them
const LOST := 0.10           ## kW a degree that go by themselves
const FAN := 4.6             ## kW a degree with the fans at full speed and the thermostat open
const OPENS := [72.0, 84.0]  ## °C: the thermostat begins to open, is open
const TO_WATER := 0.62       ## kW into the water for each kW of the shaft
const OLD_KM := 681.0        ## what stood on the counter of the museum's tank, and on its trip counter
const OLD_TRIP := 40.3
const DRIFT := 0.35          ## degrees a minute the gyro may creep, one way or the other
const TIPS := 0.82           ## rad: tilted that far the gyro has lost its way and shows red

var water := 74.0            ## °C
var oil := 0.0               ## kg/cm²
var oil_heat := 60.0         ## °C, behind the water
var way := OLD_KM * 1000.0   ## m
var trip := OLD_TRIP * 1000.0
var creep := 0.0             ## rad the gyro has crept
var ordered := 0.0           ## the course set on the upper ring, hours
var lost := false            ## the gyro has tipped over
var _lean := 0.0
var _set := false


func step(t: Tank, dt: float) -> void:
	if not _set:
		_set = true
		var dice := RandomNumberGenerator.new()      # its own: the fight's dice are not to feel it
		dice.randomize()
		_lean = dice.randf_range(-1.0, 1.0)
		ordered = snappedf(hours(t), 0.25)       # he sets it to the course they start on
	var e: Dictionary = t.spec.engine
	var share: float = t.revs / float(e.max)
	var kw := t.effort * t.torque(maxf(t.revs, e.idle)) * t.revs / Tank.RPM / 1000.0 if t.running else 0.0
	var made := TO_WATER * kw + (26.0 * share if t.running else 0.0)
	var open := smoothstep(OPENS[0], OPENS[1], water)
	var gone := (LOST + (FAN * share * open if t.vitals.ok.radiator else 0.0)) * (water - AIR)
	# with the radiator shot the water runs out: what is left of it heats fast
	var kept := HEAT_KEPT if t.vitals.ok.radiator else HEAT_KEPT * 0.16
	water = clampf(water + (made - gone) / kept * dt, AIR, 128.0)
	oil_heat += (lerpf(water, 105.0, t.effort * share) - oil_heat) * minf(1.0, dt / 240.0)
	# a gear pump pushes in step with the revolutions until its valve opens; warm oil runs away faster
	var thick := clampf(1.0 + (80.0 - oil_heat) * 0.012, 0.7, 1.9)
	oil = minf(7.5, 9.2 * share * thick) if t.revs > 60.0 else 0.0
	var ran := absf(t.speed) * dt
	way += ran
	trip = fmod(trip + ran, 100000.0)
	creep += deg_to_rad(DRIFT) * _lean / 60.0 * dt
	if t.basis.y.y < cos(TIPS): lost = true


## Where the tank looks, in the hours of the gyro: twelve is north, three is east. North is
## +z on this map, and so the sun of its afternoon stands in the south-west.
static func hours(t: Tank) -> float:
	return fposmod(-t.heading() / TAU * 12.0, 12.0)


func course(t: Tank) -> float:
	return fposmod(hours(t) + creep / TAU * 12.0, 12.0)
