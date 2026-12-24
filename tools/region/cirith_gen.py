# writes tools/region/cirith.*.json (Phase 3 region 15: the Stairs and Pass of Cirith Ungol, plan row 9, 2026-12-12)
# run from the repo root: python3 tools/region/cirith_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 57600, 10500                 # layout px of design (0, 0): the Cirith Ungol levels' own place in the world layout (borders: index 17)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the seven outdoor levels of the Cirith Ungol tile set (0x0881BF60). Frodo and Sam's way up them:
#   Stairs 12 > Ledge 8 > Pass 10 > [Shelob's Lair 117] > Summit 13 > Ambush 6 > Parapet 9 > [Tower 5 > Top Room 4] >
#   Cirith Campsite 7 > [Orc Road 42]
# Each level alone fills most of a VRAM zone (770-920 A tiles), so each has its own band of rows: the way climbs north
# and east up the mountain wall in switchbacks, the Tower's Parapet at the top, its Campsite at its foot.
BL = {9: ("Parapet", (178, 0), (960, 896)), 7: ("Cirith Campsite", (129, 36), (960, 672)),
      6: ("Ambush", (127, 73), (1408, 640)), 13: ("Summit", (32, 105), (2400, 480)),
      10: ("Pass", (80, 138), (1344, 1248)), 8: ("Ledge", (40, 189), (640, 864)),
      12: ("Stairs", (0, 228), (640, 1440))}
BAND = [[9], [7], [6], [13], [10], [8], [12]]
LV = [7, 12, 8, 10, 13, 6, 9]
pk = os.environ.get('RG_WORK', 'scratchpad/cirith') + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {12: d(12, 190, 1422), 8: d(8, 27, 846), 10: d(10, 27, 1169), 13: d(13, 83, 437), 6: d(6, 37, 269), 9: d(9, 21, 717), 7: d(7, 867, 88)}
X12, X8, X10, X13, X6 = d(12, 700, 84), d(8, 700, 244), d(10, 1404, 48), d(13, 2460, 160), d(6, 1360, -60)
N8, N10, N13, N6, N9, N7 = d(8, -60, 812), d(10, -60, 1180), d(13, 216, 540), d(6, -60, 312), d(9, -60, 760), d(7, 184, 732)
AP = 260
ap = lambda q, dx, dy: (q[0] + dx * AP, q[1] + dy * AP)
gy = lambda a, b_: (by(a) + BL[a][2][1] + by(b_)) // 2      # the middle of the gap between band a (above) and b_
roads = [
 dict(pts=[X12, ap(X12, 1, 0), ap(N8, -1, 0), N8], w=56, wobble=10, note="the Stairs' head on up to the Ledge"),
 dict(pts=[X8, ap(X8, 1, 0), ap(N10, -1, 0), N10], w=56, wobble=10, note="the Ledge's east end up to the Pass"),
 dict(pts=[X10, (X10[0] + 360, X10[1]), (X10[0] + 360, gy(13, 10) + 64), (N13[0], gy(13, 10) + 64), N13], w=56, wobble=8,
      note="from the Pass back west along the cliff under the Summit (the Winding Stair) and up into it"),
 dict(pts=[X13, ap(X13, 1, 0), ap(N6, -1, 0), N6], w=56, wobble=10, note="the Summit's east end down to the Ambush"),
 dict(pts=[X6, (X6[0], gy(7, 6)), (X6[0], N9[1]), N9], w=56, wobble=8, note="the Ambush's stair on up to the Tower's gate"),
 dict(pts=[(X6[0], gy(7, 6)), (N7[0], gy(7, 6)), N7], w=56, wobble=8, note="a fork west to the Campsite under the Tower"),
]
MY = by(7) + 360   # (v340) the way east from the Campsite into the Morgai
roads.append(dict(pts=[d(7, 960, 360), (6900, MY)], w=56, wobble=10, note="(v340) the Campsite's east way out to the region's edge: into the Morgai"))
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
box = L([(-200, -200), (6900, -200), (6900, 8950), (-200, 8950)])
OPEN = {12: {'e': [(32, 136)], 's': [(8, 416)]}, 8: {'w': [(776, 848)], 'e': [(152, 336)]}, 10: {'w': [(1120, 1240)], 'e': [(8, 96)]},
        13: {'s': [(136, 296)], 'e': [(56, 264)]}, 6: {'w': [(248, 376)], 'n': [(1320, 1400)]}, 9: {'w': [(696, 824)]},
        7: {'s': [(80, 288)], 'w': [(536, 656)], 'e': [(300, 420)]}}   # (v340) the Campsite's east side opens for the way into the Morgai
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
FF = []
for k in LV:
    w_, h_ = BL[k][2]
    for sd, lst in OPEN.get(k, {}).items():
        for a, b_ in lst:
            r = {'w': (-16, a, 24, b_), 'e': (w_ - 24, a, w_ + 16, b_), 'n': (a, -16, b_, 24), 's': (a, h_ - 24, b_, h_ + 16)}[sd]
            FF.append([bx(k) + r[0] + SX, by(k) + r[1] + SY, bx(k) + r[2] + SX, by(k) + r[3] + SY])
