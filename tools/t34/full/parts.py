"""Which frame every movable group hangs in, and where it turns. Points are (x,F,z) of spec.py; axis is (x,F,z) too.
frame: hull | turret (turns about the turret axis) | gun (also elevates about the trunnion) | recoil (also slides back along the bore)."""
import spec as S
T=S.TURRET_F;Z0=S.TURRET_Z0
FRAME=dict(hull='hull',hull_inner='hull',hull_fit='hull',antenna_rod='turret',lid_driver='hull',lid_floor='hull',hull_mg='hull',rear='hull',deck='hull',deck_hatch='hull',rear_hatch='hull',drums='hull',running='hull',
 pedal_brake='hull',lever_fuel='hull',mg_bow='hull',mag_bow='hull',pans_hull='hull',round_hull_ap='hull',round_hull_he='hull',needle_speed='hull',needle_revs='hull',needle_oil='hull',needle_water='hull',needle_oiltemp='hull',needle_amp='hull',needle_volt='hull',needle_air='hull',clock_h='hull',clock_m='hull',
 turret='turret',turret_inner='turret',cupola_lid='turret',cupola_ring='turret',loader_lid='turret',mantlet='gun',barrel='recoil',
 breech='recoil',breech_wedge='recoil',gun_in='gun',turret_in='turret',traverse_wheel='turret',elev_wheel='turret',
 front_in='hull',lever_l='hull',lever_r='hull',gear_lever='hull',pedal_gas='hull',pedal_clutch='hull',bay_in='hull',engine='hull')
# instanced groups are modelled once at the origin and placed by the module's layout(): wheel arm_l arm_r link round ...
PIVOT=dict(turret=((0,T,Z0),(0,0,1)),gun=((0,T+S.TRUNNION_V,S.GUN_Z),(-1,0,0)))      # modules add their own lids, wheels, levers through PIVOTS
