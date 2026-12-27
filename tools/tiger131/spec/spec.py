"""
TIGER 131 (chassis 250122) - SHARED SKELETON.  Plain numbers only: no imports, no functions.  Metres, degrees where a name ends in _DEG.

FRAME     x = vehicle LEFT +,  F = forward +,  z = up.   (x,F,z) is LEFT-HANDED: do not take naive cross products.
          This is exactly the frame of cameras.json / proj.py, so every number here can be projected on the photos without an offset.
          TURRET ITEMS are given as (x, v, w):  F = TURRET_F + v   and   z = TURRET_Z0 + w   (gun level, turret at 12 o'clock).

GROUND    !!! The ground is at z = GROUND_Z = +0.010, NOT at 0 (that is what the solved photos give with the wheel anchor z 0.510).
          Build everything in this frame, then move the finished ROOT once by dz = -GROUND_Z.  Never shift single parts.

PUBLISHED F = 0.282 + f (f = distance ahead of the turret axis),  z = z_published + 0.022
DRAWINGS  (running gear excepted: wheels and track sit on their own axle height 0.510, see RUNNING GEAR)

AREA FILES -> THIS FRAME           add to F                         add to z
   hull.md  (published numbers)     +0.152                           -0.013
   hull.md  ([M] = photo numbers)   +0.152                            0 from the nose to mid-length, falling to -0.013 at the rear plate
   rear.md                          +0.152 (or its P + 0.282)        +0.022
   engine.md                        +0.152                           +0.022
   hull_in.md                       +0.152                           -0.018
   running.md                        0                               +0.010 wheels and track, +0.022 axes fixed in the hull
   turret_in.md                     F = 0.282 + v                    z = 1.832 + w  (it says 1.843)
   cameras.md                        0                                0

TAGS      [P page] published on https://tiger1.info/EN/<page>.html (mostly the survey of this very vehicle or a German drawing)
          [M nn]   measured in photo nn of the pack (big = ref/big1920.jpg) through proj.py       [S] scaled from a published drawing
          [D]      derived from the other numbers here      [E] estimate, NOT a measurement          then H / M / L = confidence
"""

# ============================================================ 1. DATUMS
GROUND_Z      = 0.010     # [D] axle 0.510 - tyre 0.400 - link 0.100. Floor contact read in 01/09, 01/10: 0.0215 +-0.015.  M
F_PUBLISHED_0 = 0.282     # F = this + f                                                       [M cameras.md] H +-0.01
Z_PUBLISHED_0 = 0.022     # z = published height + this                                        [M cameras.md] H +-0.006
TURRET_F      = 0.282     # turret rotation axis. Free photo fit 0.298.                         [P+M] H +-0.02
TURRET_X      = 0.0
TURRET_Z0     = 1.832     # lower edge of the turret side wall (w = 0) = top of the hull seating ring   [P Turret-dimensions] H

# ============================================================ 2. HULL SHELL
# ---- side profile, OUTER faces, (F, z). [P Hull-dimensions, Roof-height] H (2 mm at the front, several mm at the rear)
HULL_PROFILE = {
 'driver_plate_top'      : ( 2.524, 1.877),   # front top edge, |x| <= 1.18 (photos read 1.874)
 'driver_plate_at_roof'  : ( 2.533, 1.822),
 'driver_plate_foot'     : ( 2.593, 1.442),   # A. Photos read 1.455 = top of the weld bead that lies in this corner
 'nose_top'              : ( 3.377, 1.304),   # B front edge of the glacis
 'nose_bottom'           : ( 3.088, 0.685),   # C
 'lower_nose_to_belly'   : ( 2.699, 0.487),   # lower edge of the side plates, 5 mm below the belly plate
 'belly_rear'            : (-2.110, 0.487),
 'rear_knee'             : (-2.291, 0.639),   # D
 'rear_plate_at_roof'    : (-2.478, 1.822),
 'rear_plate_lip_top'    : (-2.482, 1.847),
 'rear_lip_front'        : (-2.433, 1.822),
}
# closed outer polygon, front top -> nose -> belly -> rear -> roof
HULL_SIDE_POLY = [(2.524,1.877),(2.593,1.442),(3.377,1.304),(3.088,0.685),(2.699,0.487),(-2.110,0.487),(-2.291,0.639),
                  (-2.478,1.822),(-2.482,1.847),(-2.437,1.847),(-2.433,1.822),(2.462,1.822),(2.477,1.877)]
# INNER faces of the same plates (outer line moved in by each thickness), same order: roof front, driver plate foot, nose top, nose foot, floor front, floor rear, knee, roof rear   [D] H
HULL_INNER_POLY = [(2.435,1.797),(2.499,1.398),(3.249,1.266),(2.984,0.700),(2.626,0.517),(-2.052,0.517),(-2.212,0.651),(-2.393,1.797)]
RIDGE_FLAT       = 0.047    # flat top of the driver plate, front to back; then a slope to a foot on the roof at F 2.462   [P Roof-height] H
RIDGE_LEVEL_X    = 1.18     # ridge level to here, then a straight fall ...                       [M 5 photos] H +-0.02
RIDGE_END        = (1.570, 2.527, 1.846)   # ... to the plate's outer top corners (x,F,z)         [M 7 photos] H

