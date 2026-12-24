# writes tools/region/eastfold.*.json (Phase 3 region 26: the Eastfold, 2026-12-18)
# run from the repo root: python3 tools/region/eastfold_gen.py   (reads the last build's ground pkl for the trim offset;
# EF_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle
OX, OY = 65000, 21500                 # layout px of design (0, 0): a free stretch east of the Wold (the 3D World places it)
T = 'tools/region/'
WORK = os.environ.get('EF_WORK', 'scratchpad/eastfold')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# The Eastfold of Rohan: farmland and low hills under the White Mountains between Edoras (west) and Anorien (east), the
# Wold across the Entwash to the north. Lore (RK V 3, 'The Muster of Rohan'; RK V 5): the Great West Road runs east from
# Edoras through the Eastfold, past the Firien Wood under the mountains, to the Mering Stream, Rohan's border with
# Anorien. No level of the game is this country: level slot 120 (an empty Amon Sul level the game never loads) holds it,
# grown from the Rohan levels' own tiles.
W_, H_ = 7600, 3600                   # design size
POLY = [(0, 1500), (600, 1250), (1500, 1100), (2100, 900), (2300, 0), (2650, 0), (2800, 850), (3800, 950), (5000, 1000),
        (6000, 800), (6250, 0), (6750, 0), (6900, 900), (7600, 1450), (7600, 2150), (7100, 2500), (6900, 3200), (6200, 3450),
        (5200, 3000), (4200, 3100), (3000, 2950), (1800, 3050), (800, 2700), (0, 2450)]
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32     # design px -> region px
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300   # the map's right and bottom edges (region px)
HR = reg_['H'] * 32 if reg_ else H_ + 300
WEST_Y, EAST_Y, NORTH_X = 2000, 1800, 2470
JUNC = (2300, 1960)
ROAD = [(0, WEST_Y), (1200, 2050), JUNC, (3500, 1900), (4800, 1950), (6000, 1850), (6500, 1800), (W_, EAST_Y)]
roads = [
 dict(pts=ROAD, w=88, wobble=5, note="the Great West Road, from Edoras east through the Eastfold to the Mering Stream and Anorien"),
 dict(pts=[JUNC, (2420, 1500), (2450, 900), (NORTH_X, 0)], w=72, wobble=5, note="the track north over the downs to the Wold"),
]
# the Mering Stream, out of the mountains by the Firien Wood north to the Entwash fens; the road fords it (a gap of
# shallows the road's earth runs across)
FORD_X, FORD_HALF = 6500, 110
MERING = [[(6450, -60), (6520, 600), (6440, 1200), (FORD_X, EAST_Y - FORD_HALF)],
          [(FORD_X, EAST_Y + FORD_HALF), (6560, 2400), (6650, 3000), (6700, H_ + 60)]]
