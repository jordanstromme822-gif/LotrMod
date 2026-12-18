"""Mountains around a region (Isengard's valley walls), grown from the game's own mountain ridges.

python3 tools/region/mountains.py ROM REGION_DIR CONFIG.json OUT_DIR

The game's mountain levels (6, 8, 9, 10, 12, 13: one tileset) build their ridges from dense rock spires (palette 3) on
cobbles (palette 4). This tool grows new ridges along the region's outline from those tiles, one 8 px spot at a time in
reading order: each spot takes a tile whose neighbours in the source (left, above, and a few more) match what is
already placed, and whose distance to open ground below / right / left / above in the source is close to the spot's distance
to the region's land. So the ridges' feet land on the valley floor, their ends turn where the land turns, and no piece
is a stamped copy (every spot is chosen anew). Thin ground lines every 'terrace' spots inside the band make the rock
read as ridges stacked up the mountain side; farther ridges are a little darker.

The ridges are another tileset, so they are drawn by the page over the game's picture (tools/region/mountain-layer.js),
behind the heroes: every mountain spot in the map gets one 'key' tile (all pixels palette 8 colour 1, a colour no
region tile uses) and is blocked, and the page draws the mountain only where the picture shows the key colour. Sprites
cover the key, so heroes, enemies and effects stay in front of the rock.

Roads keep a pass: where a road meets the land's edge, plain ground runs on straight through the mountains (blocked
for now, past the old edge).

CONFIG: levels, rock_pal, ground_pal (source), band_out (spots past the land edge), border (spots along the map's border that are always mountains), band_in (spots of land edge
covered, hides the old edge lip), terrace [period, first] (spots), shade [start, length, max] (spots, darkening),
road_gap (spots kept clear around roads), block_gap, block_void (the blocks' open spots take mountains), open [[x0, y0, x1, y1] px rects with no mountains], recolour
{palette index: [r, g, b]} for the source rock palette, seed, key [palette row, index].

OUT_DIR: region.pkl (the map with key tiles), region.png (preview with the mountains drawn), mountains.bin (zlib:
'MTN1', W8, H8, then rock u16[H8*W8], ground u16[H8*W8] (0xFFFF: drop, 0xFFFE: water), shade u8[H8*W8]), mountains.json (rock atlas size, ground
tiles' palette rows, key colour), mountains-rock.png (RGBA, 8x8 rock tiles in rows of 64, tile 0 = none),
mountains-ground.png (palette index 0-15 per pixel, same layout).
"""
import json, os, pickle, random, struct, sys, zlib, collections
import numpy as np
from scipy import ndimage
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load
from build import pix

rom, rdir, cfg_path, out = sys.argv[1:5]
CFG = json.load(open(cfg_path))
os.makedirs(out, exist_ok=True)
R = pickle.load(open(os.path.join(rdir, 'region.pkl'), 'rb'))
GA, GB, GC = R['GA'], R['GB'], R['GC']
H8, W8 = len(GA), len(GA[0])
rnd = random.Random(CFG.get('seed', 5))

# ---- source: the mountain levels' ridges ---------------------------------------------------------------------------
LS = CFG.get('levels', [6, 8, 9, 10, 12, 13]); RP, GP = CFG.get('rock_pal', 3), CFG.get('ground_pal', 4)
RPS = set(RP) if isinstance(RP, list) else {RP}   # (Paths of the Dead 2026-12-12) rock_pal may list rows: the caves' roof (13) and its pillar walls (14)
RP = sorted(RPS)[0]   # the row 'recolour' changes
_, _, srgb, sgrids, spixels = load(rom, LS)
def g8(L, k):
    g = sgrids[L]; return [[g[y // 4][x // 4][k][(y % 4) * 4 + x % 4] for x in range(len(g[0]) * 4)] for y in range(len(g) * 4)]
GID = ('G', 0)
def sym(a, b):
    pa, pb = a[1] >> 12, b[1] >> 12
    if not (a[0] and (pa in RPS or pa == GP)): return None     # stairs, statues, webs, void: not used
    if b[0] and not (pb in RPS or pb == GP): return None
    return (a if pa in RPS else 'G', b if (b[0] and pb in RPS) else 0)
ids = {GID: 0}; syms = [GID]
def sid(s):
    if s is None: return -1
    if s not in ids: ids[s] = len(syms); syms.append(s)
    return ids[s]
S = [np.array([[sid(sym(a, b)) for a, b in zip(ra, rb)] for ra, rb in zip(g8(L, 0), g8(L, 1))]) for L in LS]
groundA = np.array([s[0] == 'G' for s in syms])
CAP = 16
def dists(g, ground):
    """spots to the nearest ground below, right, left and above (capped), per spot"""
    h, w = g.shape; dd = np.full((h, w), CAP); dr = np.full((h, w), CAP); dl = np.full((h, w), CAP); du = np.full((h, w), CAP)
    for x in range(w):
        run = CAP
        for y in range(h - 1, -1, -1): run = 0 if ground[y, x] else min(CAP, run + 1); dd[y, x] = run
        run = CAP
        for y in range(h): run = 0 if ground[y, x] else min(CAP, run + 1); du[y, x] = run
    for y in range(h):
        run = CAP
        for x in range(w - 1, -1, -1): run = 0 if ground[y, x] else min(CAP, run + 1); dr[y, x] = run
        run = CAP
        for x in range(w): run = 0 if ground[y, x] else min(CAP, run + 1); dl[y, x] = run
    return dd, dr, dl, du
SD = [dists(g, g == 0) for g in S]
idx = collections.defaultdict(list); allpos = []
for gi, g in enumerate(S):
    h, w = g.shape
    for y in range(1, h):
        for x in range(1, w - 1):
            if g[y, x] < 0 or g[y - 1, x] < 0 or g[y, x - 1] < 0: continue
            idx[(g[y - 1, x], g[y, x - 1])].append((gi, y, x)); allpos.append((gi, y, x))
idxU = collections.defaultdict(list); idxL = collections.defaultdict(list)
for (u, l), v in idx.items(): idxU[u] += v; idxL[l] += v
print('source symbols', len(syms), 'contexts', len(idx))

# ---- where: the band along the land's outline ---------------------------------------------------------------------
void = np.array([[a[0] == 0 for a in row] for row in GA])
if CFG.get('void_b'):           # (Minas Tirith) a spot is void only when its upper layer is empty too: the city's roofs and towers are
    void &= np.array([[b_[0] == 0 for b_ in row] for row in GB])   # drawn in layer B over empty layer A spots
blank0 = void.copy()
if R.get('water8') is not None:               # (Edoras' rivers, 2026-12-05) water is not the void past the map's edge: no
    if CFG.get('bank_holes'):                 # (Dunharrow) single void spots the river's 8 px banks left beside the water: each
        lab_, n_ = ndimage.label(void & ~R['water8'])   # seeded a lump of rock on the bank; they are the river's water too
        outer_ = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]]).tolist()))
        sz_ = ndimage.sum(void & ~R['water8'], lab_, range(1, n_ + 1)); wnear = ndimage.binary_dilation(R['water8'], iterations=2)
        small = np.isin(lab_, [i + 1 for i, v in enumerate(sz_) if v <= CFG['bank_holes'] and i + 1 not in outer_]) & wnear
        R['water8'] = R['water8'] | small; print('bank holes made river', int(small.sum()))
    if CFG.get('void_near_river'):            # (Pelargir 2026-12-13) N: void spots within N spots of the river (the strip the river's
        _vn = void & ~R['water8'] & ndimage.binary_dilation(R['water8'], iterations=CFG['void_near_river'])   # 8 px redraw left between its
        R['water8'] = R['water8'] | _vn; print('void by the river made river', int(_vn.sum()))   # water and the new ground) are the river too, not a rock wall
    void &= ~R['water8']                      # mountains or drop there; the game's water layer shows through it
