# writes tools/region/camps.*.json (Phase 3 region 10: the Pelennor camps, 2026-12-11)
# run from the repo root: python3 tools/region/camps_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 45500, 14500                 # layout px of design (0, 0): east of the Pelennor Fields, towards the Anduin
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the four battle levels of the second Pelennor tile set (0x08A688FC). Each uses 967-1018 A tiles, so each has
# its own band of rows, 17 cells apart (the zones' margins). By lore, north to south: Theoden's Charge (the Rohirrim
# come in from the north), the Mumakil Attack mid-field, the Mumakil Camp, and the Haradrim Camp furthest south,
# towards the Harlond where the Southrons landed.
BL = {101: ("Theoden's Charge", (24, 0), (640, 1344)), 99: ("Mumakil Attack", (40, 59), (1440, 1344)),
      106: ("Mumakil Camp", (8, 118), (1920, 832)), 104: ("Haradrim Camp", (30, 161), (1600, 1600))}
pk = os.environ.get('RG_WORK', 'scratchpad/camps') + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
LV = [99, 101, 106, 104]
E = {k: d(k, *p) for k, p in {101: (298, 1311), 99: (1217, 1089), 106: (1892, 450), 104: (33, 1406)}.items()}
poly = [(-200, 2300), (200, 1700), (500, 300), (900, -200), (1700, -200), (2300, 600), (3100, 1500), (3300, 2600),
        (3200, 3600), (2800, 4500), (2900, 5200), (2900, 6400), (2500, 6950), (1400, 7000), (500, 6800), (-150, 6200),
        (-200, 5000), (-150, 3800), (-250, 3000)]
