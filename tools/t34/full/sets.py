"""What shares one atlas. inside = lit by baked interior light. head_* turn with the inner half of the periscope."""
OUT=['hull','fit','kit','run','turret','cup'];IN=['liner','turin','cab','engine']
TUR=('turret','mantlet','barrel','antenna_rod','head_gun','head_load')
# what a man with his head out has a hand's breadth from his eyes: an atlas of its own. 'near' only throws its shade on it
CUP=('cupola_ring','cupola_lid','loader_lid','head_cdr')
SETS={
 'hull':dict(parts=[('hull_shell',g) for g in('hull','lid_driver','lid_floor','hull_mg')]),
 'fit':dict(parts=[('hull_fit','*')]),
 'kit':dict(parts=[('kit34','*')],ao=.12),
 'run':dict(parts=[('running','*')],ao=.12),
 'turret':dict(parts=[('turret',g) for g in TUR]),
 'cup':dict(parts=[('turret',g) for g in CUP],near=[('turret','turret')],err=.00012,fine=2,edge=.45),
 'liner':dict(parts=[('hull_shell','hull_inner'),('turret','turret_inner')],inside=1),
 'turin':dict(parts=[('turret_in','*')],inside=1,cage=.004,ray=.010),
 'cab':dict(parts=[('hull_front','*')],inside=1,cage=.004,ray=.010),
 'engine':dict(parts=[('engine','*')],inside=1,cage=.004,ray=.010),
}
