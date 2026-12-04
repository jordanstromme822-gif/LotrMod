#!/usr/bin/env python3
"""Orthanc's two region blocks from tools/region/orthanc_top.py's horns (2026-11-22, made a tool 2026-12-04).

    python3 tools/region/orthanc_block.py HORNS.pkl WORLD.pkl WORLD_ORTH.pkl HBLOCK.pkl

WORLD_ORTH.pkl: the joined Flooded Field + Tower Base (tools/join/fill.py) with the tower top's tile fixes. HBLOCK.pkl:
the horns' footprint as a block with no tiles (the page draws the horns, tools/region/orthanc/layer.py) and its collision
filled across each row from the first blocked spot to the last, so the whole taller tower is solid.
"""
import pickle, sys
h = pickle.load(open(sys.argv[1], 'rb')); d = pickle.load(open(sys.argv[2], 'rb'))
A, B, C = h['A'], h['B'], h['C']
for Y, X, t in h['fixA']: d['GA'][Y][X] = t
pickle.dump(d, open(sys.argv[3], 'wb'))
GC = []
for row in C:
    xs = [x for x, c in enumerate(row) if c == 1]
    GC.append([1 if xs and xs[0] <= x <= xs[-1] else c for x, c in enumerate(row)])
pickle.dump(dict(GA=[[None] * len(r) for r in A], GB=[[(0, 0)] * len(r) for r in B], GC=GC, W=len(A[0]) // 4, H=len(A) // 4,
                 newpix={}), open(sys.argv[4], 'wb'))
print('orthanc blocks', len(A[0]) // 4, 'x', len(A) // 4, 'cells')
