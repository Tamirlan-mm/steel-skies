# Hull outside: sizes and sources (agent `hull`; modules `full/hull_shell.py`, `full/hull_fit.py`)
Tags: [R p] manual 1948, page or figure; [B n] owner's blueprint sheet n; [M nn] measured in photo kubinka/nn of No. 340 through the solved camera; [E] estimate. H = 5 mm, M = 10-15 mm, L = worse.
Main plates, thicknesses, drums, exhaust mouth: names in `spec.py`, not repeated here.
Slope coordinates: `s` = metres down the plate from the roof edge, `h` = height over the plate, x left +, F forward +. The code of `hull_fit.py` keeps the first readings and shifts them by DG -28 mm (glacis), DS -19 mm (sides), 1.030 s - 24 mm (upper rear plate), because the second spec moved the planes; the figures below are AFTER the shift.
Convert a pixel yourself: `full/hull_ray.py <photo> <plane> x,y` (raw photo pixels, 1920 wide; the pictures of `pv.py` are undistorted, up to 40 px off).
Camera 12 sees the whole rear plate 16 mm (+-3) too far to the vehicle's left: bolts, step corners, fan hinges and exhaust flanges of BOTH sides say so. The x figures of the rear plate below have that taken off; at the deck it is 5-10 mm.

## Shell
| part | size | source | conf |
|---|---|---|---|
| glacis lies on the front edges of the side plates, its 45 mm edge shows on the side | 45 mm band | [M 02, 09] | H |
| upper rear plate laps over the ends of the side plates | 19 mm of their edge stays visible, gap 3 mm | [M 12] | H |
| upper rear plate ends at s | 0.970, below it the 45 mm edge of the lower plate | [M 12] | M |
| ring opening | D 1.600 | spec | H |
| MG ring: middle (F,z), lean | x -.516, F 2.114, z 1.316, 25 deg back | [M 09 + 11] | M |
| MG ring outer R / opening R | .161 / .080, open at the bottom | [M 09, 11] | M / L |
| MG shield: thin dished disc | centre (-.553, 2.161, 1.320), R .1165, 42 mm deep, leans 14 deg back, turned 8.4 deg to the right | [M 09 + 11] rms 0.5 px | M |
| MG snout end F; barrel x, z, muzzle F | 2.307; -.508, 1.284, 2.520 | [M 05, 09, 11] | H |
| MG ball R; tunnel behind it | .0685; R .112 so that receiver and magazine fit | [E] | L |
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
| front tow hooks, spring latch above | x +-.543 (spec .532), foot at s 1.320 | [M 09, 11] | M |
| guard shelf, bend, flap tip outside / inside (F,z) | (2.79,1.185), (3.12,.90) / (3.09,.865) | [M 09, 11] | M |
| cut corner of the flap | right 85 mm chamfer, left 150 mm round | [M 09, 11] | M |
| guard cheek with riveted strap | strap F 2.585-2.625 | [M 11] | L |
| lugs at the nose | x +-.752, s 1.622, 30 high | [M 09, 11] | M |
| outer hinge corner of the flap | left (1.500, 2.788), right (-1.520, 2.804): the right guard is bent outwards | [M 05, 06, 09, 11] | M |

## Sides (F, s)
| part | size | source | conf |
|---|---|---|---|
| outer edge of the shelves | sags between z 1.165 and 1.231, tables EDGE in hull_fit.py | [M 09, 11, 12] | H |
| headlamps, middle of the front disc (x,F,z) | left (1.132,1.627,1.594), right (-1.128,1.606,1.611), housing R .0875, blackout hood 105 long | [M 05, 09, 11] triangulated | H |
| horn, left only | F 1.357, s .131, D .090 | [M 11] | M |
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
| wire mesh | five panels, six arched ribs at x -.656 -.400 -.135 .132 .424 .705: the opening sits 25 mm to the left (spec DECK_MESH +-.705) | [M 12] | M |
| top grilles / flank grilles | x .268-.462, F -.735 -> -1.612 / x .824-.901, F -.404 -> -1.549, five cross rods | [M 11, 12], user's photo 06 of the deck folder, [B4] | M / L |
| number of bars and slats under them | 4 x 5, 4 x 6 | [M 12] | L |
| engine hatch | ENGINE_HATCH, hinged at its rear edge | [B4], [M 12] | M |
| deck rails | x +-.687, F -1.055 -> -1.537, top z left 1.826/1.809 with a dent before its rear end, right 1.827/1.820 | [M 09, 11, 12] | M |

## Rear plate (x, s)
| part | size | source | conf |
|---|---|---|---|
| bolts, lower row | x 0, .169, .341, .511, .835 at s .927; two stand 6-15 mm proud | [M 12] 3840 px | H |
| bolts elsewhere | (.853,.537) (1.004,.536) (1.154,.534) (1.100,.427) (1.030,.301) (.884,.044) (.853,.737); the outer two of the right side stand 12 mm proud | [M 12] | H |
| round hatch | x -.038, s .441, R .279; bolts on R .235; two holes empty on 340 | [M 12] (spec: x 0, D .548 [P, 8]) | M |
| exhaust covers | x +-.500, flange 286 wide, s .156 -> .663; the right one lacks its top bolt | [M 12] | M |
| exhaust pipes | D .118, wall 2.2, torn rim | [M 12] | M, wall E |
| long hinges of the fan cover | x .430 -> .838, nine knuckles | [M 12] | M, count L |
| drip pipes | end x +.764 / -.805, s .135 | [M 12] | M |
| hinges of the plate at its lower edge | x .671 / -.664, s 1.006, thick lump of weld on the left of both | [M 12] | M |
| rear tow hooks on the lower plate | x +-.484 (spec .515) | [M 12] | M |

## Drums
| part | size | source | conf |
|---|---|---|---|
| number and place | one left, two right: DRUM_C | [M 09, 11, 12] | H |
| straps | F left -1.700 -2.186; right -.750 -1.236 -1.690 -2.175, 34 x 2.2 | [M 09, 11] | H / M |
| filler caps | right F -1.27, -1.50 | [M 09] | M; the left one is an estimate (E): hidden in every photo |
| legs and lugs under the drums | shape | [M 09, 12] | L |

## Not on No. 340 today
Tow ropes, saw, spade, ice cleat box itself, rear tail lamps beside the small stop lamp. The right headlamp is probably a later addition (objects `lamp_r*`).
