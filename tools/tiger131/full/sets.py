"""What shares one atlas. tris = budget of the light mesh. inside = lit by baked interior light."""
SETS={
 'old':dict(parts=[('old','turret'),('old','mantlet')],tris=60000),
 'demo':dict(parts=[('demo2','*')],tris=12000,inside=1),
 'hull':dict(parts=[('hull_shell','hull')],tris=130000),
 'fit':dict(parts=[('hull_fit','*')],tris=230000),
 'rear':dict(parts=[('rear','*')],tris=260000),
 'run':dict(parts=[('running','*')],tris=150000,ao=.12),
 'turret':dict(parts=[('turret',g) for g in('turret','mantlet','barrel','cupola_lid','loader_lid','escape_lid','bin')],tris=230000),
 'liner':dict(parts=[('hull_shell','hull_inner'),('turret','turret_inner')],tris=90000,inside=1),
 'turin':dict(parts=[('gun_in','*'),('turret_in','*')],tris=340000,inside=1,cage=.004,ray=.010),
 'front':dict(parts=[('front_in','*')],tris=260000,inside=1,cage=.004,ray=.010),
 'bay':dict(parts=[('bay_in','*')],tris=220000,inside=1,cage=.004,ray=.010),
 'engine':dict(parts=[('engine','*')],tris=230000,inside=1,cage=.004,ray=.010),
}
