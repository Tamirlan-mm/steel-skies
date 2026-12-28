# Engine, transmission, tanks: place and size of every unit (agent `running`; module `full/engine.py`, group `engine`)
Frame of `spec.py`: x left +, F forward +, z up, F 0 = middle of the hull. Boxes are the bounding boxes of the BUILT objects, metres: centre (x, F, z) and HALF size (x, F, z). They are printed from the module by `../t34run/mkeng.py`, so they always agree with the picture.
Tags: [R] manual 1948 with figure; [M photo n] photo n of the engine pack (V-2 at Parola and Kubinka, T-34 gearbox at Parola); H / M / L = how sure: M about +-20 mm, L about +-50 mm. Rows without a letter: M.
Where the last but one column says cylinder, a cylinder fits better than the box.

| unit | centre x, F, z | half size x, F, z | shape | source |
|---|---|---|---|---|
| `engine_crankcase` | (0.000, -1.022, 0.903) | (0.301, 0.634, 0.274) | box; crank axis z 0.876, F -.42...-1.66 | [R fig 5, 90, 91, 105] V-2 [M photo 04-06] |
| `engine_bank_l` | (0.218, -1.025, 1.259) | (0.197, 0.565, 0.250) | box round one row of 6 cylinders, tilted 30 deg from the vertical; bore 150, stroke 180, pitch 175 | [R ch. engine] [M photo 04-06] |
| `engine_bank_r` | (-0.218, -1.025, 1.259) | (0.197, 0.565, 0.250) | box round one row of 6 cylinders, tilted 30 deg from the vertical; bore 150, stroke 180, pitch 175 | [R ch. engine] [M photo 04-06] |
| `exhaust_collector_l` | (0.372, -1.050, 1.208) | (0.075, 0.568, 0.102) | lying tube along the outer side of the heads | [M photo 04-06] |
| `exhaust_collector_r` | (-0.372, -1.050, 1.208) | (0.075, 0.568, 0.102) | lying tube along the outer side of the heads | [M photo 04-06] |
| `injection_pump` | (0.000, -1.066, 1.260) | (0.046, 0.384, 0.086) | box in the V | [R fig 107] [M photo 04] |
| `fuel_filter` | (0.012, -0.620, 1.379) | (0.052, 0.048, 0.111) | cylinder, axis z, r .048 | [M photo 04] |
| `oil_filter` | (0.183, -0.520, 0.659) | (0.058, 0.102, 0.058) | cylinder, axis F, r .058, low at the left front | [R fig 101] M |
| `generator` | (-0.302, -0.805, 0.974) | (0.091, 0.170, 0.091) | cylinder, axis F, r .091; right side of the crankcase | [R fig 90] M |
| `water_pump` | (0.000, -0.478, 0.566) | (0.098, 0.098, 0.072) | box under the front end | [R fig 105] |
| `fan_flywheel` | (0.000, -1.826, 0.876) | (0.409, 0.104, 0.409) | cylinder, axis F, r 0.409, centre (0, -1.826, 0.876) | [R fig 118] M; see guesses |
| `main_clutch` | (0.000, -1.881, 0.876) | (0.203, 0.089, 0.203) | cylinder, axis F, r .203, inside the fan | [R fig 116, 118] M |
| `gearbox` | (0.000, -2.382, 0.849) | (0.374, 0.336, 0.171) | box; split plane z 0.876; output axis F -2.510 | [R fig 130-134] [M photo 12-14] |
| `gearbox_selector_a` | (0.170, -2.400, 1.045) | (0.088, 0.043, 0.026) | box on the lid | [M photo 12, 13] |
| `gearbox_selector_b` | (-0.150, -2.540, 1.045) | (0.088, 0.043, 0.026) | box on the lid | [M photo 12, 13] |
| `starter` | (0.000, -2.221, 1.203) | (0.099, 0.187, 0.099) | cylinder, axis F, r .098, above the gearbox | ST-700 [R fig 9] [M photo 12] |
| `side_clutch_brake_l` | (0.502, -2.510, 0.876) | (0.110, 0.261, 0.261) | cylinder, axis x, r .262 with the band, centre (F -2.510, z 0.876) | drum 500 mm, band 200 mm [R ch. side clutches] H |
| `side_clutch_brake_r` | (-0.502, -2.510, 0.876) | (0.110, 0.261, 0.261) | cylinder, axis x, r .262 with the band, centre (F -2.510, z 0.876) | drum 500 mm, band 200 mm [R ch. side clutches] H |
| `final_drive_l` | (0.792, -2.655, 0.658) | (0.147, 0.350, 0.350) | cylinder, axis x, r .350 (geometry in group `running`) | S.FINAL_DRIVE [M 12] |
| `final_drive_r` | (-0.792, -2.655, 0.658) | (0.147, 0.350, 0.350) | cylinder, axis x, r .350 (geometry in group `running`) | S.FINAL_DRIVE [M 12] |
| `radiator_l` | (0.557, -1.025, 1.038) | (0.132, 0.590, 0.459) | box; the slab is .12 thick and leans: upper edge (x 0.484, z 1.455), lower edge (0.630, .615) | [R fig 9, 101] M |
| `radiator_r` | (-0.557, -1.025, 1.038) | (0.132, 0.590, 0.459) | box; the slab is .12 thick and leans: upper edge (x 0.484, z 1.455), lower edge (0.630, .615) | [R fig 9, 101] M |
| `oil_radiator` | (0.606, -1.047, 1.258) | (0.042, 0.517, 0.109) | box, leaning with the left radiator | [R fig 8 no 17, fig 101] M |
| `oil_tank_l` | (0.783, -1.210, 0.972) | (0.080, 0.406, 0.350) | box, front and rear edge lean back .40 m per m; 57 l, 40 l filled | [R p. 128, fig 97] M |
| `oil_tank_r` | (-0.783, -1.210, 0.972) | (0.080, 0.406, 0.350) | box, front and rear edge lean back .40 m per m; 57 l, 40 l filled | [R p. 128, fig 97] M |
| `fuel_middle_l` | (0.783, -0.624, 0.927) | (0.080, 0.232, 0.423) | wedge, rear edge leans back .40 m per m; 45 l | [R fig 8 no 5, fig 79] M |
| `fuel_middle_r` | (-0.783, -0.624, 0.927) | (0.080, 0.232, 0.423) | wedge, rear edge leans back .40 m per m; 45 l | [R fig 8 no 5, fig 79] M |
| `fuel_rear_l` | (0.985, -1.995, 1.308) | (0.208, 0.290, 0.207) | box in the sponson behind the partition; 72 l with its leg | [R fig 9, 80] M |
| `fuel_rear_r` | (-0.985, -1.995, 1.308) | (0.208, 0.290, 0.207) | box in the sponson behind the partition; 72 l with its leg | [R fig 9, 80] M |
| `fuel_rear_leg_l` | (0.820, -2.062, 0.965) | (0.042, 0.224, 0.165) | lower part of the same tank, inside the vertical side | [R fig 80] M |
| `fuel_rear_leg_r` | (-0.820, -2.062, 0.965) | (0.042, 0.224, 0.165) | lower part of the same tank, inside the vertical side | [R fig 80] M |
| `spring_shaft_4_l` | (0.788, -0.830, 0.909) | (0.074, 0.298, 0.446) | box leaning back .40 m per m, walls 4 mm, two springs inside | [R fig 8, 191] M |
| `spring_shaft_4_r` | (-0.788, -0.830, 0.909) | (0.074, 0.298, 0.446) | box leaning back .40 m per m, walls 4 mm, two springs inside | [R fig 8, 191] M |
| `spring_shaft_5_l` | (0.788, -1.645, 0.909) | (0.074, 0.298, 0.446) | same | [R fig 8, 191] M |
| `spring_shaft_5_r` | (-0.788, -1.645, 0.909) | (0.074, 0.298, 0.446) | same | [R fig 8, 191] M |
| `battery_front_l` | (0.425, -0.738, 0.599) | (0.115, 0.288, 0.101) | box, 6-STE-128 | [R ch. electrics, fig 5] M |
| `battery_front_r` | (-0.425, -0.738, 0.599) | (0.115, 0.288, 0.101) | box, 6-STE-128 | [R ch. electrics, fig 5] M |
| `battery_rear_l` | (0.425, -1.334, 0.599) | (0.115, 0.288, 0.101) | box, 6-STE-128 | [R ch. electrics, fig 5] M |
| `battery_rear_r` | (-0.425, -1.334, 0.599) | (0.115, 0.288, 0.101) | box, 6-STE-128 | [R ch. electrics, fig 5] M |
| `air_cleaner_l` | (0.642, -1.930, 1.241) | (0.118, 0.119, 0.221) | cylinder, axis z, r .116 | [R fig 9, 76-78] M |
| `air_cleaner_r` | (-0.642, -1.930, 1.241) | (0.118, 0.119, 0.221) | cylinder, axis z, r .116 | [R fig 9, 76-78] M |
| `air_cleaner_dustbox_l` | (0.587, -1.995, 0.757) | (0.125, 0.133, 0.263) | box under it | [R fig 76] L |
| `air_cleaner_dustbox_r` | (-0.587, -1.995, 0.757) | (0.125, 0.133, 0.263) | box under it | [R fig 76] L |
| `heater_box` | (0.000, -1.790, 1.421) | (0.185, 0.090, 0.085) | box over the fan, joins both air ducts | [R fig 76] M |
| `exhaust_pipe_l` | (0.437, -2.076, 1.198) | (0.119, 0.465, 0.079) | pipe r .0555 from the engine to the rear plate, slanting outward | [R fig 9] M |
| `exhaust_pipe_r` | (-0.437, -2.076, 1.198) | (0.119, 0.465, 0.079) | pipe r .0555 from the engine to the rear plate, slanting outward | [R fig 9] M |

