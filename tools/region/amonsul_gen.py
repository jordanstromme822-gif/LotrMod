# writes tools/region/amonsul.*.json (Phase 3 region 23: Amon Sûl, Weathertop, 2026-12-13)
# run from the repo root: python3 tools/region/amonsul_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 38000, 20000                 # layout px of design (0, 0): a free stretch east of Pelargir (the 3D World places it)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# block: Amon Sûl (level 121, its own tile set 0x08AE5390, blank tile 0), the ruined ring of the watch-tower on Weathertop's
# flat crown. Its north part is black sky: rock (block_void), the hill's crown above it. Its sides cut the ring's arches: the
# rock bites into them, the steep flanks of the hill. Lore (FR I 11): the path wound up the hill from the south-west, from
# the Road; so the ring's south side opens onto a slope and a path winds down it to the hill's foot, where the level's own
# story door (-> 0, its way out in the game) now stands at the path's end.
BL = {121: ("Amon Sul", (24, 30), (480, 736))}
LV = [121]
pk = 'scratchpad/amonsul/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
d = lambda k, x, y: (bx(k) + x, by(k) + y)
B0, BY = bx(121), by(121)
E = {121: d(121, 240, 600)}
GAPX = (264, 352)                     # the ring's south side: a gap cut through its fallen stones and crystals for the path
FOOT = BY + 736 + 820                 # the hill's foot: the path's end and the story door
roads = [dict(pts=[d(121, 300, 610), d(121, 308, 736), (B0 + 250, BY + 880), (B0 + 120, BY + 1030), (B0 + 260, BY + 1200),
                   (B0 + 430, BY + 1330), (B0 + 330, BY + 1470), (B0 + 220, FOOT + 120)], w=48, wobble=10,
              note="the path down Weathertop's south slope from the ring to the hill's foot")]
H_ = FOOT + 120
box = L([(B0 + 200, BY + 700), (B0 + 420, BY + 700), (B0 + 720, BY + 860), (B0 + 920, BY + 1150), (B0 + 960, H_),
         (B0 - 520, H_), (B0 - 460, BY + 1100), (B0 - 220, BY + 860), (B0 + 60, BY + 760)])
# the ring's south side, cut for the path (8 px spots [x0, y0, x1, y1] of the level): the crystal cluster between its pillars
CUT = [[GAPX[0] // 8, 80, GAPX[1] // 8, 92]]
GROVES = [   # the crown's own pieces on the slope: loose stones often, the dark crystal clusters (the hill's bare rock) seldom
 {"kind": "grove", "why": "the crown's loose stones down the slope", "ids": [5, 6, 15], "tones": ["dirt"], "gap": [6, 80], "seed": 121, "p": 0.02},
 {"kind": "grove", "why": "the crown's dark crystal clusters, few and far apart", "ids": [12, 17], "tones": ["dirt"], "gap": [70, 140], "seed": 122, "p": 0.5}]
ground = {"levels": LV, "not_ids": [323, 229, 231, 355, 426, 228, 293, 384, 227, 408], "why_not_ids": "earth tiles with a bright dash (a stone slab's lit edge): white streaks on the open slope"}
region = {
 "name": "Amon Sul",
 "why": "Amon Sûl, Weathertop, as one region (Phase 3, 2026-12-13): the ruined ring on the hill's crown, its steep flanks, and the path down the south slope to the hill's foot.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 11, "origin_px": [OX, OY],
 "pad": [4, 3, 4, 0], "why_pad": "rock round the crown: the view never runs off the map's top or sides",
 "land_poly": box, "why_poly": "the south slope below the ring, narrow at the crown and wide at the foot",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 121,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "dirt", "clean": "", "clear": CUT, "void_sky": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "dirt": dict(ground, top=120, stone=[100, 0.12], one_palette=1, why="the crown's own grey-brown earth (mid-light, few dark bits)"),
  "track": dict(ground, top=120, stone=[78, 0.5], lum=[80, 101], one_palette=1, max_tiles=24, **{"with": "dirt"}, redraw=True,
                paths=[dict(r, pts=L(r['pts'])) for r in roads], why="the crown's own cracked, darker earth: the trodden path"),
 },
 "ground_walkable": 1, "tone_clean": 2,
}
open(T + 'amonsul.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'doom.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
iz = json.load(open(T + 'isengard.mountains.json'))
m['recolour'] = iz['recolour']
DOORM = [[B0 + GAPX[0] - 40 + SX, BY + 600 + SY, B0 + GAPX[1] + 40 + SX, BY + 800 + SY]]
m.update({"region_levels": LV, "key": [9, 1], "under_tone": ["dirt"], "border": 12,
          "block_void": [BL[k][0] for k in LV], "bite": {BL[k][0]: [2, 6] for k in LV}, "void_b": 1, "void_rock": 1, "rock_under_max": 64, "rock_under_min": 1, "rock_under_reach": 2, "rock_under_sky": 1, "bite_keeps_open": 1,
          "open": DOORM + [[B0 - 200 + SX, H_ - 140 + SY, B0 + 600 + SX, H_ + 200 + SY]],
          "why": "Weathertop's steep grey flanks round the ring and the slope (Isengard's warm grey); key colour palette 9 index 1: no tile of the level shows it",
          "why_open": "the ring's south gap and the hill's foot, where the path leaves the map"})
m['terrace'] = [10000, 10000]
open(T + 'amonsul.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'pelargir.build.json'))
b['name'] = 'Amon Sul'
for s in b['steps']:
    s['run'] = [[a.replace('pelargir', 'amonsul').replace('R24.', 'R121.') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; Amon Sûl draws its own outline (land_poly)",
                "props": "the crown's own shrubs, crystals and stones, each with its root shadow",
                "ground": "the ring on the crown and the slope below it",
                "mountains": "Weathertop's steep flanks",
                "zonefit": "the tile set fitted into VRAM: one zone",
                "forest": "the crown's own shrubs and stones on the slope",
                "pack": "the region file: the level's objects and scripts",
                "picture": "the 3D World picture (maps/x/R121.webp)"}[s['id']]
open(T + 'amonsul.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
pack = {
 "slot": 121, "tileset_level": 121,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [],
 "aliases": [],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": [], "arrivals": [],
 "move_doors": {"121": [220 - 60, FOOT + 40 - BY, 120, 30]},
 "why_move_doors": "the ring's story exit (-> 0) stood in its south-west corner, where the path now leaves the ring: it moves to the path's end at the hill's foot",
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window: its story door's region, the Anduin, is in the first",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1000, "split_far": 1,
 "scripts": True,
 "why_scripts": "the level keeps its groups, scripts and paths",
 "rim_swappable": 1,
}
open(T + 'amonsul.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"ring entry": [E[121][0] + SX, E[121][1] + SY], "south gap": [B0 + 308 + SX, BY + 760 + SY], "mid slope": [B0 + 260 + SX, BY + 1200 + SY],
     "foot": [B0 + 330 + SX, BY + 1470 + SY]}
open(T + 'amonsul.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[121], (B0 + 220, FOOT)]
F = {"why": "the slope as the crown shows it; nothing on the path or the entry",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["dirt"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'amonsul.forest.json', 'w').write(json.dumps(F, indent=1))
