# writes tools/region/blackgate.*.json (Phase 3 region 18: North Ithilien and the Black Road, plan row 10, 2026-12-12)
# run from the repo root: python3 tools/region/blackgate_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 49000, 1000                  # layout px of design (0, 0): the Black Gate levels' own place in the world layout, clear of every other region (borders index 20)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: two levels of the Black Gate tile set (0x08973EBC). The host's way north:
#   [Minas Tirith 63 / 92] > North 60 (Ithilien; [61 Waterfall, story door]) > Black Road 59 > [58 Black Gate, story door: one part per hero]
# The Black Gate itself stays its own story level (each hero has his own part of the battle there). Two bands of rows.
BL = {59: ("Black Road", (47, 0), (800, 2080)), 60: ("North", (0, 81), (1600, 896))}
BAND = [[59], [60]]
LV = [60, 59]
pk = os.environ.get('RG_WORK', 'scratchpad/blackgate') + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {60: d(60, 39, 358), 59: d(59, 317, 2061)}
S60, S59 = d(60, 1504, 956), d(59, 340, 2140)
YR = by(60) + 896 + 200
roads = [
 dict(pts=[S60, (S60[0], YR), (S59[0] + 40, YR), (S59[0], S59[1] + 160), S59], note="out of Ithilien's south-east, round its east side and north onto the Black Road"),
]
roads.append(dict(pts=[E[60], (-420, E[60][1])], note="(v339) the North's west way out to the region's edge: down to Osgiliath and South Ithilien"))
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
box = L([(-420, -60), (bx(59) + 800 + 420, -60), (bx(59) + 800 + 420, YR + 420), (-420, YR + 420)])
CUT = [L([(-460, -100), (bx(59) - 200, -100), (bx(59) - 200, by(60) - 240), (-460, by(60) - 240)]),
       L([(S59[0] + 300, by(59) + 2080 + 160), (bx(59) + 1300, by(59) + 2080 + 160), (bx(59) + 1300, YR + 600), (S59[0] + 300, YR + 600)]),
       L([(-460, YR + 240), (bx(59) + 1300, YR + 240), (bx(59) + 1300, YR + 600), (-460, YR + 600)])]   # no empty fields: the land keeps to the levels and the road