ROOF_Z           = 1.822    # roof top. ONE level from the driver plate to the engine deck: NO superstructure step (photos 1.825)  [P+M] H
ROOF_IN_Z        = 1.797
BELLY_Z          = 0.492    # belly underside; BELLY_Z - GROUND_Z = 0.482 clearance today (drawing 0.470)   [P+M] H
FLOOR_IN_Z       = 0.517    # hull floor, upper face
CLEAR_HEIGHT     = 1.280

SUPER_X_OUT      = 1.570    # superstructure side                                               [P] H
SUPER_X_IN       = 1.490
LOWER_X_OUT      = 0.960    # lower hull side
LOWER_X_IN       = 0.900
TOW_PLATE_FRONT  = [(3.388,1.293),(3.412,0.896),(3.346,0.732),(3.293,0.614),(3.117,0.475)]  # (F,z) front outline of the lower side plates, x 0.900-0.960  [M big,04,08] M-H
SHACKLE_BOLT     = (3.370, 0.965)          # (F,z), axis along x, bolt ends |x| 0.81 and 1.05     [M 6 photos] H

T_DRIVER_PLATE   = 0.100    # 9 deg from vertical, top leans back                               [P Hull-dimensions] H
T_GLACIS         = 0.060    # 10 deg from horizontal
T_NOSE           = 0.100    # 25 deg from vertical, bottom leans back
T_LOWER_NOSE     = 0.060    # 27 deg from horizontal
T_REAR           = 0.080    # 9 deg, top leans REARWARD
T_REAR_LOWER     = 0.060    # 40 deg from horizontal
T_SUPER_SIDE     = 0.080
T_LOWER_SIDE     = 0.060
T_ROOF = T_BELLY = T_SPONSON_FLOOR = 0.025
ANGLE_DRIVER_DEG, ANGLE_GLACIS_DEG, ANGLE_NOSE_DEG, ANGLE_LOWER_NOSE_DEG, ANGLE_REAR_DEG, ANGLE_REAR_LOWER_DEG = 9, 10, 25, 27, 9, 40

# lower edge of the side plate = underside of the sponson, (F, z) front to rear; level across the tank   [M 01/13 17 points + P within 9 mm] H
SPONSON_BOTTOM   = [(2.610,1.334),(2.145,1.334),(0.324,1.211),(-2.364,1.121)]
# sponson floor, UPPER face, inside the hull = underside + 25 mm, ONE straight plate from F 0.324 to the front plate: there it keeps climbing at the same slope
# while the edge of the side plate goes level. The bin K drawing gives 1.317 and 1.386 at the first two points: 4 mm off this line.      [D, checked by P Front-ammunition-bin] M-H
SPONSON_FLOOR_IN = [(2.492,1.382),(1.442,1.312),(0.324,1.236),(-0.718,1.201),(-2.340,1.147)]

# ============================================================ 3. HULL ROOF
ROOF_HOLE_R      = 1.010    # hole in the roof plate, on the turret axis                        [P Turret-seating-ring] H
SEAT_RING_R_OUT  = 1.085    # seating ring, stands 10 mm above the roof (top = TURRET_Z0)
SEAT_RING_R_IN   = 0.950
SEAT_RING_BOLTS  = (24, 0.9725)            # count, radius

HATCH_X, HATCH_F = 0.900, 1.998            # driver +x, radio operator -x                       [P Hull-crew-hatches; M 01/06] H
HATCH_LID_R_BOTTOM, HATCH_LID_R_TOP = 0.280, 0.255
HATCH_LID_T      = 0.030                   # lid lies ON the roof: top z 1.852, edge 45 deg      [P] H
HATCH_LID_RELIEF_R = 0.220                 # sunk centre, 5 mm                                  [S] M
HATCH_OPENING_R  = 0.225                   # clear hole in the roof plate (see SPEC.md 3.6)     [S/M] M-L +-0.02
HATCH_HOOD       = (0.835, 2.111, 30.0)    # periscope hood centre |x|, F, long axis turned inboard by deg; 0.120 x 0.190 x 0.075 high   [P] H
HATCH_HINGE_X    = (1.17, 1.25)            # hinge outboard                                      M
VENT_FRONT       = (-0.010, 2.292)         # mushroom cap centre                                 [P Front-ventilator] H
VENT_FRONT_R, VENT_FRONT_H = 0.1745, 0.103
VISOR_X          = 0.505                   # driver's visor centre; shutter x 0.315-0.700        [P 0.505, M 0.501-0.507] H
VISOR_SHUTTER    = (0.315, 0.700, 1.601, 1.736)   # x0, x1, z0, z1                               [M hull.md] H
VISOR_SLIT_Z     = (1.554, 1.601)                 # both re-triangulated in 5 photos by the review, +-2 mm
MG_BALL_X, MG_BALL_Z = -0.555, 1.632       # centre of the 0.358 base circle on the driver plate [M 08,04,06,big re-measured] H +-0.008
MG_BALL_R, MG_BALL_PROUD = 0.179, 0.103
HEADLAMP_CABLE   = (0.880, 2.367)          # |x|, F, cable outlet caps; lamps themselves absent   [P] M
JACK_BLOCK       = (-0.560,-0.222, 1.962, 2.342)  # x0,x1,F0,F1; 0.075 thick, top of its end straps z 1.931 (triangulated in 4 photos)          [M] M-H
ANTENNA_FOOT     = (-1.440, -0.640)        # x, F, on the roof                                    [M big re-measured] M +-0.03
ANTENNA_TUBE     = (-1.540, -0.420, -2.440, 0.050) # x, F front, F rear, outside diameter; centre z 1.855   [M big] M-H
CROSS_CENTRE_L   = ( 1.570, 0.437, 1.661)  # Balkenkreuz 0.267 x 0.265                             [M 01/09, 01/10] H
CROSS_CENTRE_R   = (-1.570, 0.432, 1.660)  # re-measured in big on the plate itself                 H
ROD_HOLDER_F     = (0.882, 0.062)          # cleaning-rod / tow-cable holders, both sides, |x| 1.33-1.56   [M] M-H

