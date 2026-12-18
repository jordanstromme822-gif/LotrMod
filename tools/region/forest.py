"""Grow a forest over a region's open ground from the game's own trees (Fangorn, 2026-12-04).

python3 tools/region/forest.py PROPS.pkl REGION_DIR PACK.json CONFIG.json OUT_DIR

Fangorn as Tolkien has it: an old, close, tangled wood, walkable only where the trails and glades are. Two kinds of
ground (CONFIG, all region px):
- "walk": the polygon heroes may walk in. Inside it, trees from "inner" stand with room to pass between them (every
  spot under a tree and one spot round it plain, walkable, off the trails and glades), "spacing" px apart.
- Outside it, the deep wood: trees from "deep" packed as close as their pictures allow (a tree may stand on any new
  ground, never on a placed level), then every spot there is blocked, so the edge of the region is a wall of trees and
  the picture never shows the empty map past it.
"trails": [{"pts": [[x, y], ...], "w": px}] and "glades": [[x, y, r]] stay clear of trees (the trails also cut through
the deep wood: a door at a trail's end leads out). "keep_clear": [[x, y, r]] (entries, doors).
Every tree only uses tiles that each tile-set zone it shows in already loads (PACK.json 'zones', 'margin'), so the
forest costs no VRAM: a band whose level has its own trees (the Entwash) gets those ("per_zone" ids replace the lists).
Placements are random but seeded; OUT_DIR gets REGION_DIR's files with the new region.pkl and forest.json (placed).
"""
import collections, json, os, pickle, random, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
props_path, rdir, pack_path, cfg_path, out = sys.argv[1:6]
P = pickle.load(open(props_path, 'rb')); C = json.load(open(cfg_path)); PK = json.load(open(pack_path))
os.makedirs(out, exist_ok=True)
for f in os.listdir(rdir):
    if f not in ('region.pkl', 'region.png'): shutil.copy(os.path.join(rdir, f), os.path.join(out, f))
R = pickle.load(open(os.path.join(rdir, 'region.pkl'), 'rb')); GA, GB, GC = R['GA'], R['GB'], R['GC']
H8, W8 = len(GA), len(GA[0])
BYNAME = {q[k]: q for q in P for k in ('name', 'key') if q.get(k)}
def getp(i): return P[i] if isinstance(i, int) else BYNAME[i]      # a number, a cut's name, or a scanned prop's "L:x:y"

def mask_poly(pts):
    m = Image.new('L', (W8, H8), 0); ImageDraw.Draw(m).polygon([(x / 8, y / 8) for x, y in pts], fill=1); return np.array(m) > 0
walk = mask_poly(C['walk']) if 'walk' in C else np.ones((H8, W8), bool)   # no "walk": all open ground (the Dimholt)
inblock = np.zeros((H8, W8), bool)
for b in R['blocks']: inblock[b['y'] * 4:(b['y'] + b['h']) * 4, b['x'] * 4:(b['x'] + b['w']) * 4] = True
clear = np.zeros((H8, W8), bool)
for tr in C.get('trails', []):
    m = Image.new('L', (W8, H8), 0); d = ImageDraw.Draw(m)
    pts = [(x / 8, y / 8) for x, y in tr['pts']]; r = tr['w'] / 16
    d.line(pts, fill=1, width=int(tr['w'] / 8))
    for x, y in pts: d.ellipse([x - r, y - r, x + r, y + r], fill=1)
    clear |= np.array(m) > 0
for x, y, r in C.get('glades', []) + C.get('keep_clear', []):
    yy, xx = np.ogrid[:H8, :W8]; clear |= (yy - y / 8) ** 2 + (xx - x / 8) ** 2 <= (r / 8) ** 2
