# writes tools/region/druadan.*.json (Phase 3 region 27: the Druadan Forest road, 2026-12-18)
# run from the repo root: python3 tools/region/druadan_gen.py   (reads the last build's ground pkl for the trim offset;
# DR_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle, struct
OX, OY = 56500, 26500                 # layout px of design (0, 0): a free stretch south of the Wold, inside the border grid (x < 79500)
T = 'tools/region/'
WORK = os.environ.get('DR_WORK', 'scratchpad/druadan')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# The Druadan Forest road, Anorien: the Great West Road east from the beacon hills under Amon Din and along the north
# eaves of the Druadan Forest, then down to the Pelennor by the slopes of Mindolluin. Lore (RK V 5, 'The Ride of the
# Rohirrim'): the Rohirrim camped in the forest under Eilenach; orcs held the road near Amon Din, and Ghan-buri-Ghan
# led the host by the forgotten Stonewain Valley, a cart road of Gondor hidden in a long dale south of the hills, back
# to the road near the Pelennor. No level of the game is this country: it shares level slot 118 with the Westfold (the
# page picks it by the arrival entry, 3 or 4), grown from the slopes of Mindolluin's own tiles (the game's second
# Pelennor tile set, the same golden autumn trees and dry straw).
W_, H_ = 7600, 4000                   # design size
WEST_Y, EAST_Y = 1300, 2700
POLY = [(0, 900), (700, 700), (1500, 600), (2300, 500), (2550, 950), (2900, 1020), (3300, 980), (3550, 520), (4300, 450),
        (5200, 600), (6100, 900), (6900, 1400), (7600, 2100), (7600, 3200), (7000, 3500), (6200, 3600), (5300, 3650),
        (4200, 3700), (3000, 3600), (2000, 3300), (1300, 2700), (600, 1900), (0, 1750)]
# Amon Din: the beacon hill's rock spur comes down from the north between 2300 and 3550 (the notch in POLY)
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32     # design px -> region px
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300   # the map's right and bottom edges (region px)
HR = reg_['H'] * 32 if reg_ else H_ + 300
FORK, REJOIN = (1500, 1250), (6450, 2350)
ROAD = [(0, WEST_Y), (800, 1280), FORK, (2300, 1250), (2900, 1330), (3500, 1260), (4500, 1400), (5500, 1750), (6100, 2050),
        REJOIN, (7000, 2600), (W_, EAST_Y)]
STONEWAIN = [FORK, (1700, 1800), (2200, 2450), (3000, 2950), (4000, 3200), (5000, 3150), (5800, 2850), REJOIN]
roads = [
 dict(pts=ROAD, w=88, wobble=5, note="the Great West Road, from Anorien's beacon hills (west) under Amon Din, along the forest's north eaves and down to the Pelennor (east)"),
 dict(pts=STONEWAIN, w=60, wobble=6, note="the Stonewain Valley: Gondor's forgotten cart road through the hidden dale south of the forest"),
]
# a long ridge of the hills between the forest and the Stonewain dale, open at both ends (the dale's ways in)
RIDGE = [(2300, 2050), (3100, 2400), (4100, 2600), (5000, 2550), (5600, 2350), (5650, 2470), (5050, 2700), (4100, 2780),
         (3050, 2600), (2250, 2200)]
