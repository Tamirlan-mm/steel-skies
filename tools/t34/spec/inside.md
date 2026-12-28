# Inside of the T-34-85: what the crew sees (agent `inside`; modules `full/hull_front.py`, `full/turret_in.py`, helpers `full/in_common.py`)
Tags: [R p] manual 1948, page or figure; [B n] blueprint sheet; [M photo] measured in a photo; [E] estimate. H = 5 mm, M = 10-20 mm, L = worse. All points are (x,F,z) of spec.py, turret at 12 o'clock, gun level. "Left" is the tank's left (+x). Places inside the turret depend on TURRET_F, GUN_X, GUN_Z, TRUNNION_V: the code uses the names, the figures here are for the spec of the second pass.
Photos used: inside/03 (panel of the Salpalinja tank, Czech plate, Soviet instruments), inside/04 (from the driver's hatch to the rear), inside/08-11, kubinka/04 (No. 35, turret from below). There is no photo of the inside of No. 340: this is a T-34-85 of 1945 after the manual, not proof of what lies in 340 today.

## 1. Instruments: value -> angle of the needle, clockwise from 12 o'clock for the reader
Each needle is its own group and is MODELLED AT ITS ZERO MARK. `PIVOTS[group]` = point and axis; a turn by + degrees moves it clockwise for the reader. Turn to apply = angle(value) - angle(zero). Between the pairs: linear.
| group | dial | range and marks | value: angle | source |
|---|---|---|---|---|
| needle_oiltemp | oil temperature, driver's panel, 2nd from the left | 0-120 degC, mark every 10, long every 20, figures 0 20 60 100 120 | 0: -70, 20: -46.7, 60: 0, 100: 46.7, 120: 70 | [M inside/03, dial unrolled about its axis] M +-3 deg |
| needle_water | water temperature, 3rd | the same | the same | the same |
| needle_oil | oil pressure, 4th | 0-15 kg/cm2, mark every 1, long every 5, figures 0 5 10 15 | 0: -66, 5: -22, 10: 22, 15: 66 | [M inside/03] M +-3 deg |
| needle_revs | rev counter, outer dial of the pair on the left | 0-2400 rpm, marks 100 / 500, figures 0 5 10 15 20 (x100) | 0: -125, 600: -62.5, 1700: 52.1, 1800: 62.5, 2400: 125 | place [R fig 6], scale [E] L |
| needle_speed | speedometer, inner dial of the pair, with mileage counter 01340 | 0-60 km/h, marks 2 / 10 | 0: -125, 10: -83.3, 30: 0, 55: 104.2, 60: 125 | place [R fig 6], scale [E] L |
| needle_amp | ammeter on the electric panel | -20..60 A, marks 5 / 20 | -20: -48, 0: -24 (zero), 20: 0, 60: 48 | [M inside/09] L |
| needle_volt | voltmeter beside it | 0-30 V, marks 2 / 10 | 0: -48, 12: -9.6, 24: 28.8, 30: 48 | panel [R fig 234], angles [E] L |
| needle_air | manometer of the air bottles, at the reducer valve | 0-250 kg/cm2, marks 10 / 50 | 0: -135, 50: -81, 100: -27, 150: 27, 200: 81, 250: 135 | figures and spacing [M inside/09], hose nipple taken as 6 o'clock, +-10 deg |
| clock_h, clock_m | clock, 1st on the panel | 12 h | 30 deg per hour / 6 deg per minute, both modelled at 12 | [R fig 6] M |
`needle_fuel` does NOT exist: the manual names no fuel gauge anywhere (tanks are measured with a dip stick), the panel holds clock, two thermometers and one manometer. The needle axis of the thermometers and of the oil manometer lies .35 R under the middle of the dial, below a dark mask: that is how the photo shows them.

Pointers and scales of the turret
| group | what | value: angle or travel | source |
|---|---|---|---|
| azimuth_pointer (turret) over ring_hull (hull) | red wire over the scale on the lower race, window at 85 deg left beside the gunner | scale 0-600 (60 figures, 1 division = 0.6 deg), 0 = turret at 12 o'clock; the pointer turns with the turret by itself | [R fig 41, p 55] M, numbering L |
| sight_drum | range hand wheel of the TSh-16; it has only a zero mark, the distances stand in the eyepiece | 0 at the mark; whole range of 4 deg sighting angle = 330 deg of the wheel (82 deg per degree) | place [R fig 60]; 4 deg [R p 19]; gearing [E] L |
| level_drum | drum of the side level, 100 divisions, figures 0-9 for the tens | 1 thousandth (0.06 deg) = +3.6 deg of the drum | [R p 88-89, fig 63] H |
| level_index | tab under the scale of hundreds "5 4 3 2 1 0 1" | 0 at rest; each 1-00 = .0075 m forward (`SLIDES`) | [R fig 63] M |
| level_tube | brass tube with the glass | turns by minus the set angle: 1-00 = -6 deg | [R p 89] H |
| level_bubble | the bubble | same turn as the tube, plus a slide of +-12 mm for +-1 deg between tube and horizon, towards the higher end | [R fig 63] shape M, sensitivity [E] |
| recoil_pointer | slides on the scale of the left guard plate | 0 = rest, moves back with the breech and STAYS there; marks 280, 300, 320 mm; red stop 320 | [R fig 57] M |
| radio_rx | receiver dial (disc turns under the red mark) | waves 150-240, 3 deg each: angle = -(wave-150)*3 | range [R 359], look [R fig 242], step [E] |
| radio_tx | transmitter hair line over a fixed half round scale | waves 160-225: 160 = -80 (modelled), 225 = +80 | range [R 359], look [R fig 242], step [E] |
| radio_ant | aerial tuning | 30 (modelled) .. 150 | [R fig 242] L |
| radio_mode | main switch | TPU -72, DP -36, PRM 0 (modelled), VYKL 36, PRD 72 | order [R 361], angles [R fig 242] L |
| radio_lid | box lid "ПОМНИ: ВРАГ ПОДСЛУШИВАЕТ" over the transmitter knobs | closed 0, open 105 | [R fig 242] M |

Normal values for the game [R 196-214, 320-335]
| | normal | limits |
|---|---|---|
| oil pressure | 6-9 kg/cm2 | not under 2: stop the engine; 0.5-1 before starting (hand or electric oil pump) |
| oil temperature | 60-90 degC | 105 |
| water temperature | 40-105 degC allowed, 70-90 usual [E] | driving from 40, highest 105 |
| revs | 1600-1700 (400 hp) | idling not above 600, 1750 = 450 hp, 1800 = 500 hp, 2050 without load, warming up 1000-1200; the counter's drive turns at half speed |
| air bottles | 150 kg/cm2 | start by air needs 40 in summer, 65 in winter |
| electrics | 24 V starter and turret motor, 12 V the rest | generator charges at 24-29 V |

## 2. Controls that move
| group | place (pivot) | motion |
|---|---|---|
| lever_l, lever_r | (.525 / -.085, 1.662, .565) | steering levers: lean 33 deg forward at rest, + 38 deg back to nearly upright [R p 228] |
| gear_lever | (-.255, 1.735, .640), second axis in PIVOTS_SIDE | upright = neutral. 1st back; 2nd left + back; 3rd left + forward; 4th right + back; 5th right + forward; reverse forward. +-14 deg along, +-9 deg across; the trigger on the grip must be squeezed for all forward gears but the 1st [R p 214, fig 148] |
| pedal_clutch, pedal_brake | (.340 / .085, 2.045, .500) | main clutch (left), brake (right): + 28 deg forward [E] |
| pedal_gas | (-.030, 2.030, .480) | + 22 deg [E] |
| lever_fuel | (.020, 1.605, .512) | hand throttle on its toothed quadrant, 0 = idle, + 70 deg = full [R fig 168] |
| mg_bow, mag_bow | (-.516, 2.100, 1.310) second axis in PIVOTS_SIDE | + 16 / - 6 deg height, +-6 deg side [R p 17]; the 63 round pan is a group of its own |
| lid_floor (hull) | from `hull_shell.PIVOTS` | escape hatch before the machine gunner |
| traverse_wheel | (.513, .617, 1.778) axis (.62,.785,0) | hand traverse; the handle lies at 2 o'clock; three catches: hand, motor right, motor left [R fig 45] |
| elev_wheel | (.345, .866, 1.648) axis (0,.83,.557) | elevation, one turn about 1.2 deg [E] |
| breech | slides back .300 (280-320) | recoil, frame `recoil` |
| breech_wedge | slides down .130 | opens at the end of the run-out; hand lever on the right |
| case_catcher | (-.040, .352, 1.731) | frame of the spent case bag on its front hinge: - lowers its rear end (empty the bag, 35 deg), + lifts it [E] |
| peri_gun, peri_load, peri_cdr | vertical axis through the ball | turn all round, tilt +10/-20 deg. The outer heads `head_gun`, `head_load`, `head_cdr` (turret.py) turn with them by the same angle; peri_cdr is carried by cupola_ring |
| pans, rounds, grenades | `layout()` | repeated parts, modelled once at the origin |
There is no belt anywhere: both DT guns feed from pans of 63.

### Travel checked against everything else inside (out/inside/travel.py, steps through the whole range)
Gun +22 / -5 deg, recoil .30 m, traverse and elevation wheels all round, three MK-4 all round, radio lid 105 deg, bow MG +16 / -6 and +-6 deg, steering levers 38, pedals 28 / 28 / 22, throttle 70, gear lever +-14 / +-9 deg: nothing cuts anything (only the teeth of the elevation sector and its pinion, which mesh). To get there these places left the first estimate [E]: recess in the right spring cover beside the bow MG, pan case on the turret wall 130 mm further back, cables of the VKU beside the cradle, lower front edge of the cradle shield and of the sector frame drawn back by 20-40 mm.

## 3. The five men: eye, device, direction, field
Eyes: sitting man of 1.70 m, eye .76-.79 over the pressed seat [E M].
| man | seat (middle, top) | eye | devices |
|---|---|---|---|
| driver | (.228, 1.385, .66), back z .65-1.14 | hatch open (.228, 1.50, 1.43); closed (.272, 1.70, 1.305) forehead on the pad of the lid | two mirror periscopes in the lid, glasses at (.378 / .166, 1.803, 1.312), .120 x .027, looking forward; the left one turned about 5 deg outwards; each about 45 x 10 deg, together about 100 deg, first ground seen 5-6 m ahead [R p 30; field E]. Lid open: free view |
| machine gunner | (-.470, 1.385, .66) | (-.568, 1.77, 1.34) at the rubber cup of the telescope | PPU-8T on the DT: 1.15 x, field 25 deg, exit pupil 4.6 mm, moves with the gun [R p 19]. No other device: he is blind to the sides |
| gunner | (.380, .430, 1.44) | (.334, .575, 2.068) at the TSh-16; (.498, .60, 2.29) at the periscope | TSh-16: 4 x, field 16 deg, exit pupil 5.5 mm, hinged, eye end stays when the gun moves [R p 19, fig 60]; MK-4: 1 x, 26 deg high x 70 wide [E], 360 deg; slit in the left wall (.887, .500, 2.148) with glass block .129 x .034 |
| commander | round folding seat (.379, .019, 1.745) | (.371, .06, 2.50) standing or sitting on the raised seat | five slits in the cupola wall, middle z 2.505, at 44, 116, 188, 260, 332 deg to the left of forward (turret's constant SLA), glass .125 x .044; MK-4 in the front half of the cupola roof, window at (.365, .219, 2.516) |
| loader | (-.483, .427, 1.39) on three straps: two on the ring clamps, the third on the gun cradle [R p 58-59]; here its hook hangs under the right trunnion bracket, so that it need not move with the gun | (-.462, .60, 2.29) | MK-4 (as the gunner's); slit in the right wall (-.887, .500, 2.148); two pistol ports z 1.976 |
TSh-16 more: sighting angle to 4 deg, adjustment +-14 thousandths, line of sight +40/-15 deg, 15 kg.

## 4. Ammunition: 60 rounds, 1890 for the DT [R p 48-52, figs 32-34]
Case base -> direction of the shell. Round 100 mm over the rim, .985 long (HE), .899 (AP). `hull_front.cells()`, `turret_in.bustle_cells()`, `right_cells()` give all of them to the code.
| place | count | base (x,F,z) | axis | drawn as |
|---|---|---|---|---|
| five floor boxes across, 6 each | 30 | x .675 (5th box .480); F .898/1.016, .623/.740, .326/.444, .062/.180, -.218/-.100; z .558, .672, .786 | to the right (-1,0,0) | closed boxes with rubber mats |
| box along the right side | 5 | (-.667/-.562/-.457, .045, .560), (-.614/-.510, .045, .675) | forward (0,1,0) | closed box |
| standing, front right | 2 | (-.795, 1.470 / 1.340, .490) | up | round_hull_ap |
| standing at the engine wall | 3 | right (-.662, -.090 / -.212, .490); left (.655, -.120, .490) | up | round_hull_he, round_hull_ap |
| turret bustle, 4 rows of 4 | 16 | x -.452; F -.430 -.553 -.677 -.800; z 1.878 2.003 2.128 2.252 | to the left (+1,0,0) | round_tur_ap, round_tur_he |
| turret right wall, one over the other | 4 | (-.727, -.385, 1.862) (-.714, -.385, 1.988) (-.662, -.385, 2.112) (-.617, -.385, 2.232) | forward along the wall (.17,.98,0) | round_tur_ap, round_tur_he |
56 rounds = the bustle with 12. That the bases of the bustle rounds point to the loader is [E]; the split AP / HE is free (stock [R p 48]: 36 HE, 14 AP, 6 subcalibre + 4).
Pans of 63: 15 on the glacis before the machine gunner, 6 in the column on the right, 5 on the floor left of the driver, 4 in a case on the turret's right front wall (middles (-.67, .85, 2.02) (-.50, .785, 2.02) (-.65, .91, 2.02) (-.48, .85, 2.02); the case ends 15 mm beside the grip of the DT), 1 on each gun (30 in the racks = 1890). Hand grenades F-1: 20 in nests on the left side board by the gunner (.80, .02, 1.05-1.48); bag with 36 signal rockets beside it (.79, -.26, 1.18) [R p 48 names them at the gunner; the exact place and the nests E].

## 5. Devices
The bow MG stands in hull's ball (`hull_shell.MGP`), its bore 21.5 mm under the middle of the ball; an oval clamp plate .37 x .50 closes the opening in the lining.
| device | place (middle) and size | colour, lettering | source |
|---|---|---|---|
| driver's panel | (.228, 2.17, 1.05) .292 x .128, under the hatch | black, four dials of 49 mm glass at 71 mm pitch, plates "МАСЛО 60-90, не выше 105", "ВОДА не ниже 40, не выше 105", "ДАВЛ. МАСЛА 6-9 кг/см2, не ниже 2" | [R fig 6][M inside/03] M; words of the plates E |
| rev counter + speedometer | (.777, 1.572, 1.328), (.694, 1.608, 1.345), dial 80 mm | black dials on a white slanted plate | [R fig 6] M |
| electric panel | (.80, 1.52, 1.16) .20 x .19 x .095 on four rubber mounts | black, 5 fuses behind a window, switches "ЗАДН. ЩИТОК ДАЛЬН. БЛИЖН.", red horn button | [R fig 234][M inside/03, 09] M |
| regulator RRA-24F, starter button KS-31 | (.87, 1.47, 1.39), (.69, 1.54, 1.43) | black, button red | [R fig 211, 6] M |
| air bottles | axes (F,z) (2.44, .748) and (2.31, .655), dia .114, .88 long | grey-blue in straps | [R fig 5] M |
| hand fuel pump | (.212, 2.17, .72), foot on the floor, clear of the lower air bottle | steel | [R fig 6] M |
| reducer valve with manometer | (.80, 1.315, 1.225) | brass | [R fig 6] M |
| fire extinguisher, grease gun, fuel and air cocks | (.80, 1.33, .47-.82), (.82, 1.58, .69-1.0), (.80, 1.48, .735) | red, green, brass | [R fig 6] M |
| gear box of the lever, tool box | (-.255, 1.72, .46-.66), (-.128, 1.315, .59), on feet, the control rods run under it [E] | green, grey-blue | [R fig 148] M |
| covers of the front springs | x +-(.60..88), F 1.62-2.00 | grey-blue | [R fig 5, 9] M |
| side boards and spring shafts | x +-.735 below, +-.857 under the roof | grey-blue | [R fig 29][M inside/04] M |
| bearing tubes of the front swing arms | from the side armour to x +-.307, dia .111, axis on `ARM_AXIS[0]`, each on a bracket of the belly, inner end plugged | grey | ten tubes, five a side [R p 38]; end and width [M photo inside/03, scaled by the pan rack] M |
| engine wall | F BULKHEAD_ENGINE_F, middle sheet with round fan opening dia .19 at (-.008, 1.423), four ribbed doors, 11 latches | grey-blue; plate "ВНИМАНИЕ" with five rows, cream on black | [R fig 29, 30][M inside/04, kubinka/04] M; two rows of the plate cannot be read and are only lines |
| VKU-27 (rotating contact) | axis = turret axis, platform z .948; pipe straight up to z 1.27, then to the left to x .19, braided cable up beside the cradle (x .245) to a box under the left trunnion bracket. Photo inside/04 shows the bend about .15 m higher; at that height (z 1.42) the counterweight of the gun touches it from +14 deg on, so it stays lower | grey | [R fig 5, 232][M inside/04] M |
| mass switch, emergency light, TPU No 3 | (-.75, 1.51, .585), (-.86, 1.085, 1.475), (-.19, 1.99, 1.33) | black | [R fig 233, 236] M |
| turret ring | inner edge R .85, 11 clamps on a 30 deg pitch, stopper at 66 deg right, teeth of the lower race under the clamps | clamps white, race bare steel | [R fig 41-43][M kubinka/04] M |
| traverse gear with motor MB-20 and rheostat box | (.51, .62, 1.78) dial face dia .27, motor dia .109 above | green, motor black, "ПРАВОЕ / ЛЕВОЕ ВРАЩЕНИЕ БАШНИ" | [R fig 45] shape M, scale E +-15 % |
| elevation gear, sector | casing (.32, .95, 1.81) dia .18, sector radius .525 | green, wheel rim black dia .17 | [R fig 57-59] M |
| gun: cradle dia .29, breech .34 x .62 x .41, brake and recuperator under the breech at x GUN_X +-.066, z 1.802 | | green, bare wedge and loading tray | [R fig 53-57] M |
| guard, yoke with five balance plates, electric trigger, spent case bag | left plate x .153, F .36-1.07 | green, weights grey | [R fig 57][M inside/04, kubinka/04] M |
| coax DT | (-.316, 1.09, 2.06) | gun steel, canvas case bag | [R fig 61] M |
| TSh-16 | tube axis (.334, z 2.068), F .60-1.72 | black, rubber cup, brow pad, strap hanger from the roof | [R fig 60] M |
| radio 9-RS | front middle (.70, .17, 1.985), .360 x .231 x .180 on shock mounts | black, louvres, leather handle | look [R fig 240, 242], size [E] +-10 % |
| TPU-3-bis-F No 1, No 2 | (.73, .60, 2.26) left of the gunner, (.80, .39, 2.25) ahead of the radio | black, red lamp, "ТПУ-3 АППАРАТ № 1 / 2" | [R p 368, fig 7] M |
| fuse panel of the turret | (.66, .86, 2.20) | black frame, 5 fuses 40 10 10 20 20 A, "ОБОГР. ТШ", "ОСВЕЩ. ТШ" | [R fig 231] M |
| two fans MV-12 | under the domes (`VENTS` of turret.py), ring dia .30 | white, motor black, "ВРАЩЕНИЕ МОТОРА МВ 12" with arrow | [R fig 224] M |
| MK-4 inside | body .092 x .06 x .17, window .076 x .046 | black, brow pad rubber | [R fig 16] M |
| gunner's seat, commander's seat, loader's strap seat, foot rest | see part 3; foot rest (.38, .175, 1.31) | black leather cloth (material `leather_seat`), grey undersides | [M inside/04, kubinka/04][R fig 7] M |
| three dome lamps, two in the cupola | (-.215, .83, 2.43) and others | white rim, glass | [R fig 230] places L |
Colours: turret white to light grey, hull grey-blue, gun, cradle, guards and traverse gear olive khaki without rain streaks (`green_in`), radio and telephones black [M kubinka/04, inside/04].

Compared side by side: out/inside/cmpD.jpg (photo inside/03, driver's place), cmpA.jpg (photo inside/04, from the driver's hatch), cmpL.jpg (photo kubinka/04, turret from below), cmpR.jpg (radio against [R fig 242]).

## 6. Left out on purpose
Bearing tubes of the swing arms 2 and 3: the manual says they are there [R p 38], but their inner ends lie behind the pans and the side boards and no source gives a length.
Modern heater ducts and the green box of photo inside/04, blue tarpaulin of kubinka/04, the electric drive KR-31 with the commander's button (only the last tanks, [R p 380]: 2-2.5 to 24-26 deg/s; the commander's button turns the turret at 20-24 deg/s): built is the two-step drive of the main text (12 deg/s direct, 1.5-2 deg/s through the rheostat).
Photo inside/04 also shows a rack for 12 pans on the right side board; the manual's own count (15 + 6 + 5 + 4) does not have it, so it is not built. If the owner wants that look, it can go to (-.735, .55, 1.15).