# ============================================================ 4. MUDGUARDS AND SKIRTS (left values; mirror unless told)
SKIRT_X_OUT      = 1.8525                  # overall width 3.705                                   [P Side-skirts] H
SKIRT_BOLT_X     = 1.605
SKIRT_BOLTS_F    = [2.532,2.148,1.763,1.385, 1.286,0.908,0.522,0.141, 0.042,-0.337,-0.722,-1.104, -1.204,-1.584,-1.970,-2.354]   # [M] H
SKIRT_BOLTS_Z    = [1.561,1.541,1.524,1.502, 1.500,1.484,1.467,1.451, 1.445,1.422,1.401,1.380, 1.373,1.349,1.324,1.301]          # [M] H
SKIRT_EDGE_FRONT_L, SKIRT_EDGE_FRONT_R = (2.586,1.394), (2.583,1.342)   # (F,z) outer lower lip, front corner. Left bent up 5 cm. H / M
SKIRT_EDGE_REAR_L,  SKIRT_EDGE_REAR_R  = (-2.393,1.104), (-2.370,1.087)
FENDER_F_OUTER   = (1.769, 3.359, 1.284)   # front mudguard, outer front tip (x,F,z)               [M 8 photos] H
FENDER_F_INNER   = (0.970, 3.366, 1.294)
FENDER_F_REAR    = (1.776, 2.618, 1.453)   # rear outer corner                                    [M hull.md] M-H
FENDER_FOLD_X    = 1.566                   # hinge line of the outer flap
FENDER_HINGES_X  = [0.991, 1.202, 1.411, 1.529]   # at F 2.710, z 1.437                            H
FENDER_R_HINGE   = (-2.428, 1.327)         # (F,z) rear mudguard hinge on the rear plate           [M rear.md] H
FENDER_R_LIP     = (-2.729, 0.825)         # (F,z) lower lip, x 1.00 - 1.780                        [M 5 photos] H

# ============================================================ 5. TURRET SHELL  (x, v, w)
TURRET_R_OUT, TURRET_R_IN = 1.160, 1.080   # 80 mm wall. Photos 1.162                              [P Turret-dimensions, Turret-asymmetry] H
TURRET_T_WALL    = 0.080
TURRET_WALL_H    = 0.815                   # w of the roof top; roof z 2.647                       [P] H
TURRET_ROOF_Z    = 2.647
TURRET_T_ROOF    = 0.025                   # underside w 0.790, z 2.622
TURRET_ROOF_BEND = (0.325, 9.0)            # forward of this v the roof falls by this many deg      [P] H
TURRET_FRONT_RAISE_W = 0.105               # the front underside is cut up to this w ...
TURRET_FRONT_RAISE_V = 0.73                # ... ahead of about this v                              [S] M
TURRET_CHEEK_LEFT  = (14.5, 0.290, 1.1982, 0.2586)  # turned in by deg, tangent v, outer face x = a - b*v     [P Turret-asymmetry] H
TURRET_CHEEK_RIGHT = (20.0, 0.397, 1.2345, 0.3640)  # |x| = a - b*v.  THE TURRET IS NOT SYMMETRIC.
# plan of the wall, from the left front end round the rear to the right front end; front end taken at v 1.335 (the furthest point of the end edge)
TURRET_WALL_OUTER=[
 (0.8529,1.3350),(1.1231,0.2904),(1.1553,0.1046),(1.1570,-0.0840),(1.1281,-0.2704),(1.0693,-0.4496),
 (0.9823,-0.6169),(0.8694,-0.7680),(0.7334,-0.8987),(0.5781,-1.0057),(0.4075,-1.0861),(0.2261,-1.1378),
 (0.0387,-1.1594),(-0.1497,-1.1503),(-0.3341,-1.1108),(-0.5097,-1.0420),(-0.6718,-0.9457),(-0.8162,-0.8243),
 (-0.9390,-0.6811),(-1.0369,-0.5200),(-1.1075,-0.3450),(-1.1488,-0.1610),(-1.1597,0.0273),(-1.1399,0.2149),
 (-1.0900,0.3967),(-0.7485,1.3350),
]
TURRET_WALL_INNER=[
 (0.7703,1.3350),(1.0456,0.2704),(1.0756,0.0974),(1.0772,-0.0782),(1.0503,-0.2517),(0.9956,-0.4186),
 (0.9146,-0.5744),(0.8094,-0.7150),(0.6828,-0.8367),(0.5382,-0.9363),(0.3794,-1.0112),(0.2105,-1.0593),
 (0.0361,-1.0794),(-0.1393,-1.0710),(-0.3111,-1.0342),(-0.4745,-0.9702),(-0.6255,-0.8804),(-0.7599,-0.7674),
 (-0.8742,-0.6341),(-0.9654,-0.4841),(-1.0311,-0.3212),(-1.0695,-0.1499),(-1.0797,0.0254),(-1.0613,0.2000),
 (-1.0149,0.3694),(-0.6634,1.3350),
]
TURRET_FRONT_EDGE_VW=[
 (1.2860,0.1050),(1.3324,0.3568),(1.3340,0.3671),(1.3348,0.3776),(1.3350,0.3880),(1.3344,0.3985),
 (1.3331,0.4089),(1.3312,0.4192),(1.3285,0.4293),(1.3252,0.4393),(1.2390,0.6700),
]
# (TURRET_FRONT_EDGE_VW: end edge of the side walls seen from the side = arc R 0.155 about the trunnion, 20.5 deg back above it, 10.5 deg below. [P] H)
MANTLET_OUTLINE  = (-0.735, 0.845, -0.275, 0.275)   # OUTER outline of the mantlet casting: x right, x left, below and above the gun axis. NOT a hole.   [P] H
# The real front opening lies between the cheeks and the upper/lower front bars: narrower than 1.433; size not published, estimate about x -0.60..0.70, +-0.22   [E] L
RIB_NOTE_X       = 0.235                   # two roof beams, outer faces +-0.235, v -1.08 to +0.963; depth 0.032 front, 0.113 at bend, 0.061 rear  [P Roof-beams] H

