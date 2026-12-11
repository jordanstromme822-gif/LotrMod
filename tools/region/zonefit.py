"""Fit a region's tile-set zones into VRAM (Fangorn, 2026-12-04).

python3 tools/region/zonefit.py ROM REGION_DIR PACK.json OUT_DIR

The big-map engine loads one tile set per band of rows (PACK.json 'zones', each with 'margin' rows above and below,
as tools/region/pack.py packs them): at most 944 lower-layer (A) and 512 upper-layer (B) tiles. A zone that holds a
whole Entwood level (Entwash alone uses 939 A tiles) has no room for the few grass and shore tiles the region tool
grew round it from the other levels. This swaps those out: in a zone over budget, the new ground's rarest tiles that
the zone's own level doesn't have are replaced, spot by spot, by the closest-looking tile (same flips and palette row)
that every zone where the spot shows already loads, until the zone fits. Tiles inside the placed levels are never
changed. OUT_DIR gets REGION_DIR's files with the new region.pkl and zonefit.json (what was swapped).
"""
import collections, json, os, pickle, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load
import shore8

rom, rdir, pack_path, out = sys.argv[1:5]
PK = json.load(open(pack_path))
os.makedirs(out, exist_ok=True)
for f in os.listdir(rdir):
    if f not in ('region.pkl', 'region.png'): shutil.copy(os.path.join(rdir, f), os.path.join(out, f))
R = pickle.load(open(os.path.join(rdir, 'region.pkl'), 'rb'))
GA, GB = R['GA'], R['GB']
H8, W8 = len(GA), len(GA[0])
levels = [e['level'] for e in PK['levels']]
_, _, rgb, grids, pixels = load(rom, levels)
inblock = np.zeros((H8, W8), bool)
for b in R['blocks']: inblock[b['y'] * 4:(b['y'] + b['h']) * 4, b['x'] * 4:(b['x'] + b['w']) * 4] = True
if PK.get('rim_swappable'):   # (Dunharrow) a block's spots the region tool redrew (its rim's grass lips) are new ground too: only
    lv_of = {e.get('block'): e['level'] for e in PK['levels']}   # spots still holding the level's own tile stay fixed
    for b in R['blocks']:
        g = grids.get(lv_of.get(b['name']))
        if g is None: continue
        for cy, row in enumerate(g):
            for cx, c in enumerate(row):
                for k in range(16):
                    y, x = (b['y'] + cy) * 4 + k // 4, (b['x'] + cx) * 4 + k % 4
                    if y < H8 and x < W8 and (GA[y][x][0] != c[0][k][0] or GB[y][x][0] != c[1][k][0]): inblock[y, x] = False
M = PK.get('margin', 8); Z = PK['zones']
rows = [(max(0, (a - M) * 4), min(H8, (b + M) * 4)) for a, b in Z]
LIMIT = {'A': PK.get('fit_max_a', PK.get('max_a', 944)) - 1, 'B': 512}     # one A slot kept for pack.py's zone marker tile;
# fit_max_a (Pelennor Camps 2026-12-11): fit full zones that share many tiles below max_a, so pack.py's slots have room
log = []
for name, G in (('A', GA), ('B', GB)):
    def zsets():
        return [{t[0] for r in G[y0:y1] for t in r} for y0, y1 in rows]
    sets = zsets()
    for z, (y0, y1) in enumerate(rows):
        while len(sets[z]) > LIMIT[name]:
            cnt = collections.Counter(); fixed = set(); flags = collections.defaultdict(collections.Counter)
            for y in range(y0, y1):
                for x in range(W8):
                    t = G[y][x]
                    if inblock[y, x]: fixed.add(t[0])
                    else: cnt[t[0]] += 1; flags[t[0]][t[1]] += 1
            cand = [t for t in cnt if t not in fixed and t != 0 and not isinstance(t, tuple)]   # never the mountains' key tile
            if not cand: raise SystemExit('zone %d layer %s: %d tiles, nothing left to swap' % (z, name, len(sets[z])))
            t = min(cand, key=lambda k: cnt[k])
            # the rows where t shows: every zone covering any of them must already hold the replacement
            ys = sorted({y for y in range(H8) for x in range(W8) if G[y][x][0] == t})
            need = [s for s, (a, b) in enumerate(rows) if any(a <= y < b for y in ys)]
            pool = set.intersection(*[sets[s] for s in need]) - {t}
            fl = flags[t].most_common(1)[0][0]
            im = shore8.tile_px((t, fl), pixels, rgb)[0]
            best = min((r for r in pool if r != 0 and not isinstance(r, tuple)), key=lambda r: float(((shore8.tile_px((r, fl), pixels, rgb)[0] - im) ** 2).sum()))
            n = 0
            for y in ys:
                for x in range(W8):
                    if G[y][x][0] == t and not inblock[y, x]: G[y][x] = (best, G[y][x][1]); n += 1
            log.append([name, z, t, best, n])
            sets = zsets()
    print(name, 'zone tiles', [len(s) for s in sets])
pickle.dump(R, open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump(dict(swapped=log), open(os.path.join(out, 'zonefit.json'), 'w'))
print('swapped', len(log), 'tiles,', sum(l[4] for l in log), 'spots')
