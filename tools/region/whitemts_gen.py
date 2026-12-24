# writes tools/region/whitemts.*.json (Phase 3 region 13: the White Mountains, Ered Nimrais, 2026-12-12)
# run from the repo root: python3 tools/region/whitemts_gen.py   (reads the last build's ground pkl for the trim offset)
import json, os, pickle
OX, OY = 19000, 12500                 # layout px of design (0, 0): the border map's White Mountains, between Rohan and Gondor
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
# blocks: the eight levels of the White Mountains tile set (0x08AEF2BC, empty tile 694). Two heroes cross them:
#   Gandalf (from Edoras' Campsite 108): Hidden Trail 128 > Narrow Pass 126 > Approach 122 > Campsite 123 > Minas Tirith
#   Eowyn (from Dunharrow's Campsite 31): Foothills 125 > Storm 129 > [Ice Caves 48] > Edge 124 > SE Mts. Edge 127 > 123
# Every level is entered on its west side and left on its east side, so the region climbs west to east, with the two
# routes meeting at the Campsite in the south-east corner (its doors go on to the Pelennor, Minas Tirith and Pelargir).
# Five bands of rows (one VRAM zone each, 17 cells apart): only these pairs share a zone's tiles.
BL = {128: ("Hidden Trail", (0, 0), (1152, 1280)), 126: ("Narrow Pass", (45, 0), (2560, 512)),
      125: ("Foothills", (0, 57), (800, 1056)), 122: ("Approach", (137, 57), (1920, 704)),
      129: ("Storm", (36, 107), (800, 800)), 124: ("Edge", (80, 107), (1152, 1088)),
      127: ("SE Mountains Edge", (120, 158), (704, 1152)),
      123: ("Campsite", (176, 211), (480, 416))}
BAND = [[128, 126], [125, 122], [129, 124], [127], [123]]
LV = [123, 128, 126, 122, 125, 129, 124, 127]
pk = 'scratchpad/wm/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
d = lambda k, x, y: (bx(k) + x, by(k) + y)
# the levels' own entries (entry 0 unless said) and where their walks leave the map (design px)
E = {k: d(k, *p) for k, p in {128: (48, 1133), 126: (18, 142), 122: (19, 143), 123: (12, 209), 125: (59, 910),
                               129: (12, 177), 124: (44, 259), 127: (35, 182)}.items()}
X128, X126, X122 = d(128, 1210, 121), d(126, 2620, 167), d(122, 1980, 615)
X125, X124, X127 = d(125, 850, 145), d(124, 1200, 711), d(127, 760, 1020)
N126, N122, N123, N129, N127 = d(126, -60, 142), d(122, -60, 143), d(123, -60, 209), d(129, -60, 177), d(127, -60, 182)
roads = [
 dict(pts=[X128, (X128[0] + 90, X128[1] + 10), N126], w=56, wobble=10, note="Gandalf: the Hidden Trail's east end on to the Narrow Pass"),
 dict(pts=[X126, (X126[0] + 160, X126[1] + 140), (X126[0] + 260, 900), (N122[0] - 120, 1500), (N122[0] - 140, N122[1]), N122], w=56, wobble=12,
      note="Gandalf: down from the Narrow Pass to the Approach"),
 dict(pts=[X122, (X122[0] + 140, X122[1] + 180), (X122[0] + 180, 3400), (X122[0] + 60, 5200), (N123[0] - 200, N123[1] - 500), (N123[0] - 160, N123[1]), N123], w=56, wobble=12,
      note="Gandalf: the long way south from the Approach down to the Campsite"),
 dict(pts=[X125, (X125[0] + 140, X125[1] + 100), (X125[0] + 260, 2700), (N129[0] - 160, 3300), (N129[0] - 140, N129[1]), N129], w=56, wobble=12,
      note="Eowyn: the Foothills' east end down to the Storm"),
 dict(pts=[X124, (X124[0] + 120, X124[1] + 140), (X124[0] + 140, 4800), (N127[0] - 140, N127[1] - 150), N127], w=56, wobble=12,
      note="Eowyn: from the Edge down to the South-East Mountains' Edge"),
 dict(pts=[X127, (X127[0] + 160, X127[1] + 120), (N123[0] - 500, N123[1] - 160), (N123[0] - 160, N123[1])], w=56, wobble=12,
      note="Eowyn: from the South-East Mountains' Edge on to the Campsite"),
]
# (v319) the Edge's west way (its entry 0, where the game's Foothills door leads): off the Storm road, so Eowyn's way can be
# walked round the Ice Caves too
roads.append(dict(pts=[(N129[0] - 150, 3150), (1600, 3080), (2256, 3110), (2256, 3300), (2256, E[124][1] - 20), d(124, -60, 259)], w=56, wobble=12,
                  note="the Edge's west way: from the Storm road east to the Edge"))
