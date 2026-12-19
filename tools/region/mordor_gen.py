# writes tools/region/morgai.*.json and gplain.*.json (Phase 3 regions 31-32: Mordor's links, 2026-12-19)
# run from the repo root: python3 tools/region/mordor_gen.py morgai|gplain   (reads the last build's ground pkl for the
# trim offset; RG_WORK names the build's work folder). Build twice after a change of outline.
#
# morgai: the Morgai (RK VI 2): the trough between the Ephel Duath and the inner ridge of the Morgai that Frodo and Sam
#   crept along from the Tower of Cirith Ungol northwards, a dreary land of thorn and stunted things, dry gullies and
#   stony slopes. The way from the Cirith Campsite's east side (west edge, arrival 5) runs along the trough to the
#   Orc Road's west end in Gorgoroth (east edge, arrival 6). The Gorgoroth levels' own ash, rocks and pits; level slot
#   119 (the Wold's, shared with Lebennin: entries 5-6).
# gplain: the plain of Gorgoroth (RK VI 3): the open ash between the Gorgoroth Campsite and the Mountain, pitted and
#   strewn with slag. The way from the Campsite's south side (north edge, arrival 5) crosses the plain to the Foot of
#   Mount Doom's west way (east edge, arrival 6). The Mount Doom levels' own ash, pits, cones and slag; level slot 120
#   (the Eastfold's, shared with the southern foothills: entries 5-6).
import json, os, pickle, struct, sys
T = 'tools/region/'
which = sys.argv[1]
WORK = os.environ.get('RG_WORK', 'scratchpad/' + which)
pk = WORK + '/ground/region.pkl'
reg_ = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
OC = reg_['origin_cell'] if reg_ else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32
r = lambda x, y: [x + SX, y + SY]
if which == 'morgai':
    NAME, IDX, OX, OY, W_, H_, SLOT, FILE, BASE, LVL, TS, SRC = 'Morgai', 31, 57000, 5000, 7600, 3600, 119, 'R119m', '0x1D5D000', [40, 42, 43, 41], 40, 'gorgoroth'
    POLY = [(0, 1200), (700, 700), (2200, 550), (3800, 800), (5300, 600), (6800, 750), (W_, 1100), (W_, 2400), (6900, 2900),
            (5200, 3050), (3600, 2800), (2000, 3100), (700, 2850), (0, 2300)]
    A, B = (0, 1800), (W_, 1700)            # west (Cirith Ungol) and east (Gorgoroth) road ends
    ROAD = [A, (900, 1850), (2000, 1600), (3200, 1900), (4500, 2050), (5800, 1750), (6900, 1700), B]
    HILLS = [[(1700, 2350), (2500, 2250), (2700, 2700), (1900, 2800)], [(4000, 1000), (4800, 950), (4900, 1350), (4200, 1400)],
             [(5600, 2400), (6300, 2350), (6200, 2750), (5700, 2750)]]
    DOORS = [('w', A, 7, 4, "the trough's west end: up to the Cirith Campsite (its east way, entry 4)"),
             ('e', B, 40, 4, "the trough's east end: down to the Orc Road in Gorgoroth (its west end, entry 4)")]
    ARR = [('w', A, 5, 1, "in from Cirith Ungol at the trough's west end, facing east"),
           ('e', B, 6, 2, "in from Gorgoroth at the trough's east end, facing west")]
    POI = {"trough middle": (3800, 2000), "north slope": (3000, 1000), "south slope": (4800, 2700), "west hollow": (1000, 2300), "east hollow": (6600, 2200)}
    WHY = "the Morgai as one region (Phase 3, 2026-12-19): the trough between the Ephel Duath and the Morgai's inner ridge, from the Cirith Campsite to the Orc Road; grown from the Gorgoroth levels' own ash in level slot 119, which it shares with the Wold and Lebennin."
    GROVES = [
        {"kind": "grove", "why": "the levels' own rocks and rubble along the trough's slopes, thicker than on the plain (the Morgai's stony ground)", "ids": [1, 10, 13, 16, 20, 25, 28, 30, 36, 44, 50, 51, 55, 61, 66, 70, 75, 81, 86, 89, 97, 99], "tones": ["stone"], "gap": [30, 90], "seed": 311, "p": 0.6},
        {"kind": "grove", "why": "their ash pits and small cones, few", "ids": [2, 3, 5, 15, 31, 43, 46, 56, 62, 80, 87, 88, 103, 104, 113, 114, 125, 132, 133, 147, 149, 153, 154, 158, 162], "tones": ["stone"], "gap": [160, 360], "seed": 312, "p": 0.45},
        {"kind": "grove", "why": "a rare blue crystal", "ids": [37, 47, 69, 77, 78, 85, 156, 172], "tones": ["stone"], "gap": [400, 800], "seed": 313, "p": 0.4}]