land = ~void
excl = np.zeros_like(void)
road = R.get('road')
# passes: where a road meets the edge, a corridor of plain ground runs on through the mountains (straight on from the
# road's last stretch), road_gap spots either side; blocked past the old land edge until the road is built on
passes = np.zeros_like(void)
if road is not None:
    rg = CFG.get('road_gap', 5)
    if CFG.get('road_wobble'):   # (Mount Doom 2026-12-12) the rock's edge beside a road wobbles (up to road_wobble spots more), not a ruler's line
        _nzr = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 6).standard_normal(void.shape), 7)
        excl |= ndimage.distance_transform_edt(~road) <= rg + np.clip(_nzr / _nzr.std() * CFG['road_wobble'] * 0.5 + CFG['road_wobble'] * 0.5, 0, None)
    else: excl |= ndimage.binary_dilation(road, iterations=rg)
    meet = ndimage.binary_dilation(void, iterations=2) & road
    lab, n = ndimage.label(ndimage.binary_dilation(meet, iterations=4))
    yy0, xx0 = np.mgrid[0:void.shape[0], 0:void.shape[1]]
    for i in range(1, n + 1):
        ey, ex = [v.mean() for v in np.nonzero((lab == i) & meet)]
        near = road & ((yy0 - ey) ** 2 + (xx0 - ex) ** 2 < 30 ** 2)
        ny, nx = [v.mean() for v in np.nonzero(near)]
        dy, dx = ey - ny, ex - nx; L = max(1e-6, (dy * dy + dx * dx) ** 0.5); dy, dx = dy / L, dx / L
        t = (yy0 - ey) * dy + (xx0 - ex) * dx; o = np.abs((yy0 - ey) * dx - (xx0 - ex) * dy)
        passes |= (t > -2) & (t < CFG.get('band_out', 64) + 4) & (o <= rg + 1)
        print('pass at px', int(ex * 8), int(ey * 8), 'heading', round(dx, 2), round(dy, 2))
    excl |= passes
if CFG.get('clear_tones') and R.get('tone_at') is not None:   # (Dunharrow) tracks laid as a tone, not a road: kept clear of rock
    tc = np.isin(R['tone_at'], [R['tone_names'].index(t) for t in CFG['clear_tones']])
    tc8 = np.kron(tc, np.ones((4, 4), bool))[:void.shape[0], :void.shape[1]]
    trackgap = ndimage.binary_dilation(tc8, iterations=CFG.get('road_gap', 5))
    for b in R['blocks']:                     # a block's own void (the Plateau's crag) still takes rock where a track ends by it
        trackgap[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4] &= ~void[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4]
    excl |= trackgap
else: trackgap = np.zeros_like(void)
for b in R['blocks']:
    m = CFG.get('block_gap', 2)
    ys_, xs_ = slice(max(0, b['y'] * 4 - m), b['y'] * 4 + b['h'] * 4 + m), slice(max(0, b['x'] * 4 - m), b['x'] * 4 + b['w'] * 4 + m)
    bv = CFG.get('block_void')   # a list of block names (Dunharrow): only those blocks (the Hills' river is see-through water, not sky)
    if bv and (not isinstance(bv, list) or b.get('name') in bv):   # the block's own open spots take mountains too (the Hornburg's sky above the Deep, Helm's Deep 2026-12-04)
        bm = np.zeros_like(void); bm[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4] = True
        excl |= bm & ~void
    else: excl[ys_, xs_] = True
