# Turret and gun outside (full/turret.py, full/turret_sdf.py, full/turret_marks.py)
Frame: x left, v forward from the turret axis (F = S.TURRET_F + v), z as in spec.py; gun level, turret at 12 o'clock. Gun frame: v from the trunnion, z from the bore.
Tags: [S] name of spec.py, [R] manual, [B2] turret blueprint sheet 02, [M nn] measured on kubinka/nn through the solved cameras (+- 10 mm unless said), [M 26] outside/26 (same casting pattern, Moscow), [M 08] resected by hand (+- 20 mm), [E] estimate. Confidence H / M / L.

## Casting (`turret`)
| part | size | source | conf |
|---|---|---|---|
| mould line | S.TURRET_FOLD_Z, 7..14 mm higher at the sides and rear; ridge 4-7 mm proud, broken and lumpy | [S][M 05,09,11,12] | H |
| underside of the bustle, knee, roof edge | S.TURRET_BUSTLE_Z, S.TURRET_WIDE_Z, S.TURRET_ROOF_Z | [S] | H |
| plan outlines | S.TURRET_PLAN_WIDE / _ROOF with 340's own asymmetry: left wall +6..+26 mm, rear left corner +12..+22, rear right corner -13..-17 | [S][M 09,11,12] | M |
| right cheek | 12 mm further back than the left one | [M 05] | M |
| front corners of the cheeks (about 25 degrees off the axis) | against the drawing 55-78 mm rounder at the mould line and below, 36-40 mm fuller at z 2.14-2.20, equal at the bore: `corner()` | [M silhouettes 05 right, 09 left] | M |
| collar | S.TURRET_COLLAR_R, from S.TURRET_Z0; concave run-out about 60 mm | [S][M 05,11,26] | M |
| wall | S.T_TURRET_FRONT / _SIDE / _REAR, plate roof S.T_TURRET_ROOF | [S] | H |
| opening between the cheeks | half width .370 about x +.010 (drawing .368 about 0) | [M 05,09,11][B2] | H |
| second faint line on the cheeks | z 2.064 .. 2.078, from v .92 forward | [M 09,11] | M |
| upright beads under the mould line | 7 left (v .335 .. -.090), 6 right (v .395 .. .065), z 1.75-1.83 | [M 05,09,11,26] | M |
| gate stumps | big one rear left (.92,-.82,1.84); two flat ones | [M 11,12]; flat ones [E] | M / L |
| housing of the traverse motor | v .25 .. .62, z up to 2.11, left; only a shallow swelling | [M 08]; not to be seen in 05 and 11 | L |
| pistol ports | S.PORT_C both sides, plug r 42 mm, domed | [S][M] | H |
| slit in the right wall | v .179, z 2.148, 105 x 13 mm, raised rim | [M 09]; rim [M 26] | H |
| cast marks on the rear wall | 25112 at z 2.22-2.29, x -.12 .. -.40; 0 at (-.258, 2.12); letter V (Cyrillic) at (-.327, 2.09) | [M 12] | H |

## Fittings on the turret
| part | size | source | conf |
|---|---|---|---|
| cover sheet over the mantlet slot | x +-.42 [B2], v .585 .. 1.160 straight, falling from the roof to z 2.352; two flat strips with 6 flush screws each | [M 05,09,11] length and slope (drawing: v .67 .. .99) | M |
| front hooks | left (v .722, z 2.388) to (v .779, z 2.262); right v .633 / .648; round bar 27 mm, welded along both sides | [M 05,09,11]; bar and weld [M 26] | H |
| rear hooks | wedge 27 mm thick with an arched underside; right: tip (-.685,-1.051,2.335), top (-.610,-1.019,2.451) [M 09 with 12, the two rays meet within 1 and 13 mm]; left: z 2.437 .. 2.320 at (.655,-1.05) [M 12] | [M] | H right, M left |
| side rails | left feet v -.487 / -.985, z 2.260 (11 says 2.25, 12 says 2.27); right feet v -.487 / -.930, z 2.276; bar 21 mm, 52 mm off the wall, 15-20 mm above its feet | [M 09,11,12] | H left, M right (rear foot +-20 mm) |
| rear rail | feet x .297 / -.180, z 2.09, bar 23 mm | [M 12] | H |
| six loops on the rear wall | upper x .397 .033 -.366, z 2.38; lower x .428 .025 -.357, z 2.20; bar 11.6 mm | [M 12] | H |
| ventilator domes | VENTS (-.292,-1.040), (.108,-1.040), VR .202, 146 mm high, four low slots each | [M 12]; drawing S.VENTS_C, S.VENT_R is 14-38 mm further right and wider | M |
| antenna base | ANT (.680,.030), cone 114 mm high | [M 05,11]; drawing S.ANTENNA_C | M |
| antenna rod | 2.46 m in four parts | [E] 340 has none | L |
| MK-4 periscopes | places S.PERI_GUN, S.PERI_LOAD; head 117 mm diameter, 94 mm high | [B2]; 340 has lost its heads (photo 09 shows only bases), heads after photos of No. 101 and outside/26. HEADS = False leaves the bare bases | M |
| loader's hatch | S.LOADER_C, S.LOADER_R; one wide hinge in front | [B2][M roof photos of the pack] | M |