TRUNNION_V, GUN_W, GUN_X = 1.180, 0.383, 0.0        # gun axis z 2.215 (published 2.217, measured 2.214)   [P+M 8 photos] H
GUN_Z            = 2.215
TRUNNION_CAP_X   = (0.994, -0.891)         # outer ends of the round stubs on the trunnion line (stub radius 0.033, boss behind it larger)   [M] M +-0.03
MANTLET_FRONT_V  = 1.435                   # flat front at the sight holes 1.419, at the coax 1.459 (F about 1.72, NOT 1.83)   [M 7 photos] H +-0.02
SIGHT_HOLES      = [(0.440,1.419,0.451),(0.522,1.419,0.451)]    # TZF 9b, dia 13 mm                [M 7 photos; P 0.480 +0.070] H
COAX_HOLE        = (-0.453,1.459,0.453)                                                          # [M+P] M-H
MUZZLE_V         = 5.320                   # muzzle face, F 5.602, +-0.04: SPEC.md 3.8                              [M 4 photos 5.31-5.35] M
GUN_LENGTH       = 5.316                   # muzzle face to breech rear face                       [P] H
BREECH_REAR_V    = 0.004                   # = MUZZLE_V - GUN_LENGTH, +-0.05 (turret_in.md read -0.15 from a small scan: rejected)     [D] M
BREECH_BLOCK     = (0.610, 0.32, 0.320)    # length, width [E], height; centred on the gun axis     M / L / M
RECOIL_LENGTH    = 0.580                   # maximum working recoil                                 [E, from the usual 0.58] L
RECOIL_GUARD_REAR_V = -0.630               # inner face of the rear cross bar; read -0.62 +-0.06 in 03/18. Breech at full recoil -0.576     [M] M

CUPOLA_X, CUPOLA_V = 0.545, -0.422         # [P 0.540,-0.420; M 0.552,-0.425] H
CUPOLA_R_BASE, CUPOLA_R_TOP, CUPOLA_H = 0.435, 0.420, 0.265      # height above the roof; top z 2.912      [P Drum-cupola-main-ring] H
CUPOLA_SLIT_H    = 0.085                   # centre of the 5 vision slits above the roof; one dead ahead, 72 deg apart     [P] H
CUPOLA_HOLE_R, CUPOLA_BASE_RING_R_IN, CUPOLA_HATCH_R = 0.425, 0.3475, 0.230
LOADER_HATCH     = (-0.653, -0.098, 0.500, 0.350)   # centre x, v; opening across, fore-aft          [P+S] M-H
TURRET_FAN       = (-0.550, -0.760, 0.163)          # centre x, v; radius of the OUTSIDE ring on the roof   [P First-turret-fan] H
TURRET_FAN_IN    = (0.120, 0.110, 0.095)            # inside: flange radius, bolt circle radius (6 nuts), basket radius   [review] M
ESCAPE_HATCH     = (-0.820, -0.820, 0.460, 0.2785)  # x, v on the outer wall (45 deg), w centre, radius   [P Escape-hatch] H
MP_PORT          = ( 0.820, -0.820, 0.397)          # x, v on the outer wall (45 deg), w centre        [P/S] H
VISION_PORT_L    = ( 1.045, 0.592, 0.466)           # slit in the side cheeks: x on the plate, v, w (read 1.089 / -1.080 = front of its boss)  [M] M-H
VISION_PORT_R    = (-1.068, 0.458, 0.467)
BIN_R_IN, BIN_R_OUT = 1.160, 1.560                  # turret rear bin                                  [P Standard-turret-bin] H
BIN_BOTTOM_Z     = 1.972
BIN_H            = (0.682, 0.637)                   # at the wall, at the rear
BIN_CORNERS      = [(0.583,-1.003),(0.691,-1.398)]  # (|x|, v) of the side panels

