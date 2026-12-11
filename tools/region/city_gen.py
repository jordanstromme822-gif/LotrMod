# writes tools/region/city.*.json (Phase 3 region 11: Minas Tirith's lower city, 2026-12-11)
# run from the repo root: python3 tools/region/city_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 30000, 6000                  # layout px of design (0, 0): north-west of the Pelennor Fields, under Mindolluin
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the four city levels of the Minas Tirith tile set (0x089AD5BC), Gandalf's fifth chapter: the Gates (the Great
# Gate, broken by Grond), Tier Three, Tier Four, the Streets (up to the Court of Kings, 63, its own tile set). No two
# fit one VRAM zone together (71 + 73 = 1020 A tiles with no room for new ground), so each has its own band of rows,
# 17 cells apart. The city climbs its hill from the Great Gate (south, facing the Pelennor) to the Streets (north).
# Every level is walled; the walk joins them where their streets run off the map's sides (the game's own openings):
# the Gates' east streets -> Tier Three's west, Tier Three's east -> Tier Four's east, Tier Four's west -> the
# Streets' west. So the road climbs between the tiers in switchbacks, back and forth across the hill, as Tolkien's
# road does from gate to gate. The levels' own gate doors (69 -> 73, 73 -> 72, 72 -> 71) are kept as in the game.
BL = {71: ("Streets", (34, 0), (1504, 832)), 72: ("Tier Four", (44, 43), (960, 960)),
      73: ("Tier Three", (36, 90), (1120, 1152)), 69: ("Gates", (0, 143), (800, 1600))}
pk = 'scratchpad/city/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
LV = [69, 73, 72, 71]
E = {k: d(k, *p) for k, p in {69: (56, 1516), 73: (46, 993), 72: (144, 827), 71: (87, 703)}.items()}
# the openings (design px): a point just outside each level's side where its street runs off the map
G69E, G69S = d(69, 840, 1000), d(69, 220, 1640)
T73W, T73E = d(73, -40, 1028), d(73, 1160, 560)
T72E, T72W = d(72, 1000, 316), d(72, -40, 508)
S71W = d(71, -40, 748)
GATE_Y = 6150 + 300                   # the road out of the Great Gate ends at the region's south edge
roads = [
 dict(pts=[(G69S[0], GATE_Y + 520), (G69S[0], G69S[1])], w=150, wobble=10, note="the road from the Pelennor Fields up to the Great Gate"),
 dict(pts=[G69E, (1010, G69E[1]), (1010, T73W[1]), T73W], w=120, wobble=8, note="the Gates' east streets up to Tier Three's west"),
 dict(pts=[T73E, (2620, T73E[1]), (2620, T72E[1]), T72E], w=120, wobble=8, note="Tier Three's east up to Tier Four's east"),
 dict(pts=[T72W, (1010, T72W[1]), (1010, S71W[1]), S71W], w=120, wobble=8, note="Tier Four's west up to the Streets' west"),
]
def rects(r, half):
    """the land under a road: one rectangle per straight piece, half px each side"""
    out = []
    for (x0, y0), (x1, y1) in zip(r['pts'][:-1], r['pts'][1:]):
        a, b_ = min(x0, x1) - half, max(x0, x1) + half; c, d_ = min(y0, y1) - half, max(y0, y1) + half
        out.append(L([(a, c), (b_, c), (b_, d_), (a, d_)]))
    return out
