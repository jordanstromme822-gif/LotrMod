"""Build a whole region's ground (2026-11-22, Jordan: "connect the regions with a flat traversable space like we did
with the flooded fields, based off each region's terrain and textures, and a map accurate border between regions").

python3 tools/region/region.py ROM CONFIG.json OUT_DIR

CONFIG names the region's land mask (from the border map, picture 19: own.npy on a 100 px grid), the blocks placed in it
(a level, or an already joined world.pkl) at their 3D World cells, and the ground tones. Output: region.pkl (8 px grids
GA/GB/GC + where every block sits), region.png (the whole region), zoom crops.

How the ground is made:
- Outside the land: nothing (blocked, see-through), as past any map edge in the game.
- Next to each block (2 cells): 8 px tiles picked one by one from the tile pairs the game's own maps use (gravel8), so the
  ground grows out of the map with no seam; things the map edge cut through are cleared first (edge cleanup below), and
  water that runs off an edge ends in a real shore (shore8).
- Everywhere else: whole 32 px cells from a pool of ~1,600 ground cells made the same 8 px way, each placed where its
  edge tiles best continue its neighbours' (the same pair statistics), never the same cell twice in a row. The pool keeps
  the number of different cells (and the game file) small while the ground never shows a grid or a repeat pattern.
- Ground tone per area: each block's own gravel near it, blended over a wide, irregular band between tones.
- Roads (optional "road_src" + "roads", example tools/region/isengard.roads.json, 2026-11-23): the game's own paved road
  copied piece by piece down each polyline (see the roads step); region.pkl keeps a "road" mask so props.py's scatter
  leaves roads clear.
"""
import collections, json, os, pickle, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load, cell_img, BLANK, pix
import gravel8, shore8
import build

rom, cfg_path, out = sys.argv[1:4]
CFG = json.load(open(cfg_path))
# a tone laid by shape rather than by its nearest block: past an outline ('outside', Fangorn's deep wood floor), inside
# outlines ('inside') or along paths ('paths': the Deeping Stream and the Isen, Helm's Deep 2026-12-04)
def SPECIAL(tn): t = CFG['tones'][tn]; return 'outside' in t or 'inside' in t or 'paths' in t or 'blobs' in t
os.makedirs(out, exist_ok=True)
levels = sorted({b['level'] for b in CFG['blocks'] if 'level' in b} | set(CFG.get('source_levels', [])))
R, lv, rgb, grids, pixels = load(rom, levels)

# ---- land (cells, relative to the region origin) --------------------------------------------------------------------
own = np.load(CFG['own']); G, X0, Y0 = CFG['grid']
if CFG.get('land_poly'):                      # optional hand outline ([[x, y], ...] layout px) instead of the border map's
    from PIL import ImageDraw                 # land, for a region whose blocks were rearranged (Fangorn, 2026-12-04)
    m = Image.new('L', (own.shape[1], own.shape[0]), 0)
    ImageDraw.Draw(m).polygon([((x - X0) / G, (y - Y0) / G) for x, y in CFG['land_poly']], fill=1)
    mk = np.array(m) > 0
    if CFG.get('land_near'):                  # and only within px of another outline (the walkable wood): the far deep wood
        ln = CFG['land_near']                 # is left out, nothing there is ever on screen (smaller region file)
        from scipy import ndimage
        m2 = Image.new('L', (own.shape[1], own.shape[0]), 0)
        ImageDraw.Draw(m2).polygon([((x - X0) / G, (y - Y0) / G) for x, y in ln['poly']], fill=1)
        r = ln['px'] / G; yy, xx = np.ogrid[-int(r) - 1:int(r) + 2, -int(r) - 1:int(r) + 2]
        mk &= ndimage.binary_dilation(np.array(m2) > 0, structure=yy * yy + xx * xx <= r * r)
    if CFG.get('land_paths'):                 # (White Mountains 2026-12-12) and only within px of these polylines ([{pts, px}],
        from scipy import ndimage             # layout px): valleys winding through the peaks along the ways, the rest is mountain
        m3 = Image.new('L', (own.shape[1], own.shape[0]), 0); d3 = ImageDraw.Draw(m3)
        for lp in CFG['land_paths']:
            q = [((x - X0) / G, (y - Y0) / G) for x, y in lp['pts']]; r = lp['px'] / G
            for (ax, ay), (bx_, by_) in zip(q[:-1], q[1:]) if len(q) > 1 else [(q[0], q[0])]:
                d3.line([(ax, ay), (bx_, by_)], fill=1, width=max(1, int(round(2 * r))))
            for x_, y_ in q: d3.ellipse([x_ - r, y_ - r, x_ + r, y_ + r], fill=1)
        mk &= np.array(m3) > 0
    own = np.where(mk, CFG['index'], -1)