# ============================================================ 6. TURRET INSIDE  (x, v, w)
SUPPORT_RING     = (1.088, 0.940, 0.130)   # r out, r in, top w (z 1.962); 30 mm thick outside, 14 inside    [P Turret-support-ring] H
SUPPORT_RING_BOLTS = (24, 1.025)
TOOTHED_RING     = (204, 0.918)            # teeth; inner radius of the race                           [P] H
PLATFORM_R       = 0.730                   # turntable floor                                           [P Turret-floor-1] H
PLATFORM_TOP_Z   = 1.045                   # 0.528 above the hull floor                                 [P Hull-floor-panels] H
PLATFORM_RIM, PLATFORM_RIB = 0.035, 0.045  # rim depth (z 1.010); rib depth at the hub (z 1.000), tapering to 0.030 at the rim
LEGS             = [(0.656,0.0),(-0.342,0.586),(-0.335,-0.573)]     # feet (x, v) of the three platform legs   [S] M-H
SEAT_GUNNER      = (0.530, 0.195, -0.240)  # cushion top centre (x, v, w)                              [P/S] M-H
SEAT_LOADER      = (-0.580, 0.090, -0.213)
SEAT_COMMANDER   = (0.490, -0.480, 0.094)

# ============================================================ 7. RUNNING GEAR (left side; the right side has the same planes, but the arms trail the other way)
AXLE_Z           = 0.510                   # [M 4 photos: 0.521, 0.514, 0.506, 0.499 at stations 1,3,5,7 = the hull sits 0.4 deg nose down] H
WHEEL_STATIONS_F = [2.2096, 1.6946, 1.1796, 0.6646, 0.1496, -0.3654, -0.8804, -1.3954]   # pitch 0.515   [P+M] H
WHEEL_R, WHEEL_DISC_R = 0.400, 0.340       # tyre, visible steel disc                                  [P+M] H
WHEEL_HUB_BOLTS  = (6, 0.1105)
# rows, x planes: (name, stations, tyre x inner, tyre x outer, outer lip x)                          [S RoadWheelSpacing; M 1.769 for the steel edge] M-H
WHEEL_ROWS = [
 ('row1_outer_single', 'odd  1,3,5,7', 1.701, 1.771, 1.783),
 ('row2_single',       'even 2,4,6,8', 1.584, 1.654, 1.6665),
 ('row3_single',       'even 2,4,6,8', 1.455, 1.524, 1.5365),
 ('row4_double_out',   'odd  1,3,5,7', 1.324, 1.394, None),
 ('row4_double_in',    'odd  1,3,5,7', 1.228, 1.298, None),
 ('row5_inner_single', 'even 2,4,6,8', 1.098, 1.169, 1.085),   # dish faces the hull
]
TORSION_BAR_Z    = 0.612                   # published 0.590 + 0.022                                   [P Suspension-main-axes] H
TORSION_BARS_F_RIGHT = [2.5796, 2.0646, 1.5496, 1.0346, 0.5196, 0.0046, -0.5104, -1.0254]    # arms trail (wheel behind the pivot)   H
TORSION_BARS_F_LEFT  = [1.8396, 1.3246, 0.8096, 0.2946, -0.2204, -0.7354, -1.2504, -1.7654]  # arms lead (wheel ahead of the pivot)
TORSION_BAR_R    = 0.0275                  # first and last of each side 0.029
ARM_REACH, ARM_DROP = 0.370, 0.102

SPROCKET_F, SPROCKET_Z = 2.900, 0.814      # [M 60 readings; P 2.618 / 0.792 -> identical] H
SPROCKET_TEETH, SPROCKET_PITCH_R, SPROCKET_TIP_R, SPROCKET_ROOT_R = 20, 0.4155, 0.436, 0.385
SPROCKET_RING_X  = (1.554, 1.068)          # centre planes of the outer and inner tooth ring            [S] M-H
SPROCKET_RING_BOLTS = (20, 0.3517)
SPROCKET_CAP_BOLTS  = (5, 0.115)
FINAL_SHAFT_F, FINAL_SHAFT_Z = 2.730, 0.989            # drive shaft; = steering unit and brake axis     [P] H
FINAL_DRIVE_R    = (0.310, 0.160)          # housing: about the sprocket axis, about the shaft            [P Final-reduction-gearbox] M-H

IDLER_F, IDLER_Z = -2.031, 0.587           # [M 01/09 + 01/10] H
IDLER_R, IDLER_WRAP_R = 0.353, 0.377       # tread, pin line round it
IDLER_X          = (1.220, 1.400)          # tread, between the horns                                   [E] L
IDLER_CAP_BOLTS  = (6, 0.1417, 1.503)
IDLER_CRANK_F, IDLER_CRANK_Z = -2.055, 0.687           # pivot in the hull; throw 0.103                    [P] M