OPEN = {60: {'s': [(1416, 1592)], 'w': [(300, 420)]}, 59: {'s': [(232, 448)]}}   # (v339) the North's west side opens for the way to Osgiliath
STRIP, POCKET, PAD = 160, 224, 40
GAP = 0
voids, pockets, mouths = [], [], []
_rr = _random.Random(20)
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
        G_ = 0
        def poly(pts):
            pts = [(u, v + G_) for u, v in pts]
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
 "name": "Black Road",
 "why": "North Ithilien and the Black Road as one region (Phase 3, 2026-12-12): the North and the Black Road of the Black Gate tile set in two row bands (one VRAM zone each), the host's march from Ithilien north towards the Morannon. The Black Gate itself stays a story level.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 20, "origin_px": [OX, OY],
 "void_polys": voids + CUT, "why_void_polys": "rock ridges along the levels' sides but their openings (their cliffs, woods and road walls end at the edges)",
 "land_poly": box, "why_poly": "the grass round the two levels; the Ephel Duath close it",
 "pad": [0, 8, 0, 0], "why_pad": "rock above the Black Road's top (the Black Gate's story door): the view never runs off the map's top",
    "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 20,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "grass" if k == 60 else "olive", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "olive": {"levels": [59], "top": 200, "grass": 1, "gr": [2, 16], "lum": [85, 125], "max_tiles": 40, "why": "the Black Road's own olive ground (the barren land towards the Morannon): the region's main ground"},
  "grass": {"levels": [60], "top": 200, "grass": 1, "gr": [18, 60], "max_tiles": 40, "radius": 9, "why": "Ithilien's green grass, round the North only"},
  "track": {"levels": [60], "top": 400, "grass": 0, "earth": 1, "gr": [-12, 8], "with": "olive", "redraw": True,
            "paths": [dict(pts=L(r['pts']), w=64, wobble=12, note=r['note']) for r in roads], "why": "the North's own grey path, on along the road to the Black Road"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "framefix": FF, "why_framefix": "the levels' frames (collision 2) across their openings",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings",
}
open(T + 'blackgate.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'cirith.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "why": "the Ephel Duath round North Ithilien and the Black Road"})
m['bite'] = {BL[k][0]: [2, 9] for k in LV}; m.pop('bite_blue', None); m['bite_keeps_open'] = 1; m['road_wobble'] = 16
m['why_bite'] = "the rock bites a wobbly 2-9 spots into the levels' edges, over the cliffs, woods and walls the edges cut"
CR = [[248, 0, 248], [16, 32, 32], [40, 56, 64], [56, 72, 80], [72, 88, 96], [80, 104, 128], [120, 136, 136], [136, 152, 152], [152, 176, 208], [208, 216, 232], [0, 0, 0], [24, 24, 32], [40, 48, 56], [72, 80, 80], [96, 104, 96], [0, 0, 0]]
m['recolour'] = {str(i): [min(248, int(sum(c) / 3 * f) // 8 * 8) for f in (0.92, 0.9, 0.8)] for i, c in enumerate(CR) if i not in (0, 10, 15)}
m['why_recolour'] = "the Cirith Ungol crags (the rock source) in the levels' own dark cliff grey-brown, a little darker: the Ephel Duath"
m['block_void'] = [BL[k][0] for k in LV]; m['under_tone'] = ['olive']; m['under_dark'] = 0.3; m['border'] = 60
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings and the story doors' ways: no rock closes or bites them"
DOORM = [(60, 360, 0, 520, 140), (60, 0, 318, 100, 402), (59, 360, 0, 540, 140)]   # North's top (the Waterfall), its west entry (from Minas Tirith), the Black Road's top (the Black Gate)
mouths += [[bx(k) + x0 + SX, by(k) + y0 + SY, bx(k) + x1 + SX, by(k) + y1 + SY] for k, x0, y0, x1, y1 in DOORM]
mouths.append([SX - 460, E[60][1] - 130 + SY, SX + 160, E[60][1] + 130 + SY])   # (v339) the North's way west to the edge (Osgiliath): no rock across it
open(T + 'blackgate.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'cirith.build.json'))
b['name'] = 'Black Road'
for s_ in b['steps']:
    s_['run'] = [[a.replace('cirith', 'blackgate').replace('R7.', 'R60.') for a in r] for r in s_['run']]
    if s_['id'] == 'props': s_['env']['LEVELS'] = ','.join(map(str, LV))
    s_['why'] = {"borders": "which region owns each 100 px square; the Black Road draws its own outline (land_poly)",
                "props": "the two levels' own trees, bushes, tents and rocks, each with its root shadow",
                "ground": "the North and the Black Road in two bands of rows on grass",
                "mountains": "the Ephel Duath round them",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own trees and bushes on the grass",
                "pack": "the region file: two levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R60.webp)"}[s_['id']]
open(T + 'blackgate.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
ZN = len(cuts) - 1
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 60, "tileset_level": 60,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [59],
 "why_walked": "the Black Road is walked into from the North (the story door 60 -> 59 goes). The North's door up to the Waterfall (60 -> 61) and the Black Road's door to the Black Gate (59 -> 58) stay",
 "aliases": [],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(ZN)], "margin": 6, "why_margin": "as Mount Doom: 192 px covers the wide view",
 "first_zone": zone_of[60],
 "doors": [[SX - 420, E[60][1] - 160 + SY + 107 * i, 32, 107 if i < 2 else 106, 118, 7,
            "(v339) the North's way west, west edge: down to Osgiliath and South Ithilien (slot 118, entry 7)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)],
 "arrivals": [[SX - 420 + 260, E[60][1] + SY, 3, 1, "(v339) in from Osgiliath along the North's way west, at the west edge, facing east"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window (no region borders it by a door)",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (the host's march to the Morannon)",
 "rim_swappable": 1,
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones",
}
open(T + 'blackgate.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {}
for nm, q, (ux, uy) in [("North entry", E[60], (0, 0)), ("North south-east", S60, (0, -1)), ("Black Road foot", S59, (0, -1)),
                        ("Road bend", (S60[0], YR), (0, 0)), ("Black Road entry", E[59], (0, 0)),
                        ("Waterfall door", d(60, 432, 60), (0, 0)), ("Black Gate door", d(59, 444, 60), (0, 0)),
                        ("Osgiliath arrival", (-420 + 260, E[60][1]), (0, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
open(T + 'blackgate.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "Ithilien and the Black Road as the levels show them; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=104) for r in roads],
     "groves": {"tones": ["grass", "olive"], "inset": 1, "walkable_only": 1, "passes": [
       {"kind": "grove", "why": "Ithilien's own green trees and bushes round the North", "ids": [9, 11, 19, 38], "tones": ["grass"], "gap": [140, 320], "seed": 61, "p": 0.6},
       {"kind": "grove", "why": "the Black Road's own bare, twisted trees on the olive land", "ids": [52, 54, 60, 62, 66, 70, 74, 81, 83, 85, 87, 95, 102, 105, 107], "tones": ["olive"], "gap": [170, 380], "seed": 62, "p": 0.55},
       {"kind": "grove", "why": "its rock heaps, few", "ids": [55, 68, 108, 111], "tones": ["olive"], "gap": [320, 640], "seed": 63, "p": 0.45}]}}
open(T + 'blackgate.forest.json', 'w').write(json.dumps(F, indent=1))
