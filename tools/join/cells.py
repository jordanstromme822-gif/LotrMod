"""Cell (32 px metatile) data for joining levels: each cell = (16 A entries, 16 B entries, 16 walk bytes)."""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/siege')
from romlib import Rom
from build import Level, pix
BLANK = 0   # this tileset (Isengard 0x893b038): tile 0 is the empty tile on both layers
# Tilesets whose empty (see-through) tile is not tile 0 (Fangorn's Entwood 0x88d150c: tile 40 is empty, tile 0 is grass).
# The region tools all take tile 0 as the empty tile, so for these tilesets load() swaps the two ids in the grids and
# rom_tiles() swaps them back when the pixels are read from the cartridge.
SWAP = {0x088852B0: 113, 0x0888C7C4: 13, 0x08926AA4: 3, 0x08973EBC: 452, 0x08890FE0: 570, 0x08AEF2BC: 694, 0x089AD5BC: 26, 0x088D150C: 40, 0x08907F54: 47, 0x08A98D5C: 49, 0x088AB7C4: 4, 0x08862070: 764, 0x08A688FC: 994, 0x08A49360: 143}   # + the Anduin Docks set (2026-12-13): 113; + the Minas Tirith Docks set (2026-12-13): 13; + the Moria set (2026-12-12): 3; + the Black Gate set (2026-12-12): 452; + the Mount Doom set (2026-12-12): 570; + the White Mountains set (2026-12-12): 694; + the Minas Tirith city set (2026-12-11): 26; + the Pelennor first set (Pelennor Fields, 2026-12-10): 143; + the Pelennor second set (Mindolluin, 2026-12-10): 994; + the Dimholt's (2026-12-07): 764; + Dunharrow's (2026-12-05): 4; + the Hornburg's (Helm's Deep, 2026-12-04): tile 47 is empty; + Rohan's (Edoras, 2026-12-05): 49
def swap_id(ts, t):
    k = SWAP.get(ts)
    return t if k is None else (k if t == 0 else (0 if t == k else t))
def rom_tiles(R, ts, ids):
    """pixels of tile ids as the region tools number them (swapped back to the cartridge's ids, read in ascending order)"""
    real = [swap_id(ts, t) for t in ids]
    order = sorted(set(real)); got = dict(zip(order, R.tiles(ts, order)))
    return [got[r] for r in real]

def load(rom_path, levels):
    R = Rom(rom_path)
    lv = {L: Level(R, L) for L in levels}
    a = lv[levels[0]]
    P = np.frombuffer(R.rom[a.e[15] - 0x08000000:][:0x200], dtype='<u2')
    rgb = np.stack([(P & 31) << 3, ((P >> 5) & 31) << 3, ((P >> 10) & 31) << 3], 1).astype(np.int32)
    grids = {}
    for L, l in lv.items():
        A, B, C = l.tilegrid(0), l.tilegrid(1), l.colgrid()
        if l.tileset in SWAP:
            A = [[(swap_id(l.tileset, t[0]),) + tuple(t[1:]) for t in r] for r in A]
            B = [[(swap_id(l.tileset, t[0]),) + tuple(t[1:]) for t in r] for r in B]
        g = []
        for cy in range(l.h):
            row = []
            for cx in range(l.w):
                ks = [(cy * 4 + k // 4, cx * 4 + k % 4) for k in range(16)]
                row.append((tuple(A[y][x] for y, x in ks), tuple(B[y][x] for y, x in ks), tuple(C[y][x] for y, x in ks)))
            g.append(row)
        grids[L] = g
    need = sorted({t[0] for g in grids.values() for row in g for c in row for t in c[0] + c[1]})
    pixels = dict(zip(need, R.tiles(a.tileset, need) if a.tileset not in SWAP else rom_tiles(R, a.tileset, need)))
    return R, lv, rgb, grids, pixels

_tp = {}
def cell_img(c, pixels, rgb, cache={}):
    if c in cache: return cache[c]
    img = np.zeros((32, 32, 3), np.int32); trans = np.zeros((32, 32), bool)
    for layer in (0, 1):
        for k, t in enumerate(c[layer]):
            if layer == 1 and t[0] == BLANK: continue
            p = pix(pixels[t[0]])
            if t[1] & 0x400: p = p[:, ::-1]
            if t[1] & 0x800: p = p[::-1]
            col = rgb[(t[1] >> 12) * 16 + p]
            y, x = (k // 4) * 8, (k % 4) * 8
            if layer == 0:
                img[y:y + 8, x:x + 8] = col; trans[y:y + 8, x:x + 8] = p == 0
            else:
                m = p != 0; s = img[y:y + 8, x:x + 8]; s[m] = col[m]; tt = trans[y:y + 8, x:x + 8]; tt[m] = False
    cache[c] = (img, trans)
    return cache[c]
