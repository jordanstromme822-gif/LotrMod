"""Stamp pieces of the game's own art from other levels into a region (Isengard's forge yard, 2026-12-01).

python3 tools/region/stamps.py ROM MTN_DIR CONFIG.json OUT_DIR [PROPS_DIR]

Another level's pieces use another tileset and palette, so (like the mountains, tools/region/mountains.py) they are drawn
by the page over the game's picture: each 8 px spot a piece covers gets the region's 'key' tile and is blocked, and the
page's layer (recomp/playroom/mountain-layer.js) draws the piece's pixels there (rock atlas, RGBA) over the region's own
ground tile that was there (ground atlas, drawn with the live palette). Heroes, enemies and effects stay in front; every
spot a piece covers is blocked, so a hero's feet are never inside a piece and nothing needs to be drawn over them.

A piece is a prop found by tools/region/props_scan.py in its level (LEVELS=n) or a hand cut. Pixels of the source
level's ground are cut away: for each lower-layer tile, the source ground tile (any flip) that matches most of its pixels
says which pixels are ground (they show the region's ground instead), so shadows and the piece itself stay. Specks of
2 pixels or fewer left over from the cut are dropped. Colours come from the page's lore palettes
(recomp/playroom/lore-colors-v247.json) when the level's palette has one, else from the ROM.

CONFIG: {"sources": {"52": "props52.pkl" (in PROPS_DIR; "" = hand cuts only), ...}, "cuts": {"name": [level, x0, y0, x1, y1] (8 px spots, end excluded)},
"place": [[level, prop index or cut name, x, y, "note"], ...] (region px of the piece's top-left; the piece moves to the
nearest spot within "nudge" px (default 64) where it and one spot round it are plain ground, clear of the others),
"vents": [[x, y] steam or [x, y, 1] smoke, ...] (extra plumes for the layer), "piece_vents": {"level/piece":
[[dx, dy(, 1)], ...]} (plumes from every placed copy of a piece, px from its top-left), "lore": "path to lore-colors json", "tileset_level": the level whose tileset the region's ground uses (default 51),
"source_opts": {"100": {"drop_rows": [14], "b_empty": 994}} (a level whose ground is painted: A tiles in those palette rows
are ground and dropped, the rest drawn whole; B tile b_empty is nothing; "soft_green": n keeps the pixels of dropped tiles
that aren't green (G over R and B by more than n), so a tree's foot painted into the grass stays)}. A cut may end with options {"key": 1, "tol": n}
(also drop pixels coloured like the dropped rows) "clear": [[x0, y0, x1, y1] px, ...] and "sat": f (colour kept, 0 grey .. 1 as is), "dim": f (brightness), "tight": 1 (copies may touch other pieces, for a grove),
"any": 1 (may stand on blocked ground, not only plain walkable ground: Helm's Deep's cave mouth in the Deep),
"degreen": [[x0, y0, x1, y1] px, ...], "roots": y px (below it keep light groups, their outline and solid shadow only: no thin dark cracks), "flip": 1 (mirrored), "nodrop": 1 (keep the dropped rows in this cut) with "poly": [[x, y], ...] px (keep only
inside this hand outline: a tent painted into the straw). A cut may also be {"compose": [[cut, dx, dy], ...], "tight": 1}: copies of other cuts
drawn back to front (by their foot) into one piece, a grove ("over": 1 lets it cover the plain's scattered debris). "bright": lum (keep only light groups of "min" px or more and their dark outline below "outline").

OUT_DIR gets MTN_DIR's files with the new region.pkl, mountains.bin, mountains-rock.png, mountains-ground.png and
mountains.json, plus stamps.json (what went where) and pieces.png (every placed piece on a grey backdrop at 2x).
"""
import collections, json, os, pickle, shutil, struct, sys, zlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'join')); sys.path.insert(0, os.path.join(HERE, '..', 'siege'))
from cells import load
from build import pix
from romlib import Rom

rom_path, mdir, cfg_path, out = sys.argv[1:5]
pdir = sys.argv[5] if len(sys.argv) > 5 else '.'
C = json.load(open(cfg_path))
os.makedirs(out, exist_ok=True)
for f in os.listdir(mdir):
    if f not in ('region.pkl', 'region.png'): shutil.copy(os.path.join(mdir, f), os.path.join(out, f))