VALE = [dict(pts=L(r['pts']), px=240) for r in roads]
VALE += [dict(pts=L([E[12], (E[12][0], 8950)]), px=200),                    # south, down to the Morgul Vale
         dict(pts=L([d(7, 0, 596), (bx(7) - 500, by(7) + 596)]), px=170)]    # west of the Campsite: the Orc Road's start
region = {
 "name": "Cirith Ungol",
 "why": "the Stairs and Pass of Cirith Ungol as one region (Phase 3, 2026-12-12): the seven outdoor levels of the Cirith Ungol tile set in seven row bands (one VRAM zone each), Frodo and Sam's climb from the Stairs over the pass to the Tower and its Campsite.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 17, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the stony land round the seven levels; mountains close it",
 "void_polys": voids, "why_void_polys": "the Ephel Duath go on past each level's sides, but for its openings",
 "land_polys": pockets, "why_land_polys": "a pocket of stony ground outside each opening of a level",
 "land_paths": VALE, "why_land_paths": "only gorges along the ways are land: the Mountains of Shadow stand between them",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 14,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "stone", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "stone": {"levels": [12, 8, 10, 13, 6], "top": 160, "stone": [120, 0.1, 1.01, 1.01], "lum": [100, 170], "one_palette": 1, "why": "the cliff levels' own blue-grey cobbles (mid-light, few dark bits; the cobbles are cyan-blue, so no colour test)"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "framefix": FF, "why_framefix": "the levels' frames (collision 2) across their openings: the cells there are drawn once, so walkfix can't tell them",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings (the stony ground runs on to the edge, but the map's edge was blocked): plain ground spots there walk",
}
open(T + 'cirith.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'whitemts.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
for k in ('terrace_rows', 'under_tone', 'recolour'): m.pop(k, None)
m.update({"region_levels": LV, "key": [7, 12], "under_tone": ["stone"],
          "why": "the Ephel Duath round the cliff ways"})
m['band_out'] = 900; m['why_band_out'] = 'the box corners lie more than 400 spots from the cliff ways: rock all the way out'
m['edge_wobble'] = 5; m['why_edge_wobble'] = "the gorges are narrow: a longer wobble ran rock tongues across them from the strips by the levels"
m['rock_under_max'] = 15; m['why_rock_under_max'] = "dithered water (half see-through over the game's water layer): rock under it showed the key colour"
m['bite'] = {BL[k][0]: [2, 9] for k in LV}; m['bite_blue'] = 1
m['why_bite'] = "the levels' own pools that the map's edge cut end in the rock with a wobbly shore"
m['block_void'] = [BL[k][0] for k in LV]; m['why_block_void'] = "the sky past the levels' edges takes the rock (the mountains go on behind them)"
ry = gy(13, 10) + 64
mouths.append([N13[0] + SX, ry - 56 + SY, X10[0] + 400 + SX, ry + 56 + SY])   # the Winding Stair's ledge under the Summit: the corner of the Summit's strips grew a rock spur across it
HH0 = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
mouths.append([E[12][0] + SX - 140, HH0 * 32 - 440, E[12][0] + SX + 140, HH0 * 32])   # the Stairs' foot runs out the map's bottom border (always rock) to the Morgul door
mouths.append([bx(7) + 900 + SX, MY - 130 + SY, 6900 + SX + 60, MY + 130 + SY])   # (v340) the way east to the Morgai: no rock across it
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings: no rock closes them"
open(T + 'cirith.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'whitemts.build.json'))
b['name'] = 'Cirith Ungol'
for s in b['steps']:
    s['run'] = [[a.replace('whitemts', 'cirith').replace('R123', 'R7') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; Cirith Ungol draws its own outline (land_poly)",
                "props": "the seven levels' own crags, webs, dead trees and stones, each with its root shadow",
                "ground": "the seven Cirith Ungol levels in seven bands of rows and the cliff ways between them",
                "mountains": "the Mountains of Shadow round the cliff ways",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own crags and dead trees along the ways",
                "pack": "the region file: seven levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R7.webp)"}[s['id']]
open(T + 'cirith.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 7, "tileset_level": 7,
 "levels": [{"level": k, "block": BL[k][0]} | ({"part": 2} if k == 6 else {}) for k in LV],
 "why_part": "the Ambush is Sam's level: his part (2) has the stair door up to the Parapet; part 1's only door is a drop inside the level",
 "walked": [8, 10, 13, 6, 9],
 "why_walked": "the levels walked into along the ways (the story doors go 12 -> 8 -> 10 -> [117 Shelob's Lair] -> 13 -> 6 -> 9 -> [5 Tower]): their doors go, with the Ledge's door into the Summit. The Stairs and the Campsite are walked into from outside only (75 -> 12, 4 -> 7). Shelob's Lair (10 -> 117, 13 -> 117), the Tower (9 -> 5) and the Orc Road (7 -> 42) stay story doors",
 "aliases": [{"slot": 12, "base": 7, "start": o(12, 150, 1400) + [0], "first_zone": zone_of[12], "why": "the Morgul Campsite's Stairs door (75 -> 12 entry 0)"},
             {"slot": 10, "base": 7, "start": o(10, 27, 1169) + [0], "first_zone": zone_of[10], "entries_from": [[10, 1]], "why": "Shelob's Lair's way out into the Pass (117 -> 10 entry 1)"},
             {"slot": 13, "base": 7, "start": o(13, 83, 437) + [1], "first_zone": zone_of[13], "entries_from": [[13, 2]], "why": "Shelob's Lair's way out onto the Summit (117 -> 13 entry 2)"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(len(BAND))], "margin": 8, "first_zone": zone_of[7], "interiors": {},
 "doors": [[E[12][0] + SX - 130 + 100 * i, HH * 32 - 72, 100, 32, 75, 3, "down the Stairs' foot to the Morgul Campsite (its east arrival, entry 3)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)] + [[6900 + SX - 40, MY - 160 + SY + 107 * i, 32, 107 if i < 2 else 106, 119, 5, "(v340) the Campsite's east way, east edge: into the Morgai (slot 119, entry 5)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)],
 "arrivals": [[6900 + SX - 300, MY + SY, 4, 2, "(v340) in from the Morgai along the Campsite's east way, at the east edge, facing west"], o(7, 110, 596) + [3, 1, "(v322) up the Orc Road from Gorgoroth: in at the Campsite's west side, facing east (the Orc Road door's box stays clear)"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: the Morgul Vale (its neighbour down the Stairs) is in the second",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Frodo's and Sam's chapter at Cirith Ungol)",
 "rim_swappable": 1,
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones (as the Morgul Campsite's)",
 "campfire_level": 7, "why_campfire_level": "the Campsite's fire is the region's fireside entry",
}
open(T + 'cirith.pack.json', 'w').write(json.dumps(pack, indent=1))
# walk points: each way's two ends, just inside the level openings they join (the levels' insides are the game's own:
# the Gate's terraces join by its own climbs, which this check doesn't follow)
W = {}
for nm, q, (ux, uy) in [("Stairs east", X12, (-1, 0)), ("Ledge west", N8, (1, 0)), ("Ledge east", X8, (-1, 0)),
                        ("Pass west", N10, (1, 0)), ("Pass east", X10, (-1, 0)), ("Summit south", N13, (0, -1)),
                        ("Summit east", X13, (-1, 0)), ("Ambush west", N6, (1, 0)), ("Ambush north", X6, (0, -1)),
                        ("Parapet west", N9, (1, 0)), ("Campsite south", N7, (0, -1)), ("Morgai arrival", (6900 - 300, MY), (0, 0)), ("Campsite entry", E[7], (0, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
open(T + 'cirith.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "Cirith Ungol as the levels show it; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["stone"], "inset": 1, "walkable_only": 1, "passes": []}}
open(T + 'cirith.forest.json', 'w').write(json.dumps(F, indent=1))