_excl0 = excl.copy()
for x0, y0, x1, y1 in CFG.get('open', []):
    if CFG.get('open_wobble'):   # its sides wavy (noise, up to open_wobble spots), not a ruler's line (Helm's Deep's Fords pass)
        r_ = np.zeros_like(void); r_[max(0, y0 // 8):max(0, y1 // 8), max(0, x0 // 8):max(0, x1 // 8)] = True
        sd_ = ndimage.distance_transform_edt(r_) - ndimage.distance_transform_edt(~r_)
        nzo = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 4).standard_normal(void.shape), 4)
        excl |= sd_ + nzo / nzo.std() * CFG['open_wobble'] > 0
    else: excl[max(0, y0 // 8):max(0, y1 // 8), max(0, x0 // 8):max(0, x1 // 8)] = True
if CFG.get('open_land_only'):   # (White Mountains 2026-12-12) an 'open' rect keeps rock off the land only: its void spots (a pocket's
    excl = _excl0 | (excl & ~void)   # wavy side inside the rect) still take rock, so no backdrop shows through
if CFG.get('open_keeps_block_void'):   # (White Mountains 2026-12-12) an 'open' rect that runs into a block_void level (so its wavy side
    bv = CFG.get('block_void')         # never walls the opening off) still lets that level's own see-through spots take rock: no backdrop
    for b in R['blocks']:
        if bv and (not isinstance(bv, list) or b.get('name') in bv):
            sl = (slice(b['y'] * 4, b['y'] * 4 + b['h'] * 4), slice(b['x'] * 4, b['x'] * 4 + b['w'] * 4))
            excl[sl] &= ~void[sl]
d_land = ndimage.distance_transform_edt(void)          # void spots: distance to land
_vseed = void
if CFG.get('quiet_block_void'):   # (Anduin 2026-12-11) a level's own see-through spots (the Camp's channel water, a cut trunk) seed
    _inb = np.zeros_like(void)    # no rock on the grass past its edge: only void outside the levels counts for the land's rock band
    for b in R['blocks']: _inb[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4] = True
    _vseed = void & ~_inb
d_void = ndimage.distance_transform_edt(~_vseed)       # land spots: distance to void
# where the land runs close to the map's border there is no room past its edge: the mountains take the land there
yb, xb = np.mgrid[0:H8, 0:W8]
d_border = np.minimum(np.minimum(yb, H8 - 1 - yb), np.minimum(xb, W8 - 1 - xb)).astype(np.float64)
nz = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5)).standard_normal((H8, W8)), 10)
# the land's own edge wobbles too (long straight stretches of rock read as a ruler line): up to edge_wobble spots more
# ('edge_shift' spots added before the clip at 0 (Dunharrow): the wobble is seldom clipped, so the edge rarely runs on the outline)
nz2 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 1).standard_normal((H8, W8)), 6)
d_border += nz / nz.std() * CFG.get('border_wobble', 5)      # a wavy line, not a ruler's
M = ((void & (d_land <= CFG.get('band_out', 64))) | (land & (d_void <= CFG.get('band_in', 2) + np.clip(nz2 / nz2.std() * CFG.get('edge_wobble', 4) + CFG.get('edge_shift', 0), 0, None))) | (d_border < CFG.get('border', 40))) & ~excl
_bitw = np.zeros_like(void)
for bn, (b0, b1) in CFG.get('bite', {}).items():   # (Dunharrow's Plateau, 2026-12-06) {block name or level: [min, max] spots}: where the land's
    # edge is that block's own edge, the rock bites into the block's outer spots (a wobbly min-max), so the level's cliffs that its
    # map edge cut run on into the mountain side instead of stopping in a straight line
    for b in R['blocks']:
        if str(b.get('level')) != str(bn) and b.get('name') != bn: continue
        bm = np.zeros_like(void); bm[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4] = True
        nzb = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 9).standard_normal((H8, W8)), 3); nzb /= nzb.std()
        bite = bm & land & (d_void <= b0 + (b1 - b0) * np.clip(0.5 + 0.35 * nzb, 0, 1))
        if CFG.get('bite_no_walk'):   # (Paths of the Dead 2026-12-12) the rock bites only the level's walls and mist: its paths that run
            bite &= np.array([[bool(GC[y][x] & 7) for x in range(W8)] for y in range(H8)])   # along its edge (the Grey Vapors' sides) stay walkable
        if road is not None: bite &= ~ndimage.binary_dilation(road, iterations=CFG.get('road_gap', 5))
        bite &= ~trackgap
        if CFG.get('bite_blue'):   # (Morgul 2026-12-12) only the level's own water tiles (bluish spots): its pools and the Morgulduin,
            if '_brgb' not in globals():   # cut by the map's edge, end in the rock with a wobbly shore, its paths and cliffs stay as they are
                _, _, _brgb, _, _bpx = load(rom, CFG.get('region_levels', [50, 51, 55]))
            for y, x in zip(*np.nonzero(bite)):
                a_ = GA[y][x]
                if not (isinstance(a_[0], int) and a_[0]): bite[y, x] = False; continue
                p_ = pix(_bpx[a_[0]]).reshape(-1); c_ = _brgb[(a_[1] >> 12) * 16 + p_].reshape(-1, 3)[p_ != 0]   # see-through pixels left out
                c_ = c_.mean(0) if len(c_) else (0, 0, 0)
                if not ((c_[2] > c_[0] + 30 and c_[2] > 70) or (p_ == 0).sum() >= 16): bite[y, x] = False   # (the Morgul water is dithered: half see-through)
            for x0, y0, x1, y1 in CFG.get('open', []): bite[max(0, y0 // 8):max(0, y1 // 8), max(0, x0 // 8):max(0, x1 // 8)] = False
        if CFG.get('bite_keeps_open') and not CFG.get('bite_blue'):   # (Mount Doom 2026-12-12) no bite in the 'open' rects either: the story doors' ways stay walkable
            # ('bite_keep', Paths of the Dead: only these rects, the story doors' ways; the openings' floor is far from the void)
            for x0, y0, x1, y1 in CFG.get('bite_keep', CFG.get('open', [])):bite[max(0, y0 // 8):max(0, y1 // 8), max(0, x0 // 8):max(0, x1 // 8)] = False
        M |= bite; print('bite', bn, int(bite.sum()), 'spots')
        if CFG.get('bite_blue'): _bitw |= bite   # the water under it is not kept: the rock's gaps show the stony ground
if CFG.get('seam_rock'):        # (Paths of the Dead 2026-12-12) [min, max] spots: where the region's floor runs beside a level's own
    s0_, s1_ = CFG['seam_rock']  # rock at its edge (a cave wall the map's edge cut), the rock goes on over the floor (wobbly), so the wall
    inb_ = np.zeros_like(M); post = np.zeros_like(M); walk_ = np.zeros_like(M)   # ends in rock, not a straight cut; the floor in front of
    blk_ = np.array([[bool(GC[y][x] & 7) for x in range(W8)] for y in range(H8)])  # the level's walkable edge spots stays clear
    for b in R['blocks']:
        y0_, x0_, y1_, x1_ = b['y'] * 4, b['x'] * 4, (b['y'] + b['h']) * 4, (b['x'] + b['w']) * 4
        inb_[y0_:y1_, x0_:x1_] = True
        for ys_, xs_, dy_, dx_ in ((slice(y0_, y1_), x0_, 0, -1), (slice(y0_, y1_), x1_ - 1, 0, 1), (y0_, slice(x0_, x1_), -1, 0), (y1_ - 1, slice(x0_, x1_), 1, 0)):
            e_ = np.zeros_like(M); e_[ys_, xs_] = True
            post |= e_ & blk_ & land
            for y, x in zip(*np.nonzero(e_ & ~blk_ & land)):   # a walkable edge spot: the floor straight out from it stays clear
                for k_ in range(1, s1_ + 3):
                    yy, xx = y + dy_ * k_, x + dx_ * k_
                    if 0 <= yy < H8 and 0 <= xx < W8: walk_[yy, xx] = True
    nzs = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 11).standard_normal((H8, W8)), 3); nzs /= nzs.std()
    seam = land & ~inb_ & ~walk_ & (ndimage.distance_transform_edt(~post) <= s0_ + (s1_ - s0_) * np.clip(0.5 + 0.35 * nzs, 0, 1))
    M |= seam; print('seam rock spots', int(seam.sum()))
if CFG.get('keep_level_walk'):  # (Paths of the Dead 2026-12-12) no rock on any spot a level itself walks (the Chasm's way under its
    _kb = np.zeros_like(M)        # dark canopy runs beside the sky the region makes rock)
    for b in R['blocks']: _kb[b['y'] * 4:(b['y'] + b['h']) * 4, b['x'] * 4:(b['x'] + b['w']) * 4] = True
    _kw = _kb & ~np.array([[bool(GC[y][x] & 7) for x in range(W8)] for y in range(H8)])   # (void too: the canopy is drawn on the upper layer only)
    print('level walk spots kept from the rock', int((M & _kw).sum())); M &= ~_kw
if CFG.get('fill_holes'):       # (Dunharrow) small pits of ground left inside the rock (the wobbly sides of an 'open' rect, the edge
    inb_ = np.zeros_like(M)      # wobble meeting itself): rock too, unless a level, a track or water is in them
    for b in R['blocks']: inb_[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4] = True
    keep_ = inb_ | trackgap | (R['water8'] if R.get('water8') is not None else np.zeros_like(M))
    lab_, n_ = ndimage.label(~M); sz_ = ndimage.sum(~M, lab_, range(1, n_ + 1)); kp_ = ndimage.maximum(keep_.astype(np.uint8), lab_, range(1, n_ + 1))
    edge_ = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]])).tolist())
    holes = np.isin(lab_, [i + 1 for i in range(n_) if sz_[i] <= CFG['fill_holes'] and not kp_[i] and i + 1 not in edge_])
    M |= holes; print('holes in the rock filled', int(holes.sum()))