R = pickle.load(open(os.path.join(mdir, 'region.pkl'), 'rb'))
GA, GB, GC = R['GA'], R['GB'], R['GC']
H8, W8 = len(GA), len(GA[0])
info = json.load(open(os.path.join(mdir, 'mountains.json')))
raw = zlib.decompress(open(os.path.join(mdir, 'mountains.bin'), 'rb').read())
assert raw[:4] == b'MTN1'
mw, mh = struct.unpack('<HH', raw[4:8]); n = mw * mh
assert (mw, mh) == (W8, H8)
RK = np.frombuffer(raw[8:8 + 2 * n], '<u2').copy(); GR = np.frombuffer(raw[8 + 2 * n:8 + 4 * n], '<u2').copy()
SH = np.frombuffer(raw[8 + 4 * n:8 + 5 * n], 'u1').copy()
rock_img = np.array(Image.open(os.path.join(mdir, 'mountains-rock.png')).convert('RGBA'))
ground_img = np.array(Image.open(os.path.join(mdir, 'mountains-ground.png')).convert('RGBA'))
def atlas_tiles(img, cnt):
    return [img[(i >> 6) * 8:(i >> 6) * 8 + 8, (i & 63) * 8:(i & 63) * 8 + 8].copy() for i in range(cnt)]
rocks = atlas_tiles(rock_img, info['rock']); grounds = atlas_tiles(ground_img, info['ground'])
grows = list(info['ground_rows'])
rock_key = {t.tobytes(): i for i, t in enumerate(rocks)}
ground_key = {(t[:, :, 0].tobytes(), grows[i]): i for i, t in enumerate(grounds)}

# the region's key tile and the blocked walking value its spots use
kc = collections.Counter((GA[y][x], GC[y][x]) for y in range(0, H8, 7) for x in range(0, W8, 7) if GR[y * W8 + x] not in (0, 0xFFFD, 0xFFFE, 0xFFFF))
(KEY, KBLOCK), _ = kc.most_common(1)[0]
print('key tile', KEY, 'blocked', KBLOCK)

# the region's own tiles (Isengard: the Flooded Field tileset) for the ground under each piece
RR = Rom(rom_path)
FF_TS = RR.entry(C.get('tileset_level', 51))[14]   # "tileset_level": the region's own tileset (Helm's Deep: 46)
from cells import rom_tiles
_ff = {}
def ff_tile(t):
    if t not in _ff: _ff[t] = pix(rom_tiles(RR, FF_TS, [t])[0])   # (a tileset whose empty tile is not 0 swaps ids)
    return _ff[t]

lore = {}
if C.get('lore'):
    for a, h in json.load(open(C['lore']))['pals']:
        lore[int(a, 16)] = np.array(struct.unpack('<256H', bytes.fromhex(h)))
def conv(c):
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return [(r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)]

def flip(p, a):
    if a & 0x400: p = p[:, ::-1]
    if a & 0x800: p = p[::-1]
    return p

