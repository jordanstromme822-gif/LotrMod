"""Picture of a region.pkl (the game's own tiles, no page layers), whole or a crop, for checks.

python3 tools/region/render.py ROM REGION_DIR LEVELS OUT.png [x0 y0 x1 y1 px] [--scale k] [--walk]

LEVELS: comma list of the levels whose tileset and palette the region uses (the first one's). --walk tints blocked
spots red, so walls, trees and the edge can be checked against the picture.
"""
import os, pickle, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load
import build
args = [a for a in sys.argv[1:] if not a.startswith('--')]
rom, rdir, lvs, out = args[:4]
R = pickle.load(open(os.path.join(rdir, 'region.pkl'), 'rb')); GA, GB, GC = R['GA'], R['GB'], R['GC']
H8, W8 = len(GA), len(GA[0])
x0, y0, x1, y1 = [int(v) // 8 for v in args[4:8]] if len(args) >= 8 else (0, 0, W8, H8)
RM, _, rgb, grids, pixels = load(rom, [int(v) for v in lvs.split(',')])
need = {t[0] for G in (GA, GB) for r in G[y0:y1] for t in r[x0:x1] if not isinstance(t[0], tuple)} - set(pixels)
if need:
    from cells import rom_tiles
    pixels.update(dict(zip(sorted(need), rom_tiles(RM, build.Level(RM, int(lvs.split(',')[0])).tileset, sorted(need)))))
key = (255, 0, 255)
sub = lambda G: [[(0, 0) if isinstance(t[0], tuple) else t for t in r[x0:x1]] for r in G[y0:y1]]
rgb_v = rgb.copy(); rgb_v[::16] = (20, 24, 20)
img = build.render(sub(GA), sub(GB), pixels, rgb_v, 0, 0, x1 - x0, y1 - y0).clip(0, 255).astype(np.uint8)
if '--walk' in sys.argv:
    blk = np.array([[(GC[y][x] & 7) == 1 for x in range(x0, x1)] for y in range(y0, y1)])
    m = np.kron(blk, np.ones((8, 8), bool)); img[m] = (img[m] * 0.6 + np.array([255, 0, 0]) * 0.4).astype(np.uint8)
im = Image.fromarray(img)
k = next((float(a.split('=')[1]) for a in sys.argv if a.startswith('--scale=')), 1.0)
if k != 1: im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
im.save(out); print(out, im.size)