RX, RY = CFG['origin_px']                     # layout px of cell (0, 0) before trimming
ys, xs = np.where(own == CFG['index'])
bx0, by0 = (X0 + xs.min() * G - RX) // 32 - 1, (Y0 + ys.min() * G - RY) // 32 - 1
bx1, by1 = (X0 + (xs.max() + 1) * G - RX) // 32 + 2, (Y0 + (ys.max() + 1) * G - RY) // 32 + 2
blocks = []
for b in CFG['blocks']:
    if 'level' in b:
        g = grids[b['level']]; h, w = len(g), len(g[0])
        A8 = [[None] * (w * 4) for _ in range(h * 4)]; B8 = [[None] * (w * 4) for _ in range(h * 4)]; C8 = [[1] * (w * 4) for _ in range(h * 4)]
        for y, row in enumerate(g):
            for x, c in enumerate(row):
                for k in range(16): A8[y * 4 + k // 4][x * 4 + k % 4] = c[0][k]; B8[y * 4 + k // 4][x * 4 + k % 4] = c[1][k]; C8[y * 4 + k // 4][x * 4 + k % 4] = c[2][k]
    else:
        d = pickle.load(open(b['pkl'], 'rb')); A8, B8, C8 = d['GA'], d['GB'], d['GC']; w, h = d['W'], d['H']
        pixels.update(d.get('newpix', {}))          # tiles drawn for this block (Orthanc's ledge)
        if 'CLR' in d: b = dict(b, CLR=d['CLR'])   # spots this block clears of what earlier blocks put there (the Ring)
    blocks.append(dict(b, A8=A8, B8=B8, C8=C8, w=w, h=h))
    bx0, by0 = min(bx0, b['cell'][0]), min(by0, b['cell'][1]); bx1, by1 = max(bx1, b['cell'][0] + w), max(by1, b['cell'][1] + h)
if CFG.get('pad'):                              # (Mount Doom 2026-12-12) [left, top, right, bottom] cells of void (rock) added past the bounds:
    bx0, by0, bx1, by1 = bx0 - CFG['pad'][0], by0 - CFG['pad'][1], bx1 + CFG['pad'][2], by1 + CFG['pad'][3]   # a level at the land's top (the Campsite's ledge) has rock above it, not the map's edge
W, H = bx1 - bx0, by1 - by0
print('region', CFG['name'], 'cells', W, H)
for b in blocks: b['x'], b['y'] = b['cell'][0] - bx0, b['cell'][1] - by0
cx = np.arange(W); cy = np.arange(H)
gx = ((RX + (cx + bx0) * 32 + 16 - X0) // G).clip(0, own.shape[1] - 1); gy = ((RY + (cy + by0) * 32 + 16 - Y0) // G).clip(0, own.shape[0] - 1)
# land: the border map's 100 px grid blurred and sampled per cell, so its outline is a smooth curve, not steps
from scipy import ndimage
soft = ndimage.gaussian_filter((own == CFG['index']).astype(np.float32), 2.0)
fx = (RX + (cx + bx0) * 32 + 16 - X0) / G - 0.5; fy = (RY + (cy + by0) * 32 + 16 - Y0) / G - 0.5
land = ndimage.map_coordinates(soft, np.meshgrid(fy, fx, indexing='ij'), order=1) > 0.5
inblock = np.zeros((H, W), int) - 1
for i, b in enumerate(blocks): inblock[b['y']:b['y'] + b['h'], b['x']:b['x'] + b['w']] = i
if any(b.get('void_open') for b in blocks):     # (Helm's Deep) a block's cells left wholly open are not land unless the outline says so
    for i, b in enumerate(blocks):
        if not b.get('void_open'): continue
        for cy_ in range(b['h']):
            for cx_ in range(b['w']):
                if all(b['A8'][cy_ * 4 + k // 4][cx_ * 4 + k % 4] is None for k in range(16)): inblock[b['y'] + cy_, b['x'] + cx_] = -1
for poly in CFG.get('void_polys', []):        # (Dunharrow) [[x, y], ...] layout px: cells whose centre is inside are not land (blocks
    from PIL import ImageDraw                 # stay): a notch sharper than the smoothed outline allows (the rock right up to a level's side)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([((x - RX) / 32 - bx0 - 0.5, (y - RY) / 32 - by0 - 0.5) for x, y in poly], fill=1)
    land &= ~(np.array(m) > 0)
for poly in CFG.get('land_polys', []):        # (Dunharrow) and cells inside these are land: a dent the smoothed outline left
    from PIL import ImageDraw
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([((x - RX) / 32 - bx0 - 0.5, (y - RY) / 32 - by0 - 0.5) for x, y in poly], fill=1)
    land |= np.array(m) > 0
land |= inblock >= 0
if CFG.get('land_to_edge'):                    # land that reaches the map's border runs on to it (the camera stops at the
    edge = np.zeros_like(land)                 # border, so a strip of nothing there would be seen: Fangorn's west gate)
    edge[:3, :] = edge[-3:, :] = edge[:, :3] = edge[:, -3:] = True
    n_ = CFG['land_to_edge']; n_ = 3 if n_ is True or n_ == 1 else n_   # a number > 1: cells it may run (Helm's Deep's Fords pass, 8)
    land |= ndimage.binary_dilation(land, iterations=n_) & ndimage.binary_dilation(edge, iterations=max(0, n_ - 3)) if n_ > 3 else ndimage.binary_dilation(land, iterations=n_) & edge


# ---- 8 px grids ---------------------------------------------------------------------------------------------------
H8, W8 = H * 4, W * 4
VOID = (BLANK, 0)
GA = [[VOID] * W8 for _ in range(H8)]; GB = [[VOID] * W8 for _ in range(H8)]; GC = [[1] * W8 for _ in range(H8)]
fixed8 = np.zeros((H8, W8), bool)
overlay = []                                   # (y8, x8, B tile, collision) drawn over the new ground at the end
for b in blocks:
    if 'CLR' in b:
        for y in range(b['h'] * 4):
            for x in range(b['w'] * 4):
                if b['CLR'][y][x]:
                    yy, xx = b['y'] * 4 + y, b['x'] * 4 + x
                    GA[yy][xx] = VOID; GB[yy][xx] = VOID; GC[yy][xx] = 1; fixed8[yy, xx] = False
        cl = {(b['y'] * 4 + y, b['x'] * 4 + x) for y in range(b['h'] * 4) for x in range(b['w'] * 4) if b['CLR'][y][x]}
        overlay[:] = [o for o in overlay if (o[0], o[1]) not in cl]
    for y in range(b['h'] * 4):
        for x in range(b['w'] * 4):
            yy, xx = b['y'] * 4 + y, b['x'] * 4 + x
            if b['A8'][y][x] is None:                  # a block spot left open: ground grows there, B (and collision) on top
                if b['B8'][y][x][0] != BLANK or b['C8'][y][x] is not None: overlay.append((yy, xx, b['B8'][y][x], b['C8'][y][x]))
                continue
            GA[yy][xx] = b['A8'][y][x]; GB[yy][xx] = b['B8'][y][x]; GC[yy][xx] = b['C8'][y][x]; fixed8[yy, xx] = True
land8 = np.kron(land, np.ones((4, 4), bool))
# notches (8 px): void beyond a block side span, for things that run off the edge and can't be ended there (Orthanc's
# top): straight on from the span, closing in a half ellipse. A 'water' notch is a pool instead (the flood water of
# Isengard behind Orthanc: the tower's top stands against the water, as its top already shows the backdrop between
# its horns), closed by real shores (shore8).
water_notch = []
for b in blocks:
    for side, a0, a1, depth, *kind in b.get('notch', []):
        if kind and kind[0] == 'water': water_notch.append((b, side, a0, a1, depth)); continue
        a0, a1, dep = a0 * 4, a1 * 4, depth * 4; half = (a1 - a0) / 2.0; mid = (a0 + a1) / 2.0
        straight = dep // 3
        for k in range(dep):
            e = 0 if k < straight else (k - straight) / max(1, dep - straight)
            hw = half * np.sqrt(max(0.0, 1 - e * e))
            lo, hi = int(round(mid - hw)), int(round(mid + hw))
            if hi <= lo: continue
            if side == 'n': land8[b['y'] * 4 - 1 - k, b['x'] * 4 + lo:b['x'] * 4 + hi] = False
            if side == 's': land8[(b['y'] + b['h']) * 4 + k, b['x'] * 4 + lo:b['x'] * 4 + hi] = False
            if side == 'w': land8[b['y'] * 4 + lo:b['y'] * 4 + hi, b['x'] * 4 - 1 - k] = False
            if side == 'e': land8[b['y'] * 4 + lo:b['y'] * 4 + hi, (b['x'] + b['w']) * 4 + k] = False
land8 |= fixed8
open8 = land8 & ~fixed8                        # new ground to draw

# ---- tile statistics per tone ---------------------------------------------------------------------------------------
def src8(L):
    g = grids[L]; A_ = [[None] * (len(g[0]) * 4) for _ in range(len(g) * 4)]
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            for k in range(16): A_[y * 4 + k // 4][x * 4 + k % 4] = c[0][k]
    return A_
col_votes = collections.defaultdict(collections.Counter); src_count = collections.Counter()
for L in levels:
    for row in grids[L]:
        for c in row:
            for k in range(16): col_votes[c[0][k]][c[2][k]] += 1; src_count[c[0][k]] += 1
col_of = {k: v.most_common(1)[0][0] for k, v in col_votes.items()}
def tpx(k): return shore8.tile_px(k, pixels, rgb)
def plain_cell(c, grass=False, earth=False, water=False, dark=False, snow=False, stone=None):    # a cell of plain walkable ground: nothing on top, no water, walkable
    if dark:                                      # (Helm's Deep) the Deep's dark ground: blocked, nothing on top, dark, no black holes
        if any(t[0] != BLANK for t in c[1]): return False
        im, tr = cell_img(c, pixels, rgb)
        if tr.any(): return False
        lum = im.mean(-1)
        return lum.mean() < 50 and (lum < 12).mean() < 0.6 and (im.max(-1) < 110).mean() > 0.98 and not ((im[..., 2] > im[..., 0] + 30) & (im[..., 2] > 60)).any()   # no blue puddle bits
    if any(t[0] != BLANK for t in c[1]) or (water != 'deep' and any((v & 7) in (1, 2) for v in c[2])): return False   # 'deep' water (Rohan's rivers): not wadeable
    im, tr = cell_img(c, pixels, rgb)
    if tr.any(): return False
    lum = im.mean(-1); r, g, b_ = im[..., 0], im[..., 1], im[..., 2]
    if water:                                     # (Helm's Deep) open stream water: blue all over (the Deeping Stream, wadeable)
        return (b_ > g + 15).mean() > 0.97
    if stone:                                     # (Morgul 2026-12-12) a tone of grey stony ground: mid-light on the whole, few dark
        gmax, bmax = (list(stone[2:4]) + [0.02, 0.12][len(stone[2:4]):])   # (Cirith Ungol: blue-grey cobbles, so stone [lum, dark, green, blue] lifts both)
        return lum.mean() > stone[0] and (lum < 70).mean() < stone[1] and (g > r + 10).mean() < gmax and (b_ > g + 15).mean() < bmax   # bits, not green, no water
    if snow:                                      # (White Mountains 2026-12-12) a tone of snow: bright all over, no dark rock
        return lum.mean() > snow and (lum < 100).mean() < 0.03 and (b_ > g + 30).mean() < 0.05   # bits, no blue ice
    if grass:                                     # a tone of grass (Fangorn): green is the ground; no blue water, no dark holes
        return not ((b_ > g + 10).mean() > 0.01 or (lum < 40).mean() > 0.06)
    if earth:                                     # a tone of forest earth (Fangorn's deep wood): mostly not green, no water
        return (g > r + 10).mean() < 0.1 and (b_ > g + 10).mean() <= 0.01 and (lum < 40).mean() < 0.2
    if (g > r + 10).mean() > 0.01 or ((r > 140) & (g > 130) & (b_ < 120)).mean() > 0.01 or (lum < 40).mean() > 0.06: return False
    if (lum > 130).mean() > 0.03: return False                # light road bricks are not plain ground
    return True
tones = {}
for name, t in CFG['tones'].items():
    cnt = collections.Counter(c for L in t['levels'] for row in grids[L] for c in row)
    top = [c for c, n in cnt.most_common() if plain_cell(c, t.get('grass'), t.get('earth'), t.get('water'), t.get('dark'), t.get('snow'), t.get('stone'))][:t.get('top', 12)]
    keys = {k for c in top for k in c[0]}
    cols = {tuple(int(u) for u in v) for k in keys for v in tpx(k)[0].reshape(-1, 3)}
    def gk_ok(k, cols=cols):
        im, tr = tpx(k)
        if tr.any() or not all(tuple(int(u) for u in v) in cols for v in im.reshape(-1, 3)): return False
        return (im @ np.array([.3, .59, .11], np.float32) < 70).sum() <= 10
    allk = {k for L in t['levels'] for row in grids[L] for c in row for k in c[0] if src_count[k]}
    allpx = np.concatenate([cell_img(c, pixels, rgb)[0].reshape(-1, 3) for c in top]).astype(np.float32)
    med = np.median(allpx, 0); spread = np.percentile(np.linalg.norm(allpx - med, axis=1), 99)
    def calm(k):                                  # no road-brick bits or odd specks: colours near this ground's own
        im, tr = tpx(k)
        if tr.any() or (np.linalg.norm(im.reshape(-1, 3) - med, axis=1) > spread).sum() > 2: return False
        q = im.reshape(-1, 3).astype(np.float32); warm = (q[:, 0] + q[:, 1]) / 2 - q[:, 2]
        if t.get('grass') or t.get('earth') or t.get('water') or t.get('dark') or t.get('snow') or t.get('stone'): return True
        if ((warm > 18) & (q[:, 0] > 110)).any(): return False          # road-brick beige
        medwarm = (med[0] + med[1]) / 2 - med[2]
        return ((-warm > 25).sum() <= 4) and warm.mean() > medwarm - 7   # blue blots (water rim pieces)
    gkeys = sorted(k for k in (allk if t.get('wide') else keys) if (k in keys or gk_ok(k)) and calm(k))
    if t.get('grass') == 'pure':                  # grass only: no earth specks (the earth is a tone of its own here)
        def _g(k):
            im, tr = tpx(k); q = im[~tr].reshape(-1, 3); return len(q) and q[:, 1].mean() > q[:, 0].mean() * 1.08
        gkeys = [k for k in gkeys if _g(k)]
    if t.get('lum'):                              # (Helm's Deep) tiles whose mean brightness is in [lo, hi]: light grass vs its dark patches
        lo_, hi_ = t['lum']; gkeys = [k for k in gkeys if lo_ <= tpx(k)[0].mean() <= hi_]
    if t.get('gr'):                               # (Dunharrow) tiles whose mean greenness (g - r) is in [lo, hi]: the dale's green grass vs its straw
        lo_, hi_ = t['gr']
        def _gr(k):
            q = tpx(k)[0].reshape(-1, 3).astype(np.float32); return lo_ <= (q[:, 1] - q[:, 0]).mean() <= hi_
        gkeys = [k for k in gkeys if _gr(k)]
    if t.get('warm'):                             # (Edoras) tiles whose mean warmth ((r + g) / 2 - b) is in [lo, hi]: Rohan's straw vs its grey earth
        lo_, hi_ = t['warm']
        def _w(k):
            q = tpx(k)[0].reshape(-1, 3).astype(np.float32); return lo_ <= ((q[:, 0] + q[:, 1]) / 2 - q[:, 2]).mean() <= hi_
        gkeys = [k for k in gkeys if _w(k)]
    if t.get('specks'):                           # (Anorien) no grey pebbles or pale bars: at most n pixels colder than warm_lo or brighter than lum_hi
        sp = t['specks']
        def _sp(k):
            q = tpx(k)[0].reshape(-1, 3).astype(np.float32); warm = (q[:, 0] + q[:, 1]) / 2 - q[:, 2]
            return ((warm < sp['warm_lo']) | (q.mean(1) > sp['lum_hi']) | (q.mean(1) < sp.get('lum_lo', -1)) | (q[:, 0] - q[:, 1] > sp.get('red_hi', 999)) | (q[:, 2] - q[:, 1] > sp.get('blue_hi', 999))).sum() <= sp['n']   # (Mindolluin) lum_lo: dark specks; red_hi: reddish (r - g) specks; blue_hi: pale pinkish ones
        gkeys = [k for k in gkeys if _sp(k)]
    if t.get('earth') or t.get('one_palette'):    # forest earth (or any tone asking): only its own palette row (the groves' raised lip has another)
        prow = collections.Counter(k[1] >> 12 for c in top for k in c[0]).most_common(1)[0][0]
        gkeys = [k for k in gkeys if k[1] >> 12 == prow]
    if t.get('max_tiles'):                        # (Pelennor) only the N tiles the levels use most: a wide region's ground has to fit beside
        gkeys = sorted(gkeys, key=lambda k: -src_count[k])[:t['max_tiles']]   # a level that alone fills most of its VRAM zone
    if os.environ.get('TONE_DUMP'):              # debug: each tone's tiles as one picture (TONE_DUMP=dir; ids in tone-NAME.txt, row by row)
        open(os.path.join(os.environ['TONE_DUMP'], 'tone-%s.txt' % name), 'w').write(' '.join(str(k[0]) for k in gkeys))
        _a = np.zeros((8 * ((len(gkeys) + 15) // 16 or 1), 128, 3), np.uint8)
        for i_, k in enumerate(gkeys): _a[(i_ // 16) * 8:(i_ // 16) * 8 + 8, (i_ % 16) * 8:(i_ % 16) * 8 + 8] = tpx(k)[0]
        Image.fromarray(_a).resize((512, _a.shape[0] * 4), Image.NEAREST).save(os.path.join(os.environ['TONE_DUMP'], 'tone-%s.png' % name))
    if t.get('not_ids'):                          # (Minas Tirith) tile ids left out by hand: the city's stair steps are plain walkable ground too
        gkeys = [k for k in gkeys if k[0] not in set(t['not_ids'])]
    tones[name] = dict(keys=gkeys, src=[src8(L) for L in t['levels']], cols=cols, levels=t['levels'])
    print('tone', name, 'plain cells', len(top), 'gravel tiles', len(gkeys))

# ---- which tone where: nearest block's tone, with a noisy blend band -------------------------------------------------
dist_b = np.full((len(blocks), H, W), 1e9)
for i, b in enumerate(blocks):
    m = np.ones((H, W), bool); m[b['y']:b['y'] + b['h'], b['x']:b['x'] + b['w']] = False
    dist_b[i] = ndimage.distance_transform_edt(m)
rng = np.random.default_rng(CFG.get('seed', 3))
noise = ndimage.gaussian_filter(rng.normal(0, 1, (H, W)), 6); noise /= noise.std()
tone_names = list(tones)
# the first tone is the region's main ground; any other tone covers the ground within its 'radius' cells of its own
# blocks, with a wobbly (noise) outline
tone_at = np.zeros((H, W), int)
for ti, tn in enumerate(tone_names[1:], 1):
    if SPECIAL(tn): continue
    d_ = np.min([dist_b[i] for i, b in enumerate(blocks) if b['tone'] == tn], axis=0)
    tone_at[d_ + noise * CFG.get('blend', 3) < CFG['tones'][tn].get('radius', 6)] = ti
# a tone with "outside" (a polygon, layout px) covers the ground past that outline instead (Fangorn's deep wood floor,
# 2026-12-04), only where the nearest block has the tone named in "with" (so each band keeps its own level's tiles)
if any(SPECIAL(tn) for tn in CFG['tones']):
    from PIL import ImageDraw
    near = np.argmin(dist_b, axis=0) if len(blocks) else None   # (the Westfold 2026-12-17: no blocks, all ground grown)
    for ti, tn in enumerate(tone_names):
        t = CFG['tones'][tn]
        if 'outside' not in t: continue
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).polygon([((x - RX) / 32 - bx0, (y - RY) / 32 - by0) for x, y in t['outside']], fill=1)
        ins = np.array(m) > 0
        sd = ndimage.distance_transform_edt(~ins) - ndimage.distance_transform_edt(ins)   # cells past the outline (< 0 inside)
        mine = np.array([b['tone'] == t['with'] for b in blocks])[near]
        tone_at[(sd + noise * CFG.get('blend', 3) > t.get('margin', 1)) & mine] = ti
        if t.get('patches') is not None:          # and groves of it inside the outline: wherever a finer noise is high
            n2 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 7).normal(0, 1, (H, W)), 4.5); n2 /= n2.std()
            tone_at[ins & mine & (n2 > t['patches'])] = ti
    # 'inside': [polygon, ...] (layout px) the tone covers, its outline wobbled by the noise like a blend band; 'paths':
    # [{pts: [[x, y], ...], w: px}, ...] a band of that width down each polyline (rivers), its banks wobbling 'wobble' px.
    # Later tones in the list are laid over earlier ones.
    for ti, tn in enumerate(tone_names):
        t = CFG['tones'][tn]
        if 'inside' in t:
            m = Image.new('L', (W, H), 0)
            for poly in t['inside']: ImageDraw.Draw(m).polygon([((x - RX) / 32 - bx0, (y - RY) / 32 - by0) for x, y in poly], fill=1)
            ins = np.array(m) > 0
            sd = ndimage.distance_transform_edt(~ins) - ndimage.distance_transform_edt(ins)
            tone_at[sd + noise * CFG.get('blend', 3) * t.get('wob', 1.0) < 0] = ti
        if 'blobs' in t:                          # rounded patches wherever a smooth noise is high ([sigma cells, threshold])
            sg, th = t['blobs'][:2]
            n4 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 29 + ti).normal(0, 1, (H, W)), sg); n4 /= n4.std()
            if len(t['blobs']) > 2:               # [.., rag] (Dunharrow): a finer noise added, so a big patch's outline is ragged,
                n4b = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 31 + ti).normal(0, 1, (H, W)), max(1.0, sg / 4))
                n4 = n4 + t['blobs'][2] * n4b / n4b.std()   # not a smooth curve with long straight stretches
            if len(t['blobs']) > 3:               # [.., .., clear] cells: no patch within that of a level, so the level's own edge
                n4 = np.where(dist_b.min(0) + noise * CFG.get('blend', 3) < t['blobs'][3], -9, n4)   # (straw) runs on into the same straw, no straight line at its side (the limit wobbles)
            tone_at[n4 > th] = ti
        if 'paths' in t:
            yy_, xx_ = np.mgrid[:H, :W]; cxx, cyy = xx_ + 0.5, yy_ + 0.5
            for pth in t['paths']:
                pts = [((x - RX) / 32 - bx0, (y - RY) / 32 - by0) for x, y in pth['pts']]
                d = np.full((H, W), 1e9)
                for (ax, ay), (bx_, by_) in zip(pts[:-1], pts[1:]):
                    vx, vy = bx_ - ax, by_ - ay; L2 = vx * vx + vy * vy or 1
                    tt = np.clip(((cxx - ax) * vx + (cyy - ay) * vy) / L2, 0, 1)
                    d = np.minimum(d, np.hypot(cxx - (ax + tt * vx), cyy - (ay + tt * vy)))
                n3 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 13 + ti).normal(0, 1, (H, W)), 3); n3 /= n3.std()
                tone_at[d + n3 * pth.get('wobble', 24) / 32 < pth['w'] / 64] = ti
    # no specks: earth islands and grass holes of a few cells read as holes in the ground, so they join their surroundings
    if CFG.get('tone_clean'):
        et = np.isin(tone_at, [tone_names.index(tn) for tn in tone_names if SPECIAL(tn) and 'paths' not in CFG['tones'][tn]])   # rivers stay thin
        keep = ndimage.binary_closing(ndimage.binary_opening(et, iterations=CFG['tone_clean']), iterations=CFG['tone_clean']) | (et & ~ndimage.binary_dilation(~et, iterations=CFG['tone_clean'] + 1))
        back0 = np.array([tone_names.index(CFG['tones'][tn]['with']) if SPECIAL(tn) else ti_ for ti_, tn in enumerate(tone_names)])
        fwd0 = {ti_: [tone_names.index(tn) for tn in tone_names if CFG['tones'][tn].get('with') == tone_names[ti_]] for ti_ in range(len(tone_names))}
        for c in zip(*np.nonzero(et & ~keep)): tone_at[c] = back0[tone_at[c]]
        t0 = tone_at.copy()
        for c in zip(*np.nonzero(~et & keep)):
            f = fwd0.get(tone_at[c], [])
            f = [v for v in f if 'paths' not in CFG['tones'][tone_names[v]]]
            if len(f) > 1:                        # several tones laid over this one (Helm's Deep): the one most round it
                nb_ = t0[max(0, c[0] - 1):c[0] + 2, max(0, c[1] - 1):c[1] + 2].ravel().tolist()
                f = sorted(f, key=lambda v: -nb_.count(v))
            if f: tone_at[c] = f[0]
    # glades kept as grass (Fangorn's named places: Derndingle's bowl, Wellinghall's lawn): [x, y, r] layout px; an
    # earth tone there goes back to the grass tone it was laid "with"
    back = np.array([tone_names.index(CFG['tones'][tn]['with']) if SPECIAL(tn) else ti_ for ti_, tn in enumerate(tone_names)])
    yy_, xx_ = np.mgrid[:H, :W]
    fwd = {ti_: [tone_names.index(tn) for tn in tone_names if CFG['tones'][tn].get('with') == tone_names[ti_]] for ti_ in range(len(tone_names))}
    for gx, gy, gr, *ring in CFG.get('grass_keep', []):
        cx_, cy_ = (gx - RX) / 32 - bx0, (gy - RY) / 32 - by0
        d2 = (yy_ + 0.5 - cy_) ** 2 + (xx_ + 0.5 - cx_) ** 2
        if ring:      # [x, y, r, r_out]: the forest floor all round the glade out to r_out, where its ring of trees stands
            m_ = (d2 > (gr / 32) ** 2) & (d2 <= (ring[0] / 32) ** 2)
            for c in zip(*np.nonzero(m_)):
                f = fwd.get(back[tone_at[c]], [])
                if f: tone_at[c] = f[0]
        m_ = d2 <= (gr / 32) ** 2
        tone_at[m_] = back[tone_at[m_]]

# ---- edge cleanup: things a block edge cut through (fill.py's rules) -------------------------------------------------
def is_obj(y8, x8, gset):
    if GB[y8][x8][0] != BLANK: return True
    im, tr = tpx(GA[y8][x8])
    if tr.any(): return False
    return GA[y8][x8] not in gset
def a_obj(y8, x8, cols):
    im, tr = tpx(GA[y8][x8])
    return not tr.any() and any(tuple(int(u) for u in v) not in cols for v in im.reshape(-1, 3))
def inb(p): return 0 <= p[0] < H8 and 0 <= p[1] < W8
def flood(cells8, inside, gset):
    st = [p for p in cells8 if inb(p) and is_obj(*p, gset)]; seen = set()
    while st:
        p = st.pop()
        if p in seen or not inb(p) or not inside(p) or not fixed8[p] or not is_obj(*p, gset): continue
        seen.add(p); st += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
    return seen
def edge_objs(edge, d, lo, hi, gset, cols):
    if edge == 'w': rel = lambda p: p[1] - d; along = lambda p: lo <= p[0] < hi
    elif edge == 'e': rel = lambda p: d - p[1]; along = lambda p: lo <= p[0] < hi
    elif edge == 'n': rel = lambda p: p[0] - d; along = lambda p: lo <= p[1] < hi
    else: rel = lambda p: d - p[0]; along = lambda p: lo <= p[1] < hi
    def at(r, a): return {'w': (a, d + r), 'e': (a, d - r), 'n': (d + r, a), 's': (d - r, a)}[edge]
    out_ = set(); done = set()
    for a0 in range(lo, hi):
        o8 = {'w': (a0, d - 1), 'e': (a0, d + 1), 'n': (d - 1, a0), 's': (d + 1, a0)}[edge]
        if not (inb(o8) and open8[o8]): continue            # only where new ground lies beyond the edge
        if at(0, a0) in done: continue
        comp = flood([at(0, a0)], lambda p: along(p) and 0 <= rel(p) < 48, gset); done |= comp
        if not comp: continue
        if max(rel(p) for p in comp) < 47 and len(comp) <= 240: out_ |= comp; continue
        cut = {p for p in comp if rel(p) < 8}; keep = set()
        for a in range(lo, hi):
            r = 8
            while r >= 4 and at(r, a) in comp and (r >= 6 or a_obj(*at(r, a), cols)): keep.add(at(r, a)); r -= 1
        out_ |= cut - keep
    rest = set()
    def grow(q, ok, lim):
        seen = set(); st = [q]
        while st and len(seen) <= lim:
            r_ = st.pop()
            if r_ in seen or not ok(r_): continue
            seen.add(r_); st += [(r_[0] + 1, r_[1]), (r_[0] - 1, r_[1]), (r_[0], r_[1] + 1), (r_[0], r_[1] - 1)]
        return seen if len(seen) <= lim else set()
    for p in list(out_):
        for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
            if q not in out_ and q not in rest: rest |= grow(q, lambda r_: inb(r_) and r_ not in out_ and fixed8[r_] and is_obj(*r_, gset), 120)
    done_ = out_ | rest
    for p in list(done_):
        for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
            if q not in rest: rest |= grow(q, lambda r_: inb(r_) and fixed8[r_] and r_ not in done_ and a_obj(*r_, cols) and GB[r_[0]][r_[1]][0] == BLANK, 40)
    done_ = out_ | rest
    for p in list(done_):
        for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
            if q not in rest: rest |= grow(q, lambda r_: inb(r_) and fixed8[r_] and r_ not in done_ and GB[r_[0]][r_[1]][0] != BLANK and not a_obj(*r_, cols), 40)
    return out_ | rest
cutobj = set()
for b in blocks:
    tn = tones[b['tone']]; gset = set(tn['keys']); cols = tn['cols']
    x8, y8, w8, h8 = b['x'] * 4, b['y'] * 4, b['w'] * 4, b['h'] * 4
    for side in b.get('clean', 'nsew'):
        if side == 'n': cutobj |= edge_objs('n', y8, x8, x8 + w8, gset, cols)
        if side == 's': cutobj |= edge_objs('s', y8 + h8 - 1, x8, x8 + w8, gset, cols)
        if side == 'w': cutobj |= edge_objs('w', x8, y8, y8 + h8, gset, cols)
        if side == 'e': cutobj |= edge_objs('e', x8 + w8 - 1, y8, y8 + h8, gset, cols)
for b, side, a0, a1, depth in water_notch:      # what stands against a water notch stays whole (Orthanc's top)
    x0_, x1_ = b['x'] * 4 + int(a0 * 4) - 2, b['x'] * 4 + int(a1 * 4) + 2
    cutobj = {p for p in cutobj if not (x0_ <= p[1] < x1_ and p[0] < b['y'] * 4 + 16)}
for b in blocks:                                # 'keep': [x0, y0, x1, y1] block 8 px rects the edge cleanup leaves whole
    for x0_, y0_, x1_, y1_ in b.get('keep', []):
        cutobj = {p for p in cutobj if not (b['x'] * 4 + x0_ <= p[1] < b['x'] * 4 + x1_ and b['y'] * 4 + y0_ <= p[0] < b['y'] * 4 + y1_)}
for b in blocks:                                # 'clear': [x0, y0, x1, y1] block 8 px rects cleared to new ground (a wall the
    for x0_, y0_, x1_, y1_ in b.get('clear', []):   # map's edge cut through, too big for the cleanup above; Edoras 2026-12-05)
        cutobj |= {(y, x) for y in range(b['y'] * 4 + y0_, b['y'] * 4 + y1_) for x in range(b['x'] * 4 + x0_, b['x'] * 4 + x1_)}
sky8 = set()
for b in blocks:                                # 'void_sky' (Dunharrow 2026-12-05): the level's own empty spots (the Plateau's
    if not b.get('void_sky'): continue          # sky past its top edge, drawn with the sky bank's colour, which the water
    x8, y8 = b['x'] * 4, b['y'] * 4              # test took for water) become the void past the map: blocked, and the
    n_ = 0                                       # mountains step (block_void) raises the mountains there (not water: sky8)
    for y in range(b['h'] * 4):
        for x in range(b['w'] * 4):
            if GA[y8 + y][x8 + x][0] == 0 and GB[y8 + y][x8 + x][0] == BLANK:
                GA[y8 + y][x8 + x] = VOID; GB[y8 + y][x8 + x] = VOID; GC[y8 + y][x8 + x] = 1; n_ += 1; sky8.add((y8 + y, x8 + x))
    print('sky made void', b['name'], n_)
for b in blocks:                                # 'void_ids': [[ids], keep px, [x0, y0, x1, y1] block 8 px rect or null] (White
    for ids_, keep_, rc_ in b.get('void_ids', []):   # Mountains 2026-12-12): spots of those plain tiles (the Narrow Pass's black
        x8, y8 = b['x'] * 4, b['y'] * 4          # abyss) farther than keep px (wobbling) from any other spot become void like
        h8_, w8_ = b['h'] * 4, b['w'] * 4         # the sky: the mountains rise past a ragged dark band under the cliff, not a box
        if isinstance(ids_, dict):            # {"warm": d, "frac": f}: tiles with more than f of their pixels red over blue by d, or
            def _hue(k, _c={}):               # blue over red by 40 (the Storm's painted dusk sky and far peaks): ids by colour
                if k not in _c:
                    q = tpx(k)[0].reshape(-1, 3).astype(int); _c[k] = ((q[:, 0] > q[:, 2] + ids_['warm']) | (q[:, 2] > q[:, 0] + 40)).mean() > ids_['frac']
                return _c[k]
            isid = np.array([[isinstance(GA[y8 + y][x8 + x][0], int) and GA[y8 + y][x8 + x][0] != 0 and _hue(GA[y8 + y][x8 + x]) for x in range(w8_)] for y in range(h8_)])
        else:
            isid = np.array([[GA[y8 + y][x8 + x][0] in ids_ and GB[y8 + y][x8 + x][0] == BLANK for x in range(w8_)] for y in range(h8_)])
        inr = np.zeros_like(isid)
        if rc_: inr[rc_[1]:rc_[3], rc_[0]:rc_[2]] = True
        else: inr[:] = True
        dd = ndimage.distance_transform_edt(isid)   # 8 px spots to the nearest other piece
        nzv = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 41).normal(0, 1, (h8_, w8_)), 3); nzv /= nzv.std() or 1
        vv = isid & inr & (dd * 8 + nzv * keep_ * 0.35 > keep_)
        lb_, nl_ = ndimage.label(vv); sz_ = ndimage.sum(vv, lb_, range(1, nl_ + 1))
        vv &= np.isin(lb_, [i + 1 for i, v in enumerate(sz_) if v >= (60 if keep_ else 8)])   # no specks: too small for the rock to grow in
        for y, x in zip(*np.nonzero(vv)):
            if GB[y8 + y][x8 + x][0] != BLANK:   # a tree drawn in layer B over it stays whole, on the block's own ground
                GA[y8 + y][x8 + x] = tones[b['tone']]['keys'][0]; continue
            GA[y8 + y][x8 + x] = VOID; GB[y8 + y][x8 + x] = VOID; GC[y8 + y][x8 + x] = 1; sky8.add((y8 + y, x8 + x))
        print('plain tiles made void', b['name'], int(vv.sum()))