land = [p for r in roads for p in rects(r, 150)]
box = L([(-300, -300), (3000, -300), (3000, GATE_Y + 500), (-300, GATE_Y + 500)])   # the region's extent; all of it rock
# (void_polys) but the streets (land_polys, laid after) and the levels
pave = {"levels": LV, "top": 200, "grass": 1, "lum": [140, 235], "not_ids": [1141, 1624, 1655, 1691, 1753], "specks": {"warm_lo": -40, "lum_hi": 235, "n": 4}}
region = {
 "name": "Minas Tirith",
 "why": "Minas Tirith's lower city as one region (Phase 3, 2026-12-11): the four city levels of the Minas Tirith tile set in four row bands (one VRAM zone each), joined by the streets that climb the hill between them.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 15, "origin_px": [OX, OY],
 "land_poly": box, "void_polys": [box], "land_polys": land,
 "why_poly": "the land is only the streets between the tiers (land_polys); the rest of the hill is rock",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 11,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "pave", "clean": "nsew"} for k in LV],
 "source_levels": LV,
 "tones": {
  "pave": dict(pave, why="the city's own pale flagstones"),
 },
 "fringe": "tone", "bank_cols": True,
 "ground_walkable": 1, "tone_clean": 2, "band_w": 4, "band_sm": 3.0,
}
open(T + 'city.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'mindolluin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({
 "region_levels": LV, "key": [6, 2], "block_void": [BL[k][0] for k in LV], "void_rock": 1, "under_tone": ["pave"],
 "open": [[G69S[0] - 120 + SX, GATE_Y - 100 + SY, G69S[0] + 120 + SX, GATE_Y + 560 + SY]],
 "why_open": "the road out of the Great Gate at the south edge, down to the Pelennor",
 "why": "the pale stone of Mindolluin's spur, the hill the city is built on, between the tiers; key colour palette 6 index 2 (0,152,0): no tile of the four levels shows that colour",
 "why_block_void": "each level's own backdrop round it becomes stone",
})
m['recolour'] = {"1": [34, 33, 30], "2": [56, 54, 50], "3": [78, 76, 70], "4": [100, 97, 90], "5": [122, 118, 108],
 "6": [142, 138, 126], "7": [160, 155, 142], "8": [178, 173, 158], "9": [196, 191, 174], "10": [14, 14, 12], "11": [38, 37, 33],
 "12": [60, 58, 53], "13": [94, 91, 84], "14": [124, 120, 110], "15": [14, 14, 12]}
m['why_recolour'] = "Mindolluin's pale stone, in the city's own wall colours (darker than the paving so the tiers read)"
m['clear_tones'] = []; m['fill_holes'] = 0; m['void_b'] = 1; m['rock_under'] = 1; m['edge_wobble'] = 4; m['border_wobble'] = 4
open(T + 'city.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'mindolluin.build.json'))
b['name'] = 'Minas Tirith'
for s in b['steps']:
    s['run'] = [[a.replace('mindolluin', 'city').replace('R103', 'R69') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the city draws its own outline (land_poly, land_polys)",
                "props": "the four levels' own trees, lawns and rubble, each with its root shadow",
                "ground": "the four city levels in a stair of bands, the paved streets between them",
                "mountains": "the hill's pale stone round the streets",
                "zonefit": "tile sets fitted into VRAM: one zone per level",
                "forest": "the levels' own pieces along the streets",
                "pack": "the region file: four levels' objects and scripts in one, the road door to the Pelennor Fields",
                "picture": "the 3D World picture (maps/x/R69.webp)"}[s['id']]
open(T + 'city.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
order = [71, 72, 73, 69]
cuts = [0] + [(cy(a) + ch(a) + cy(b_)) // 2 for a, b_ in zip(order, order[1:])] + [HH]
GX = G69S[0]
pack = {
 "slot": 69, "tileset_level": 69,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [],
 "why_walked": "none: the levels' gate doors (69 -> 73, 73 -> 72, 72 -> 71) stay as in the game, so Gandalf's chapter runs gate by gate; the streets between the tiers are a second way up",
 "aliases": [{"slot": 73, "base": 69, "start": o(73, 46, 993) + [0], "first_zone": 2, "why": "the Gates' gate doors into Tier Three"},
             {"slot": 72, "base": 69, "start": o(72, 144, 827) + [0], "first_zone": 1, "why": "Tier Three's gate door into Tier Four"},
             {"slot": 71, "base": 69, "start": o(71, 87, 703) + [0], "first_zone": 0, "why": "Tier Four's gate door into the Streets"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(4)], "margin": 8, "first_zone": 3, "interiors": {},
 "doors": [[GX - 150 + 100 * i + SX, GATE_Y + 150 + SY, 100, 32, 97, 5,
            "the Great Gate's road: down to the Pelennor Fields (their north-west road end, entry 5)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)],
 "arrivals": [[GX + SX, GATE_Y - 60 + SY, 3, 0, "in from the Pelennor Fields along the gate road, facing north"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: its neighbour the Pelennor Fields is in the second half",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1000, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Gandalf's Gates, Tier Three, Tier Four and the Streets)",
 "rim_swappable": 1,
}
open(T + 'city.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {BL[k][0]: [E[k][0] + SX, E[k][1] + SY] for k in LV}
W["gate road"] = [GX + SX, GATE_Y - 60 + SY]
open(T + 'city.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[k] for k in LV] + [(GX, GATE_Y - 60)]
# props from the city's own sheet (scratchpad/city/props/sheet.png, 2026-12-11)
DEAD = [0, 1, 3, 5, 7, 10, 20, 25, 28, 31, 32, 58, 60, 62]
TREES = [8, 19, 39]
WEEDS = [14, 16, 52, 54, 55, 56]
F = {"why": "the city's streets as the levels show them; nothing on the roads, the entries or the doors",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["pave"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "the siege's fallen orcs on the streets, as the Gates show them (gap in 8 px spots)", "ids": DEAD, "tones": ["pave"], "gap": [24, 48], "seed": 61, "p": 0.1},
        {"kind": "grove", "why": "a few of the city's trees by the street walls", "ids": TREES, "tones": ["pave"], "gap": [50, 90], "flat": 0.8, "seed": 62, "p": 0.06},
        {"kind": "grove", "why": "weeds in the cracks of the flagstones", "ids": WEEDS, "tones": ["pave"], "gap": [14, 30], "seed": 63, "p": 0.08}]}}
open(T + 'city.forest.json', 'w').write(json.dumps(F, indent=1))
