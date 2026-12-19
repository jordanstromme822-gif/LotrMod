# writes tools/region/anduin.*.json (Phase 3 region 12: the Anduin at the Corsair camps, 2026-12-11)
# run from the repo root: python3 tools/region/anduin_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 34000, 22000                 # layout px of design (0, 0): south of the Pelennor Fields, down the river
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the four levels of the Anduin tile set (0x087F5A50), Aragorn's chapter after the Paths of the Dead: the
# Corsair Camp (where the chapter starts), the Corsair Chase, the Anduin Banks (the islands and covered bridges across
# the river) and the Campsite (on to the Anduin Docks, its own tile set). No two fit one VRAM zone (the B layers of
# any pair but 1+2 and 1+3 pass 512 tiles), so each has its own band of rows, 18 cells apart.
# The game's own walk: Corsair Camp (enter west) -> its north-east -> the Chase's south-east -> its north-west -> the
# Banks' south-east -> across the islands -> the Banks' north-west -> the Campsite's east bridge. In the Banks the river
# runs west to east (water at both side edges, all the way down), so the Anduin crosses the region there: the south
# bank holds the Corsairs' camps (Pelargir's shore), the north bank the Campsite and the docks.
BL = {1: ("Campsite", (26, 17), (480, 480)), 0: ("Anduin Banks", (38, 50), (1920, 1728)),
      3: ("Corsair Chase", (81, 122), (1792, 704)), 2: ("Corsair Camp", (89, 162), (1504, 864))}
