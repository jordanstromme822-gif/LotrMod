# writes tools/region/westfold.*.json (Phase 3 region 24: the Westfold, 2026-12-17)
# run from the repo root: python3 tools/region/westfold_gen.py   (reads the last build's ground pkl for the trim offset;
# WF_WORK names the build's work folder, default scratchpad/westfold)
import json, os, pickle
OX, OY = 46000, 21500                 # layout px of design (0, 0): a free stretch east of Amon Sul (the 3D World places it)
T = 'tools/region/'
WORK = os.environ.get('WF_WORK', 'scratchpad/westfold')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# The Westfold (Westfold Vale): Rohan's grassland west of Edoras, between Isengard (north, the road down from the Isen's
# crossing), Helm's Deep (west, the Deeping-coomb's mouth) and Edoras (east, the road on along the mountains' feet). Lore
# (TT III 7-8): the Westfold's farms and the road that runs from the Fords of Isen east to Edoras; the White Mountains'
# northern spurs close it in the south. No level of the game is this country: level slot 118 (an empty Amon Sul level the
# game never loads) holds it, all of its ground grown from the Rohan levels' own tiles.
KX, KY = 1.7, 1.5                     # v333: grown from the 4400 x 2600 draft (1.8 x, v348: 1.7 so the map stays under the game's 255-cell = 8160 px width, a byte at 0x03005878)
S = lambda x, y: (round(x * KX), round(y * KY))
W_, H_ = S(4400, 2600)                # design size
POLY = [(0, 1380), (260, 1180), (820, 900), (1500, 640), (1840, 380), (1860, 0), (2240, 0), (2300, 380), (2700, 620),
        (3300, 820), (3900, 1100), (4300, 1440), (4700, 1560), (4700, 1960), (4300, 2080), (3900, 2280), (3200, 2420), (2400, 2480), (1500, 2440),
        (800, 2300), (300, 2120), (0, 1980)]
