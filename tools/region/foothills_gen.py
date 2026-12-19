# writes tools/region/foothills.*.json (Phase 3 region 29: the southern foothills, 2026-12-19)
# run from the repo root: python3 tools/region/foothills_gen.py   (reads the last build's ground pkl for the trim offset;
# FH_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle, struct
OX, OY = 26000, 21000                 # layout px of design (0, 0): south-west of the Pelennor, under the mountains
T = 'tools/region/'
WORK = os.environ.get('FH_WORK', 'scratchpad/foothills')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# The southern foothills: the green vales under the White Mountains' southern face, west of the Pelennor towards
# Lossarnach (RK V 1: the men of Lossarnach come down to Minas Tirith from the mountains' southern vales, a green and
# farmed country). The road from the Pelennor's west end (east edge) runs west up the vales, over three streams that come
# down from the mountains, to the White Mountains' east road (west edge): the snow country is that region, past the
# door. No level of the game is this country: it shares level slot 120 with the Eastfold (the page picks it by the
# arrival entry, 3 or 4). One region is one tile set and one palette (pack.py draws every tile from 'tileset_level's set,
# and the level entry gives one palette), so it is grown from one set: the Anduin levels' (green grass with darker
# patches, a cobbled road, autumn trees and orange shrubs, river water), the greenest of the game's sets with a made
# road. (A first build on the White Mountains set, olive meadows under snow, had no road tiles: its road was snow.)
W_, H_ = 7600, 4000                   # design size
EY, WY = 2600, 1500                   # the east (Pelennor) and west (White Mountains) road ends
POLY = [(0, 1350), (0, 1650), (500, 1900), (900, 2600), (1700, 3300), (2800, 3700), (4200, 3850), (5600, 3800),
        (6800, 3400), (W_, 2750), (W_, 2450), (7200, 1700), (6400, 1050), (5200, 650), (3800, 420), (2400, 450),
        (1200, 700), (400, 1000)]
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32     # design px -> region px
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300
HR = reg_['H'] * 32 if reg_ else H_ + 300
ROAD = [(W_, EY), (6900, 2650), (6000, 2550), (5000, 2350), (4000, 2250), (3000, 2050), (2000, 1800), (1000, 1600), (0, WY)]
roads = [dict(pts=ROAD, w=60, wobble=8, note="the road from the Pelennor's west end (east) up through the meadows to the White Mountains' east road (west)")]
STREAMS = [[(5600, 500), (5500, 1300), (5300, 2100), (5450, 2900), (5200, 3900)],
           [(3600, 300), (3700, 1100), (3500, 1900), (3650, 2800), (3400, 3900)],
           [(1900, 600), (1700, 1300), (1850, 2100), (2100, 3000), (2000, 3500)]]
def cross(A, B):   # where two polylines meet (design px)
    for (a, b) in zip(A[:-1], A[1:]):
        for (c, d) in zip(B[:-1], B[1:]):
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if not den: continue
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 <= t <= 1 and 0 <= u <= 1: return (round(a[0] + t * (b[0] - a[0])), round(a[1] + t * (b[1] - a[1])))
FORDS = [cross(ROAD, q) for q in STREAMS]
_SNOW_UNUSED = [(-200, -200), (W_ + 200, -200), (W_ + 200, 1700), (6600, 1450), (5600, 1200), (4400, 1100), (3200, 1050), (2000, 1200), (1100, 1380), (-200, 1300)]
HILLS = [[(4300, 3000), (4900, 2900), (5000, 3250), (4500, 3400)], [(800, 2300), (1300, 2250), (1400, 2650), (900, 2700)],
         [(2600, 900), (3100, 800), (3300, 1150), (2800, 1300)], [(6000, 1200), (6500, 1100), (6700, 1450), (6200, 1600)]]
