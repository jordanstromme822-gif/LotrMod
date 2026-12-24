# writes tools/region/lebennin.*.json (Phase 3 region 28: Lebennin and the Erui crossings, 2026-12-19)
# run from the repo root: python3 tools/region/lebennin_gen.py   (reads the last build's ground pkl for the trim offset;
# LB_WORK names the build's work folder). Build twice after a change of outline: the second run fixes the edges.
import json, os, pickle, struct
OX, OY = 33000, 15500                 # layout px of design (0, 0): between the Pelennor (north) and the Anduin (south)
T = 'tools/region/'
WORK = os.environ.get('LB_WORK', 'scratchpad/lebennin')
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# Lebennin, south of the Pelennor: green fields between the White Mountains' feet and the Anduin, cut by the rivers that
# run down from the mountains to the great river. Lore (RK V 9, VI 4 and 6): Aragorn rode from the Stone of Erech
# through Lamedon and Lebennin to Pelargir, and fought the Corsairs' allies at the Crossings of Erui; the Ethir and the
# seven rivers. This is the road between the Pelennor's south end and the Anduin at the Corsair camps: it crosses the
# Erui at its Crossings (a ford) and the Sirith further south (a second ford). No level of the game is this country: it
# shares level slot 119 with the Wold (the page picks it by the arrival entry, 3 or 4), grown from the Anduin levels'
# own tiles (their green grass, cobbled paths, river water and autumn trees).
W_, H_ = 7600, 4400                   # design size
NX, SXd = 5000, 2600                  # the north (Pelennor) and south (Anduin) road ends
POLY = [(300, 400), (1500, 250), (3000, 330), (4300, 180), (4850, 0), (5150, 0), (5700, 220), (6800, 450), (7450, 1200),
        (7600, 2400), (7450, 3500), (6500, 4150), (4800, 4300), (2750, H_), (2450, H_), (1700, 4100), (700, 3650),
        (150, 2600), (0, 1400)]
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32     # design px -> region px
r = lambda x, y: [x + SX, y + SY]
WR = reg_['W'] * 32 if reg_ else W_ + 300
HR = reg_['H'] * 32 if reg_ else H_ + 300
ROAD = [(NX, 0), (4950, 600), (4600, 1250), (4250, 1700), (3800, 2300), (3350, 2900), (3000, 3500), (2700, 4000), (SXd, H_)]
roads = [dict(pts=ROAD, w=72, wobble=8, note="the south road from the Pelennor (north) over the Crossings of Erui and the Sirith ford, down to the Anduin at the Corsair camps (south)")]
ERUI = [(-60, 900), (1300, 1050), (2700, 1250), (4300, 1520), (5900, 1850), (W_ + 60, 2250)]
SIRITH = [(-60, 2450), (1500, 2800), (3200, 3150), (4900, 3350), (6400, 3550), (W_ + 60, 3800)]
def cross(A, B):   # where two polylines meet (design px)
    for (a, b) in zip(A[:-1], A[1:]):
        for (c, d) in zip(B[:-1], B[1:]):
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if not den: continue
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 <= t <= 1 and 0 <= u <= 1: return (round(a[0] + t * (b[0] - a[0])), round(a[1] + t * (b[1] - a[1])))
FE, FS = cross(ROAD, ERUI), cross(ROAD, SIRITH)
HILLS = [[(1100, 1700), (1700, 1550), (2200, 1800), (2000, 2150), (1300, 2200)],
         [(5800, 2550), (6500, 2450), (6900, 2750), (6500, 3050), (5900, 2950)]]
