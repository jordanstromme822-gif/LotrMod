#!/usr/bin/env python3
"""Put the southern foothills (slot 120, shared with the Eastfold, v338) into the page modules.

    python3 tools/region/foothills_page.py MODULE_DIR FOOTHILLS_PACK_DIR V [--update]

As tools/region/lebennin_page.py. Slot 120 is the Eastfold's; the foothills are picked when the hero arrives by entry
3 (from the Pelennor) or 4 (from the White Mountains). Their screen is 220 (a number no level uses):
  043  the region line (level 120, screen 220, sky null: level 2 has no sky of the page's; file R120f)
  028  banner region ("Lossarnach") and name for screen 220, its picture size and exits (SZ, EE)
  041  the 3D World entry (at 220) with its doors; the Eastfold's entry says region "Eastfold"; the Pelennor's west road
       (by the Edge) and the White Mountains' east road re-pointed to it
  025  the Eastfold's mountain layer gets region "Eastfold" (the foothills' own: tools/page/mountains.py --region Foothills)
Run it once; after a rebuild --update refreshes the screen size, exits and 3D World entry.
"""
import json, os, re, sys
d, pdir, V = sys.argv[1], sys.argv[2], sys.argv[3]
SCR = 220
info = json.load(open(os.path.join(pdir, 'region.json')))
W, H = info['cells'][0] * 32, info['cells'][1] * 32
def rd(n): return open(os.path.join(d, n), encoding='utf-8', newline='').read()
def wr(n, s): open(os.path.join(d, n), 'w', encoding='utf-8', newline='').write(s)
def once(s, old, new, n):
    assert s.count(old) == 1, ('not exactly once in %s' % n, old[:80]); return s.replace(old, new)
P = json.load(open(os.path.join(pdir, 'foothills.pack.json')))
box = {}
for x, y, w, h, lv, ent, *_ in P['doors']:
    b = box.setdefault(lv, [x, y, x + w, y + h]); box[lv] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
mid = {lv: ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for lv, b in box.items()}
AT = {97: 97, 123: 123}                         # each neighbour's 3D World 'at' screen
k = lambda v, m: max(0, min(1000, round(v * 1000 / m)))
ee = [[0, k(x, W), k(y, H)] for x, y, eid, *_ in P['arrivals']] + [[1, k(x, W), k(y, H), lv] for lv, (x, y) in mid.items()]
wdoors = ', '.join('[%d, %d, %d]' % (x, y, AT[lv]) for lv, (x, y) in mid.items())
entry = '{ at: %d, region: "Foothills", src: "maps/x/R120f.webp?v=%s", w: %d, h: %d, of: { %d: [0, 0] }, doors: [%s] }' % (SCR, V, W, H, SCR, wdoors)

if '--update' in sys.argv:
    n = '028-gbrhost.js'; s = rd(n)
    s = re.sub(r'"%d":\[\d+,\d+\],' % SCR, '"%d":[%d,%d],' % (SCR, W, H), s, count=1)
    s = re.sub(r'"%d":\[\[0,.*?\]\],' % SCR, '"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), s, count=1); wr(n, s)
    n = '041-world3djs.html'; s = rd(n)
    s, c = re.subn(r'\{ at: %d, region: "Foothills", src: "maps/x/R120f\.webp\?v=\d+", w: \d+, h: \d+, of: \{ %d: \[0, 0\] \}, doors: \[.*?\] \}' % (SCR, SCR), entry, s); assert c == 1
    wr(n, s); print('updated W', W, 'H', H, 'doors', mid, 'EE', ee); sys.exit()

# 043: the region line
n = '043-regionsjs.html'; s = rd(n); assert 'name: "Foothills"' not in s
wf = re.search(r'\n    \{ level: 120, name: "Eastfold".*\n', s).group(0)
s = once(s, wf, wf + '    { level: 120, name: "Foothills", screen: %d, sky: null, file: "maps/x/R120fdata.wasm?v=%s", at: 0x%X, size: %d },   // v%s: the southern foothills (shares slot 120 with the Eastfold, picked by arrival entries 3 and 4): the vales under the White Mountains\' southern face west of the Pelennor, towards Lossarnach, the road up from the Pelennor over three streams from the snows to the mountains; the Anduin levels\' own tiles, the greenest set with a made road (tools/region/foothills_gen.py)\n'
         % (SCR, V, info['base'], info['size'], V), n)
wr(n, s)
# 028: banner region, name, screen size, exits
n = '028-gbrhost.js'; s = rd(n)
s = once(s, '[120,120,"Eastfold"],', '[120,120,"Eastfold"],[%d,%d,"Lossarnach"],' % (SCR, SCR), n)
s = once(s, '        const region = (l) =>', '        NAMES[%d] = "Southern Foothills";   // v338: the foothills\' screen (slot 120 shared with the Eastfold, 043 \'screen\')\n        const region = (l) =>' % SCR, n)
s = once(s, 'const SZ = {', 'const SZ = {"%d":[%d,%d],' % (SCR, W, H), n)
s = once(s, 'const EE = {', 'const EE = {"%d":%s,' % (SCR, json.dumps(ee, separators=(',', ':'))), n)
wr(n, s)
# 041: the 3D World entry; the Pelennor's west road and the White Mountains' east road now lead into it
n = '041-world3djs.html'; s = rd(n)
s = re.sub(r'(\{ at: 219, region: "Lebennin", src: "maps/x/R119l\.webp[^\n]*?\] \})\];', lambda m: m.group(1) + ',\n    // v%s the southern foothills: the road from the Pelennor up to the White Mountains under their southern face (slot 120, shared; tools/region/foothills.region.json)\n    %s];' % (V, entry), s, count=1)
assert 'region: "Foothills"' in s
s = once(s, '{ at: 120, src:', '{ at: 120, region: "Eastfold", src:', n)
s = once(s, '[156, 5050, 123]] }', '[156, 5050, %d]] }' % SCR, n)
s = once(s, 'doors: [[6796, 7158, 97]] }', 'doors: [[6796, 7158, %d]] }' % SCR, n)
wr(n, s)
# 025: the Eastfold's mountain layer only while the Eastfold is picked
n = '025-v255-isengard-s-mountains.js'; s = rd(n)
s = once(s, '"bin":"maps/x/M120data.wasm', '"region":"Eastfold","bin":"maps/x/M120data.wasm', n)
wr(n, s)
print('W', W, 'H', H, 'doors', mid, 'EE', ee)
