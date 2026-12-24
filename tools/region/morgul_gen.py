# writes tools/region/morgul.*.json (Phase 3 region 14: the Morgul Vale, plan row 9, 2026-12-12)
# run from the repo root: python3 tools/region/morgul_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 41000, 21000                 # layout px of design (0, 0): east of the Anduin, under the Ephel Duath
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the seven outdoor levels of the Morgul tile set (0x089E66D8, empty tile 0). Frodo's way through them:
#   Vale of Morgul 79 > Crossroads 76 > Minas Morgul 78 > Gate 77 > [Secret Cave 89] > Bridge 74 > Valley 80 > Campsite 75
#   > the Stairs of Cirith Ungol (12, the next region)
# Five bands of rows (one VRAM zone each, 17 cells apart). No two of the levels fit one zone's 512 B tiles together
# except the Vale with the Bridge and the Valley with the Campsite, so the way zigzags through the bands: the Gate stands
# alone at the top, the Vale (west) and the Bridge (east) below it, then the Crossroads, the city, and the Valley with
# the Campsite at the bottom; the roads run between the bands.
BL = {77: ("Gate", (75, 0), (1248, 1600)), 79: ("Vale of Morgul", (0, 67), (1024, 800)),
      74: ("Bridge", (152, 67), (1088, 1248)), 76: ("Crossroads", (32, 123), (1024, 1056)),
      78: ("Minas Morgul", (44, 181), (1920, 736)), 80: ("Valley", (116, 213), (1632, 1024)),
      75: ("Campsite", (179, 222), (480, 480))}
BAND = [[77], [79, 74], [76], [78], [80, 75]]
LV = [75, 79, 76, 78, 77, 74, 80]
pk = os.environ.get('RG_WORK', 'scratchpad/morgul') + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
# the levels' own entries (level px, from the story map's way-in points) and exits (their story doors)
E = {79: d(79, 30, 582), 76: d(76, 57, 191), 78: d(78, 21, 97), 77: d(77, 1117, 1556), 74: d(74, 82, 181), 80: d(80, 20, 56), 75: d(75, 36, 221)}
X79, X76, X78 = d(79, 1084, 512), d(76, 720, 1110), d(78, 900, -60)
X77, X74, X80 = d(77, 1308, 748), d(74, 1150, 1032), d(80, 1694, 528)
N76, N78, N77, N74, N80, N75 = d(76, -60, 216), d(78, -60, 144), d(77, 1148, 1660), d(74, -60, 196), d(80, -60, 88), d(75, -60, 244)
AP = 260   # each way leaves and meets a level square to its opening, out past the strip of rock along the level's side
ap = lambda q, dx, dy: (q[0] + dx * AP, q[1] + dy * AP)
roads = [
 dict(pts=[X79, ap(X79, 1, 0), (1300, 2900), (700, 3700), ap(N76, -1, 0), N76], w=56, wobble=12, note="the Vale's east end down to the Crossroads"),
 dict(pts=[X76, (X76[0], 5400), (1100, 5420), ap(N78, -1, 0), N78], w=56, wobble=12, note="the Crossroads' south road down to Minas Morgul"),
 dict(pts=[X78, ap(X78, 0, -1), (2750, 4900), (2750, 3800), (3100, 2400), (3300, 2100), ap(N77, 0, 1), N77], w=56, wobble=12,
      note="up from the city's north side, between the Crossroads and the Bridge, to the Gate"),
 dict(pts=[(3300, 2100), (3900, 2380), ap(N74, -1, 0), N74], w=56, wobble=12,
      note="a fork off the Gate's road east to the Bridge (the Gate's own way there is its mine door, kept as in the game)"),
 dict(pts=[X74, ap(X74, 1, 0), (6350, 4000), (5300, 5600), (3900, 6400), ap(N80, -1, 0), N80], w=56, wobble=12, note="the Bridge's east side down the long way to the Valley"),
 dict(pts=[X80, N75], w=56, wobble=10, note="the Valley's east end on to the Campsite"),
]
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
box = L([(-200, -200), (6700, -200), (6700, 8100), (-200, 8100)])
OPEN = {79: {'w': [(512, 680)], 'e': [(420, 600)]}, 76: {'w': [(168, 264)], 's': [(704, 872)]},
        78: {'w': [(56, 232)], 'n': [(584, 912)]}, 77: {'s': [(1056, 1240)]},
        74: {'w': [(24, 368)], 'e': [(824, 1240)]}, 80: {'w': [(8, 168)], 'e': [(464, 592)]},
        75: {'w': [(144, 344)], 'e': [(136, 392)]}}
