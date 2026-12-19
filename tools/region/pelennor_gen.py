# writes tools/region/pelennor.*.json (Phase 3 region 9: the Pelennor Fields, 2026-12-10)
# run from the repo root: python3 tools/region/pelennor_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 37500, 13300                 # layout px of design (0, 0): the fields east of the city, south of the North Fields
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: name, design cell (32 px), size px. The six battle-field levels of the first Pelennor tile set (0x08A49360).
# No two fit one VRAM zone together (each 640-956 A tiles, any pair over 1020), so each has its own band of rows,
# placed by lore: the North Fields north (the Rohirrim came down from the north), the West Fields under the city's
# west, Fall of Rohirrim mid-field east, the Edge on the south-west by the river side, the Witch King's field in the
# middle south and the Hidden Plains furthest south.
BL = {95: ("North Fields", (144, 0), (1504, 1056)), 97: ("West Fields", (20, 41), (1280, 960)),
      94: ("Fall of Rohirrim", (120, 79), (960, 704)), 93: ("Edge", (4, 109), (1152, 800)),
      98: ("Witch King", (70, 142), (480, 480)), 96: ("Hidden Plains", (100, 165), (832, 352))}
# the VRAM zones keep 8 rows (256 px) of margin each side, so the gaps between the bands are stretched to 17 cells:
# Y maps the first sketch's y (gaps of 8 cells) to the stretched one, for the blocks, the outline and the roads
GAPS = [(1056, 1312), (2272, 2528), (3232, 3488), (4288, 4544), (5024, 5280)]
def Y(y):
    add = 0
    for a, b_ in GAPS:
        if y >= b_: add += 288
        elif y > a: add += 288 * (y - a) / (b_ - a)
    return int(round(y + add))
