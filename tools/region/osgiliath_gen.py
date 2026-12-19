# writes tools/region/osgiliath.*.json (Phase 3 region 30: Osgiliath and South Ithilien, 2026-12-19)
# run from the repo root: python3 tools/region/osgiliath_gen.py   (reads the last build's ground pkl for the trim offset;
# OS_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle, struct
OX, OY = 49000, 7000                  # layout px of design (0, 0): east of the Pelennor camps, south of the Black Road
T = 'tools/region/'
WORK = os.environ.get('OS_WORK', 'scratchpad/osgiliath')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# Osgiliath and South Ithilien: the walk the game skips between the Pelennor and the Ephel Duath. Lore (TT IV 7, RK V 4,
# RK V 10): the Rammas' east road from the Pelennor runs down to Osgiliath, the ruined city on both banks of the Anduin,
# its great bridge broken; over the river the road climbs east through Ithilien's woods to the Cross-roads, where the
# North road goes to the Morannon (the Black Road) and the road east goes up the Morgul Vale. The river road south from
# the ruins leads to the camps on the southern Pelennor. No level of the game is this country: it shares level slot 118
# with the Westfold and the Druadan Forest road (the page picks it by the arrival entry, 5 to 8), grown from the Black
# Gate set's Ithilien level (60: its green grass, grey path, trees and flowering shrubs; the Black Road's olive ground
# and rubble heaps for the ruins), the Anduin as the Anduin's own water.
W_, H_ = 7600, 4400                   # design size
WY, CX, NEY, SEY = 1500, 1100, 900, 3300   # the road ends: west (the Pelennor), south (the camps), east-north (the Black Road), east-south (the Morgul Vale)
POLY = [(0, 900), (600, 400), (1800, 250), (3200, 150), (4600, 250), (6000, 150), (7300, 300), (W_, 600), (W_, 3700),
        (7200, 4200), (5600, 4300), (4000, 4250), (2600, 4350), (1350, H_), (850, H_), (300, 3600), (0, 2500)]
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32     # design px -> region px
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300
HR = reg_['H'] * 32 if reg_ else H_ + 300
FORK = (4900, 2150)
MAIN = [(0, WY), (900, 1560), (1700, 1750), (2300, 1880), (2900, 1950), (3600, 1980), (4300, 2050), FORK]
SOUTH = [(1500, 1680), (1450, 2400), (1250, 3200), (CX, H_)]
NORTH = [FORK, (5500, 1650), (6300, 1150), (7000, NEY), (W_, NEY)]
EAST = [FORK, (5700, 2650), (6500, 3150), (W_, SEY)]
roads = [dict(pts=MAIN, w=72, wobble=8, note="the Rammas' east road from the Pelennor (west) down through the ruins of Osgiliath, over the Anduin at the broken bridge, up into Ithilien to the Cross-roads"),
         dict(pts=SOUTH, w=60, wobble=10, note="the river road south from the west ruins to the camps on the southern Pelennor"),
         dict(pts=NORTH, w=64, wobble=10, note="the Cross-roads' north road through Ithilien towards the Morannon (the Black Road)"),
         dict(pts=EAST, w=64, wobble=10, note="the Cross-roads' east road up towards the Morgul Vale")]
ANDUIN = [(2550, -80), (2700, 800), (2650, 1700), (2800, 2600), (2700, 3500), (2850, H_ + 80)]
def cross(A, B):   # where two polylines meet (design px)
    for (a, b) in zip(A[:-1], A[1:]):
        for (c, d) in zip(B[:-1], B[1:]):
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if not den: continue
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 <= t <= 1 and 0 <= u <= 1: return (round(a[0] + t * (b[0] - a[0])), round(a[1] + t * (b[1] - a[1])))
FB = cross(MAIN, ANDUIN)
def along(P, x):   # the road's y at design x (MAIN runs west to east)
    for a, b in zip(P[:-1], P[1:]):
        if a[0] <= x <= b[0]: return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