walk |= clear                                    # trails run on through the deep wood
deep = ~walk & ~inblock
# water and shores the ground step laid past a block's edge (a river running on into a pool): no tree stands on them
# or right beside them, so a pool keeps its whole shore
_land0 = np.kron(np.asarray(R['land'], bool), np.ones((4, 4), bool))[:H8, :W8]     # the region's land (water included)
wet = ndimage.binary_dilation(np.array([[(c & 7) != 0 for c in r] for r in GC]) & _land0 & ~inblock, iterations=C.get('wet_gap', 2))
takenA = np.zeros((H8, W8), bool); takenB = np.zeros((H8, W8), bool)    # a real lower tile / an upper tile placed
ZM = PK.get('margin', 8); LIM = (PK.get('forest_max_a', PK.get('max_a', 944)) - 1, 512); zsets = []   # forest_max_a (Pelennor): leave the pack's slot colouring room when props span many zones
for a_, b_ in PK['zones']:
    rows = range(max(0, (a_ - ZM) * 4), min(H8, (b_ + ZM) * 4))
    zsets.append((a_ - ZM, b_ + ZM, {GA[y][x][0] for y in rows for x in range(W8)}, {GB[y][x][0] for y in rows for x in range(W8)}))
_gc = collections.Counter(GA[y][x][0] for y in range(H8) for x in range(W8) if GB[y][x][0] == 0 and (GC[y][x] & 7) == 0)
GROUND = {t for t, k in _gc.items() if k >= 6}           # plain ground tiles (grass, the groves' earth)
def real(p, y, x):
    """the tree's own lower tile here: not see-through, and not plain ground under its crown (that takes the region's)"""
    a = p['A'][y][x]
    return a is not None and not (p.get('tmask') and p['tmask'][y][x]) and not (p['B'][y][x][0] and a[0] in GROUND)
MASKS = {}
def masks(i, p):
    if i not in MASKS:
        h, w = len(p['A']), len(p['A'][0])
        MASKS[i] = (np.array([[real(p, y, x) for x in range(w)] for y in range(h)]),
                    np.array([[p['B'][y][x][0] != 0 for x in range(w)] for y in range(h)]),
                    np.array([[not (p['A'][y][x] is None and p['B'][y][x][0] == 0) for x in range(w)] for y in range(h)]))
    return MASKS[i]
def tiles(p):
    ta = {p['A'][y][x][0] for y, x in spots(p) if real(p, y, x)}
    return ta, {t[0] for r in p['B'] for t in r if t[0]}
def zones_at(y0, h):
    c0, c1 = y0 // 4, (y0 + h - 1) // 4
    return [z for z, (lo, hi, _, _) in enumerate(zsets) if c0 < hi and c1 >= lo]
def free(p, y0):
    """every zone the tree shows in can load its tiles: already there, or room left in that zone's budget"""
    ta, tb = tiles(p)
    return all(len(za | ta) <= LIM[0] and len(zb | tb) <= LIM[1] for z in zones_at(y0, len(p['A'])) for _, _, za, zb in [zsets[z]])
def plain(y, x):
    return (0 <= y < H8 and 0 <= x < W8 and walk[y, x] and not clear[y, x] and not inblock[y, x] and not takenA[y, x] and not takenB[y, x]
            and GB[y][x][0] == 0 and (GC[y][x] & 7) == 0 and GA[y][x][0] != 0)
def spots(p):
    return [(y, x) for y in range(len(p['A'])) for x in range(len(p['A'][0])) if not (p['A'][y][x] is None and p['B'][y][x][0] == 0)]
log = []
def stamp(i, p, y0, x0):
    ta, tb = tiles(p)
    for z in zones_at(y0, len(p['A'])): zsets[z][2].update(ta); zsets[z][3].update(tb)
    for y, x in spots(p):
        r = real(p, y, x)
        if r: GA[y0 + y][x0 + x] = p['A'][y][x]; takenA[y0 + y, x0 + x] = True
        if p['B'][y][x][0]: GB[y0 + y][x0 + x] = p['B'][y][x]; takenB[y0 + y, x0 + x] = True
        if p['C'][y][x] is not None and (r or p['B'][y][x][0]): GC[y0 + y][x0 + x] = p['C'][y][x]
    log.append([i, x0 * 8, y0 * 8])
