"""Which frame every movable group hangs in, and where it turns. Points are (x,F,z) of spec.py; axis is (x,F,z) too.
frame: hull | turret (turns about the turret axis) | gun (also elevates about the trunnion) | recoil (also slides back along the bore)."""
import spec as S
T=S.TURRET_F;Z0=S.TURRET_Z0
FRAME=dict(hull='hull',hull_inner='hull',hull_fit='hull',antenna_rod='hull',lid_driver='hull',lid_radio='hull',visor='hull',hull_mg='hull',rear='hull',deck='hull',deck_hatch='hull',running='hull',
 turret='turret',turret_inner='turret',cupola_lid='turret',loader_lid='turret',escape_lid='turret',bin='turret',mantlet='gun',barrel='recoil',
 breech='recoil',breech_wedge='recoil',gun_in='gun',turret_in='turret',platform='turret',traverse_wheel='turret',elev_wheel='turret',
 front_in='hull',steering_wheel='hull',lever_l='hull',lever_r='hull',bay_in='hull',engine='hull',bay='hull',hoses='hull')
# instanced groups are modelled once at the origin and placed by the module's layout(): wheel_a.. arm_l arm_r link round fan ...
# positive = turret to the vehicle's left, muzzle up
PIVOT=dict(turret=((0,T,Z0),(0,0,1)),gun=((0,T+S.TRUNNION_V,S.GUN_Z),(-1,0,0)))      # modules add their own lids, wheels, levers through PIVOTS
