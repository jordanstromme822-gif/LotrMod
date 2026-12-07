"""End the ridges a level's edge cut through with the game's own ridge tips (Edoras, 2026-12-05).

python3 tools/region/ridge_ends.py ROM REGION_CONFIG.json IN_DIR OUT_DIR [--near N] [--sheet PNG]

A joined level's rock ridges (Rohan's spiked limestone fences, cliff walls) that ran on past the level's edge were cut
by the edge cleanup (tools/region/region.py) and stop in a straight vertical line in the new grass. The levels themselves
end their ridges with a tip: the spikes get shorter and the ridge comes down to the ground. This step finds each cut end
(a straight run of 4+ rock spots, one column, with ground beyond, within N spots of a block's edge) and gives it a tip
from the levels: a column somewhere in the source levels (region config 'blocks' levels + 'source_levels') whose tiles
match the cut column (same tile pairs, up to 3 rows up or down) and after which the ridge ends within 10 columns on the
same side. Those tip columns are copied after the cut, spot by spot (lower tile, upper tile, collision); spots of the
source that are plain ground are left as the region's own ground. A tip only goes where all the spots it covers are
plain new ground. The art is the game's own, never mirrored.

IN_DIR holds region.pkl/region.json/region.png (tools/region/region.py); OUT_DIR gets them back with the tips added and
ridge_ends.json (what went where).
"""
import json, os, pickle, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load, BLANK, pix
import build

rom, cfg_path, ind, out = sys.argv[1:5]
CUT = float(sys.argv[sys.argv.index('--cost') + 1]) if '--cost' in sys.argv else 45.0
NEAR = int(sys.argv[sys.argv.index('--near') + 1]) if '--near' in sys.argv else 10
CFG = json.load(open(cfg_path))
levels = sorted({b['level'] for b in CFG['blocks'] if 'level' in b} | set(CFG.get('source_levels', [])))
_, _, rgb, grids, pixels = load(rom, levels)
R = pickle.load(open(os.path.join(ind, 'region.pkl'), 'rb'))
GA, GB, GC = R['GA'], R['GB'], R['GC']; H8, W8 = len(GA), len(GA[0])

grey_c = {}
def greyish(t):                                  # a tile mostly grey or dark stone (the ridges), not straw, earth or water
    if t is None or t[0] == BLANK or t[0] not in pixels: return None
    if t not in grey_c:
        p = pix(pixels[t[0]]); c = rgb[(t[1] >> 12) * 16 + p].astype(np.float32); m = p != 0
        if not m.any(): grey_c[t] = None
        else:
            q = c[m]; sat = q.max(1) - q.min(1); lum = q.mean(1)
            grey_c[t] = float((((sat < 28) & (lum > 40)) | (lum < 45)).mean())
    return grey_c[t]
brown_c = {}
def brownish(t):                                 # wood: warm brown pixels (a ladder, a plank, a cart)
    if t is None or t[0] == BLANK or t[0] not in pixels: return False
    if t not in brown_c:
        p = pix(pixels[t[0]]); c = rgb[(t[1] >> 12) * 16 + p].astype(np.float32); m = p != 0
        q = c[m] if m.any() else np.zeros((1, 3))
        brown_c[t] = bool(((q[:, 0] > q[:, 2] + 40) & (q[:, 0] > q[:, 1] + 15) & (q[:, 0] < 230)).mean() > 0.3)
    return brown_c[t]
leaf_c = {}
def leafy(t):                                    # leaves: green pixels (a tree, a bush)
    if t is None or t[0] == BLANK or t[0] not in pixels: return False
    if t not in leaf_c:
        p = pix(pixels[t[0]]); c = rgb[(t[1] >> 12) * 16 + p].astype(np.float32); m = p != 0
        q = c[m] if m.any() else np.zeros((1, 3))
        leaf_c[t] = bool(((q[:, 1] > q[:, 0] + 8) & (q[:, 1] > q[:, 2] + 20)).mean() > 0.25)
    return leaf_c[t]
earth_c = {}
def earthy(t):                                   # a cliff face: warm earth or pale stone, no leaves, no water
    if t is None or t[0] == BLANK or t[0] not in pixels: return False
    if t not in earth_c:
        p = pix(pixels[t[0]]); c = rgb[(t[1] >> 12) * 16 + p].astype(np.float32); m = p != 0
        q = c[m] if m.any() else np.zeros((1, 3))
        earth_c[t] = bool(m.mean() > 0.5 and ((q[:, 0] >= q[:, 2] + 12) & (q[:, 1] <= q[:, 0] + 12)).mean() > 0.6)
    return earth_c[t]
BROWN = CFG.get('ridge_brown')                   # (Dimholt 2026-12-07) the levels' ridges are brown earth cliffs, not grey stone
def is_rock(a, b, c):
    if (c & 7) == 0: return False
    if BROWN and (earthy(b) if b is not None and b[0] != BLANK else earthy(a)): return True
    g = [v for v in (greyish(a), greyish(b)) if v is not None]
    return bool(g) and max(g) > 0.55
