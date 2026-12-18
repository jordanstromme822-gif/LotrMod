# writes tools/region/anorien.*.json (Phase 3 region: Anorien and the beacons, 2026-12-07)
import json, os, pickle
OX, OY = 39800, 11400                 # layout px of design (0, 0)
T = 'tools/region/'
L = lambda pts: [[x + OX, y + OY] for x, y in pts]
BL = {90: ("West", (32, 4)), 91: ("East", (72, 4))}          # cells; each 25 x 30 cells (800 x 960)
pk = 'scratchpad/abuild2/ground/region.pkl'
OC = pickle.load(open(pk, 'rb'))['origin_cell'] if os.path.exists(pk) else [0, 0]
SX, SY = -OC[0] * 32, -OC[1] * 32          # region px = design px + (SX, SY)
bx = lambda k: BL[k][1][0] * 32; by = lambda k: BL[k][1][1] * 32
poly = [(-200, 1060), (300, 1020), (700, 1080), (1000, 1110), (1040, 1000), (1824, 1000), (1880, 1090), (2120, 1040),
        (2280, 1100), (2304, 1000), (3104, 1000), (3150, 1100), (3500, 1060), (3900, 1000), (4500, 1040), (4500, 1400),
        (4600, 2000), (4500, 2700), (3800, 2780), (3000, 2700), (2300, 2800), (1500, 2720), (800, 2800), (100, 2700),
        (-200, 2650), (-300, 2000), (-200, 1400)]
road = [(-250, 1820), (400, 1800), (1000, 1760), (1500, 1720), (2000, 1740), (2600, 1720), (3200, 1700), (3800, 1740), (4550, 1760)]
spurs = [[(bx(90) + 440, 1150), (bx(90) + 460, 1400), (bx(90) + 520, 1740)],
         [(bx(91) + 420, 1150), (bx(91) + 400, 1400), (bx(91) + 360, 1710)]]
LV = [90, 91]
straw = {"levels": LV, "top": 20, "grass": 1, "specks": {"warm_lo": 15, "lum_hi": 185, "n": 2}}
region = {
 "name": "Anorien",
 "why": "Anorien as one region (Phase 3, 2026-12-07): the Great West Road across the plain of Anorien under the northern spurs of the White Mountains, and two of the beacon hills (the game's West and East Beacon, Gandalf's fourth chapter) on those spurs. Both levels share one tile set and are mirror images, so they stand side by side in one band of rows; the road runs west towards Rohan and east towards the Pelennor.",
 "own": "{borders}/own.npy", "grid": [100, -2500, -2500], "index": 13, "origin_px": [OX, OY],
 "land_poly": L(poly),
 "why_poly": "the plain below the beacon hills (region px + origin); the White Mountains' spurs along the north, round both hills",
 "land_to_edge": 8, "blend": 3, "pool": 40, "seed": 7,
 "blocks": [
  {"name": "West", "level": 90, "cell": list(BL[90][1]), "tone": "straw", "clean": "nsew"},
  {"name": "East", "level": 91, "cell": list(BL[91][1]), "tone": "straw", "clean": "nsew"},
 ],
 "source_levels": LV,
 "tones": {
  "straw": dict(straw, gr=[-30, -12], lum=[112, 160], why="the hills' own dry straw grass, the plain of Anorien round the beacon hills"),
  "earth": dict(straw, gr=[-45, -20], lum=[55, 95], blobs=[10, 0.7, 0.45, 5], **{"with": "straw"}, why="the hills' brown earth in ragged patches over the straw"),
  "track": dict(straw, top=40, specks={"warm_lo": 0, "lum_hi": 200, "n": 6}, gr=[-40, -15], lum=[62, 105], **{"with": "straw"}, redraw=True,
                paths=[dict(pts=L(road), w=96, wobble=16, note="the Great West Road, from Rohan (west) to the Pelennor (east)")] +
                      [dict(pts=L(p), w=56, wobble=12, note="the path up to the beacon hill") for p in spurs]),
 },
 "fringe": "tone", "bank_cols": True, "band_noise": [1.2, 0.5],
 "ground_walkable": 1, "pale_clean": 40, "rim_erode": 4, "tone_clean": 2, "band_w": 8, "band_sm": 6.0,
 "void_polys": [L([(1824, -200), (2304, -200), (2304, 1000), (1824, 1000)])],
 "why_void_polys": "the spur between the two beacon hills is rock down to the plain",
}
open(T + 'anorien.region.json', 'w').write(json.dumps(region, indent=1))

m = json.load(open(T + 'dunharrow.mountains.json'))
for k in [k for k in m if k.startswith('why')]: del m[k]
for k in ('bite', 'block_void', 'open', 'water_tone', 'river_water'): m.pop(k, None)
m.update({
 "region_levels": LV, "key": [7, 3], "block_void": ["West", "East"], "void_rock": 1,
 "open": [[0, 1520, 330, 1880], [4760, 1450, 5088, 1810]],
 "why_open": "[0,1520,330,1880]: the Great West Road runs out west to Rohan (the door to Edoras' east road); [4760,1450,5088,1810] (v312): and east to the Pelennor, down the slopes of Mindolluin (the door to the Mindolluin region's north road)",
 "under_tone": ["earth", "track"], "clear_tones": ["track"], "terrace_max": 1,
 "why": "the northern spurs of the White Mountains behind the beacon hills, the same grey stone as the levels' own rock; key colour palette 7 index 3 (64, 64, 72): no tile of the two levels uses row 7 and no other colour matches it",
 "why_block_void": "the hills' own backdrop round them (empty tiles) becomes the mountain side",
})
open(T + 'anorien.mountains.json', 'w').write(json.dumps(m, indent=1))