for b in blocks:                                # 'void_clear': N (Dunharrow 2026-12-05): the level's own empty spots (its sky,
    if not b.get('void_clear'): continue        # the Plateau's top) and see-through spots within N of them are cleared to new
    x8, y8 = b['x'] * 4, b['y'] * 4              # ground, so the land runs on where the level showed the backdrop
    emp = np.array([[GA[y8 + y][x8 + x][0] == 0 for x in range(b['w'] * 4)] for y in range(b['h'] * 4)])
    seethru = np.array([[GB[y8 + y][x8 + x][0] == BLANK and tpx(GA[y8 + y][x8 + x])[1].any() for x in range(b['w'] * 4)] for y in range(b['h'] * 4)])
    vc = emp | (seethru & ndimage.binary_dilation(emp, iterations=b['void_clear']))
    print('void cleared', b['name'], int(vc.sum()))
    cutobj |= {(y8 + y, x8 + x) for y, x in zip(*np.nonzero(vc))}
for b in blocks:                                # 'unframe' (White Mountains 2026-12-12): the level's own wall round its map
    if not b.get('unframe'): continue           # (collision 2 on the outer spot row) opens wherever the spot inside it is
    x8, y8, w8_, h8_ = b['x'] * 4, b['y'] * 4, b['w'] * 4, b['h'] * 4   # walkable: the hero walks on out of the level
    n_ = 0                                       # (past it the rock or the void still blocks)
    for (y, x), (yi, xi) in ([((y8, x8 + i), (y8 + 1, x8 + i)) for i in range(w8_)] + [((y8 + h8_ - 1, x8 + i), (y8 + h8_ - 2, x8 + i)) for i in range(w8_)]
                             + [((y8 + i, x8), (y8 + i, x8 + 1)) for i in range(h8_)] + [((y8 + i, x8 + w8_ - 1), (y8 + i, x8 + w8_ - 2)) for i in range(h8_)]):
        if GC[y][x] is not None and (GC[y][x] & 7) == 2 and GC[yi][xi] is not None and (GC[yi][xi] & 7) == 0 and GB[y][x][0] == BLANK:
            GC[y][x] = GC[yi][xi]; n_ += 1
    print('level wall opened', b['name'], n_)
