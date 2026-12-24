#!/usr/bin/env python3
"""The Tower of Cirith Ungol's inside as one region (Phase 4 item 2, 2026-12-24), on the Orthanc pattern
(orthanc_in_gen.py): the Top Room (4) at the region's origin and the Tower (5) below it, each level's own map cell for
cell, nothing new drawn between them. Sam's way in the game: Ambush (6) -> Parapet (9) -> Tower (5) -> Top Room (4) ->
the Cirith Campsite (7). Both levels use the tower tile set 0x0880C99C (the Parapet and the pass outside use another).

    python3 tools/region/cirith_in_gen.py ROM OUT_DIR

(The rest of this docstring is orthanc_in_gen.py's, for the outside fill.)

Layout (b), chosen 2026-12-23: the hall stays at (0, 0), so the fixed spots Saruman roams between keep their level
coordinates; Tower Levels sits at (0, 768) (24 cells down), its four floor rooms side by side as in the game, joined
by its own stairs. Both levels use the tower tile set (0x0895DF24), so one region can hold them (866 layer A tiles).
Where neither level has a map (right of the hall, x 1248-2240) the ground is the levels' own outside (the dark stone
round their walls: back layer tile 792, walk byte 2), redrawn 8 px by 8 px from the pairs of outside tiles the hall's
map puts next to each other (tools/join/gravel8.py), so it has the maps' loose look and no repeat.
Writes OUT_DIR/region.pkl (pack.py's input) and region.json.
"""
import json, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import Level, Rom   # noqa: E402
import gravel8   # noqa: E402

rom_path, out = sys.argv[1:3]
R = Rom(rom_path)
PLACE = [(4, 'Top Room', 0, 0), (5, 'Tower', 0, 25)]   # level, block name, cell x, cell y
lv = {L: Level(R, L) for L, *_ in PLACE}
assert len({l.tileset for l in lv.values()}) == 1, 'one tile set per region'
W = max(x + lv[L].w for L, _, x, y in PLACE); H = max(y + lv[L].h for L, _, x, y in PLACE)
# the outside: the hall's plain stone round its walls, taken only where nothing else stands (its top two 8 px rows and
# its four leftmost and rightmost columns: the wall tiles also have the outside's back tile and walk byte, so a wider
# pick put bits of wall in the fill)
SRC = 4   # the outside is the Top Room's
A, B, C = lv[SRC].tilegrid(0), lv[SRC].tilegrid(1), lv[SRC].colgrid()
OUT_B = B[0][0]
pure = lambda y, x: y < 2 or x < 4 or x >= len(A[0]) - 4
src = [[[A[y][x] if pure(y, x) and B[y][x] == OUT_B and C[y][x] == 2 else None for x in range(len(A[0]))] for y in range(len(A))]]
gkeys = sorted({t for g in src for r in g for t in r if t is not None})
VOID_A, VOID_B, VOID_C = src[0][0][0], OUT_B, 2
GA = [[VOID_A] * (W * 4) for _ in range(H * 4)]
GB = [[VOID_B] * (W * 4) for _ in range(H * 4)]
GC = [[VOID_C] * (W * 4) for _ in range(H * 4)]
blocks = []
for L, name, cx, cy in PLACE:
    l = lv[L]; A, B, C = l.tilegrid(0), l.tilegrid(1), l.colgrid()
    for y in range(l.h * 4):
        for x in range(l.w * 4):
            GA[cy * 4 + y][cx * 4 + x] = A[y][x]; GB[cy * 4 + y][cx * 4 + x] = B[y][x]; GC[cy * 4 + y][cx * 4 + x] = C[y][x]
    blocks.append(dict(name=name, x=cx, y=cy, w=l.w, h=l.h))
spots = [(y, x) for y in range(H * 4) for x in range(W * 4) if not any(cx * 4 <= x < (cx + lv[L].w) * 4 and cy * 4 <= y < (cy + lv[L].h) * 4 for L, _, cx, cy in PLACE)]
gravel8.synth(GA, GB, GC, spots, gkeys, src, {k: VOID_C for k in gkeys}, VOID_B, seed=7)
os.makedirs(out, exist_ok=True)
pickle.dump(dict(name='Cirith Ungol tower', W=W, H=H, origin_cell=[0, 0], blocks=blocks, GA=GA, GB=GB, GC=GC), open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump(dict(name='Cirith Ungol tower', cells=[W, H], blocks=blocks, tileset=hex(lv[SRC].tileset), outside=dict(back=list(OUT_B), walk=VOID_C, tiles=len(gkeys), spots=len(spots))), open(os.path.join(out, 'region.json'), 'w'), indent=1)
print('region', W, 'x', H, 'cells', blocks)
