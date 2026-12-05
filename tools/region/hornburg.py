#!/usr/bin/env python3
"""The Hornburg and the Deeping Wall as one block for the Helm's Deep region (2026-12-04).

    python3 tools/region/hornburg.py ROM OUT.pkl [PREVIEW.png]

Joins Hornburg (level 46) and Hornburg Valley (47) the way the Siege map does (tools/siege/build.py): the Valley sits at
(162, 60) tiles from the Hornburg, and the Valley wins where the two overlap past the Hornburg's own wall (x >= 192 or
y >= 96). The Hornburg's two wall stairs have collapsed top steps; the Valley's identical stair is copied over them (the
Siege map's fix). What the region's own ground should cover is left open (None):
- the black void above the Deep and the stray tower piece in it,
- the black sky pieces left between the merlons,
- the Valley's dark forest strip along its bottom and left side (the Coomb opens south into the region's ground).
Tile ids are the region tools' (cells.py SWAP: the Hornburg's empty tile 47 is 0 here).

OUT.pkl: dict GA, GB, GC (8 px grids; GA None = open, its GC None too), W, H (32 px cells), like tools/join/level.py's world.pkl.
"""
import os, pickle, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load, cell_img, BLANK
from build import pix

DX, DY = 162, 60
rom, out = sys.argv[1:3]
R, lv, rgb, grids, pixels = load(rom, [46, 47])

def g8(L):
    g = grids[L]; h, w = len(g) * 4, len(g[0]) * 4
    return [[[g[y // 4][x // 4][i][(y % 4) * 4 + x % 4] for x in range(w)] for y in range(h)] for i in (0, 1, 2)]
LA, LB, LC = g8(46); MA, MB, MC = g8(47)
# the Hornburg's collapsed stair tops <- the Valley's intact stair (offsets from tools/siege/build.py)
for (x0, x1, y0, y1), (bx0, bx1, by0, by1), vx, vy in (((40, 49, 49, 60), (36, 66, 44, 82), -22, -36),
                                                       ((180, 189, 73, 84), (170, 192, 62, 100), -DX, -DY)):
    for y in range(by0, by1):
        for x in range(bx0, bx1):
            yy, xx = y + vy, x + vx
            if not (0 <= yy < len(MA) and 0 <= xx < len(MA[0])): continue
            if x0 <= x < x1 and y0 <= y < y1:
                LA[y][x], LB[y][x], LC[y][x] = MA[yy][xx], MB[yy][xx], MC[yy][xx]
            elif LA[y][x] == MA[yy][xx] and LB[y][x] == MB[yy][xx] and LA[y][x][0] != BLANK:
                LC[y][x] = MC[yy][xx]

W8, H8 = 264, 160
GA = [[None] * W8 for _ in range(H8)]; GB = [[(BLANK, 0)] * W8 for _ in range(H8)]; GC = [[None] * W8 for _ in range(H8)]
src = [[''] * W8 for _ in range(H8)]
for y in range(100):
    for x in range(192):
        GA[y][x], GB[y][x], GC[y][x], src[y][x] = LA[y][x], LB[y][x], LC[y][x], '46'
for y in range(100):
    for x in range(100):
        X, Y = x + DX, y + DY
        if X >= 192 or Y >= 96: GA[Y][X], GB[Y][X], GC[Y][X], src[Y][X] = MA[y][x], MB[y][x], MC[y][x], '47'

lum = rgb.sum(1) / 3.0
def black(t, th=0.95):
    if t is None or t[0] == BLANK: return False
    p = pix(pixels[t[0]]); return float(np.mean([(lum[(t[1] >> 12) * 16 + v] if v else 0) < 12 for v in p.flatten()])) >= th
opened = 0
def drop(x, y):
    global opened
    if GA[y][x] is not None: opened += 1
    GA[y][x] = None; GB[y][x] = (BLANK, 0); GC[y][x] = None   # (None: the region's ground brings its own walk byte)
for y in range(H8):
    for x in range(W8):
        t = GA[y][x]
        if t is None: continue
        if t[0] == BLANK and GB[y][x][0] == BLANK: drop(x, y)                         # void
        elif src[y][x] == '46' and 136 <= x < 144 and y < 12: drop(x, y)                # stray tower piece in the void
        elif GB[y][x][0] == BLANK and black(t) and y < (62 if x < 192 else 92): drop(x, y)   # black sky behind the wall (not the shrubs in front)
# the Valley's dark forest strip: its bottom rows and its left side below the wall (the Coomb runs on south)
for y in range(DY + 86, DY + 100):
    for x in range(DX, DX + 100):
        if src[y][x] == '47': drop(x, y)
for y in range(100, DY + 86):                     # its left strip, below the Hornburg's own map
    for x in range(DX, DX + 6):
        if src[y][x] == '47': drop(x, y)
# the Deep: only a band of its dark ground stays behind the wall (KEEP spots above the walkway); the rest is left to the
# region (the gorge's own dark ground where the outline goes on, mountains elsewhere)
KEEP = int(os.environ.get('DEEP_KEEP', 14))
def stone(t):                                     # the wall's grey stone (merlons, walkway), not the dark ground or torch light
    p = pix(pixels[t[0]]); c = rgb[(t[1] >> 12) * 16 + p].reshape(-1, 3).astype(float)
    return c.mean() > 70 and abs(c[:, 0].mean() - c[:, 2].mean()) < 16
for x in range(50, W8):
    walk = [y for y in range(H8) if GA[y][x] is not None and stone(GA[y][x])]
    if not walk: continue
    for y in range(0, max(0, walk[0] - KEEP)): drop(x, y)
# plain grass of the Coomb left open too (the region's own grass grows there), so neither map's patches end in a
# straight line at its old edge; grass next to anything else (shrubs, stairs, torch rings, the stream) stays
def grassy(x, y):
    t = GA[y][x]
    if t is None or GB[y][x][0] != BLANK: return False   # (its walk byte is redone by the region: the maps edge-block their last rows)
    p = pix(pixels[t[0]]); c = rgb[(t[1] >> 12) * 16 + p].reshape(-1, 3).astype(float)
    return c[:, 1].mean() > c[:, 0].mean() * 1.08 and c[:, 2].mean() < c[:, 1].mean() + 4
G = np.array([[GA[y][x] is None or grassy(x, y) for x in range(W8)] for y in range(H8)])   # open spots count as grass
from scipy import ndimage
core = ndimage.binary_erosion(G, iterations=int(os.environ.get('GRASS_MARGIN', 3)), border_value=1)
for y, x in zip(*np.nonzero(core)): drop(x, y)
# crumbs left by the cuts (a lone shrub tile, a corner of the Valley's forest): pieces of under 120 spots go too
lab, n = ndimage.label(np.array([[t is not None for t in r] for r in GA]))
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
for y, x in zip(*np.nonzero(np.isin(lab, [i + 1 for i, v in enumerate(sizes) if v < 120]))): drop(x, y)
print('opened', opened)
pickle.dump(dict(GA=GA, GB=GB, GC=GC, W=W8 // 4, H=H8 // 4, src=src), open(out, 'wb'))
if len(sys.argv) > 3:
    from PIL import Image
    import build
    build.BLANK = BLANK
    A = [[t if t is not None else (BLANK, 0) for t in r] for r in GA]
    img = build.render(A, GB, pixels, rgb, 0, 0, W8, H8).clip(0, 255).astype(np.uint8)
    for y in range(H8):
        for x in range(W8):
            if GA[y][x] is None: img[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = (255, 0, 255)
    Image.fromarray(img).save(sys.argv[3])
