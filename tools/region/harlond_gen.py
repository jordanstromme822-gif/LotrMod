# writes tools/region/harlond.*.json (Phase 3 region 21: the Harlond, Minas Tirith's docks on the Anduin, 2026-12-13)
# run from the repo root: python3 tools/region/harlond_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 30000, 20000                 # layout px of design (0, 0): the Harlond on the border map (picture 19, borders index 11)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# block: the Minas Tirith Docks (level 25, its own tile set 0x0888C7C4), the quays of the Harlond where the Corsair
# flagship (14 Above) puts in: the towers of the quay on the Anduin's west bank, the river north of them. The story
# leaves it by its east edge (door -> 107, the Outpost on Mindolluin's slopes): here a road runs on east from that edge
# through the fields of the Pelennor's south end, and the door stands at the road's end.
BL = {25: ("Minas Tirith Docks", (24, 30), (1056, 640))}
LV = [25]
pk = 'scratchpad/harlond/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {25: d(25, 236, 292)}
X25 = d(25, 1110, 448)               # just past the level's east edge, where its cobbled road runs off
XE = bx(25) + 1056 + 820             # the road's end: the door to Mindolluin's Outpost (the story's own exit)
roads = [dict(pts=[d(25, 960, 452), X25, (X25[0] + 240, X25[1] + 30), (X25[0] + 520, X25[1] - 20), (XE + 300, X25[1] + 10)], w=56, wobble=12,
              note="the road east from the quays, up through the fields towards Mindolluin's slopes")]
RY = by(25)
rivers = [dict(pts=L([(-600, RY - 260), (bx(25) - 260, RY + 10), (bx(25) + 520, RY - 120), (bx(25) + 1056 + 260, RY - 40), (XE + 900, RY - 320)]),
               w=660, wobble=26, margin=0, note="the Anduin past the quays, west to east along the level's own water")]
W_, H_ = XE + 300, by(25) + 640 + 280
box = L([(bx(25) - 700, RY - 560), (W_, RY - 560), (W_, H_), (bx(25) - 700, H_)])   # the river is the north edge: only a strip of its far bank, hills past it
# the moored flagship's hull (cut by the level's top and left edges), its gangway and the pier under it with its piles are
# cleared to the river, down to the quay's own shore: per 8 px column of the level, the rows cleared [col, first, end]. Found
# from the level's picture (a flood from the top-left over the brown and black cells, stopped by grass and the pale stone):
# the quay tower's roof (cols 43-45; col 43 row 6, the eave's last 8 px, goes with the hull's wedge in it), the two obelisks on the shore (cols 25-26 from row 26, cols 36-37 from row 18, its tip) and the
# posts standing in the void (cols 1-2, 13-14) stay whole
HULL = [44, 33, 33, 43, 43, 43, 43, 42, 42, 41, 41, 41, 40, 29, 29, 39, 39, 37, 35, 34, 34, 33, 33, 32, 32, 26, 26, 31, 31, 30, 30,
        29, 28, 27, 27, 26, 18, 18, 26, 26, 26, 25, 25, 7, 4, 1]
CLEAR = [[c, 0, c + 1, r] for c, r in enumerate(HULL)]
GROVES = []   # (2026-12-13) the quay's paving patches read as stamped copies on the open fields, and its obelisks found no room: none
grass = {"levels": LV, "top": 200, "grass": 1}
region = {
 "name": "Harlond",
 "why": "the Harlond, Minas Tirith's quays on the Anduin, as one region (Phase 3, 2026-12-13): the Minas Tirith Docks level on the river's west bank, with the fields of the Pelennor's south end round it.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 11, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the fields round the quays; hills close them",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 25,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "grass", "clean": "sew", "clear": CLEAR} for k in LV],
 "source_levels": LV,
 "tones": {
  "grass": dict(grass, max_tiles=40, specks={"warm_lo": -100, "lum_hi": 999, "red_hi": 28, "n": 2}, why="the quay's own olive grass"),
  "track": dict(grass, top=400, grass=0, earth=1, warm=[-10, 45], max_tiles=24, **{"with": "grass"}, redraw=True, paths=[dict(r, pts=L(r['pts'])) for r in roads],
                why="the quay's own cobbled road, on east from its edge"),
 },
 "rivers": rivers, "why_rivers": "the Anduin past the quays, see-through water drawn by the page",
 "fringe": "tone", "bank_cols": True, "shore_plain": ["grass"],
 "ground_walkable": 1, "tone_clean": 2,
}
open(T + 'harlond.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'anduin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "key": [5, 12], "block_void": 0, "open": [[XE - 200 + SX, X25[1] - 140 + SY, XE + 400 + SX, X25[1] + 140 + SY]], "why_open": "the road's end, at the door to Mindolluin", "under_tone": ["grass"],
          "why": "the low hills of the Pelennor's south end round the quays; key colour palette 5 index 12: no tile of the level shows it"})
m['void_b'] = 1; m['why_void_b'] = "the quay tower's roof and walls are drawn in layer B over empty layer A spots: they stay, not the river"
m['water_under'] = 2; m['crumbs_river'] = 200; m['fill_holes'] = 400
m['terrace'] = [10000, 10000]; m['why_terrace'] = "no ledges of the fields' straw between the hills' rock: one mass, as the quay's grass meets it"
open(T + 'harlond.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'anduin.build.json'))
b['name'] = 'Harlond'
for s in b['steps']:
    s['run'] = [[a.replace('anduin', 'harlond').replace('R2.', 'R25.') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the Harlond draws its own outline (land_poly)",
                "props": "the quay's own posts, towers and bollards, each with its root shadow",
                "ground": "the quays, the fields round them and the Anduin north of them",
                "mountains": "low hills round the fields",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "the quay's own posts along the road",
                "pack": "the region file: the level's objects and scripts",
                "picture": "the 3D World picture (maps/x/R25.webp)"}[s['id']]
open(T + 'harlond.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
pack = {
 "slot": 25, "tileset_level": 25,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [],
 "aliases": [],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": [], "arrivals": [],
 "move_entries": {"0.0": [236, 292], "0.1": [268, 280]},
 "why_move_entries": "the heroes stepped off the flagship's gangway onto the pier (entries (129,168), (157,156)); the pier is river now, so they land on the quay's grass where it met the shore",
 "move_doors": {"25": [XE - 140 - bx(25), X25[1] - 60 - by(25), 30, 120]},
 "why_move_doors": "the quay's story exit (-> 107, the Outpost on Mindolluin) stood on its east edge, where the road now runs on: it moves to the road's end",
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window: its neighbour by the story door, Mindolluin, is in the first",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1000, "split_far": 1,
 "scripts": True,
 "why_scripts": "the level keeps its groups, scripts and paths (the landing at the Harlond)",
 "rim_swappable": 1,
}
open(T + 'harlond.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"Docks entry": [E[25][0] + SX, E[25][1] + SY], "road end": [XE - 260 + SX, X25[1] + SY], "quay east edge": [X25[0] - 120 + SX, X25[1] + SY]}
open(T + 'harlond.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[25], (XE - 140, X25[1])]
F = {"why": "the fields as the quay shows them; nothing on the road or the entry",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["grass"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'harlond.forest.json', 'w').write(json.dumps(F, indent=1))
