# writes tools/region/gorgoroth.*.json (Phase 3 region 16: the Orc Road and the plain of Gorgoroth, plan row 10, 2026-12-12)
# run from the repo root: python3 tools/region/gorgoroth_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 65800, 13300                 # layout px of design (0, 0): the Gorgoroth levels' own place in the world layout (borders index 18)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the four levels of the Gorgoroth tile set (0x088EE738). Frodo and Sam's way across:
#   [Cirith Campsite 7] > Orc Road 42 > Plains 43 > Hills 41 > Campsite 40 > [Foot of Mount Doom 27]
# Four bands of rows (one VRAM zone each, the Plains with the Hills took 1132 A tiles with the ash and rock round them): the way runs east and down across an open plain of ash, the Ered Lithui (the levels' own black
# sky past their north edges) and the Ephel Duath round it.
BL = {42: ("Orc Road", (0, 0), (1920, 1248)), 43: ("Plains", (72, 51), (608, 800)),
      41: ("Hills", (109, 88), (2048, 544)), 40: ("Campsite", (191, 117), (480, 640))}
BAND = [[42], [43], [41], [40]]
LV = [40, 42, 43, 41]
pk = os.environ.get('RG_WORK', 'scratchpad/gorgoroth') + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {42: d(42, 81, 629), 43: d(43, 63, 30), 41: d(41, 39, 399), 40: d(40, 78, 462)}
X42, X43, X41, X40 = d(42, 1980, 640), d(43, 668, 668), d(41, 2108, 304), d(40, 540, 260)
N43, N41, N40, W42 = d(43, 76, -60), d(41, -60, 436), d(40, -60, 480), d(42, -60, 680)
AP = 260
ap = lambda q, dx, dy: (q[0] + dx * AP, q[1] + dy * AP)
roads = [
 dict(pts=[X42, (N43[0], X42[1]), N43], note="the Orc Road east out of its fort and down onto the Plains"),
 dict(pts=[X43, ap(X43, 1, 0), ap(N41, -1, 0), N41], note="from the Plains east and down to the Hills"),
 dict(pts=[X41, ap(X41, 1, 0), (ap(X41, 1, 0)[0], N40[1]), N40], note="down from the Hills south-east to the Campsite"),
]
PXs = bx(40) + 260   # (v340) the way south from the Campsite onto the plain towards Mount Doom
roads.append(dict(pts=[d(40, 260, 616), (PXs, 4900)], note="(v340) the Campsite's south way out to the region's edge: onto the plain of Gorgoroth"))
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
box = L([(-500, -400), (7100, -400), (7100, 4900), (-500, 4900)])
OPEN = {42: {'w': [(568, 968)], 'e': [(568, 936)]}, 43: {'n': [(8, 144)], 'e': [(544, 792)]},
        41: {'w': [(376, 496)], 'e': [(224, 384)]}, 40: {'w': [(400, 560)], 'e': [(184, 336)], 's': [(200, 320)]}}   # (v340) the Campsite's south side opens for the way onto the plain of Gorgoroth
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
mouths = []
voids = []
# a ridge of rock along each level's sides but its openings (the levels' cones, walls and black sky end at their edges:
# the ridges hide the cut and the ash plain runs on past them), as the Morgul gorges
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
        voids += [L(poly(wavy(a, b_, STRIP if sd != 'n' else 220, 0, 0.55, 1.25))) for a, b_ in cuts_ if b_ > a]
