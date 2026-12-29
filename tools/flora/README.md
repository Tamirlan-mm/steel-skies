# The plants of Malinava

Trees, bushes, crops, garden beds, weeds, haycocks and the woods beyond, as they stand in the last third of July. The programs write
`flora.glb`, `kit.json` and the pictures beside them; those go into `godot/assets/flora` (not in git).

    fetch.sh <src> Bark001 Bark004 Bark012 LeafSet004 LeafSet009 LeafSet010 LeafSet016       ambientCG, CC0; the Poly Haven barks by hand (public/media/CREDITS.md)
    cutscans.py <src> <leaf>                       single leaves out of the scans (leaves.py does the work)
    barks.py <src> <out>                           barks, one metre round
    twigs.py <cards> <kind> ...                    twigs with all their leaves: the cards the crowns are dressed with (shapes.py, snap.py)
    trees.py <cards> <out> <parts> <kind> ...      trees and bushes: skeleton.py grows them, dress.py makes the three levels and the far picture
    crops.py <out> <parts> <kind> ...              crops, weeds, garden rows (herbs.py grows every plant)
    things.py <out> <parts>                        stooks, haycocks, haystacks, racks
    stands.py <out> <parts>                        whole pieces of far wood, out of the trees' own far pictures; after trees.py
    pack.py <parts> <cards> <out>                  all of it into one flora.glb and one kit.json
    lighten.py <out> <smaller>                     the same set with halved pictures, for a weaker card

`snap.c` is compiled by `snap.py` at the first start (gcc). What each picture was made of: `public/media/CREDITS.md`.
