# Running gear: sizes, path of the track, travel (agent `running`; module `full/running.py`)
Frame of `spec.py`: x left +, F forward +, z up; the ground under the tracks is `S.GROUND_Z` = 0.065. Tags: [R n] manual 1948, page; [M nn] measured in photo kubinka/nn of No. 340; [P] joint solve in spec.py; [D] derived; [E] estimate, no source. H 5 mm, M 10-15 mm, L worse.
Print the pin tables again after a change of spec.py: `venv/bin/python -I ../t34run/mkmd.py` or in code `running.pins(running.START[side])`.

## Track
| what | value | source |
|---|---|---|
| links per side | 72 (36 with horn, 36 flat, alternating; least allowed 70) | [R 27-28] H |
| pitch / width / mass of one track | 172 mm / 500 mm / 1070 kg | [R 27-28] H |
| step used to close the loop | 173.79 mm = 172 + 1.8 mm play in the pin | [D]; [M 09] 174.4 mm, mean of 24 links |
| length of the loop, line of the pins | 12.537 m | [D] |
| track on the ground | 37 mm from the ground to the tyre, line of the pins at z .083 = ground + 18 mm | [M 09], [R fig 196] M |
| upper run | lies on the tyres of the road wheels, sag between two wheels .008 x L2 = 6-8 mm; pins z .941-.950, rising to .970 at the idler and 1.00 at the sprocket | [M 09, 12] M |

Order of the lists: pin 0 stands at the top just ahead of the sprocket; the row runs FORWARD along the upper run, round the idler, BACK along the ground, up round the sprocket. This is the way the links move when the tank drives forward. Link i hangs between pin i and pin i+1. Even i = link with horn, odd i = flat link (so a shift by whole pairs shows the same picture).
To run the track: keep the closed line (`running.path()`), move every pin along it by v x dt, or morph link i from pin i to pin i+1. After two steps (347.6 mm) the picture repeats.

Left side (start 0.246 m), (F,z) of the pins as built, phase taken from [M 12]:
| pins | (F,z) |
|---|---|
| 0-8 | (-2.385,0.980) (-2.212,0.967) (-2.038,0.956) (-1.865,0.948) (-1.691,0.944) (-1.517,0.943) (-1.343,0.943) (-1.169,0.946) (-0.996,0.948) |
| 9-17 | (-0.822,0.945) (-0.648,0.943) (-0.474,0.943) (-0.301,0.946) (-0.127,0.948) (0.047,0.944) (0.221,0.941) (0.394,0.941) (0.568,0.942) |
| 18-26 | (0.742,0.945) (0.916,0.948) (1.089,0.944) (1.263,0.942) (1.437,0.942) (1.611,0.944) (1.785,0.948) (1.958,0.950) (2.132,0.954) |
| 27-35 | (2.306,0.959) (2.479,0.966) (2.653,0.960) (2.798,0.864) (2.858,0.701) (2.811,0.534) (2.675,0.426) (2.516,0.355) (2.358,0.284) |
| 36-44 | (2.199,0.213) (2.040,0.142) (1.875,0.087) (1.702,0.083) (1.528,0.083) (1.354,0.083) (1.180,0.083) (1.006,0.083) (0.833,0.083) |
| 45-53 | (0.659,0.083) (0.485,0.083) (0.311,0.083) (0.138,0.083) (-0.036,0.083) (-0.210,0.083) (-0.384,0.083) (-0.558,0.083) (-0.731,0.083) |
| 54-62 | (-0.905,0.083) (-1.079,0.083) (-1.253,0.083) (-1.427,0.083) (-1.600,0.083) (-1.774,0.083) (-1.948,0.085) (-2.116,0.129) (-2.282,0.181) |
| 63-71 | (-2.448,0.232) (-2.614,0.284) (-2.780,0.336) (-2.921,0.438) (-2.994,0.595) (-2.982,0.769) (-2.886,0.914) (-2.732,0.994) (-2.558,0.995) |

