# Tiger 131, trial piece

Blender (Python) sources of the turret with the gun and one road wheel. Not used by the game yet.

The reference is a photo of the real tank (Simon Q, <https://www.flickr.com/photos/simononly/7527948486/>, CC BY-NC 2.0 on Flickr; not included here).
`cam.py` recovers its camera from known dimensions, and the turret is measured through that camera.
Dimensions read off the photo carry an error of a few centimetres.

```
python3 -m venv venv && venv/bin/pip install bpy numpy scipy scikit-image pillow
mkdir -p tex out glb
venv/bin/python sdf.py .003                       # castings: mantlet, muzzle brake
venv/bin/python bake.py turret 4096 glb/turret    # high poly -> light mesh, baked maps, GLB
venv/bin/python bake.py wheel 2048 glb/wheel
```

`viewer/index.html` is the browser page: in a `view/` folder, put `turret.glb`, `wheel.glb`, the photo as `photo.jpg`, `hangar.hdr`
(Poly Haven, `small_hangar_01`, CC0) and the `concrete_floor_damaged_01` textures from `public/media/tex/1024` beside it.

`shot1.py` renders the high-poly model from the photo's viewpoint; it needs an outdoor HDRI at `hdr/farmland.hdr`
(Poly Haven, `farmland_overcast`, CC0).

`pack.py` turns the `.glb` and `.hdr` files in `view/` into the JSON files the page loads and copies the finished page to `pub/`.