print('cut edge pieces cleared', len(cutobj))
for p in cutobj: fixed8[p] = False; open8[p] = True
if CFG.get('rim_erode'):   # (Edoras) a level's bare earth that runs to its edge ends in a ruler line; its outer spots, a ragged
    # 0-N deep, are cleared to new ground (grown from the tone round it), and the fringe pass gives the new edge its banks
    RE = CFG['rim_erode']; ek_ = set().union(*[set(tones[tn]['keys']) for tn in tone_names if SPECIAL(tn)])
    def earthy(k):
        if not (isinstance(k, tuple) and isinstance(k[0], int)): return False
        if k in ek_: return True
        im, tr = tpx(k); q = im[~tr].reshape(-1, 3).astype(np.float32)
        return len(q) > 0 and q.mean(0)[0] < 135 and q.mean(0)[2] > q.mean(0)[0] * 0.55 and abs(q.mean(0)[0] - q.mean(0)[1]) < 25   # brown-grey, not straw
    eA = np.array([[earthy(GA[y][x]) and isinstance(GB[y][x], tuple) and GB[y][x][0] == BLANK and (GC[y][x] & 7) == 0 for x in range(W8)] for y in range(H8)])
    rn_ = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 79).normal(0, 1, (H8, W8)), 1.8); rn_ /= rn_.std() or 1
    er = fixed8 & eA & (ndimage.distance_transform_edt(~(open8 & ~fixed8)) + RE * 0.5 * rn_ < RE * 0.6)
    # only whole runs of earth along the edge, not single spots next to an object
    er &= ndimage.binary_opening(er | ~fixed8, iterations=1)
    print('rim earth eroded', int(er.sum()))
    for p in zip(*np.nonzero(er)): fixed8[p] = False; open8[p] = True

