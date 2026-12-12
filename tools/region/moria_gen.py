# writes tools/region/moria.*.json (Phase 3 region 20: the Mines of Moria, plan row 11, 2026-12-12)
# run from the repo root: python3 tools/region/moria_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 37000, 22200                 # layout px of design (0, 0): a free stretch of the border grid (its own outline: land_poly; borders index 22)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the four halls of the Moria tile set (0x08926AA4). The Fellowship's way through:
#   Hall Top 82 (the chapter's start) > [door] Long Stairs 83 > Treasure Hoards 84 > [door] Hall 81 > [door: 49 Balin's Tomb]
# The halls are walled rooms joined by arched doors; only the Long Stairs' east side and the Treasure Hoards' west side
# open onto each other, so a tunnel joins those two and the other doors stay (they lead to the region's own slots 83 and 81).
# Each hall alone nearly fills a VRAM zone (645-1020 A tiles): one band of rows each. Balin's Tomb (49, a part per hero)
# stays a story level.
BL = {82: ("Hall Top", (0, 0), (2048, 1408)), 83: ("Long Stairs", (2, 62), (800, 1760)),
      84: ("Treasure Hoards", (40, 135), (2048, 1632)), 81: ("Hall", (60, 204), (1184, 1792))}
BAND = [[82], [83], [84], [81]]
LV = [82, 83, 84, 81]
pk = 'scratchpad/moria/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {82: d(82, 1938, 294), 83: d(83, 75, 63), 84: d(84, 43, 56), 81: d(81, 243, 114)}
X83, N84 = d(83, 860, 1548), d(84, -60, 60)
XR = bx(83) + 800 + 300
roads = [
 dict(pts=[X83, (XR, X83[1]), (XR, N84[1]), N84], w=56, wobble=4, note="the Long Stairs' east way down a dark passage to the Treasure Hoards"),
]
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
box = L([(-200, -200), (bx(84) + 2048 + 200, -200), (bx(84) + 2048 + 200, by(81) + 1792 + 200), (-200, by(81) + 1792 + 200)])
OPEN = {83: {'e': [(1512, 1584)]}, 84: {'w': [(16, 104)]}}
STRIP, POCKET, PAD = 160, 200, 32
voids, pockets, mouths = [], [], []
_rr = _random.Random(22)
def wavy(a, b_, dep, wid, lo, hi, step=48):
    n = max(2, int((b_ - a + 2 * wid) / step)); p1, p2 = _rr.uniform(0, 6.3), _rr.uniform(0, 6.3)
    far = [(a - wid + (b_ - a + 2 * wid) * i / n, dep * (lo + (hi - lo) * (0.5 + 0.3 * math.sin(i * 0.9 + p1) + 0.2 * math.sin(i * 2.3 + p2))))
           for i in range(n + 1)]
    if not wid: return [(a, 0)] + far + [(b_, 0)]
    m_ = 5; sideL = [(a - wid * (j / m_) ** 0.7 + _rr.uniform(-14, 14), dep * lo * j / m_) for j in range(1, m_)]
    sideR = [(b_ + wid * (j / m_) ** 0.7 + _rr.uniform(-14, 14), dep * lo * j / m_) for j in range(m_ - 1, 0, -1)]
    return [(a, 0)] + sideL + far + sideR + [(b_, 0)]