pk = 'scratchpad/anduin/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
LV = [2, 3, 0, 1]
E = {k: d(k, *p) for k, p in {2: (26, 693), 3: (1743, 670), 0: (1680, 1707), 1: (464, 404)}.items()}
# where each level's walk runs off its map (the game's own exits, design px just outside the edge)
B0N, B0S = d(0, 204, -60), d(0, 1690, 1790)
C1E = d(1, 540, 396)
H3N, H3S = d(3, 208, -60), d(3, 1712, 764)
K2N = d(2, 1440, -60)
roads = [
 dict(pts=[C1E, (C1E[0] + 110, C1E[1] + 30), (B0N[0] - 60, C1E[1] + 150), (B0N[0] + 20, B0N[1] - 170), B0N], w=56, wobble=12,
      note="the north bank: from the Campsite's bridge east and down to the Banks' north-west landing"),
 dict(pts=[B0S, (B0S[0] - 30, B0S[1] + 140), (B0S[0] - 110, (B0S[1] + H3N[1]) // 2), (H3N[0] + 30, H3N[1] - 130), H3N], w=56, wobble=12,
      note="the south bank: from the Banks' south-east landing down to the Corsair Chase"),
 dict(pts=[H3S, (H3S[0] + 50, H3S[1] + 160), (K2N[0] + 40, K2N[1] - 150), K2N], w=56, wobble=12,
      note="from the Chase's south-east down to the Corsair Camp's north-east"),
 dict(pts=[(C1E[0] + 110, C1E[1] + 30), (1560, 600), (1620, 150), (1640, -150)], w=64, wobble=14,
      note="(v317) the road north off the Campsite's road, up out of the river land to the Pelennor"),
]
NR = (1640, -150)      # the north road's end (design px): its door 120 px in, its arrival 260 px in
RY = by(0) + 864                       # the Anduin's middle line: through the Banks, whose side edges are water top to bottom
rivers = [dict(pts=L([(-400, RY + 140), (bx(0) - 700, RY + 50), (bx(0) + 80, RY)]), w=1560, wobble=30,
               note="the Anduin, west of the Banks: in from the region's west edge to the islands"),
          dict(pts=L([(bx(0) + 1840, RY), (bx(0) + 2600, RY - 60), (5400, RY - 180)]), w=1560, wobble=30,
               note="the Anduin, east of the Banks: on from the islands to the region's east edge")]
box = L([(-200, -200), (5000, -200), (5000, 6300), (-200, 6300)])
# the Camp's top edge cuts its wood of tall trunks (their crowns were off the level's screen): those trunks and stumps
# are cleared to new grass (block 8 px rects), and two of the levels' own tall trees stand there instead (forest "place")
# bottoms by hand (block 8 px rows), wobbling: deep enough for the trunks (cols 62-70) and the stump (93-100), above the
# level's own tree crown (69-81) and shrub (85-91) so those stay whole
_BOT = [20, 20, 19, 20, 20, 19, 17, 16, 16, 15, 14, 15, 16, 17, 17, 16, 15, 16, 16, 15, 14, 13, 13, 12, 13, 14, 13, 14, 15, 15,
        17, 19, 23, 23, 23, 22, 23, 23, 22, 19, 16, 14]
CLR = {2: {"clear": [[62 + i, 0, 63 + i, v] for i, v in enumerate(_BOT)]}}
grass = {"levels": LV, "top": 200, "grass": 1}
region = {
 "name": "Anduin",
 "why": "the Anduin at the Corsair camps as one region (Phase 3, 2026-12-11): the four levels of the Anduin tile set in four row bands (one VRAM zone each), on the river's two banks.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 16, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the river land round the four levels; mountains close it",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 12,
 "blocks": [dict({"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "grass", "clean": "nsew"}, **CLR.get(k, {})) for k in LV],
 "source_levels": LV,
 "tones": {
  "grass": dict(grass, gr=[8, 60], max_tiles=48, why="the levels' own green grass (the 48 tiles they use most: no odd darker squares)"),
  "dark": dict(grass, top=200, gr=[8, 60], lum=[40, 95], max_tiles=40, blobs=[6, 1.1, 0.4, 4], **{"with": "grass"},
               why="the levels' darker grass in ragged patches"),
  "track": dict(grass, top=400, grass=0, earth=1, gr=[-12, 8], **{"with": "grass"}, redraw=True, paths=[dict(r, pts=L(r['pts'])) for r in roads],
                why="the levels' own cobbled path, along the banks between the levels' landings"),
 },
 "rivers": rivers, "why_rivers": "the Anduin through the Banks (its islands and covered bridges stand in it), see-through water drawn by the page",
 "fringe": "tone", "bank_cols": True,
 "ground_walkable": 1, "tone_clean": 2,
 "shore_lum_hi": 215, "why_shore_lum_hi": "the banks' lip pieces without bits of the levels' white boulders",
}
open(T + 'anduin.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'edoras.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "key": [11, 10], "block_void": 0, "open": [[NR[0] - 70 + SX, 0, NR[0] + 70 + SX, NR[1] + 420 + SY]], "why_open": "the road north to the Pelennor", "under_tone": ["grass"],
          "why": "the hills of Lebennin and South Ithilien round the river land; key colour palette 11 index 10 (248,0,0): no tile of the four levels shows it"})
m['river_water'] = {"tile": [0, 0], "ramp": [[24, 99, 123], [115, 198, 189]],
                    "why": "the Anduin: the game's own water ripples (Isengard's maps/x/M51w.png) recoloured along the turquoise of the Banks' own river (the story map's level 0 picture: 3rd and 90th percentile of its open water)"}
m['water_tone'] = [1.0, 1.0]; m['why_water_tone'] = "no page greying: the Banks' own water is this bright"
m['quiet_block_void'] = 1; m['why_quiet_block_void'] = "the levels' own see-through spots seed no rock on the grass past their edges (a lump by the Camp's top pond)"
m['bank_holes'] = 4000; m['why_bank_holes'] = "void the shore pass left between the river (or a level's channel) and the bank is water too, not a lump of rock on the bank"
open(T + 'anduin.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'city.build.json'))
b['name'] = 'Anduin'
for s in b['steps']:
    s['run'] = [[a.replace('city', 'anduin').replace('R69', 'R2') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the Anduin draws its own outline (land_poly)",
                "props": "the four levels' own trees, rocks and camp pieces, each with its root shadow",
                "ground": "the four river levels in a stair of bands, the banks' grass and the Anduin between them",
                "mountains": "hills round the river land",
                "zonefit": "tile sets fitted into VRAM: one zone per level",
                "forest": "the levels' own trees along the banks",
                "pack": "the region file: four levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R2.webp)"}[s['id']]
open(T + 'anduin.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
order = [1, 0, 3, 2]
cuts = [0] + [(cy(a) + ch(a) + cy(b_)) // 2 for a, b_ in zip(order, order[1:])] + [HH]
pack = {
 "slot": 2, "tileset_level": 2,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [0],
 "why_walked": "the Banks (level 0) are walked into along the south bank's road (the Chase's door into them goes): the game also writes level 0 for its story screens, so the page could not tell a door into slot 0 from one to the story screens. The other story doors (2 -> 3, 0 -> 1, 1 -> the Anduin Docks) stay as in the game",
 "aliases": [{"slot": 3, "base": 2, "start": o(3, 1743, 670) + [0], "first_zone": 2, "why": "the Corsair Camp's door into the Chase"},
             {"slot": 1, "base": 2, "start": o(1, 464, 404) + [0], "first_zone": 0, "why": "the Banks' door into the Campsite"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(4)], "margin": 8, "first_zone": 3, "interiors": {},
 "doors": [[NR[0] - 150 + 100 * i + SX, NR[1] + 120 + SY, 100, 32, 119, 4,
            "the north road: up into Lebennin (slot 119's entry 4; the Pelennor's south road end, entry 6, before v337)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)],
 "arrivals": [[NR[0] + SX, NR[1] + 260 + SY, 3, 3, "down from the Pelennor along the north road, facing south"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: its neighbour the Pelennor Fields is in the second half",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1000, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Aragorn's Corsair Camp, Chase, Banks and Campsite)",
 "rim_swappable": 1,
 "campfire_level": 1, "why_campfire_level": "the Campsite's fire is the region's fireside entry (id 2: the Corsair Camp has entries 0 and 1)",
}
open(T + 'anduin.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {BL[k][0]: [E[k][0] + SX, E[k][1] + SY] for k in LV}
W['road north'] = [NR[0] + SX, NR[1] + 260 + SY]
open(T + 'anduin.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[k] for k in LV] + [(NR[0], NR[1] + 260)]
# props from the levels' own sheet (scratchpad/anduin/props/sheet.png, 2026-12-11)
TALL = [29, 30, 87, 114, 121]
BUSH = [5, 14, 21, 24, 40, 54, 73, 82, 88, 102, 113, 118, 125, 126, 128, 134]
ROCK = [34, 39]
TUFT = [15, 35]
F = {"why": "the river banks as the levels show them; nothing on the paths or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "place": [[29, 3608, 5424, "Camp top edge, where its cut trunks were"],
               [121, 3864, 5400, "Camp top edge, where its cut trunks were"]],
     "why_place": "the Camp's top edge cuts its wood of tall trunks (their crowns were off the level's screen): they are cleared (block 'clear') and two of the levels' own tall trees stand there",
     "groves": {"tones": ["grass", "dark"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "the levels' tall autumn trees in stands on the darker grass (gap in 8 px spots)", "ids": TALL, "tones": ["dark"], "gap": [12, 26], "flat": 0.7, "seed": 71},
        {"kind": "grove", "why": "the levels' orange shrubs under them", "ids": BUSH, "tones": ["dark"], "gap": [7, 14], "seed": 72},
        {"kind": "grove", "why": "a lone tall tree here and there on the open grass", "ids": TALL, "tones": ["grass"], "gap": [90, 160], "flat": 0.7, "seed": 75},
        {"kind": "grove", "why": "a few lone shrubs on the open grass", "ids": BUSH, "tones": ["grass"], "gap": [45, 90], "seed": 76},
        {"kind": "grove", "why": "the levels' pale boulders, few", "ids": ROCK, "tones": ["grass"], "gap": [90, 170], "seed": 73}]}}
open(T + 'anduin.forest.json', 'w').write(json.dumps(F, indent=1))
