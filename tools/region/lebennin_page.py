#!/usr/bin/env python3
"""Put Lebennin and the Erui crossings (slot 119, shared with the Wold, v337) into the page modules.

    python3 tools/region/lebennin_page.py MODULE_DIR LEBENNIN_PACK_DIR V [--update]

As tools/region/druadan_page.py (the first sharer, which added the page's shared-slot hooks: __screenOf, mountain
layers by region, a region's own sky). Slot 119 is the Wold's; Lebennin is picked when the hero arrives by entry 3
(from the Pelennor) or 4 (from the Anduin). Its screen is 219 (a number no level uses):
  043  its region line (level 119, screen 219, sky null: level 2 has no sky of the page's, so its palette's own; file R119l)
  028  banner region and name for screen 219, its picture size and exits (SZ, EE)
  041  its 3D World entry (at 219) with its doors; the Wold's entry says region "Wold"; the Pelennor's south road and the
       Anduin's north road re-pointed to it
  025  the Wold's mountain layer gets region "Wold" (Lebennin's own comes from tools/page/mountains.py --region Lebennin)
Run it once; after a rebuild --update refreshes the screen size, exits and 3D World entry.
"""
import json, os, re, sys
d, pdir, V = sys.argv[1], sys.argv[2], sys.argv[3]
SCR = 219
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
P = json.load(open(os.path.join(pdir, 'lebennin.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {97: 97, 2: 2}                         # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())
entry = '{ at: %d, region: "Lebennin", src: "maps/x/R119l.webp?v=%s", w: %d, h: %d, of: { %d: [0, 0] }, doors: [%s] }' % (SCR, V, W, H, SCR, wdoors)

if '--update' in sys.argv:
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"%d":\[\d+,\d+\],' % SCR, '"%d":[%d,%d],' % (SCR, W, H), s, count=1)
    s = re.sub(r'"%d":\[\[0,.*?\]\],' % SCR, '"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: %d, region: "Lebennin", src: "maps/x/R119l\.webp\?v=\d+", w: \d+, h: \d+, of: \{ %d: \[0, 0\] \}, doors: \[.*?\] \}' % (SCR, SCR), entry, s); assert c == 1
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line
n = '043-regionsjs.html'; s = rd(n); assert 'name: "Lebennin"' not in s
wf = re.search(r'\n    \{ level: 119, name: "Wold".*\n', s).group(0)
s = once(s, wf, wf + '    { level: 119, name: "Lebennin", screen: %d, sky: null, file: "maps/x/R119ldata.wasm?v=%s", at: 0x%X, size: %d },   // v%s: Lebennin and the Erui crossings (shares slot 119 with the Wold, picked by arrival entries 3 and 4): the green fields south of the Pelennor, the road over the Erui at its Crossings and the Sirith ford down to the Anduin at the Corsair camps; the Anduin levels\' own tiles (tools/region/lebennin_gen.py)\n'
         % (SCR, V, info['base'], info['size'], V), n)
wr(n, s)
# 028: banner region, name, screen size, exits
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[119,119,"Wold"],', '[119,119,"Wold"],[%d,%d,"Lebennin"],' % (SCR, SCR), n)
s = once(s, '        const region = (l) =>', '        NAMES[%d] = "Crossings of Erui";   // v337: Lebennin\'s screen (slot 119 shared with the Wold, 043 \'screen\')\n        const region = (l) =>' % SCR, n)
s = once(s, 'const SZ = {', 'const SZ = {"%d":[%d,%d],' % (SCR, W, H), n)
s = once(s, 'const EE = {', 'const EE = {"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), n)
wr(n, s)
# 041: the 3D World entry; the Pelennor's south road and the Anduin's north road now lead into it
n = '041-world3djs.html'; s = rd(n)
s = re.sub(r'(\{ at: 218, region: "Druadan", src: "maps/x/R118d\.webp[^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s Lebennin and the Erui crossings: the road from the Pelennor over the Erui and the Sirith to the Anduin (slot 119, shared; tools/region/lebennin.region.json)\n    %s];' % (V, entry), s, count=1)
assert 'region: "Lebennin"' in s
s = once(s, '{ at: 119, src:', '{ at: 119, region: "Wold", src:', n)
s = once(s, '[3206, 7544, 2], [156, 5050, 123]] }', '[3206, 7544, %d], [156, 5050, 123]] }' % SCR, n)
s = once(s, 'doors: [[1846, 226, 97]] }', 'doors: [[1846, 226, %d]] }' % SCR, n)
wr(n, s)
# 025: the Wold's mountain layer only while the Wold is picked
n = '025-v255-isengard-s-mountains.js'; s = rd(n)
s = once(s, '"bin":"maps/x/M119data.wasm', '"region":"Wold","bin":"maps/x/M119data.wasm', n)
wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee)
