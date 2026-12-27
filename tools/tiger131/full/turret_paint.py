"""Paint places of the turret, read by mats2.  NUM = (F0,F1,z0,z1) of the red number that the paint shader projects on BOTH turret sides.
On the real tank the two numbers do not sit at the same F (left 0.077..0.462, right -0.010..0.382; both z 2.107..2.371), one rectangle cannot serve both,
so turret.py lays them on the wall itself as thin 'inkred' marks and the shader's own rectangle is parked outside the tank."""
NUM=(8.0,8.4,2.107,2.371)
NUM_LEFT,NUM_RIGHT=(.077,.462,2.107,2.371),(-.033,.382,2.107,2.371)
# (x,F,z, half sizes x,F,z): paint shot off, bare steel. Two scoops under the sleeve, the crater under the flange, small ones round it
SCARS=[(-.026,2.419,2.061,.019,.050,.016),(-.015,2.236,2.060,.018,.060,.016),(.047,1.797,1.990,.040,.034,.030),(.004,1.867,2.018,.014,.013,.012)]