TRACK_X          = (1.0485, 1.7735)        # 725 mm link; centre of the horn system 1.311                [P] H
TRACK_HORNS_X    = (1.198, 1.4237)
TRACK_LINKS      = 96                      # [P]; I (running.md) count 94 +-1 worn links in the photos
TRACK_PITCH      = 0.12988                 # equal chords that close the loop below (nominal 0.130)       [D]
TRACK_PIN_TO_RUN, TRACK_PIN_TO_GROUND, TRACK_HORN_H = 0.022, 0.078, 0.100   # pin axis to running face, to ground face; horn above running face
# closed pin line (F, z): lower front of the sprocket -> over the top -> rearward -> idler -> forward on the ground.
# within 10 mm of all 23 measured top pins; sprocket and idler radii about the axes above                 [M+D] H top, M-H front and rear
TRACK_PINLINE=[
 (3.1202,0.4616),(3.1874,0.5140),(3.2426,0.5789),(3.2833,0.6537),(3.3080,0.7353),(3.3155,0.8201),(3.3055,0.9047),(3.2784,0.9855),
 (3.2355,1.0591),(3.1784,1.1224),(3.1097,1.1727),(3.0321,1.2079),(2.9490,1.2266),(2.8638,1.2279),(2.7730,1.2020),(2.6600,1.1610),
 (2.5210,1.1210),(2.3860,1.0830),(2.2560,1.0470),(2.1240,1.0140),(1.9910,0.9850),(1.8630,0.9630),(1.7350,0.9460),(1.5600,0.9340),
 (1.1800,0.9320),(0.6650,0.9320),(0.1500,0.9320),(-0.3650,0.9320),(-0.8800,0.9320),(-1.3100,0.9320),(-1.5770,0.9340),(-1.7110,0.9400),
 (-1.8440,0.9490),(-2.1158,0.9543),(-2.2181,0.9143),(-2.3045,0.8465),(-2.3677,0.7567),(-2.4023,0.6525),(-2.4054,0.5427),(-2.3767,0.4367),
 (-2.3187,0.3434),(-2.2363,0.2708),(-2.0630,0.2050),(-1.9400,0.1630),(-1.8200,0.1310),(-1.6900,0.1040),(-1.5500,0.0880),(-1.3950,0.0880),
 (-0.8800,0.0880),(-0.3650,0.0880),(0.1500,0.0880),(0.6650,0.0880),(1.1800,0.0880),(1.6950,0.0880),(2.2100,0.0880),(2.2700,0.0880),
 (2.3950,0.1110),(2.5250,0.1500),(2.6510,0.2000),(2.7790,0.2580),(2.8950,0.3220),(3.0150,0.3960),
]
TRACK_PINS_96=[
 (3.1202,0.4616),(3.2182,0.5468),(3.2852,0.6581),(3.3144,0.7847),(3.3033,0.9141),(3.2527,1.0337),(3.1676,1.1318),(3.0564,1.1989),
 (2.9300,1.2286),(2.8012,1.2115),(2.6790,1.1675),(2.5545,1.1304),(2.4295,1.0952),(2.3045,1.0601),(2.1788,1.0272),(2.0523,0.9977),
 (1.9248,0.9729),(1.7965,0.9533),(1.6673,0.9400),(1.5376,0.9333),(1.4077,0.9317),(1.2778,0.9319),(1.1479,0.9319),(1.0181,0.9318),
 (0.8882,0.9319),(0.7583,0.9320),(0.6284,0.9320),(0.4985,0.9320),(0.3687,0.9320),(0.2388,0.9320),(0.1089,0.9320),(-0.0210,0.9320),
 (-0.1509,0.9320),(-0.2807,0.9320),(-0.4106,0.9320),(-0.5405,0.9320),(-0.6704,0.9320),(-0.8002,0.9320),(-0.9301,0.9320),(-1.0600,0.9319),
 (-1.1899,0.9318),(-1.3198,0.9320),(-1.4496,0.9324),(-1.5795,0.9341),(-1.7093,0.9399),(-1.8388,0.9488),(-1.9685,0.9567),(-2.0983,0.9568),
 (-2.2206,0.9129),(-2.3199,0.8292),(-2.3849,0.7167),(-2.4079,0.5889),(-2.3862,0.4609),(-2.3224,0.3478),(-2.2234,0.2636),(-2.1018,0.2181),
 (-1.9791,0.1755),(-1.8543,0.1394),(-1.7277,0.1107),(-1.5992,0.0919),(-1.4694,0.0871),(-1.3395,0.0880),(-1.2096,0.0880),(-1.0797,0.0880),
 (-0.9499,0.0880),(-0.8200,0.0880),(-0.6901,0.0880),(-0.5602,0.0880),(-0.4303,0.0880),(-0.3005,0.0880),(-0.1706,0.0880),(-0.0407,0.0880),
 (0.0892,0.0880),(0.2190,0.0880),(0.3489,0.0880),(0.4788,0.0880),(0.6087,0.0880),(0.7386,0.0880),(0.8684,0.0880),(0.9983,0.0880),
 (1.1282,0.0880),(1.2581,0.0880),(1.3880,0.0880),(1.5178,0.0880),(1.6477,0.0880),(1.7776,0.0880),(1.9075,0.0880),(2.0373,0.0880),
 (2.1672,0.0880),(2.2971,0.0913),(2.4241,0.1185),(2.5477,0.1582),(2.6680,0.2072),(2.7860,0.2615),(2.8995,0.3246),(3.0100,0.3929),
]

