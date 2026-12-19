# writes tools/region/doom.*.json (Phase 3 region 17: Mount Doom, plan row 10, 2026-12-12)
# run from the repo root: python3 tools/region/doom_gen.py   (reads the last build's ground pkl for the trim offset)
import json, math, os, pickle, random as _random
OX, OY = 73000, 9700                  # layout px of design (0, 0): east of Gorgoroth's box (its x ends at 72900), the Mount Doom levels' rows (borders index 19)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the three outdoor levels of the Mount Doom tile set (0x08890FE0). Frodo and Sam's way up:
#   [Gorgoroth Campsite 40] > Foot 27 > Slopes 29 > [Sammath Naur 28, story door] > Campsite 26 > [Tunnel 18, the Crack]
# The Campsite is only reached through the Sammath Naur (28 -> 26): it sits on a ledge high on the cone, walled off by rock
# from the Slopes below it, so the way into the mountain stays the story's. One band of rows per level (one VRAM zone each).
BL = {26: ("Campsite", (52, 4), (480, 480)), 29: ("Slopes", (3, 38), (1824, 864)), 27: ("Foot", (8, 83), (1024, 1248))}
BAND = [[26], [29], [27]]
LV = [26, 29, 27]
pk = os.environ.get('RG_WORK', 'scratchpad/doom') + '/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
E = {27: d(27, 39, 1095), 29: d(29, 601, 844), 26: d(26, 44, 103)}
N27, S29, W27 = d(27, 184, -60), d(29, 544, 924), d(27, -60, 1136)
roads = [
 dict(pts=[N27, (N27[0], (N27[1] + S29[1]) // 2), (S29[0], (N27[1] + S29[1]) // 2), S29], note="up from the Foot's top onto the Slopes"),
 dict(pts=[W27, (W27[0] - 400, W27[1])], note="the Foot's west way back across the ash to Gorgoroth"),
]
for r in roads: print(r['note'][:30], [tuple(map(int, q)) for q in r['pts']])
X1 = bx(29) + 1824 + 420; Y1 = by(27) + 1248 + 320
box = L([(-420, by(29) - 60), (X1, by(29) - 60), (X1, Y1), (-420, Y1)])
OPEN = {27: {'n': [(80, 288)], 'w': [(1056, 1216)]}, 29: {'s': [(328, 760)]}}
STRIP, POCKET, PAD = 160, 224, 40
GAP = 0     # (tried 112: ash between the edges and the ridges showed the terraces the edges cut; the rock bites into the edges instead)
voids, pockets, mouths = [], [], []
_rr = _random.Random(17)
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
 "name": "Mount Doom",
 "why": "Mount Doom as one region (Phase 3, 2026-12-12): the Foot, the Slopes and the Campsite of the Mount Doom tile set in three row bands (one VRAM zone each) on the ash of Gorgoroth round the cone, Frodo and Sam's last climb. The Campsite is walled off: it is reached through the Sammath Naur as in the story.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 19, "origin_px": [OX, OY],
 "void_polys": voids, "why_void_polys": "rock ridges along the levels' sides but their openings (their terraces, walls and black sky end at the edges)",
 "pad": [0, 8, 0, 0], "why_pad": "8 cells of rock above the Campsite's ledge (the top of the land): the view never runs off the map's top there",
 "land_poly": box, "why_poly": "the ash round the Foot and the Slopes; the Campsite's ledge has none (rock all round it)",
    "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 17,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "stone", "clean": "", "void_sky": 1, "unframe": 1} for k in LV],
 "source_levels": LV,
 "tones": {
  "stone": {"levels": LV, "top": 120, "stone": [108, 0.1], "lum": [100, 150], "one_palette": 1, "not_ids": [855, 895, 902, 803], "why_not_ids": "striped edge tiles (a ladder look in the open ash)", "why": "the levels' own grey-brown ash (mid-light, few dark bits, no green, no water)"},
 },
 "ground_walkable": 1, "tone_clean": 2,
 "framefix": FF, "why_framefix": "the levels' frames (collision 2) across their openings",
 "walkfix": WF, "why_walkfix": "the levels' own invisible walls across their openings",
}
open(T + 'doom.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'cirith.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "why": "the cone of Orodruin round the Foot, the Slopes and the Campsite's ledge"})
m['bite'] = {BL[k][0]: [2, 9] for k in LV}; m.pop('bite_blue', None); m['bite_keeps_open'] = 1; m['road_wobble'] = 16
m['why_bite'] = "the rock bites a wobbly 2-9 spots into the levels' edges, over the terraces, walls and cones the edges cut"
m['block_void'] = [BL[k][0] for k in LV]; m['why_block_void'] = "the Slopes' black sky past their north edge takes the rock: the cone above them"
CR = [[248, 0, 248], [16, 32, 32], [40, 56, 64], [56, 72, 80], [72, 88, 96], [80, 104, 128], [120, 136, 136], [136, 152, 152], [152, 176, 208], [208, 216, 232], [0, 0, 0], [24, 24, 32], [40, 48, 56], [72, 80, 80], [96, 104, 96], [0, 0, 0]]
HUE = (1.11, 0.99, 0.90)
m['recolour'] = {str(i): [min(248, int(sum(c) / 3 * f) // 8 * 8) for f in HUE] for i, c in enumerate(CR) if i not in (0, 10, 15)}
m['why_recolour'] = "the Cirith Ungol crags (the rock source, palette row 3) in the ash's warm grey, as Gorgoroth"
DOORM = [(29, 1640, 380, 1824, 720), (26, 300, 360, 480, 480)]   # the story doors' ways (Slopes east -> Sammath Naur, Campsite foot -> the Crack): no rock bites there
mouths += [[bx(k) + x0 + SX, by(k) + y0 + SY, bx(k) + x1 + SX, by(k) + y1 + SY] for k, x0, y0, x1, y1 in DOORM]
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings: no rock closes them"
open(T + 'doom.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'cirith.build.json'))
b['name'] = 'Mount Doom'
for s_ in b['steps']:
    s_['run'] = [[a.replace('cirith', 'doom').replace('R7.', 'R26.') for a in r] for r in s_['run']]
    if s_['id'] == 'props': s_['env']['LEVELS'] = ','.join(map(str, LV))
    s_['why'] = {"borders": "which region owns each 100 px square; Mount Doom draws its own outline (land_poly)",
                "props": "the three levels' own pits, bones, banners and crags, each with its root shadow",
                "ground": "the three Mount Doom levels in three bands of rows on the ash round the cone",
                "mountains": "the cone of Orodruin round them",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own pits and crags on the ash",
                "pack": "the region file: three levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R26.webp)"}[s_['id']]
open(T + 'doom.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [cy(27) + 22, HH]   # + a cut through the Foot (its own 1,019 A tiles fill a zone: rows 0-27 and 16-38 take 976 and 984)
ZN = len(cuts) - 1
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 26, "tileset_level": 26,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [29],
 "why_walked": "the Slopes are walked into from the Foot (the story door 27 -> 29 goes). The Sammath Naur doors (29 -> 28) and the Campsite's way down to the Crack (26 -> 18) stay",
 "aliases": [{"slot": 27, "base": 26, "start": o(27, 39, 1095) + [1], "first_zone": zone_of[27], "why": "the Gorgoroth Campsite's door to the Foot (40 -> 27 entry 0)"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(ZN)], "margin": 6, "why_margin": "6 rows (192 px) still covers the wide view (320 x 240, the hero 138 px from its top and 102 from its bottom); with 8 the Foot fits in no cut", "first_zone": zone_of[26], "interiors": {},
 "doors": [[W27[0] - 400 + 40 + SX, W27[1] - 150 + 100 * i + SY, 48, 100, 120, 6, "(v340) west across the ash onto the plain of Gorgoroth (slot 120, entry 6; the Gorgoroth Campsite lies beyond it)" if i == 0 else "the same way, box %d of 3" % (i + 1)] for i in range(3)],
 "arrivals": [[W27[0] - 200 + SX, W27[1] + SY, 4, 1, "(v340) in from the plain of Gorgoroth along the Foot's west way, facing east"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: Gorgoroth (its neighbour) is in the second",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Frodo's and Sam's chapter on Mount Doom)",
 "rim_swappable": 1,
 "entry_words": {"17": 0, "18": 0}, "why_entry_words": "no back layer: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground in other zones",
 "campfire_level": 26, "why_campfire_level": "the Campsite's fire is the region's fireside entry",
 "campfire_offsets": [[10, -34], [44, -20]], "why_campfire_offsets": "the fire stands at the foot of the ledge's lower wall: the heroes wake just above and right of it",
}
open(T + 'doom.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {}
for nm, q, (ux, uy) in [("Foot west", W27, (1, 0)), ("Foot top", N27, (0, 1)), ("Slopes foot", S29, (0, -1)),
                        ("West door way", (W27[0] - 360, W27[1]), (0, 0)), ("plain arrival", (W27[0] - 200, W27[1]), (0, 0)), ("Foot entry", E[27], (0, 0)), ("Slopes entry", E[29], (0, 0)),
                        ("Sammath Naur door", d(29, 1790, 696), (0, 0)), ("Campsite entry", E[26], (0, 0)), ("Crack door", d(26, 430, 448), (0, 0)),
                        ("Campsite fire", d(26, 238, 377), (0, 0))]:
    W[nm] = [q[0] + 100 * ux + SX, q[1] + 100 * uy + SY]
open(T + 'doom.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = list(E.values())
F = {"why": "Mount Doom as the levels show it; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=104) for r in roads],
     "groves": {"tones": ["stone"], "inset": 1, "walkable_only": 1, "passes": [
       {"kind": "grove", "why": "the levels' own ash pits, few and far apart", "ids": [19, 28, 35, 46], "tones": ["stone"], "gap": [200, 420], "seed": 51, "p": 0.6},
       {"kind": "grove", "why": "the Slopes' small ash cones", "ids": [41, 43, 45], "tones": ["stone"], "gap": [260, 520], "seed": 52, "p": 0.55},
       {"kind": "grove", "why": "the levels' streaks of rubble and slag in the ash", "ids": [4, 9, 12, 14, 20, 26, 30, 33, 34, 39, 49, 52, 54, 61, 62, 66, 70, 75, 76, 78, 80], "tones": ["stone"], "gap": [48, 120], "seed": 53, "p": 0.7}]}}
open(T + 'doom.forest.json', 'w').write(json.dumps(F, indent=1))