else:
    NAME, IDX, OX, OY, W_, H_, SLOT, FILE, BASE, LVL, TS, SRC = 'Gorgoroth plain', 32, 65000, 18300, 7600, 3000, 120, 'R120g', '0x1CC5000', [26, 29, 27], 27, 'doom'
    POLY = [(500, 0), (1500, 0), (2600, 250), (4200, 300), (5800, 500), (7000, 800), (W_, 1300), (W_, 2700), (6600, H_),
            (4600, 2900), (2800, 2950), (1200, 2700), (300, 2000), (200, 800)]
    A, B = (1000, 0), (W_, 2000)            # north (Gorgoroth Campsite) and east (the Foot of Mount Doom) road ends
    ROAD = [A, (1100, 600), (1700, 1250), (2800, 1700), (4200, 1850), (5600, 2050), (6800, 2000), B]
    HILLS = [[(2600, 600), (3300, 550), (3400, 950), (2800, 1050)], [(4700, 2300), (5300, 2350), (5200, 2700), (4600, 2650)],
             [(800, 1700), (1200, 1650), (1300, 2100), (850, 2150)]]
    DOORS = [('n', A, 40, 5, "the way's north end: up to the Gorgoroth Campsite (its south way, entry 5)"),
             ('e', B, 26, 4, "the way's east end: on to the Foot of Mount Doom (its west way, entry 4)")]
    ARR = [('n', A, 5, 3, "in from the Gorgoroth Campsite at the way's north end, facing south"),
           ('e', B, 6, 2, "in from the Foot of Mount Doom at the way's east end, facing west")]
    POI = {"plain middle": (4000, 1500), "west plain": (900, 1200), "south plain": (3400, 2500), "north-east plain": (6000, 1100)}
    WHY = "the plain of Gorgoroth as one region (Phase 3, 2026-12-19): the open ash between the Gorgoroth Campsite and the Mountain; grown from the Mount Doom levels' own ash in level slot 120, which it shares with the Eastfold and the southern foothills."
    GROVES = [
        {"kind": "grove", "why": "the levels' own ash pits, few and far apart", "ids": [19, 28, 35, 46], "tones": ["stone"], "gap": [160, 360], "seed": 321, "p": 0.6},
        {"kind": "grove", "why": "the Slopes' small ash cones", "ids": [41, 43, 45], "tones": ["stone"], "gap": [220, 480], "seed": 322, "p": 0.55},
        {"kind": "grove", "why": "the levels' streaks of rubble and slag in the ash", "ids": [4, 9, 12, 14, 20, 26, 30, 33, 34, 39, 49, 52, 54, 61, 62, 66, 70, 75, 76, 78, 80], "tones": ["stone"], "gap": [40, 110], "seed": 323, "p": 0.7}]
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
WR = reg_['W'] * 32 if reg_ else W_ + 300
HR = reg_['H'] * 32 if reg_ else H_ + 300
HH = reg_['H'] if reg_ else 100
roads = [dict(pts=ROAD, w=64, wobble=10, note="the way through")]
src_region = json.load(open(T + SRC + '.region.json'))
region = {
 "name": NAME, "why": WHY,
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": IDX, "origin_px": [OX, OY],
 "land_poly": L(POLY), "why_poly": "the open ground between the ridges, open where the way goes out",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 300 + IDX,
 "blocks": [], "source_levels": LVL,
 "ground_walkable": 1, "tone_clean": 2,
 "void_polys": [L(h) for h in HILLS], "why_void_polys": "outcrops of rock in the ash",
 "tones": src_region['tones'],
}
open(T + which + '.region.json', 'w').write(json.dumps(region, indent=1))
m = json.load(open(T + SRC + '.mountains.json'))
for k in [k for k in m if k.startswith('why')]: m.pop(k, None)
for k in ('block_void', 'bite', 'bite_keeps_open', 'bite_blue', 'quiet_block_void', 'open_keeps_block_void'): m.pop(k, None)
PASS, DEEP = 280, 700
def pbox(side, q):
    x, y = q[0] + SX, q[1] + SY
    return {'w': [-40, y - PASS // 2, DEEP + SX, y + PASS // 2], 'e': [WR - DEEP, y - PASS // 2, WR + 40, y + PASS // 2],
            'n': [x - PASS // 2, -40, x + PASS // 2, DEEP + SY], 's': [x - PASS // 2, HR - DEEP, x + PASS // 2, HR + 40]}[side]
m.update({"open": [pbox(sd, q) for sd, q, *_ in DOORS], "no_lone_rock": 0, "rock_pockets": 6000, "min_piece": 400,
          "why": "the ridges round the way, the levels' own rock as their region has it", "why_open": "the ways out",
          "why_rock_pockets": "ground cut off by the outcrops turns to rock (no unreachable ground)"})
open(T + which + '.mountains.json', 'w').write(json.dumps(m, indent=1))
b = json.load(open(T + SRC + '.build.json'))
b['name'] = NAME
src_file = {'gorgoroth': 'R40.', 'doom': 'R26.'}[SRC]
for s in b['steps']:
    s['run'] = [[a.replace(SRC, which).replace(src_file, FILE + '.') for a in q] for q in s['run']]
    s['why'] = s['why'].replace(src_file, FILE + '.')
open(T + which + '.build.json', 'w').write(json.dumps(b, indent=1))
def boxes(side, q, level, entry, note):   # three touch boxes across the way at the edge
    x, y = q[0] + SX, q[1] + SY; out = []
    for i in range(3):
        nt = note if i == 0 else 'the same way, box %d of 3' % (i + 1); o_ = -160 + 107 * i; s_ = 107 if i < 2 else 106
        if side == 'w': out.append([16, y + o_, 32, s_, level, entry, nt])
        if side == 'e': out.append([WR - 48, y + o_, 32, s_, level, entry, nt])
        if side == 'n': out.append([x + o_, 16, s_, 32, level, entry, nt])
        if side == 's': out.append([x + o_, HR - 48, s_, 32, level, entry, nt])
    return out
def inside(side, q):
    x, y = q[0] + SX, q[1] + SY
    return {'w': [260, y], 'e': [WR - 260, y], 'n': [x, 260], 's': [x, HR - 260]}[side]
doors = sum((boxes(sd, q, lv, en, nt) for sd, q, lv, en, nt in DOORS), [])
arrivals = [inside(sd, q) + [en, fc, nt] for sd, q, en, fc, nt in ARR]
rom = open(os.environ.get('ROM', 'C:/Users/jorda/lotrmod-rom/orig.gba'), 'rb').read()
w15 = struct.unpack_from('<4I', rom, 0x69A58 + 0x4C * TS + 4 * 15)
pack = {
 "slot": SLOT, "tileset_level": TS,
 "shared": True, "file": FILE,
 "why_shared": "slot %d is shared (its Rohan region keeps arrivals 0-2, the Gondor one 3-4); the page picks this region by the hero's arrival entry (5 or 6)" % SLOT,
 "levels": [{"level": SLOT}],
 "why_levels": "the slot's empty groups and scripts are the base, the region's doors fill group 0",
 "walked": [], "aliases": [],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": doors, "arrivals": arrivals,
 "orc_bands": [], "walk_mask": 7,
 "entry_words": {"15": hex(w15[0]), "16": hex(w15[1]), "17": 0, "18": 0},
 "why_entry_words": "level %d's own palette (words 15-16); no back layer (as its region: the levels' sky layer is a 32 x 32 map over VRAM tile slots that hold the region's ground)" % TS,
 "base": BASE, "table_room": 32, "why_base": "tools/region/banks.py: clear of its two neighbours",
 "walk_shape": "blocked", "slot_order": "search", "split_far": 1, "rim_swappable": 1,
}
open(T + which + '.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {nt.split(' at ')[0].replace('in from ', '') + ' arrival': a[:2] for a, (sd, q, en, fc, nt) in zip(arrivals, ARR)}
W.update({k: r(*v) for k, v in POI.items()})
open(T + which + '.walk.json', 'w').write(json.dumps(W, indent=1))
F = {"why": "the levels' own rocks, pits and slag; nothing on the way or the arrivals",
     "keep_heights": 1, "deep": [],
     "keep_clear": [a[:2] + [160] for a in arrivals],
     "trails": [dict(pts=[r(x, y) for x, y in q['pts']], w=104) for q in roads],
     "groves": {"tones": ["stone"], "inset": 1, "walkable_only": 1, "passes": GROVES}}
open(T + which + '.forest.json', 'w').write(json.dumps(F, indent=1))
print(which, 'origin cell', OC, 'W', WR, 'H', HR, 'shift', SX, SY)