# (v319) the road east out of the mountains: from the Campsite's east side to the Pelennor's Edge (its west road end).
# It leaves along the top of that opening (level y 200, on the grass): the Campsite's own story exits (to Pelargir 2, the
# Edge 93, Minas Tirith 92) stand lower in it (touch box level px 477-507, 269-359), and a road at their height would throw
# anyone walking in from the Pelennor straight back out by the story door.
ER = (6700, by(123) + 200)            # the east road's end (design px): its door 160 px in, its arrival 360 px in
ER_PTS = [d(123, 440, 200), d(123, 480, 200), (6300, by(123) + 196), ER]
roads.append(dict(pts=ER_PTS, w=64, wobble=8, note="(v319) the road east, down out of the mountains to the Pelennor's Edge, above the Campsite's story door"))
box = L([(-200, -200), (6700, -200), (6700, 7400), (-200, 7400)])
# the land: valleys along the ways and round the levels (layout px, px either side); everything else is mountain
def ring(k, m):
    x0, y0 = bx(k) - m, by(k) - m; x1, y1 = bx(k) + BL[k][2][0] + m, by(k) + BL[k][2][1] + m
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
VALE = [dict(pts=L(r['pts']), px=300) for r in roads]
# each level's walkable openings on its four sides (level px, from its collision: runs of walkable 8 px spots on the edge
# row or column, gaps of 48 px or less joined). The levels are valleys between ridges that run off their sides: past a
# side the mountains go on (void strips, so no ridge ends cut straight against snow), and only the openings lead out,
# each into a pocket of snow (land) that the ways reach.
OPEN = {122: {'w': [(96, 208), (336, 688)], 'e': [(224, 320), (544, 656)]}, 123: {'s': [(232, 280)], 'w': [(128, 376)], 'e': [(192, 400)]},
        124: {'w': [(208, 352), (488, 536)], 'e': [(512, 936)]}, 125: {'s': [(8, 712)], 'w': [(520, 544), (824, 1048)], 'e': [(104, 192)]},
        126: {'w': [(104, 240)], 'e': [(120, 216)]}, 127: {'w': [(48, 328), (416, 536), (592, 688), (784, 1008)], 'e': [(672, 832), (928, 1136)]},
        128: {'s': [(8, 448)], 'w': [(216, 248), (600, 704), (1072, 1272)], 'e': [(80, 160)]}, 129: {'w': [(112, 272), (520, 664)]}}
STRIP, POCKET, PAD = 160, 224, 40
voids, pockets, mouths = [], [], []
import math, random as _random
_rr = _random.Random(13)
def wavy(a, b_, dep, wid, lo, hi, step=48):
    """(along, out) points of a strip or pocket: its sides straight from the level's edge, its far edge wavy (depth
    lo..hi of dep, two sines with random phases), so no ruler line shows where the rock meets the snow"""
    n = max(2, int((b_ - a + 2 * wid) / step)); p1, p2 = _rr.uniform(0, 6.3), _rr.uniform(0, 6.3)
    far = [(a - wid + (b_ - a + 2 * wid) * i / n, dep * (lo + (hi - lo) * (0.5 + 0.3 * math.sin(i * 0.9 + p1) + 0.2 * math.sin(i * 2.3 + p2))))
           for i in range(n + 1)]
    if not wid: return [(a, 0)] + far + [(b_, 0)]
    # a pocket's sides flare out from the opening, wobbling, so they read as the rock giving way, not a cut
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
        for a, b_ in ops:                     # the mouth of each opening keeps no rock (the rock's ragged edge would close it)
            q = poly([(a + 8, -56), (b_ - 8, -56), (b_ - 8, 140), (a + 8, 140)]); xs_ = [u for u, v in q]; ys_ = [v for u, v in q]   # 56 px into the level: the wavy sides never wall it off
            mouths.append([min(xs_) + SX, min(ys_) + SY, max(xs_) + SX, max(ys_) + SY])