STRIP, POCKET, PAD = 160, 224, 40
voids, pockets, mouths = [], [], []
_rr = _random.Random(14)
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
VALE = [dict(pts=L(r['pts']), px=240) for r in roads]
VALE += [dict(pts=L([(-200, E[79][1] + 10), E[79]]), px=200),              # west, down the vale towards the Crossroads of Ithilien
         dict(pts=L([d(75, 540, 264), (6700, by(75) + 264)]), px=170)]       # east, towards the Stairs of Cirith Ungol
region = {
 "name": "Morgul Vale",
 "why": "the Morgul Vale as one region (Phase 3, 2026-12-12): the seven outdoor levels of the Morgul tile set in five row bands (one VRAM zone each), Frodo's way from the Vale past Minas Morgul to the Campsite under the Stairs.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 15, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the stony land round the seven levels; mountains close it",
 "void_polys": voids, "why_void_polys": "the Ephel Duath go on past each level's sides, but for its openings",
 "land_polys": pockets, "why_land_polys": "a pocket of stony ground outside each opening of a level",
 "land_paths": VALE, "why_land_paths": "only gorges along the ways are land: the Mountains of Shadow stand between them",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 14,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "stone", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "stone": {"levels": LV, "top": 160, "stone": [108, 0.1], "lum": [96, 150], "one_palette": 1, "why": "the levels' own grey stony ground (mid-light, few dark bits, no green, no water)"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "open": [[bx(78) + SX - 40, by(78) + SY + 8, bx(78) + SX, by(78) + SY + 88]], "why_open": "the bridge's planks ran on 3 spots west of Minas Morgul's edge into the rock (and showed orange there): stony ground instead",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings (the stony ground runs on to the edge, but the map's edge was blocked): plain ground spots there walk",
}
open(T + 'morgul.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'whitemts.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
for k in ('terrace_rows', 'under_tone', 'recolour'): m.pop(k, None)
m.update({"region_levels": LV, "key": [7, 12], "under_tone": ["stone"],
          "why": "the Ephel Duath round the gorges"})
m['edge_wobble'] = 5; m['why_edge_wobble'] = "the gorges are narrow: a longer wobble ran rock tongues across them from the strips by the levels"
m['under_own_banks'] = [4]
m['rock_under_max'] = 15; m['why_rock_under_max'] = "the Morgul water is dithered (half see-through over the game's water layer): rock under it showed the key colour in the game"
m['bite'] = {BL[k][0]: [2, 9] for k in LV}; m['bite_blue'] = 1
m['why_bite'] = "the levels' own water (the Vale's pool, the Morgulduin) that the map's edge cut ends in the rock with a wobbly shore"
m['block_void'] = [BL[k][0] for k in LV]; m['why_block_void'] = "the sky past the levels' edges takes the rock (the mountains go on behind them)"
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings: no rock closes them"
open(T + 'morgul.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'whitemts.build.json'))
b['name'] = 'Morgul Vale'
for s in b['steps']:
    s['run'] = [[a.replace('whitemts', 'morgul').replace('R123', 'R75') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the Morgul Vale draws its own outline (land_poly)",
                "props": "the seven levels' own crags, dead trees and stones, each with its root shadow",
                "ground": "the seven Morgul levels in five bands of rows and the stony gorges between them",
                "mountains": "the Mountains of Shadow round the gorges",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own crags and dead trees along the ways",
                "pack": "the region file: seven levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R75.webp)"}[s['id']]
open(T + 'morgul.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
VY = E[79][1] + 10   # (v339) the vale's way west (VALE), at the region's west edge
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 75, "tileset_level": 75,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [76, 78, 77, 80, 75],
 "why_walked": "the levels walked into along the ways (the story doors go 79 -> 76 -> 78 -> 77 -> [89] -> 74 -> 80 -> 75): their doors go. The Bridge is not walked: the Gate's mine door into it (77 -> 74 entry 1), the Secret Cave door (77 -> 89) and the Stairs door (75 -> 12) stay as in the game; a fork of the Gate's road also reaches the Bridge's west trail",
 "aliases": [{"slot": 79, "base": 75, "start": o(79, 30, 582) + [1], "first_zone": zone_of[79], "why": "Frodo's part starts in the Vale of Morgul"},
             {"slot": 74, "base": 75, "start": o(74, 82, 181) + [1], "first_zone": zone_of[74], "entries_from": [[74, 1]], "why": "the Secret Cave's door out into the Bridge; entry 1 (the Bridge's mine mouth) for the Gate's mine door"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(len(BAND))], "margin": 8, "first_zone": zone_of[75], "interiors": {},
 "doors": [[SX - 200, VY - 160 + SY + 107 * i, 32, 107 if i < 2 else 106, 118, 8,
            "(v339) the vale's way west, west edge: out to Osgiliath and Ithilien (slot 118, entry 8)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)],
 "arrivals": [o(75, 330, 254) + [3, 2, "(v321) down the Stairs of Cirith Ungol: in from the Campsite's east opening, facing west (the Stairs door's touch box stays clear)"],
              [300 + SX - 200, VY + SY, 4, 1, "(v339) in from Osgiliath and Ithilien up the vale's way, at the west edge, facing east"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window: the Stairs of Cirith Ungol (the next region, first half) are its neighbour",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Frodo's and Sam's chapter in the Morgul Vale)",
 "rim_swappable": 1,
 "campfire_offsets": [[-30, -18], [10, -18]], "why_campfire_offsets": "the Campsite's fire stands just above its cliff: the heroes wake a step above it, not below",
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer (as the Vale has none): the Campsite's sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones, so it showed yellow and orange junk through the dithered water",
 "campfire_level": 75, "why_campfire_level": "the Campsite's fire is the region's fireside entry",
}
open(T + 'morgul.pack.json', 'w').write(json.dumps(pack, indent=1))
# walk points: each way's two ends, just inside the level openings they join (the levels' insides are the game's own:
# the Gate's terraces join by its own climbs, which this check doesn't follow)
W = {}
for nm, q, (ux, uy) in [("Vale east", X79, (-1, 0)), ("Crossroads west", N76, (1, 0)), ("Crossroads south", X76, (0, -1)),
                        ("Minas Morgul west", N78, (1, 0)), ("Minas Morgul north", X78, (0, 1)), ("Gate south", N77, (0, -1)),
                        ("Bridge west", N74, (1, 0)), ("Bridge east", X74, (-1, 0)),
                        ("Valley west", N80, (1, 0)), ("Valley east", X80, (-1, 0)), ("Campsite west", N75, (1, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
W["Osgiliath arrival"] = [300 + SX - 200, VY + SY]; W["Vale entry"] = [E[79][0] + 100 + SX, E[79][1] + SY]
open(T + 'morgul.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "the Morgul Vale as the levels show it; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["stone"], "inset": 1, "walkable_only": 1, "passes": [
       {"kind": "grove", "why": "the levels' own tall blue-black crags standing in the gorges", "ids": [17, 21, 23, 24, 41, 96], "tones": ["stone"], "gap": [22, 56], "flat": 0.7, "seed": 91, "p": 0.5},
       {"kind": "grove", "why": "their small crags and spurs", "ids": [16, 38, 67, 98, 31], "tones": ["stone"], "gap": [16, 40], "seed": 92, "p": 0.5},
       {"kind": "grove", "why": "the dark earth and rubble patches the levels' stony ground shows", "ids": [34, 36, 37, 39], "tones": ["stone"], "gap": [20, 56], "seed": 93, "p": 0.45}]}}
open(T + 'morgul.forest.json', 'w').write(json.dumps(F, indent=1))