# ============================================================ 8. HULL INSIDE
CROSS_BRACE_F    = (1.387, 1.403)          # transverse 16 mm plate across roof and sponsons               [P] H
FIREWALL_F_FRONT, FIREWALL_F_REAR = -0.718, -0.728     # 10 mm. (f -1.000 / -1.010; three drawings 0.994-1.003)   [P Firewall, HullLevel] H +-0.005
FIREWALL_WING_STEP_Z = 0.717               # outside the recess (x < -0.465, x > 0.490) the wings step about 160 further rearward below this height, to clear the torsion bars   [P Firewall] H
RECESS_HOLES     = {'engine':(0.0,0.887,0.215),          # on the panel at F -0.858: (x, z, radius), bolts on radius 0.235; the slot above it is closed by a 0.475 x 0.300 plate   H
                    'round':(-0.375,1.167,0.060),        # (x, z, radius)     M-H
                    'window':(-0.465,-0.285,0.762,1.062),'tall':(0.275,0.475,0.767,1.307)}          # (x0, x1, z0, z1)   [P Firewall-recess, RecessDiag3] M-H
FIREWALL_RECESS  = (-0.465, 0.490, -0.858, 1.327, 0.517)  # x0, x1, F of the panel's front face, z top, z bottom = hull floor, two air-duct notches at its foot. The recess goes REARWARD into the engine room.  [P] H
ENGINE_HOLE_R    = 0.215                   # in the recess panel, on the crank axis
CREW_FLOOR_Z     = 1.042                   # tread plates; frame tops 1.047                                [P Hull-floor-panels] H
FLOOR_BEAM_X, FLOOR_BEAM_TOP_Z = 0.700, 1.007          # two U-beams z 0.957-1.007 on brackets, F -0.71 to 1.282; platform rim (1.010) clears them by 3 mm, the deeper platform ribs must end inside |x| 0.68   [P Floor-U-beams] H
FLOOR_STRUT_TOP_Z = 0.652                  # cross strips 0.135 high (0.717 at the walls)                   [P Floor-struts] H
SEAT_DRIVER      = (0.505, 2.10, 0.86)     # x [P] H, F M, cushion top z L
STEERING_WHEEL   = (0.530, 2.262, 1.292, 0.180, 15.0)     # centre x, F, z, radius, lean deg                [M] M
INSTRUMENT_PANEL = (0.175, 1.822, 2.427, 1.327, 1.507)    # x, F0, F1, z0, z1; faces vehicle LEFT            [M] M
GEARBOX_X, GEARBOX_TOP_Z, GEARBOX_F = -0.040, 1.227, (1.15, 2.45)      # envelope                               M / M / L
STEERING_UNIT    = (2.730, 0.989)          # F, z of its axis = FINAL_SHAFT
BRAKE_DRUM       = (0.250, 0.14)           # radius, thickness; on the inner side wall, same axis            L
SLIP_RING        = (0.146, 0.155)          # radius, height; on the turret axis                             [P Turret-junction] H

# boxes: (x0, x1, F0, F1, z0, z1)
AMMO_ROUND       = (0.932, 0.056)          # length of the longest round [lonesentry TM E9-369A] H; case rim radius [E: usual figure for the 88 x 571 R case, no source read] M
SPONSON_RACKS    = {                       # 16 rounds each, 4 across x 4 high; noses forward, except rear right: noses REARWARD   [P Ammo-bins] M for the edges
 'left_front'  : ( 0.905, 1.485,  0.340, 1.382, 1.312, 1.790),   # z0 = just over the floor at the FRONT end; the feet follow the sloping floor down to the rear
 'left_rear'   : ( 0.905, 1.485, -0.713, 0.330, 1.241, 1.790),
 'right_front' : (-1.485,-0.905,  0.340, 1.382, 1.312, 1.790),   # 4 layers of 0.112 rims = 0.448 in 0.478
 'right_rear'  : (-1.485,-0.905, -0.713, 0.330, 1.241, 1.790),
}
BIN_K            = ( 1.230, 1.490,  1.442, 2.442, 1.317, 1.735)   # 6 rounds, left of the driver              [P Front-ammunition-bin] H
BIN_J            = [(-0.468,-0.333, 0.022, 0.957, 0.717, 0.957),(-0.713,-0.468,-0.198, 0.737, 0.717, 0.957)]   # ONE stepped bin = two joined boxes, 6 rounds under the floor, right   [P Large-floor-boxes] H
BIN_FLOOR_LEFT   = [( 0.468, 0.713, -0.246,-0.001, 0.717, 0.957),( 0.393, 0.713,-0.001, 0.754, 0.717, 0.957)]   # stowage, ONE stepped bin     H
SIDE_BOXES       = [( 0.745,0.898,-0.700,0.300,0.720,1.190),( 0.745,0.898,0.310,1.310,0.720,1.230),          # E-H, one column of 4 rounds each, both sides
                    (-0.898,-0.745,-0.700,0.300,0.720,1.190),(-0.898,-0.745,0.310,1.310,0.720,1.230)]        # bottom derived from 4 rounds in a column   M/L; inner side kept clear of the platform rim 0.730
BATTERIES        = [( 0.101,0.459,-0.609,-0.059,0.707,0.995),(-0.459,-0.101,-0.669,-0.119,0.707,0.995)]      # tray z 0.707-0.747 + bolts. Published bolt tops 1.007: cut 12 mm to clear the platform ribs   [P Batteries] H

