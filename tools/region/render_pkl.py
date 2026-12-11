# render a region.pkl (GA + GB, props included; rock key tiles left as a blue-grey fill) to png, run from the repo root:
# python3 tools/region/render_pkl.py ROM PKL LEVELS(csv) OUT.png
import sys, pickle, numpy as np
sys.path.insert(0, 'tools/join'); sys.path.insert(0, 'tools/siege')
from cells import load
import shore8
from PIL import Image
rom, pk, lv, out = sys.argv[1:5]
R = pickle.load(open(pk, 'rb'))
_, _, rgb, grids, pixels = load(rom, [int(x) for x in lv.split(',')])
GA, GB = R['GA'], R['GB']; H8, W8 = len(GA), len(GA[0])
im = np.zeros((H8 * 8, W8 * 8, 3), np.uint8); im[:] = (70, 100, 120)
cache = {}
def px(k):
    if k not in cache:
        try: cache[k] = shore8.tile_px(k, pixels, rgb)
        except Exception: cache[k] = None
    return cache[k]
for G in (GA, GB):
    for y in range(H8):
        for x in range(W8):
            k = G[y][x]
            if isinstance(k[0], tuple) or not k[0] and G is GB: continue
            r = px(k)
            if r is None: continue
            a, tr = r; sl = im[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
            sl[~tr] = a[~tr]
Image.fromarray(im).save(out)
