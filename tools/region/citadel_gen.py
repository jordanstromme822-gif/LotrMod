#!/usr/bin/env python3
"""Minas Tirith's citadel as three small regions (Phase 4 item 2, 2026-12-24): the Court of Kings (63), the Steward's
Tomb (67) and Denethor Fall (68). Each level has a tile set of its own (0x89A35F4, 0x89C5818, 0x89C9B18), so each is a
region alone (one tile set per region), in its own slot, the level at the region's origin so its scripts and fixed
spots keep their coordinates.

    python3 tools/region/citadel_gen.py ROM OUT_DIR LEVEL

What the region adds: map past the level's right and bottom edges, so the wide view never runs off the level's map
(Denethor Fall is 320 px wide, narrower than the view). The citadel stands in the open: round its walls the maps have
no ground, only the tile set's empty (key) tile over the sky picture behind. The maps use the back layer's corner tile
for it on both layers (63: 24, 68: 20), walk byte 2 (blocked), so the added cells are that same empty tile. The
Steward's Tomb is inside the rock under the citadel: its map is dark stone round the hall (its corner's front tile, 0
in palette 6) with the sky only at its top right, so its added cells are that dark stone. A first try redrew the outside from the maps' edge tiles, as
Orthanc's inside does; here those edges are walls and roofs, and the fill came out as a jumble of wall pieces.
Writes OUT_DIR/region.pkl (pack.py's input) and region.json.
"""
import json, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import Level, Rom   # noqa: E402

rom_path, out, L = sys.argv[1], sys.argv[2], int(sys.argv[3])
NAMES = {63: 'Court of Kings', 67: "Steward's Tomb", 68: 'Denethor Fall'}
# extra cells right and below: the wide view is ~15 cells wide and ~9 high at most; Denethor Fall (10 cells) gets the
# most, so its fall is seen with ground round it rather than the edge of the map
EXTRA = {63: (6, 4), 67: (8, 4), 68: (10, 4)}
R = Rom(rom_path)
lv = Level(R, L)
ex, ey = EXTRA[L]
W, H = lv.w + ex, lv.h + ey
A, B, C = lv.tilegrid(0), lv.tilegrid(1), lv.colgrid()
OUT_B = B[0][0]
h8, w8 = len(A), len(A[0])
VOID_A, VOID_B, VOID_C = (A[0][0] if L == 67 else OUT_B), OUT_B, 2   # the sky (the key tile on both layers); the Tomb's dark stone
assert C[0][0] == 2
GA = [[VOID_A] * (W * 4) for _ in range(H * 4)]
GB = [[VOID_B] * (W * 4) for _ in range(H * 4)]
GC = [[VOID_C] * (W * 4) for _ in range(H * 4)]
for y in range(h8):
    for x in range(w8):
        GA[y][x] = A[y][x]; GB[y][x] = B[y][x]; GC[y][x] = C[y][x]
blocks = [dict(name=NAMES[L], x=0, y=0, w=lv.w, h=lv.h)]
spots = [(y, x) for y in range(H * 4) for x in range(W * 4) if not (x < w8 and y < h8)]
os.makedirs(out, exist_ok=True)
pickle.dump(dict(name=NAMES[L], W=W, H=H, origin_cell=[0, 0], blocks=blocks, GA=GA, GB=GB, GC=GC), open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump(dict(name=NAMES[L], cells=[W, H], blocks=blocks, tileset=hex(lv.tileset), outside=dict(front=list(VOID_A), back=list(OUT_B), walk=VOID_C, cells=len(spots))), open(os.path.join(out, 'region.json'), 'w'), indent=1)
print('region', NAMES[L], W, 'x', H, 'cells; empty 8 px cells added', len(spots))