b = json.load(open(T + 'dimholt.build.json'))
b['name'] = 'Anorien'
b['steps'] = [s for s in b['steps'] if s['id'] in ('borders', 'props', 'ground', 'mountains', 'zonefit', 'forest', 'pack', 'picture')]
for s in b['steps']:
    s['run'] = [[a.replace('dimholt', 'anorien').replace('R23', 'R90').replace('{ridges}', '{ground}').replace('23,20,21,19,22', '90,91') for a in r] for r in s['run']]
    s['why'] = {"borders": "which region owns each 100 px square; Anorien draws its own outline (land_poly)",
                "ground": "the two beacon hills side by side above the plain, the straw and earth between them, the Great West Road",
                "mountains": "the White Mountains' northern spurs round the hills",
                "zonefit": "tile sets fitted into VRAM: both beacon levels in one zone",
                "props": "the beacon levels' own loose stones, each with its root shadow",
                "forest": "a few of the hills' loose stones on the plain, off the road",
                "pack": "the region file: both levels' objects and scripts in one; their doors to the Fork and the North Fields kept",
                "picture": "the 3D World picture (maps/x/R90.webp)"}[s['id']]
for s_ in b['steps']:
    if s_['id'] == 'props': s_['env']['LEVELS'] = '90,91'
open(T + 'anorien.build.json', 'w').write(json.dumps(b, indent=1))

o = lambda k, x, y: [bx(k) + x + SX, by(k) + y + SY]
HH = pickle.load(open(pk, "rb"))["H"] if os.path.exists(pk) else 400
pack = {
 "slot": 90, "tileset_level": 90,
 "levels": [{"level": 90, "block": "West"}, {"level": 91, "block": "East"}],
 "walked": [91],
 "aliases": [{"slot": 91, "base": 90, "start": o(91, 383, 903) + [0], "first_zone": 0,
              "why": "the Fork's door into the East Beacon (91 entry 0) opens the region at the East Beacon's own entry"}],
 "keep_types": [11, 22, 29, 34, 17, 8, 12],
 "drop_off_land": [3, 4, 5, 8, 11, 12, 14, 17, 18, 19, 22, 25, 26, 29, 34],
 "zones": [[0, HH]], "margin": 8, "first_zone": 0, "interiors": {},
 "doors": [[304, 1530, 32, 100, 120, 2, "the Great West Road, west edge: out to Rohan (the Eastfold's east edge, its entry 2; Edoras' east road before 2026-12-18); 4 stacked touch boxes, each under 128 px tall"],
           [304, 1630, 32, 100, 120, 2, "the same road, box 2 of 4"], [304, 1730, 32, 100, 120, 2, "the same road, box 3 of 4"], [304, 1830, 32, 40, 120, 2, "the same road, box 4 of 4"]] +
          [[4752, 1480 + 100 * i, 32, 100 if i < 3 else 40, 118, 3, "the Great West Road, east edge: on into the Druadan Forest road (slot 118's entry 3; the Mindolluin region's north road before v336)" if i == 0 else f"the same road, box {i + 1} of 4"] for i in range(4)],
 "arrivals": [[420, 1692, 3, 1, "in from Rohan (the Eastfold) along the Great West Road, facing east"],
              [4640, 1640, 4, 2, "in from the Druadan Forest road (the Pelennor's way, before v336 Mindolluin's north road) along the Great West Road, facing west"]], "orc_bands": [], "walk_mask": 7,
 "base": "0x1F81000",
 "why_base": "(v336) 3.0 MB into the window, past the Pelennor's end (0x1F800D8): Anorien's story doors lead to the Pelennor (2.0-3.0 MB), and its walked doors to the Eastfold (2.29-2.81 MB) and Mindolluin (0-0.94 MB); tools/region/banks.py",
 "max_a": 1020, "walk_shape": "blocked",
 "scripts": True,
 "why_scripts": "both beacon levels keep their groups, scripts and paths; the East Beacon's start when Gandalf first walks onto it",
 "rim_swappable": 1,
}
open(T + 'anorien.pack.json', 'w').write(json.dumps(pack, indent=1))
W = {"West start": o(90, 406, 900), "West beacon top": o(90, 606, 130), "East start": o(91, 383, 880), "East beacon top": o(91, 194, 130),
     "road west": [-150 + SX, 1820 + SY], "road east": [4450 + SX, 1760 + SY], "plain south": [2000 + SX, 2500 + SY], "east road door": [4700, 1640]}
open(T + 'anorien.walk.json', 'w').write(json.dumps(W, indent=1))
print('ok OC', OC)

F = {"why": "the plains of Anorien as the beacon hills show them: dry straw grass with a few of the hills' own loose stones, none on the road, the entries or the doors",
     "keep_heights": 1, "deep": [],
     "keep_clear": [[1782, 934, 110], [3039, 903, 110], [1737, 920, 90], [1637, 835, 90], [3188, 844, 90]],
     "groves": {"tones": ["straw"], "inset": 1, "walkable_only": 1, "passes": [
        {"kind": "grove", "why": "loose stones", "ids": [2, 4, 13, 22, 20, 6, 10], "tones": ["straw", "earth"], "gap": [48, 110], "seed": 21, "p": 0.12}]}}
open(T + 'anorien.forest.json', 'w').write(json.dumps(F, indent=1))
