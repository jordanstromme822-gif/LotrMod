# writes tools/region/mindolluin.*.json (Phase 3 region 8: the slopes of Mindolluin, north-west of the Pelennor, 2026-12-10)
# run from the repo root: python3 tools/region/mindolluin_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 39000, 12700                 # layout px of design (0, 0): south of Anorien (its plain ends near y 14200 there)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: name, design cell (32 px), size px. One VRAM zone per level, so the levels climb in a stair of row bands,
# except the Fork and Mindolluin, which fit one tile set together (948 A tiles) and share rows.
BL = {100: ("Campsite", (144, 4), (480, 480)), 103: ("Fork", (113, 34), (1024, 704)), 105: ("Mindolluin", (44, 49), (2048, 1536)),
      107: ("Outpost", (8, 113), (1120, 1120)), 102: ("Footpath", (48, 164), (800, 1120))}
pk = 'scratchpad/mindo/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32          # region px = design px + (SX, SY)
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]       # a level's own px -> region px
d = lambda k, x, y: (bx(k) + x, by(k) + y)                 # a level's own px -> design px
LV = [103, 100, 105, 107, 102]
poly = [(-150, 3300), (300, 3150), (1000, 1400), (2200, 800), (3300, 300), (3900, -200), (5500, -200), (5600, 1000),
        (5500, 2400), (5300, 3600), (4600, 4700), (3600, 5600), (3000, 6600), (2200, 6700), (1200, 6600), (300, 6500),
        (-150, 5600), (-200, 4300)]