if CFG.get('no_lone_rock'):     # (Dunharrow) a piece of rock standing on the land alone (the edge wobble crept round an 'open'
    lab_, n_ = ndimage.label(M)  # rect's corner) is a lump in the field: every piece must hold some void (it rises from beyond the land)
    has_v = ndimage.maximum(void.astype(np.uint8), lab_, range(1, n_ + 1))
    lone = np.isin(lab_, [i + 1 for i, v in enumerate(has_v) if not v]); M &= ~lone; print('lone rock spots dropped', int(lone.sum()))
if CFG.get('min_piece'):        # crumbs of rock left by the open rects' wavy sides go
    lab_, n_ = ndimage.label(M); sz_ = ndimage.sum(M, lab_, range(1, n_ + 1))
    M &= ~np.isin(lab_, [i + 1 for i, v in enumerate(sz_) if v < CFG['min_piece']])
if CFG.get('rock_pockets'):     # (the Wold 2026-12-18) ground the hero can never reach (a sliver between the rock and a river's far
    # bank, a pocket at the map's edge) is rock too: every walkable piece but the biggest, up to this many 8 px spots
    _wk = np.array([[c is not None and (c & 7) == 0 for c in row] for row in GC])[:M.shape[0], :M.shape[1]] & ~M
    lab_, n_ = ndimage.label(_wk)
    if n_ > 1:
        sz_ = ndimage.sum(_wk, lab_, range(1, n_ + 1)); big_ = int(np.argmax(sz_)) + 1
        pk_ = np.isin(lab_, [i + 1 for i, v in enumerate(sz_) if i + 1 != big_ and v <= CFG['rock_pockets']])
        M |= pk_; print('unreachable pockets made rock', int(pk_.sum()))