# the broken great bridge: a causeway of fallen stone along the road over the river (a chain of small dry spots, not
# one round ford), with the bridge's rubble piled along both its sides
CAUSE = [(x, round(along(MAIN, x))) for x in range(FB[0] - 420, FB[0] + 421, 55)]
CAUSE_POLY = [(CAUSE[0][0] - 60, CAUSE[0][1] - 130), (CAUSE[-1][0] + 60, CAUSE[-1][1] - 130), (CAUSE[-1][0] + 60, CAUSE[-1][1] + 130), (CAUSE[0][0] - 60, CAUSE[0][1] + 130)]
RUINS = [[(1650, 1350), (1950, 1180), (2250, 1320), (2560, 1250), (2600, 1700), (2520, 2150), (2580, 2450), (2250, 2380),
          (1950, 2560), (1750, 2300), (1450, 2250), (1550, 1900), (1380, 1600)],
         [(2950, 1300), (3250, 1420), (3550, 1300), (3800, 1550), (3700, 1850), (3950, 2150), (3650, 2450), (3350, 2350),
          (3050, 2600), (2950, 2200), (3000, 1750)]]
HILLS = [[(4300, 600), (4900, 450), (5200, 900), (4700, 1250), (4300, 1050)],
         [(5300, 3300), (6000, 3500), (5800, 3950), (5200, 3800)],
         [(600, 2900), (900, 2800), (1000, 3300), (650, 3350)]]