# ---- sources -----------------------------------------------------------------------------------------------------
SRC = {}
for lv_s, props_path in C['sources'].items():
    L = int(lv_s)
    _, lv, rgb, grids, pixels = load(rom_path, [L])
    palad = RR.entry(L)[15]
    if palad in lore: rgb = np.array([conv(int(c)) for c in lore[palad]])
    g = grids[L]
    gc = collections.Counter()
    for row in g:
        for c in row:
            for k in range(16):
                if c[1][k][0] == 0 and c[2][k] == 0: gc[c[0][k]] += 1
    ground = {k for k, m in gc.items() if m >= 6}
    glayer = 0
    if not ground:   # levels that draw their ground on the upper layer (Mordor's 26-28): its common walkable tiles
        gc = collections.Counter(c[1][k] for row in g for c in row for k in range(16) if c[1][k][0] != 0 and c[2][k] == 0)
        ground = {k for k, m in gc.items() if m >= 6}; glayer = 1
    gv = []
    for t in ground:
        p = flip(pix(pixels[t[0]]), t[1])
        for q in (p, p[:, ::-1], p[::-1], p[::-1, ::-1]): gv.append((t[1] >> 12, q))
    props = pickle.load(open(os.path.join(pdir, props_path), 'rb')) if props_path else []
    h8, w8 = len(g) * 4, len(g[0]) * 4
    def grid8(layer, g=g):
        return [[g[y // 4][x // 4][layer][(y % 4) * 4 + x % 4] for x in range(w8)] for y in range(h8)]
    so = C.get('source_opts', {}).get(lv_s, {})
    soft = so.get('soft_green')   # keep the pixels of dropped tiles that aren't grass green (by more than this): a tree's foot
    SRC[L] = dict(soft=soft, drop=so.get('drop_rows'), bempty=so.get('b_empty', -1), rgb=rgb, pixels=pixels, gv=gv, glayer=glayer, props=props, A=grid8(0), B=grid8(1), C=grid8(2), palad=palad)
    print('source', L, 'palette', hex(palad), 'lore' if palad in lore else 'rom', 'ground tiles', len(ground), 'on layer', 'AB'[glayer], 'props', len(props))

def ground_mask(S, a):
    p = flip(pix(S['pixels'][a[0]]), a[1]); r = a[1] >> 12
    best, bn = None, 0
    for row, q in S['gv']:
        if row != r: continue
        m = int((q == p).sum())
        if m > bn: bn, best = m, q
    if best is None or bn < 16: return np.zeros((8, 8), bool)
    return best == p

def piece(L, key):
    """RGBA picture of a piece (8 px spots, None = nothing) and its spot grid."""
    S = SRC[L]
    if isinstance(key, str) and isinstance(C['cuts'][key], dict):   # {"compose": [[cut, dx, dy], ...]}: copies drawn back to front
        parts = [(piece(L, k), dx, dy) for k, dx, dy in C['cuts'][key]['compose']]
        W = max(dx + p.shape[1] for p, dx, dy in parts); H = max(dy + p.shape[0] for p, dx, dy in parts)
        W, H = -(-W // 8) * 8, -(-H // 8) * 8
        out = np.zeros((H, W, 4), np.uint8)
        for p, dx, dy in sorted(parts, key=lambda q: q[2] + q[0].shape[0]):
            m = p[:, :, 3] > 0; out[dy:dy + p.shape[0], dx:dx + p.shape[1]][m] = p[m]
        return out
    if isinstance(key, int):
        p = S['props'][key]; A, B = p['A'], p['B']; opt = {}
    else:
        L2, x0, y0, x1, y1 = C['cuts'][key][:5]; assert L2 == L
        opt = C['cuts'][key][5] if len(C['cuts'][key]) > 5 else {}
        A = [[S['A'][y][x] for x in range(x0, x1)] for y in range(y0, y1)]
        B = [[S['B'][y][x] for x in range(x0, x1)] for y in range(y0, y1)]
    h, w = len(A), len(A[0])
    img = np.zeros((h * 8, w * 8, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            s = img[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
            a = A[y][x]
            if a is not None and S['drop'] is not None:   # a level whose ground is painted art (Rohan's grass): drop its ground rows
                r = a[1] >> 12; p = flip(pix(S['pixels'][a[0]]), a[1]); col = S['rgb'][r * 16 + p]
                if opt.get('nodrop') or (r not in S['drop'] and r not in opt.get('drop', [])):
                    s[:, :, :3] = col; s[:, :, 3] = 255
                elif S['soft'] is not None and r in S['drop']:   # soft drop: keep the pixels in colours the plain ground never uses (a trunk's foot)
                    c0 = col.astype(int); m = ~((c0[:, :, 1] > c0[:, :, 0] + S['soft']) & (c0[:, :, 1] > c0[:, :, 2] + S['soft']))
                    s[m, :3] = col[m]; s[m, 3] = 255
            elif a is not None and S['glayer'] == 0:   # (a level with its ground on the upper layer: the lower one is backdrop)
                p = flip(pix(S['pixels'][a[0]]), a[1]); keep = ~ground_mask(S, a)
                col = S['rgb'][(a[1] >> 12) * 16 + p]
                s[keep, :3] = col[keep]; s[keep, 3] = 255
            b = B[y][x]
            if b and b[0] != 0 and b[0] != S['bempty']:
                p = flip(pix(S['pixels'][b[0]]), b[1]); m = p != 0
                if S['glayer'] == 1 and S['drop'] is None: m &= ~ground_mask(S, b)
                col = S['rgb'][(b[1] >> 12) * 16 + p]
                s[m, :3] = col[m]; s[m, 3] = 255
    # opt "key": drop pixels coloured like the source's dropped ground rows (straw caught inside a piece's own tiles)
    if opt.get('key') and S['drop']:
        kc = np.array([S['rgb'][r * 16 + i] for r in S['drop'] + opt.get('drop', []) for i in range(1, 16)], np.int32)
        d = np.abs(img[:, :, None, :3].astype(np.int32) - kc[None, None]).sum(3).min(2)
        img[(d <= opt.get('tol', 0)) & (img[:, :, 3] > 0)] = 0
    if 'bright' in opt:   # keep only light things (bleached bones in Mordor's painted pits) and the dark outline round them
        from scipy import ndimage as ndi
        lum = img[:, :, :3].astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
        keep = (lum >= opt['bright']) & (img[:, :, 3] > 0)
        lab, nl = ndi.label(keep, structure=np.ones((3, 3)))
        if nl:   # light groups big enough to be a thing, not cobble glints
            sz = ndi.sum(np.ones_like(lab), lab, range(1, nl + 1)); keep = np.isin(lab, [i + 1 for i in range(nl) if sz[i] >= opt.get('min', 12)])
        edge = ndi.binary_dilation(keep, structure=np.ones((3, 3))) & ~keep & (lum < opt.get('outline', 70))
        img[~(keep | edge)] = 0
    if 'poly' in opt:   # [[x, y], ...] px: keep only what's inside this outline (a tent painted into the straw, cut by hand)
        from PIL import ImageDraw
        mk = Image.new('L', (img.shape[1], img.shape[0]), 0); ImageDraw.Draw(mk).polygon([tuple(q) for q in opt['poly']], fill=1)
        img[np.array(mk) == 0] = 0
    if 'roots' in opt:   # y px: below it keep the roots (light groups and their outline) and solid shadow, not the mound's thin dark cracks
        from scipy import ndimage as ndi
        y0 = opt['roots']; sub = img[y0:]; op = sub[:, :, 3] > 0
        lum = sub[:, :, :3].astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
        light = op & (lum >= opt.get('root_lum', 60))
        lab, nl = ndi.label(light, structure=np.ones((3, 3)))
        if nl:
            sz = ndi.sum(np.ones_like(lab), lab, range(1, nl + 1)); light = np.isin(lab, [i + 1 for i in range(nl) if sz[i] >= opt.get('root_min', 6)])
        dense = ndi.uniform_filter(op.astype(np.float32), 5) >= opt.get('root_dense', 0.7)
        keep = light | (op & ndi.binary_dilation(light, structure=np.ones((3, 3)))) | (op & dense)
        sub[~keep] = 0
    for bx in opt.get('degreen', []):   # [x0, y0, x1, y1] px: drop green pixels there (a neighbour's leaves over this one's roots)
        c0 = img[bx[1]:bx[3], bx[0]:bx[2], :3].astype(int)
        img[bx[1]:bx[3], bx[0]:bx[2]][(c0[:, :, 1] > c0[:, :, 0] + 8) & (c0[:, :, 1] > c0[:, :, 2] + 8)] = 0
    if 'debrown' in opt:   # drop earth-brown pixels (R over G and B by this much): the dirt strip at a Rohan wall's foot
        c0 = img[:, :, :3].astype(int); n_ = opt['debrown']
        img[(c0[:, :, 0] > c0[:, :, 1] + n_) & (c0[:, :, 0] > c0[:, :, 2] + n_ + 8) & (img[:, :, 3] > 0)] = 0
    if opt.get('deyellow'):   # drop straw-yellow pixels (dry Rohan grass caught round a trunk's foot)
        c0 = img[:, :, :3].astype(int)
        img[(c0[:, :, 0] > 100) & (c0[:, :, 1] > 70) & (c0[:, :, 2] < c0[:, :, 1] - 30) & (img[:, :, 3] > 0)] = 0
    if 'min_group' in opt:   # drop opaque groups (8 neighbours) under this many pixels: pebbles and tufts left by the cut
        from scipy import ndimage as ndi
        lab, nl = ndi.label(img[:, :, 3] > 0, structure=np.ones((3, 3)))
        if nl:
            sz = ndi.sum(np.ones_like(lab), lab, range(1, nl + 1)); img[np.isin(lab, [i + 1 for i in range(nl) if sz[i] < opt['min_group']])] = 0
    if 'dim' in opt: img[:, :, :3] = (img[:, :, :3] * opt['dim']).astype(np.uint8)
    if 'sat' in opt:   # tone a piece toward grey (Rohan's mossy rock in Isengard's bare stone): keep each pixel's brightness
        c = img[:, :, :3].astype(np.float32); l = c @ np.array([0.3, 0.59, 0.11], np.float32)
        img[:, :, :3] = np.clip(l[:, :, None] + (c - l[:, :, None]) * opt['sat'], 0, 255).astype(np.uint8)
    for bx in opt.get('clear', []):   # [x0, y0, x1, y1] px boxes inside the cut to clear (a neighbour's edge)
        img[bx[1]:bx[3], bx[0]:bx[2]] = 0
    if opt.get('flip'): img = img[:, ::-1].copy()   # mirrored (a wall's free end for the other side, as tools/region/ring.py does)
    # specks: opaque groups of 2 pixels or fewer (8 neighbours) left by the ground cut
    from scipy import ndimage
    lab, nl = ndimage.label(img[:, :, 3] > 0, structure=np.ones((3, 3)))
    if nl:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, nl + 1))
        for i, sz in enumerate(sizes, 1):
            if sz <= 2: img[lab == i] = 0
    return img

placed, pics, taken, pic_at = [], [], set(), []
vents = list(C.get('vents', []))
for L, key, x, y, *note in C['place']:
    img = piece(L, key)
    h, w = img.shape[0] // 8, img.shape[1] // 8
    spots = [(yy, xx) for yy in range(h) for xx in range(w) if img[yy * 8:yy * 8 + 8, xx * 8:xx * 8 + 8, 3].any()]
    ck = C['cuts'].get(key) if isinstance(key, str) else None
    tight = ck is not None and (isinstance(ck, dict) and ck.get('tight') or isinstance(ck, list) and len(ck) > 5 and ck[5].get('tight'))   # trees of a grove may touch
    ring = set(spots) if tight else {(yy + dy, xx + dx) for yy, xx in spots for dy in (-1, 0, 1) for dx in (-1, 0, 1)}
    over = ck is not None and (isinstance(ck, dict) and ck.get('over') or isinstance(ck, list) and len(ck) > 5 and ck[5].get('over'))   # may cover the plain's scattered debris (not mountains)
    anyg = ck is not None and isinstance(ck, list) and len(ck) > 5 and ck[5].get('any')   # may stand on blocked ground too (the Deep's floor)
    def plain(Y, X):
        if anyg: return 0 <= Y < H8 and 0 <= X < W8 and GR[Y * W8 + X] == 0 and GA[Y][X] is not None and (Y, X) not in taken
        if over: return 0 <= Y < H8 and 0 <= X < W8 and GR[Y * W8 + X] == 0 and (Y, X) not in taken
        return 0 <= Y < H8 and 0 <= X < W8 and GR[Y * W8 + X] == 0 and GB[Y][X][0] == 0 and not ((GC[Y][X] or 0) & 7) and (Y, X) not in taken
    # the nearest spot (within NUDGE px) where the piece and one spot round it are plain ground, so paths stay open
    X1, Y1 = round(x / 8), round(y / 8); R8 = C.get('nudge', 64) // 8
    for X0, Y0 in sorted(((X1 + dx, Y1 + dy) for dy in range(-R8, R8 + 1) for dx in range(-R8, R8 + 1)), key=lambda q: (q[0] - X1) ** 2 + (q[1] - Y1) ** 2):
        if all(plain(Y0 + yy, X0 + xx) for yy, xx in ring): break
    else:
        raise SystemExit('piece %s/%s near %d,%d: no plain ground within %d px' % (L, key, x, y, R8 * 8))
    taken.update((Y0 + yy, X0 + xx) for yy, xx in ring)
    for yy, xx in spots:
        Y, X = Y0 + yy, X0 + xx; i = Y * W8 + X
        t = img[yy * 8:yy * 8 + 8, xx * 8:xx * 8 + 8]
        k = t.tobytes()
        if k not in rock_key: rock_key[k] = len(rocks); rocks.append(t.copy())
        a = GA[Y][X]; gp = flip(ff_tile(a[0]), a[1]).astype(np.uint8); row = a[1] >> 12
        gk = (gp.tobytes(), row)
        if gk not in ground_key:
            gt = np.zeros((8, 8, 4), np.uint8); gt[:, :, 0] = gt[:, :, 1] = gt[:, :, 2] = gp; gt[:, :, 3] = 255
            ground_key[gk] = len(grounds); grounds.append(gt); grows.append(row)
        RK[i] = rock_key[k]; GR[i] = ground_key[gk]; SH[i] = 0
        GA[Y][X] = KEY; GB[Y][X] = (0, 0); GC[Y][X] = KBLOCK
    placed.append([L, key, X0 * 8, Y0 * 8, w * 8, h * 8] + note); at_px = (X0 * 8, Y0 * 8)
    for v in C.get('piece_vents', {}).get('%s/%s' % (L, key), []): vents.append([X0 * 8 + v[0], Y0 * 8 + v[1]] + v[2:])
    pics.append(img); pic_at.append(at_px)
# "water": [[[x, y], ...] px outline, ...]: plain spots inside become water with a mud bank (ground 0xFFFD), drawn by the
# page like the drowned pits (moving water, wobbly shore with foam) plus a dark wet bank, as the plain has none of its own. Pieces are placed first, so water never covers them.
if C.get('water'):
    from PIL import ImageDraw
    mk = Image.new('L', (W8, H8), 0); dr = ImageDraw.Draw(mk)
    for poly in C['water']: dr.polygon([(q[0] / 8, q[1] / 8) for q in poly], fill=1)
    nw = 0
    for Y, X in zip(*np.nonzero(np.array(mk))):
        i = Y * W8 + X
        if GR[i] != 0 or (Y, X) in taken: continue
        RK[i] = 0; GR[i] = 0xFFFD; SH[i] = 0; GA[Y][X] = KEY; GB[Y][X] = (0, 0); GC[Y][X] = KBLOCK; nw += 1
    info['water'] = info.get('water', 0) + nw; print('water spots', nw)
assert len(rocks) < 65536 and len(grounds) < 0xFFFD
print('placed', len(placed), 'rock tiles', info['rock'], '->', len(rocks), 'ground tiles', info['ground'], '->', len(grounds))

def save_atlas(tiles, path):
    rows = (len(tiles) + 63) // 64
    a = np.zeros((rows * 8, 64 * 8, 4), np.uint8)
    for i, t in enumerate(tiles): a[(i >> 6) * 8:(i >> 6) * 8 + 8, (i & 63) * 8:(i & 63) * 8 + 8] = t
    Image.fromarray(a, 'RGBA').save(path, optimize=True)
save_atlas(rocks, os.path.join(out, 'mountains-rock.png')); save_atlas(grounds, os.path.join(out, 'mountains-ground.png'))
info['rock'], info['ground'], info['ground_rows'] = len(rocks), len(grounds), grows
info['vents'] = info.get('vents', []) + vents
json.dump(info, open(os.path.join(out, 'mountains.json'), 'w'))
open(os.path.join(out, 'mountains.bin'), 'wb').write(zlib.compress(b'MTN1' + struct.pack('<HH', W8, H8) + RK.astype('<u2').tobytes() + GR.astype('<u2').tobytes() + SH.tobytes(), 9))
R['GA'], R['GB'], R['GC'] = GA, GB, GC
pickle.dump(R, open(os.path.join(out, 'region.pkl'), 'wb'))
json.dump({'placed': placed, 'vents': vents}, open(os.path.join(out, 'stamps.json'), 'w'))
# the preview (the mountains step's region.png with every piece drawn where it stands: the 3D World picture's source)
if os.path.exists(os.path.join(mdir, 'region.png')):
    pv = Image.open(os.path.join(mdir, 'region.png')).convert('RGBA')
    for p, (px_, py_) in zip(pics, pic_at): pv.alpha_composite(Image.fromarray(p, 'RGBA'), (px_, py_))
    pv.convert('RGB').save(os.path.join(out, 'region.png'))
if pics:
    W = sum(p.shape[1] for p in pics) + 8 * len(pics); H = max(p.shape[0] for p in pics)
    sheet = Image.new('RGBA', (W, H), (90, 84, 80, 255)); x = 0
    for p in pics: sheet.alpha_composite(Image.fromarray(p, 'RGBA'), (x, 0)); x += p.shape[1] + 8
    sheet.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(out, 'pieces.png'))
