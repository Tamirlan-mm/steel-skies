# Hull outside: sizes and sources (agent `hull`; modules `full/hull_shell.py`, `full/hull_fit.py`)
Tags: [R p] manual 1948, page or figure; [B n] owner's blueprint sheet n; [M nn] measured in photo kubinka/nn of No. 340 through the solved camera; [E] estimate. H = 5 mm, M = 10-15 mm, L = worse.
Main plates, thicknesses, drums, exhaust mouth: names in `spec.py`, not repeated here.
Slope coordinates: `s` = metres down the plate from the roof edge, `h` = height over the plate, x left +, F forward +. The code of `hull_fit.py` keeps the first readings and shifts them by DG -28 mm (glacis), DS -19 mm (sides), 1.030 s - 24 mm (upper rear plate), because the second spec moved the planes; the figures below are AFTER the shift.
Convert a pixel yourself: `full/hull_ray.py <photo> <plane> x,y`.

## Shell
| part | size | source | conf |
|---|---|---|---|
| glacis lies on the front edges of the side plates, its 45 mm edge shows on the side | 45 mm band | [M 02, 09] | H |
| upper rear plate between the side plates, gap | 3 mm | [M 12] | M |
| upper rear plate ends at s | 0.970, below it the 45 mm edge of the lower plate | [M 12] | M |
| ring opening | D 1.600 | spec | H |
| MG ring: middle (F,z), lean | (2.071, 1.321), 24 deg | [M 09] fit of the rim, rms 0.5 px | M |
| MG ring outer R / opening R | .156 / .120 | [M 09] | M |
| MG mask D, snout end F, barrel end F | .254, 2.34, 2.52 | [M 09] | M |
| driver's lid | width spec, s .290 -> lower edge z 1.210 | [M 09], [B5] | M |
| hinge pin of the lid (s,h) | (.316, .040), 5+6 knuckles, pitch 98 mm | [R 33], [M 09] | M, count H |
| periscope covers on the lid | 205 wide, 119 high over the glacis | [M 09] | M |
| lid inside: two latches, prism boxes, shutter levers, spring balance | proportions | [R 33], photo inside/11 | L |
| armoured plugs of the track adjusters | x +-.778, s 1.254, D .092 | [M 09, 11] | M |
| splash strips under/over the hatch, ring guards at the turret | s .036; guards F .12 -> .84 | [M 09, 11] | M |
| holes in the vertical side (arm axles, arc slots, idler, final drive) | from ARM_AXIS and spec/running.md | [R 31 fig 19] | M |
| escape hatch in the floor | x -.40, F 2.06, .56 x .38 | [R 40 fig 24] | L |
| belly covers and drain plugs | positions | [R 39, 40] | L |

## Glacis and guards
| part | size | source | conf |
|---|---|---|---|
| spare track: five links, flat - horn - flat - horn - flat | x -.44 -> +.44, middle s 1.208 | [M 09, 11] | M |
| front tow hooks | x +-TOW_FRONT_X, s .99 -> 1.36 | [M 09, 11] | M |
| guard shelf, bend, flap tip outside / inside (F,z) | (2.79,1.185), (3.12,.90) / (3.09,.865) | [M 09, 11] | M |
| cut corner of the flap | right 85 mm chamfer, left 150 mm round | [M 09, 11] | M |
| guard cheek with riveted strap | strap F 2.585-2.625 | [M 11] | L |
| lugs at the nose | x +-.735, s 1.57 | [M 09, 11] | L |

## Sides (F, s)
| part | size | source | conf |
|---|---|---|---|
| outer edge of the shelves | sags between z 1.165 and 1.231, tables EDGE in hull_fit.py | [M 09, 11, 12] | H |
| headlamps, middle (x,F,z) | left (1.135,1.505,1.602), right (-1.125,1.505,1.602), housing R .0875 | [M 09, 11] | M |
| horn, left only | F 1.335, s .13, D .116 | [M 11] | M |
| handrails left | 1.24-.76, .69-.21 at s .15; .11 - -.40, -.49 - -.95 at s .09 | [M 11] | H |
| handrails right | 1.285-.784 at s .157; .112 - -.394 at s .073 | [M 09] | H |
| tool box, left | F -.31 -> .17, s .24 -> .50, 193 high | [M 11] | M |
| box under the drums, right | F -1.99 -> -1.02, z 1.19 -> 1.286 | [M 09] | M |
| wire loops, right | six, F -.425 -.152 .045 .338 .617 .913, s .50 | [M 09] | M |
| V ledge, pegs, cable clamps, lugs of the ice cleat box, left | places | [M 11] | M, shapes L |
| gussets under the shelves | five a side, 4 mm | [E] | L |

## Deck
| part | size | source | conf |
|---|---|---|---|
| hood over the engine | top z 1.746 (spec 1.725) | [M 11, 12] four points 1.742-1.753 | M |
| transmission cover | z 1.737 at the joint -> 1.690 at F -2.18, rear lip z 1.61 | [M 12] | M |
| wire mesh | five panels, six arched ribs, bulge 30 mm | [M 12] | M |
| top grilles / flank grilles | x .268-.462, F -.735 -> -1.612 / x .826-.893, F -.425 -> -1.568 | [M 12], user's photo 06 of the deck folder, [B4] | M / L |
| number of bars and slats under them | 4 x 5, 4 x 6 | [M 12] | L |
| engine hatch | ENGINE_HATCH, hinged at its rear edge | [B4], [M 12] | M |
| deck rails | x +-.60, F -1.035 -> -1.545, 82 high | [M 11, 12] | M |

## Rear plate (x, s)
| part | size | source | conf |
|---|---|---|---|
| bolts, lower row | x 0, .17, .345, .51, .835 at s .921 | [M 12] | H |
| bolts elsewhere | (.853,.530) (1.005,.525) (1.152,.524) (1.094,.419) (1.022,.293) (.878,.038) (.851,.732) | [M 12] | H |
| round hatch | x -.022, s .441, R .279; bolts on R .235; two holes empty on 340 | [M 12] | H |
| exhaust covers | x +-.500, flange 286 wide, s .156 -> .663; the right one lacks its top bolt | [M 12] | M |
| exhaust pipes | D .118, wall 2.2, torn rim | [M 12] | M, wall E |
| long hinges of the fan cover | x .430 -> .838, nine knuckles | [M 12] | M, count L |
| drip pipes | end x +.764 / -.805, s .135 | [M 12] | M |
| rear tow hooks on the lower plate | x +-.468 | [M 12] | M |

## Drums
| part | size | source | conf |
|---|---|---|---|
| number and place | one left, two right: DRUM_C | [M 09, 11, 12] | H |
| straps | F left -1.700 -2.186; right -.750 -1.236 -1.690 -2.175, 34 x 2.2 | [M 09, 11] | H / M |
| filler caps | right F -1.27, -1.50 | [M 09] | M; the left one is an estimate (E): hidden in every photo |
| legs and lugs under the drums | shape | [M 09, 12] | L |

## Not on No. 340 today
Tow ropes, saw, spade, ice cleat box itself, rear tail lamps beside the small stop lamp. The right headlamp is probably a later addition (objects `lamp_r*`).
