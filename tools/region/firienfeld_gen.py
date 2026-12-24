# the town camp at the Firienfeld (Phase 3 -> 5, the plan's "town camp at Dunharrow", 2026-12-20)
# run from the repo root: python3 tools/region/firienfeld_gen.py   (rewrites tools/region/dunharrow.build.json's steps
# from props on, and writes dunharrow.forest.json and dunharrow.walk.json's camp spots; reads the last build's zonefit pkl)
#
# RK V 3: the Rohirrim mustered at Dunharrow before the ride to Gondor, their tents on the Firienfeld, the high meadow
# at the top of the Stair under the Dwimorberg. The game's own Camps level (30, the Firienfeld muster) stands in the
# Dunharrow region already; the town camp grows round it in the open meadow with the level's own tents, banners, fires,
# carts and crates (one tile set: every piece is already loaded in the Camps level's zone, so the camp costs no tile room):
#   gate     where the track from the Stair comes into the meadow: two banners and two guard fires
#   waypoint a big fire on the muster ground north of the old camp, a campfire for travel (page: 045 CAMPS "firienfeld",
#            region entry 4, kept clear round it for the heroes who load in there later: the plan's front end)
#   market   a short row of tents on the east meadow, empty for now (merchants once services exist)
#   smithy and healer: two tents with a fire each south of the market (the plan's rescued smith and freed healer)
#   stash    by the commander's tent on the west meadow, with the supply carts and crates
import json, os, pickle
T = 'tools/region/'
WORK = os.environ.get('RG_WORK', 'C:/Users/jorda/lotrmod-work/dunharrow')
pk = WORK + '/zonefit/region.pkl'
R = pickle.load(open(pk, 'rb')) if os.path.exists(pk) else None
ids = json.load(open(T + 'firienfeld.ids.json')) if os.path.exists(T + 'firienfeld.ids.json') else {}
FIRE = (3668, 3568)        # the waypoint fire (region px)
PLACE = ids.get('place', [])
b = json.load(open(T + 'dunharrow.build.json'))
steps = [s for s in b['steps'] if s['id'] not in ('props', 'forest')]
k = [s['id'] for s in steps].index('zonefit') + 1
steps[k:k] = [
 {"id": "props", "why": "the Firienfeld camp level's own tents, banners, fires, carts and crates",
  "env": {"CMASK": "7", "SHADOW": "1", "LEVELS": "30"}, "run": [["tools/region/props_scan.py", "{ROM}", "{OUT}"]]},
 {"id": "forest", "why": "the town camp at the Firienfeld laid with those pieces (tools/region/firienfeld_gen.py)",
  "run": [["tools/region/forest.py", "{props}/props.pkl", "{zonefit}", "{CFG:tools/region/dunharrow.pack.json}", "tools/region/dunharrow.forest.json", "{OUT}"]]}]
for s in steps:
    if s['id'] == 'pack': s['run'] = [[a.replace('{zonefit}', '{forest}') for a in q] for q in s['run']]
    if s['id'] == 'picture':
        s['run'] = [['tools/region/w3d_over.py', '{ROM}', '{mountains}', '{forest}', '32,34,30,31', '{OUT}/R32.webp']]
        s['why'] = "the 3D World picture (maps/x/R32.webp) with the town camp's pieces"
b['steps'] = steps
open(T + 'dunharrow.build.json', 'w').write(json.dumps(b, indent=1))
F = {"why": "the town camp at the Firienfeld: the Camps level's own pieces placed by hand (firienfeld.ids.json), nothing on the track, the waypoint fire's muster ground or the entries",
     "keep_heights": 1, "deep": [],
     "place": PLACE, "place_gap": 1,
     "keep_clear": [[FIRE[0], FIRE[1] + 40, 150]],
     "trails": []}
if ids.get('groves'): F["groves"] = ids['groves']
open(T + 'dunharrow.forest.json', 'w').write(json.dumps(F, indent=1))
P = json.load(open(T + 'dunharrow.pack.json'))
P['barrels'] = ids.get('barrels', [])
P['arrivals'] = [a for a in P['arrivals'] if a[2] != 4] + [[FIRE[0], FIRE[1] + 90, 4, 3, "the Firienfeld waypoint: campfire travel lands here, by the town camp's fire, facing south"]]
open(T + 'dunharrow.pack.json', 'w').write(json.dumps(P, indent=1))
W = json.load(open(T + 'dunharrow.walk.json'))
W.update({"Firienfeld waypoint": [FIRE[0], FIRE[1] + 80]})
for nm, xy in ids.get('walk', {}).items(): W[nm] = xy
open(T + 'dunharrow.walk.json', 'w').write(json.dumps(W, indent=1))
print('steps', [s['id'] for s in steps], 'placed', len(PLACE))