# ---- water that runs off a block edge: closes in a shore (shore8), the rest of the new ground stays dry ----------
DW = np.zeros((H8 * 8, W8 * 8), bool)
for y in range(H8):
    for x in range(W8):
        if fixed8[y, x] and GB[y][x][0] == BLANK and (y, x) not in sky8: DW[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = tpx(GA[y][x])[1]
nrng = np.random.default_rng(5)
def caps(line, edge_pos, outward, along0, horizontal):
    runs, i = [], 0
    while i < len(line):
        if line[i]:
            j = i
            while j < len(line) and line[j]: j += 1
            runs.append((i, j)); i = j
        else: i += 1
    for a, b_ in runs:
        r = (b_ - a) / 2.0; c = (a + b_) / 2.0; depth = max(12.0, min(r * nrng.uniform(0.7, 1.1), CFG.get('cap_max', 110.0)))
        wob = nrng.normal(0, 1, 64).cumsum(); wob = (wob - wob.mean()) * 1.5
        for t in range(int(depth) + 1):
            half = r * np.sqrt(max(0.0, 1 - (t / depth) ** 2)) + wob[min(63, t // 2)]
            lo, hi = int(max(0, c - half)), int(min(len(line), c + half))
            p = edge_pos + outward * (t + 1)
            if horizontal:
                if 0 <= p < H8 * 8: DW[p, along0 + lo:along0 + hi] = True
            else:
                if 0 <= p < W8 * 8: DW[along0 + lo:along0 + hi, p] = True
for b in blocks:
    if not b.get('caps', True): continue
    X, Y, Wp, Hp = b['x'] * 32, b['y'] * 32, b['w'] * 32, b['h'] * 32
    def opn(y8, x8): return 0 <= y8 < H8 and 0 <= x8 < W8 and open8[y8, x8] and not fixed8[y8, x8]
    line = DW[Y, X:X + Wp].copy(); line &= np.repeat([opn(Y // 8 - 1, (X + i * 8) // 8) for i in range(Wp // 8)], 8); caps(line, Y, -1, X, True)
    line = DW[Y + Hp - 1, X:X + Wp].copy(); line &= np.repeat([opn((Y + Hp) // 8, (X + i * 8) // 8) for i in range(Wp // 8)], 8); caps(line, Y + Hp - 1, 1, X, True)
    line = DW[Y:Y + Hp, X].copy(); line &= np.repeat([opn((Y + i * 8) // 8, X // 8 - 1) for i in range(Hp // 8)], 8); caps(line, X, -1, Y, False)
    line = DW[Y:Y + Hp, X + Wp - 1].copy(); line &= np.repeat([opn((Y + i * 8) // 8, (X + Wp) // 8) for i in range(Hp // 8)], 8); caps(line, X + Wp - 1, 1, Y, False)
wrng = np.random.default_rng(11)
for b, side, a0, a1, depth in water_notch:
    assert side == 'n'
    a0p, a1p, dep = int((b['x'] * 4 + a0 * 4) * 8), int((b['x'] * 4 + a1 * 4) * 8), depth * 32
    top = b['y'] * 32
    # an uneven flood pool: flush with the tower's top corners, then spreading wider than deep, each side with its own
    # wobbling shore, the far shore an irregular curve
    wl = ndimage.gaussian_filter1d(wrng.normal(0, 1, dep + 1), 9); wl = wl / (np.abs(wl).max() + 1e-6) * 22
    wr = ndimage.gaussian_filter1d(wrng.normal(0, 1, dep + 1), 9); wr = wr / (np.abs(wr).max() + 1e-6) * 22
    spread_l, spread_r = 150.0, 90.0
    for k in range(dep):
        e = k / dep
        g = np.sin(min(1.0, max(0.0, (k - 6) / (dep * 0.35))) * np.pi / 2)
        f = np.sqrt(max(0.0, 1 - max(0.0, (e - 0.25) / 0.75) ** 2))      # closes over the last three quarters
        lo = a0p - (spread_l * g + (wl[k] if k > 10 else 0))
        hi = a1p + (spread_r * g + (wr[k] if k > 10 else 0))
        mid, hw = (lo + hi) / 2, (hi - lo) / 2 * f
        lo, hi = int(round(mid - hw)), int(round(mid + hw))
        if hi > lo: DW[top - 1 - k, lo:hi] = True
# rivers (Edoras, 2026-12-05): 'rivers': [{pts: [[x, y], ...] layout px, w: px, wobble: px}, ...] open water down each line,
# the way a level's water runs off its edge (the levels' water is the see-through spots over the water layer); its banks
# come from the shore pass below
RV = np.zeros_like(DW); RVm = {}
for k_, rv in enumerate(CFG.get('rivers', [])):
    pts = [((x - RX) - bx0 * 32, (y - RY) - by0 * 32) for x, y in rv['pts']]
    if rv.get('meander'):   # 'meander': [amp, wavelength] px: bends along the line, so no reach runs straight
        amp, wl = rv['meander']; mr = np.random.default_rng(CFG.get('seed', 3) + 81 + k_)
        P_ = np.array(pts, np.float64); seg = np.hypot(*np.diff(P_, axis=0).T); sd = np.concatenate([[0], seg.cumsum()])
        ss = np.arange(0, sd[-1] + 1, 24.0); Q = np.stack([np.interp(ss, sd, P_[:, 0]), np.interp(ss, sd, P_[:, 1])], 1)
        T = np.gradient(Q, axis=0); T /= np.hypot(*T.T)[:, None] + 1e-9; Nn = np.stack([-T[:, 1], T[:, 0]], 1)
        ph = mr.uniform(0, 2 * np.pi); off = np.sin(2 * np.pi * ss / wl + ph) + ndimage.gaussian_filter1d(mr.normal(0, 1, len(ss)), wl / 48) * 2.5
        off *= np.minimum(1, np.minimum(ss, ss[-1] - ss) / (wl / 4))   # the ends stay where they join
        pts = [tuple(v) for v in Q + Nn * (amp * off)[:, None]]
    xs_ = [p[0] for p in pts]; ys_ = [p[1] for p in pts]; pad = rv['w'] + 3 * rv.get('wobble', 20) + 16
    X0_, Y0_ = max(0, int(min(xs_) - pad)), max(0, int(min(ys_) - pad)); X1_, Y1_ = min(W8 * 8, int(max(xs_) + pad)), min(H8 * 8, int(max(ys_) + pad))
    if X1_ <= X0_ or Y1_ <= Y0_: continue
    yy_, xx_ = np.mgrid[Y0_:Y1_, X0_:X1_].astype(np.float32) + 0.5
    d = np.full(yy_.shape, 1e9, np.float32)
    for (ax, ay), (bx_, by_) in zip(pts[:-1], pts[1:]):
        vx, vy = bx_ - ax, by_ - ay; L2 = vx * vx + vy * vy or 1
        tt = np.clip(((xx_ - ax) * vx + (yy_ - ay) * vy) / L2, 0, 1)
        d = np.minimum(d, np.hypot(xx_ - (ax + tt * vx), yy_ - (ay + tt * vy)))
    nz = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 71 + k_).normal(0, 1, ((Y1_ - Y0_) // 8 + 2, (X1_ - X0_) // 8 + 2)), 6)
    nz /= nz.std() or 1
    nz = np.kron(nz, np.ones((8, 8)))[:Y1_ - Y0_, :X1_ - X0_]
    for fx, fy, fr in rv.get('fords', []):     # (Lebennin, 2026-12-19) [x, y, r] layout px: dry ground across the river (a ford:
        ex, ey = fx - RX - bx0 * 32, fy - RY - by0 * 32   # the road wades over), its edge as ragged as the banks
        d = np.where(np.hypot(xx_ - ex, yy_ - ey) + nz * rv.get('wobble', 20) * 0.6 < fr, 1e9, d)
    if 'margin' in rv:                        # (Dunharrow) this river's own margin off the levels' dry ground (0: right up to it)
        RVm.setdefault(rv['margin'], np.zeros_like(DW))[Y0_:Y1_, X0_:X1_] |= d + nz * rv.get('wobble', 20) < rv['w'] / 2
    else: RV[Y0_:Y1_, X0_:X1_] |= d + nz * rv.get('wobble', 20) < rv['w'] / 2
    print('river', rv.get('note', k_)[:40], 'px', int((d + nz * rv.get('wobble', 20) < rv['w'] / 2).sum()))
if CFG.get('rivers'):   # a river keeps off a level's dry ground by a ragged margin of new grass (it met it in a straight cut
    # along the level's edge); it still joins the levels' own water where that runs off their edge
    lw8 = DW.reshape(H8, 8, W8, 8).mean(axis=(1, 3)) > 0.5
    dry = fixed8 & ~lw8
    rn = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 73).normal(0, 1, (H8, W8)), 2); rn /= rn.std() or 1
    ok8 = (open8 & ~fixed8 & (ndimage.distance_transform_edt(~dry) + 1.2 * rn > CFG.get('river_margin', 3))) | lw8
    DW |= RV & np.kron(ok8, np.ones((8, 8), bool))
    for mg, rvm in RVm.items():
        ok8 = (open8 & ~fixed8 & (ndimage.distance_transform_edt(~dry) + (1.2 * rn if mg else 0) > mg)) | lw8
        DW |= rvm & np.kron(ok8, np.ones((8, 8), bool))
DW &= np.kron(open8 | fixed8, np.ones((8, 8), bool))

# ---- ground next to the blocks: 8 px tiles one by one ---------------------------------------------------------------
near = ndimage.binary_dilation(fixed8, iterations=8) & open8      # 2 cells
if CFG.get('fringe') == 'tone':               # (Edoras) a ragged limit, not a straight line 2 cells out from the level's edge
    nn = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 67).normal(0, 1, (H8, W8)), 1.5); nn /= nn.std()
    near &= ndimage.distance_transform_edt(~fixed8) + 2.2 * nn < 6
tb = np.zeros((H, W), bool)
tb[:, 1:] |= tone_at[:, 1:] != tone_at[:, :-1]; tb[:, :-1] |= tone_at[:, 1:] != tone_at[:, :-1]
tb[1:, :] |= tone_at[1:, :] != tone_at[:-1, :]; tb[:-1, :] |= tone_at[1:, :] != tone_at[:-1, :]
band8 = ndimage.binary_dilation(np.kron(tb, np.ones((4, 4), bool)), iterations=CFG.get('band_w', 3)) & open8 & ~near   # 'band_w' spots (Dunharrow 8: room for a smooth curve)
near |= ndimage.binary_dilation(np.kron(ndimage.binary_dilation(land, iterations=1) & ~land, np.ones((4, 4), bool)), iterations=1) & False
tone8 = np.kron(tone_at, np.ones((4, 4), int))
if CFG.get('near_follow'):                    # (Dunharrow) {tone: [lo, hi]}: the ground grown next to a level takes that tone where the
    _, (iy_, ix_) = ndimage.distance_transform_edt(~fixed8, return_indices=True)   # level's nearest edge spot is that colour (its
    gr_c = {}                                 # mean g - r in [lo, hi]): a level's green edge runs on green, not into a straight straw line
    def _grv(k):
        if k not in gr_c:
            q = tpx(k)[0].reshape(-1, 3).astype(np.float32) if isinstance(k, tuple) and isinstance(k[0], int) and k[0] in pixels else None
            gr_c[k] = None if q is None else (float((q[:, 1] - q[:, 0]).mean()), float(((q[:, 0] + q[:, 1]) / 2 - q[:, 2]).mean()))
        return gr_c[k]
    for tn_, rng_ in CFG['near_follow'].items():  # [lo, hi] of g - r, or (Pelennor Camps) [lo, hi, warm_lo, warm_hi]: also the
        lo_, hi_ = rng_[:2]; wl_, wh_ = (rng_[2:4] if len(rng_) > 3 else (-999, 999))   # warmth, so a bank's dark foot is not earth
        ti_ = tone_names.index(tn_); mf_ = np.zeros_like(near)
        for y, x in zip(*np.nonzero(near)):
            v = _grv(GA[iy_[y, x]][ix_[y, x]])
            if v is not None and lo_ <= v[0] <= hi_ and wl_ <= v[1] <= wh_: mf_[y, x] = True
        if len(rng_) > 3: mf_ = ndimage.binary_opening(mf_, iterations=1)   # no one-tile streaks off lone edge tiles
        tone8[mf_] = ti_; n_ = int(mf_.sum())
        print('near ground following the levels as', tn_, n_)
for ti, tn in enumerate(tone_names):
    t = tones[tn]
    for k in t['keys']: col_of.setdefault(k, col_votes[k].most_common(1)[0][0] if col_votes[k] else 0)
    spots = [(int(y), int(x)) for y, x in zip(*np.where(near & (tone8 == ti)))]
    gravel8.synth(GA, GB, GC, spots, t['keys'], t['src'], col_of, VOID, seed=5 + ti)
    for y, x in spots: GC[y][x] = col_of[GA[y][x]]

# the band between tones: drawn with the 8 px tiles of both, after the pool cells (below) so both sides are there
# ---- a pool of ground cells per tone, then whole cells for the open land -------------------------------------------
POOL = CFG.get('pool', 40)
pools = []
for ti, tn in enumerate(tone_names):
    t = tones[tn]
    A_ = [[VOID] * (POOL * 4) for _ in range(POOL * 4)]; B_ = [[VOID] * (POOL * 4) for _ in range(POOL * 4)]; C_ = [[1] * (POOL * 4) for _ in range(POOL * 4)]
    gravel8.synth(A_, B_, C_, [(y, x) for y in range(POOL * 4) for x in range(POOL * 4)], t['keys'], t['src'], col_of, VOID, seed=50 + ti)
    cells_ = sorted({tuple(A_[cy_ * 4 + k // 4][cx_ * 4 + k % 4] for k in range(16)) for cy_ in range(POOL) for cx_ in range(POOL)})
    pools.append(cells_); print('pool', tn, len(cells_))
Hc, Vc = collections.Counter(), collections.Counter()
for t in tones.values():
    h_, v_ = gravel8.pair_counts(t['src']); Hc.update(h_); Vc.update(v_)
allk = sorted({k for p in pools for c in p for k in c} | {GA[y][x] for y, x in zip(*np.where(near))})
ki = {k: i for i, k in enumerate(allk)}; nk = len(allk)
def lp(counter):
    M = np.full((nk, nk), 0.0)
    for (a, b_), n in counter.items():
        if a in ki and b_ in ki: M[ki[a], ki[b_]] += n
    M = (M + 0.05) / (M.sum(1, keepdims=True) + 0.05 * nk)
    return -np.log(M)
LH, LV = lp(Hc), lp(Vc)
PL = [np.array([[ki[c[k]] for k in range(16)] for c in p]) for p in pools]
use = [np.zeros(len(p)) for p in pools]
cellopen = open8.reshape(H, 4, W, 4).all((1, 3)) & ~(near | band8).reshape(H, 4, W, 4).any((1, 3))
prng = np.random.default_rng(CFG.get('seed', 3) + 7)
chosen = {}
for y in range(H):
    for x in range(W):
        if not cellopen[y, x]: continue
        ti = tone_at[y, x]; P = PL[ti]; cost = np.zeros(len(P))
        if x > 0 and (cellopen[y, x - 1] or land8[y * 4, x * 4 - 1]):
            for r in range(4): cost += LH[ki.get(GA[y * 4 + r][x * 4 - 1], 0), P[:, r * 4]]
        if y > 0 and (cellopen[y - 1, x] or land8[y * 4 - 1, x * 4]):
            for c in range(4): cost += LV[ki.get(GA[y * 4 - 1][x * 4 + c], 0), P[:, c]]
        if x + 1 < W and not cellopen[y, x + 1] and land8[y * 4, x * 4 + 4]:
            for r in range(4): cost += LH[P[:, r * 4 + 3], ki.get(GA[y * 4 + r][x * 4 + 4], 0)]
        if y + 1 < H and not cellopen[y + 1, x] and land8[y * 4 + 4, x * 4]:
            for c in range(4): cost += LV[P[:, 12 + c], ki.get(GA[y * 4 + 4][x * 4 + c], 0)]
        cost += 0.8 * np.sqrt(use[ti]) + prng.random(len(P)) * 1.5
        for (dy, dx) in ((0, -1), (-1, 0), (-1, -1), (-1, 1), (0, -2), (-2, 0)):
            j = chosen.get((y + dy, x + dx))
            if j is not None and j[0] == ti: cost[j[1]] += 1e6
        j = int(cost.argmin()); use[ti][j] += 1; chosen[(y, x)] = (ti, j)
        c = pools[ti][j]
        for k in range(16):
            yy, xx = y * 4 + k // 4, x * 4 + k % 4
            GA[yy][xx] = c[k]; GB[yy][xx] = VOID; GC[yy][xx] = col_of[c[k]]
# open 8 px spots not covered by a whole cell (land outline): 8 px tiles
rest = [(int(y), int(x)) for y, x in zip(*np.where(open8 & ~near & ~band8)) if not cellopen[y // 4, x // 4]]
for ti, tn in enumerate(tone_names):
    sp = [p for p in rest if tone8[p] == ti]
    gravel8.synth(GA, GB, GC, sp, tones[tn]['keys'], tones[tn]['src'], col_of, VOID, seed=90 + ti)
    for y, x in sp: GC[y][x] = col_of[GA[y][x]]

if band8.any():
    # inside the band the tone line runs at 8 px along a finer wobble; each side is drawn with its own tiles
    n8 = ndimage.gaussian_filter(np.random.default_rng(21).normal(0, 1, (H8, W8)), 2.5); n8 /= n8.std()
    sm = ndimage.gaussian_filter(np.kron(tone_at, np.ones((4, 4))).astype(np.float32), 3.0)
    fine = np.clip(np.round(sm + 0.35 * n8), 0, len(tone_names) - 1).astype(int)
    BN = CFG.get('band_noise')                    # [sigma, amount] (Edoras): a ragged line, the levels' own grass and earth
    if BN:                                        # mixing over a few tiles, instead of a smooth 8 px stair
        n9 = ndimage.gaussian_filter(np.random.default_rng(23).normal(0, 1, (H8, W8)), BN[0]); n9 /= n9.std()
        n8 = 0.5 * n8 + BN[1] * n9
    if any(SPECIAL(tn) for tn in CFG['tones']):
        # tones that are not neighbours in the list (Fangorn's floors): the mean of their numbers would be a third tone,
        # so each spot takes the one of its two strongest tones the same wobble picks
        t8 = np.kron(tone_at, np.ones((4, 4), int))
        ind = np.stack([ndimage.gaussian_filter((t8 == ti).astype(np.float32), CFG.get('band_sm', 3.0)) for ti in range(len(tone_names))])
        o = np.argsort(-ind, axis=0); t1, t2 = o[0], o[1]
        i1 = np.take_along_axis(ind, t1[None], 0)[0]; i2 = np.take_along_axis(ind, t2[None], 0)[0]
        fine = np.where(i2 - i1 + 0.7 * n8 * np.sign(t2 - t1) > 0, t2, t1)
    sp_all = sorted((int(y), int(x)) for y, x in zip(*np.where(band8)))
    for y, x in sp_all: GA[y][x] = VOID
    for ti, tn in enumerate(tone_names):
        sp = [p for p in sp_all if fine[p] == ti]
        gravel8.synth(GA, GB, GC, sp, tones[tn]['keys'], tones[tn]['src'], col_of, VOID, seed=77 + ti)
        for y, x in sp: GC[y][x] = col_of[GA[y][x]]
# ---- rivers redrawn at 8 px (Helm's Deep, 2026-12-04): a 'paths' tone laid by whole cells has stair-step banks, so its
# water is drawn again from a curve at 8 px (the same polyline, its width wobbling slowly), and spots it leaves go back to
# the tone it was laid 'with'; the fringe pass below then gives the banks the levels' own edge tiles
for ti, tn in enumerate(tone_names):
    t = CFG['tones'][tn]
    if 'paths' not in t or not t.get('redraw', True): continue   # 'redraw': false (a track of trodden grass): cells only
    yy8, xx8 = np.mgrid[:H8, :W8]; cx8, cy8 = (xx8 + 0.5) * 8, (yy8 + 0.5) * 8
    m8 = np.zeros((H8, W8), bool)
    for k_, pth in enumerate(t['paths']):
        pts = [((x - RX) - bx0 * 32, (y - RY) - by0 * 32) for x, y in pth['pts']]
        d = np.full((H8, W8), 1e9)
        for (ax, ay), (bx_, by_) in zip(pts[:-1], pts[1:]):
            vx, vy = bx_ - ax, by_ - ay; L2 = vx * vx + vy * vy or 1
            tt = np.clip(((cx8 - ax) * vx + (cy8 - ay) * vy) / L2, 0, 1)
            d = np.minimum(d, np.hypot(cx8 - (ax + tt * vx), cy8 - (ay + tt * vy)))
        n5 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 41 + k_).normal(0, 1, (H8, W8)), 10); n5 /= n5.std()
        m8 |= d + n5 * pth.get('wobble', 24) < pth['w'] / 2
    for ix, iy, irx, iry in t.get('islands', []):   # [x, y, rx, ry] layout px: dry ground left in the river (the Fords' eyot)
        ex, ey = ix - RX - bx0 * 32, iy - RY - by0 * 32
        n6 = ndimage.gaussian_filter(np.random.default_rng(CFG.get('seed', 3) + 53).normal(0, 1, (H8, W8)), 3); n6 /= n6.std()
        m8 &= ((cx8 - ex) / irx) ** 2 + ((cy8 - ey) / iry) ** 2 + 0.12 * n6 > 1
    m8 &= open8 & ~fixed8
    tk = set(tones[tn]['keys']); back_t = tone_names.index(t.get('with', tone_names[0]))
    wet = [(int(y), int(x)) for y, x in zip(*np.nonzero(m8))]
    dry_m = open8 & ~fixed8 & ~m8
    if t.get('dry_own'):                          # (Edoras' tracks share the earth patches' tiles) only this tone's own cells dry
        dry_m &= np.kron(tone_at == ti, np.ones((4, 4), bool))
    dry = [(int(y), int(x)) for y, x in zip(*np.nonzero(dry_m)) if GA[y][x] in tk]
    for y, x in wet + dry: GA[y][x] = VOID
    gravel8.synth(GA, GB, GC, dry, tones[tone_names[back_t]]['keys'], tones[tone_names[back_t]]['src'], col_of, VOID, seed=131 + ti)
    gravel8.synth(GA, GB, GC, wet, tones[tn]['keys'], tones[tn]['src'], col_of, VOID, seed=137 + ti)
    for y, x in wet + dry: GC[y][x] = col_of[GA[y][x]]
    print('river', tn, 'water spots', len(wet), 'dried', len(dry))
# ---- earth meets grass (tones with "outside", Fangorn 2026-12-04): the strip where they touch is drawn again from both
# tones' tiles and the in-between tiles the levels use where their earth meets their grass (tiles seen next to both), so
# the forest floor ends in the game's own ragged fringe, not a hard 8 px line
if any(SPECIAL(tn) for tn in CFG['tones']):
    ek = set().union(*[set(tones[tn]['keys']) for tn in tone_names if SPECIAL(tn)])
    gk_ = set().union(*[set(tones[tn]['keys']) for tn in tone_names if not SPECIAL(tn)])
    srcs = [src8(L) for L in levels]; Hc, Vc = gravel8.pair_counts(srcs)
    nbr = collections.defaultdict(set)
    for (a, b_), n in list(Hc.items()) + list(Vc.items()):
        if n >= 2: nbr[a].add(b_); nbr[b_].add(a)
    mid = {k for k in nbr if k not in ek and k not in gk_ and nbr[k] & ek and nbr[k] & gk_ and not tpx(k)[1].any() and k in col_of
           and (col_of[k] & 7) == 0}
    gcache = {}
    def isgrass(q):                              # mean colour green (blue water is not grass)
        return bool(q[:, 1].mean() > q[:, 0].mean() * 1.08 and q[:, 2].mean() < q[:, 1].mean() + 12)
    if CFG.get('fringe') == 'tone':               # (Edoras, 2026-12-05) Rohan's grass is straw gold, not green: a spot reads as grass
        def tmean(ks):                            # when its colour is nearer the grass tiles' mean than the earth tiles'
            q = [tpx(k)[0][~tpx(k)[1]].reshape(-1, 3).astype(np.float32) for k in ks]
            return np.concatenate([v for v in q if len(v)]).mean(0)
        g_ref, e_ref = tmean(gk_), tmean(ek)
        def isgrass(q):
            m = q.reshape(-1, 3).astype(np.float32).mean(0)
            return bool(((m - g_ref) ** 2).sum() < ((m - e_ref) ** 2).sum() and m[2] < m[1] + 12)
        print('fringe by tone colour: grass', g_ref.round(), 'earth', e_ref.round())
    def greenish(k):                              # a tile that reads as grass, else earth
        if k not in gcache:
            im, tr = tpx(k); q = im[~tr].reshape(-1, 3).astype(np.float32)
            gcache[k] = None if not len(q) else isgrass(q)
        return gcache[k]
    cls = [[greenish(GA[y][x]) if isinstance(GA[y][x], tuple) and GA[y][x] != VOID and isinstance(GA[y][x][0], int) else None
            for x in range(W8)] for y in range(H8)]
    if CFG.get('fringe') == 'tone':               # the region's own ground: grass or earth by which tone's tiles it is (a straw
        for y in range(H8):                       # tile with a dark tuft is still grass)
            for x in range(W8):
                k = GA[y][x]
                if k in gk_ and k not in ek: cls[y][x] = True
                elif k in ek and k not in gk_: cls[y][x] = False
    isE = np.array([[v is False for v in r] for r in cls]); isG = np.array([[v is True for v in r] for r in cls])
    strip = ndimage.binary_dilation(isE, iterations=1) & ndimage.binary_dilation(isG, iterations=1) & (open8 | (fixed8 if CFG.get('fringe') == 'tone' else False)) & ~(near & ~(CFG.get('fringe') == 'tone'))
    if CFG.get('fringe') == 'tone':               # (Edoras) the ground grown next to a level gets the same edge, and so does the
        rim = fixed8 & ndimage.binary_dilation(open8 & ~fixed8, iterations=2)   # level's own plain ground in its outer 2 tiles
        plain = np.array([[GA[y][x] in (gk_ | ek) and isinstance(GB[y][x], tuple) and GB[y][x][0] == BLANK and (GC[y][x] & 7) == 0 for x in range(W8)] for y in range(H8)])
        strip &= ~fixed8 | (rim & plain)
    # The levels draw that fringe with lower and upper tiles shaped to the edge (a grass lip laid over the earth). Each
    # edge spot here takes the tiles of a spot in the levels with the same shape round it (which of its 8 neighbours
    # read as grass, which as earth), the one that best continues its left and upper neighbours.
    def comp_green(a, b_):
        im, tr = tpx(a); im = im.copy()
        if b_ is not None and b_[0] != BLANK:
            ib, tb = tpx(b_); im[~tb] = ib[~tb]
        return isgrass(im.reshape(-1, 3).astype(np.float32))
    bank = collections.defaultdict(list); sAB = []; bank4 = collections.defaultdict(list)
    BANK_OK = None
    if CFG.get('bank_cols'):                      # (Helm's Deep) edge tiles only in the tones' own colours: no torch-light rings as banks
        okc = set().union(*[tones[tn]['cols'] for tn in tone_names])
        def BANK_OK(k):
            im, tr = tpx(k); q = im[~tr].reshape(-1, 3).astype(int)
            grey = (np.abs(q[:, 0] - q[:, 2]) < 10) & (np.abs(q[:, 1] - q[:, 2]) < 10) & (q.mean(1) > 70)   # rubble stone
            if CFG.get('bank_no_red') is not None and ((q[:, 0] - q[:, 1]) > CFG['bank_no_red']).any(): return False   # (Pelargir 2026-12-13) no plank bits
            return not grey.any() and all(tuple(int(u) for u in v) in okc for v in q)
    for L in levels:
        g = grids[L]; h8, w8 = len(g) * 4, len(g[0]) * 4
        A_ = [[None] * w8 for _ in range(h8)]; B_ = [[None] * w8 for _ in range(h8)]; C_ = [[0] * w8 for _ in range(h8)]
        for y, row in enumerate(g):
            for x, c in enumerate(row):
                for k in range(16): A_[y * 4 + k // 4][x * 4 + k % 4] = c[0][k]; B_[y * 4 + k // 4][x * 4 + k % 4] = c[1][k]; C_[y * 4 + k // 4][x * 4 + k % 4] = c[2][k]
        ok = [[((C_[y][x] & 7) == 0 or (BANK_OK and (C_[y][x] & 7) not in (1, 2))) and not tpx(A_[y][x])[1].any() and (B_[y][x][0] == BLANK or tpx(B_[y][x])[1].any())
               for x in range(w8)] for y in range(h8)]
        lab = [[comp_green(A_[y][x], B_[y][x]) if ok[y][x] else None for x in range(w8)] for y in range(h8)]
        for y in range(1, h8 - 1):
            for x in range(1, w8 - 1):
                m = tuple(lab[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                if None in m or len(set(m)) == 1: continue
                if BANK_OK and not (BANK_OK(A_[y][x]) and (B_[y][x][0] == BLANK or BANK_OK(B_[y][x]))): continue
                bank[m].append((A_[y][x], B_[y][x]))
                if BANK_OK: bank4[(m[1], m[3], m[4], m[5], m[7])].append((A_[y][x], B_[y][x]))
        sAB.append([[(A_[y][x], B_[y][x]) for x in range(w8)] for y in range(h8)])
    Hc2, Vc2 = gravel8.pair_counts(sAB)
    labR = np.where(isG, 1, np.where(isE, 0, -1))
    rng_e = np.random.default_rng(61); n_e = n_b = 0
    edge = [(int(y), int(x)) for y, x in zip(*np.where(strip)) if 0 < y < H8 - 1 and 0 < x < W8 - 1]
    for y, x in sorted(edge):
        m = labR[y - 1:y + 2, x - 1:x + 2]
        if (m < 0).any() or (m == m[1, 1]).all(): continue
        cand = bank.get(tuple(bool(v) for v in m.reshape(-1)))
        if not cand and BANK_OK:                  # (Helm's Deep) no spot of that exact shape: one with the same four sides
            f_ = [bool(v) for v in m.reshape(-1)]; cand = bank4.get((f_[1], f_[3], f_[4], f_[5], f_[7]))
        if not cand: continue
        cs = sorted(set(cand))
        sc = np.array([(Hc2[((GA[y][x - 1], GB[y][x - 1]), c)] + 1) * (Vc2[((GA[y - 1][x], GB[y - 1][x]), c)] + 1) * (cand.count(c) ** 0.5)
                       for c in cs], np.float64)
        c = cs[rng_e.choice(len(cs), p=sc / sc.sum())]
        GA[y][x], GB[y][x] = c; col_of.setdefault(c[0], col_votes[c[0]].most_common(1)[0][0]); GC[y][x] = col_of[c[0]]
        n_e += 1; n_b += c[1][0] != BLANK
    print('earth edge spots', n_e, 'with an upper fringe', n_b, 'edge shapes known', len(bank))
# ---- shores where water runs off a block ---------------------------------------------------------------------------
skeys = [k for k in src_count if all(tuple(int(u) for u in v) in set().union(*[t['cols'] for t in tones.values()]) | SH for v, tr in [tpx(k)] for v in v[~tr])] if False else None
grav_col = set().union(*[t['cols'] for t in tones.values()])
SHORE_COL = collections.Counter()
for L in levels:
    for row in grids[L]:
        for c in row:
            im, tr = cell_img(c, pixels, rgb)
            if not tr.any() or tr.all(): continue
            nb = ndimage.binary_dilation(tr, iterations=2)
            for v in im[nb & ~tr]: SHORE_COL[tuple(int(u) for u in v)] += 1
OK_COL = grav_col | {k for k, n in SHORE_COL.items() if n >= 40}
if CFG.get('shore_plain'): OK_COL = set().union(*[tones[tn]['cols'] for tn in CFG['shore_plain']])   # (Harlond 2026-12-13) [tone names] lips of those tones' colours only: the quay's stone edge and the pier's planks drew
                                             # long grey and brown stripes along a new shore
def key_ok(k):
    im, tr = tpx(k)
    landpx = im[~tr]
    if not CFG.get('shore_green') and any(int(v[1]) > int(v[0]) + 6 for v in landpx): return False   # (Fangorn: the levels' own grassy lips)
    if CFG.get('shore_lum_hi') and len(landpx) and (landpx.mean(1) > CFG['shore_lum_hi']).any(): return False   # (Anduin) no bits of the levels' white boulders in a bank
    if CFG.get('shore_plain') and len(landpx):   # (Harlond) and mostly the straw's own yellow-green: no planks (red over green), no grey stone
        q_ = landpx.astype(int)
        if ((q_[:, 1] > q_[:, 2] + 35) & (q_[:, 0] < q_[:, 1] + 30)).mean() < 0.8: return False
    return all(tuple(int(u) for u in v) in OK_COL for v in landpx)
skeys = [k for k in src_count if key_ok(k)]
for k in skeys: col_of.setdefault(k, col_votes[k].most_common(1)[0][0])
fixed_for_shore = ~open8
# the shore's dark lip is any colour the plain ground does not use; where the forest earth is a tone of its own
# (Fangorn), the levels' rocky brown lips share colours with it, so only the grass counts as plain ground there
rim_base = set().union(*[tones[tn]['cols'] for tn in tone_names if not SPECIAL(tn)]) if CFG.get('shore_green') else grav_col
n8 = shore8.synth(GA, GB, GC, DW, fixed_for_shore, pixels, rgb, skeys, col_of, rim_base, lip=CFG.get('lip', 1.5), shape=CFG.get('shape', 20.0))
print('shore tiles', n8)

# ---- roads: paved ways copied from the game's own road (straight stretches of the Flooded Field's road, given as
# source rects [level, x0, y0, x1, y1] in 8 px spots), laid down the road's polyline (region px, y going down) piece by
# piece. Each region row takes one source row, centred on the path; the path only steps sideways every second row so
# the slabs (16 px tall) stay whole, and a road that slants is a staircase of pieces like the game's own road. Only the
# source's paving is copied (its plain gravel is left to the ground already there), so the edges break up like the
# source's do. Paving goes only on plain open ground (new ground, or the plain margin of a block), never on water.
road8 = np.zeros((H8, W8), bool)
if CFG.get('roads'):
    gk = set().union(*[t['keys'] for t in tones.values()])
    plain8 = np.array([[(not fixed8[y, x] and open8[y, x]) or (fixed8[y, x] and GA[y][x] in gk and GB[y][x][0] == BLANK and GC[y][x] == 0)
                        for x in range(W8)] for y in range(H8)])
    plain8 &= ~DW.reshape(H8, 8, W8, 8).any(axis=(1, 3))
    pieces = []
    for Ls, x0, y0, x1, y1 in CFG['road_src']:
        sA = src8(Ls); pieces.append([[sA[y][x] for x in range(x0, x1)] for y in range(y0, y1)])
    # keep a tile only if it is paving: not plain gravel, no see-through pixels (they'd show the backdrop), and seen at
    # least twice in the pieces (one-off bits at a piece's edge are a rock or a crack, not road); then drop rows
    # with less than 4 paving tiles (a gap in the source road would be a gap in ours)
    seen = collections.Counter(t for pc in pieces for r in pc for t in r)
    def pave(t): return t is not None and t not in gk and seen[t] >= 2 and not (pix(pixels[t[0]]) == 0).any()
    pieces = [[[t if pave(t) else None for t in r] for r in pc] for pc in pieces]
    pieces = [[r for r in pc if sum(t is not None for t in r) >= 4] for pc in pieces]
    def flip(pc): return [[(t[0], t[1] ^ 0x400) if t else None for t in r[::-1]] for r in pc]
    pieces += [flip(pc) for pc in pieces]
for ri, rd in enumerate(CFG.get('roads', [])):
    rng_ = np.random.default_rng(300 + ri)
    pts = np.array(rd['pts'], float) / 8
    assert all(b[1] > a[1] for a, b in zip(pts[:-1], pts[1:])), ('road', ri, 'must run down the map')
    ys = np.arange(int(pts[0][1]), int(pts[-1][1]))
    xc = np.interp(ys + 0.5, pts[:, 1], pts[:, 0])
    n = 0; pc = None; r = 0; last = -1; cx = None
    for k, y in enumerate(ys):
        if pc is None or r >= len(pc):
            j = rng_.integers(len(pieces))
            while j == last or j % (len(pieces) // 2) == last % (len(pieces) // 2) and len(pieces) > 2: j = rng_.integers(len(pieces))
            last = j; pc = pieces[j]; r = 0
        if cx is None or r % 2 == 0: cx = int(round(xc[k]))
        row = pc[r]; x0 = cx - len(row) // 2; r += 1
        if not (0 <= y < H8): continue
        for i, t in enumerate(row):
            x = x0 + i
            if t is None or t in gk or not (0 <= x < W8) or not plain8[y, x]: continue
            GA[y][x] = t; GB[y][x] = VOID; GC[y][x] = col_of.get(t, 0) & ~7 if col_of.get(t, 0) & 7 else col_of.get(t, 0)
            road8[y, x] = True; n += 1
    print('road', ri, 'spots', n)

# ---- cliffs: the region's outline walled by the game's own crags (Tower Base's west map edge: dark jagged rock units
# stacked down the edge). A cliff config copies a source strip [level, x0, y0, x1, y1] (8 px spots, rows cycling)
# along one side of the land: 'w' / 'e' strips run down the side, the strip's outer column on the land's outermost spot,
# held at one x for 'hold' rows so whole crags stay whole (the outline steps like the game's own edges); 'n' lays the
# strip's rows across the top as a row of crag units. 'flip' mirrors the strip (east side). 'gaps' = [a, b] px ranges
# along the side left open (a road leaving the region). Spots past the cliff become void; blocks and roads are kept.
cliff8 = np.zeros((H8, W8), bool)
def lvl8(L):
    g = grids[L]; h, w = len(g) * 4, len(g[0]) * 4
    return [[[g[y // 4][x // 4][i][(y % 4) * 4 + x % 4] for x in range(w)] for y in range(h)] for i in (0, 1, 2)]
for cf in CFG.get('cliffs', []):
    L, x0, y0, x1, y1 = cf['src']; sA, sB, sC = lvl8(L)
    piece = [[(sA[y][x], sB[y][x], sC[y][x]) for x in range(x0, x1)] for y in range(y0, y1)]
    if cf.get('flip'): piece = [[((a[0], a[1] ^ 0x400), (b[0], b[1] ^ 0x400), c) for a, b, c in r[::-1]] for r in piece]
    PH, PW = len(piece), len(piece[0]); hold = cf.get('hold', PH); side = cf['side']
    land_ = np.array([[t != VOID for t in r] for r in GA])
    def put(y, x, t):
        if not (0 <= y < H8 and 0 <= x < W8) or road8[y, x] or (fixed8[y, x] and land_[y, x] and not cliff8[y, x]): return
        a, b, c = t; GA[y][x] = a; GB[y][x] = b if b[0] != BLANK else VOID; GC[y][x] = c; cliff8[y, x] = True
    gaps = cf.get('gaps', [])
    if side in ('w', 'e'):
        rows = [y for y in range(H8) if land_[y].any()]
        for i0 in range(0, len(rows), hold):
            run = rows[i0:i0 + hold]
            xs = [np.nonzero(land_[y])[0] for y in run]
            xe = max(v[0] for v in xs) if side == 'w' else min(v[-1] for v in xs)   # on land in every row of the run
            layers = cf.get('layers', 1)                  # strips piled outward, each half a strip lower: a crag band
            for k, y in enumerate(run):
                if any(a <= y * 8 < b for a, b in gaps): continue
                for li in range(layers - 1, -1, -1):
                    r = piece[(i0 + k + li * PH // 2) % PH]; off = li * (PW - 1)
                    for i, t in enumerate(r):
                        put(y, xe - off + i if side == 'w' else xe + off - (PW - 1) + i, t)
                xo = xe - (layers - 1) * (PW - 1) if side == 'w' else xe + (layers - 1) * (PW - 1)
                beyond = range(0, xo) if side == 'w' else range(xo + 1, W8)
                for x in beyond:
                    if not fixed8[y, x] and not road8[y, x]: GA[y][x] = VOID; GB[y][x] = VOID; GC[y][x] = 1
    else:
        cols = [x for x in range(W8) if land_[:, x].any()]
        for i0 in range(0, len(cols), PW):
            run = cols[i0:i0 + PW]
            if any(a <= run[0] * 8 < b for a, b in gaps): continue
            ye = min(np.nonzero(land_[:, x])[0][0] for x in run)
            for k, x in enumerate(run):
                for j in range(PH): put(ye + j, x, piece[j][k % PW])
                for y in range(0, ye):
                    if not fixed8[y, x]: GA[y][x] = VOID; GB[y][x] = VOID; GC[y][x] = 1
    print('cliff', side, int(cliff8.sum()))

for y, x, bt, cv in overlay:
    if bt[0] != BLANK: GB[y][x] = bt
    if cv is not None: GC[y][x] = cv

# ---- walkfix: blocked spots in these px rects that are plain ground (blank B, an A tile that is walkable >90% of the
# time elsewhere) become walkable. Clears leftover map-edge collision (e.g. beside Orthanc, where the Tower Base map
# ended), without touching walls, props or anything with an upper layer.
if CFG.get('walkfix'):
    use = collections.defaultdict(collections.Counter)
    for y in range(H8):
        for x in range(W8):
            if GB[y][x][0] in (BLANK,) or GB[y][x] == VOID: use[GA[y][x]][GC[y][x] & 7] += 1
    walk = {k for k, c in use.items() if sum(c.values()) >= 50 and c[0] > 0.9 * sum(c.values())}
    nfix = 0
    for x0, y0, x1, y1 in CFG['walkfix']:
        for y in range(max(0, y0 // 8), min(H8, y1 // 8)):
            for x in range(max(0, x0 // 8), min(W8, x1 // 8)):
                if GC[y][x] & 7 in (1, 2) and (GB[y][x][0] == BLANK or GB[y][x] == VOID) and GA[y][x] in walk:
                    GC[y][x] = 0; nfix += 1
    print('walkfix', nfix)
# ---- (Cirith Ungol 2026-12-12) framefix: px rects where the level's frame (collision 2, the ring round a map's edge) is
# cleared whatever its tiles: the Cirith levels' cells are nearly all drawn once, so walkfix's 'walkable elsewhere' test
# never passes there. Keep these rects thin, along the edge across an opening only.
nff = 0
for x0, y0, x1, y1 in CFG.get('framefix', []):
    for y in range(max(0, y0 // 8), min(H8, y1 // 8)):
        for x in range(max(0, x0 // 8), min(W8, x1 // 8)):
            if GC[y][x] & 7 == 2: GC[y][x] &= ~7; nff += 1
if CFG.get('framefix'): print('framefix', nff)
# ---- open: px rects made plain walkable ground by hand (tiles copied from just below, upper layer removed, walkable): a gap in a fence or
# a map's edge where a road goes through (the Campsite's south fence across its road).
for x0, y0, x1, y1, *how in CFG.get('open', []):
    for y in range(max(0, y0 // 8), min(H8, y1 // 8)):
        for x in range(max(0, x0 // 8), min(W8, x1 // 8)):
            # ground: the same spot's tiles one rect height below (default), above ('up') or one rect width right ('right')
            k = (y1 - y0) // 8 * (-1 if how == ['up'] else 0 if how == ['right'] else 1); j = (x1 - x0) // 8 if how == ['right'] else 0
            sy, sx = min(H8 - 1, max(0, y + k)), min(W8 - 1, x + j)
            GA[y][x] = GA[sy][sx]; GB[y][x] = VOID; GC[y][x] = GC[sy][sx] & ~7

# ---- (Anorien 2026-12-07) "ground_walkable": the new ground is plain walkable ground everywhere (no upper tile, not a
# cliff piece): the beacon levels use their straw and earth tiles on blocked cliff tops too, so the tiles' voted walk kind
# made the plain a maze of blocked specks
if CFG.get('pale_clean'):                         # (Anorien) flat pale stone tiles (the stairs' wall tops) dropped on the new ground by the
    nP = 0; rng_p = np.random.default_rng(83)     # edge passes: each takes a tile of the tone there instead
    for y in range(H8):
        for x in range(W8):
            k = GA[y][x]
            if fixed8[y, x] or not isinstance(k, tuple) or k == VOID or not isinstance(k[0], int): continue
            if not (GB[y][x] == VOID or GB[y][x][0] == BLANK): continue
            if (tpx(k)[0].mean(-1) > 150).sum() < CFG['pale_clean']: continue
            keys = tones[tone_names[tone8[y, x]]]['keys']
            if not keys: continue
            nk = keys[rng_p.integers(len(keys))]; GA[y][x] = nk; col_of.setdefault(nk, col_votes[nk].most_common(1)[0][0]); GC[y][x] = col_of[nk]; nP += 1
    print('pale_clean', nP)
if CFG.get('ground_walkable'):
    nw = 0
    for y in range(H8):
        for x in range(W8):
            if not fixed8[y, x] and GA[y][x] != VOID and (GB[y][x] == VOID or GB[y][x][0] == BLANK) and not cliff8[y, x] and GC[y][x] & 7:
                GC[y][x] &= ~7; nw += 1
    print('ground_walkable', nw)

# ---- save + pictures ------------------------------------------------------------------------------------------------
GB = [[(t if t != VOID else (BLANK, 0)) for t in row] for row in GB]
info = dict(name=CFG['name'], W=int(W), H=int(H), origin_cell=[int(bx0), int(by0)], blocks=[dict(name=b['name'], x=int(b['x']), y=int(b['y']), w=int(b['w']), h=int(b['h'])) for b in blocks])
extra = dict(tone_at=tone_at, tone_names=tone_names) if any(SPECIAL(tn) for tn in CFG['tones']) else {}
if CFG.get('rivers'):                         # where the water is (the levels' own and the rivers): mountains.py leaves it open
    extra['water8'] = DW.reshape(H8, 8, W8, 8).mean(axis=(1, 3)) > 0.5
pickle.dump(dict(info, GA=GA, GB=GB, GC=GC, land=land, road=road8, **extra), open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump(info, open(os.path.join(out, 'region.json'), 'w'), indent=1)
build.BLANK = BLANK
rgb_v = rgb.copy(); rgb_v[::16] = (70, 104, 118)
img = build.render(GA, GB, pixels, rgb_v, 0, 0, W8, H8).clip(0, 255).astype(np.uint8)
Image.fromarray(img).save(os.path.join(out, 'region.png'))
print('done', W, H, 'metas A', len({tuple(GA[y * 4 + k // 4][x * 4 + k % 4] for k in range(16)) for y in range(H) for x in range(W)}))
