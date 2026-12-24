#!/usr/bin/env python3
"""Put Osgiliath and South Ithilien (slot 118, shared with the Westfold and the Druadan Forest road, v339) into the page.

    python3 tools/region/osgiliath_page.py MODULE_DIR OSGILIATH_PACK_DIR BLACKROAD_PACK_DIR MORGUL_PACK_DIR V [--update]

As tools/region/foothills_page.py. Slot 118 is the Westfold's; Osgiliath is picked when the hero arrives by entry 5 (from
the Pelennor), 6 (its camps), 7 (the Black Road) or 8 (the Morgul Vale). Its screen is 221 (a number no level uses):
  043  the region line (level 118, screen 221, sky null: level 60's palette has no sky of the page's; file R118o)
  028  banner region ("Ithilien") and name ("Osgiliath") for screen 221, its picture size and exits (SZ, EE)
  041  the 3D World entry (at 221) with its doors; the Pelennor's east road and the camps' west road re-pointed to it; the
       Black Road's and the Morgul Vale's new west doors
Run it once; after a rebuild --update refreshes the screen size, exits and 3D World entry.
"""
import json, os, re, sys
d, pdir, bdir, mdir, V = sys.argv[1:6]
SCR = 221
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
P = json.load(open(os.path.join(pdir, 'osgiliath.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {97: 97, 99: 99, 60: 60, 75: 75}                         # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())
entry = '{ at: %d, region: "Osgiliath", src: "maps/x/R118o.webp?v=%s", w: %d, h: %d, of: { %d: [0, 0] }, doors: [%s] }' % (SCR, V, W, H, SCR, wdoors)

if '--update' in sys.argv:
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"%d":\[\d+,\d+\],' % SCR, '"%d":[%d,%d],' % (SCR, W, H), s, count=1)
    s = re.sub(r'"%d":\[\[0,.*?\]\],' % SCR, '"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: %d, region: "Osgiliath", src: "maps/x/R118o\.webp\?v=\d+", w: \d+, h: \d+, of: \{ %d: \[0, 0\] \}, doors: \[.*?\] \}' % (SCR, SCR), entry, s); assert c == 1
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line
n = '043-regionsjs.html'; s = rd(n); assert 'name: "Osgiliath"' not in s
wf = re.search(r'\n    \{ level: 118, name: "Druadan".*\n', s).group(0)
s = once(s, wf, wf + '    { level: 118, name: "Osgiliath", screen: %d, sky: null, file: "maps/x/R118odata.wasm?v=%s", at: 0x%X, size: %d },   // v%s: Osgiliath and South Ithilien (shares slot 118 with the Westfold and the Druadan Forest road, picked by arrival entries 5-8): the ruined city on both banks of the Anduin and Ithilien\'s woods up to the Cross-roads, between the Pelennor, its camps, the Black Road and the Morgul Vale; the Ithilien level\'s own tiles (tools/region/osgiliath_gen.py)\n'
         % (SCR, V, info['base'], info['size'], V), n)
wr(n, s)
# 028: banner region, name, screen size, exits
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[220,220,"Lossarnach"],', '[220,220,"Lossarnach"],[%d,%d,"Ithilien"],' % (SCR, SCR), n)
s = once(s, '        const region = (l) =>', '        NAMES[%d] = "Osgiliath";   // v339: Osgiliath\'s screen (slot 118 shared with the Westfold and the Druadan road, 043 \'screen\')\n        const region = (l) =>' % SCR, n)
s = once(s, 'const SZ = {', 'const SZ = {"%d":[%d,%d],' % (SCR, W, H), n)
s = once(s, 'const EE = {', 'const EE = {"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), n)
wr(n, s)
# 041: the 3D World entry; the neighbours' doors into it
def west_door(dirn, name):
    p = json.load(open(os.path.join(dirn, name)))
    bs = [q for q in p['doors'] if q[4] == 118]
    return ((min(q[0] for q in bs) + max(q[0] + q[2] for q in bs)) // 2, (min(q[1] for q in bs) + max(q[1] + q[3] for q in bs)) // 2)
bx_, by_ = west_door(bdir, 'blackgate.pack.json'); mx_, my_ = west_door(mdir, 'morgul.pack.json')
n = '041-world3djs.html'; s = rd(n)
s = re.sub(r'(\{ at: 220, region: "Foothills", src: "maps/x/R120f\.webp[^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s Osgiliath and South Ithilien: the ruins on the Anduin and Ithilien up to the Cross-roads (slot 118, shared; tools/region/osgiliath.region.json)\n    %s];' % (V, entry), s, count=1)
assert 'region: "Osgiliath"' in s
s = once(s, '[6896, 2524, 99]', '[6896, 2524, %d]' % SCR, n)
s = once(s, 'doors: [[452, 2936, 97]] }', 'doors: [[452, 2936, %d]] }' % SCR, n)
s = once(s, 'of: { 60: [544, 3008], 59: [2048, 416] }, doors: [] }', 'of: { 60: [544, 3008], 59: [2048, 416] }, doors: [[%d, %d, %d]] }' % (bx_, by_, SCR), n)
s = once(s, 'doors: [[6451, 7358, 7]] }', 'doors: [[6451, 7358, 7], [%d, %d, %d]] }' % (mx_, my_, SCR), n)
wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee, 'Black Road door', (bx_, by_), 'Morgul door', (mx_, my_))