VALE += [dict(pts=L([(-200, E[128][1] - 40), E[128]]), px=260),            # west, towards Edoras (Gandalf's way in)
         dict(pts=L([(-200, E[125][1] + 20), E[125]]), px=260),            # west, towards Dunharrow (Eowyn's way in)
         dict(pts=L([d(123, 480, 210), (6440, by(123) + 170), (6560, by(123) + 250), ER]), px=170),  # east, towards the Pelennor (a winding gap, not a band)
         dict(pts=L([(560, 1500), (900, 1560)]), px=420),                  # a snowfield under the Hidden Trail's green foot
         dict(pts=L([(X122[0] + 200, 4300)]), px=640),                     # a high bowl halfway down the Approach's long way
         dict(pts=L([(2900, 2300), (3500, 2500)]), px=520)]                # a snowfield between the Narrow Pass and the Storm roads
# the Narrow Pass's black abyss under its cliff (tile 293): past a ragged band 72-136 px deep it is void, so the mountains
# rise beyond the chasm instead of a black box with ruler edges; the Edge's top peak has the same black over it
# meadows (layout px) where the levels' own green reaches their edge: the Hidden Trail's and the Foothills' feet and west ways (from their own grass rows down), and the
# Campsite's field (the mountains' south-east foot, towards Lossarnach)
_m = [[(-200, 1066), (24, 1070), (24, 1170), (520, 1170), (600, 1330), (480, 1520), (60, 1560), (-200, 1500)],
      [(-200, 2664), (24, 2668), (24, 2790), (760, 2800), (840, 2960), (700, 3110), (100, 3140), (-200, 3080)],
      [(bx(123) - 620, by(123) + 140), (bx(123), by(123) + 110), (bx(123) + 480, by(123) + 190), (bx(123) + 860, by(123) + 200),
       (bx(123) + 900, by(123) + 300), (bx(123) + 480, by(123) + 300), (bx(123), by(123) + 290), (bx(123) - 560, by(123) + 300)]]
def jag(pts, step=40, amp=36):        # ragged meadow edges: each side cut every 40 px and pushed in or out up to 36 px
    rr, out = _random.Random(7), []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) // step)); nx, ny = y1 - y0, x0 - x1; ln = math.hypot(nx, ny) or 1
        for i in range(n):
            t, w = i / n, (rr.uniform(-amp, amp) if i else 0)
            out.append((int(x0 + (x1 - x0) * t + nx / ln * w), int(y0 + (y1 - y0) * t + ny / ln * w)))
    return out
L_MEADOW = [L(jag(p)) for p in _m]
VOIDIDS = {126: {"void_ids": [[[293], 96, None]]}, 124: {"void_ids": [[[293], 0, [0, 0, 144, 12]]]}, 123: {"void_ids": [[[293], 0, [0, 0, 60, 14]]]},
           129: {"void_ids": [[{"warm": 12, "frac": 0.12}, 0, [0, 0, 70, 40]]]}}   # the Storm's painted dusk sky and far peaks