def ids_for(kind, y0, default=None, h=16):
    """the trees for every zone the spot shows in (a band whose level has its own trees lists them in "per_zone")"""
    out = []
    for z in zones_at(max(0, y0), h): out += C.get('per_zone', {}).get(str(z), {}).get(kind, default if default is not None else C[kind]['ids'])
    return out

# named places first (Fangorn's lore places, 2026-12-04): "place": [[piece, x, y, "note"], ...] stamps a piece (a cut
# or a scanned prop) whole at region px (its top-left), and no tree stands on it or within "place_gap" spots of it.
# "rings": [{"at": [x, y], "r": px, "step": px, "ids": [...], "seed": n, "arc": [deg, deg] (0 = east, 90 = south;
# default the whole circle)}] stands trees round a glade, foot on the circle (Derndingle's hedge of trees round the Entmoot's bowl); the glade itself goes in "glades".
# "regrass": [[x0, y0, x1, y1, dx], ...] region px: spots of a level's cut piece at its block edge (a tent cut in half)
# take the ground of the spots dx px east (or west, dx < 0): plain, walkable (Dimholt 2026-12-07)
for x0, y0, x1, y1, dx in C.get('regrass', []):
    for y in range(y0 // 8, y1 // 8):
        for x in range(x0 // 8, x1 // 8):
            sx = x + dx // 8; GA[y][x] = GA[y][sx]; GB[y][x] = GB[y][sx]; GC[y][x] = GC[y][sx]
levelblock = inblock.copy()
placed = np.zeros((H8, W8), bool)
for i, x, y, *_ in C.get('place', []):
    p = getp(i); y0, x0 = int(y) // 8, int(x) // 8
    stamp(i, p, y0, x0)
    for yy, xx in spots(p): placed[y0 + yy, x0 + xx] = True
    print('placed', i, x, y, _[0] if _ else '')
placed = ndimage.binary_dilation(placed, iterations=C.get('place_gap', 2)) if placed.any() else placed
inblock |= placed
for rg in C.get('rings', []):
    rnd = random.Random(rg.get('seed', 7)); cx, cy = rg['at']; r = rg['r']; a_lo, a_hi = [np.radians(v) for v in rg.get('arc', [0, 360])]; n_ = max(3, int((a_hi - a_lo) * r / rg['step'])); k = 0
    a0 = a_lo if 'arc' in rg else rnd.random() * 2 * np.pi; miss = collections.Counter()
    for j in range(n_):
        a = a0 + (a_hi - a_lo) * (j + 0.5 * ('arc' in rg)) / n_ + rnd.uniform(-0.12, 0.12); rr = r + rnd.uniform(-0.08, 0.08) * r
        i = rnd.choice(rg['ids']); p = getp(i); h, w = len(p['A']), len(p['A'][0])
        fx, fy = cx + rr * np.cos(a), cy + rr * np.sin(a)          # the foot (bottom middle) on the circle
        x0, y0 = int(fx / 8) - w // 2, int(fy / 8) - h + 2
        if y0 < 0 or x0 < 0 or y0 + h > H8 or x0 + w > W8: continue
        mA, mB, mS = masks(i, p); sb = (slice(y0, y0 + h), slice(x0, x0 + w))
        why = 'place' if (mS & inblock[sb]).any() else 'water' if (mS & wet[sb]).any() else 'tree' if (mB & takenB[sb]).any() or (mA & takenA[sb]).any() else 'tiles' if not free(p, y0) else ''
        if why: miss[why] += 1; continue
        stamp(i, p, y0, x0); k += 1
    print('ring', rg['at'], 'trees', k, 'of', n_, dict(miss))

# the deep wood, packed as the Entwood's own groves are: each tree's crown (upper layer) may stand over the trunk
# (lower layer) of a tree behind it, so it only needs no other upper tile and no other real lower tile in its spots.
# Rows north to south, every spot of a row tried in a shuffled order.
GBn = np.array([[t[0] != 0 for t in r] for r in GB])
land = np.array([[t[0] != 0 for t in r] for r in GA])     # the region's land (past it: nothing, never on screen)
okB = deep & ~clear & ~inblock & ~GBn & land                # where a crown may go
okA = deep & ~clear & ~inblock & land                       # where a trunk may go
base = np.zeros((H8, W8), bool)                              # every foot placed so far
def ellipses(g0, g1, flat):
    out = {}
    for g in range(g0, g1 + 1):
        gy = int(g / flat); ey, ex = np.ogrid[-gy:gy + 1, -g:g + 1]; out[g] = (gy, (ey * flat) ** 2 + ex ** 2 < g * g)
    return out
def pack(passes, okA, okB, label):
    """each pass: {"ids", "gap": [min, max] spots between feet (drawn for each tree, so no grid shows), "flat": how much
    closer they may stand north-south (< 1: further, so no tree hides straight behind another), "kind" (per_zone key),
    "seed"}; rows north to south, every spot of a row tried in a shuffled order"""
    for k, dc in enumerate(passes):
        rnd = random.Random(dc.get('seed', 1 + k)); n = 0
        G0, G1 = dc.get('gap', [10, 16]); ELL = ellipses(G0, G1, dc.get('flat', 1.0)); kind = dc.get('kind', 'deep')
        for y0 in range(-4, H8, dc.get('row', 1)):
            xs = list(range(-4, W8)); rnd.shuffle(xs)
            for x0 in xs:
                pd = dc.get('p', 1.0) * (dc['_dens'][min(max(y0, 0), H8 - 1), min(max(x0, 0), W8 - 1)] if '_dens' in dc else 1)
                if rnd.random() > pd: continue     # "p" < 1: spots tried at random, so no rows show (Dimholt)
                i = rnd.choice(ids_for(kind, y0, dc['ids'])); p = getp(i); h, w = len(p['A']), len(p['A'][0])
                if y0 < 0 or x0 < 0 or y0 + h > H8 or x0 + w > W8: continue
                mA, mB, mS = masks(i, p)
                sb = (slice(y0, y0 + h), slice(x0, x0 + w))
                if (mB & ~(okB[sb] & ~takenB[sb])).any() or (mA & ~(okA[sb] & ~takenA[sb])).any(): continue
                if (mS & (clear[sb] | inblock[sb] | wet[sb])).any(): continue
                fy, fx = y0 + h - 2, x0 + w // 2; g8 = rnd.randint(G0, G1); gy, ell = ELL[g8]
                win = base[max(0, fy - gy):fy + gy + 1, max(0, fx - g8):fx + g8 + 1]
                e = ell[max(0, gy - fy):, max(0, g8 - fx):][:win.shape[0], :win.shape[1]]
                if (win & e).any(): continue
                if not free(p, y0): continue
                stamp(i, p, y0, x0); n += 1; base[fy, fx] = True
        print(label, 'pass', k, kind, n)
# the deep wood: passes in "deep" (the trees, then undergrowth in the gaps)
pack(C['deep'] if isinstance(C['deep'], list) else [C['deep']], okA, okB, 'deep wood')
# the walkable wood: groves of trees on the patches of forest earth (region.py's "patches") inside the walk outline,
# farther apart (a hero passes between the trunks; crowns are walked under, as in the Entwood's own groves)
if C.get('groves'):
    if 'tone_names' not in R:                 # (Minas Tirith) a region of one plain tone: every spot is that tone
        R['tone_names'] = list(C['groves']['tones'][:1]); R['tone_at'] = np.zeros((len(R['GA']) // 4 + 1, len(R['GA'][0]) // 4 + 1), int)
    gc_ = C['groves']; tn = [R['tone_names'].index(t) for t in gc_['tones']]
    on_tone = np.kron(np.isin(R['tone_at'], tn), np.ones((4, 4), bool))[:H8, :W8]
    on_tone = ndimage.binary_erosion(on_tone, iterations=gc_.get('inset', 1))
    gok = walk & ~clear & ~inblock & land & ~wet
    if gc_.get('walkable_only'):
        # (Dimholt 2026-12-07) only plain walkable ground, never rock (mountains) or the tracks' tone
        ok_ = np.array([[GB[y][x][0] == 0 and (GC[y][x] & 7) == 0 for x in range(W8)] for y in range(H8)])
        if 'mountains' in R: ok_ &= ~np.asarray(R['mountains'], bool)[:H8, :W8]
        gok &= ok_
    for k, ps in enumerate(gc_['passes']):
        # a pass may carry its own "tones" and "area" [x0, y0, x1, y1] (region px): a dark grove in one place
        g = gok & on_tone
        if ps.get('tones'):
            t2 = np.kron(np.isin(R['tone_at'], [R['tone_names'].index(t) for t in ps['tones']]), np.ones((4, 4), bool))[:H8, :W8]
            g = gok & ndimage.binary_erosion(t2, iterations=gc_.get('inset', 1))
        if ps.get('area'):
            x0_, y0_, x1_, y1_ = [v // 8 for v in ps['area']]; a_ = np.zeros((H8, W8), bool); a_[y0_:y1_, x0_:x1_] = True; g = g & a_
        ps = dict(ps, seed=ps.get('seed', 1 + k))
        if ps.get('open') is not None:
            # (the Westfold 2026-12-17) clumps and strays, not an even spread: "p" is scaled by a density map: "open" on the
            # open grass, + "foot": {"px", "boost"} near rock (the mountains' feet, falling off over px), + "clumps":
            # {"n", "r": [min, max] px, "boost", "seed"} soft discs at random allowed spots
            rock = np.asarray(R['mountains'], bool)[:H8, :W8] if 'mountains' in R else ~walk
            D = np.full((H8, W8), float(ps['open']))
            if ps.get('foot'):
                dist = ndimage.distance_transform_edt(~rock)
                D += ps['foot']['boost'] * np.exp(-dist / (ps['foot']['px'] / 8))
            if ps.get('water') and 'water8' in R:   # (the Wold) and near open water: reeds and rushes along the river
                wt = np.asarray(R['water8'], bool)[:H8, :W8]
                if wt.any(): D += ps['water']['boost'] * np.exp(-ndimage.distance_transform_edt(~wt) / (ps['water']['px'] / 8))
            if ps.get('farms'):    # (the Eastfold) soft discs at set places (region px): haystacks and hedges round farmsteads
                fm = ps['farms']; yy_, xx_ = np.mgrid[0:H8, 0:W8]
                for fx, fy in fm['at']:
                    D += fm['boost'] * np.exp(-((xx_ - fx / 8) ** 2 + (yy_ - fy / 8) ** 2) / (2 * (fm['r'] / 8) ** 2))
            if ps.get('clumps'):
                cl = ps['clumps']; cr = random.Random(cl.get('seed', 7)); ys_, xs_ = np.nonzero(g); Cm = np.zeros((H8, W8))
                yy_, xx_ = np.ogrid[:H8, :W8]
                for _ in range(cl['n'] if len(ys_) else 0):
                    j = cr.randrange(len(ys_)); rr = cr.uniform(*cl['r']) / 8
                    Cm = np.maximum(Cm, np.exp(-((yy_ - ys_[j]) ** 2 + (xx_ - xs_[j]) ** 2) / (rr * rr)))
                D += cl['boost'] * Cm
            ps['_dens'] = D
        pack([ps], g, g & ~GBn, 'groves %d' % k)
# the deep wood is a wall: every spot there is blocked
nb = 0
for y, x in zip(*np.nonzero(deep & ~clear)):
    if (GC[y][x] & 7) == 0: nb += 1
    GC[y][x] = 1
print('deep wood spots blocked', nb)
# the new ground is all low ground, as the levels' own edges are (bit 3 = raised: the levels' plateaus and bridges)
if not C.get('keep_heights'):
    for y, x in zip(*np.nonzero(~levelblock)): GC[y][x] &= 7
print('zone tiles A', [len(z[2]) for z in zsets], 'B', [len(z[3]) for z in zsets])
R['walk'] = walk & ~deep | clear
pickle.dump(R, open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump(dict(placed=log), open(os.path.join(out, 'forest.json'), 'w'))
