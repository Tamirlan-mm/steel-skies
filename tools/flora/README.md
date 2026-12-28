# Realistic trees: groundwork (paused)

Started for the three.js game, kept for the new engine: nothing here is wired into the game yet.

1. `fetch_scans.py <src>`: CC0 scans (Poly Haven, ambientCG). `fetch_photos.py <ref>`: CC0 photos of the living species, for comparison only.
2. `leaves.py <src> <leaf>`: cuts single leaves out of the scans, stem down, with normals. Birch and poplar come from two CC0 iNaturalist photos (501693901, 144594789), saved by hand as `<src>/inat/birch_501693901.jpg` and `poplar_144594789.jpg`.
3. `sprays.py <leaf> <src> <out> <species> [size]` (Blender's python): a branchlet with its leaves, four per atlas: `*_c.png` colour and coverage, `*_n.png` normal xy and height, `*.json` sizes in metres.
   Species: oak beech poplar birch fruit hedge spruce pine scrub bare palm.

Next: trunks and limbs, dressing them with the sprays, far pictures. The spruce, pine, palm and bare sprays are still too thin (see `cover` in the json); oak, beech and hedge are about right.