region = {
 "name": "White Mountains",
 "why": "the White Mountains as one region (Phase 3, 2026-12-12): the eight levels of the White Mountains tile set in five row bands (one VRAM zone each), Gandalf's and Eowyn's ways east to the Campsite.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 9, "origin_px": [OX, OY],
 "land_poly": box, "why_poly": "the snow land round the eight levels; mountains close it",
 "void_polys": voids, "why_void_polys": "the mountains go on past each level's sides, but for its openings",
 "land_polys": pockets, "why_land_polys": "a pocket of snow outside each opening of a level",
 "land_paths": VALE, "why_land_paths": "only valleys along the ways and round the levels are land: the White Mountains' peaks stand between them",
 "land_to_edge": 3, "blend": 3, "pool": 40, "seed": 13,
 "blocks": [{"name": BL[k][0], "level": k, "cell": list(BL[k][1]), "tone": "snow", "clean": "", "void_sky": 1, "unframe": 1, **VOIDIDS.get(k, {})} for k in LV],
 "source_levels": LV,
 "tones": {
  "snow": {"levels": LV, "top": 200, "snow": 175, "lum": [214, 240], "why": "the levels' own snow (cells brighter than 175 all over)"},
  "grass": {"levels": [123, 128, 125], "top": 60, "grass": 1, "gr": [-6, 6], "lum": [100, 150], "with": "snow", "wob": 0.6, "inside": L_MEADOW,
            "why": "the green the Campsite, the Hidden Trail and the Foothills show at their feet runs on past their sides: meadows below the snow"},
 },
 "fringe": "tone", "why_fringe": "the meadows end in the levels' own snow-over-grass edge pieces (grass by its colour: olive, not green)",
 "ground_walkable": 1, "tone_clean": 2,
}
open(T + 'whitemts.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'edoras.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
m.update({"region_levels": LV, "key": [7, 12], "block_void": 0, "under_tone": ["snow"],
          "why": "the White Mountains round the snowfields; key colour palette 7 index 12 (56,120,120): no tile of the eight levels shows it"})
for k in ('open', 'open_wobble', 'river_water', 'water_tone'): m.pop(k, None)
m['block_void'] = [BL[k][0] for k in (126, 124, 125, 123, 129)]; m['why_block_void'] = "the sky past these levels' top edges takes the rock (the peaks go on behind them)"
m['terrace_rows'] = [11, 5, 14]; m['why_terrace_rows'] = "past the first ring by the snowfields, the snow ledges run across the slope every 88 px, wavy, like the levels' own stacked ridges"
m['shade'] = [8, 40, 0.2]; m['why_shade'] = "farther rock only a little darker: the levels' cliffs are mid grey"
m['rock_under'] = 1; m['why_rock_under'] = "the levels' snow lips against their sky have see-through pixels: the rock runs on under them"
m['block_gap'] = 0; m['why_block_gap'] = "the rock runs right up to the levels' sides (their ridges go on into it)"
# the levels' own rock (palette 3, 1-9: greenish greys) for the source ridges' slate ramp; 11-14 its shadow ramp, darker
m['recolour'] = {"1": [32, 32, 24], "2": [48, 48, 40], "3": [64, 64, 56], "4": [80, 80, 72], "5": [96, 98, 90], "6": [100, 108, 100],
                 "7": [116, 124, 116], "8": [136, 144, 136], "9": [156, 164, 164], "10": [12, 12, 10], "11": [28, 28, 22],
                 "12": [44, 44, 36], "13": [72, 72, 64], "14": [94, 98, 90], "15": [12, 12, 10]}
m['why_recolour'] = "the White Mountains levels' own cliff rock (their palette 3, dark to light, one step lighter: the source spires are denser and darker than the levels' cliffs) for the source ridges' slate"
m['open'] = mouths; m['why_open'] = "the mouths of the levels' openings: no rock closes them"
m['open_wobble'] = 5; m['why_open_wobble'] = "the mouths' sides wavy (about 5 spots; more opens holes in a mouth's middle, whose half-width is only ~12 spots), so no straight rock line runs along a pocket"
m['open_land_only'] = 1; m['why_open_land_only'] = "the mouths keep rock off the snow only; void inside them is rock (no backdrop)"
m['open_keeps_block_void'] = 1; m['why_open_keeps_block_void'] = "the mouths reach 56 px into the levels; the levels' sky spots there still take rock"
m['no_lone_rock'] = 1; m['fill_holes'] = 300; m['why_fill_holes'] = "pits of snow the wavy mouths leave inside the rock are rock too"
m['edge_wobble'] = 10; m['why_edge_wobble'] = "the rock's ragged edge eats up to ~12 spots of snow, so the void strips' straight ends and the 100 px land outline do not read as ruler lines; the mouths (open rects) keep the ways open"
m['quiet_block_void'] = 1; m['why_quiet_block_void'] = "the levels' own see-through spots seed no rock on the snow past their edges"
open(T + 'whitemts.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'anduin.build.json'))
b['name'] = 'White Mountains'
for s in b['steps']:
    s['run'] = [[a.replace('anduin', 'whitemts').replace('R2', 'R123') for a in r] for r in s['run']]
    if s['id'] == 'props': s['env']['LEVELS'] = ','.join(map(str, LV))
    s['why'] = {"borders": "which region owns each 100 px square; the White Mountains draw their own outline (land_poly)",
                "props": "the eight levels' own firs, rocks and snow pieces, each with its root shadow",
                "ground": "the eight mountain levels in five bands of rows and the snowfields between them",
                "mountains": "the peaks round the snowfields",
                "zonefit": "tile sets fitted into VRAM: one zone per band",
                "forest": "the levels' own snowy firs along the ways",
                "pack": "the region file: eight levels' objects and scripts in one",
                "picture": "the 3D World picture (maps/x/R123.webp)"}[s['id']]
open(T + 'whitemts.build.json', 'w').write(json.dumps(b, indent=1))

HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
cy = lambda k: BL[k][1][1] - OC[1]; ch = lambda k: BL[k][2][1] // 32
bt = [min(cy(k) for k in g) for g in BAND]; bb = [max(cy(k) + ch(k) for k in g) for g in BAND]
cuts = [0] + [(bb[i] + bt[i + 1]) // 2 for i in range(len(BAND) - 1)] + [HH]
zone_of = {k: i for i, g in enumerate(BAND) for k in g}
pack = {
 "slot": 123, "tileset_level": 123,
 "levels": [{"level": k, "block": BL[k][0]} for k in LV],
 "walked": [126, 122, 123, 129, 124, 127],
 "move_doors": {"123": [256, 404, 24, 12]},
 "why_move_doors": "the Campsite's story exits (Pelargir 2, the Edge 93, Minas Tirith 92; one per story step, stacked) filled its whole east opening (touch box about 60 x 180 px), where the road from the Pelennor now comes in: they move to the notch in its south edge (level px 232-280), the way down the mountains' south foot",
 "why_walked": "every level but the two the heroes start in is walked into along the ways (the story doors between the levels go: 128 -> 126 -> 122 -> 123, 125 -> 129 or 124, 124 -> 127 -> 123); the Ice Caves door (129 -> 48) and the doors out of the region stay as in the game",
 "aliases": [{"slot": 128, "base": 123, "start": o(128, 48, 1133) + [1], "first_zone": zone_of[128], "why": "Edoras' Campsite door into the Hidden Trail (Gandalf)"},
             {"slot": 125, "base": 123, "start": o(125, 59, 910) + [1], "first_zone": zone_of[125], "why": "Dunharrow's door into the Foothills (Eowyn)"},
             {"slot": 124, "base": 123, "start": o(124, 542, 148) + [3], "first_zone": zone_of[124], "why": "the Ice Caves' door out into the Edge (Eowyn)"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[cuts[i], cuts[i + 1]] for i in range(len(BAND))], "margin": 8, "first_zone": zone_of[123], "interiors": {},
 "doors": [[ER[0] - 160 + SX, ER[1] - 150 + 100 * i + SY, 32, 100, 120, 4,
            "(v338) the east road: down into the southern foothills (slot 120's entry 4; the Pelennor's Edge west road end, entry 7, before v338)" if i == 0 else f"the same road, box {i + 1} of 3"] for i in range(3)],
 "arrivals": [[ER[0] - 360 + SX, ER[1] + SY, 3, 2, "(v319) up from the Pelennor along the east road, facing west"]],
 "orc_bands": [], "walk_mask": 7,
 "base": "0x1C80000", "table_room": 32,
 "why_base": "the first half of the region window: its neighbours Dunharrow and the Pelennor Fields are in the second half",
 "max_a": 1020, "walk_shape": "blocked", "slot_order": "search", "forest_max_a": 1010, "split_far": 1,
 "scripts": True,
 "why_scripts": "every level keeps its groups, scripts and paths (Gandalf's and Eowyn's chapters in the mountains)",
 "rim_swappable": 1,
 "campfire_level": 123, "why_campfire_level": "the Campsite's fire is the region's fireside entry",
}
open(T + 'whitemts.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {BL[k][0]: [E[k][0] + 40 + SX, E[k][1] + SY] for k in LV}   # 40 px in from the entry at the level's west edge
W['road east'] = [ER[0] - 360 + SX, ER[1] + SY]
open(T + 'whitemts.walk.json', 'w').write(json.dumps(W, indent=1))
print('origin cell', OC, 'H', HH, 'zones', pack['zones'])
keep = [E[k] for k in LV] + [(ER[0] - 360, ER[1])]
# props from the levels' own sheet (scratchpad/wm/props/sheet.png, 2026-12-12)
FIR_G = [50, 112, 113, 88, 177]              # firs (on grass where the piece has its ground; 50 is the Hidden Trail's own)
FIR_S = [88, 177, 178]                       # firs on snow
SNOWTREE = [171]                             # the big snow-laden tree (86 carries a bush and grass from its neighbours)
SPIRE = [92, 93, 99, 119, 123, 139, 126, 142]   # rock spires with snow
ROCK = [101, 103]                            # snow-capped boulders
F = {"why": "the mountains as the levels show them; nothing on the ways or the entries",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[x + SX, y + SY, 120] for x, y in keep],
     "trails": [dict(pts=[[x + SX, y + SY] for x, y in r['pts']], w=r['w'] + 48) for r in roads],
     "groves": {"tones": ["snow", "grass"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "a fringe of the levels' firs along the meadows' top, where the Hidden Trail's and the Foothills' own tree lines end at their bottom edge",
         "ids": FIR_G, "tones": ["grass"], "gap": [6, 10], "flat": 0.6, "seed": 81,
         "area": [SX - 200, by(128) + 1280 - 40 + SY, bx(128) + 620 + SX, by(128) + 1280 + 150 + SY]},
        {"kind": "grove", "why": "the same below the Foothills", "ids": FIR_G, "tones": ["grass"], "gap": [6, 10], "flat": 0.6, "seed": 82,
         "area": [SX - 200, by(125) + 1056 - 40 + SY, bx(125) + 860 + SX, by(125) + 1056 + 150 + SY]},
        {"kind": "grove", "why": "a few firs out on the meadows", "ids": FIR_G, "tones": ["grass"], "gap": [14, 30], "seed": 83},
        {"kind": "grove", "why": "the levels' snow-laden trees, alone or in twos on the snowfields", "ids": SNOWTREE, "tones": ["snow"], "gap": [24, 60], "flat": 0.7, "seed": 84, "p": 0.5},
        {"kind": "grove", "why": "small stands of the levels' firs on the snow", "ids": FIR_S, "tones": ["snow"], "gap": [14, 44], "flat": 0.7, "seed": 85, "p": 0.5},
        {"kind": "grove", "why": "the levels' rock spires standing out of the snow", "ids": SPIRE, "tones": ["snow"], "gap": [18, 48], "seed": 86, "p": 0.5},
        {"kind": "grove", "why": "the levels' snow-capped boulders, few", "ids": ROCK, "tones": ["snow"], "gap": [16, 40], "seed": 87, "p": 0.5}]}}
open(T + 'whitemts.forest.json', 'w').write(json.dumps(F, indent=1))
json.dump(roads, open(T + 'whitemts.roads.json', 'w'), indent=1) if os.environ.get('ROADS_DUMP') else None
