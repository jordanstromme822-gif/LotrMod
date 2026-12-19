# writes tools/region/foothills.*.json (Phase 3 region 29: the southern foothills, 2026-12-19)
# run from the repo root: python3 tools/region/foothills_gen.py   (reads the last build's ground pkl for the trim offset;
# FH_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle, struct
OX, OY = 26000, 21000                 # layout px of design (0, 0): south-west of the Pelennor, under the mountains
T = 'tools/region/'
WORK = os.environ.get('FH_WORK', 'scratchpad/foothills')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# The southern foothills: the green vales under the White Mountains' southern face, west of the Pelennor towards
# Lossarnach (RK V 1: the men of Lossarnach come down to Minas Tirith from the mountains' southern vales). The road from
# the Pelennor's west end (east edge) climbs west through the meadows, over three streams that run down from the snows,
# to the White Mountains' east road (west edge). Snow lies along the north, under the peaks. No level of the game is
# this country: it shares level slot 120 with the Eastfold (the page picks it by the arrival entry, 3 or 4), grown from
# the White Mountains levels' own tiles (their olive meadows, snow and firs). The levels have no fruit trees or farm
# pieces, so the lore's farmsteads are shelter woods of the levels' firs round spots in the vales.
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
SNOW = [(-200, -200), (W_ + 200, -200), (W_ + 200, 1700), (6600, 1450), (5600, 1200), (4400, 1100), (3200, 1050), (2000, 1200), (1100, 1380), (-200, 1300)]
HILLS = [[(4300, 3000), (4900, 2900), (5000, 3250), (4500, 3400)], [(800, 2300), (1300, 2250), (1400, 2650), (900, 2700)]]
LVL = [123, 128, 126, 122, 125, 129, 124, 127]
region = {
 "name": "Foothills",
 "why": "The southern foothills as one region (Phase 3, 2026-12-19): the green vales under the White Mountains' southern face west of the Pelennor, the road up from the Pelennor to the mountains over the streams from the snows, grown from the White Mountains levels' own tiles in level slot 120, which it shares with the Eastfold.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 29, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the vales between the White Mountains (north) and the low hills towards Lossarnach (south), open to the Pelennor (east) and the mountains' east road (west)",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 220,
 "blocks": [],
 "source_levels": LVL,
 "fringe": "tone", "bank_cols": True,
 "ground_walkable": 1, "tone_clean": 2,
 "void_polys": [L(h) for h in HILLS], "why_void_polys": "two rocky knolls in the meadows",
 "rivers": [dict(pts=L(q), w=150, wobble=18, meander=[40, 700], fords=[list(L([f])[0]) + [120]],
                 note="a stream down from the snows to the vales (%d of 3), with the road's ford" % (k + 1)) for k, (q, f) in enumerate(zip(STREAMS, FORDS))],
 "why_rivers": "streams from the snows, the page's water (as Rohan's), each forded where the road crosses",
 "tones": {
  "grass": {"levels": [123, 128, 125], "top": 60, "grass": 1, "gr": [-6, 6], "lum": [100, 150], "why": "the levels' own olive meadow grass (the Campsite, the Hidden Trail, the Foothills)"},
  "snow": {"levels": LVL, "top": 200, "snow": 175, "lum": [214, 240], "with": "grass", "wob": 0.8, "inside": [L(SNOW)],
           "why": "the levels' own snow along the north, under the peaks"},
  "track": {"levels": LVL, "top": 200, "snow": 175, "lum": [200, 240], "with": "grass", "redraw": True, "dry_own": True,
            "paths": [dict(q, pts=L(q['pts'])) for q in roads], "why": "the road: trodden old snow (March, RK V; the levels have no earth or cobbled paths, and their stony ground shows as specks in the grass)"},
 },
}
open(T + 'foothills.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'whitemts.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
m.pop('block_void', None); m['region_levels'] = LVL   # the levels' own ridges and rock (their palette 3 slate ramp, 'recolour')
wm = json.load(open(T + 'wold.mountains.json'))
m['river_water'] = wm['river_water']; m['water_tone'] = wm['water_tone']
PASS, DEEP = 260, 700
m.update({"open": [[WR - DEEP, EY - PASS // 2 + SY, WR + 40, EY + PASS // 2 + SY], [-40, WY - PASS // 2 + SY, DEEP + SX, WY + PASS // 2 + SY]],
          "no_lone_rock": 0, "rock_pockets": 6000, "min_piece": 400, "under_tone": ["snow"],
          "why": "the White Mountains' southern face over the vales, their own rock and snow ledges (as the White Mountains region); key colour palette 7 index 12; the streams' water as Rohan's",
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
                "props": "the White Mountains levels' own firs, snow trees, spires and boulders, each with its root shadow",
                "ground": "the olive meadows, the snow under the peaks, the road and the three streams with their fords",
                "mountains": "the White Mountains' southern face and the knolls, and the streams' water",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "firs in shelter woods, stands and alone on the meadows, snow trees and spires on the snow",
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
w15 = struct.unpack_from('<4I', rom, 0x69A58 + 0x4C * 123 + 4 * 15)
HH = reg_['H'] if reg_ else 100
pack = {
 "slot": 120, "tileset_level": 123,
 "shared": True, "file": "R120f",
 "why_shared": "slot 120 also holds the Eastfold (arrivals 0-2); the page picks this region by the hero's arrival entry (3 from the Pelennor, 4 from the White Mountains) and writes its level and object records (043 'tab')",
 "levels": [{"level": 120}],
 "why_levels": "slot 120 (empty in the game: two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {str(15 + k): hex(v) for k, v in enumerate(w15)},
 "why_entry_words": "the White Mountains levels' own palette and the rest of their level entry (level 123's words 15-18)",
 "base": "0x1D41000", "table_room": 32,
 "why_base": "tools/region/banks.py: clear of its neighbours the White Mountains (from 0) and the Pelennor (2.0-3.0 MB)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'foothills.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Pelennor arrival": arrivals[0][:2], "White Mountains arrival": arrivals[1][:2]}
for k, f in enumerate(FORDS): W["ford %d" % (k + 1)] = r(*f)
W.update({"snow north": r(4400, 800), "east meadows": r(6300, 2000), "south vale": r(4300, 3600), "west vale": r(2400, 3100), "mid meadow": r(4500, 1600)})
open(T + 'foothills.walk.json', 'w').write(json.dumps(W, indent=1))
FIR_G = [50, 112, 113, 88, 177]
FIR_S = [88, 177, 178]
SNOWTREE = [171]
SPIRE = [92, 93, 99, 119, 123, 139, 126, 142]
ROCK = [101, 103]
keep = [(W_ - 260, EY), (170, WY)] + FORDS
FARMS = [r(6200, 3100), r(4800, 2900), r(3000, 2800), r(2600, 3300), r(1500, 2400), r(6600, 2300)]
F = {"why": "the vales as the White Mountains levels show them: olive meadows with the levels' firs in shelter woods, stands and alone, snow trees and spires up on the snow; nothing on the road, the fords or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [160] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["grass", "snow"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "the farmsteads' shelter woods: firs close together round six spots in the vales", "ids": FIR_G, "tones": ["grass"], "gap": [6, 12], "flat": 0.6, "seed": 201, "p": 1,
         "open": 0.0, "farms": {"at": FARMS, "r": 260, "boost": 0.05}},
        {"kind": "grove", "why": "firs in stands on the meadows", "ids": FIR_G, "tones": ["grass"], "gap": [8, 16], "flat": 0.6, "seed": 202, "p": 1,
         "open": 0.001, "clumps": {"n": 26, "r": [100, 240], "boost": 0.05, "seed": 92}},
        {"kind": "grove", "why": "a few lone firs out on the meadows", "ids": FIR_G, "tones": ["grass"], "gap": [40, 90], "seed": 203},
        {"kind": "grove", "why": "the levels' snow-laden trees and firs on the snow", "ids": SNOWTREE + FIR_S, "tones": ["snow"], "gap": [20, 50], "flat": 0.7, "seed": 204, "p": 0.6},
        {"kind": "grove", "why": "the levels' rock spires standing out of the snow", "ids": SPIRE, "tones": ["snow"], "gap": [24, 60], "seed": 205, "p": 0.5},
        {"kind": "grove", "why": "the levels' snow-capped boulders, few", "ids": ROCK, "tones": ["snow", "grass"], "gap": [40, 100], "seed": 206, "p": 0.5}]}}
open(T + 'foothills.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY, 'fords', FORDS)
