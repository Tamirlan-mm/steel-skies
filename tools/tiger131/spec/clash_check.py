"""Numeric fit checks between the areas, from spec.py only.  Prints: gap in mm | what | needs.  Run: python -I clash_check.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec as S
R = []
def g(name, gap, need=0.0): R.append((gap*1000, name, need*1000, 'ok' if gap >= need - 1e-6 else 'CLASH'))
def at(line, x):                                   # z of a (F,z) polyline at F = x
    P = sorted(line)
    for (a, za), (b, zb) in zip(P, P[1:]):
        if a <= x <= b: return za + (zb - za)*(x - a)/(b - a)
    raise ValueError(x)
def plate_f(z, inner=False):                       # driver plate F at height z
    (a, za), (b, zb) = (S.HULL_INNER_POLY[0], S.HULL_INNER_POLY[1]) if inner else (S.HULL_PROFILE['driver_plate_top'], S.HULL_PROFILE['driver_plate_foot'])
    return a + (b - a)*(z - za)/(zb - za)
rear_in = lambda z: S.REAR_WALL_IN[0][0] + (S.REAR_WALL_IN[1][0] - S.REAR_WALL_IN[0][0])*(z - S.REAR_WALL_IN[0][1])/(S.REAR_WALL_IN[1][1] - S.REAR_WALL_IN[0][1])
# turret on the hull
g('turret wall underside over the hull roof', S.TURRET_Z0 - S.ROOF_Z, .0)
g('turret front underside over the crew hatch lids', S.TURRET_Z0 + S.TURRET_FRONT_RAISE_W - (S.ROOF_Z + S.HATCH_LID_T))
lidz = S.HATCH_F - S.HATCH_LID_R_BOTTOM
g('crew hatch lid rear edge ahead of the turret front corner (plan, along F)', lidz - (S.TURRET_F + 1.335))
g('  the same corner swept round: hatch lid inner corner distance from the turret axis minus wall radius 1.160', math.hypot(S.HATCH_X, S.HATCH_F - S.TURRET_F) - S.HATCH_LID_R_BOTTOM - S.TURRET_R_OUT)
c = max(math.hypot(.8529, 1.335), math.hypot(.7485, 1.335))
g('  turret front corner sweep radius against the lid (plan)', math.hypot(S.HATCH_X, S.HATCH_F - S.TURRET_F) - S.HATCH_LID_R_BOTTOM - c)
g('mantlet bottom over the hull roof', S.GUN_Z + S.MANTLET_OUTLINE[2] - S.ROOF_Z)
g('mantlet front behind the front ventilator rim (gun ahead)', S.VENT_FRONT[1] - S.VENT_FRONT_R - (S.TURRET_F + S.MANTLET_FRONT_V))
g('bin bottom over the hull roof', S.BIN_BOTTOM_Z - S.ROOF_Z)
g('turret wall inner radius over the seating ring bore', S.TURRET_R_IN - S.SEAT_RING_R_IN)
g('turret support ring bore over the platform rim', S.SUPPORT_RING[1] - S.PLATFORM_R)
# gun
b = S.BREECH_REAR_V - S.RECOIL_LENGTH
g('breech at full recoil to the guard bar', b - S.RECOIL_GUARD_REAR_V)
g('breech at full recoil to the turret rear wall', b + S.TURRET_R_IN)
g('breech block underside at rest over the platform', S.TURRET_Z0 + S.GUN_W - S.BREECH_BLOCK[2]/2 - S.PLATFORM_TOP_Z)
# platform, floor, bins, bars
lo = S.PLATFORM_TOP_Z - S.PLATFORM_RIB
g('platform ribs over the floor bins and beams', lo - max(S.BIN_J[0][5], S.BIN_FLOOR_LEFT[0][5]))
g('platform ribs over the battery bolts', lo - S.BATTERIES[0][5])
g('floor bins over the torsion bars', S.BIN_J[0][4] - (S.TORSION_BAR_Z + S.TORSION_BAR_R))
g('torsion bars over the hull floor', S.TORSION_BAR_Z - S.TORSION_BAR_R - S.FLOOR_IN_Z)
g('platform rim to the side boxes', S.SIDE_BOXES[0][0] - S.PLATFORM_R)
g('platform rim to the firewall', S.TURRET_F - S.PLATFORM_R - S.FIREWALL_F_FRONT)
g('platform rim to the cross brace', S.CROSS_BRACE_F[0] - (S.TURRET_F + S.PLATFORM_R))
# sponsons
for n, (x0, x1, f0, f1, z0, z1) in S.SPONSON_RACKS.items():
    g(n + ' rack: outer side to the armour', S.SUPER_X_IN - max(abs(x0), abs(x1))); g(n + ' rack: top to the roof', S.ROOF_IN_Z - z1)
    g(n + ' rack: bottom over the sponson floor (highest point)', z0 - at(S.SPONSON_FLOOR_IN, f1)); g(n + ' rack: height over 4 case rims', z1 - z0 - 8*S.AMMO_ROUND[1]); g(n + ' rack: width over 4 case rims', x1 - x0 - 8*S.AMMO_ROUND[1]); g(n + ' rack: length over the longest round', f1 - f0 - S.AMMO_ROUND[0])
g('front racks behind the cross brace', S.CROSS_BRACE_F[0] - S.SPONSON_RACKS['left_front'][3]); g('rear racks ahead of the firewall', S.SPONSON_RACKS['left_rear'][2] - S.FIREWALL_F_FRONT)
g('bin K: outer side to the armour', S.SUPER_X_IN - S.BIN_K[1]); g('bin K: front top edge to the driver plate', plate_f(S.BIN_K[5], True) - S.BIN_K[3]); g('bin K: rear end ahead of the cross brace', S.BIN_K[2] - S.CROSS_BRACE_F[1])
g('bin K: rear bottom edge over the sponson floor', S.BIN_K[4] - at(S.SPONSON_FLOOR_IN, S.BIN_K[2]))
# engine room
x0, x1, f0, f1, z0, z1 = S.ENGINE_BOX
g('engine front face to the recess panel rear face', S.FIREWALL_RECESS[2] - .008 - f1); g('collar inside the firewall hole (radius)', S.ENGINE_HOLE_R - S.FLYWHEEL_COLLAR[0])
g('engine top under the hatch frame', S.HATCH_FRAME[4] - z1, -.03); g('engine top under the roof underside', S.ROOF_IN_Z - z1); g('engine half width inside the hatch frame', S.HATCH_FRAME[0] - x1)
g('engine rear top to the rear plate', f0 - rear_in(z1)); g('engine box rear bottom corner to the sloped lower rear plate', f0 - (-2.212 + (.651 - z0)/(.651 - .517)*(2.212 - 2.052)), -.06)
g('engine bottom over the hull floor', z0 - S.FLOOR_IN_Z); g('engine side to the bay wall', S.BAY_WALL_X[0] - x1)
x0, x1, f0, f1, z0, z1 = S.RADIATOR_L
g('radiator top under the roof plate', S.ROOF_IN_Z - z1); g('radiator bottom over the sponson floor', z0 - at(S.SPONSON_FLOOR_IN, f1)); g('radiator to the armour', S.SUPER_X_IN - x1); g('radiator to the bay wall', x0 - S.BAY_WALL_X[1])
x0, x1, f0, f1, z0, z1 = S.UPPER_FUEL_TANK_L
g('upper tank: front to the firewall rear face', S.FIREWALL_F_REAR - f1); g('upper tank: rear to the radiator front', f0 - S.RADIATOR_L[3]); g('upper tank: bottom over the sponson floor', z0 - at(S.SPONSON_FLOOR_IN, f1))
# front
g('driver shutter bottom over the glacis foot', S.VISOR_SLIT_Z[0] - S.HULL_PROFILE['driver_plate_foot'][1]); g('sprocket tip behind the tow plate front', max(p[0] for p in S.TOW_PLATE_FRONT) - (S.SPROCKET_F + S.SPROCKET_TIP_R))
re = S.SPROCKET_PITCH_R + S.TRACK_PIN_TO_GROUND; f0, z0_, f1_, z1_ = S.FENDER_F_REAR[1], S.FENDER_F_REAR[2], S.FENDER_F_OUTER[1], S.FENDER_F_OUTER[2]
g('track on the sprocket under the front mudguard, smallest', min(z0_ + (z1_ - z0_)*i/100 - S.SPROCKET_Z - math.sqrt(max(0, re**2 - (f0 + (f1_ - f0)*i/100 - S.SPROCKET_F)**2)) for i in range(100)))
g('track inner edge to the lower hull side', S.TRACK_X[0] - S.LOWER_X_OUT); g('skirt outside the track', S.SKIRT_X_OUT - S.TRACK_X[1])
g('gearbox top under the hull roof', S.ROOF_IN_Z - S.GEARBOX_TOP_Z); g('gearbox front to the steering shaft axis', S.STEERING_UNIT[0] - S.GEARBOX_F[1])
g('steering unit axis behind the nose plate (inner face)', S.HULL_INNER_POLY[3][0] + (S.HULL_INNER_POLY[2][0] - S.HULL_INNER_POLY[3][0])*(S.STEERING_UNIT[1] - .7)/.566 - S.STEERING_UNIT[0], S.BRAKE_DRUM[0])
g('idler tread behind the last axle, plan', S.WHEEL_STATIONS_F[-1] - S.WHEEL_R - (S.IDLER_F + S.IDLER_R), -.2)
g('track lowest pin to ground', min(p[1] for p in S.TRACK_PINLINE) - S.TRACK_PIN_TO_GROUND - S.GROUND_Z)
n = S.TRACK_PINS_96; g('track loop closes: 96 chords minus pitch, worst', -max(abs(math.dist(n[i], n[(i+1) % 96]) - S.TRACK_PITCH) for i in range(96)), -.0005)
# added after the review: solids that must not overlap (gap = largest separation along any axis), and holes that must fit
def box(name, a, b, need=0.0): g(name, max(max(a[i], b[i]) - min(a[i+1], b[i+1]) for i in (0, 2, 4)), need)
for i, bt in enumerate(S.BATTERIES):
    for nm, L in (('bin J', S.BIN_J), ('left floor bin', S.BIN_FLOOR_LEFT)):
        for k, b_ in enumerate(L): box(f'{nm} part {k} to battery {i}', b_, bt)
for k, b_ in enumerate(S.SIDE_BOXES):
    g(f'side box {k}: height over a column of 4 rims', b_[5] - b_[4] - 8*S.AMMO_ROUND[1]); g(f'side box {k}: width over one rim', b_[1] - b_[0] - 2*S.AMMO_ROUND[1])
    for nm, L in (('bin J', S.BIN_J), ('left floor bin', S.BIN_FLOOR_LEFT)):
        for q in L: box(f'side box {k} to {nm}', b_, q)
g('engine hole above the foot of the recess panel', S.CRANK_Z - S.ENGINE_HOLE_R - S.FIREWALL_RECESS[4])
g('roof fan inner flange to the turret wall', S.TURRET_R_IN - math.hypot(S.TURRET_FAN[0], S.TURRET_FAN[1]) - S.TURRET_FAN_IN[0])
g('platform rim over the U-beams', S.PLATFORM_TOP_Z - S.PLATFORM_RIM - S.FLOOR_BEAM_TOP_Z)
for a in R: print(f'{a[0]:8.1f}  {a[3]:5s} {a[1]}' + (f'   (needs {a[2]:.0f})' if a[2] else ''))