roads = [
 dict(pts=[(4250, -150), (4250, 250), (4400, 380), d(100, 24, 258)], w=72, wobble=14,
      note="the Great West Road down from Anorien (the north edge) to the Campsite"),
 dict(pts=[d(100, 24, 258), (4200, 560), (4000, 820), d(103, 599, 260)], w=56, wobble=12,
      note="from the Campsite west and down to the Fork"),
 dict(pts=[d(105, 40, 1480), (1250, 3300), (900, 3500), d(107, 60, 60)], w=56, wobble=14,
      note="from the foot of Mindolluin down to the Outpost"),
 dict(pts=[d(107, 1089, 1100), (1450, 4900), d(102, 58, 60)], w=56, wobble=12,
      note="from the Outpost down to the Footpath"),
 dict(pts=[d(102, 790, 1110), (2500, 6550), (3100, 6720)], w=56, wobble=14,
      note="the Footpath on towards Minas Tirith (south-east)"),
]
straw = {"levels": LV, "top": 20, "grass": 1, "specks": {"warm_lo": 15, "lum_hi": 185, "red_hi": 44, "n": 1}}
region = {
 "name": "Mindolluin",
 "why": "the slopes of Mindolluin as one region (Phase 3, 2026-12-10): the Pelennor's north-west under the mountain, where the Great West Road comes down from Anorien. The five levels of the game's second Pelennor tile set that are not battlefields: the Campsite and the Fork near the road, Mt. Mindolluin's climb, the Outpost and the Footpath down towards Minas Tirith. One VRAM zone per level (each uses 540-870 of the 1020 A tiles), so they stand in a stair of row bands; the Fork and Mindolluin share one band.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 12, "origin_px": [OX, OY],
 "land_poly": L(poly),
 "why_poly": "the mountain's lower slopes from the north edge (Anorien) down to the south (towards Minas Tirith); Mindolluin's rock round the west",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 8,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "straw", "clean": "nsew"} for k in LV],
 "source_levels": LV,
 "tones": {
  "straw": dict(straw, gr=[-48, -22], lum=[108, 160], why="the levels' own dry straw grass"),
  "earth": dict(straw, gr=[-26, -8], lum=[70, 108], warm=[0, 50], blobs=[10, 0.7, 0.45, 5], **{"with": "straw"}, why="the levels' brown earth in ragged patches (warm <= 50: not the one golden straw-edge tile, which striped the road)"),
  "track": dict(straw, top=40, specks={"warm_lo": 0, "lum_hi": 200, "n": 6}, gr=[-26, -8], lum=[70, 108], warm=[0, 50], **{"with": "straw"}, redraw=True,
                paths=[dict(r, pts=L(r['pts'])) for r in roads]),
 },
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "ground_walkable": 1, "pale_clean": 40, "rim_erode": 4, "tone_clean": 2, "band_w": 8, "band_sm": 6.0,
}
open(T + 'mindolluin.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'anorien.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({
 "region_levels": LV, "key": [7, 3], "block_void": [BL[k][0] for k in LV], "void_rock": 1,
 "open": [[4170 + SX, 0, 4350 + SX, 300]],
 "why_open": "the Great West Road comes in at the north edge from Anorien",
 "why": "Mindolluin's grey stone round the slopes; key colour palette 7 index 3: row 7 is used by none of the five levels' tiles",
 "why_block_void": "each level's own backdrop round it (empty tiles) becomes the mountain side",
 "rock_fill": [14, 14, 20, 3],
 "why_rock_fill": "the stone's gaps deeper than 3 spots from its edge are filled with its own shadow colour: the golden earth under the rock showed through as yellow specks",
})
open(T + 'mindolluin.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'anorien.build.json'))
b['name'] = 'Mindolluin'
for s in b['steps']:
    s['run'] = [[a.replace('anorien', 'mindolluin').replace('R90', 'R103') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; Mindolluin draws its own outline (land_poly)",
                "props": "the five levels' own loose stones and bushes, each with its root shadow",
                "ground": "the five levels in a stair of bands down the mountain's slopes, the straw and earth between them, the road and tracks",
                "mountains": "Mindolluin round the slopes",
                "zonefit": "tile sets fitted into VRAM: one zone per level, the Fork and Mindolluin together",
                "forest": "the levels' own golden trees in clumps and alone, and their boulders, on the open slopes, off the tracks",
                "pack": "the region file: five levels' objects and scripts in one, the road door to Anorien, the campfire at the Campsite",
                "picture": "the 3D World picture (maps/x/R103.webp)"}[s['id']]
open(T + 'mindolluin.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
z1 = (cy(100) + ch(100) + cy(103)) // 2; z2 = (cy(105) + ch(105) + cy(107)) // 2; z3 = (cy(107) + ch(107) + cy(102)) // 2
pack = {
 "slot": 103, "tileset_level": 103,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [100, 105, 107, 102, 103],
 "aliases": [{"slot": 105, "base": 103, "start": o(105, 27, 1481) + [0], "first_zone": 1,
              "why": "Gandalf's door from the West Fields (97) into Mt. Mindolluin (entry 0) opens the region at the mountain's foot"},
             {"slot": 100, "base": 103, "start": o(100, 24, 258) + [0], "first_zone": 0,
              "why": "the North Fields' (95, Gandalf) and the Mumakil Camp's (106, Eowyn) doors into the Campsite"},
             {"slot": 107, "base": 103, "start": o(107, 33, 37) + [0], "first_zone": 2,
              "why": "Aragorn's door from the Minas Tirith Docks (25) into the Outpost"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "campfire_level": 100, "campfire_entry": 5,
 "why_campfire_entry": "the Fork (base) has its own entries 0-2 (2: the East Beacon's door) and 3 is the road from Anorien",
 "zones": [[0, z1], [z1, z2], [z2, z3], [z3, HH]], "margin": 8, "first_zone": 1, "interiors": {},
 "doors": [[4140 + SX + 100 * i, 280 + SY, 100 if i < 2 else 80, 32, 118, 4,
            "the Great West Road, north edge: up into the Druadan Forest road (slot 118's entry 4; Anorien's east road end before v336)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)] + [
           [3090 + SX, 6630 + SY + 100 * i, 40, 100, 97, 3,
            "the Footpath's road end: down to the Pelennor (its west road, entry 3)" if i == 0 else "the same road end, box 2 of 2"] for i in range(2)],
 "arrivals": [[4260 + SX, 420 + SY, 3, 3, "in from Anorien along the Great West Road, facing south"],
              [2990 + SX, 6690 + SY, 4, 2, "in from the Pelennor at the Footpath's road end, facing west (up the slope)"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window (0x1C80000) with Isengard, Edoras and the Dimholt: its neighbour Anorien is in the second half",
 "max_a": 1020, "walk_shape": "blocked",
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Gandalf's fourth chapter, Aragorn's road to Minas Tirith, Eowyn's Campsite)",
 "rim_swappable": 1,
}
open(T + 'mindolluin.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Campsite": o(100, 60, 258), "Fork": o(103, 599, 300), "Fork south-west": o(103, 160, 640), "Mindolluin foot": o(105, 60, 1450),
     "Mindolluin top": o(105, 1950, 250), "Outpost": o(107, 80, 80), "Outpost door": o(107, 1060, 1060), "Footpath": o(102, 80, 80),
     "Footpath door": o(102, 760, 1080), "road north": [4260 + SX, 420 + SY],
     "road south-east end": [2990 + SX, 6690 + SY]}
open(T + 'mindolluin.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])

TREES = [13, 33, 38, 45, 47, 54, 55, 56, 109, 111, 117, 121, 126, 131, 192]
STONES = [34, 40, 41, 43, 61, 67, 112, 113, 119, 120, 190, 195, 197, 198]
keep = [o(100, 24, 258), o(103, 109, 651), o(103, 599, 244), o(103, 914, 248), o(105, 27, 1481), o(107, 33, 37), o(100, 200, 200)]
F = {"why": "the slopes of Mindolluin as the levels show them: dry straw with the levels' own golden trees in clumps and alone, and their grey boulders; none on the tracks, the entries or the doors",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x, y, 110] for x, y in keep] + [[4260 + SX, 420 + SY, 140], [2990 + SX, 6690 + SY, 140]],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["straw"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "boulders", "ids": STONES, "tones": ["straw", "earth"], "gap": [60, 140], "seed": 31, "p": 0.1},
        {"kind": "grove", "why": "clumps of the golden trees", "ids": TREES, "tones": ["straw"], "gap": [12, 22], "flat": 0.8, "seed": 32, "p": 0.03},
        {"kind": "grove", "why": "lone trees", "ids": TREES, "tones": ["straw"], "gap": [40, 80], "flat": 0.8, "seed": 33, "p": 0.15}]}}
open(T + 'mindolluin.forest.json', 'w').write(json.dumps(F, indent=1))
