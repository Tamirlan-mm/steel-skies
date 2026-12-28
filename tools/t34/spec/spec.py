"""T-34-85 - SHARED SKELETON. Plain numbers only: no imports, no functions. Metres, degrees where a name ends in _DEG.
FRAME  x = vehicle LEFT +, F = forward +, z = up, F = 0 at the middle of the hull length. (x,F,z) is LEFT-HANDED.
       z = 0 is the ground of the FACTORY DRAWING. The real tank rides lower on its springs: the ground under the tracks of No. 340 is at z = GROUND_Z (0.065). Hull and turret keep the drawing's heights, the wheels stand higher. The final assembly moves everything down by GROUND_Z.
       TURRET ITEMS may be given as (x, v, w): F = TURRET_F + v, z = TURRET_Z0 + w (gun level, turret at 12 o'clock).
TAGS   [R p] Rukovodstvo po materialnoj chasti T-34-85 (1948), page   [B n] user's blueprint sheet n, scaled   [M name] measured in a photo through a solved camera
       [D] derived   [K] printed on sheet 1/2 of the owner's pack   [E] estimate, NOT a measurement        then H / M / L = confidence (H 5 mm, M 10-15 mm, L worse)
OWNER  the 'base' agent. Everyone else reads these names (S.NAME) and never copies the number, so a correction here moves every part.
STATE  second pass: drawings + 6 photos solved together (5 of No. 340, 1 of No. 35), 263 readings (spec/obs, full/bundle.py). [P] = result of that joint solve, with its own uncertainty in mm. Proof table: SPEC.md."""
# ============ overall
LEN_HULL   = 6.100     # [R] H over the fender flaps
LEN_GUN    = 8.100     # [R] H gun forward
WIDTH      = 3.000     # [R] H over the fenders
HEIGHT     = 2.700     # [R] H (2.72 in [B1])
CLEARANCE  = 0.400     # [R] H (340 measures 0.375-0.385)
GROUND_Z   = 0.065     # [P +-7] ground under the tracks of No. 340 in this frame; [R] gives 0.040-0.050 (clearance 400, periscope top 2700, deck 1700), No. 35 0.083
TRACK_GAUGE= 2.450     # [R] H between the middles of the tracks
TRACK_W    = 0.500     # [R] H
CONTACT_L  = 3.850     # [R] H
# ============ hull: side profile, OUTER faces of the plates, (F,z), from the nose clockwise seen from the left
NOSE       = (2.852, 0.780)     # [P +-15, 8] M (drawing 2.903, 0.762) joint of upper and lower front plate (sharp weld on 340, no cast beam)
GLACIS_TOP = (1.414, 1.610)     # [P +-10, 7] M glacis meets the hull roof
DECK_REAR  = (-2.250, 1.610)    # [P +-14, 7] M hinge line: roof edge over the upper rear plate
REAR_KNEE  = (-3.003, 0.920)    # [P +-17, 7] M (drawing -2.970, 0.918) lower edge of the upper rear plate
BELLY_REAR = (-2.523, 0.440)    # [P +-57, 9] M lower rear plate at 45 deg
BELLY_FRONT= (2.401, 0.440)     # [P +-33, 8] M lower front plate at 53 deg from the vertical
HULL_PROFILE = (NOSE, GLACIS_TOP, DECK_REAR, REAR_KNEE, BELLY_REAR, BELLY_FRONT)
GLACIS_DEG, NOSE_LOW_DEG, SIDE_DEG, REAR_UP_DEG, REAR_LOW_DEG = 60, 53, 40, 47.5, 45     # [K]+[B] from the vertical
HULL_ROOF_Z= 1.610     # [P +-7] H (drawing 1.597-1.625 depending on the view) top of the roof plate
HULL_FLOOR_Z=0.440     # [P +-8] M underside of the belly plate (drawing 0.427)
# ---- cross section, OUTER faces (half widths)
HULL_LOW_X = 0.915     # [B5 0.925][R fig 9 0.920][P 0.907 +-11] M vertical lower side plate
SPONSON_X  = 1.300     # [B5][B6][P 1.296 +-6] H lower outer corner of the slanting side plate (sits on the fender shelf)
SPONSON_Z  = 1.180     # [B3][B5][P 1.185 +-7] H height of that corner = upper face of the fender shelf / floor under the sponson
HULL_ROOF_X= 0.939     # [P +-6] H edge of the roof on the slanting side plate
SPONSON_FRONT = (1.300, 2.159, 1.180)   # [D][P 2.149 +-12] H (x,F,z) corner where side plate, glacis and shelf meet (+-x)
SPONSON_REAR  = (1.300, -2.719, 1.180)  # [D][B4][P -2.692 +-12] M the same at the rear: outer lower corner of the SIDE plate's end face. The upper rear plate lies BETWEEN the side plates (their 45 mm end faces are visible left and right of it, a dark gap between) [M 12]
FENDER_Z   = 1.180     # [P +-7] M upper face of the fender shelf at mid length
# ---- plate thickness [K] H, and the INNER faces that follow
T_GLACIS, T_NOSE_LOW, T_SIDE_UP, T_SIDE_LOW, T_REAR_UP, T_REAR_LOW = .045, .045, .045, .045, .045, .045
T_ROOF, T_DECK, T_FLOOR_FRONT, T_FLOOR_REAR, T_SPONSON_FLOOR = .020, .020, .020, .016, .020    # roof [K], others [E] M
HULL_LOW_X_IN = 0.870  # [D] inner face of the vertical side
HULL_ROOF_Z_IN= 1.590  # [D] underside of the roof
HULL_FLOOR_Z_IN=0.460  # [D] upper face of the floor plate
GLACIS_IN = ((2.8295, 0.741), (1.359, 1.590))    # [D] (F,z) two points of the inner face of the glacis (outer plane moved 45 mm inwards)
SIDE_IN   = ((1.2413, 1.180), (0.8973, 1.590))  # [D] (x,z) two points of the inner face of the slanting side
REAR_UP_IN= ((-2.205, 1.590), (-2.936, 0.920))  # [D] (F,z) two points of the inner face of the upper rear plate
# ---- bulkheads and deck borders (F)
BULKHEAD_ENGINE_F = -0.370  # [R fig 5, fig 32] M front face, measured by 'inside' twice (-0.36, -0.378): right behind the turret ring; fighting / engine compartment
BULKHEAD_FAN_F    = -1.665  # [E] M engine / transmission compartment (deck joint of [B4])
DECK_ENGINE = (-0.62, -1.645)     # [B4] M engine deck from under the turret to the joint
DECK_TRANS  = (-1.645, -2.245)    # [B4] M domed transmission cover
DECK_TRANS_TOP = (0.79, 1.740)    # [B6] M (half width, z) of the flat top of that cover; its flanks fall to HULL_ROOF_X, HULL_ROOF_Z
DECK_ENGINE_TOP_Z = 1.725         # [B3] M top of the raised middle of the engine deck
DECK_MESH = (0.705, -1.715, -2.160)       # [B4] M half width, F front, F rear of the wire mesh opening
ENGINE_HATCH = (0.245, -0.985, -1.530)    # [B4] M half width, F front, F rear of the lid over the engine
# ---- fenders
FENDER_X   = (1.300, 1.500)       # [B5] M inner (on the side plate) and outer edge of the shelf
FENDER_FRONT_X = (0.900, 1.500)   # [B4] M the front guard is wide: from the hull side to the outer edge
FENDER_FRONT = ((2.159, 1.180), (2.796, 1.182), (3.100, 0.880))   # [P +-13] M (F,z): start of the wide guard, bend, lower tip of the flap
FENDER_REAR  = ((-2.700, 1.180), (-3.002, 0.984))                 # [P +-30, 16] M (F,z): start of the rear flap, its tip
FENDER_REAR_X= (0.925, 1.500)     # [B4] M
FENDER_T   = 0.003     # [E] sheet
# ---- fittings on the hull
DRIVER_HATCH = ((0.553,1.522), (0.003,1.522), (0.003,1.207), (0.553,1.207))   # [M 15 front view of No. 101 +-15][M 09: 340 x 0.03..0.547, low edge 1.21] M corners of the lid's foot seen from the front (x,z); F from the glacis plane. The drawing has it 50 mm too far right (-0.050..0.509)
MG_C       = (-0.516, 1.290)      # [B5] M (x,z) middle of the ball; the armoured hood's foot runs x -0.765..-0.258, z 1.207..1.527
MG_HOOD    = (-0.765, -0.258, 1.207, 1.527)      # [B5] M x right, x left, z low, z high of the hood's foot
TOW_FRONT_X= 0.532     # [B5] M front hooks +-x, z about 0.99
TOW_REAR_X = 0.515     # [B6] M rear hooks +-x, z about 0.74
REAR_HATCH_C, REAR_HATCH_D = (0.0, 1.283), 0.548      # [P +-10, 8] M (x,z) and diameter of the round hatch in the upper rear plate
EXHAUST_X, EXHAUST_Z = 0.496, 1.169                   # [P +-4, 7] H +-x and z of the middle of the pipe mouth (drawing 0.460, 1.109)
EXHAUST_F = -2.861     # [P +-15] M F of the mouth: 0.13 m behind the plate at that height
FINAL_DRIVE = (-2.655, 0.658, 0.350, 0.645, 0.940)    # [M 12, by 'running'][B3] M housing: F, z, largest radius, x inner, x outer (+-); the 'running' module builds it (drawing radius .260 is wrong: the gear alone needs .30)
DRUM_D, DRUM_L = 0.354, 0.985                         # [P +-3, 10] H
DRUM_C     = ((1.249, -1.908, 1.547), (-1.249, -1.920, 1.547), (-1.249, -0.926, 1.547))    # [P +-7, 12, 7] H (x,F,z) middles: left rear, right rear, right front
# ============ turret and gun
TURRET_F   = 0.500     # [P 0.505 +-14][B3 0.480] M turret axis
TURRET_Z0  = 1.622     # [P +-8] M lower edge of the casting's collar on the hull roof
RING_D     = 1.600     # [K][B1] H clear diameter of the ring
TURRET_COLLAR_R = 0.955    # [B2][B3][B5] M outer radius of the round collar (stands 30 mm over the hull sides, true to the tank)
TURRET_FOLD_Z = 1.872  # [P +-7][M 02] H mould line (fold) of the casting; level from the rear wall to v = +0.74, then it climbs: z 1.953 at v 0.96, 2.040 at v 1.15 [M 02]
TURRET_BUSTLE_Z = 1.777 # [M 02 +-8][B2 1.798] H underside of the wide body over the rear deck
TURRET_WIDE_Z = 1.960  # [B5] M above this height the walls lean inwards
TURRET_ROOF_Z = 2.458  # [P 340 2.455, 35 2.457] H edge of the roof plate
TURRET_HALF_W = 0.990  # [B4][B5] M widest half width, at v = -0.16
TURRET_FRONT_V= 1.270  # [B2] M foremost point of the casting (z 2.045), without the mantlet
TURRET_REAR = ((-1.381, 2.463), (-1.494, 1.823))   # [B2] M (v,z) rear wall: roof edge, lower edge
TURRET_ROOF_FRONT_V = 0.590   # [B2] M where the flat roof ends and the front begins to fall
TURRET_NOSE_PROFILE = ((0.960,1.634),(0.960,1.721),(1.112,1.782),(1.203,1.879),(1.266,2.045),(1.224,2.223),(1.134,2.314),(1.007,2.380),(0.791,2.424),(0.590,2.473))   # [B2] M (v,z) at the side cheeks
# plan outlines (x, v), right side of the drawing mirrored (both sides agree within 15 mm): widest body (z 1.80-1.96) and roof edge
TURRET_PLAN_WIDE = ((0.418,1.247),(0.573,1.172),(0.650,1.065),(0.800,0.610),(0.975,0.058),(1.000,-0.165),(0.966,-0.422),(0.860,-0.910),(0.775,-1.120),(0.650,-1.265),(0.468,-1.413),(0.274,-1.460),(0.0,-1.474))   # [B2] M
TURRET_PLAN_ROOF = ((0.607,0.570),(0.828,-0.216),(0.808,-0.417),(0.496,-1.295),(0.428,-1.385))      # [B2] M
T_TURRET_FRONT, T_TURRET_SIDE, T_TURRET_REAR, T_TURRET_ROOF = .090, .075, .052, .018   # [K] M
CUPOLA_C   = (0.371, -0.418)    # [P +-6, 13] H (x,v) middle of the commander's cupola
CUPOLA_R   = 0.400     # [P +-4] H outer radius
CUPOLA_TOP_Z  = 2.690  # [B3] M top of the cupola lid without the periscope; the lid's upper rim: R 0.392, z 2.680 [P +-8]
LOADER_C   = (-0.436, -0.368)   # [B2] M (x,v)
LOADER_R   = 0.290     # [B2] M outer radius of the round lid
VENTS_C    = ((-0.278, -1.037), (0.070, -1.039))      # [B2] M (x,v) of the two domed ventilators, as drawn: not symmetrical about the axis
VENT_R     = 0.243     # [B2] M
PERI_CDR, PERI_GUN, PERI_LOAD = (0.365,-0.252), (0.498,0.151), (-0.462,0.421)   # [B2] M (x,v) MK-4 periscopes
ANTENNA_C  = (0.630, -0.014)    # [B2] M (x,v)
PORT_C     = (0.222, 1.976)     # [P +-15, 9; 35: 0.24, 1.979] H (v,z) round pistol-port plug in both side walls
GUN_X      = -0.040    # [B2][B4][B5] M the bore lies 40 mm to the RIGHT of the turret axis (all three views show it)
GUN_Z      = 2.070     # [P 340 2.086 +-10][M 35 2.055][R 2.020 above the REAL ground = 2.068 here][B2 nose arc is centred on 2.07] H line of fire = trunnion height
TRUNNION_V = 0.960     # [B2][B3] M trunnion ahead of the turret axis
MANTLET_OPEN = (0.368, 1.77, 2.329)      # [B2][B5] M half width (about x=0) and z low, z high of the front opening / visible mantlet
SLEEVE_FRONT_V = 1.606 # [B3] M front end of the cast sleeve round the barrel
GUN_L      = 4.645     # [R] H whole barrel with breech
MUZZLE_F   = 5.075     # [D] TURRET_F + TRUNNION_V + 3.615 [P 5.09 +-20]; LEN_GUN counted from the rear flap gives 5.05-5.10
GUN_UP_DEG, GUN_DOWN_DEG = 22, 5   # [R] H
# ============ running gear
WHEEL_R    = 0.415     # [R 27] H tyre radius (830 mm)
WHEEL_Z    = 0.517     # [P +-7] H as No. 340 stands today (drawing 0.452 over a ground at 0). WHEEL_Z - GROUND_Z = 0.452 = tyre + track, confirmed on No. 35
WHEEL_F    = (1.816, 0.875, -0.152, -1.026, -1.903)   # [P +-8] H, front to rear; both museum tanks have wheel 3 about 28 mm further back than the drawing (-0.124)
WHEEL_X    = 1.225     # [R] H middle of the double wheel = middle of the track
TYRE_W     = 0.148     # [R fig 195, by 'running'] M width of one tyre
TYRE_X     = (1.051, 1.199, 1.251, 1.410)      # [R fig 195] M inner tyre from-to, outer tyre from-to (+-x); outer edge in the photos 1.417 [P +-7]
WHEEL_DISC_X = (1.2085, 1.2415)  # [R fig 195] M middle planes of the two stamped discs: they stand back to back, 33 mm apart
HUB_X      = 1.451     # [P +-7] H outermost point of the hub cap
IDLER_HUB_X= 1.424     # [P +-7] H the same on the idler
SPROCKET_HUB_X = 1.362 # [P +-24] L the same on the sprocket
TRACK_X    = (0.975, 1.475)     # [D] H inner and outer edge
TRACK_PITCH= 0.172     # [R 27] H;  72 links a side, 36 with horn and 36 without
IDLER      = (2.578, 0.690)      # (F,z) [P +-11, 8] M (drawing 2.555, 0.700; it moves with the track tension)
IDLER_D    = 0.500     # [R 27] H
SPROCKET   = (-2.655, 0.658)     # (F,z) [B3][P +-18, 12] M
SPROCKET_D = 0.634     # [R 27] H (or 0.650)
ARM_R      = 0.425     # [M photo 02] M length of the swing arm (axle to wheel centre); [B3] gave .455
ARM_AXIS   = ((2.241,0.550),(1.300,0.550),(0.273,0.550),(-0.601,0.550),(-1.478,0.550))   # [M photo 02, No. 35: end caps of arms 1-3, z .555 .548 .532] M (F,z) axle of each swing arm, +-20 mm; [B3] gave z .504