region = {
 "name": "Druadan",
 "why": "The Druadan Forest road as one region (Phase 3, 2026-12-18): the Great West Road from Anorien to the Pelennor under Amon Din and the Druadan Forest, with the Stonewain Valley's hidden road, grown from Mindolluin's levels' own tiles in level slot 118, which it shares with the Westfold.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 27, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the road's country between the beacon hills (west) and the Pelennor's slopes (east): Amon Din's spur from the north, the White Mountains' foothills along the south",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 218,
 "blocks": [],
 "source_levels": [103, 100, 105, 107, 102],
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "ground_walkable": 1, "pale_clean": 40, "rim_erode": 4, "tone_clean": 2, "band_w": 8, "band_sm": 6.0,
 "void_polys": [L(RIDGE)],
 "why_void_polys": "the ridge between the forest and the Stonewain dale",
}
straw = {"levels": [103, 100, 105, 107, 102], "top": 20, "grass": 1, "specks": {"warm_lo": 15, "lum_hi": 185, "red_hi": 44, "n": 1}}
region["tones"] = {
 "straw": dict(straw, gr=[-48, -22], lum=[108, 160], why="the levels' own dry straw grass"),
 "earth": dict(straw, gr=[-26, -8], lum=[70, 108], warm=[0, 50], blobs=[3.5, 1.5], **{"with": "straw"}, why="the levels' brown earth in rounded patches (the forest floor)"),
 "track": dict(straw, top=40, specks={"warm_lo": 0, "lum_hi": 200, "n": 6}, gr=[-26, -8], lum=[70, 108], warm=[0, 50], **{"with": "straw"}, redraw=True,
               paths=[dict(q, pts=L(q['pts'])) for q in roads], why="the roads: the levels' bare earth, trodden"),
}
open(T + 'druadan.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'mindolluin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
m.pop('block_void', None)
PASS, DEEP = 260, 700
m.update({"open": [r(-40, WEST_Y - PASS // 2) + r(DEEP, WEST_Y + PASS // 2),
                   [WR - DEEP, EAST_Y - PASS // 2 + SY, WR + 40, EAST_Y + PASS // 2 + SY]],
          "no_lone_rock": 0, "rock_pockets": 6000, "min_piece": 400,
          "why_min_piece": "the ridge stands alone in the land on purpose (no_lone_rock off), so crumbs of rock are dropped by size",
          "why": "Mindolluin's grey stone round the road's country and in the forest ridge; key colour palette 7 index 3 (none of the five levels' tiles use row 7)",
          "why_open": "the two ways out: west to Anorien's beacon hills, east down to the Pelennor (Mindolluin's north road)",
          "why_rock_pockets": "ground cut off by the ridge or the hills turns to rock (no unreachable ground)"})
open(T + 'druadan.mountains.json', 'w').write(json.dumps(m, indent=1))

LV = '103,100,105,107,102'
b = json.load(open(T + 'eastfold.build.json'))
b['name'] = 'Druadan'
for s in b['steps']:
    s['run'] = [[a.replace('eastfold', 'druadan').replace('R120.', 'R118d.').replace('108,109,110,111,112,113,114', LV) for a in q] for q in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = LV
    s['why'] = {"borders": "which region owns each 100 px square; the Druadan road draws its own outline (land_poly)",
                "props": "Mindolluin's levels' own golden trees, bushes and grey boulders, each with its root shadow",
                "ground": "the straw, the forest floor's earth, the Great West Road and the Stonewain road",
                "mountains": "Amon Din's spur, the forest ridge and the White Mountains' foothills round the road",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "the Druadan Forest: golden trees close together between the road and the ridge, thinner elsewhere",
                "pack": "the region file (shares slot 118): its doors to Anorien and Mindolluin and their arrivals (entries 3 and 4)",
                "picture": "the 3D World picture (maps/x/R118d.webp)"}[s['id']]
open(T + 'druadan.build.json', 'w').write(json.dumps(b, indent=1))

def stack(x, y0, y1, w, level, entry, note):   # touch boxes under 128 px each, stacked down a pass
    out, y, k = [], y0, 0
    while y < y1:
        h = min(100, y1 - y); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); y += h; k += 1
    return out
doors = (stack(16, WEST_Y - 160 + SY, WEST_Y + 160 + SY, 32, 90, 4, "the Great West Road, west edge: back to Anorien's beacon hills (its east road end, entry 4)")
         + stack(WR - 48, EAST_Y - 160 + SY, EAST_Y + 160 + SY, 32, 103, 3, "the Great West Road, east edge: down to the Pelennor (Mindolluin's north road, its entry 3)"))
arrivals = [[170, WEST_Y - 10 + SY, 3, 1, "in from Anorien along the Great West Road, at the west edge, facing east"],
            [WR - 260, EAST_Y - 10 + SY, 4, 2, "in from the Pelennor (Mindolluin's north road), at the east edge, facing west"]]
rom = open(os.environ.get('ROM', 'C:/Users/jorda/lotrmod-rom/orig.gba'), 'rb').read()
w15 = struct.unpack_from('<4I', rom, 0x69A58 + 0x4C * 103 + 4 * 15)
HH = reg_['H'] if reg_ else 100
pack = {
 "slot": 118, "tileset_level": 103,
 "shared": True, "file": "R118d",
 "why_shared": "slot 118 also holds the Westfold (arrivals 0-2); the page picks this region by the hero's arrival entry (3 from Anorien, 4 from the Pelennor) and writes its level and object records (043 'tab')",
 "levels": [{"level": 118}],
 "why_levels": "slot 118 (Amon Sul's in the level list, empty: two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {str(15 + k): hex(v) for k, v in enumerate(w15)},
 "why_entry_words": "Mindolluin's levels' own palette and the rest of their level entry (103's words 15-18)",
 "base": "0x1D71000", "table_room": 32,
 "why_base": "tools/region/banks.py: 0.94 MB into the window, clear of its neighbours Mindolluin (0-0.94 MB) and Anorien (3.00-3.29 MB)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'druadan.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Anorien arrival": arrivals[0][:2], "Pelennor arrival": arrivals[1][:2], "fork": r(*FORK), "rejoin": r(*REJOIN),
     "under Amon Din": r(2900, 1330), "forest road": r(4500, 1400), "Stonewain west": r(2200, 2450), "Stonewain mid": r(4000, 3200),
     "Stonewain east": r(5800, 2850)}
open(T + 'druadan.walk.json', 'w').write(json.dumps(W, indent=1))
TREES = [13, 33, 38, 45, 47, 54, 55, 56, 109, 111, 117, 121, 126, 131, 192]
STONES = [34, 40, 41, 43, 61, 67, 112, 113, 119, 120, 190, 195, 197, 198]
THICKET = [140, 141, 142, 149, 153, 154, 160, 167, 187, 242]   # the Outpost's and the Footpath's russet brakes
# (the Footpath's standing stones, 196 208 232 247 248, were tried as the Woses' watch-stones: cut from their ground
# they are thin grey lines, so they are left out)
FX0, FY0, FX1, FY1 = [max(0, v) for v in r(1700, 1350) + r(6300, 2700)]   # the forest: between the road and the ridge
GROVES = [   # biggest first: a pass keeps its gap from every foot placed before it
 {"kind": "grove", "why": "the Druadan Forest: golden trees close together between the road and the ridge", "ids": TREES, "tones": ["straw", "earth"], "gap": [2, 10], "seed": 181, "p": 1,
  "area": [FX0, FY0, FX1, FY1], "open": 0.02, "foot": {"px": 400, "boost": 0.03}, "clumps": {"n": 30, "r": [140, 320], "boost": 0.06, "seed": 61}},
 {"kind": "grove", "why": "the forest's russet undergrowth, in brakes between the trees", "ids": THICKET, "tones": ["straw", "earth"], "gap": [4, 16], "seed": 184, "p": 1,
  "area": [FX0, FY0, FX1, FY1], "open": 0.002, "clumps": {"n": 26, "r": [90, 200], "boost": 0.12, "seed": 64}},
 {"kind": "grove", "why": "boulders under the hills", "ids": STONES, "tones": ["straw", "earth"], "gap": [30, 80], "seed": 182, "p": 1,
  "open": 0.00008, "foot": {"px": 220, "boost": 0.015}, "clumps": {"n": 14, "r": [50, 110], "boost": 0.012, "seed": 62}},
 {"kind": "grove", "why": "trees in the Stonewain dale and on the hills' feet, in clumps, a few strays", "ids": TREES, "tones": ["straw", "earth"], "gap": [8, 30], "seed": 183, "p": 1,
  "open": 0.0002, "foot": {"px": 260, "boost": 0.02}, "clumps": {"n": 36, "r": [80, 190], "boost": 0.12, "seed": 63}}]
keep = [(170 - SX, WEST_Y), (WR - 260 - SX, EAST_Y), FORK, REJOIN]
F = {"why": "the road's country as Mindolluin's levels show it: dry straw, the forest's golden trees, grey boulders; nothing on the roads or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [140] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["straw", "earth"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'druadan.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY)