## Cupola (`cupola_ring`, `cupola_lid`; body belongs to `turret`)
Body S.CUPOLA_C, S.CUPOLA_R, S.CUPOLA_TOP_Z; five slits every 72 degrees, the first 44 degrees from the front to the left, z = roof + 47 mm [M 05,11,12] H; inner radius .318 [E]. Rim of the turning roof 11 mm thick [M 12]. Rear half = flap with two hinges at x +-.195, v +.034 from the middle [R fig 38, 39] M. Three-cornered stop, 146 mm high [M 12] H. Wire eyes at 192 and 85 degrees [M 11,12] H, a third one [E].
Underside of the lid: bare plate, no pad [R fig 36, 38]. Lock near its edge, scaled off fig 38 (0.68 mm to a dot): body 40 x 93 x 30 mm welded on, latch 26 mm wide with its nose bevelled below, handle 120 mm on a pivot 11 mm inward of the key's screw, coil spring, castle nut with a cotter [R fig 38, 39] M; width of body, latch and handle [E]. Stop of the pawl by the hinge 46 x 22 x 11 [R fig 38; width E]. The pawl itself, its bracket and loop (3, 6, 7 of fig 39) are not made. The loader's lid has "a lock and a stop like those of the cupola" [R p 58]: same parts, its body 44 mm high so that the latch passes under the rim [E].
In fig 38 the lid is a plate of about 19 mm level with the fixed half; here it is 10.5 mm and lies on top of it, the outside heights being those of the photos and the drawing. Colour of the underside not known, taken green [E].
Both lids, the turning roof and the head of the commander's MK-4 have an atlas of their own (`cup`): a man with his head out has the lid 8 to 30 cm from his eyes.

## Mantlet (`mantlet`, gun frame)
| part | size | source | conf |
|---|---|---|---|
| mask | radius .318 round the trunnion, half width .3615 about x +.010 | [M 05,09]; drawing .33 | H |
| band beside the sleeve | 17 mm proud, z -.070 .. +.110, sharp lower edge | [M 05,09,26] | M |
| sleeve | radius .178 -> .167, mouth at v .6465 (S.SLEEVE_FRONT_V) | [S][M 05,11] | H |
| four bolts | x bore +-.168, z +.124 and -.137, head 36 mm | [M 05,09,11] +-15 mm | H |
| coax opening / sight opening | x -.316 z -.010 / x .334 z -.002 | [M 09] / [M 05,11] | H |
| weld in cross strokes along the right edge | 28 mm wide, -19 .. +23 degrees | [M 09,26] | H |
| plug in the left flank of the sleeve | v .512, r 17 mm | [M 11] | M |
| inner moving shield | radius .196-.214, half width .455 | [E] | L |

## Barrel (`barrel`)
Trunnion S.TRUNNION_V, bore S.GUN_X / S.GUN_Z, muzzle S.MUZZLE_F. Outer radius .099 at the sleeve, .0808 at v 1.9, .0632 before the muzzle, slight thickening .0672 over the last 100 mm [M 05,12][B3] M. Bore 85 mm, 24 grooves 1.1 mm deep, one turn in 25 calibres [R][E for the twist] M; the grooves are cut only over the last .62 m.

## Marks (flat, lo = 0)
mats34.STATE 'used' / 'fresh' (present green coat): left number 340, v .635 .. .145, z 2.155 .. 2.385, star middle v -.246 z 2.285 [M 08,12] M; the right side is not on any photo of this coat: mirrored [E] L.
STATE 'old' (grey coat): number, star and name traced stroke by stroke from 05, 09, 11 (full/turret_marks.py) H; the star of the right side is almost gone on 09, its place is read there, its size taken from the left one, M.

## Left out on purpose
Marker lamp and its cable on the roof (photo 12), fitted after the war.

## Inside (`turret_inner`)
Hollow open up to the roof plate; white lining 3 mm in front of the casting, 5 mm thick; roof lining at S.TURRET_ROOF_Z - S.T_TURRET_ROOF - .0035; openings cupola r .322, loader r .262, periscopes r .062, antenna r .016, five slits, right slit, ring r .850. Wall thickness over the angle: `wall_t()` in turret_sdf.py.

## Deviations (model against photo, mm at the distance of the part; cameras of spec/cam_in.json, tool: silhouettes of the casting)
| photo | place | mm |
|---|---|---|
| 11 | rear left corner, z 1.94-2.33 | -3 .. +7 |
| 09 | rear right corner, z 1.92-2.38 | -7 .. +12 |
| 05 | right front corner, z 1.79-1.96 | -7 .. +17 |
| 09 | left front corner, z 1.88-2.19 | -6 .. +8 |
| 12 | rear right corner, z 1.85-2.42 | 16 .. 45 too wide |
| 12 | same photo, all points of both sides, with the casting turned to yaw -4.7 instead of -2.27 degrees and moved by x -12, F +16 mm | at most 21, 15 of 17 points within 8 |
The gun in photo 12 says yaw -2.3 .. -2.7, photo 09 does not allow a narrower corner: the two contradict each other, the middle is built. This is the worst open point.
Against the drawing (sheet 02, S.TURRET_PLAN_*): widest outline -34 .. +44, roof edge -43 .. +51 (measured 30 mm below its top, on the rounded shoulder), nose profile -20 .. +11. The large values are 340's own shape, taken from the photos: front corners rounder, left rear fuller.