POLY = [S(x, y) for x, y in POLY]
pk = WORK + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
# design px -> region px: the region's cell (0, 0) is layout cell origin_cell (relative to OX, OY)
SX, SY = -OC[0] * 32, -OC[1] * 32
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300   # the map's right edge (region px)
WEST_Y, EAST_Y, NORTH_X = S(0, 1660)[1], S(0, 1760)[1], S(2050, 0)[0]
JUNC = S(2050, 1560)
roads = [
 dict(pts=[(0, 1660), (420, 1700), (900, 1680), (1450, 1620), JUNC, (2650, 1640), (3200, 1720), (3800, 1780), (4300, 1760), (4800, 1760)],
      w=88, wobble=5, note="the road from the Fords of Isen (Helm's Deep's east pass) east across the Westfold to Edoras"),
 dict(pts=[JUNC, (2110, 1200), (2030, 820), (2080, 420), (2050, 0)], w=76, wobble=5,
      note="the road north out of the Westfold toward the Isen and Isengard"),
]
for q in roads: q['pts'] = [p if p == JUNC else S(*p) for p in q['pts']]
region = {
 "name": "Westfold",
 "why": "The Westfold as one region (Phase 3, 2026-12-17): Rohan's grassland between Helm's Deep (west), Isengard (north) and Edoras (east), grown from the Rohan levels' own tiles in the empty level slot 118.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 24, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the vale: wide in the middle, open to the west (the Deeping-coomb), the east (Edoras) and a neck north toward the Isen",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 118,
 "blocks": [],
 "source_levels": [113, 114, 111, 112, 109, 110, 108],
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "tones": {
  "straw": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [60, 100], "why": "Rohan's straw-gold grass, the levels' own"},
  "earth": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [10, 45], "blobs": [3.5, 1.5], "with": "straw",
            "why": "the levels' grey earth, as rounded patches through the grass"},
  "track": {"levels": [108, 109, 110, 111, 112, 113, 114], "top": 60, "grass": 1, "warm": [10, 45], "with": "straw", "redraw": True,
            "paths": [dict(q, pts=L(q['pts'])) for q in roads], "why": "the road: the levels' bare earth, trodden"},
 },
 "ground_walkable": 1,
}
open(T + 'westfold.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'edoras.mountains.json'))
for k in [k for k in m if k.startswith('why')] + ['river_water', 'water_tone']: m.pop(k, None)
PASS = 260
m.update({"open": [r(-40, WEST_Y - PASS // 2) + r(700, WEST_Y + PASS // 2),   # v348: 700 deep as the other two (200 left the west arrival walled in)
                   [WR - 700, EAST_Y - PASS // 2 + SY, WR + 40, EAST_Y + PASS // 2 + SY],
                   r(NORTH_X - PASS // 2, -40) + r(NORTH_X + PASS // 2, 700)],
          "why": "The White Mountains' northern spurs round the vale, grey limestone as at Helm's Deep and Edoras; key colour palette 7 index 8 (no Rohan tile uses it; row 14 is the sky bank the day cycle rewrites)",
          "why_open": "the three passes where the roads leave: west to Helm's Deep, east to Edoras, north to Isengard"})
open(T + 'westfold.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'amonsul.build.json'))
b['name'] = 'Westfold'
for s in b['steps']:
    s['run'] = [[a.replace('amonsul', 'westfold').replace('R121.', 'R118.') for a in q] for q in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = '108,109,110,111,112,113,114'
    if s['id'] == 'picture': s['run'] = [['tools/region/w3d_over.py', '{ROM}', '{mountains}', '{forest}', '108,109,110,111,112,113,114', '{OUT}/R118.webp']]   # with the trees and stones
    s['why'] = {"borders": "which region owns each 100 px square; the Westfold draws its own outline (land_poly)",
                "props": "the Rohan levels' own bushes, stones and haystacks, each with its root shadow",
                "ground": "the vale's straw grass, earth patches and the roads",
                "mountains": "the White Mountains' spurs round the vale",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "bushes and stones scattered over the grass",
                "pack": "the region file: its doors to Helm's Deep, Edoras and Isengard and their arrivals",
                "picture": "the 3D World picture (maps/x/R118.webp)"}[s['id']]
open(T + 'westfold.build.json', 'w').write(json.dumps(b, indent=1))

HH = reg_['H'] if reg_ else 100
def stack(x, y0, y1, w, level, entry, note):   # touch boxes under 128 px each, stacked down a pass
    out, y, k = [], y0, 0
    while y < y1:
        h = min(100, y1 - y); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); y += h; k += 1
    return out
def row(y, x0, x1, h, level, entry, note):     # the same across a pass running north
    out, x, k = [], x0, 0
    while x < x1:
        w = min(100, x1 - x); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); x += w; k += 1
    return out
WX, EX, NY = 16 - SX, WR - 48 - SX, 16 - SY   # design px: the map's own edges
doors = (stack(WX + SX, WEST_Y - 160 + SY, WEST_Y + 160 + SY, 32, 46, 4, "the west pass: out to Helm's Deep's east pass (its entry 4)")
         + stack(EX + SX, EAST_Y - 160 + SY, EAST_Y + 160 + SY, 32, 108, 3, "the east pass: on along the mountains' feet to Edoras (its entry 3, the west pass)")
         + row(NY + SY, NORTH_X - 150 + SX, NORTH_X + 150 + SX, 32, 51, 5, "the north road: up to Isengard's south road (its entry 5)"))
arrivals = [[NORTH_X - 12 + SX, 190, 0, 3, "in from Isengard's south road, at the north pass, facing south"],
            [170, WEST_Y - 10 + SY, 1, 1, "in from Helm's Deep's east pass, at the west pass, facing east"],
            [WR - 260, EAST_Y - 10 + SY, 2, 2, "in from Edoras' west pass, at the east pass, facing west"]]
pack = {
 "slot": 118, "tileset_level": 108,
 "shared": True,
 "why_shared": "(v336) slot 118 also holds the Druadan Forest road (arrivals 3 and 4); the page picks the Westfold by the hero's arrival entry (0 Isengard, 1 Helm's Deep, 2 Edoras) and writes its level and object records (043 'tab')",
 "levels": [{"level": 118}],
 "why_levels": "slot 118 (Amon Sul's Campsite in the level list, empty: no map the game shows, two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {"15": "0x8aa7ec8", "16": "0x828d1f8", "17": "0x82a9374", "18": "0x10040"},
 "why_entry_words": "the Rohan levels' own palette and the rest of their level entry (108's words 15-18): slot 118's are Amon Sul's",
 "base": "0x1F04000", "table_room": 32,
 "why_base": "tools/region/banks.py: the lowest range clear of Isengard (0-1.78 MB), Helm's Deep (2.00-2.51 MB) and Edoras (0-1.19 MB)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'westfold.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"north arrival": arrivals[0][:2], "west arrival": arrivals[1][:2], "east arrival": arrivals[2][:2],
     "junction": r(*JUNC), "mid north road": r(*S(2070, 900)), "mid west road": r(*S(900, 1680)), "mid east road": r(*S(3200, 1720))}
open(T + 'westfold.walk.json', 'w').write(json.dumps(W, indent=1))
# the Rohan levels' own pieces (props_scan ids, LEVELS 108-114): a few lone trees and bushes, stones, grass tufts, rare
# boulders; the wold is open grassland, so everything is far apart
GROVES = [   # biggest first: a pass keeps its gap from every foot placed before it. v333: clumps and lone strays, more at
             # the mountains' feet, few on the open grass (forest.py's density, the chance a spot is tried: open / foot / clumps)
 {"kind": "grove", "why": "great boulders, mostly under the mountains", "ids": [20, 30, 55], "tones": ["straw"], "gap": [30, 80], "seed": 121, "p": 1,
  "open": 0.00008, "foot": {"px": 200, "boost": 0.012}, "clumps": {"n": 14, "r": [50, 110], "boost": 0.012, "seed": 31}},
 {"kind": "grove", "why": "trees and bushes in clumps, a few strays", "ids": [1, 10, 21, 43, 47, 51, 58, 66, 74], "tones": ["straw"], "gap": [8, 30], "seed": 119, "p": 1,
  "open": 0.00012, "foot": {"px": 240, "boost": 0.015}, "clumps": {"n": 40, "r": [70, 170], "boost": 0.15, "seed": 32}},
 {"kind": "grove", "why": "stones, in scatters", "ids": [6, 14, 18, 19, 75], "tones": ["straw", "earth"], "gap": [10, 40], "seed": 120, "p": 1,
  "open": 0.0003, "foot": {"px": 200, "boost": 0.015}, "clumps": {"n": 30, "r": [60, 150], "boost": 0.02, "seed": 33}},
 {"kind": "grove", "why": "grass tufts, thicker in patches", "ids": [3, 8, 9, 23, 25, 40, 41, 42], "tones": ["straw"], "gap": [8, 30], "seed": 118, "p": 1,
  "open": 0.004, "clumps": {"n": 60, "r": [120, 320], "boost": 0.03, "seed": 34}}]
keep = [(NORTH_X, 190 - SY), (170 - SX, WEST_Y), (WR - 260 - SX, EAST_Y), JUNC]
F = {"why": "the grass as the Rohan levels show it; nothing on the roads or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [140] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["straw", "earth"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'westfold.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'H', HH, 'shift', SX, SY)