if CFG.get('void_rock'):        # (Dimholt) every void spot the rock left (beside a stream's bank, a track's gap) is rock too: an empty
    _w8 = R['water8'] if R.get('water8') is not None else np.zeros_like(M)   # spot shows the backdrop (a black square) mid-map
    _o = np.zeros_like(void)
    for x0, y0, x1, y1 in CFG.get('open', []): _o[max(0, y0 // 8):max(0, y1 // 8), max(0, x0 // 8):max(0, x1 // 8)] = True
    vr = void & ~M & ~_w8 & ~_o; M |= vr; print('void spots made rock', int(vr.sum()))
UNDER = []
if CFG.get('rock_under'):       # (Minas Tirith) a level's edge piece with see-through pixels (the wall's stepped top) beside the rock
    _, _, _urgb, _, _upx = load(rom, CFG.get('region_levels', [50, 51, 55]))   # showed the game's backdrop colour through them: the
    near_ = ndimage.binary_dilation(M, iterations=CFG.get('rock_under_reach', 1), structure=np.ones((3, 3), bool)) & ~M   # (Morgul: 'rock_under_reach' 3, 'rock_under_min' 1)   # piece moves up to layer B and the rock runs
    if CFG.get('rock_under_sky'):   # (Amon Sûl 2026-12-13) every layer-B piece over an empty layer-A spot (void_b keeps them) whose own
        near_ |= ~M & np.array([[a[0] == 0 and b[0] != 0 for a, b in zip(ra, rb)] for ra, rb in zip(GA, GB)])   # see-through pixels show the sky: the ring's arches inside, far from the rock's edge, get rock under them too
    for y, x in zip(*np.nonzero(near_)):        # on under it (a key tile in layer A, its rock grown with the rest)
        a_, b_ = GA[y][x], GB[y][x]
        if not isinstance(a_[0], int) or not isinstance(b_[0], int): continue
        if a_[0] == 0 and b_[0] != 0:            # a roof or wall top drawn in layer B over an empty spot: rock goes under it as it is
            if (pix(_upx[b_[0]]) == 0).sum() >= CFG.get('rock_under_min', 2): UNDER.append((int(y), int(x), b_, GC[y][x]))
            continue
        if CFG.get('rock_under_sky') and a_[0] != 0 and b_[0] != 0 and (pix(_upx[a_[0]]) == 0).sum() >= CFG.get('rock_under_min', 2) \
                and M[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():   # (Amon Sûl) the ground's sky edge under a pillar: its see-through
            UNDER.append((int(y), int(x), b_, GC[y][x])); continue      # pixels showed the sky; the rock takes layer A, the pillar stays
        if a_[0] == 0 or b_[0] != 0: continue
        if (pix(_upx[a_[0]]) == 0).sum() < CFG.get('rock_under_min', 2): continue
        if (pix(_upx[a_[0]]) == 0).sum() > CFG.get('rock_under_max', 64): continue   # (Morgul) the dithered water: the game's water layer shows through it, not rock
        UNDER.append((int(y), int(x), a_, GC[y][x]))
    for y, x, _a, _c in UNDER: M[y, x] = True
    print('edge pieces with rock under them', len(UNDER))
dM = ndimage.distance_transform_edt(M)                 # how deep into the mountains
per, first = CFG.get('terrace', [12, 7])
yy, xx = np.mgrid[0:H8, 0:W8]
wob = 2.0 * np.sin(xx / 6.1 + yy / 5.3) + 1.5 * np.sin(xx / 3.7 - yy / 4.1)
ter = M & (np.mod(dM + wob, per) < 1.0) & (dM > first) & (dM < CFG.get('terrace_max', 1e9))   # (Dunharrow) tiers only near the valley
if CFG.get('terrace_rows'):     # (White Mountains 2026-12-12) [period, wave, first] spots: snow ledges run across, wavy, the way the
    tp_, ta_, tf_ = CFG['terrace_rows']   # levels' own ridges stack up the slope (not rings round the valley); near it the rings stay
    nzt = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 6).standard_normal((H8, W8)), (tp_ * 1.2, 7))
    off_ = yy + nzt / (nzt.std() or 1) * ta_
    ter = M & (((np.mod(dM + wob, per) < 1.0) & (dM > first) & (dM <= tf_)) | ((np.mod(off_, tp_) < 1.0) & (dM > tf_)))
target = np.where(M & ~ter, 1, 0)
print('mountain spots', int(M.sum()), 'terrace', int(ter.sum()))

# ---- grow -----------------------------------------------------------------------------------------------------------
TD = dists(target, target == 0)
rows = np.where(M.any(1))[0]; y0r, y1r = int(rows.min()), int(rows.max()) + 1
PAD = 6
grid = np.zeros((H8 + PAD + 3, W8 + 4), int)          # padded (G around)
def place(y, x, t):
    Y, X = y + PAD, x + 1
    u, l = grid[Y - 1, X], grid[Y, X - 1]
    cands = idx.get((u, l)) or idxU.get(u) or idxL.get(l) or []
    samp = (cands if len(cands) <= 60 else rnd.sample(cands, 60)) + rnd.sample(allpos, 8)
    tdd, tdr, tdl, tdu = TD[0][y, x], TD[1][y, x], TD[2][y, x], TD[3][y, x]
    best = -1e9; pick = []
    for gi, sy, sx in samp:
        g = S[gi]; s = g[sy, sx]
        hh, ww = g.shape; dd, dr, dl, du = SD[gi]; sc = 0.0
        if s == 0: sc -= 4
        sc -= 1.5 * min(6, abs(int(dd[sy, sx]) - int(tdd))) + 1.5 * min(6, abs(int(dr[sy, sx]) - int(tdr))) + min(6, abs(int(dl[sy, sx]) - int(tdl))) + min(6, abs(int(du[sy, sx]) - int(tdu)))
        for dy, dx in ((-1, -1), (-1, 1), (-2, 0), (0, -2), (-1, 2), (-2, -1), (-2, 1)):
            ys_, xs_ = sy + dy, sx + dx
            if 0 <= ys_ < hh and 0 <= xs_ < ww and g[ys_, xs_] == grid[Y + dy, X + dx]: sc += 1
        if sc > best: best = sc; pick = [s]
        elif sc == best: pick.append(s)
    grid[Y, X] = rnd.choice(pick) if pick else 0
for y in range(max(0, y0r - PAD), y1r):
    xs = np.where(target[y] > 0)[0]
    if not len(xs): continue
    for x in range(max(0, xs.min() - 2), min(W8, xs.max() + 1)):
        if target[y, x]: place(y, x, target[y, x])
        else: grid[y + PAD, x + 1] = 0
if CFG.get('rock_dark') is not None:   # (Paths of the Dead 2026-12-12) the caves' rock row also draws their pale pillar faces and sandy ledge
    def _sl(s_):                      # bits: one alone in the roof reads as a speck. Spots whose tile has more than rock_dark of its pixels
        a_, b_ = syms[s_]; n_ = 0     # light (or none: ground showing) take a dark roof tile from the source instead
        px_ = np.zeros((8, 8), bool); lt = np.zeros((8, 8), bool)
        for tt in (a_, b_):
            if tt in ('G', 0): continue
            p_ = pix(spixels[tt[0]]); pal_ = tt[1] >> 12; m_ = p_ != 0; px_ |= m_   # (flips don't change the count)
            lt[m_] = (srgb[pal_ * 16 + p_][m_] @ np.array([.3, .59, .11])) > 100
        return lt.sum() / 64.0, (~px_).sum() / 64.0
    _lumc = {}
    _dark = [s_ for s_ in range(1, len(syms)) if syms[s_][0] != 'G' and max(_lumc.setdefault(s_, _sl(s_))) <= CFG['rock_dark']]
    _cnt = collections.Counter(int(v) for g_ in S for v in g_.ravel() if v in set(_dark))
    _pool = [s_ for s_, n_ in _cnt.items() for _ in range(min(n_, 50))]
    nrep = 0
    for y, x in zip(*np.nonzero(M)):
        s_ = int(grid[y + PAD, x + 1])
        if s_ not in _lumc: _lumc[s_] = _sl(s_) if s_ else (0.0, 1.0)
        li_, tr_ = _lumc[s_]   # by the floor a see-through edge piece is the roof's rounded rim: kept; deeper in, the floor showing is a speck
        if li_ > CFG['rock_dark'] or (tr_ > CFG['rock_dark'] and min(TD[0][y, x], TD[1][y, x], TD[2][y, x], TD[3][y, x]) >= 2):
            grid[y + PAD, x + 1] = rnd.choice(_pool); nrep += 1
    print('light rock spots made dark', nrep)
rock = grid[PAD:PAD + H8, 1:1 + W8] * M
print('rock spots', int((rock > 0).sum()))

# ---- ground under the mountains: whole cells copied from plain open land ---------------------------------------------
H, W = H8 // 4, W8 // 4
plain = []
for cy in range(H):
    for cx in range(W):
        ok = True
        for k in range(16):
            y, x = cy * 4 + k // 4, cx * 4 + k % 4
            if void[y, x] or excl[y, x] or M[y, x] or GB[y][x][0] or (GC[y][x] & 7) or (road is not None and road[y, x]): ok = False; break
        if ok: plain.append((cy, cx))
print('plain cells', len(plain))
under = {}
cellpick = {}
opn = np.zeros_like(void)
for x0, y0, x1, y1 in CFG.get('open', []): opn[max(0, y0 // 8):max(0, y1 // 8), max(0, x0 // 8):max(0, x1 // 8)] = True
if road is not None: passes |= void & ndimage.binary_dilation(road, iterations=CFG.get('road_gap', 5)) & ~opn
for y, x in zip(*np.nonzero(passes & void)):          # the passes' ground: real map tiles, blocked
    c = (y // 4, x // 4)
    if c not in cellpick: cellpick[c] = plain[rnd.randrange(len(plain))]
    sy, sx = cellpick[c]; GA[y][x] = GA[sy * 4 + y % 4][sx * 4 + x % 4]; GB[y][x] = (0, 0); GC[y][x] = 1
plain_u = plain                               # 'under_tone' [names]: the ground in the rock's gaps comes from those tones
if CFG.get('under_tone') and R.get('tone_at') is not None:   # only (Edoras: bare earth; straw grass there read as holes)
    plain_u = [c for c in plain if R['tone_names'][R['tone_at'][c]] in CFG['under_tone']] or plain
    print('under-rock cells from', CFG['under_tone'], len(plain_u))
if CFG.get('under_dark'):                     # (Dimholt) only the darkest share of those cells (and for rock over land too): the gaps read as shadow,
    _, _, drgb, _, dpx = load(rom, CFG.get('region_levels', [50, 51, 55]))   # not as bright grass specks
    def _lum(c):
        cy, cx = c; return float(np.mean([drgb[(GA[cy * 4 + k // 4][cx * 4 + k % 4][1] >> 12) * 16 + pix(dpx[GA[cy * 4 + k // 4][cx * 4 + k % 4][0]])].mean() for k in range(16)]))
    plain_u = sorted(plain_u, key=_lum)[:max(1, int(len(plain_u) * CFG['under_dark']))]
    print('under-rock cells, darkest', len(plain_u))
deepM = ndimage.distance_transform_edt(M) > 1 if plain_u is not plain else np.zeros_like(M)   # land deep under the rock too
for y, x in zip(*np.nonzero(M)):
    if land[y, x] and not deepM[y, x] and not CFG.get('under_dark') and not _bitw[y, x] and (not CFG.get('under_own_banks') or (isinstance(GA[y][x][0], int) and GA[y][x][1] >> 12 in CFG['under_own_banks'])):
        under[(y, x)] = GA[y][x]; continue   # ('under_own_banks', Morgul: only the stony ground's own row; a bridge plank under the rock showed orange)
    c = (y // 4, x // 4)
    if c not in cellpick: cellpick[c] = plain_u[rnd.randrange(len(plain_u))]
    sy, sx = cellpick[c]; under[(y, x)] = GA[sy * 4 + y % 4][sx * 4 + x % 4]

# ---- layer data ----------------------------------------------------------------------------------------------------
RC = {int(k): v for k, v in CFG.get('recolour', {}).items()}
rgb = srgb.copy()
for i, c in RC.items(): rgb[RP * 16 + i] = c
def stile(t):
    p = pix(spixels[t[0]])
    if t[1] & 0x400: p = p[:, ::-1]
    if t[1] & 0x800: p = p[::-1]
    return p, t[1] >> 12
rock_ids = {0: 0}; rock_tiles = [np.zeros((8, 8, 4), np.uint8)]
for s in np.unique(rock):
    if s == 0: continue
    a, b = syms[s]; t = np.zeros((8, 8, 4), np.uint8)
    for tt in (a, b):
        if tt in ('G', 0): continue
        p, pal = stile(tt); m = p != 0
        t[m, :3] = rgb[pal * 16 + p][m]; t[m, 3] = 255
    rock_ids[int(s)] = len(rock_tiles); rock_tiles.append(t)
_, _, rrgb, _, rpixels = load(rom, CFG.get('region_levels', [50, 51, 55]))
ground_ids = {None: 0}; ground_tiles = [np.zeros((8, 8), np.uint8)]; ground_rows = [0]
def gtile(t):
    if t not in ground_ids:
        p = pix(rpixels[t[0]])
        if t[1] & 0x400: p = p[:, ::-1]
        if t[1] & 0x800: p = p[::-1]
        ground_ids[t] = len(ground_tiles); ground_tiles.append(p.astype(np.uint8)); ground_rows.append(t[1] >> 12)
    return ground_ids[t]
s0, s1, smax = CFG.get('shade', [8, 40, 0.35])
RK = np.zeros((H8, W8), np.uint16); GR = np.zeros((H8, W8), np.uint16); SH = np.zeros((H8, W8), np.uint8)
_dF = dM
if CFG.get('rock_fill_floor'):   # (Paths of the Dead 2026-12-12) depth counted from the region's own floor only: by a level's edge (its walls,
    _ib = np.zeros_like(M)       # its mist) the rock's gaps take the fill colour too, not the sandy floor
    for b in R['blocks']: _ib[b['y'] * 4:(b['y'] + b['h']) * 4, b['x'] * 4:(b['x'] + b['w']) * 4] = True
    _dF = ndimage.distance_transform_edt(~(~M & ~_ib & ~void))
fillc = CFG.get('rock_fill')   # (Mindolluin) [r, g, b, depth]: rock more than depth spots from its edge has its gaps filled with that
fill_ids = {}                 # colour (the stone's shadow), so the ground under it (golden earth there) shows only at the rock's edge
def fill_id(i):
    if i not in fill_ids:
        t = rock_tiles[i].copy(); m = t[..., 3] == 0; t[m, :3] = fillc[:3]; t[m, 3] = 255
        fill_ids[i] = len(rock_tiles); rock_tiles.append(t)
    return fill_ids[i]
for y, x in zip(*np.nonzero(M)):
    RK[y, x] = rock_ids[int(rock[y, x])]; GR[y, x] = gtile(under[(y, x)])
    if fillc and _dF[y, x] > fillc[3] and RK[y, x]: RK[y, x] = fill_id(int(RK[y, x]))
    SH[y, x] = int(round(15 * min(1.0, max(0.0, (dM[y, x] - s0) / s1))))
if CFG.get('rock_solid'):   # (Moria 2026-12-12) [r, g, b]: the rock is one flat colour, as the halls draw the solid rock past their walls
    _t = np.zeros((8, 8, 4), np.uint8); _t[..., :3] = CFG['rock_solid'][:3]; _t[..., 3] = 255   # (the levels' own void is a flat 16, 0, 0)
    _sid = len(rock_tiles); rock_tiles.append(_t); RK[M] = _sid
# the drop (CONFIG 'drop', tools/region/drop.py): every void spot left (past the mountains, the open south) shows the far
# valley below; ground 0xFFFF marks it, shade = how many drop spots lie above it in its column (0 = right under the edge,
# 255 = none above), so the page hangs the earth bank under the edge
P = void & ~M & ~passes if CFG.get('drop') else np.zeros_like(void)
if P.any():   # only the void outside the region (joined to the map's border); holes inside blocks stay see-through
    lab, _ = ndimage.label(void); outer = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    P &= np.isin(lab, outer[outer > 0])
if P.any():   # the land's outline is 32 px cells: its stairs next to the drop are cut back along a smooth, slightly wobbling curve (8 px)
    DC = CFG['drop']; nz3 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 5) + 2).standard_normal((H8, W8)), 2)
    sm = ndimage.gaussian_filter(land.astype(np.float32), DC.get('smooth', 3)) + nz3 / nz3.std() * DC.get('wobble', 0.12) > 0.5
    keep = np.array([[bool(GB[y][x][0]) or bool(GC[y][x] & 7) for x in range(W8)] for y in range(H8)])
    if road is not None: keep |= ndimage.binary_dilation(road, iterations=3)
    cut = land & ~sm & ~M & ~keep & ndimage.binary_dilation(P, iterations=6)
    P |= cut; print('drop: edge spots cut', int(cut.sum()))
k = np.full(W8, 255, np.int32)
for y in range(H8):
    solid_above = ~P[y - 1] if y else np.zeros(W8, bool)
    k = np.where(P[y], np.where(solid_above, 0, np.minimum(k + 1, 255)), 255)
    GR[y][P[y]] = 0xFFFF; SH[y][P[y]] = k[P[y]]
print('drop spots', int(P.sum()))
# the flood (CONFIG 'water'): holes inside the region (void not joined to the map's border) within 'rects', outside
# 'skip' rects, are Isengard's flooded pits and pools: ground 0xFFFE, the page draws moving water there (the game's own
# water, tools/region/water.py) with steam rising from 'vents' (one per pool, more in big ones, 'vent_gap' px apart).
# The water replaces any mountain grown into them.
Wt = np.zeros_like(void); vents = []
if CFG.get('water'):
    WC = CFG['water']; lab, nl = ndimage.label(void); outer = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    inr = np.zeros_like(void)
    for x0, y0, x1, y1 in WC['rects']: inr[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = True
    for x0, y0, x1, y1 in WC.get('skip', []): inr[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = False
    Wt = void & ~np.isin(lab, outer) & inr & ~passes
    rv = random.Random(CFG.get('seed', 5) + 3); gap = WC.get('vent_gap', 140) / 8
    for i in np.unique(lab[Wt]):
        ys, xs = np.nonzero((lab == i) & Wt)
        if len(ys) < WC.get('vent_min', 30): continue
        far = ndimage.distance_transform_edt(np.pad((lab == i) & Wt, 1))[1:-1, 1:-1]   # vents away from the shore
        cand = [(far[y, x], rv.random(), x, y) for y, x in zip(ys, xs) if far[y, x] >= 3]; cand.sort(reverse=True)
        mine = []
        for _, _, x, y in cand:
            if all((x - a) ** 2 + (y - b) ** 2 >= gap * gap for a, b in mine): mine.append((x, y))
        vents += [[int(x * 8 + 4), int(y * 8 + 4)] for x, y in mine]
    M &= ~Wt; RK[Wt] = 0; GR[Wt] = 0xFFFE; SH[Wt] = 0
    print('water spots', int(Wt.sum()), 'vents', len(vents))
# rivers (Edoras 2026-12-05, tools/region/region.py CFG 'rivers'): the river spots outside the levels are see-through,
# and in a region the game's water layer behind them shows junk tiles, so they become page-drawn water as well (ground
# 0xFFFE, key tiles, blocked). Spots inside a level that were already its own water are left to the game.
if R.get('water8') is not None:
    Wr = R['water8'] & blank0 & ~passes
    M &= ~Wr; RK[Wr] = 0; GR[Wr] = 0xFFFE; SH[Wr] = 0; Wt = Wt | Wr
    print('river spots', int(Wr.sum()))
    if CFG.get('rock_rim_water'):   # (Harlond 2026-12-13) [reach, opaque] the rock's lower rim beside the river: spots within reach of the
        _op = np.array([(t[..., 3] > 0).mean() for t in rock_tiles])   # water whose rock tile covers less than 'opaque' of its pixels
        _rr, _ro = CFG['rock_rim_water']   # showed their ground (yellow grass bars) over the river: they are the river too
        for _ in range(_rr):
            RW = M & ndimage.binary_dilation(Wt, iterations=1) & (_op[RK] < _ro)
            if not RW.any(): break
            M &= ~RW; RK[RW] = 0; GR[RW] = 0xFFFE; SH[RW] = 0; Wt = Wt | RW
            print('rock rim spots made river', int(RW.sum()))
    if CFG.get('crumbs_river'):   # (Harlond 2026-12-13) N: pieces of ground of at most N spots, outside the levels, left between the rock
        _inb2 = np.zeros_like(void)   # and the river (the far bank's crumbs the river's wobble cut off) are the river too
        for b in R['blocks']: _inb2[b['y'] * 4:b['y'] * 4 + b['h'] * 4, b['x'] * 4:b['x'] * 4 + b['w'] * 4] = True
        _gd = ~M & ~Wt & ~void & ~_inb2 & ~passes
        _lb, _nl = ndimage.label(_gd); _sz = ndimage.sum(_gd, _lb, range(1, _nl + 1))
        _nearw = ndimage.binary_dilation(Wt, iterations=1)
        CR = np.isin(_lb, [i + 1 for i in range(_nl) if _sz[i] <= CFG['crumbs_river'] and (_nearw & (_lb == i + 1)).any()])
        M &= ~CR; RK[CR] = 0; GR[CR] = 0xFFFE; SH[CR] = 0; Wt = Wt | CR
        print('ground crumbs made river', int(CR.sum()))
    if CFG.get('water_under'):   # (Harlond 2026-12-13, with void_b) a level's piece drawn in layer B over an empty layer A spot (the
        _e = np.array([[isinstance(a[0], int) and a[0] == 0 and isinstance(b[0], int) and b[0] != 0 for a, b in zip(ra, rb)] for ra, rb in zip(GA, GB)])
        WU = _e & ndimage.binary_dilation(Wr, iterations=CFG['water_under']) & ~passes   # quay tower's roof edge, a post) beside the river
        for y, x in zip(*np.nonzero(WU)): UNDER.append((int(y), int(x), GB[y][x], GC[y][x]))   # stays in layer B, the river's water under it
        RK[WU] = 0; GR[WU] = 0xFFFE; SH[WU] = 0; Wt = Wt | WU   # (key tile in layer A): no backdrop colour through its see-through pixels
        print('pieces with river water under them', int(WU.sum()))
print('rock tiles', len(rock_tiles) - 1, 'ground tiles', len(ground_tiles) - 1)
def atlas(tiles, mode):
    n = len(tiles); rows_ = (n + 63) // 64
    a = np.zeros((rows_ * 8, 64 * 8) + tiles[0].shape[2:], np.uint8)
    for i, t in enumerate(tiles): a[(i // 64) * 8:(i // 64) * 8 + 8, (i % 64) * 8:(i % 64) * 8 + 8] = t
    return Image.fromarray(a, mode)
atlas(rock_tiles, 'RGBA').save(os.path.join(out, 'mountains-rock.png'), optimize=True)
atlas(ground_tiles, 'L').save(os.path.join(out, 'mountains-ground.png'), optimize=True)
KR, KI = CFG.get('key', [8, 1])
blob = b'MTN1' + struct.pack('<HH', W8, H8) + RK.tobytes() + GR.tobytes() + SH.tobytes()
open(os.path.join(out, 'mountains.bin'), 'wb').write(zlib.compress(blob, 9))
info = dict(W8=W8, H8=H8, rock=len(rock_tiles), ground=len(ground_tiles), ground_rows=ground_rows, key=[KR, KI],
            shade=smax, spots=int(M.sum()), drop=int(P.sum()), water=int(Wt.sum()), vents=vents)
if CFG.get('water_tone'): info['wtone'] = CFG['water_tone']   # the page's tone for the water picture [grey level, colour kept]
json.dump(info, open(os.path.join(out, 'mountains.json'), 'w'))

# ---- the map: key tiles, blocked ---------------------------------------------------------------------------------------
KEY = (('key', KI), KR << 12)
for y, x in zip(*np.nonzero(M | P | Wt)):
    GA[y][x] = KEY; GB[y][x] = (0, 0); GC[y][x] = 1
for y, x, a_, c_ in UNDER: GB[y][x] = a_; GC[y][x] = c_   # the piece over its rock, as walkable as it was
R['GA'], R['GB'], R['GC'] = GA, GB, GC; R['mountains'] = M
pickle.dump(R, open(os.path.join(out, 'region.pkl'), 'wb'))
for f in ('region.json',):
    if os.path.exists(os.path.join(rdir, f)): open(os.path.join(out, f), 'w').write(open(os.path.join(rdir, f)).read())

# ---- preview: the region picture with the mountains drawn (source palette for the ground) ------------------------------
Image.MAX_IMAGE_PIXELS = None
im = np.array(Image.open(os.path.join(rdir, 'region.png')).convert('RGB'))
for y, x in zip(*np.nonzero(M)):
    g = ground_tiles[GR[y, x]]; c = rrgb[ground_rows[GR[y, x]] * 16 + g].astype(np.float32)
    r = rock_tiles[RK[y, x]]; a = r[..., 3:] / 255.0
    c = r[..., :3] * a + c * (1 - a)
    c *= 1 - smax * SH[y, x] / 15.0
    im[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = c.clip(0, 255).astype(np.uint8)
im[np.kron(P, np.ones((8, 8), bool))] = CFG.get('drop', {}).get('haze', [128, 128, 124])
for y, x, a_, c_ in UNDER:
    p = pix(rpixels[a_[0]])
    if a_[1] & 0x400: p = p[:, ::-1]
    if a_[1] & 0x800: p = p[::-1]
    tl = im[y * 8:y * 8 + 8, x * 8:x * 8 + 8]; tl[p != 0] = rrgb[(a_[1] >> 12) * 16 + p][p != 0]
im[np.kron(Wt, np.ones((8, 8), bool))] = (60, 96, 100)
for y, x in zip(*np.nonzero(passes & void)):
    t = GA[y][x]; p = pix(rpixels[t[0]])
    if t[1] & 0x400: p = p[:, ::-1]
    if t[1] & 0x800: p = p[::-1]
    im[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = rrgb[(t[1] >> 12) * 16 + p]
Image.fromarray(im).save(os.path.join(out, 'region.png'))
print('done', out, 'bin', os.path.getsize(os.path.join(out, 'mountains.bin')))