LVL = [2, 3, 0, 1]
region = {
 "name": "Foothills",
 "why": "The southern foothills as one region (Phase 3, 2026-12-19): the green vales under the White Mountains' southern face west of the Pelennor, the road up from the Pelennor to the mountains over the streams from the snows, grown from the Anduin levels' own tiles (the greenest set with a made road) in level slot 120, which it shares with the Eastfold.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 29, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the vales between the White Mountains (north) and the low hills towards Lossarnach (south), open to the Pelennor (east) and the mountains' east road (west)",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 220,
 "blocks": [],
 "source_levels": LVL,
 "fringe": "tone", "bank_cols": True,
 "ground_walkable": 1, "tone_clean": 2,
 "void_polys": [L(h) for h in HILLS], "why_void_polys": "rocky knolls in the vales, more of them up towards the mountains",
 "rivers": [dict(pts=L(q), w=150, wobble=18, meander=[40, 700], fords=[list(L([f])[0]) + [120]],
                 note="a stream down from the mountains to the vales (%d of 3), with the road's ford" % (k + 1)) for k, (q, f) in enumerate(zip(STREAMS, FORDS))],
 "why_rivers": "streams from the mountains, the Anduin levels' own water, each forded where the road crosses",
 "shore_lum_hi": 215,
 "tones": {
  "grass": {"levels": LVL, "top": 200, "grass": 1, "gr": [8, 60], "max_tiles": 48, "why": "the levels' own green grass (the 48 tiles they use most)"},
  "dark": {"levels": LVL, "top": 200, "grass": 1, "gr": [8, 60], "lum": [40, 95], "max_tiles": 40, "blobs": [5, 1.3], "with": "grass", "why": "the levels' darker grass in patches: the vales' fields"},
  "track": {"levels": LVL, "top": 400, "grass": 0, "earth": 1, "gr": [-12, 8], "with": "grass", "redraw": True,
            "paths": [dict(q, pts=L(q['pts'])) for q in roads], "why": "the levels' own cobbled path: the road"},
 },
}
open(T + 'foothills.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'anduin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
PASS, DEEP = 260, 700
m.update({"open": [[WR - DEEP, EY - PASS // 2 + SY, WR + 40, EY + PASS // 2 + SY], [-40, WY - PASS // 2 + SY, DEEP + SX, WY + PASS // 2 + SY]],
          "no_lone_rock": 0, "rock_pockets": 6000, "min_piece": 400,
          "why": "the hills round the vales, the White Mountains' feet (north and west), as round the Anduin; key colour palette 11 index 10; the streams' water as the Anduin's",
          "why_open": "the two ways out: east to the Pelennor, west to the White Mountains' east road",
          "why_rock_pockets": "ground cut off by the knolls or the streams turns to rock (no unreachable ground)"})
open(T + 'foothills.mountains.json', 'w').write(json.dumps(m, indent=1))

LV = ','.join(map(str, LVL))
b = json.load(open(T + 'eastfold.build.json'))
b['name'] = 'Foothills'
for s in b['steps']:
    s['run'] = [[a.replace('eastfold', 'foothills').replace('R120.', 'R120f.').replace('108,109,110,111,112,113,114', LV) for a in q] for q in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = LV
    s['why'] = {"borders": "which region owns each 100 px square; the foothills draw their own outline (land_poly)",
                "props": "the Anduin levels' own trees, shrubs and boulders, each with its root shadow",
                "ground": "the green grass, its darker fields, the cobbled road and the three streams with their fords",
                "mountains": "the hills round the vales and the knolls, and the streams' water",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "trees round the farmsteads, woods up the hillsides, shrubs and lone trees in the fields",
                "pack": "the region file (shares slot 120): its doors to the Pelennor and the White Mountains and their arrivals (entries 3 and 4)",
                "picture": "the 3D World picture (maps/x/R120f.webp)"}[s['id']]
open(T + 'foothills.build.json', 'w').write(json.dumps(b, indent=1))

def stack(x, y0, y1, w, level, entry, note):   # touch boxes under 128 px each, stacked down a pass
    out, y, k = [], y0, 0
    while y < y1:
        h = min(100, y1 - y); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); y += h; k += 1
    return out
doors = (stack(WR - 48, EY - 160 + SY, EY + 160 + SY, 32, 97, 7, "the road, east edge: down to the Pelennor (its west road end by the Edge, entry 7)")
         + stack(16, WY - 160 + SY, WY + 160 + SY, 32, 123, 3, "the road, west edge: up into the White Mountains (their east road, entry 3)"))
arrivals = [[WR - 260, EY - 10 + SY, 3, 2, "in from the Pelennor along the road, at the east edge, facing west"],
            [170, WY - 10 + SY, 4, 1, "down from the White Mountains along the road, at the west edge, facing east"]]
rom = open(os.environ.get('ROM', 'C:/Users/jorda/lotrmod-rom/orig.gba'), 'rb').read()
w15 = struct.unpack_from('<4I', rom, 0x69A58 + 0x4C * 2 + 4 * 15)
HH = reg_['H'] if reg_ else 100
pack = {
 "slot": 120, "tileset_level": 2,
 "shared": True, "file": "R120f",
 "why_shared": "slot 120 also holds the Eastfold (arrivals 0-2); the page picks this region by the hero's arrival entry (3 from the Pelennor, 4 from the White Mountains) and writes its level and object records (043 'tab')",
 "levels": [{"level": 120}],
 "why_levels": "slot 120 (empty in the game: two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {str(15 + k): hex(v) for k, v in enumerate(w15)},
 "why_entry_words": "the Anduin levels' own palette and the rest of their level entry (level 2's words 15-18)",
 "base": "0x1D41000", "table_room": 32,
 "why_base": "tools/region/banks.py: clear of its neighbours the White Mountains (from 0) and the Pelennor (2.0-3.0 MB)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'foothills.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Pelennor arrival": arrivals[0][:2], "White Mountains arrival": arrivals[1][:2]}
for k, f in enumerate(FORDS): W["ford %d" % (k + 1)] = r(*f)
W.update({"north hills": r(4400, 900), "east meadows": r(6300, 2000), "south vale": r(4300, 3600), "west vale": r(2400, 3100), "mid meadow": r(4500, 1600)})
open(T + 'foothills.walk.json', 'w').write(json.dumps(W, indent=1))
TALL = [29, 30, 87, 114, 121]
BUSH = [5, 14, 21, 24, 40, 54, 73, 82, 88, 102, 113, 118, 125, 126, 128, 134]
ROCK = [34, 39]
keep = [(W_ - 260, EY), (170, WY)] + FORDS
FARMS = [r(6200, 3100), r(4800, 2900), r(3000, 2800), r(2600, 3300), r(1500, 2400), r(6600, 2300)]
HIGH = r(0, 0) + r(W_, 1300)   # the vales' upper side, towards the mountains
F = {"why": "the vales as the Anduin levels show them: green grass and darker fields, the levels' tall trees round six farmsteads and in woods up towards the mountains, orange shrubs, a few pale boulders; nothing on the road, the fords or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [160] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["grass", "dark"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "the farmsteads' trees: the levels' tall trees close round six spots in the vales", "ids": TALL, "tones": ["grass", "dark"], "gap": [9, 16], "flat": 0.7, "seed": 201, "p": 1,
         "open": 0.0, "farms": {"at": FARMS, "r": 230, "boost": 0.05}},
        {"kind": "grove", "why": "woods up the hillsides towards the mountains", "ids": TALL, "tones": ["grass", "dark"], "gap": [9, 20], "flat": 0.7, "seed": 202, "p": 1,
         "area": HIGH, "open": 0.003, "clumps": {"n": 18, "r": [140, 300], "boost": 0.06, "seed": 92}},
        {"kind": "grove", "why": "orange shrubs along the fields", "ids": BUSH, "tones": ["dark"], "gap": [7, 14], "seed": 203},
        {"kind": "grove", "why": "a lone tall tree here and there", "ids": TALL, "tones": ["grass"], "gap": [45, 100], "flat": 0.7, "seed": 204},
        {"kind": "grove", "why": "a few lone shrubs on the open grass", "ids": BUSH, "tones": ["grass"], "gap": [45, 90], "seed": 205},
        {"kind": "grove", "why": "the levels' pale boulders, few", "ids": ROCK, "tones": ["grass"], "gap": [90, 170], "seed": 206}]}}
open(T + 'foothills.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY, 'fords', FORDS)
