# writes tools/region/wold.*.json (Phase 3 region 25: the Wold and the Entwash vale, 2026-12-18)
# run from the repo root: python3 tools/region/wold_gen.py   (reads the last build's ground pkl for the trim offset;
# WOLD_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle
OX, OY = 56500, 21500                 # layout px of design (0, 0): a free stretch east of the Westfold (the 3D World places it)
T = 'tools/region/'
WORK = os.environ.get('WOLD_WORK', 'scratchpad/wold')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# The Wold of Rohan and the Entwash vale: rolling grassland north of Edoras between Fangorn (north-west) and the Eastfold
# (east). Lore (TT III 2, 'The Riders of Rohan'): the Entwash comes down out of Fangorn and winds south-east through
# green meadows and reed-beds to the Mouths; the Wold's long grass rolls away east. No level of the game is this country:
# level slot 119 (an empty Amon Sul level the game never loads) holds it, grown from the Rohan levels' own tiles.
W_, H_ = 7600, 4200                   # design size
POLY = [(0, 600), (800, 450), (1600, 350), (2600, 300), (3800, 350), (5000, 600), (6200, 900), (7000, 1500), (7600, 2100),
        (7600, 2800), (7100, 3000), (6400, 3500), (5200, 3700), (4200, 3950), (3700, 4150), (3400, 4200), (960, 4200), (870, 3500), (670, 2850), (320, 2250), (0, 2060)]
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32     # design px -> region px
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300   # the map's right and bottom edges (region px)
HR = reg_['H'] * 32 if reg_ else H_ + 300
FANG_Y, EDO_X, EAST_Y = 1250, 3000, 2450
JUNC = (3100, 2300)
roads = [
 dict(pts=[(0, FANG_Y), (700, 1300), (1500, 1500), (2300, 1800), JUNC], w=80, wobble=5,
      note="the track down from Fangorn's eaves along the Entwash's north bank"),
 dict(pts=[JUNC, (3050, 2900), (3000, 3500), (EDO_X, H_)], w=80, wobble=5, note="the way south to Edoras"),
 dict(pts=[JUNC, (4000, 2400), (5000, 2350), (6000, 2500), (7000, 2450), (W_, EAST_Y)], w=80, wobble=5,
      note="the road east across the Wold toward the Eastfold"),
]
ENTWASH = [(-60, 1900), (450, 2250), (800, 2850), (1000, 3500), (1100, H_ + 60)]
region = {
 "name": "Wold",
 "why": "The Wold and the Entwash vale as one region (Phase 3, 2026-12-18): Rohan's rolling grassland between Fangorn (north-west), Edoras (south) and the Eastfold (east, later), grown from the Rohan levels' own tiles in the empty level slot 119.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 25, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the wold: wide and rolling, open to Fangorn's eaves (west), Edoras (south) and the Eastfold (east)",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 119,
 "blocks": [],
 "source_levels": [113, 114, 111, 112, 109, 110, 108],
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "tones": {
  "straw": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [60, 100], "why": "Rohan's straw-gold grass, the levels' own"},
  "earth": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [10, 45], "blobs": [3.5, 1.5], "with": "straw",
            "why": "the levels' grey earth, as rounded patches through the grass"},
  "track": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [10, 45], "with": "straw", "redraw": True,
            "paths": [dict(q, pts=L(q['pts'])) for q in roads], "why": "the roads: the levels' bare earth, trodden"},
 },
 "rivers": [{"pts": L(ENTWASH), "w": 200, "wobble": 24, "meander": [60, 900],
             "note": "the Entwash, out of Fangorn's eaves in the north-west, winding south-east to Edoras' north edge"}],
 "why_rivers": "the Entwash, as in Edoras (the same water, the levels' own ripples)",
 "ground_walkable": 1,
}
open(T + 'wold.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'edoras.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
PASS, DEEP = 260, 700
m.update({"open": [r(-40, FANG_Y - PASS // 2) + r(DEEP, FANG_Y + PASS // 2),
                   [EDO_X - PASS // 2 + SX, HR - DEEP, EDO_X + PASS // 2 + SX, HR + 40],
                   [WR - DEEP, EAST_Y - PASS // 2 + SY, WR + 40, EAST_Y + PASS // 2 + SY]],
          "why": "Rocky downs round the wold, grey limestone as at Edoras; key colour palette 7 index 8; the Entwash's water as Edoras' rivers",
          "no_lone_rock": 1, "rock_pockets": 6000, "why_no_lone_rock": "a ring of rock stood alone in the grass near the south door",
          "why_open": "the three ways out: west into Fangorn, south to Edoras, east toward the Eastfold"})
open(T + 'wold.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'westfold.build.json'))
b['name'] = 'Wold'
for s in b['steps']:
    s['run'] = [[a.replace('westfold', 'wold').replace('R118.', 'R119.') for a in q] for q in s['run']]
    s['why'] = {"borders": "which region owns each 100 px square; the Wold draws its own outline (land_poly)",
                "props": "the Rohan levels' own bushes, stones and haystacks, each with its root shadow",
                "ground": "the wold's straw grass, earth patches, the roads and the Entwash",
                "mountains": "the rocky downs round the wold, and the Entwash's water",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "Fangorn's dark edge, clumps of trees, stones and the reeds along the Entwash",
                "pack": "the region file: its doors to Fangorn, Edoras and the Eastfold and their arrivals",
                "picture": "the 3D World picture (maps/x/R119.webp)"}[s['id']]
open(T + 'wold.build.json', 'w').write(json.dumps(b, indent=1))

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
doors = (stack(16, FANG_Y - 160 + SY, FANG_Y + 160 + SY, 32, 37, 3, "Fangorn's eaves: into Fangorn's east eaves, where the Entwash leaves the wood (its entry 3)")
         + row(HR - 48, EDO_X - 150 + SX, EDO_X + 150 + SX, 32, 108, 4, "the way south: to Edoras' Entwash pass (its entry 4)")
         + stack(WR - 48, EAST_Y - 160 + SY, EAST_Y + 160 + SY, 32, 120, 1, "the east road: on to the Eastfold, down its north track (its entry 1)"))
arrivals = [[170, FANG_Y - 10 + SY, 0, 1, "in from Fangorn's east eaves, at the west edge, facing east"],
            [EDO_X - 12 + SX, HR - 200, 1, 0, "in from Edoras' Entwash pass, at the south edge, facing north"],
            [WR - 260, EAST_Y - 10 + SY, 2, 2, "in from the Eastfold's north track, at the east edge, facing west"]]
pack = {
 "slot": 119, "tileset_level": 108,
 "shared": True,
 "why_shared": "(v337) slot 119 also holds Lebennin (arrivals 3 and 4); the page picks the Wold by the hero's arrival entry (0, 1, 2) and writes its level and object records (043 'tab')",
 "levels": [{"level": 119}],
 "why_levels": "slot 119 (Amon Sul's Hills in the level list, empty: no map the game shows, two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {"15": "0x8aa7ec8", "16": "0x828d1f8", "17": "0x82a9374", "18": "0x10040"},
 "why_entry_words": "the Rohan levels' own palette and the rest of their level entry (108's words 15-18): slot 119's are Amon Sul's",
 "base": "0x1DB2000", "table_room": 32,
 "why_base": "tools/region/banks.py: past Edoras' end (1.19 MB) and below 2 MB, so clear of Fangorn (2.00-3.43 MB) and Edoras, the two it joins (entry 2 is kept for the Eastfold)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'wold.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Fangorn arrival": arrivals[0][:2], "Edoras arrival": arrivals[1][:2], "junction": r(*JUNC),
     "mid Fangorn track": r(1500, 1500), "mid south road": r(3030, 3300), "mid east road": r(5000, 2350), "east road end": [WR - 200, EAST_Y + SY]}
open(T + 'wold.walk.json', 'w').write(json.dumps(W, indent=1))
# the Rohan levels' own pieces (props_scan ids, LEVELS 108-114), in clumps and strays (forest.py's density)
TREES = [1, 10, 21, 43, 47, 51, 58, 66, 74]   # (not 48: its cut carries grey earth round its crown)
FX0, FY0, FX1, FY1 = [max(0, v) for v in r(0, 0) + r(2300, 1100)]   # Fangorn's eaves: the north-west corner
GROVES = [   # biggest first: a pass keeps its gap from every foot placed before it
 {"kind": "grove", "why": "Fangorn's dark edge: trees close together in the north-west corner", "ids": TREES, "tones": ["straw"], "gap": [5, 22], "seed": 131, "p": 1,
  "area": [FX0, FY0, FX1, FY1], "open": 0.0006, "foot": {"px": 400, "boost": 0.03}, "clumps": {"n": 18, "r": [110, 260], "boost": 0.06, "seed": 41}},
 {"kind": "grove", "why": "boulders, mostly under the downs", "ids": [20, 30, 55], "tones": ["straw"], "gap": [30, 80], "seed": 132, "p": 1,
  "open": 0.00008, "foot": {"px": 200, "boost": 0.012}, "clumps": {"n": 14, "r": [50, 110], "boost": 0.012, "seed": 42}},
 {"kind": "grove", "why": "trees and bushes in clumps, a few strays, more along the river", "ids": TREES, "tones": ["straw"], "gap": [8, 30], "seed": 133, "p": 1,
  "open": 0.0001, "foot": {"px": 240, "boost": 0.01}, "water": {"px": 200, "boost": 0.02}, "clumps": {"n": 36, "r": [70, 170], "boost": 0.15, "seed": 43}},
 {"kind": "grove", "why": "stones, in scatters", "ids": [6, 14, 18, 19, 75], "tones": ["straw", "earth"], "gap": [10, 40], "seed": 134, "p": 1,
  "open": 0.0003, "foot": {"px": 200, "boost": 0.015}, "clumps": {"n": 30, "r": [60, 150], "boost": 0.02, "seed": 44}},
 {"kind": "grove", "why": "reeds and rushes thick along the Entwash, grass tufts in patches elsewhere", "ids": [3, 8, 9, 23, 25, 40, 41, 42], "tones": ["straw"], "gap": [6, 24], "seed": 135, "p": 1,
  "open": 0.004, "water": {"px": 160, "boost": 0.4}, "clumps": {"n": 60, "r": [120, 320], "boost": 0.03, "seed": 45}}]
keep = [(170 - SX, FANG_Y), (EDO_X, HR - 200 - SY), JUNC, (WR - 200 - SX, EAST_Y)]
F = {"why": "the grass as the Rohan levels show it; nothing on the roads or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [140] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["straw", "earth"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'wold.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY)