for k in LV:
    w_, h_ = BL[k][2]; X0_, Y0_ = bx(k), by(k)
    for sd in 'nswe':
        span = w_ if sd in 'ns' else h_
        ops = [(a - PAD, b_ + PAD) for a, b_ in OPEN.get(k, {}).get(sd, []) if b_ - a >= 64]
        cuts_, prev = [], -STRIP // 2
        for a, b_ in ops: cuts_.append((prev, a)); prev = b_
        cuts_.append((prev, span + STRIP // 2))
        def poly(pts):
            if sd == 'n': return [(X0_ + u, Y0_ - v) for u, v in pts]
            if sd == 's': return [(X0_ + u, Y0_ + h_ + v) for u, v in pts]
            if sd == 'w': return [(X0_ - v, Y0_ + u) for u, v in pts]
            return [(X0_ + w_ + v, Y0_ + u) for u, v in pts]
        voids += [L(poly(wavy(a, b_, STRIP, 0, 0.55, 1.25))) for a, b_ in cuts_ if b_ > a]
        pockets += [L(poly(wavy(a, b_, POCKET, 40, 0.8, 1.1))) for a, b_ in ops]
        for a, b_ in ops:
            q = poly([(a + 8, -56), (b_ - 8, -56), (b_ - 8, 140), (a + 8, 140)]); xs_ = [u for u, v in q]; ys_ = [v for u, v in q]
            mouths.append([min(xs_) + SX, min(ys_) + SY, max(xs_) + SX, max(ys_) + SY])
WF = []
for k in LV:
    w_, h_ = BL[k][2]
    for sd, lst in OPEN.get(k, {}).items():
        for a, b_ in lst:
            r = {'w': (-16, a, 112, b_), 'e': (w_ - 112, a, w_ + 16, b_), 'n': (a, -16, b_, 112), 's': (a, h_ - 112, b_, h_ + 16)}[sd]
            WF.append([bx(k) + r[0] + SX, by(k) + r[1] + SY, bx(k) + r[2] + SX, by(k) + r[3] + SY])
FF = []
for k in LV:
    w_, h_ = BL[k][2]
    for sd, lst in OPEN.get(k, {}).items():
        for a, b_ in lst:
            r = {'w': (-16, a, 24, b_), 'e': (w_ - 24, a, w_ + 16, b_), 'n': (a, -16, b_, 24), 's': (a, h_ - 24, b_, h_ + 16)}[sd]
            FF.append([bx(k) + r[0] + SX, by(k) + r[1] + SY, bx(k) + r[2] + SX, by(k) + r[3] + SY])
RPAL, GPAL = [0, 15], 9   # the halls' own black rock past their walls (row 0) and the hewn walls round it (row 15), on their grey floor (row 9)
GROVES = [   # the halls' own pieces (props sheet ids), grey ones only (no sandy-floor bits)
 {"kind": "grove", "why": "fallen masonry along the passage's sides (the halls' own rubble heaps)", "ids": [21, 30, 49, 56, 59, 65, 73, 76, 77, 80, 84], "tones": ["stone"], "gap": [30, 60], "seed": 81, "p": 0.5},
 {"kind": "grove", "why": "the dwarves' carved rune stones, few", "ids": [0, 1, 3, 7, 12, 24, 26, 29], "tones": ["stone"], "gap": [44, 84], "seed": 82, "p": 0.35},
 {"kind": "grove", "why": "the halls' own pebbles and chips", "ids": [14, 20, 63, 64], "tones": ["stone"], "gap": [16, 36], "seed": 83, "p": 0.5}]
VALE = [dict(pts=L(r['pts']), px=200) for r in roads]   # (150 px: the 100 px own grid's smoothing left the long tunnel 128 px wide and the rock closed it)
region = {
 "name": "Mines of Moria",
 "why": "the Mines of Moria as one region (Phase 3, 2026-12-12): the four halls of the Moria tile set in four row bands (one VRAM zone each), the Fellowship's way through the Dwarrowdelf from Hall Top down to the Hall before Balin's Tomb.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 22, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the hewn floor round the four halls; the mountain's rock closes it",
 "void_polys": voids, "why_void_polys": "the halls' walls go on past each level's sides, but for its openings",
 "land_polys": pockets, "why_land_polys": "a pocket of hewn floor outside each opening of a hall",
 "land_paths": VALE, "why_land_paths": "only the dwarves' passage along the way is floor: solid rock stands between the halls",
 "pad": [10, 10, 10, 10], "why_pad": "rock past the halls on every side: the map's border rock never covers a hall",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 22,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "stone", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "stone": {"levels": LV, "top": 160, "stone": [70, 0.15, 1.01, 1.01], "lum": [60, 140], "max_tiles": 40, "specks": {"warm_lo": -100, "lum_hi": 255, "red_hi": 30, "n": 0}, "why": "the halls' own grey hewn floor (no sandy patches, no dark bits)"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "framefix": FF, "why_framefix": "the levels' frames (collision 2) across their openings",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings",
}
open(T + 'moria.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'paths.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"levels": LV, "rock_pal": RPAL, "ground_pal": GPAL, "region_levels": LV, "under_tone": ["stone"],
          "why": "the mountain's rock round the passage, grown from the halls' own hewn walls on their grey floor"})
m['terrace'] = [10000, 10000]; m['why_terrace'] = 'no ledges: the rock between the halls is one dark mass (the halls draw theirs so)'
m['bite'] = {BL[k][0]: [2, 9] for k in LV}; m.pop('bite_blue', None); m['bite_keeps_open'] = 1; m['bite_no_walk'] = 1; m['keep_level_walk'] = 1; m['road_wobble'] = 4
m['why_bite'] = "the flat rock bites a wobbly 2-9 spots into the halls' blocked edges: no straight cut where a hall's map ends"
m['rock_fill'] = [24, 16, 16, 2]; m['rock_fill_floor'] = 1; m['why_rock_fill'] = "the rock is solid: its gaps past its edge take its own darkest tone, not the floor"
m.pop('rock_dark', None); m['rock_solid'] = [16, 0, 0]; m['why_rock_solid'] = "the rock between the halls is the halls' own flat dark past their walls (16, 0, 0)"
m['seam_rock'] = [3, 8]; m['why_seam_rock'] = "the rock goes on over the passage floor beside a hall's blocked edge: no straight cut there"
m['block_void'] = ['Hall Top', 'Treasure Hoards', 'Hall']   # their see-through spots (the solid rock past their walls) take the flat rock; the Long Stairs' are rows under its props and stay as the hall draws them
DOORM = [(82, 0, 120, 200, 360), (82, 1840, 200, 2048, 400), (83, 0, 0, 200, 200), (84, 1880, 1080, 2048, 1320), (81, 140, 0, 360, 240), (81, 1000, 1420, 1184, 1660)]   # the halls' doors and entries near their edges (82 -> 83, 82's start, 83's entry, 84 -> 81, 81's entry, 81 -> Balin's Tomb)
mouths += [[bx(k) + x0 + SX, by(k) + y0 + SY, bx(k) + x1 + SX, by(k) + y1 + SY] for k, x0, y0, x1, y1 in DOORM]
EDGEW = [(83, 680, 440, 800, 640)]   # the Long Stairs' arch in its east wall
m['bite_keep'] = list(mouths) + [[bx(k) + x0 + SX, by(k) + y0 + SY, bx(k) + x1 + SX, by(k) + y1 + SY] for k, x0, y0, x1, y1 in EDGEW]
m['open'] = mouths; m['why_open'] = "the mouths of the halls' openings and the doors' ways: no rock closes or bites them"
open(T + 'moria.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'paths.build.json'))
b['name'] = 'Mines of Moria'
for s_ in b['steps']:
    s_['run'] = [[a.replace('paths', 'moria').replace('R86.', 'R82.') for a in r] for r in s_['run']]
    if s_['id'] == 'props': s_['env']['LEVELS'] = ','.join(map(str, LV))
    s_['why'] = {"borders": "which region owns each 100 px square; Moria draws its own outline (land_poly)",
                "props": "the four halls' own pillars, rubble and bones, each with its root shadow",
                "ground": "the four halls in four bands of rows and the passage between the Long Stairs and the Treasure Hoards",
                "mountains": "the mountain's rock round the halls and the passage",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the halls' own rubble and bones along the passage",
                "pack": "the region file: four halls' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R82.webp)"}[s_['id']]
open(T + 'moria.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 82, "tileset_level": 82,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [84],
 "why_walked": "the Treasure Hoards are walked into down the passage from the Long Stairs: the Stairs' door to them goes. The halls' other doors (82 -> 83, 84 -> 81) stay and land in the region's own slots 83 and 81; the Hall's door to Balin's Tomb (49) stays a story door",
 "aliases": [{"slot": 83, "base": 82, "start": o(83, 75, 63) + [3], "first_zone": zone_of[83], "why": "Hall Top's door to the Long Stairs (82 -> 83 entry 0)"},
             {"slot": 81, "base": 82, "start": o(81, 243, 114) + [3], "first_zone": zone_of[81], "why": "the Treasure Hoards' door to the Hall (84 -> 81 entry 0)"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(len(BAND))], "margin": 6, "first_zone": zone_of[82], "interiors": {},
 "doors": [],
 "arrivals": [],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: the Paths of the Dead (the other cave region) is in the second",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every hall keeps its groups, scripts and paths (the Fellowship's chapter in Moria)",
 "rim_swappable": 1,
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones",
}
open(T + 'moria.pack.json', 'w').write(json.dumps(pack, indent=1))
# walk points: the passage's two ends just inside the openings it joins, and each hall's entry
W = {}
for nm, q, (ux, uy) in [("Long Stairs east", X83, (-1, 0)), ("Treasure Hoards west", N84, (1, 0)),
                        ("Hall Top start", E[82], (0, 0)), ("Long Stairs entry", E[83], (0, 0)), ("Hall entry", E[81], (0, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
open(T + 'moria.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "Moria as the halls show it; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["stone"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + 'moria.forest.json', 'w').write(json.dumps(F, indent=1))