# ============================================================ 9. ENGINE BAY AND DECK
ENGINE_BOX       = (-0.500, 0.500, -2.168, -0.878, 0.577, 1.764)  # HL 230 envelope 1.000 x 1.290 x 1.187      [M+P] M
CRANK_Z          = 0.887                   # 0.370 above the hull floor                                         [P Firewall-recess] H
FLYWHEEL_COLLAR  = (0.213, -0.810)         # radius, F of its front face: passes through ENGINE_HOLE_R           M
AIR_FILTERS      = [(0.015,-1.183),(0.015,-1.631)]     # (x, F), lid radius 0.21, top z 1.764                    [M] H
BAY_WALL_X       = (0.558, 0.566)          # between engine and radiator rooms                                  [P Rear-deck-support] H
REAR_WALL_IN     = [(-2.393, 1.797), (-2.212, 0.651)]  # (F, z) inner face of the rear plate, top and knee; below the knee it runs to (-2.052, 0.517)   [D] H
HATCH_FRAME      = (0.508, -0.931, -1.998, 1.797, 1.737)   # clear half width, F front, F rear, z top, z bottom    [P] H
DECK_HATCH       = (0.535, -0.902, -2.043)             # half width, F front, F rear seam (hinges at the rear)     [P+M 04/14] H
DECK_CASTING_X   = (0.535, 1.529)          # side castings
DECK_INLET_F     = (-0.761, -1.531)        # inlet grille                                                        [P+M] H
DECK_PANEL_F     = (-1.531, -1.926)        # solid panel with the coolant cap
DECK_OUTLET_F    = (-1.926, -2.428)        # outlet grille
RADIATOR_L       = (0.568, 1.488, -1.808, -1.608, 1.174, 1.794)   # mirror for the right. Published 0.920 x 0.200 x 0.632; the room is 0.626 high, so 12 mm are taken off the feet     [P Radiators] M
FAN_AXES         = [(0.803, 1.253), -2.077, 1.544]     # |x| of the two fans per side; F, z of the hub             [P Fan-ducts, HL230-fan-drive] M-H
UPPER_FUEL_TANK_L = (0.578, 1.478, -1.453, -0.733, 1.208, 1.683)  # wedge 0.475 high in front, 0.068 behind; lies on the floor, which falls 24 mm to the rear, on 8 mm strips  [P size; D place] M
EXHAUST_X        = 0.376                   # stacks and base ports; port on the rear plate z 1.155                [P+M] H
AIR_INTAKE_CAP   = (-0.180, -2.313, 0.085)         # x, F, radius: screwed cap of the engine air intake, vehicle RIGHT        [P Rear-deck-plate, corrected by review] H
SNORKEL_COVER    = ( 0.190, -2.263, 0.1605)        # x, F, radius: larger smooth dome over the fording tube, vehicle LEFT, hinged, two screw ears at +-0.195 from its centre   [P Rear-deck-plate] H

# ============================================================ 10. REAR PLATE  (s = distance down the plate from its top outer edge, o = out from its face)
REAR_PLATE_FRAME = (-2.482, 0.1564, -0.9877, 1.847, -0.9877, -0.1564)     # F = a + b*s + c*o ;  z = d + e*s + f*o      [P] H
FEIFEL_X, FEIFEL_O, FEIFEL_S = 1.270, 0.220, (-0.205, 0.251)       # centres of the two air cleaners                [P+M] H / M / H
EXHAUST_SHIELD   = (0.377, 0.205, 0.445, -0.205, 0.930)            # |x| centre, half width, o rearmost, s top, s bottom  [M] M-H
STARTER_PORT     = (0.005, 0.975, 0.125)                           # x, s, radius                                       H

# ============================================================ 11. PAINT SPLIT AND COLOURS (sRGB hex, photo values averaged: a choice, not a paint code)
# inside the hull: IVORY above, BLUE-GREY below. The line is the LOWER side of the thick weld bead on the sponson floor edge, |x| = 0.900
PAINT_SPLIT_HULL = [(2.492,1.370),(1.442,1.300),(0.324,1.224),(-0.718,1.195)]     # (F, z)                               [M 03/03, 03/23] M +-0.015
PAINT_SPLIT_FRONT_PLATE_Z = 1.345          # driver plate ivory down to its foot; glacis underside, gearbox, brakes blue-grey
PAINT_SPLIT_FIREWALL_Z    = 1.212          # crew side; the whole recess below z 1.327 is blue-grey                       [M 03/21] M-H
PAINT_IVORY_PARTS     = 'hull roof, sponsons incl. floor and weld bead, front plate, bin K, sponson racks and covers, gyro bracket, hatch springs; turret wall, roof, beams, ring, boxes, cradle, breech ends, recoil guard'
PAINT_BLUE_GREY_PARTS = 'lower hull walls, floor, torsion bars, struts, floor bins, side boxes, batteries, gearbox, steering unit, brakes, radio rack, seat stand; turret platform, legs, bridge, elevation box, pedals'
COL_IVORY_HULL, COL_IVORY_TURRET = '#ddd9b4', '#d6d5b2'
COL_GREY_HULL,  COL_GREY_TURRET  = '#56646e', '#616c73'
COL_ENGINE_BAY, COL_ENGINE       = '#5a5f64', '#2e3033'
COL_SAND, COL_OLIVE              = '#bca472', '#a29261'
COL_WHEEL, COL_RUBBER, COL_TRACK = '#92845e', '#4a4b4c', '#6b6054'
COL_RED_PRIMER                   = '#7a4236'
