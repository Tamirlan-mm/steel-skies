"""Single leaves out of ambientCG scans: cutscans.py <src> <out>. leaves.py does it; only its species are chosen here."""
import sys, os, types
src, out = sys.argv[1:3]; code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'leaves.py')).read().replace('\nmain()\n', '\n')
ns = {}; sys.argv = ['x', src, out]; exec(compile(code, 'leaves', 'exec'), ns)
ns['acg']('LeafSet016', 0, .11); ns['acg']('LeafSet009', 0, .095); ns['acg']('LeafSet010', 0, .12); ns['acg']('LeafSet023', 90, .09); ns['acg']('LeafSet004', 0, .09)