region = {
 "name": "Lebennin",
 "why": "Lebennin and the Erui crossings as one region (Phase 3, 2026-12-19): the green fields south of the Pelennor, the road over the Erui and the Sirith down to the Anduin, grown from the Anduin levels' own tiles in level slot 119, which it shares with the Wold.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 28, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the river country between the White Mountains' feet (west) and the Anduin's hills (east), open to the Pelennor (north) and the Anduin (south)",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 219,
 "blocks": [],
 "source_levels": [2, 3, 0, 1],
 "fringe": "tone", "bank_cols": True,
 "ground_walkable": 1, "tone_clean": 2,
 "shore_lum_hi": 215, "why_shore_lum_hi": "the banks' lip pieces without bits of the levels' white boulders (as the Anduin)",
 "void_polys": [L(h) for h in HILLS], "why_void_polys": "two of Lebennin's low hills, grey stone in the fields",
 "rivers": [dict(pts=L(ERUI), w=230, wobble=24, meander=[50, 900], fords=[list(L([FE])[0]) + [150]],
                 note="the Erui, from the mountains (west) to the Anduin (east); the road wades it at the Crossings of Erui"),
            dict(pts=L(SIRITH), w=200, wobble=24, meander=[50, 900], fords=[list(L([FS])[0]) + [140]],
                 note="the Sirith, further south, with the road's second ford")],
 "why_rivers": "two of Lebennin's rivers, the Anduin levels' own water, each with a ford where the road crosses",
}
grass = {"levels": [2, 3, 0, 1], "top": 200, "grass": 1}
region["tones"] = {
 "grass": dict(grass, gr=[8, 60], max_tiles=48, why="the levels' own green grass (the 48 tiles they use most)"),
 "dark": dict(grass, gr=[8, 60], lum=[40, 95], max_tiles=40, blobs=[5, 1.3], **{"with": "grass"}, why="the levels' darker grass in ragged patches"),
 "track": dict(grass, top=400, grass=0, earth=1, gr=[-12, 8], **{"with": "grass"}, redraw=True, paths=[dict(q, pts=L(q['pts'])) for q in roads],
               why="the levels' own cobbled path: the road"),
}
open(T + 'lebennin.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'anduin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
PASS, DEEP = 260, 700
m.update({"open": [[NX - PASS // 2 + SX, -40, NX + PASS // 2 + SX, DEEP + SY], [SXd - PASS // 2 + SX, HR - DEEP, SXd + PASS // 2 + SX, HR + 40]],
          "no_lone_rock": 0, "rock_pockets": 6000, "min_piece": 400,
          "why": "the hills of Lebennin round the river country, as round the Anduin; key colour palette 11 index 10 (no tile of the four levels shows it); the rivers' water as the Anduin's",
          "why_open": "the two ways out: north to the Pelennor, south to the Anduin",
          "why_rock_pockets": "ground cut off by the hills or the rivers turns to rock (no unreachable ground)"})
open(T + 'lebennin.mountains.json', 'w').write(json.dumps(m, indent=1))

LV = '2,3,0,1'
b = json.load(open(T + 'eastfold.build.json'))
b['name'] = 'Lebennin'
for s in b['steps']:
    s['run'] = [[a.replace('eastfold', 'lebennin').replace('R120.', 'R119l.').replace('108,109,110,111,112,113,114', LV) for a in q] for q in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = LV
    s['why'] = {"borders": "which region owns each 100 px square; Lebennin draws its own outline (land_poly)",
                "props": "the Anduin levels' own trees, shrubs and boulders, each with its root shadow",
                "ground": "the green grass, its darker patches, the road and the two rivers with their fords",
                "mountains": "the hills round the river country, and the rivers' water",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "woods on the mountains' feet and along the rivers, lone trees in the fields",
                "pack": "the region file (shares slot 119): its doors to the Pelennor and the Anduin and their arrivals (entries 3 and 4)",
                "picture": "the 3D World picture (maps/x/R119l.webp)"}[s['id']]
open(T + 'lebennin.build.json', 'w').write(json.dumps(b, indent=1))

def row(y, x0, x1, h, level, entry, note):   # touch boxes under 128 px each, side by side across a pass
    out, x, k = [], x0, 0
    while x < x1:
        w = min(100, x1 - x); out.append([x, y, w, h, level, entry, note if k == 0 else 'the same pass, box %d' % (k + 1)]); x += w; k += 1
    return out
doors = (row(16 + SY, NX - 160 + SX, NX + 160 + SX, 32, 97, 6, "the south road, north edge: up to the Pelennor (its south road end, entry 6)")
         + row(HR - 48, SXd - 160 + SX, SXd + 160 + SX, 32, 2, 3, "the south road, south edge: down to the Anduin (the Corsair camps' north road, its entry 3)"))
arrivals = [[NX + SX, 260 + SY, 3, 3, "in from the Pelennor along the south road, at the north edge, facing south"],
            [SXd + SX, HR - 260, 4, 0, "in from the Anduin along the road, at the south edge, facing north"]]
rom = open(os.environ.get('ROM', 'C:/Users/jorda/lotrmod-rom/orig.gba'), 'rb').read()
w15 = struct.unpack_from('<4I', rom, 0x69A58 + 0x4C * 2 + 4 * 15)
HH = reg_['H'] if reg_ else 100
pack = {
 "slot": 119, "tileset_level": 2,
 "shared": True, "file": "R119l",
 "why_shared": "slot 119 also holds the Wold (arrivals 0-2); the page picks this region by the hero's arrival entry (3 from the Pelennor, 4 from the Anduin) and writes its level and object records (043 'tab')",
 "levels": [{"level": 119}],
 "why_levels": "slot 119 (empty in the game: two parts with one empty group each): its empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {str(15 + k): hex(v) for k, v in enumerate(w15)},
 "why_entry_words": "the Anduin levels' own palette and the rest of their level entry (level 2's words 15-18)",
 "base": "0x1D2C000", "table_room": 32,
 "why_base": "tools/region/banks.py: 0.67 MB into the window, clear of its neighbours the Anduin (0-0.67 MB) and the Pelennor (2.0-3.0 MB)",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1,
 "rim_swappable": 1,
}
open(T + 'lebennin.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Pelennor arrival": arrivals[0][:2], "Anduin arrival": arrivals[1][:2], "Erui ford": r(*FE), "Sirith ford": r(*FS),
     "Erui north bank": r(FE[0] + 200, FE[1] - 300), "between the rivers": r(3800, 2300), "Sirith south bank": r(FS[0] - 150, FS[1] + 300),
     "north-west fields": r(1500, 700), "east fields": r(6600, 1600), "south-east fields": r(5500, 3900), "west fields": r(800, 3100)}
open(T + 'lebennin.walk.json', 'w').write(json.dumps(W, indent=1))
TALL = [29, 30, 87, 114, 121]
BUSH = [5, 14, 21, 24, 40, 54, 73, 82, 88, 102, 113, 118, 125, 126, 128, 134]
ROCK = [34, 39]
keep = [(NX, 260), (SXd, H_ - 260), FE, FS]
F = {"why": "Lebennin's fields as the Anduin levels show them: green grass, the levels' tall trees in woods and stands, orange shrubs, a few pale boulders; nothing on the road, the fords or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [r(x, y) + [160] for x, y in keep],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=q['w'] + 48) for q in roads],
     "groves": {"tones": ["grass", "dark"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "woods on the mountains' feet (west) and the hills: the levels' tall trees close together", "ids": TALL, "tones": ["grass", "dark"], "gap": [9, 20], "flat": 0.7, "seed": 191, "p": 1,
         "area": [0, 0] + r(1600, H_), "open": 0.004, "clumps": {"n": 16, "r": [160, 340], "boost": 0.06, "seed": 91}},
        {"kind": "grove", "why": "the levels' tall trees in stands on the darker grass", "ids": TALL, "tones": ["dark"], "gap": [12, 26], "flat": 0.7, "seed": 192},
        {"kind": "grove", "why": "the levels' orange shrubs under them", "ids": BUSH, "tones": ["dark"], "gap": [7, 14], "seed": 193},
        {"kind": "grove", "why": "a lone tall tree here and there on the open grass", "ids": TALL, "tones": ["grass"], "gap": [45, 100], "flat": 0.7, "seed": 195},
        {"kind": "grove", "why": "a few lone shrubs on the open grass", "ids": BUSH, "tones": ["grass"], "gap": [45, 90], "seed": 196},
        {"kind": "grove", "why": "the levels' pale boulders, few", "ids": ROCK, "tones": ["grass"], "gap": [90, 170], "seed": 197}]}}
open(T + 'lebennin.forest.json', 'w').write(json.dumps(F, indent=1))
print('origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY, 'fords', FE, FS)