region = {
 "name": "Eastfold",
 "why": "The Eastfold as one region (Phase 3, 2026-12-18): Rohan's farmland and low hills under the White Mountains between Edoras (west), the Wold (north) and Anorien (east), grown from the Rohan levels' own tiles in the empty level slot 120.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 26, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the fold: a long strip of farmland under the mountains (south), downs to the north with a neck to the Wold, the Mering Stream's dale in the east",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 120,
 "blocks": [],
 "source_levels": [113, 114, 111, 112, 109, 110, 108],
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "tones": {
  "straw": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [60, 100], "why": "Rohan's straw-gold grass, the levels' own"},
  "earth": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [10, 45], "blobs": [3.0, 1.2], "with": "straw",
            "why": "the levels' grey-brown earth: ploughed fields and bare patches through the grass"},
  "track": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [10, 45], "with": "straw", "redraw": True,
            "paths": [dict(q, pts=L(q['pts'])) for q in roads], "why": "the roads: the levels' bare earth, trodden"},
 },
 "rivers": [{"pts": L(p), "w": 150, "wobble": 18, "meander": [50, 700], "note": "the Mering Stream (%s of the ford)" % k}
            for p, k in zip(MERING, ['north', 'south'])],
 "why_rivers": "the Mering Stream, Rohan's border with Anorien, in two reaches either side of the road's ford",
 "ground_walkable": 1,
}
open(T + 'eastfold.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'edoras.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
PASS, DEEP = 260, 700
m.update({"open": [r(-40, WEST_Y - PASS // 2) + r(DEEP, WEST_Y + PASS // 2),
                   [WR - DEEP, EAST_Y - PASS // 2 + SY, WR + 40, EAST_Y + PASS // 2 + SY],
                   r(NORTH_X - PASS // 2, -40) + r(NORTH_X + PASS // 2, DEEP)],
          "no_lone_rock": 1, "rock_pockets": 6000,
          "why": "The White Mountains along the south and rocky downs to the north, grey limestone as at Edoras; key colour palette 7 index 8; the Mering Stream's water as Edoras' rivers",
          "why_open": "the three ways out: west to Edoras, east to Anorien, north to the Wold"})
open(T + 'eastfold.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'westfold.build.json'))
b['name'] = 'Eastfold'
for s in b['steps']:
    s['run'] = [[a.replace('westfold', 'eastfold').replace('R118.', 'R120.') for a in q] for q in s['run']]
    s['why'] = {"borders": "which region owns each 100 px square; the Eastfold draws its own outline (land_poly)",
                "props": "the Rohan levels' own bushes, stones and haystacks, each with its root shadow",
                "ground": "the fold's straw grass, its fields, the roads and the Mering Stream",
                "mountains": "the White Mountains and the downs round the fold, and the stream's water",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "the Firien Wood, farms' haystacks, clumps of trees and stones",
                "pack": "the region file: its doors to Edoras, the Wold and Anorien and their arrivals",
                "picture": "the 3D World picture (maps/x/R120.webp)"}[s['id']]
open(T + 'eastfold.build.json', 'w').write(json.dumps(b, indent=1))

HH = reg_['H'] if reg_ else 100
def stack(x, y0, y1, w, level, entry, note):   # touch boxes under 128 px each, stacked down a pass
    out, y, k = [], y0, 0
    while y < y1:
        h = min(100, y1 - y); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); y += h; k += 1
    return out
def row(y, x0, x1, h, level, entry, note):     # the same across a pass running north-south
    out, x, k = [], x0, 0
    while x < x1:
        w = min(100, x1 - x); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); x += w; k += 1
    return out
doors = (stack(16, WEST_Y - 160 + SY, WEST_Y + 160 + SY, 32, 108, 5, "the Great West Road, west edge: back to Edoras (its entry 5, the east road)")
         + stack(WR - 48, EAST_Y - 160 + SY, EAST_Y + 160 + SY, 32, 90, 3, "the Great West Road, east edge: over the Mering Stream into Anorien (its entry 3, the west road end)")
         + row(16, NORTH_X - 150 + SX, NORTH_X + 150 + SX, 32, 119, 2, "the track north: to the Wold's east edge (its entry 2)"))
arrivals = [[170, WEST_Y - 10 + SY, 0, 1, "in from Edoras' east road, at the west edge, facing east"],
            [NORTH_X - 12 + SX, 190, 1, 3, "in from the Wold, at the north edge, facing south"],
            [WR - 260, EAST_Y - 10 + SY, 2, 2, "in from Anorien along the Great West Road, at the east edge, facing west"]]
pack = {
 "slot": 120, "tileset_level": 108,
 "shared": True,
 "why_shared": "(v338) slot 120 also holds the southern foothills (arrivals 3 and 4); the page picks the Eastfold by the hero's arrival entry (0, 1, 2) and writes its level and object records (043 'tab')",
 "levels": [{"level": 120}],
 "why_levels": "slot 120 (Amon Sul's Marsh in the level list, empty: no map the game shows, two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {"15": "0x8aa7ec8", "16": "0x828d1f8", "17": "0x82a9374", "18": "0x10040"},
 "why_entry_words": "the Rohan levels' own palette and the rest of their level entry (108's words 15-18): slot 120's are Amon Sul's",
 "base": "0x1ECB000", "table_room": 32,
 "why_base": "tools/region/banks.py: past Anorien's end (2.29 MB), so clear of Anorien, Edoras (0-1.19 MB) and the Wold (1.20-1.74 MB), the three it joins",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'eastfold.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Edoras arrival": arrivals[0][:2], "Wold arrival": arrivals[1][:2], "Anorien arrival": arrivals[2][:2], "junction": r(*JUNC),
     "mid road west": r(1200, 2050), "mid road east": r(4800, 1950), "west of the ford": r(6250, 1830), "east of the ford": r(6800, 1800),
     "mid north track": r(2450, 900)}
open(T + 'eastfold.walk.json', 'w').write(json.dumps(W, indent=1))
TREES = [1, 10, 21, 43, 47, 51, 58, 66, 74]   # (not 48: its cut carries grey earth round its crown)
FWX0, FWY0, FWX1, FWY1 = [max(0, v) for v in r(5300, 2200) + r(7000, H_)]   # the Firien Wood: under the mountains, west of the stream
FARMS = [(1500, 2400), (3300, 2300), (4300, 2500), (3000, 1500), (1100, 1600)]   # farmsteads beside the road
GROVES = [   # biggest first: a pass keeps its gap from every foot placed before it
 {"kind": "grove", "why": "the Firien Wood: trees close together under the mountains", "ids": TREES, "tones": ["straw"], "gap": [3, 16], "seed": 141, "p": 1,
  "area": [FWX0, FWY0, FWX1, FWY1], "open": 0.003, "foot": {"px": 500, "boost": 0.04}, "clumps": {"n": 26, "r": [110, 260], "boost": 0.12, "seed": 51}},
 {"kind": "grove", "why": "haystacks round the farmsteads", "ids": [81, 82, 87], "tones": ["straw"], "gap": [14, 40], "seed": 142, "p": 1,
  "open": 0.0, "clumps": {"n": 0, "r": [0, 0], "boost": 0, "seed": 52}, "farms": {"at": [r(x, y) for x, y in FARMS], "r": 220, "boost": 0.05}},
 {"kind": "grove", "why": "boulders, mostly under the mountains", "ids": [20, 30, 55], "tones": ["straw"], "gap": [30, 80], "seed": 143, "p": 1,
  "open": 0.00006, "foot": {"px": 200, "boost": 0.012}, "clumps": {"n": 12, "r": [50, 110], "boost": 0.012, "seed": 53}},
 {"kind": "grove", "why": "trees and bushes in clumps (hedges and copses round the farms), a few strays", "ids": TREES, "tones": ["straw"], "gap": [8, 30], "seed": 144, "p": 1,
  "open": 0.0001, "foot": {"px": 240, "boost": 0.008}, "water": {"px": 200, "boost": 0.02}, "clumps": {"n": 34, "r": [70, 170], "boost": 0.15, "seed": 54},
  "farms": {"at": [r(x, y) for x, y in FARMS], "r": 380, "boost": 0.03}},
 {"kind": "grove", "why": "stones, in scatters", "ids": [6, 14, 18, 19, 75], "tones": ["straw", "earth"], "gap": [10, 40], "seed": 145, "p": 1,
  "open": 0.0003, "foot": {"px": 200, "boost": 0.015}, "clumps": {"n": 26, "r": [60, 150], "boost": 0.02, "seed": 55}},
 {"kind": "grove", "why": "reeds along the Mering Stream, grass tufts in patches elsewhere", "ids": [3, 8, 9, 23, 25, 40, 41, 42], "tones": ["straw"], "gap": [6, 24], "seed": 146, "p": 1,
  "open": 0.004, "water": {"px": 160, "boost": 0.4}, "clumps": {"n": 50, "r": [120, 320], "boost": 0.03, "seed": 56}}]
keep = [(170 - SX, WEST_Y), (NORTH_X, 190 - SY), (WR - 260 - SX, EAST_Y), JUNC, (FORD_X, EAST_Y)]
F = {"why": "the grass as the Rohan levels show it; nothing on the roads, the ford or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [140] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["straw", "earth"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'eastfold.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY)