## Figures of the manual used
V-12, 60 deg, bore 150, stroke 180 mm, dry mass 950 kg [R]; main clutch 120 kg; side clutch with drum 140 kg, 18 springs; brake band 200 mm wide; final drive ratio 5.7; gearbox 5 forward gears, 1 reverse; fuel inside: per side 100 l in the fighting compartment (agent `inside`), 55 l beside it, 45 l middle tank of the engine bay, both rear tanks together 145 l; oil 2 x 57 l (40 filled); water 75 l.

## What holds what
Crankshaft, clutch, gearbox shaft and side clutches lie on ONE height, z 0.876; the starter pinion runs in the toothed ring of the flywheel (z 1.203). Side clutch axis (F -2.510) to sprocket axis (F -2.655, z 0.658) = .262 m, the distance of the two gears of the final drive.
Fan partition: sheet at `S.BULKHEAD_FAN_F` = -1.665 with a round opening r 0.417. The fan sucks air through the deck grilles and both radiators and blows it out through the rear grille.
Moving parts: fan with clutch (objects `fan*`, `starterring`, `starterweb`, `clutch*`) turn about the axis x 0, z 0.876; side clutch drums (`sidedrum`, `sidehub`, `sidebolt`, `sideshaft`) about F -2.510, z 0.876. They are separate objects inside the one group `engine`.

## Guesses [E], and why
- Height of the crank axis z 0.876 +-15 mm: from the manual's section (fig 5), scaled on the hull height.
- Side clutch axis F -2.510 +-20 mm: gear distance .262 lies between .235 [fig 5] and .275 [fig 116].
- Fan diameter 0.814 (.818 over the front ring): the manual's figures give .84 (fig 116), .85 (fig 118), .88 (fig 9); the floor plate leaves room for no more. 24 blades: from the spacing of about a dozen that photo 12 shows.
- Lean of the radiators and gap to the tanks +-20 mm (fig 9 is a sketch, not to scale). Place of the air cleaners along F +-50 mm.
- Size of the batteries (.230 x .576 x .202) from the type 6-STE-128, not from a drawing.
- Layout of thin pipes, cables and clamps follows the photos of the V-2; which way each runs inside this hull is not shown anywhere.
- Colours: tanks and shafts light grey-blue, radiators and gearbox black, engine bare aluminium, air pipes steel. The only colour photo of a T-34-85 bay (photo 01, Salpalinja, through the engine wall) shows weathered metal, so the first paint is a guess.
