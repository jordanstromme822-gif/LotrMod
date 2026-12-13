# writes tools/region/paths.*.json (Phase 3 region 19: the Paths of the Dead below the mountain, plan row 11, 2026-12-12)
# run from the repo root: python3 tools/region/paths_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 21500, 24500                 # layout px of design (0, 0): under the White Mountains, between the Dimholt's Glen and the Foothills (borders index 21)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the four cave levels of the Paths tile set (0x08A1A398). Aragorn, Gimli and Legolas's way under the mountain:
#   [Glen 22, Dimholt] > Grey Vapors 88 > Dark Paths 87 > Black Chasm 85 > Paths Campsite 86 > [Foothills 125, White Mountains]
# The Dark Paths and the Black Chasm together pass a VRAM zone (1110 tiles), so two bands of rows: the Vapors and the
# Dark Paths above, the Chasm and the Campsite below; the way runs down and east, deeper under the mountain.
BL = {88: ("Grey Vapors", (0, 0), (1024, 1600)), 87: ("Dark Paths", (38, 44), (1440, 1088)),
      85: ("Black Chasm", (98, 96), (960, 480)), 86: ("Paths Campsite", (135, 101), (480, 800))}
BAND = [[88, 87], [85, 86]]
LV = [86, 88, 87, 85]
pk = 'scratchpad/paths/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {88: d(88, 87, 133), 87: d(87, 98, 850), 85: d(85, 13, 370), 86: d(86, 39, 59)}
X88, N87 = d(88, 950, 1660), d(87, -60, 872)
X87, N85 = d(87, 1500, 40), d(85, -60, 388)
X85, N86 = d(85, 1020, 224), d(86, -60, 56)
XR = bx(87) + 1440 + 240
roads = [
 dict(pts=[X88, (X88[0], N87[1]), N87], w=56, wobble=10, note="the Grey Vapors' south way down into the Dark Paths"),
 dict(pts=[X87, (XR, X87[1]), (XR, N85[1]), N85], w=56, wobble=10, note="from the Dark Paths' north-east corner east, then down the long dark way to the Black Chasm"),
 dict(pts=[X85, N86], w=56, wobble=8, note="over the Chasm's east lip to the Campsite"),
]
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
box = L([(-200, -200), (bx(86) + 480 + 200, -200), (bx(86) + 480 + 200, by(86) + 800 + 200), (-200, by(86) + 800 + 200)])
OPEN = {88: {'s': [(840, 1008)]}, 87: {'w': [(840, 904)], 'e': [(8, 72)], 'n': [(1344, 1432)]},
        85: {'w': [(336, 440)], 'e': [(184, 264)]}, 86: {'w': [(8, 104)]}}
STRIP, POCKET, PAD = 160, 224, 40
voids, pockets, mouths = [], [], []
_rr = _random.Random(21)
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
        pockets += [L(poly(wavy(a, b_, POCKET, 72, 0.7, 1.15))) for a, b_ in ops]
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
VALE = [dict(pts=L(r['pts']), px=200) for r in roads]   # (150 px: the 100 px own grid's smoothing left the long tunnel 128 px wide and the rock closed it)
region = {
 "name": "Paths of the Dead",
 "why": "the Paths of the Dead as one region (Phase 3, 2026-12-12): the four cave levels of the Paths tile set in two row bands (one VRAM zone each), Aragorn, Gimli and Legolas's way under the mountain from the Dimholt to the Foothills.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 21, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the cave floor round the four levels; cave rock closes it",
 "void_polys": voids, "why_void_polys": "the cave walls go on past each level's sides, but for its openings",
 "land_polys": pockets, "why_land_polys": "a pocket of cave floor outside each opening of a level",
 "land_paths": VALE, "why_land_paths": "only tunnels along the ways are floor: the mountain's rock stands between them",
 "pad": [10, 10, 10, 10], "why_pad": "cave rock past the levels on every side: the map's border rock never covers a level",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 21,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "sand", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "sand": {"levels": LV, "top": 160, "stone": [120, 0.1, 1.01, 1.01], "lum": [130, 200], "one_palette": 1, "max_tiles": 40, "why": "the caves' own pale sandy floor (mid-light, few dark bits)"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "framefix": FF, "why_framefix": "the levels' frames (collision 2) across their openings",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings",
}
open(T + 'paths.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'cirith.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"levels": LV, "rock_pal": 13, "ground_pal": 10, "region_levels": LV, "under_tone": ["sand"],
          "why": "the caves' own rock walls round the tunnels, grown from the four levels' dark rock (palette 13) on their sandy floor (palette 10)"})