for k in LV:
    w_, h_ = BL[k][2]
    for sd, lst in OPEN.get(k, {}).items():
        for a, b_ in lst:
            q = {'w': (-56, a, 140, b_), 'e': (w_ - 140, a, w_ + 56, b_), 'n': (a, -56, b_, 140), 's': (a, h_ - 140, b_, h_ + 56)}[sd]
            mouths.append([bx(k) + q[0] + SX, by(k) + q[1] + SY, bx(k) + q[2] + SX, by(k) + q[3] + SY])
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
region = {
 "name": "Gorgoroth",
 "why": "the Orc Road and the plain of Gorgoroth as one region (Phase 3, 2026-12-12): the four levels of the Gorgoroth tile set in four row bands (one VRAM zone each) on an open plain of ash and pits, Frodo and Sam's way from Cirith Ungol towards Mount Doom.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 18, "origin_px": [OX, OY],
 "void_polys": voids, "why_void_polys": "rock ridges along the levels' sides but their openings (their cones, walls and black sky end at the edges)",
 "land_poly": box, "why_poly": "the ash plain round the four levels; the Ered Lithui and the Ephel Duath close it",
    "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 14,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "stone", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "stone": {"levels": LV, "top": 120, "stone": [108, 0.1], "lum": [100, 150], "one_palette": 1, "why": "the levels' own grey-brown ash (mid-light, few dark bits, no green, no water)"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "framefix": FF, "why_framefix": "the levels' frames (collision 2) across their openings",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings (the stony ground runs on to the edge, but the map's edge was blocked): plain ground spots there walk",
}
open(T + 'gorgoroth.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'cirith.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "why": "the Ered Lithui and the Ephel Duath round the plain of Gorgoroth"})
m['bite'] = {BL[k][0]: [2, 9] for k in LV}
m['block_void'] = [BL[k][0] for k in LV]; m['why_block_void'] = "the levels' black sky past their north edges takes the rock: the Ered Lithui"
CR = [[248, 0, 248], [16, 32, 32], [40, 56, 64], [56, 72, 80], [72, 88, 96], [80, 104, 128], [120, 136, 136], [136, 152, 152], [152, 176, 208], [208, 216, 232], [0, 0, 0], [24, 24, 32], [40, 48, 56], [72, 80, 80], [96, 104, 96], [0, 0, 0]]
m['recolour'] = {str(i): [min(248, int(sum(c) / 3 * f) // 8 * 8) for f in (1.11, 0.99, 0.90)] for i, c in enumerate(CR) if i not in (0, 10, 15)}
m['why_recolour'] = "the Cirith Ungol crags (the rock source, palette row 3) in the ash's warm grey: the same lightness, Gorgoroth's hue (the Plains' own mean colour 108, 97, 87)"
mouths.append([PXs - 130 + SX, by(40) + 560 + SY, PXs + 130 + SX, 4900 + SY + 60])   # (v340) the way south to the plain: no rock across it
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings: no rock closes them"
open(T + 'gorgoroth.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'cirith.build.json'))
b['name'] = 'Gorgoroth'
for s_ in b['steps']:
    s_['run'] = [[a.replace('cirith', 'gorgoroth').replace('R7.', 'R40.') for a in r] for r in s_['run']]
    if s_['id'] == 'props': s_['env']['LEVELS'] = ','.join(map(str, LV))
    s_['why'] = {"borders": "which region owns each 100 px square; Gorgoroth draws its own outline (land_poly)",
                "props": "the four levels' own pits, bones, banners and crags, each with its root shadow",
                "ground": "the four Gorgoroth levels in four bands of rows on a plain of ash",
                "mountains": "the Ered Lithui and the Ephel Duath round the plain",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own pits and crags on the plain",
                "pack": "the region file: four levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R40.webp)"}[s_['id']]
open(T + 'gorgoroth.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 40, "tileset_level": 40,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [43, 41, 40],
 "why_walked": "the levels walked into across the plain (the story doors go 42 -> 43 -> 41 -> 40): their doors go. The Orc Road is walked into from Cirith Ungol only (7 -> 42); the Campsite's door to the Foot of Mount Doom (40 -> 27) stays",
 "aliases": [{"slot": 42, "base": 40, "start": o(42, 81, 629) + [3], "first_zone": zone_of[42], "why": "the Cirith Campsite's Orc Road door (7 -> 42 entry 0)"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(len(BAND))], "margin": 8, "first_zone": zone_of[40], "interiors": {},
 "doors": [[W42[0] - 140 + SX, W42[1] - 150 + 100 * i + SY, 32, 100, 119, 6, "(v340) west along the Orc Road into the Morgai (slot 119, entry 6; Cirith Ungol lies beyond it)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)] + [[PXs - 160 + SX + 107 * i, min(HH * 32, 4900 + SY) - 40, 107 if i < 2 else 106, 32, 120, 5, "(v340) the Campsite's south way, south edge: onto the plain of Gorgoroth (slot 120, entry 5)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)],
 "arrivals": [[W42[0] + 200 + SX, W42[1] + SY, 4, 1, "(v340) in from the Morgai along the Orc Road, at its west end, facing east"],
              [PXs + SX, min(HH * 32, 4900 + SY) - 300, 5, 0, "(v340) in from the plain of Gorgoroth along the Campsite's south way, facing north"],
              o(40, 330, 230) + [3, 2, "(v323) back from the Foot of Mount Doom: in at the Campsite's east side, facing west (the Foot door's box stays clear)"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1E80000", "table_room": 32,
 "why_base": "the second half of the region window: Cirith Ungol (its neighbour up the Orc Road) is in the first",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Frodo's and Sam's chapter in Gorgoroth)",
 "rim_swappable": 1,
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones",
 "campfire_level": 40, "why_campfire_level": "the Campsite's fire is the region's fireside entry",
}
open(T + 'gorgoroth.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {}
for nm, q, (ux, uy) in [("Orc Road west", W42, (1, 0)), ("Orc Road east", X42, (-1, 0)), ("Plains north", N43, (0, 1)),
                        ("Plains east", X43, (-1, 0)), ("Hills west", N41, (1, 0)), ("Hills east", X41, (-1, 0)),
                        ("Campsite west", N40, (1, 0)), ("Campsite east", X40, (-1, 0)),
                        ("Morgai arrival", (W42[0] + 200, W42[1]), (0, 0)), ("plain arrival", (PXs, 4900 - 300), (0, 0)), ("Campsite entry", E[40], (0, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
open(T + 'gorgoroth.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "Gorgoroth as the levels show it; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=104) for r in roads],
     "groves": {"tones": ["stone"], "inset": 1, "walkable_only": 1, "passes": [
       {"kind": "grove", "why": "the levels' own ash pits and small cones, few and far apart on the open plain", "ids": [2, 3, 5, 15, 31, 43, 46, 56, 62, 80, 87, 88, 103, 104, 113, 114, 125, 132, 133, 147, 149, 153, 154, 158, 162], "tones": ["stone"], "gap": [120, 300], "seed": 41, "p": 0.45},
       {"kind": "grove", "why": "their rocks and rubble", "ids": [1, 10, 13, 16, 20, 25, 28, 30, 36, 44, 50, 51, 55, 61, 66, 70, 75, 81, 86, 89, 97, 99], "tones": ["stone"], "gap": [56, 160], "seed": 42, "p": 0.5},
       {"kind": "grove", "why": "a rare blue crystal, as the Orc Road and the Hills have", "ids": [37, 47, 69, 77, 78, 85, 156, 172], "tones": ["stone"], "gap": [300, 700], "seed": 43, "p": 0.4}]}}
open(T + 'gorgoroth.forest.json', 'w').write(json.dumps(F, indent=1))