BL = {k: (n, (c[0], Y(c[1] * 32) // 32), sz) for k, (n, c, sz) in BL.items()}
pk = 'scratchpad/pel/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
LV = [97, 95, 94, 93, 98, 96]
poly = [(-200, 1300), (300, 1050), (480, 1020), (500, 620), (800, 620), (820, 990), (1200, 950), (2600, 800), (3800, 200), (4400, -200), (6300, -200), (6400, 900),
        (6450, 1700), (6700, 1750), (6700, 2300), (6250, 2350), (6100, 2600), (5300, 3300), (4700, 4300), (4400, 5300), (4300, 5900), (3300, 5900), (2200, 5600), (1400, 5000),
        (600, 4500), (-100, 4300), (-200, 3000)]
# (v317) a tongue at the south edge for the road down to the Anduin (its door at the end)
poly = poly[:poly.index((3300, 5900)) + 1] + [(3150, 5900), (3150, 6080), (2850, 6080), (2850, 5760)] + poly[poly.index((3300, 5900)) + 1:]
poly = [(x, Y(y)) for x, y in poly]
E = {k: d(k, *p) for k, p in {97: (43, 834), 95: (47, 73), 94: (25, 66), 93: (118, 499), 98: (30, 269), 96: (274, 13)}.items()}
roads = [
 dict(pts=[(-200, 1950), (300, 1980), E[97]], w=64, wobble=14, note="the road in from the west, from Mindolluin's footpath, to the West Fields"),
 dict(pts=[E[97], (900, 2450), (2400, 2480), (3500, 2560), E[94]], w=56, wobble=14, note="from the West Fields east across the field to the Fall of the Rohirrim"),
 dict(pts=[E[94], (3700, 2300), (4200, 1300), (4450, 600), E[95]], w=56, wobble=14, note="north to the North Fields (the Rohirrim's road)"),
 dict(pts=[E[97], (500, 2700), (300, 3300), E[93]], w=56, wobble=12, note="south to the Edge"),
 dict(pts=[E[93], (900, 4300), (1700, 4650), E[98]], w=56, wobble=14, note="from the Edge east to the Witch King's field"),
 dict(pts=[E[98], (2300, 5000), (2900, 5250), E[96]], w=56, wobble=12, note="south to the Hidden Plains"),
 dict(pts=[(3700, 2300), (4700, 2200), (5700, 2080), (6800, 2030)], w=64, wobble=14, note="(v315) the road east to the Pelennor camps, off the Rohirrim's road"),
 dict(pts=[E[94], (3500, 3300), (2900, 4100), E[98]], w=48, wobble=16, note="a track from the Fall of the Rohirrim down to the Witch King's field"),
 dict(pts=[(300, 1980), (420, 1500), (600, 1050), (650, 640)], w=64, wobble=14, note="(v316) the road north off the west road, up to the Great Gate of Minas Tirith"),
 dict(pts=[(2900, 5250), (2930, 5560), (2990, 5800), (3000, 6000)], w=64, wobble=14, note="(v317) the road south off the Hidden Plains road, out of the Rammas down to the Anduin"),
 dict(pts=[(-200, 3980), (60, 3990), (132, 3992)], w=64, wobble=12, note="(v319) the road west from the Edge, up into the White Mountains (their Campsite's east road); it stops at the Edge's side (drawn into the level it cut holes in its own ground)"),
]
for r in roads: r['pts'] = [p_ if p_ in E.values() else (p_[0], Y(p_[1])) for p_ in r['pts']]
base = {"levels": LV, "top": 20}
region = {
 "name": "Pelennor",
 "why": "the Pelennor Fields as one region (Phase 3, 2026-12-10): the six battle-field levels of the first Pelennor tile set, in a stair of row bands (one VRAM zone each) laid out by lore round the field's tracks.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 13, "origin_px": [OX, OY],
 "land_poly": L(poly),
 "why_poly": "the Pelennor inside the Rammas: open field from the city's west side round to the North Fields and down to the southern plains",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 9,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "field", "clean": "nsew"} for k in LV],
 "source_levels": LV,
 "tones": {
  "field": dict(base, earth=1, top=40, max_tiles=40, gr=[-16, 2], lum=[80, 130], specks={"warm_lo": -5, "lum_hi": 190, "red_hi": 40, "n": 3}, why="the trampled battlefield earth the levels stand on"),
  "straw": dict(base, grass=1, top=400, max_tiles=24, gr=[-48, -22], lum=[108, 170], specks={"warm_lo": 15, "lum_hi": 190, "red_hi": 44, "n": 2}, blobs=[7, 1.1, 0.45, 5], **{"with": "field"}, why="the levels' unburnt straw in ragged patches"),
  "track": dict(base, top=40, earth=1, max_tiles=16, gr=[-20, 0], lum=[55, 88], specks={"warm_lo": -5, "lum_hi": 200, "red_hi": 40, "lum_lo": 30, "n": 4}, **{"with": "field"}, redraw=False,
                why="the field's darker trodden earth along the tracks, as cells only: the redrawn track edges scattered straw and pebble bits along both sides",
                paths=[dict(r, pts=L(r['pts'])) for r in roads]),
 },
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "ground_walkable": 1, "pale_clean": 40, "rim_erode": 4, "tone_clean": 2, "band_w": 8, "band_sm": 6.0,
}
open(T + 'pelennor.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'mindolluin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({
 "region_levels": LV, "key": [8, 1], "block_void": [BL[k][0] for k in LV], "void_rock": 1,
 "open": [[0, Y(1800) + SY, 300, Y(2150) + SY], [6450 + SX, Y(1820) + SY, 7200 + SX, Y(2250) + SY], [590 + SX, 744 + SY, 730 + SX, 1060 + SY],
          [2920 + SX, Y(6000) - 420 + SY, 3060 + SX, Y(6000) - 104 + SY], [0, Y(3980) - 170 + SY, 300, Y(3980) + 180 + SY]],
 "why_open": "the road in from Mindolluin at the west edge; (v315) the road east to the Pelennor camps; (v316) the road north to the Great Gate; (v317) the road south to the Anduin; (v319) the Edge's road west to the White Mountains",
 "why": "the White Mountains' grey stone as the frame round the fields (the page needs an edge); key colour palette 8 index 1: row 8 is used by none of the six levels' tiles",
 "why_block_void": "each level's own backdrop round it (empty tiles) becomes stone",
 "why_rock_fill": "deep rock gaps take the stone's shadow colour (no earth specks through the stone)",
})
open(T + 'pelennor.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'mindolluin.build.json'))
b['name'] = 'Pelennor'
for s in b['steps']:
    s['run'] = [[a.replace('mindolluin', 'pelennor').replace('R103', 'R97') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the Pelennor draws its own outline (land_poly)",
                "props": "the six levels' own loose stones, wreckage and shrubs, each with its root shadow",
                "ground": "the six fields in a stair of bands, the trampled earth and straw between them, the tracks",
                "mountains": "grey stone round the fields",
                "zonefit": "tile sets fitted into VRAM: one zone per level",
                "forest": "the levels' own stones, wreckage and shrubs on the open field, off the tracks",
                "pack": "the region file: six levels' objects and scripts in one, the road door to Mindolluin",
                "picture": "the 3D World picture (maps/x/R97.webp)"}[s['id']]
open(T + 'pelennor.build.json', 'w').write(json.dumps(b, indent=1))

pkh = os.environ.get('PKH', pk)       # (v317) the work dir's own ground pkl for H (the south tongue made the region taller)
HH = pickle.load(open(pkh, "rb"))["H"] if os.path.exists(pkh) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
order = [95, 97, 94, 93, 98, 96]
cuts = [0] + [(cy(a) + ch(a) + cy(b_)) // 2 for a, b_ in zip(order, order[1:])] + [HH]
pack = {
 "slot": 97, "tileset_level": 97,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [95, 94, 93, 96, 97],
 "why_walked": "98 is left out: the Witch King's field keeps the Fall of the Rohirrim's door into it and its own exit door after the boss (the chapter's end), as in the game",
 "aliases": [{"slot": 93, "base": 97, "start": o(93, 118, 499) + [0], "first_zone": 3, "why": "Eowyn's chapter starts at the Edge"},
             {"slot": 95, "base": 97, "start": o(95, 47, 73) + [0], "first_zone": 0, "why": "Gandalf's door from the East Beacon (91) into the North Fields"},
             {"slot": 94, "base": 97, "start": o(94, 25, 66) + [0], "first_zone": 2, "why": "Eowyn's door from the Mumakil Attack (99) into the Fall of the Rohirrim"},
             {"slot": 96, "base": 97, "start": o(96, 280, 48) + [0], "first_zone": 5, "why": "Eowyn's door from the Haradrim Camp (104) into the Hidden Plains"},
             {"slot": 98, "base": 97, "start": o(98, 30, 269) + [0], "first_zone": 4, "why": "the Witch King's field, entered from the Fall of the Rohirrim's door"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(6)], "margin": 8, "first_zone": 1, "interiors": {},
 "doors": [[200 + SX, Y(1830) + SY + 100 * i, 32, 100, 103, 4,
            "the west road: up to Mindolluin (its Footpath road end, entry 4)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)]
          + [[6640 + SX, Y(1880) + SY + 100 * i, 32, 100, 118, 5,
            "(v339) the east road: to Osgiliath (slot 118, entry 5; was the Pelennor camps, now reached through Osgiliath)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)]
          + [[520 + 100 * i + SX, 760 + SY, 100, 32, 69, 3,
            "(v316) the gate road: up to Minas Tirith (the Great Gate road's south end, entry 3)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)]
          + [[-100 + SX, Y(3980) - 150 + 100 * i + SY, 32, 100, 120, 3,
            "(v338) the Edge's west road: into the southern foothills (slot 120's entry 3; the White Mountains' east road end, entry 3, before v338)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)]
          + [[2850 + 100 * i + SX, Y(6000) - 152 + SY, 100, 32, 119, 3,
            "(v337) the south road: down into Lebennin (slot 119's entry 3; the Anduin's north road end, entry 3, before v337)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)],
 "arrivals": [[420 + SX, Y(1980) + SY, 3, 1, "in from Mindolluin along the west road, facing east"],
              [6420 + SX, Y(2030) + SY, 4, 2, "(v315) in from the Pelennor camps along the east road, facing west"],
              [650 + SX, 900 + SY, 5, 3, "(v316) down from Minas Tirith along the gate road, facing south"],
              [2990 + SX, Y(6000) - 260 + SY, 6, 0, "(v317) up from the Anduin along the south road, facing north"],
              [60 + SX, Y(3980) + SY, 7, 1, "(v319) down from the White Mountains along the Edge's west road, facing east"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window (0x1E80000): its neighbour Mindolluin is in the first half",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 970,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Gandalf's West and North Fields, Eowyn's Edge, Hidden Plains, Fall of the Rohirrim and the Witch King)",
 "rim_swappable": 1,
}
open(T + 'pelennor.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {BL[k][0]: [E[k][0] + SX, E[k][1] + SY] for k in LV}
W["road west"] = [420 + SX, Y(1980) + SY]
W["road east"] = [6420 + SX, Y(2030) + SY]
W["road to the city"] = [650 + SX, 900 + SY]
W["road to the Anduin"] = [2990 + SX, Y(6000) - 260 + SY]
W["road to the mountains"] = [60 + SX, Y(3980) + SY]
open(T + 'pelennor.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])

STONES = [9, 32, 33, 51, 54, 100, 105, 112, 127, 136, 160, 178, 190, 211, 213, 227, 235, 239, 242]
LITTER = [72, 77, 83, 87, 91, 94, 104, 107, 116, 126, 153, 154, 233, 234, 236, 241, 243, 244]
MUMAK = [3, 41, 49, 80, 106, 111, 114]
TREES = [78, 138, 251, 252, 257, 259, 262]
keep = [E[k] for k in LV] + [(420, Y(1980)), (6420, Y(2030)), (650, 900), (2990, Y(6000) - 260), (60, Y(3980))]
F = {"why": "the Pelennor as the levels show it: trampled earth with the levels' own stones and wreckage; none on the tracks, the entries or the doors",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["field"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "fallen mumakil first, far apart (gap in 8 px spots: 120-170 = 960-1360 px)", "ids": MUMAK, "tones": ["field", "straw", "track"], "gap": [120, 170], "seed": 43, "p": 0.3},
        {"kind": "grove", "why": "a few golden trees", "ids": TREES, "tones": ["straw", "field"], "gap": [40, 80], "flat": 0.8, "seed": 44, "p": 0.08},
        {"kind": "grove", "why": "grey boulders", "ids": STONES, "tones": ["field", "straw"], "gap": [22, 44], "seed": 41, "p": 0.08},
        {"kind": "grove", "why": "the battle's litter: broken spears, shields, rubble", "ids": LITTER, "tones": ["field", "track"], "gap": [16, 34], "seed": 42, "p": 0.08}]}}
open(T + 'pelennor.forest.json', 'w').write(json.dumps(F, indent=1))