m['terrace'] = [10000, 10000]; m['why_terrace'] = 'no ledges: a cave roof is one dark mass (the levels draw theirs so)'
m['bite'] = {BL[k][0]: [2, 9] for k in LV}; m.pop('bite_blue', None); m['bite_keeps_open'] = 1; m['bite_no_walk'] = 1; m['keep_level_walk'] = 1; m['road_wobble'] = 12
m['why_bite'] = "the rock bites a wobbly 2-9 spots into the levels' edges, over the walls the edges cut"
m['rock_fill'] = [24, 16, 16, 2]; m['rock_fill_floor'] = 1; m['why_rock_fill'] = 'the cave roof is solid: its gaps past its edge take its own darkest brown, not the sandy floor'
m['rock_dark'] = 0.15; m['why_rock_dark'] = "the roof's pale pillar and ledge bits alone in the rock read as specks: dark roof tiles there"
m['seam_rock'] = [3, 8]; m['why_seam_rock'] = "the levels' cave walls go on over the tunnel floor beside their openings: no straight cut where a level's rock meets the floor"
m['block_void'] = [BL[k][0] for k in LV]
DOORM = [(88, 0, 60, 200, 220), (86, 0, 600, 120, 820)]   # the Grey Vapors' way in from the Glen (story door), the Campsite's way out to the Foothills (story door)
mouths += [[bx(k) + x0 + SX, by(k) + y0 + SY, bx(k) + x1 + SX, by(k) + y1 + SY] for k, x0, y0, x1, y1 in DOORM]
EDGEW = [(88, 0, 1000, 120, 1600), (88, 900, 1160, 1024, 1600), (88, 880, 100, 1024, 760), (86, 0, 360, 140, 800)]   # 88's own paths along its west and east sides (its halves join only there) and 86's west side (to the Foothills door): each has its own wall drawn at the edge, so no bite (a bite left slivers of floor in the rock)
m['bite_keep'] = list(mouths) + [[bx(k) + x0 + SX, by(k) + y0 + SY, bx(k) + x1 + SX, by(k) + y1 + SY] for k, x0, y0, x1, y1 in EDGEW]   # the openings' mouths (their floor runs on into the tunnels), the story doors' ways, the edge paths
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings and the story doors' ways: no rock closes or bites them"
open(T + 'paths.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'cirith.build.json'))
b['name'] = 'Paths of the Dead'
for s_ in b['steps']:
    s_['run'] = [[a.replace('cirith', 'paths').replace('R7.', 'R86.') for a in r] for r in s_['run']]
    if s_['id'] == 'props': s_['env']['LEVELS'] = ','.join(map(str, LV))
    s_['why'] = {"borders": "which region owns each 100 px square; the Paths draw their own outline (land_poly)",
                "props": "the four levels' own stalagmites, skulls and stones, each with its root shadow",
                "ground": "the four cave levels in two bands of rows and the tunnels between them",
                "mountains": "the caves' rock walls round the tunnels",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own stalagmites and bones along the tunnels",
                "pack": "the region file: four levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R86.webp)"}[s_['id']]
open(T + 'paths.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 86, "tileset_level": 86,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [87, 85, 86],
 "why_walked": "the levels walked into along the tunnels (the story doors go 88 -> 87 -> 85 -> 86): their doors go. The Glen's door into the Grey Vapors (22 -> 88) and the Campsite's way out to the Foothills (86 -> 125) stay story doors",
 "aliases": [{"slot": 88, "base": 86, "start": o(88, 87, 133) + [1], "first_zone": zone_of[88], "why": "the Glen's door into the Paths (22 -> 88 entry 0)"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(len(BAND))], "margin": 6, "first_zone": zone_of[86], "interiors": {},
 "doors": [],
 "arrivals": [],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window: the Dimholt and the White Mountains (its neighbours by the story doors) are in the first",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (the Dead's chapter under the mountain)",
 "rim_swappable": 1,
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones",
 "campfire_level": 86, "why_campfire_level": "the Campsite's fire is the region's fireside entry",
 "campfire_offsets": [[-24, -30], [24, -28]], "why_campfire_offsets": "the fire stands on the spiral's tip over the mist: the ground below it is the chasm's lip, so the heroes wake just above it",
}
open(T + 'paths.pack.json', 'w').write(json.dumps(pack, indent=1))
# walk points: each way's two ends, just inside the level openings they join (the levels' insides are the game's own:
# the Gate's terraces join by its own climbs, which this check doesn't follow)
W = {}
for nm, q, (ux, uy) in [("Vapors south", X88, (0, -1)), ("Dark Paths west", N87, (1, 0)), ("Dark Paths north-east", X87, (-1, 0)),
                        ("Chasm west", N85, (1, 0)), ("Chasm east", X85, (-1, 0)), ("Campsite west", N86, (1, 0)),
                        ("Vapors entry", E[88], (0, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
open(T + 'paths.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "the Paths as the levels show them; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["sand"], "inset": 1, "walkable_only": 1, "passes": [
       {"kind": "grove", "why": "the caves' own rubble heaps along the tunnels' sides", "ids": [54, 70, 74], "tones": ["sand"], "gap": [30, 60], "seed": 71, "p": 0.5},
       {"kind": "grove", "why": "the bones of those who went before (the caves' own skull piles), few", "ids": [0, 1, 6, 9, 17, 20, 23, 28, 36, 39, 41, 49, 58, 62], "tones": ["sand"], "gap": [26, 54], "seed": 72, "p": 0.45},
       {"kind": "grove", "why": "the caves' own pebbles", "ids": [2, 12, 24, 30, 31, 45, 50, 51, 57, 59, 65, 72, 73], "tones": ["sand"], "gap": [16, 36], "seed": 73, "p": 0.5}]}}
open(T + 'paths.forest.json', 'w').write(json.dumps(F, indent=1))