region = {
 "name": "Osgiliath",
 "why": "Osgiliath and South Ithilien as one region (Phase 3, 2026-12-19): the ruined city on both banks of the Anduin and Ithilien's woods up to the Cross-roads, between the Pelennor, its camps, the Black Road and the Morgul Vale; grown from the Black Gate set's Ithilien level in level slot 118, which it shares with the Westfold and the Druadan Forest road.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 30, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the Anduin's valley at Osgiliath and Ithilien's slopes, open to the Pelennor (west), its camps (south), the Black Road and the Morgul Vale (east)",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 221,
 "blocks": [],
 "source_levels": [60, 59],
 "fringe": "tone", "bank_cols": True,
 "ground_walkable": 1, "tone_clean": 2,
 "void_polys": [L(h) for h in HILLS], "why_void_polys": "rocky knolls in Ithilien's woods and one on the Pelennor side",
 "rivers": [dict(pts=L(ANDUIN), w=420, wobble=24, meander=[40, 900], fords=[list(L([q])[0]) + [88] for q in CAUSE],
                 note="the Anduin through Osgiliath; the road crosses on the fallen stones of the great bridge (a narrow causeway)")],
 "why_rivers": "the Anduin, the page's Anduin water, crossed at the broken bridge",
}
region["tones"] = {
 "grass": {"levels": [60], "top": 200, "grass": 1, "gr": [18, 60], "max_tiles": 40, "why": "Ithilien's green grass (the North's own)"},
 "olive": {"levels": [59], "top": 200, "grass": 1, "gr": [2, 16], "lum": [85, 125], "max_tiles": 40, "with": "grass", "wob": 0.8, "inside": [L(q) for q in RUINS] + [L(CAUSE_POLY)],
           "why": "the ruins' trodden, burnt ground on both banks (the Black Road's own olive ground)"},
 "track": {"levels": [60], "top": 400, "grass": 0, "earth": 1, "gr": [-12, 8], "with": "grass", "redraw": True,
           "paths": [dict(q, pts=L(q['pts'])) for q in roads], "why": "the North's own grey path: the roads"},
}
open(T + 'osgiliath.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'blackgate.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
for k in ('block_void', 'bite', 'bite_keeps_open', 'quiet_block_void', 'open_keeps_block_void'): m.pop(k, None)
am = json.load(open(T + 'anduin.mountains.json'))
m['river_water'] = am['river_water']; m['water_tone'] = am['water_tone']
PASS, DEEP = 260, 700
m.update({"open": [[-40, WY - PASS // 2 + SY, DEEP + SX, WY + PASS // 2 + SY], [CX - PASS // 2 + SX, HR - DEEP, CX + PASS // 2 + SX, HR + 40],
                   [WR - DEEP, NEY - PASS // 2 + SY, WR + 40, NEY + PASS // 2 + SY], [WR - DEEP, SEY - PASS // 2 + SY, WR + 40, SEY + PASS // 2 + SY]],
          "no_lone_rock": 0, "rock_pockets": 6000, "min_piece": 400, "under_tone": ["grass"],
          "why": "the hills round the Anduin's valley: the Ephel Duath's feet (east), the Pelennor's downs (west), the Black Road's own dark rock; the Anduin's water",
          "why_open": "the four ways out: west to the Pelennor, south to its camps, east to the Black Road and the Morgul Vale",
          "why_rock_pockets": "ground cut off by the knolls or the river turns to rock (no unreachable ground)"})
open(T + 'osgiliath.mountains.json', 'w').write(json.dumps(m, indent=1))

LV = '60,59'
b = json.load(open(T + 'eastfold.build.json'))
b['name'] = 'Osgiliath'
for s in b['steps']:
    s['run'] = [[a.replace('eastfold', 'osgiliath').replace('R120.', 'R118o.').replace('108,109,110,111,112,113,114', LV) for a in q] for q in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = LV
    s['why'] = {"borders": "which region owns each 100 px square; Osgiliath draws its own outline (land_poly)",
                "props": "the Ithilien and Black Road levels' own trees, shrubs and rubble, each with its root shadow",
                "ground": "Ithilien's grass, the ruins' olive ground, the roads and the Anduin with its ford",
                "mountains": "the hills round the valley, and the river's water",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "Ithilien's woods east of the river, rubble in the ruins, lone trees on the Pelennor side",
                "pack": "the region file (shares slot 118): its doors to the Pelennor, its camps, the Black Road and the Morgul Vale and their arrivals (entries 5-8)",
                "picture": "the 3D World picture (maps/x/R118o.webp)"}[s['id']]
open(T + 'osgiliath.build.json', 'w').write(json.dumps(b, indent=1))

def stack(x, y0, y1, w, level, entry, note):   # touch boxes under 128 px each, stacked down a pass
    out, y, k = [], y0, 0
    while y < y1:
        h = min(107, y1 - y); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); y += h; k += 1
    return out
def row(y, x0, x1, h, level, entry, note):   # touch boxes under 128 px each, side by side across a pass
    out, x, k = [], x0, 0
    while x < x1:
        w = min(107, x1 - x); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); x += w; k += 1
    return out
doors = (stack(16, WY - 160 + SY, WY + 160 + SY, 32, 97, 4, "the Rammas' east road, west edge: back to the Pelennor (its east road end, entry 4)")
         + row(HR - 48, CX - 160 + SX, CX + 160 + SX, 32, 99, 3, "the river road, south edge: to the Pelennor camps (their west road, entry 3)")
         + stack(WR - 48, NEY - 160 + SY, NEY + 160 + SY, 32, 60, 3, "the north road, east edge: on to North Ithilien and the Black Road (its west way, entry 3)")
         + stack(WR - 48, SEY - 160 + SY, SEY + 160 + SY, 32, 75, 4, "the east road, east edge: up into the Morgul Vale (the vale's way west, entry 4)"))
arrivals = [[260 + SX, WY + SY, 5, 1, "in from the Pelennor along the Rammas' east road, at the west edge, facing east"],
            [CX + SX, HR - 260, 6, 0, "in from the camps along the river road, at the south edge, facing north"],
            [WR - 260, NEY + SY, 7, 2, "in from North Ithilien along the north road, at the east edge, facing west"],
            [WR - 260, SEY + SY, 8, 2, "down from the Morgul Vale along the east road, at the east edge, facing west"]]
rom = open(os.environ.get('ROM', 'C:/Users/jorda/lotrmod-rom/orig.gba'), 'rb').read()
w15 = struct.unpack_from('<4I', rom, 0x69A58 + 0x4C * 60 + 4 * 15)
HH = reg_['H'] if reg_ else 100
pack = {
 "slot": 118, "tileset_level": 60,
 "shared": True, "file": "R118o",
 "why_shared": "slot 118 also holds the Westfold (arrivals 0-2) and the Druadan Forest road (3-4); the page picks this region by the hero's arrival entry (5 from the Pelennor, 6 from its camps, 7 from the Black Road, 8 from the Morgul Vale) and writes its level and object records (043 'tab')",
 "levels": [{"level": 118}],
 "why_levels": "slot 118 (empty in the game: two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {"15": hex(w15[0]), "16": hex(w15[1]), "17": 0, "18": 0},
 "why_entry_words": "the Ithilien level's own palette (level 60's words 15-16); no back layer (as the Black Road: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground)",
 "base": "0x1D42000", "table_room": 32,
 "why_base": "tools/region/banks.py: 0.76 MB into the window, clear of its neighbours the Pelennor camps (0-0.76 MB), the Black Road (0-0.31 MB), the Pelennor (2.0-3.0 MB) and the Morgul Vale (2.0-2.74 MB)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'osgiliath.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"causeway west": r(*CAUSE[1]), "causeway east": r(*CAUSE[-2]), "Pelennor arrival": arrivals[0][:2], "camps arrival": arrivals[1][:2], "Black Road arrival": arrivals[2][:2], "Morgul arrival": arrivals[3][:2],
     "the ford": r(*FB), "west ruins": r(2000, 1900), "east ruins": r(3500, 2100), "Cross-roads": r(*FORK),
     "north woods": r(6000, 700), "south woods": r(4500, 3800), "Pelennor bank": r(900, 2500)}
open(T + 'osgiliath.walk.json', 'w').write(json.dumps(W, indent=1))
TALL = [9, 11, 22, 19, 38]
BUSH = [24, 13, 41]
HEAP = [68, 108, 55, 111]
DEAD = [52, 60, 74, 85, 95]
ROCK = [1, 29]
keep = [(260, WY), (CX, H_ - 260), (W_ - 260, NEY), (W_ - 260, SEY), FORK]
F = {"why": "Ithilien as its level shows it: green grass, big trees in woods and stands, flowering shrubs; the ruins' rubble heaps on both banks; nothing on the roads, the ford or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [160] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["grass", "olive"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "the broken bridge: its rubble piled close along both sides of the causeway (the road itself stays clear)", "ids": HEAP, "tones": ["olive", "grass"], "gap": [5, 10], "seed": 300,
         "area": [CAUSE[0][0] - 80 + SX, CAUSE[0][1] - 200 + SY, CAUSE[-1][0] + 80 + SX, CAUSE[-1][1] + 200 + SY]},
        {"kind": "grove", "why": "the ruins of Osgiliath: the Black Road's rubble heaps close together on both banks", "ids": HEAP, "tones": ["olive"], "gap": [14, 30], "seed": 301},
        {"kind": "grove", "why": "dead, twisted trees among the ruins (the Black Road's own)", "ids": DEAD, "tones": ["olive"], "gap": [30, 60], "seed": 307},
        {"kind": "grove", "why": "Ithilien's woods east of the river: the level's big trees close together", "ids": TALL, "tones": ["grass"], "gap": [10, 22], "flat": 0.7, "seed": 302, "p": 1,
         "area": [3200 + SX, 0, W_ + SX + 400, H_ + SY + 400], "open": 0.004, "clumps": {"n": 20, "r": [160, 360], "boost": 0.06, "seed": 93}},
        {"kind": "grove", "why": "Ithilien's flowering shrubs under them", "ids": BUSH, "tones": ["grass"], "gap": [9, 18], "seed": 303, "area": [3200 + SX, 0, W_ + SX + 400, H_ + SY + 400]},
        {"kind": "grove", "why": "a lone tree here and there on the Pelennor side", "ids": TALL, "tones": ["grass"], "gap": [50, 110], "flat": 0.7, "seed": 304},
        {"kind": "grove", "why": "a few lone shrubs", "ids": BUSH, "tones": ["grass"], "gap": [45, 90], "seed": 305},
        {"kind": "grove", "why": "the level's grey boulders, few", "ids": ROCK, "tones": ["grass"], "gap": [100, 190], "seed": 306}]}}
open(T + 'osgiliath.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY, 'ford', FB)