roads = [
 dict(pts=[(-250, 2730), (500, 2760), (1250, 2900), E[99]], w=64, wobble=14, note="the road in from the Pelennor Fields (west) to the Mumakil Attack"),
 dict(pts=[E[99], (2600, 1750), (1500, 1520), E[101]], w=56, wobble=14, note="north to Theoden's Charge"),
 dict(pts=[E[99], (2950, 3450), (2450, 4000), E[106]], w=56, wobble=12, note="south to the Mumakil Camp"),
 dict(pts=[E[106], (2400, 4700), (800, 5000), (500, 6250), E[104]], w=56, wobble=14, note="on south to the Haradrim Camp"),
]
straw = {"levels": LV, "top": 20, "grass": 1, "specks": {"warm_lo": 15, "lum_hi": 185, "red_hi": 44, "n": 1}}
region = {
 "name": "Pelennor Camps",
 "why": "the Pelennor's camps and the charge as one region (Phase 3, 2026-12-11): the four battle levels of the second Pelennor tile set, north to south in four row bands (one VRAM zone each).",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 14, "origin_px": [OX, OY],
 "land_poly": L(poly),
 "why_poly": "the eastern Pelennor from the north wall (the Rohirrim's charge) down to the Southron camps by the river road",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 10,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "straw", "clean": "nsew"} for k in LV],
 "source_levels": LV,
 "tones": {
  "straw": dict(straw, gr=[-48, -22], lum=[108, 160], why="the levels' own dry straw grass"),
  "earth": dict(straw, top=40, specks={"warm_lo": 0, "lum_hi": 200, "n": 6}, gr=[-26, -8], lum=[70, 108], warm=[0, 50], blobs=[14, 0.5, 0.45, 5], **{"with": "straw"}, why="the trampled grey-brown earth of the camps and the charge (the Mumakil Attack's own worn band) in ragged patches: the track's tiles, so the zones keep their room"),
  "track": dict(straw, top=40, dry_own=1, specks={"warm_lo": 0, "lum_hi": 200, "n": 6}, gr=[-26, -8], lum=[70, 108], warm=[0, 50], **{"with": "straw"}, redraw=True,
                paths=[dict(r, pts=L(r['pts'])) for r in roads]),
 },
 "near_follow": {"earth": [-22, 0, 0, 37]}, "why_near_follow": "a level's worn earth that runs to its edge (the Mumakil Attack's band) runs on as earth, not into a straight straw line",
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "ground_walkable": 1, "pale_clean": 40, "rim_erode": 4, "tone_clean": 2, "band_w": 8, "band_sm": 6.0,
}
open(T + 'camps.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'mindolluin.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({
 "region_levels": LV, "key": [7, 9], "block_void": [BL[k][0] for k in LV], "void_rock": 1, "under_tone": ["track"], "why_under_tone": "the rock gaps take the track earth only: the earth patches have many more tiles than the zones have room for",
 "open": [[0, 2580 + SY, 300, 2900 + SY]],
 "why_open": "the road in from the Pelennor Fields at the west edge",
 "why": "grey stone round the camps; key colour palette 7 index 9 (248,152,72): no tile of the four levels shows that colour (row 7 index 3 is a campfire's glow here)",
 "why_block_void": "each level's own backdrop round it becomes stone",
 "why_rock_fill": "deep rock gaps take the stone's shadow colour",
})
open(T + 'camps.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'mindolluin.build.json'))
b['name'] = 'Pelennor Camps'
for s in b['steps']:
    s['run'] = [[a.replace('mindolluin', 'camps').replace('R103', 'R99') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the camps draw their own outline (land_poly)",
                "props": "the four levels' own stones, tents' litter and shrubs, each with its root shadow",
                "ground": "the four battle levels in a stair of bands, the straw and trampled earth between them, the tracks",
                "mountains": "grey stone round the camps",
                "zonefit": "tile sets fitted into VRAM: one zone per level",
                "forest": "the levels' own props on the open ground, off the tracks",
                "pack": "the region file: four levels' objects and scripts in one, the road door to the Pelennor Fields",
                "picture": "the 3D World picture (maps/x/R99.webp)"}[s['id']]
open(T + 'camps.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
order = [101, 99, 106, 104]
cuts = [0] + [(cy(a) + ch(a) + cy(b_)) // 2 for a, b_ in zip(order, order[1:])] + [HH]
pack = {
 "slot": 99, "tileset_level": 99,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [104, 106, 101],
 "why_walked": "99 is left out: Theoden's Charge's door into the Mumakil Attack ends Eowyn's chapter, so it stays as in the game",
 "aliases": [{"slot": 101, "base": 99, "start": o(101, 298, 1311) + [0], "first_zone": 0, "why": "the Campsite's (100) door into Theoden's Charge"},
             {"slot": 104, "base": 99, "start": o(104, 33, 1406) + [0], "first_zone": 3, "why": "the Edge's (93) door into the Haradrim Camp"},
             {"slot": 106, "base": 99, "start": o(106, 1892, 450) + [0], "first_zone": 2, "why": "the Hidden Plains' (96) door into the Mumakil Camp"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(4)], "margin": 8, "first_zone": 1, "interiors": {},
 "doors": [[100 + SX, 2580 + SY + 100 * i, 32, 100, 118, 6,
            "(v339) the west road: to Osgiliath (slot 118, entry 6; its river road leads on to the Pelennor Fields)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)],
 "arrivals": [[340 + SX, 2740 + SY, 3, 1, "in from the Pelennor Fields along the west road, facing east"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: its neighbour the Pelennor Fields is in the second half",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1012, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Eowyn's Haradrim Camp, Mumakil Camp, Theoden's Charge and the Mumakil Attack)",
 "rim_swappable": 1,
}
open(T + 'camps.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {BL[k][0]: [E[k][0] + SX, E[k][1] + SY] for k in LV}
W["road west"] = [340 + SX, 2740 + SY]
open(T + 'camps.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[k] for k in LV] + [(340, 2740)]
# props from the camps' own sheet (scratchpad/camps/props/sheet.png, 2026-12-11)
DEAD = [27, 8, 25, 48, 59, 63]
FIRES = [220, 224, 277]
TREES = [53, 60, 67, 91, 103, 107, 177, 197, 209, 225, 227, 240, 241, 243, 253, 254, 256]
STONES = [11, 21, 84, 108, 113, 114, 123, 216, 231, 232, 263]          # boulders in straw
STONES_E = [4, 6, 12, 13, 16, 46, 68, 86, 99, 141, 160, 166, 276, 289]   # boulders on worn earth (their own ground is earth)
LITTER = [30, 94, 95, 98]
F = {"why": "the camps' ground as the levels show it; none on the tracks, the entries or the doors",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["straw"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "the charge's dead first, far apart (gap in 8 px spots: 70-120 = 560-960 px), on the worn earth (their own ground): the fallen mumak and the heaps of fallen Southrons and horses", "ids": DEAD, "tones": ["earth"], "gap": [70, 120], "seed": 53, "p": 0.3},
        {"kind": "grove", "why": "the Haradrim's burnt fire rings, near the camps' trodden earth", "ids": FIRES, "tones": ["earth"], "gap": [70, 120], "seed": 57, "p": 0.15},
        {"kind": "grove", "why": "a few golden trees", "ids": TREES, "tones": ["straw"], "gap": [40, 80], "flat": 0.8, "seed": 54, "p": 0.08},
        {"kind": "grove", "why": "grey boulders in the straw (pieces whose own ground is straw)", "ids": STONES, "tones": ["straw"], "gap": [26, 50], "seed": 51, "p": 0.08},
        {"kind": "grove", "why": "grey boulders on the worn earth (pieces whose own ground is earth: in the straw they showed a dark square)", "ids": STONES_E, "tones": ["earth"], "gap": [22, 44], "seed": 55, "p": 0.08},
        {"kind": "grove", "why": "the battle's litter: broken shields and spears", "ids": LITTER, "tones": ["earth", "track"], "gap": [18, 36], "seed": 52, "p": 0.08}]}}
open(T + 'camps.forest.json', 'w').write(json.dumps(F, indent=1))