def is_plain(a, b, c):
    return (c & 7) == 0 and (b is None or b[0] == BLANK)

rock = np.array([[is_rock(GA[y][x], GB[y][x], GC[y][x]) for x in range(W8)] for y in range(H8)])
plain = np.array([[is_plain(GA[y][x], GB[y][x], GC[y][x]) and GA[y][x][0] != BLANK for x in range(W8)] for y in range(H8)])
walkable = np.array([[((GC[y][x] & 7) == 0 or GB[y][x][0] == BLANK) and GA[y][x][0] != BLANK and not rock[y, x] for x in range(W8)] for y in range(H8)])   # ground (a grass lip on it too, or a stray blocked ground spot the edge left)
blocks = R['blocks']
def edge_dist(x, y):
    for b in blocks:
        bx, by, bw, bh = b['x'] * 4, b['y'] * 4, b['w'] * 4, b['h'] * 4
        if bx - 2 <= x < bx + bw + 2 and by - 2 <= y < by + bh + 2:
            return b['name'], min(x - bx, bx + bw - 1 - x, y - by, by + bh - 1 - y)
    return None, 99

# the cut ends
ends = []
for dx in (1, -1):
    b_ = rock & np.roll(plain, -dx, axis=1)
    for x in range(1, W8 - 1):
        y = 0
        while y < H8:
            if b_[y, x]:
                y0 = y
                while y < H8 and b_[y, x]: y += 1
                nm, d = edge_dist(x + dx, (y0 + y) // 2)
                if y - y0 >= 4 and nm and d <= NEAR: ends.append(dict(block=nm, dx=dx, x=x, y0=y0, y1=y))
            else: y += 1
print('cut ends', len(ends))

# the source levels' spots
SRC = {}
for L in levels:
    g = grids[L]; h8, w8 = len(g) * 4, len(g[0]) * 4
    A = [[None] * w8 for _ in range(h8)]; B = [[None] * w8 for _ in range(h8)]; C = [[1] * w8 for _ in range(h8)]
    for cy, row in enumerate(g):
        for cx, c in enumerate(row):
            for k in range(16): A[cy * 4 + k // 4][cx * 4 + k % 4] = c[0][k]; B[cy * 4 + k // 4][cx * 4 + k % 4] = c[1][k]; C[cy * 4 + k // 4][cx * 4 + k % 4] = c[2][k]
    rk = np.array([[is_rock(A[y][x], B[y][x], C[y][x]) for x in range(w8)] for y in range(h8)])
    SRC[L] = (A, B, C, rk, h8, w8)

desc_c = {}
def desc(a, b):                                  # a spot drawn (lower tile, upper over it), as 2 x 2 mean colours
    k = (a, b)
    if k not in desc_c:
        im = np.zeros((8, 8, 3), np.float32)
        for t in (a, b):
            if t is None or t[0] == BLANK or t[0] not in pixels: continue
            p = pix(pixels[t[0]])
            if t[1] & 0x400: p = p[:, ::-1]
            if t[1] & 0x800: p = p[::-1]
            m = p != 0; im[m] = rgb[(t[1] >> 12) * 16 + p][m]
        desc_c[k] = im.reshape(2, 4, 2, 4, 3).mean(axis=(1, 3)).reshape(-1)
    return desc_c[k]
for L, (A, B, C, rk, h8, w8) in list(SRC.items()):
    D = np.array([[desc(A[y][x], B[y][x]) for x in range(w8)] for y in range(h8)], np.float32)
    from scipy import ndimage
    lab, nl = ndimage.label(rk, structure=np.ones((3, 3)))
    lo_x = ndimage.minimum(np.indices(rk.shape)[1], lab, range(nl + 1)); hi_x = ndimage.maximum(np.indices(rk.shape)[1], lab, range(nl + 1))
    SRC[L] = (A, B, C, rk, h8, w8, D, lab, np.array(lo_x), np.array(hi_x))

placed = []
PLAIN_SRC = {}
taken = np.zeros((H8, W8), bool)
for e in ends:
    dx, xc, y0, y1 = e['dx'], e['x'], e['y0'], e['y1']
    r0, r1 = max(0, y0 - 2), min(H8, y1 + 2)          # the window: the cut run and a little round it
    n = r1 - r0
    T = np.array([desc(GA[r][xc], GB[r][xc]) for r in range(r0, r1)], np.float32)
    T2 = np.array([desc(GA[r][xc - dx], GB[r][xc - dx]) for r in range(r0, r1)], np.float32)   # and the column before it
    wgt = np.array([2.0 if rock[r, xc] else 0.5 for r in range(r0, r1)], np.float32)
    best = None
    for L, (A, B, C, rk, h8, w8, D, lab, lo_x, hi_x) in SRC.items():
        if h8 < n + 2: continue
        # every top row ys and column xm at once: cost of the window against the cut column (and the one before it)
        from numpy.lib.stride_tricks import sliding_window_view
        Wv = sliding_window_view(D, n, axis=0)                     # (h8-n+1, w8, 12, n)
        cost = (np.abs(Wv - T.T[None, None]).mean(2) * wgt).sum(-1) / wgt.sum()
        xs_ = np.arange(w8); prev = np.clip(xs_ - dx, 0, w8 - 1)
        cost2 = (np.abs(Wv[:, prev] - T2.T[None, None]).mean(2) * wgt).sum(-1) / wgt.sum()
        cost = cost + cost2
        for ys, xm in zip(*np.unravel_index(np.argsort(cost, axis=None)[:400], cost.shape)):
            if not (1 <= xm < w8 - 1): continue
            rs0, rs1 = ys, ys + n
            if not rk[rs0:rs1, xm].sum() >= 0.6 * rock[r0:r1, xc].sum(): continue
            ids = {int(v) for v in lab[rs0:rs1, xm] if v}
            if not ids: continue
            ext = max((hi_x[i] - xm) if dx > 0 else (xm - lo_x[i]) for i in ids)   # how far the ridge runs on past the column
            if any((hi_x[i] >= w8 - 3) if dx > 0 else (lo_x[i] <= 2) for i in ids): continue   # cut by its own map's edge: no tip
            k = int(ext) if 1 <= ext <= 10 else None
            if not k: continue
            key = float(cost[ys, xm])
            if best is None or key < best[0]: best = (key, L, int(xm), int(ys - r0), k)
            break
    if best is None or best[0] > CUT: print('no tip for', e, 'best cost', best and round(best[0], 1)); continue
    c_, L, xm, dy, k = best
    A, B, C, rk, h8, w8, D, lab, lo_x, hi_x = SRC[L]
    ids = [int(v) for v in lab[r0 + dy:r1 + dy, xm] if v]
    # only the ridge itself: the source's rock joined to the matched column (no boulders, tents or pools beside it)
    ridge_all = np.isin(lab, ids)
    # with the ground right round it, column by column 2 spots above and below the ridge (its spike bases and its
    # shadow are drawn into the ground tiles there); other things beside it (a ladder, a tree) are left out
    keep = np.zeros_like(ridge_all)
    for j in range(1, k + 2):
        xs = xm + dx * j
        if not (0 <= xs < w8): continue
        rr = np.nonzero(ridge_all[:, xs])[0]
        if not len(rr):
            rr = np.nonzero(ridge_all[:, xm + dx * (j - 1)])[0]
            if not len(rr): continue
        for y in range(max(0, rr.min() - 2), min(h8, rr.max() + 3)):
            # plain grass stays the region's own (a source's grass is another shade and shows as squares)
            if ridge_all[y, xs] or not (is_plain(A[y][xs], B[y][xs], C[y][xs]) or any(brownish(t) or leafy(t) for t in (A[y][xs], B[y][xs]))): keep[y, xs] = True
    ridge_all = keep
    spots = []; blocked = 0
    for j in range(1, k + 2):
        xs, xt = xm + dx * j, xc + dx * j
        for r in range(max(0, r0 - 12), min(H8, r1 + 12)):
            rs = r + dy
            if not (0 <= rs < h8 and 0 <= xt < W8): continue
            a, b, c = A[rs][xs], B[rs][xs], C[rs][xs]
            if not ridge_all[rs, xs]: continue      # the source's ground and things: the region keeps its own
            if not walkable[r, xt] or taken[r, xt]:
                if rk[rs, xs]: blocked += 1
                continue
            spots.append((r, xt, a, b, c))
    if not spots or blocked > 2:
        print('tip would cover something, skipped', e, 'from', L, xm, 'blocked', blocked); continue
    for r, x, a, b, c in spots:
        GA[r][x] = a; GB[r][x] = b if b is not None else (BLANK, 0); GC[r][x] = c; taken[r, x] = True
    placed.append(dict(e, level=L, src_x=xm, dy=dy, cols=k, spots=len(spots), cost=round(c_, 1)))
    print('tip', e['block'], 'E' if dx > 0 else 'W', 'at', xc * 8, y0 * 8, 'from level', L, 'col', xm, 'dy', dy, 'cols', k, 'cost', round(c_, 1))

os.makedirs(out, exist_ok=True)
for f in os.listdir(ind):
    if f not in ('region.pkl', 'region.png') and os.path.isfile(os.path.join(ind, f)): shutil.copy(os.path.join(ind, f), os.path.join(out, f))
R['GA'], R['GB'], R['GC'] = GA, GB, GC
pickle.dump(R, open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump(dict(ends=len(ends), placed=placed), open(os.path.join(out, 'ridge_ends.json'), 'w'), indent=1)
build.BLANK = BLANK
rgb_v = rgb.copy(); rgb_v[::16] = (70, 104, 118)
img = build.render(GA, GB, pixels, rgb_v, 0, 0, W8, H8).clip(0, 255).astype(np.uint8)
Image.fromarray(img).save(os.path.join(out, 'region.png'))
print('tips placed', len(placed), 'of', len(ends))
