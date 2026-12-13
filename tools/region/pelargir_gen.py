# writes tools/region/pelargir.*.json (Phase 3 region 22: Pelargir, the Anduin Docks where the Corsair fleet is taken, 2026-12-13)
# run from the repo root: python3 tools/region/pelargir_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 34000, 20000                 # layout px of design (0, 0): a free stretch east of the Harlond (the 3D World places it)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# block: the Anduin Docks (level 24, its own tile set 0x088852B0), Pelargir's quay where Aragorn boards the Corsair flagship
# (its gangway door -> 15 Below): the ship and the gangway are the story's way on, so they stay as the level draws them,
# cut by its top and left edges; the level sits at the region's top-left corner (no ground past those edges: the ship runs
# to the map's edge, as in the game). The Anduin runs on east along the top. The story comes in from the Anduin
# Campsite's west edge (level 1 door -> 24): a road runs east from the level's cobbled path to a door back to it.
BL = {24: ("Anduin Docks", (24, 30), (512, 512))}
LV = [24]
pk = 'scratchpad/pelargir/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {24: d(24, 493, 407)}
X24 = d(24, 540, 470)                 # just past the level's east edge, where its cobbled path runs off
XE = bx(24) + 512 + 860               # the road's end: the door back to the Anduin Campsite
roads = [dict(pts=[d(24, 470, 452), X24, (X24[0] + 260, X24[1] + 20), (X24[0] + 560, X24[1] - 30), (XE + 300, X24[1])], w=56, wobble=12,
              note="the road east from the quay, along the river towards the Anduin Campsite")]
RY = by(24)
rivers = [dict(pts=L([(bx(24) - 300, RY + 470), (bx(24), RY + 360), (bx(24) + 128, RY + 312), (bx(24) + 256, RY + 228), (bx(24) + 400, RY + 150), (bx(24) + 512, RY + 95), (bx(24) + 760, RY + 80), (bx(24) + 1100, RY + 95), (XE + 600, RY + 80)]),
               w=120, wobble=8, margin=0, note="the Anduin along the quay (the level's own black band under the ship), on east along the map's top")]
W_, H_ = XE + 300, by(24) + 512 + 520
box = L([(bx(24) + 64, RY + 40), (W_, RY + 40), (W_, H_), (bx(24) + 36, H_), (bx(24) + 36, RY + 470), (bx(24) + 64, RY + 470)])   # starts inside the level: no ground past its top and left edges
# the trees the level's bottom and east edges cut (8 px spots [x0, y0, x1, y1] of the level) are cleared to new ground: the
# edge clean-up ('clean') took far more (the house's lower 64 px, every tree near the edge), so it is off
CUT = [[0, 58, 4, 64], [24, 60, 37, 64], [54, 24, 64, 40], [61, 16, 64, 24]]
GROVES = [   # the quay's own autumn bush (props sheet id 13), few and far apart: the level's other pieces are cut tree parts and grass bits
 {"kind": "grove", "why": "the quay's autumn bushes on the fields of Lebennin, far apart", "ids": [13], "tones": ["grass"], "gap": [34, 70], "seed": 243, "p": 0.3}]
grass = {"levels": LV, "top": 200, "grass": 1}
region = {
 "name": "Pelargir",
 "why": "Pelargir, the Anduin Docks, as one region (Phase 3, 2026-12-13): the quay where the Corsair flagship lies, the river along the map's top, the fields of Lebennin to the south and east.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 11, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the fields round the quay; hills close them south and east",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 25,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "grass", "clean": "", "clear": CUT} for k in LV],
 "source_levels": LV,
 "tones": {
  "grass": dict(grass, max_tiles=40, specks={"warm_lo": -100, "lum_hi": 999, "red_hi": 28, "n": 2}, why="the quay's own green grass"),
  "track": dict(grass, top=400, grass=0, stone=[80, 0.25, 0.15, 0.1], specks={"warm_lo": -100, "lum_hi": 999, "red_hi": 16, "n": 2}, max_tiles=24, **{"with": "grass"}, redraw=True, paths=[dict(r, pts=L(r['pts'])) for r in roads],
                why="the quay's own cobbled path, on east as a road"),
 },
 "rivers": rivers, "why_rivers": "the Anduin past the quay, see-through water drawn by the page",
 "fringe": "tone", "bank_cols": True, "shore_plain": ["grass"], "bank_no_red": 30,
 "ground_walkable": 1, "tone_clean": 2,
}
open(T + 'pelargir.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'anduin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "key": [4, 2], "block_void": 0, "open": [[XE + SX, X24[1] - 140 + SY, XE + 600 + SX, X24[1] + 140 + SY]], "why_open": "the road's end, at the door to the Anduin Campsite", "under_tone": ["grass"],
          "why": "the low hills of Lebennin round the quay's fields; key colour palette 4 index 2: no tile of the level shows it"})
m['void_b'] = 1; m['why_void_b'] = "pieces drawn in layer B over empty layer A spots stay, with the river under them"
m['water_under'] = 2; m['crumbs_river'] = 200; m['fill_holes'] = 400
m['border'] = 12; m['no_lone_rock'] = 1; m['void_near_river'] = 8; m['why_border'] = 'a small region: the map border rock only 96 px deep, not the Anduin region\'s 320'
m['terrace'] = [10000, 10000]; m['why_terrace'] = "no ledges of the fields' straw between the hills' rock: one mass"
open(T + 'pelargir.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'anduin.build.json'))
b['name'] = 'Pelargir'
for s in b['steps']:
    s['run'] = [[a.replace('anduin', 'pelargir').replace('R2.', 'R24.') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; Pelargir draws its own outline (land_poly)",
                "props": "the quay's own trees and bushes, each with its root shadow",
                "ground": "the quay, the fields round it and the Anduin along the top",
                "mountains": "low hills round the fields",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "the quay's own autumn trees on the fields",
                "pack": "the region file: the level's objects and scripts",
                "picture": "the 3D World picture (maps/x/R24.webp)"}[s['id']]
open(T + 'pelargir.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
pack = {
 "slot": 24, "tileset_level": 24,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [],
 "aliases": [],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": [[XE + 250 + SX, X24[1] - 150 + SY + 100 * i, 32, 100, 1, 0, "the road's end, east: back to the Anduin Campsite (its own entry 0)"] for i in range(3)],
 "arrivals": [],
 "why_doors": "the story's door from the Campsite (level 1, west edge) comes in at the quay's own entries; the road's end leads back",
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window: its neighbour by the road's door, the Anduin region, is in the first",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1000, "split_far": 1,
 "scripts": True,
 "why_scripts": "the level keeps its groups, scripts and paths (the boarding of the flagship)",
 "rim_swappable": 1,
}
open(T + 'pelargir.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Docks entry": [E[24][0] + SX, E[24][1] + SY], "road end": [XE + 150 + SX, X24[1] + SY], "gangway": [bx(24) + 300 + SX, by(24) + 175 + SY]}
open(T + 'pelargir.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[24], (XE + 200, X24[1]), d(24, 300, 180)]
F = {"why": "the fields as the quay shows them; nothing on the road, the entry or the gangway",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["grass"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'pelargir.forest.json', 'w').write(json.dumps(F, indent=1))
