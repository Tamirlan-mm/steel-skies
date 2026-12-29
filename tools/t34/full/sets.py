"""What shares one atlas. inside = lit by baked interior light. head_* turn with the inner half of the periscope."""
OUT=['hull','fit','kit','run','turret'];IN=['liner','turin','cab','engine']
TUR=('turret','cupola_ring','mantlet','barrel','cupola_lid','loader_lid','antenna_rod','head_gun','head_load','head_cdr')
SETS={
 'hull':dict(parts=[('hull_shell',g) for g in('hull','lid_driver','lid_floor','hull_mg')]),
 'fit':dict(parts=[('hull_fit','*')]),
 'kit':dict(parts=[('kit34','*')],ao=.12),
 'run':dict(parts=[('running','*')],ao=.12),
 'turret':dict(parts=[('turret',g) for g in TUR]),
 'liner':dict(parts=[('hull_shell','hull_inner'),('turret','turret_inner')],inside=1),
 'turin':dict(parts=[('turret_in','*')],inside=1,cage=.004,ray=.010),
 'cab':dict(parts=[('hull_front','*')],inside=1,cage=.004,ray=.010),
 'engine':dict(parts=[('engine','*')],inside=1,cage=.004,ray=.010),
}