Right side (start 0.158 m), phase taken from [M 09]:
| pins | (F,z) |
|---|---|
| 0-8 | (-2.473,0.988) (-2.299,0.974) (-2.126,0.962) (-1.953,0.952) (-1.779,0.946) (-1.605,0.943) (-1.431,0.943) (-1.258,0.944) (-1.084,0.947) |
| 9-17 | (-0.910,0.946) (-0.736,0.944) (-0.562,0.943) (-0.389,0.944) (-0.215,0.947) (-0.041,0.946) (0.133,0.942) (0.306,0.941) (0.480,0.941) |
| 18-26 | (0.654,0.943) (0.828,0.948) (1.001,0.946) (1.175,0.943) (1.349,0.942) (1.523,0.943) (1.696,0.946) (1.870,0.949) (2.044,0.952) |
| 27-35 | (2.218,0.956) (2.391,0.962) (2.565,0.970) (2.733,0.924) (2.841,0.788) (2.848,0.614) (2.752,0.470) (2.597,0.391) (2.438,0.320) |
| 36-44 | (2.280,0.249) (2.121,0.178) (1.962,0.108) (1.790,0.083) (1.616,0.083) (1.442,0.083) (1.269,0.083) (1.095,0.083) (0.921,0.083) |
| 45-53 | (0.747,0.083) (0.573,0.083) (0.400,0.083) (0.226,0.083) (0.052,0.083) (-0.122,0.083) (-0.295,0.083) (-0.469,0.083) (-0.643,0.083) |
| 54-62 | (-0.817,0.083) (-0.991,0.083) (-1.164,0.083) (-1.338,0.083) (-1.512,0.083) (-1.686,0.083) (-1.860,0.083) (-2.032,0.103) (-2.198,0.154) |
| 63-71 | (-2.364,0.206) (-2.530,0.258) (-2.696,0.309) (-2.856,0.378) (-2.967,0.511) (-2.999,0.682) (-2.944,0.847) (-2.815,0.963) (-2.646,1.003) |

## Wheels
| part | middle (F,z) | radius | x | notes |
|---|---|---|---|---|
| road wheels 1-5 | F 1.816, 0.875, -0.152, -1.026, -1.903; z 0.517 | 0.415 | +-1.225 | 125 kg, 200 with the arm [R] |
| idler | (2.578, 0.69) | 0.250 | +-1.225 | 220 kg with the crank; the crank takes up the length of two links [R 28] |
| sprocket | (-2.655, 0.658) | 0.317 | +-1.225 | 150 kg; six rollers on radius 0.260, roller radius 0.045 [E] |

Rotation: one turn of the sprocket pulls 12 links = 30 deg per link; rolling radius 0.3319 m. Wheels and idler roll on the inner face of the track: angle = way / 0.433 (wheel, line of the pins) and way / 0.268 (idler).
A horn passes the sprocket every second link, always between two rollers: turn the sprocket together with the track, not freely. As built the rollers stand at the horns' places for START above (`layout()` gives the angle).

## Arms and travel
| what | value | source |
|---|---|---|
| arm length, axle to wheel centre | 0.455 m, all five arms trail | [B3] M |
| axles (F,z) | (2.271,0.504), (1.330,0.504), (0.303,0.504), (-0.571,0.504), (-1.448,0.504) | [P] F, [B3] z M |
| travel of the wheel up / down from standing | 140 / 75 (wheel 1), 140 / 115 mm (wheels 2-5) | [R] H |
| standing height the manual means (new springs) | wheel z about .497 in this frame (clearance 400 over the real ground) | [D] M |
| so: top stop / bottom stop, wheel centre z | .637 / .422 (wheel 1), .637 / .382 (2-5) | [D] M |
| No. 340 today stands at | z 0.517, 20 mm into its travel | [P] H |
| arm angle at height z | a = asin((z - axle z) / 0.455); today 1.6 deg, top 17.0, bottom -10.4 / -15.6 | [D] |
| wheel moves back / forward with the arm | F = axle F - 0.455 cos a: 20 mm at the top stop | [D] |
| springs | wheel 1 two coaxial ones upright in the bow; wheels 2-5 two one above the other, slanting in shafts between side boards and armour | [R] |

Groups `arm_l`, `arm_r`: origin on the axle at x = +-0.990; a positive turn about Blender's x axis lifts the wheel on both sides. The wheel does not turn with the arm: place it at the arm's end by the formula above.
Groups `wheel`, `idler`, `sprocket`: outer side +x; the right one is turned half round the vertical, never mirrored. `link`, `link_horn`: x left, y towards the next pin, z into the loop, origin on the rear pin.

## What is a guess
| item | why |
|---|---|
| roller radius 45 mm, inner build of the sprocket behind the openings | not visible in any photo, drawn too small in [R] |
| pivot of the idler crank (F,z) = (2.506,0.746) | [R fig 19] hole in the side, +-20 mm |
| shape of bump brackets, arm keepers, pin-kicking cam | small parts of [M 05, 09] in shadow |
| cross section of the arm forging | [R fig 190], photo outside/15, +-8 mm |
| x of the wheel's parts | outer tyre face 1.41, hub tip 1.451 are measured; what lies between is scaled from [R fig 195], +-8 mm |
